import time
import random
import paho.mqtt.client as mqtt

TOPIC = "machine/washing/door/state"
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
            state = random.choice(["opened", "closed"])
            print("Publishing:", state)

            msg_info = client.publish(TOPIC, state, qos=1)
            msg_info.wait_for_publish()

            time.sleep(30)

    except KeyboardInterrupt:
        print("Stopping...")
    finally:
        client.loop_stop()
        client.disconnect()

if __name__ == "__main__":
    main()
