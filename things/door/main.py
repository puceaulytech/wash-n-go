import paho.mqtt.client as mqtt
import time
import random

BROKER = "localhost"
PORT = 1883
TOPIC = "machine/washing/door/state"

def main():
    client = mqtt.Client()

    print("Connecting to MQTT broker...")
    client.connect(BROKER, PORT, keepalive=60)
    client.loop_start()

    try:
        while True:
            state = random.choice(["opened", "closed"])
            print(f"Publishing: {state}")
            client.publish(TOPIC, state)
            time.sleep(30)

    except KeyboardInterrupt:
        print("Stopping client...")
        client.loop_stop()
        client.disconnect()

if __name__ == "__main__":
    main()
