import json
import time
import threading
import statistics
import paho.mqtt.client as mqtt
import os

# Default configuration
DEFAULT_CONFIG = {
    "broker_host": "localhost",
    "broker_port": 1883,
    "topic_prefix": "test"
}

def load_config(config_path=None):
    if config_path is None:
        config_path = os.getenv("CONFIG_PATH", "config.json")
    
    if os.path.exists(config_path):
        print(f"Loading configuration from: {config_path}")
        with open(config_path, 'r') as f:
            return json.load(f)
    else:
        print(f"Config file not found at {config_path}, using defaults")
    return DEFAULT_CONFIG

config = load_config()

BROKER_HOST   = config.get("broker_host", "localhost")
BROKER_PORT   = config.get("broker_port", 1883)
TOPIC_PREFIX  = config.get("topic_prefix", "test")

TOPIC_IMU     = f"{TOPIC_PREFIX}/+/sensors/imu"
TOPIC_TEMP    = f"{TOPIC_PREFIX}/+/sensors/temperature"
TOPIC_LOCK    = f"{TOPIC_PREFIX}/+/sensors/lock"
TOPIC_AGGR    = f"{TOPIC_PREFIX}/sensors/aggr"

CLIENT_ID     = "python-aggregator"

AGGR_PERIOD   = 5.0   # seconds


agg_lock = threading.Lock()

imu_samples = []   # list of {"accel": {...}, "gyro": {...}}
temp_samples = []  # list of float temperature values
lock_samples = []  # list of int 0/1


def on_connect(client, userdata, flags, rc, properties):
    if rc == 0:
        print("Connected to MQTT broker!")

        client.subscribe(TOPIC_IMU, qos=1)
        client.subscribe(TOPIC_TEMP, qos=1)
        client.subscribe(TOPIC_LOCK, qos=1)

        print(f"Subscribed to {TOPIC_IMU}, {TOPIC_TEMP}, {TOPIC_LOCK}")
    else:
        print(f"Connection failed (rc={rc})")


def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode())
    except json.JSONDecodeError:
        print(f"[{msg.topic}] Non-JSON payload: {msg.payload}")
        return

    with agg_lock:
        if msg.topic.endswith("/sensors/imu"):
            imu_samples.append({
                "accel": payload.get("accel", {}),
                "gyro": payload.get("gyro", {}),
            })

        elif msg.topic.endswith("/sensors/temperature"):
            value = payload.get("value")
            if isinstance(value, (int, float)):
                temp_samples.append(float(value))

        elif msg.topic.endswith("/sensors/lock"):
            value = payload.get("value")
            if value in (0, 1):
                lock_samples.append(int(value))

def compute_aggregates_and_reset():
    with agg_lock:
        imu_copy   = imu_samples.copy()
        temp_copy  = temp_samples.copy()
        lock_copy  = lock_samples.copy()

        imu_samples.clear()
        temp_samples.clear()
        lock_samples.clear()

    if not imu_copy and not temp_copy and not lock_copy:
        return None

    aggr = {
        "timestamp": time.time(),
        "window_sec": AGGR_PERIOD,
        "counts": {
            "imu": len(imu_copy),
            "temp": len(temp_copy),
            "lock": len(lock_copy),
        },
        "imu": {},
        "temperature": {},
        "lock": {},
    }

    if temp_copy:
        aggr["temperature"] = {
            "avg": statistics.fmean(temp_copy),
            "min": min(temp_copy),
            "max": max(temp_copy),
            "unit": "C",
        }

    if lock_copy:
        total = len(lock_copy)
        locked_count = sum(lock_copy)  # assuming 1 = ON/locked
        aggr["lock"] = {
            "locked_ratio": locked_count / total,
            "locked_percent": 100.0 * locked_count / total,
            "samples": total,
        }

    if imu_copy:
        ax = []
        ay = []
        az = []
        gx = []
        gy = []
        gz = []

        for sample in imu_copy:
            accel = sample.get("accel", {})
            gyro  = sample.get("gyro", {})

            # pull out components if present
            if "x" in accel and "y" in accel and "z" in accel:
                ax.append(float(accel["x"]))
                ay.append(float(accel["y"]))
                az.append(float(accel["z"]))

            if "x" in gyro and "y" in gyro and "z" in gyro:
                gx.append(float(gyro["x"]))
                gy.append(float(gyro["y"]))
                gz.append(float(gyro["z"]))

        imu_aggr = {"samples": len(imu_copy)}

        if ax and ay and az:
            imu_aggr["accel_mean"] = {
                "x": statistics.fmean(ax),
                "y": statistics.fmean(ay),
                "z": statistics.fmean(az),
                "unit": "m/s^2",
            }

        if gx and gy and gz:
            imu_aggr["gyro_mean"] = {
                "x": statistics.fmean(gx),
                "y": statistics.fmean(gy),
                "z": statistics.fmean(gz),
                "unit": "rad/s",
            }

        aggr["imu"] = imu_aggr

    return aggr

def main():
    client = mqtt.Client(client_id=CLIENT_ID, callback_api_version=mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message

    print(f"Connecting to {BROKER_HOST}:{BROKER_PORT}...")
    client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)

    client.loop_start()

    try:
        while True:
            time.sleep(AGGR_PERIOD)

            aggr = compute_aggregates_and_reset()
            if aggr is None:
                print("No data in this window, skipping publish")
                continue

            payload = json.dumps(aggr)
            result = client.publish(TOPIC_AGGR, payload, qos=1, retain=False)

            if result[0] == 0:
                print(f"[AGGR] Published aggregated data to {TOPIC_AGGR}")
                print(payload)  # optional: to see what you sent
            else:
                print("[AGGR] Failed to publish aggregated data")

    except KeyboardInterrupt:
        print("Stopping aggregator...")

    finally:
        client.loop_stop()
        client.disconnect()


if __name__ == "__main__":
    main()
