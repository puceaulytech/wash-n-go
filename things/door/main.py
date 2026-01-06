import time
import random
import paho.mqtt.client as mqtt

TOPIC = "4jggokgpepnvsb2uv4s40d59ov/motion001/attrs"
BROKER = "localhost"
PORT = 1883

def on_connect(client, userdata, flags, reason_code, properties):
    print("Connected with reason code:", reason_code)

def on_publish(client, userdata, mid, reason_code, properties):
    print(f"Message {mid} published (reason: {reason_code})")

def main():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_publish = on_publish

    print("Connecting to broker...")
    client.connect(BROKER, PORT)
    client.loop_start()

    try:
        while True:
            state = random.choice(["0", "1"])
            print("Publishing:", state)

            msg_info = client.publish(TOPIC, "c|" + state, qos=1)
            msg_info.wait_for_publish()

            time.sleep(15)

    except KeyboardInterrupt:
        print("Stopping...")
    finally:
        client.loop_stop()
        client.disconnect()

if __name__ == "__main__":
    main()
