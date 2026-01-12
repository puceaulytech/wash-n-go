#!/usr/bin/env python3
"""
NFC Service for Wash N Go
Allows users to scan their NFC card with customer_id to check and activate reservations.
"""

import json
import os
from datetime import datetime
import paho.mqtt.client as mqtt
from typing import Optional, Dict, Any

# Default configuration
DEFAULT_CONFIG = {
    "broker_host": "localhost",
    "broker_port": 1883,
    "topic_prefix": "washngo/laundry-a/bookings",
    "bookings_file": "data/laundry-a/bookings.json",
    "laundry_id": "laundry-a"
}

def load_config(config_path=None):
    """Load configuration from file or use defaults"""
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
TOPIC_PREFIX = config.get("topic_prefix", "washngo/laundry-a/bookings")
BOOKINGS_FILE = config.get("bookings_file", "data/laundry-a/bookings.json")
LAUNDRY_ID = config.get("laundry_id", "laundry-a")


class NFCService:
    """NFC Service to handle customer check-ins"""
    
    def __init__(self, bookings_file: str, mqtt_client: mqtt.Client):
        self.bookings_file = bookings_file
        self.mqtt_client = mqtt_client
    
    def load_bookings(self) -> Dict[str, Any]:
        """Load bookings from JSON file"""
        try:
            if not os.path.exists(self.bookings_file):
                print(f"⚠ Bookings file not found: {self.bookings_file}")
                return {"bookings": {}}
            
            with open(self.bookings_file, 'r') as f:
                data = json.load(f)
                return data
        except Exception as e:
            print(f"✗ Error loading bookings: {e}")
            return {"bookings": {}}
    
    def find_pending_reservation(self, customer_id: str) -> Optional[Dict[str, Any]]:
        """
        Find a pending reservation for the customer where current time >= start_time
        
        Returns:
            Dictionary with booking details if found, None otherwise
        """
        bookings_data = self.load_bookings()
        bookings = bookings_data.get("bookings", {})
        
        current_time = datetime.now()
        
        for booking_id, booking in bookings.items():
            # Check if this booking has events for this customer
            events = booking.get("events", [])
            
            for event in events:
                event_data = event.get("data", {})
                
                # Check if this is a booking_created event for our customer
                if (event_data.get("customer_id") == customer_id and
                    event_data.get("event_type") == "booking_created" and
                    event_data.get("status") == "pending"):
                    
                    # Parse the start_time
                    start_time_str = event_data.get("start_time")
                    if not start_time_str:
                        continue
                    
                    try:
                        start_time = datetime.fromisoformat(start_time_str)
                        
                        # Check if current time is >= start_time
                        if current_time >= start_time:
                            # Check if this booking hasn't been started yet
                            # by looking for a booking_started event for this machine and customer
                            machine_id = event_data.get("machine_id")
                            already_started = any(
                                e.get("data", {}).get("event_type") == "booking_started" and
                                e.get("data", {}).get("machine_id") == machine_id and
                                e.get("data", {}).get("customer_id") == customer_id
                                for e in events
                            )
                            
                            if not already_started:
                                return {
                                    "booking_id": booking_id,
                                    "machine_id": machine_id,
                                    "customer_id": customer_id,
                                    "start_time": start_time_str,
                                    "price": event_data.get("price"),
                                    "currency": event_data.get("currency"),
                                    "payment_method": event_data.get("payment_method")
                                }
                    except ValueError as e:
                        print(f"⚠ Invalid start_time format: {start_time_str}")
                        continue
        
        return None
    
    def activate_booking(self, booking_info: Dict[str, Any]) -> bool:
        """
        Activate a booking by publishing a booking_started event to MQTT
        
        Args:
            booking_info: Dictionary containing booking details
            
        Returns:
            True if successful, False otherwise
        """
        try:
            machine_id = booking_info["machine_id"]
            topic = f"{TOPIC_PREFIX}/{machine_id}/started"
            
            # Create the booking_started event
            event_payload = {
                "event_type": "booking_started",
                "timestamp": datetime.now().isoformat(),
                "booking_id": booking_info["booking_id"],
                "machine_id": machine_id,
                "customer_id": booking_info["customer_id"],
                "status": "active"
            }
            
            # Publish to MQTT
            payload_json = json.dumps(event_payload)
            result = self.mqtt_client.publish(topic, payload_json, qos=1)
            
            if result.rc == mqtt.MQTT_ERR_SUCCESS:
                print(f"✓ Published booking_started event to {topic}")
                return True
            else:
                print(f"✗ Failed to publish event (rc={result.rc})")
                return False
                
        except Exception as e:
            print(f"✗ Error activating booking: {e}")
            return False
    
    def process_nfc_scan(self, customer_id: str) -> Dict[str, Any]:
        """
        Process an NFC scan for a customer
        
        Args:
            customer_id: The customer's ID from their NFC card
            
        Returns:
            Dictionary with result information
        """
        print(f"\n{'='*60}")
        print(f"🔍 Processing NFC scan for customer: {customer_id}")
        print(f"{'='*60}")
        
        # Find pending reservation
        reservation = self.find_pending_reservation(customer_id)
        
        if not reservation:
            print(f"✗ No pending reservation found for customer {customer_id}")
            print(f"  Current time: {datetime.now().isoformat()}")
            return {
                "success": False,
                "message": "No pending reservation found or start time not yet reached",
                "customer_id": customer_id
            }
        
        print(f"✓ Found pending reservation:")
        print(f"  - Booking ID: {reservation['booking_id']}")
        print(f"  - Machine ID: {reservation['machine_id']}")
        print(f"  - Start Time: {reservation['start_time']}")
        print(f"  - Price: {reservation['price']} {reservation['currency']}")
        
        # Activate the booking
        if self.activate_booking(reservation):
            print(f"✓ Booking activated successfully!")
            print(f"  Machine {reservation['machine_id']} is now ready to use")
            print(f"{'='*60}\n")
            
            return {
                "success": True,
                "message": "Booking activated successfully",
                "customer_id": customer_id,
                "machine_id": reservation['machine_id'],
                "booking_id": reservation['booking_id'],
                "start_time": reservation['start_time']
            }
        else:
            print(f"✗ Failed to activate booking")
            print(f"{'='*60}\n")
            
            return {
                "success": False,
                "message": "Failed to activate booking",
                "customer_id": customer_id,
                "machine_id": reservation['machine_id'],
                "booking_id": reservation['booking_id']
            }


