import asyncio
import struct
import re
from typing import Dict, List, Optional

from bleak import BleakScanner, BleakClient
import paho.mqtt.client as mqtt

MQTT_BROKER = "localhost"
MQTT_PORT = 1884
LAUNDRY_API_KEY = "secure_key"
LAUNDRY_ID = 1

LOGGING_ENABLED = False

SERVICE_UUID = "4fafc201-1fb5-459e-8fcc-c5c9c331914b"
TEMP_CHAR_UUID = "beb5483e-36e1-4688-b7f5-ea07361b26a8"
SPEED_CHAR_UUID = "beb5483e-36e1-4688-b7f5-ea07361b26a9"
DOOR_CHAR_UUID = "beb5483e-36e1-4688-b7f5-ea07361b26aa"
CYCLE_CHAR_UUID = "beb5483e-36e1-4688-b7f5-ea07361b26ab"
LOCK_CMD_CHAR_UUID = "beb5483e-36e1-4688-b7f5-ea07361b26ac"
START_CMD_CHAR_UUID = "beb5483e-36e1-4688-b7f5-ea07361b26ad"

class WashingMachine:
    """Represents a single washing machine BLE connection"""
    
    def __init__(self, address: str, name: str, mqtt_client=None):
        self.address = address
        self.name = name
        self.mqtt_client = mqtt_client
        self.client: BleakClient = None
        self.connected = False
        
        self.machine_id = self._extract_machine_id(name)
        
        # Sensor data
        self.water_temp = 0.0
        self.rotation_speed = 0
        self.door_open = False
        self.cycle_active = False
        self.door_locked = False
        
    def _extract_machine_id(self, name: str) -> int:
        """Extract machine ID from device name"""
        match = re.search(r'WashingMachine_(\d+)', name)
        if match:
            return int(match.group(1))
        return 0
    
    def _publish_mqtt(self):
        """Publish current sensor data to MQTT"""
        if not self.mqtt_client or not self.machine_id:
            return
        
        # topic: /API_KEY/laundro_X_washing_Y/attrs
        topic = f"/{LAUNDRY_API_KEY}/laundro_{LAUNDRY_ID}_washing_{self.machine_id}/attrs"
        
        message = (
            f"working|{str(self.cycle_active).lower()}#"
            f"door|{str(self.door_open).lower()}#"
            f"t|{self.water_temp}#"
            f"rpm|{self.rotation_speed}"
        )
        
        try:
            self.mqtt_client.publish(topic, message)
            if LOGGING_ENABLED:
                print(f"📤 [{self.name}] Published to MQTT: {message}")
        except Exception as e:
            print(f"✗ [{self.name}] MQTT publish failed: {e}")
    
    async def connect(self):
        """Connect to the washing machine"""
        try:
            self.client = BleakClient(self.address)
            await self.client.connect()
            self.connected = True
            print(f"✓ Connected to {self.name} ({self.address}) - Machine ID: {self.machine_id}")
            
            # Subscribe to notifications
            await self.client.start_notify(TEMP_CHAR_UUID, self._temp_callback)
            await self.client.start_notify(SPEED_CHAR_UUID, self._speed_callback)
            await self.client.start_notify(DOOR_CHAR_UUID, self._door_callback)
            await self.client.start_notify(CYCLE_CHAR_UUID, self._cycle_callback)
            
            return True
        except Exception as e:
            print(f"✗ Failed to connect to {self.name}: {e}")
            self.connected = False
            return False
    
    async def disconnect(self):
        """Disconnect from the washing machine"""
        if self.client and self.connected:
            await self.client.disconnect()
            self.connected = False
            print(f"✓ Disconnected from {self.name}")
    
    def _temp_callback(self, sender, data: bytearray):
        """Handle temperature notifications"""
        temp_raw = struct.unpack('<H', data)[0]  # Little-endian uint16
        self.water_temp = temp_raw / 10.0
        if LOGGING_ENABLED:
            print(f"[{self.name}] Temperature: {self.water_temp}°C")
        self._publish_mqtt()
    
    def _speed_callback(self, sender, data: bytearray):
        """Handle rotation speed notifications"""
        self.rotation_speed = struct.unpack('<H', data)[0]
        if LOGGING_ENABLED:
            print(f"[{self.name}] Speed: {self.rotation_speed} RPM")
        self._publish_mqtt()
    
    def _door_callback(self, sender, data: bytearray):
        """Handle door status notifications"""
        self.door_open = bool(data[0])
        if LOGGING_ENABLED:
            print(f"[{self.name}] Door: {'OPEN' if self.door_open else 'CLOSED'}")
        self._publish_mqtt()
    
    def _cycle_callback(self, sender, data: bytearray):
        """Handle cycle status notifications"""
        self.cycle_active = bool(data[0])
        if LOGGING_ENABLED:
            print(f"[{self.name}] Cycle: {'ACTIVE' if self.cycle_active else 'INACTIVE'}")
        self._publish_mqtt()
    
    async def lock_door(self):
        """Send command to lock the door"""
        if not self.connected:
            print(f"✗ Not connected to {self.name}")
            return False
        
        try:
            await self.client.write_gatt_char(LOCK_CMD_CHAR_UUID, bytearray([1]))
            self.door_locked = True
            print(f"✓ [{self.name}] Door LOCKED")
            return True
        except Exception as e:
            print(f"✗ [{self.name}] Failed to lock door: {e}")
            return False
    
    async def unlock_door(self):
        """Send command to unlock the door"""
        if not self.connected:
            print(f"✗ Not connected to {self.name}")
            return False
        
        try:
            await self.client.write_gatt_char(LOCK_CMD_CHAR_UUID, bytearray([0]))
            self.door_locked = False
            print(f"✓ [{self.name}] Door UNLOCKED")
            return True
        except Exception as e:
            print(f"✗ [{self.name}] Failed to unlock door: {e}")
            return False

    async def start_cycle(self):
        """Send command to start washing cycle"""
        if not self.connected:
            print(f"✗ Not connected to {self.name}")
            return False
        
        try:
            await self.client.write_gatt_char(START_CMD_CHAR_UUID, bytearray([0]))
            print(f"✓ [{self.name}] Cycle started")
            return True
        except Exception as e:
            print(f"✗ [{self.name}] Failed to start cycle: {e}")
            return False
    
    async def read_all_sensors(self):
        """Manually read all sensor values (in addition to notifications)"""
        if not self.connected:
            print(f"✗ Not connected to {self.name}")
            return None
        
        try:
            # Read temperature
            temp_data = await self.client.read_gatt_char(TEMP_CHAR_UUID)
            temp_raw = struct.unpack('<H', temp_data)[0]
            self.water_temp = temp_raw / 10.0
            
            # Read speed
            speed_data = await self.client.read_gatt_char(SPEED_CHAR_UUID)
            self.rotation_speed = struct.unpack('<H', speed_data)[0]
            
            # Read door status
            door_data = await self.client.read_gatt_char(DOOR_CHAR_UUID)
            self.door_open = bool(door_data[0])
            
            # Read cycle status
            cycle_data = await self.client.read_gatt_char(CYCLE_CHAR_UUID)
            self.cycle_active = bool(cycle_data[0])
            
            # Publish to MQTT after reading all sensors
            self._publish_mqtt()
            
            return {
                'temperature': self.water_temp,
                'speed': self.rotation_speed,
                'door_open': self.door_open,
                'cycle_active': self.cycle_active
            }
        except Exception as e:
            print(f"✗ [{self.name}] Failed to read sensors: {e}")
            return None
    
    def get_status(self) -> Dict:
        """Get current status of all sensors"""
        return {
            'name': self.name,
            'address': self.address,
            'machine_id': self.machine_id,
            'connected': self.connected,
            'temperature': self.water_temp,
            'speed': self.rotation_speed,
            'door_open': self.door_open,
            'cycle_active': self.cycle_active,
            'door_locked': self.door_locked
        }


