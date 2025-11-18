#include "DHT.h"

DHT temperature(2, DHT22); // Pin 2, DHT22 sensor

void setup() {
    Serial.begin(115200);
    temperature.begin();
}

void loop() {
    float temp = temperature.readTemperature();
    Serial.print("Temperature: ");
    Serial.print(temp);
    Serial.println(" °C");
    delay(2000);
}   