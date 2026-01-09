#include "LCM2060.h"

LCM2060 imu;

void setup() {
  Serial.begin(115200);
  while (!Serial)
    ;

  if (!imu.begin()) {
    Serial.println("Failed to initialize LCM2060 IMU!");
    while (1)
      ;
  }

  Serial.println("LCM2060 IMU initialized successfully.");
}

void loop() {
  // Add code here to read data from the IMU and print it to the Serial Monitor
}