class WashingMachineManager:
    """Manages multiple washing machine connections and MQTT communication"""
    
    def __init__(self):
        self.machines: Dict[str, WashingMachine] = {}
        self.mqtt_client = None
        self.loop = asyncio.get_running_loop()
        self._setup_mqtt()
    
    def _setup_mqtt(self):
        """Setup MQTT client connection"""
        self.mqtt_client = mqtt.Client()
        
        # MQTT callbacks
        self.mqtt_client.on_connect = self._on_mqtt_connect
        self.mqtt_client.on_disconnect = self._on_mqtt_disconnect
        self.mqtt_client.on_message = self._on_mqtt_message
        
        try:
            self.mqtt_client.connect(MQTT_BROKER, MQTT_PORT, 60)
            self.mqtt_client.loop_start()
            print(f"✓ MQTT client connected to {MQTT_BROKER}:{MQTT_PORT}")
        except Exception as e:
            print(f"✗ Failed to connect to MQTT broker: {e}")
    
    def _on_mqtt_connect(self, client, userdata, flags, rc):
        if rc == 0:
            print("✓ MQTT connection successful")
            # Subscribe to command topics for all connected machines
            self._subscribe_to_all_machines()
        else:
            print(f"✗ MQTT connection failed with code {rc}")
    
    def _on_mqtt_disconnect(self, client, userdata, rc):
        if rc != 0:
            print(f"⚠ Unexpected MQTT disconnection (code {rc})")
    
    def _on_mqtt_message(self, client, userdata, msg):
        """Handle incoming MQTT messages"""
        topic = msg.topic
        payload = msg.payload.decode('utf-8')
        
        if LOGGING_ENABLED:
            print(f"📥 MQTT Message received on {topic}: {payload}")
        
        # Parse topic to extract machine ID
        # Expected format: /secure_key/washing_X/cmd
        match = re.search(r'/washing_(\d+)/cmd', topic)
        if not match:
            return
        
        machine_id = int(match.group(1))
        
        # Parse payload: expected format "washing_X@lock|"
        if '@lock|' in payload:
            print(f"🔒 Lock command received for Machine {machine_id}")
            # Find the machine and lock it
            machine = self.get_machine_by_id(machine_id)
            if machine and machine.connected:
                asyncio.run_coroutine_threadsafe(
                    machine.lock_door(),
                    self.loop
                )
            else:
                print(f"✗ Machine {machine_id} not found or not connected")
    
    def _subscribe_to_all_machines(self):
        """Subscribe to MQTT command topics for all machines"""
        for machine in self.machines.values():
            if machine.machine_id:
                topic = f"/{LAUNDRY_API_KEY}/washing_{machine.machine_id}/cmd"
                self.mqtt_client.subscribe(topic)
                print(f"📡 Subscribed to: {topic}")
    
    async def scan(self, timeout: float = 5.0) -> List[str]:
        print(f"Scanning for washing machines (timeout: {timeout}s)...")
        
        devices = await BleakScanner.discover(timeout=timeout)
        found_machines = []
        
        for device in devices:
            # Look for devices with "WashingMachine" in the name
            if device.name and "WashingMachine" in device.name:
                print(f"Found: {device.name} ({device.address})")
                found_machines.append(device.address)
                
                # Add to manager if not already present
                if device.address not in self.machines:
                    self.machines[device.address] = WashingMachine(
                        device.address, device.name, self.mqtt_client
                    )
        
        if not found_machines:
            print("No washing machines found.")
        
        return found_machines
    
    async def connect_all(self):
        tasks = [machine.connect() for machine in self.machines.values()]
        results = await asyncio.gather(*tasks)
        
        connected_count = sum(results)
        print(f"\n✓ Connected to {connected_count}/{len(self.machines)} machines\n")
        
        # Subscribe to MQTT command topics after connecting
        self._subscribe_to_all_machines()
    
    async def disconnect_all(self):
        tasks = [machine.disconnect() for machine in self.machines.values() 
                 if machine.connected]
        await asyncio.gather(*tasks)
    
    def stop_mqtt(self):
        if self.mqtt_client:
            self.mqtt_client.loop_stop()
            self.mqtt_client.disconnect()
            print("✓ MQTT client disconnected")
    
    def get_machine(self, address: str) -> WashingMachine:
        return self.machines.get(address)
    
    def get_machine_by_id(self, machine_id: int) -> Optional[WashingMachine]:
        """Find a machine by its ID extracted from the name"""
        for machine in self.machines.values():
            if machine.machine_id == machine_id:
                return machine
        return None
    
    def get_all_status(self) -> List[Dict]:
        return [machine.get_status() for machine in self.machines.values()]
