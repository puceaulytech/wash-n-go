#include <BLE2902.h>
#include <BLEDevice.h>
#include <BLEServer.h>
#include <BLEUtils.h>

#define SERVICE_UUID "4fafc201-1fb5-459e-8fcc-c5c9c331914b"
#define TEMP_CHAR_UUID "beb5483e-36e1-4688-b7f5-ea07361b26a8"
#define SPEED_CHAR_UUID "beb5483e-36e1-4688-b7f5-ea07361b26a9"
#define DOOR_CHAR_UUID "beb5483e-36e1-4688-b7f5-ea07361b26aa"
#define CYCLE_CHAR_UUID "beb5483e-36e1-4688-b7f5-ea07361b26ab"
#define LOCK_CMD_CHAR_UUID "beb5483e-36e1-4688-b7f5-ea07361b26ac"
#define START_CMD_CHAR_UUID "beb5483e-36e1-4688-b7f5-ea07361b26ad"

#define LED_PIN 25

BLEServer* pServer = NULL;
BLECharacteristic* pTempChar = NULL;
BLECharacteristic* pSpeedChar = NULL;
BLECharacteristic* pDoorChar = NULL;
BLECharacteristic* pCycleChar = NULL;
BLECharacteristic* pLockCmdChar = NULL;
BLECharacteristic* pStartCmdChar = NULL;

bool deviceConnected = false;
bool oldDeviceConnected = false;

// Sensor data
uint16_t waterTemp = 0;     // Temperature in Celsius * 10 (e.g., 255 = 25.5°C)
uint16_t rotationSpeed = 0; // RPM
uint8_t doorOpen = 1;       // 0 = closed, 1 = open
uint8_t cycleActive = 0;    // 0 = inactive, 1 = active
uint8_t doorLocked = 0;     // 0 = unlocked, 1 = locked
uint8_t requestedStart = 0;

// Simulation state
bool cycleRunning = false;
unsigned long cycleStartTime = 0;
const unsigned long CYCLE_DURATION = 120000; // 2 minutes cycle duration
const unsigned long TEMP_RISE_TIME = 30000;  // 30 seconds to reach peak temp
const unsigned long RPM_RISE_TIME = 60000;   // 60 seconds to reach peak RPM

class MyServerCallbacks : public BLEServerCallbacks {
  void onConnect(BLEServer* pServer) {
    deviceConnected = true;
    Serial.println("Client connected");
  };

  void onDisconnect(BLEServer* pServer) {
    deviceConnected = false;
    Serial.println("Client disconnected");
  }
};

class LockCommandCallbacks : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic* pCharacteristic) {
    String value = pCharacteristic->getValue();

    if (value.length() > 0) {
      uint8_t command = value[0];

      if (command == 1) {
        doorLocked = 1;
        Serial.println("Door LOCKED");
      } else if (command == 0) {
        doorLocked = 0;
        Serial.println("Door UNLOCKED");
      }
    }
  }
};

class StartCommandCallbacks : public BLECharacteristicCallbacks {
  void onWrite(BLECharacteristic* pCharacteristic) {
    String value = pCharacteristic->getValue();

    if (value.length() > 0) {
      uint8_t command = value[0];

      if (!cycleRunning) {
        requestedStart = 1;
        Serial.println("Queued cycle start");
      }
    }
  }
};

void startCycle() {
  if (!cycleRunning) {
    cycleRunning = true;
    cycleStartTime = millis();
    doorOpen = 0;    // Close door
    cycleActive = 1; // Activate cycle
    Serial.println("=== CYCLE STARTED ===");
  }
}

void stopCycle() {
  if (cycleRunning) {
    cycleRunning = false;
    doorOpen = 1;                 // Open door
    cycleActive = 0;              // Deactivate cycle
    doorLocked = 0;               // Unlock door
    rotationSpeed = 0;            // Stop rotation
    waterTemp = random(140, 180); // Cool down to 14-18°C
    Serial.println("=== CYCLE COMPLETED ===");
  }
}

