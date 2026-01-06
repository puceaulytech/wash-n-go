import json
import time
import os
import paho.mqtt.client as mqtt
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Default path
script_dir = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.getenv("CONFIG_PATH", os.path.join(script_dir, "config.json"))

def load_config(path):
    if os.path.exists(path):
        with open(path, 'r') as f:
            return json.load(f)
    else:
        logging.error(f"Config file not found at {path}")
        return None

config = load_config(CONFIG_PATH)
if not config:
    exit(1)

# Configuration Variables
SRC_CFG = config["mqtt_source"]
DST_CFG = config["mqtt_destination"]
MAPPINGS = config["mappings"]
DEVICES = config.get("devices", [])

# State storage: {device_id: {key: value}}
device_states = {}

# Topic map: {topic: (device_id, source_key)}
topic_map = {}

# Initialize Clients
client_src = mqtt.Client(client_id="bridge_listener")
client_dst = mqtt.Client(client_id="bridge_publisher")

def on_connect_src(client, userdata, flags, rc):
    if rc == 0:
        logging.info("Connected to Source Broker")
        # Subscribe to topics for all devices
        for device in DEVICES:
            dev_id = device["device_id"]
            device_states[dev_id] = {"t": "", "rpm": "", "door": ""}
            
            for key, topic in device["topics"].items():
                client.subscribe(topic)
                topic_map[topic] = (dev_id, key)
                logging.info(f"Subscribed to {topic} for {dev_id}")
    else:
        logging.error(f"Failed to connect to Source Broker, RC: {rc}")

def on_connect_dst(client, userdata, flags, rc):
    if rc == 0:
        logging.info("Connected to Destination Broker")
    else:
        logging.error(f"Failed to connect to Destination Broker, RC: {rc}")

def publish_to_fiware(device_id):
    # Construct payload: t|val#rpm|val#door|val
    state = device_states.get(device_id, {})
    parts = []
    
    for key in ["t", "rpm", "door"]:
        val = state.get(key)
        if val is not None and val != "":
            parts.append(f"{key}|{val}")
    
    if not parts:
        return

    payload_str = "#".join(parts)
    
    # Topic construction
    # topic : /api_key/site_id_device_id/attrs
    site_id = DST_CFG.get("site_id", "laundro_1")
    topic = f"/{DST_CFG['api_key']}/{site_id}_{device_id}/attrs"
    
    logging.info(f"Publishing to {topic}: {payload_str}")
    client_dst.publish(topic, payload_str)

def on_message(client, userdata, msg):
    try:
        topic = msg.topic
        payload = json.loads(msg.payload.decode())
        
        # Identify device and source key
        if topic not in topic_map:
            return
            
        device_id, source_key = topic_map[topic]
        
        updated = False
        current_state = device_states.get(device_id)
        if not current_state:
            return

        if source_key == "temp":
            val = payload.get("value")
            target_key = MAPPINGS.get("temp", "t")
            if current_state.get(target_key) != val:
                current_state[target_key] = val
                updated = True

        elif source_key == "lock":
            raw_val = payload.get("value")
            val = "false" if raw_val == 0 else "true"
            target_key = MAPPINGS.get("lock", "door")
            if current_state.get(target_key) != val:
                current_state[target_key] = val
                updated = True

        elif source_key == "imu":
            try:
                z_val = payload["gyro"]["z"]
                val = round(z_val, 3) 
                target_key = MAPPINGS.get("imu_z", "rpm")
                if current_state.get(target_key) != val:
                    current_state[target_key] = val
                    updated = True
            except KeyError:
                pass

        if updated:
            publish_to_fiware(device_id)

    except Exception as e:
        logging.error(f"Error processing message: {e}")

client_src.on_connect = on_connect_src
client_src.on_message = on_message

client_dst.on_connect = on_connect_dst

# Connect
logging.info("Connecting to brokers...")
try:
    client_src.connect(SRC_CFG["host"], SRC_CFG["port"], 60)
    client_dst.connect(DST_CFG["host"], DST_CFG["port"], 60)
except Exception as e:
    logging.error(f"Connection failed: {e}")
    exit(1)

# Loop
client_dst.loop_start() 
try:
    client_src.loop_forever() 
except KeyboardInterrupt:
    logging.info("Stopping...")
    client_dst.loop_stop()
    client_src.disconnect()
    client_dst.disconnect()
