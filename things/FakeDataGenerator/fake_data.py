import time
import math
import json
import random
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

BROKER_HOST = config.get("broker_host", "localhost")
BROKER_PORT = config.get("broker_port", 1883)
TOPIC_PREFIX = config.get("topic_prefix", "test")

TOPIC_TEMP  = f"{TOPIC_PREFIX}/sensors/temperature"
TOPIC_LOCK  = f"{TOPIC_PREFIX}/sensors/lock"
TOPIC_IMU   = f"{TOPIC_PREFIX}/sensors/imu"

CLIENT_ID   = f"python-publisher-{random.randint(0, 1000000)}"

PUBLISH_PERIOD_IMU   = 0.2   # 5 Hz
PUBLISH_PERIOD_OTHER = 1.0    # 1 Hz for temp & lock

class IMUSimulator:
    def __init__(self,
                 accel_noise_std=0.02,    # m/s^2
                 gyro_noise_std=0.001,    # rad/s
                 accel_bias_init=(0.05, -0.03, 0.02),
                 gyro_bias_init=(0.001, -0.002, 0.0005),
                 bias_random_walk_std=1e-5):
        self.accel_noise_std = accel_noise_std
        self.gyro_noise_std = gyro_noise_std

        self.accel_bias = list(accel_bias_init)
        self.gyro_bias = list(gyro_bias_init)

        self.bias_random_walk_std = bias_random_walk_std

        self.t = 0.0

    def _gauss(self, std):
        return random.gauss(0.0, std)

    def _update_bias(self, dt):
        for i in range(3):
            self.accel_bias[i] += self._gauss(self.bias_random_walk_std) * math.sqrt(dt)
            self.gyro_bias[i]  += self._gauss(self.bias_random_walk_std) * math.sqrt(dt)

    def step(self, dt):
        # protect against weird dt on first call
        if dt <= 0:
            dt = 1e-3

        self.t += dt
        self._update_bias(dt)

        # "True" accel: static, aligned with gravity on Z
        true_ax, true_ay, true_az = 0.0, 0.0, 9.81   # m/s^2

        # Slow sinusoidal rotation around Z axis
        true_gx = 0.0                                # rad/s
        true_gy = 0.0
        true_gz = 0.2 * math.sin(0.5 * self.t)       # rad/s

        # Measured = true + bias + noise
        meas_ax = true_ax + self.accel_bias[0] + self._gauss(self.accel_noise_std)
        meas_ay = true_ay + self.accel_bias[1] + self._gauss(self.accel_noise_std)
        meas_az = true_az + self.accel_bias[2] + self._gauss(self.accel_noise_std)

        meas_gx = true_gx + self.gyro_bias[0] + self._gauss(self.gyro_noise_std)
        meas_gy = true_gy + self.gyro_bias[1] + self._gauss(self.gyro_noise_std)
        meas_gz = true_gz + self.gyro_bias[2] + self._gauss(self.gyro_noise_std)

        sample = {
            "timestamp": time.time(),
            "accel": {
                "x": meas_ax,
                "y": meas_ay,
                "z": meas_az,
                "unit": "m/s^2",
            },
            "gyro": {
                "x": meas_gx,
                "y": meas_gy,
                "z": meas_gz,
                "unit": "rad/s",
            },
            "truth": {
                "accel": {"x": true_ax, "y": true_ay, "z": true_az},
                "gyro": {"x": true_gx, "y": true_gy, "z": true_gz},
            }
        }

        return sample


def on_connect(client, userdata, flags, rc, properties):
    if rc == 0:
        print("Connected to MQTT broker!")
    else:
        print(f"Failed to connect, return code {rc}")

def on_publish(client, userdata, mid, reason_code, properties):
    # Warning: with QoS=1 at 50 Hz this will be spammy
    print(f"Message {mid} published")

def main():
    imu = IMUSimulator()
    client = mqtt.Client(client_id=CLIENT_ID, callback_api_version=mqtt.CallbackAPIVersion.VERSION2)

    client.on_connect = on_connect
    client.on_publish = on_publish

    print(f"Connecting to {BROKER_HOST}:{BROKER_PORT}...")
    client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)

    client.loop_start()

    try:
        msg_id = 0

        last_imu_time = time.time()
        last_other_time = last_imu_time

        while True:
            now = time.time()

            dt_imu = now - last_imu_time
            if dt_imu >= PUBLISH_PERIOD_IMU:
                imu_sample = imu.step(dt_imu)
                res_imu = client.publish(TOPIC_IMU, json.dumps(imu_sample), qos=1, retain=False)
                if res_imu[0] != 0:
                    print("Failed to send IMU sample")
                last_imu_time = now

            dt_other = now - last_other_time
            if dt_other >= PUBLISH_PERIOD_OTHER:
                payload_temp = {
                    "sensor": "temp",
                    "value": round(random.uniform(20.0, 30.0), 2),
                    "unit": "C",
                    "sequence": msg_id,
                }

                payload_lock = {
                    "sensor": "lock",
                    "value": 0,
                    "unit": "ON/OFF",
                    "sequence": msg_id,
                }

                res_temp = client.publish(TOPIC_TEMP, json.dumps(payload_temp), qos=1, retain=False)
                res_lock = client.publish(TOPIC_LOCK, json.dumps(payload_lock), qos=1, retain=False)

                if res_temp[0] != 0:
                    print("Failed to send temperature message")
                if res_lock[0] != 0:
                    print("Failed to send lock message")

                msg_id += 1
                last_other_time = now

            time.sleep(0.001)

    except KeyboardInterrupt:
        print("Stopping publisher...")

    finally:
        client.loop_stop()
        client.disconnect()

if __name__ == "__main__":
    main()