def setup_mqtt_client() -> mqtt.Client:
    """Setup and connect MQTT client"""
    client = mqtt.Client(client_id="nfc-service")
    
    def on_connect(client, userdata, flags, rc):
        if rc == 0:
            print(f"✓ Connected to MQTT broker at {BROKER_HOST}:{BROKER_PORT}")
        else:
            print(f"✗ Connection failed (rc={rc})")
    
    client.on_connect = on_connect
    
    try:
        client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
        client.loop_start()
        return client
    except Exception as e:
        print(f"✗ Failed to connect to MQTT broker: {e}")
        raise


def main():
    """Main function - Interactive NFC service"""
    print("="*60)
    print("🚀 NFC SERVICE - WASH N GO")
    print("="*60)
    print(f"Broker: {BROKER_HOST}:{BROKER_PORT}")
    print(f"Topic Prefix: {TOPIC_PREFIX}")
    print(f"Bookings File: {BOOKINGS_FILE}")
    print(f"Laundry ID: {LAUNDRY_ID}")
    print("="*60)
    print()
    
    # Setup MQTT client
    try:
        mqtt_client = setup_mqtt_client()
    except Exception as e:
        print(f"✗ Cannot start service without MQTT connection")
        return
    
    # Create NFC service
    nfc_service = NFCService(BOOKINGS_FILE, mqtt_client)
    
    print("✓ NFC Service ready!")
    print("  Enter customer ID to scan NFC card")
    print("  Type 'quit' or 'exit' to stop\n")
    
    try:
        while True:
            customer_id = input("👤 Scan NFC Card (Customer ID): ").strip()
            
            if customer_id.lower() in ['quit', 'exit', 'q']:
                print("\n⏹ Stopping NFC service...")
                break
            
            if not customer_id:
                print("⚠ Please enter a valid customer ID\n")
                continue
            
            # Process the NFC scan
            result = nfc_service.process_nfc_scan(customer_id)
            
            # Display result to user
            if result["success"]:
                print(f"\n✅ SUCCESS!")
                print(f"   Machine ID: {result['machine_id']}")
                print(f"   You can now use the machine\n")
            else:
                print(f"\n❌ {result['message']}\n")
    
    except KeyboardInterrupt:
        print("\n\n⏹ Stopping NFC service...")
    finally:
        mqtt_client.loop_stop()
        mqtt_client.disconnect()
        print("✓ Disconnected from broker")
        print("✓ NFC Service stopped")


if __name__ == "__main__":
    main()