void updateSimulation() {
  if (!cycleRunning) {
    // Idle state: door open, no rotation, cool temp
    doorOpen = 1;
    cycleActive = 0;
    rotationSpeed = 0;
    waterTemp = random(140, 180); // 14.0°C to 18.0°C
    return;
  }

  unsigned long elapsed = millis() - cycleStartTime;

  // Check if cycle should end
  if (elapsed >= CYCLE_DURATION) {
    stopCycle();
    return;
  }

  // Door stays closed during cycle
  doorOpen = 0;
  cycleActive = 1;

  // Temperature simulation (reaches 40°C in 30 seconds)
  float tempProgress = min(1.0f, (float)elapsed / TEMP_RISE_TIME);
  float targetTemp = 140 + (400 - 140) * tempProgress; // 14°C to 40°C
  float tempNoise = random(-20, 20);                   // ±2.0°C noise
  waterTemp = (uint16_t)(targetTemp + tempNoise);
  waterTemp = constrain(waterTemp, 140, 420); // Keep in reasonable range

  // RPM simulation (reaches 1400 RPM in 60 seconds)
  float rpmProgress = min(1.0f, (float)elapsed / RPM_RISE_TIME);
  // Use ease-out curve for more realistic acceleration
  rpmProgress = 1.0f - pow(1.0f - rpmProgress, 2.0f);
  float targetRPM = 1400 * rpmProgress; // 0 to 1400 RPM
  float rpmNoise = random(-50, 50);     // ±50 RPM noise
  rotationSpeed = (uint16_t)(targetRPM + rpmNoise);
  rotationSpeed = constrain(rotationSpeed, 0, 1500);
}

void setup() {
  Serial.begin(115200);

  pinMode(LED_PIN, OUTPUT);

  Serial.println("Starting BLE Washing Machine Server...");

  // Create BLE Device
  BLEDevice::init("WashingMachine_1");

  // Create BLE Server
  pServer = BLEDevice::createServer();
  pServer->setCallbacks(new MyServerCallbacks());

  // Create BLE Service
  BLEService* pService = pServer->createService(BLEUUID(SERVICE_UUID), 25);

  // Temperature Characteristic (READ + NOTIFY)
  pTempChar = pService->createCharacteristic(
      TEMP_CHAR_UUID,
      BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_NOTIFY);
  pTempChar->addDescriptor(new BLE2902());

  // Rotation Speed Characteristic (READ + NOTIFY)
  pSpeedChar = pService->createCharacteristic(
      SPEED_CHAR_UUID,
      BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_NOTIFY);
  pSpeedChar->addDescriptor(new BLE2902());

  // Door Status Characteristic (READ + NOTIFY)
  pDoorChar = pService->createCharacteristic(
      DOOR_CHAR_UUID,
      BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_NOTIFY);
  pDoorChar->addDescriptor(new BLE2902());

  // Cycle Status Characteristic (READ + NOTIFY)
  pCycleChar = pService->createCharacteristic(
      CYCLE_CHAR_UUID,
      BLECharacteristic::PROPERTY_READ | BLECharacteristic::PROPERTY_NOTIFY);
  pCycleChar->addDescriptor(new BLE2902());

  // Lock Command Characteristic (WRITE)
  pLockCmdChar = pService->createCharacteristic(
      LOCK_CMD_CHAR_UUID, BLECharacteristic::PROPERTY_WRITE);
  pLockCmdChar->setCallbacks(new LockCommandCallbacks());

  // Start Command Characteristic (WRITE)
  pStartCmdChar = pService->createCharacteristic(
      START_CMD_CHAR_UUID, BLECharacteristic::PROPERTY_WRITE);
  pStartCmdChar->setCallbacks(new StartCommandCallbacks());

  pService->start();

  // Start advertising
  BLEAdvertising* pAdvertising = BLEDevice::getAdvertising();
  pAdvertising->addServiceUUID(SERVICE_UUID);
  pAdvertising->setScanResponse(false);
  pAdvertising->setMinPreferred(0x0);
  BLEDevice::startAdvertising();

  Serial.println("BLE Server is now advertising...");
  Serial.println("Press button to start wash cycle");
}

void loop() {
  if (requestedStart) {
    requestedStart = 0;
    startCycle();
  }

  updateSimulation();

  // Update characteristics if device is connected
  static unsigned long lastBLEUpdate = 0;
  if (millis() - lastBLEUpdate > 500) {
    lastBLEUpdate = millis();

    if (deviceConnected) {
      pTempChar->setValue((uint8_t*)&waterTemp, 2);
      pTempChar->notify();

      pSpeedChar->setValue((uint8_t*)&rotationSpeed, 2);
      pSpeedChar->notify();

      pDoorChar->setValue(&doorOpen, 1);
      pDoorChar->notify();

      pCycleChar->setValue(&cycleActive, 1);
      pCycleChar->notify();

      Serial.printf("Temp: %.1f°C, Speed: %d RPM, Door: %s, Cycle: %s\n",
                    waterTemp / 10.0, rotationSpeed,
                    doorOpen ? "OPEN" : "CLOSED",
                    cycleActive ? "ACTIVE" : "INACTIVE");
    }
  }

  // Handle disconnection
  if (!deviceConnected && oldDeviceConnected) {
    delay(500);
    pServer->startAdvertising();
    Serial.println("Start advertising again");
    oldDeviceConnected = deviceConnected;
  }

  // Handle connection
  if (deviceConnected && !oldDeviceConnected) {
    oldDeviceConnected = deviceConnected;
  }

  digitalWrite(LED_PIN, doorLocked ? HIGH : LOW);
}
