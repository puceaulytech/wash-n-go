import asyncio
import struct
from bleak import BleakScanner, BleakClient
from typing import Dict, List, Callable, Optional
import paho.mqtt.client as mqtt
import re
import aiohttp
from datetime import datetime

MQTT_BROKER = "localhost"
MQTT_PORT = 1884
LAUNDRY_API_KEY = "secure_key"
LAUNDRY_ID = 1
API_BASE_URL = "http://localhost:8080/api"

# Global logging flag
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
        self._setup_mqtt()
    
    def _setup_mqtt(self):
        """Setup MQTT client connection"""
        self.mqtt_client = mqtt.Client()
        
        # MQTT callbacks
        self.mqtt_client.on_connect = self._on_mqtt_connect
        self.mqtt_client.on_disconnect = self._on_mqtt_disconnect
        
        try:
            self.mqtt_client.connect(MQTT_BROKER, MQTT_PORT, 60)
            self.mqtt_client.loop_start()
            print(f"✓ MQTT client connected to {MQTT_BROKER}:{MQTT_PORT}")
        except Exception as e:
            print(f"✗ Failed to connect to MQTT broker: {e}")
    
    def _on_mqtt_connect(self, client, userdata, flags, rc):
        if rc == 0:
            print("✓ MQTT connection successful")
        else:
            print(f"✗ MQTT connection failed with code {rc}")
    
    def _on_mqtt_disconnect(self, client, userdata, rc):
        if rc != 0:
            print(f"⚠ Unexpected MQTT disconnection (code {rc})")
    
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


async def get_users() -> List[Dict]:
    """Fetch all users from the API"""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{API_BASE_URL}/users") as response:
                if response.status == 200:
                    return await response.json()
                else:
                    print(f"✗ Failed to fetch users: HTTP {response.status}")
                    return []
    except Exception as e:
        print(f"✗ Error fetching users: {e}")
        return []


async def get_active_bookings(user_id: int) -> Optional[Dict]:
    """Fetch active bookings for a user"""
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(f"{API_BASE_URL}/users/{user_id}/bookings/active") as response:
                if response.status == 200:
                    return await response.json()
                else:
                    print(f"✗ Failed to fetch bookings: HTTP {response.status}")
                    return None
    except Exception as e:
        print(f"✗ Error fetching bookings: {e}")
        return None


async def authenticate_user() -> Optional[Dict]:
    """Authenticate user by email"""
    email = await asyncio.to_thread(input, "Enter your email: ")
    
    print("Fetching users...")
    users = await get_users()
    
    # Find user by email
    user = next((u for u in users if u.get('email') == email), None)
    
    if user:
        print(f"\n✓ Authentication successful!")
        print(f"Welcome, {user['name']}!")
        return user
    else:
        print(f"✗ User with email '{email}' not found.")
        return None


async def handle_booking_flow(user: Dict, manager: WashingMachineManager):
    """Handle the complete booking flow: check bookings, payment, start cycle"""
    print(f"\nChecking active bookings for {user['name']}...")
    
    booking_data = await get_active_bookings(user['id'])
    
    if not booking_data or not booking_data.get('activeBookings'):
        print("✗ No active bookings found.")
        return
    
    # Get the first booking
    booking = booking_data['activeBookings'][0]
    machine_id = booking['machineId']
    
    print(f"\n✓ Active booking found!")
    print(f"  Booking ID: {booking['id']}")
    print(f"  Machine ID: {machine_id}")
    print(f"  Machine Type: {booking['machine']['type']}")
    print(f"  Start: {booking['start']}")
    print(f"  End: {booking['end']}")
    print(f"  Price: €{booking['machine']['cyclePrice']}")
    print(f"  State: {booking['state']}")
    
    # Ask for payment
    payment = await asyncio.to_thread(input, "\nProceed with payment? (y/n): ")
    
    if payment.lower() != 'y':
        print("Payment cancelled.")
        return
    
    print("✓ Payment successful!")
    
    # Find the machine and start cycle
    machine = manager.get_machine_by_id(machine_id)
    
    if not machine:
        print(f"✗ Machine with ID {machine_id} not found in connected machines.")
        return
    
    if not machine.connected:
        print(f"✗ Machine {machine.name} is not connected.")
        return
    
    print(f"\nStarting cycle on {machine.name}...")
    success = await machine.start_cycle()
    
    if success:
        print(f"✓ Washing cycle started successfully on Machine {machine_id}!")
    else:
        print(f"✗ Failed to start washing cycle.")


async def enable_logging_temporarily():
    """Enable logging for 10 seconds"""
    global LOGGING_ENABLED
    print("\n📊 Enabling logs for 10 seconds...\n")
    LOGGING_ENABLED = True
    await asyncio.sleep(10)
    LOGGING_ENABLED = False
    print("\n📊 Logging disabled.\n")


async def user_menu(manager: WashingMachineManager):
    """Interactive user menu"""
    authenticated_user = None
    
    while True:
        print("\n" + "="*50)
        print("Washing Machine Control System")
        print("="*50)
        print("1. View logs (10 seconds)")
        print("2. Authenticate")
        print("3. Exit")
        print("="*50)
        
        choice = await asyncio.to_thread(input, "Select an option: ")
        
        if choice == '1':
            await enable_logging_temporarily()
        
        elif choice == '2':
            authenticated_user = await authenticate_user()
            
            if authenticated_user:
                await handle_booking_flow(authenticated_user, manager)
        
        elif choice == '3':
            print("\nExiting...")
            break
        
        else:
            print("Invalid option. Please try again.")


async def main():
    manager = WashingMachineManager()
    
    # Scan for devices
    await manager.scan(timeout=5.0)
    
    # Connect to all found devices
    await manager.connect_all()
    
    try:
        print("\nSystem ready. Sensors running in background...\n")
        
        # Run user menu
        await user_menu(manager)
        
    except KeyboardInterrupt:
        print("\n\nShutting down...")
    finally:
        await manager.disconnect_all()
        manager.stop_mqtt()


if __name__ == "__main__":
    asyncio.run(main())
