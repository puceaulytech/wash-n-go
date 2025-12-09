import json
import time
import os
from datetime import datetime
import paho.mqtt.client as mqtt

# Default configuration
DEFAULT_CONFIG = {
    "broker_host": "localhost",
    "broker_port": 1883,
    "topic_prefix": "washngo/laundry-a/bookings",
    "storage_file": "bookings.json"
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

BROKER_HOST   = config.get("broker_host", "localhost")
BROKER_PORT   = config.get("broker_port", 1883)
TOPIC_PREFIX  = config.get("topic_prefix", "washngo/laundry-a/bookings")
STORAGE_FILE  = config.get("storage_file", "bookings.json")

# Subscribe to all booking events using wildcard
TOPIC_PATTERN = f"{TOPIC_PREFIX}/#"
CLIENT_ID     = "booking-subscriber"

# Ensure storage directory exists (if path includes directory)
storage_dir = os.path.dirname(STORAGE_FILE)
if storage_dir and not os.path.exists(storage_dir):
    os.makedirs(storage_dir, exist_ok=True)

class BookingDataStore:
    """Manages storage of booking data organized by booking ID"""
    
    def __init__(self, storage_file):
        self.storage_file = storage_file
        self.data = {
            "metadata": {
                "created_at": datetime.now().isoformat(),
                "last_updated": datetime.now().isoformat(),
                "total_events": 0,
                "event_types": {}
            },
            "bookings": {}
        }
        self.load_existing_data()
    
    def load_existing_data(self):
        """Load existing data from file if it exists"""
        if os.path.exists(self.storage_file):
            try:
                with open(self.storage_file, 'r') as f:
                    self.data = json.load(f)
                print(f"✓ Loaded existing data from {self.storage_file}")
                print(f"  - Total events: {self.data['metadata']['total_events']}")
                print(f"  - Total bookings: {len(self.data['bookings'])}")
            except Exception as e:
                print(f"⚠ Could not load existing data: {e}")
                print("  Starting with fresh data store")
    
    def add_event(self, topic, payload):
        """Add a new booking event to the data store"""
        try:
            event_data = json.loads(payload)
            
            event_type = event_data.get("event_type", "unknown")
            booking_id = event_data.get("booking_id", "unknown")
            timestamp = event_data.get("timestamp", datetime.now().isoformat())
            
            # Initialize booking entry if it doesn't exist
            if booking_id not in self.data["bookings"]:
                self.data["bookings"][booking_id] = {
                    "booking_id": booking_id,
                    "machine_id": event_data.get("machine_id", "unknown"),
                    "customer_id": event_data.get("customer_id", "unknown"),
                    "events": [],
                    "current_status": "unknown",
                    "created_at": timestamp
                }
            
            # Add the event to the booking's event history
            event_record = {
                "event_type": event_type,
                "timestamp": timestamp,
                "topic": topic,
                "data": event_data
            }
            
            self.data["bookings"][booking_id]["events"].append(event_record)
            self.data["bookings"][booking_id]["current_status"] = event_data.get("status", "unknown")
            self.data["bookings"][booking_id]["last_updated"] = timestamp
            
            # Update metadata
            self.data["metadata"]["total_events"] += 1
            self.data["metadata"]["last_updated"] = datetime.now().isoformat()
            
            # Track event types
            if event_type not in self.data["metadata"]["event_types"]:
                self.data["metadata"]["event_types"][event_type] = 0
            self.data["metadata"]["event_types"][event_type] += 1
            
            # Save to file
            self.save()
            
            return True
            
        except json.JSONDecodeError as e:
            print(f"✗ Failed to parse JSON: {e}")
            return False
        except Exception as e:
            print(f"✗ Error adding event: {e}")
            return False
    
    def save(self):
        """Save data to JSON file"""
        try:
            with open(self.storage_file, 'w') as f:
                json.dump(self.data, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"✗ Failed to save data: {e}")
            return False
    
    def get_statistics(self):
        """Get statistics about stored data"""
        stats = {
            "total_bookings": len(self.data["bookings"]),
            "total_events": self.data["metadata"]["total_events"],
            "event_types": self.data["metadata"]["event_types"],
            "bookings_by_status": {}
        }
        
        for booking in self.data["bookings"].values():
            status = booking["current_status"]
            if status not in stats["bookings_by_status"]:
                stats["bookings_by_status"][status] = 0
            stats["bookings_by_status"][status] += 1
        
        return stats


# Global data store instance
data_store = None


def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print(f"✓ Connected to MQTT broker at {BROKER_HOST}:{BROKER_PORT}")
        print(f"✓ Subscribing to: {TOPIC_PATTERN}")
        client.subscribe(TOPIC_PATTERN, qos=1)
    else:
        print(f"✗ Connection failed (rc={rc})")


def on_subscribe(client, userdata, mid, granted_qos):
    print(f"✓ Subscription confirmed (QoS: {granted_qos})")


def on_message(client, userdata, msg):
    """Handle incoming booking events"""
    global data_store
    
    try:
        payload = msg.payload.decode()
        event_data = json.loads(payload)
        
        # Store the event
        if data_store.add_event(msg.topic, payload):
            event_type = event_data.get('event_type', 'unknown')
            booking_id = event_data.get('booking_id', 'unknown')
            timestamp = event_data.get('timestamp', 'N/A')
            print(f"✓ [{event_type}] {booking_id} - {timestamp}")
        else:
            print("✗ Failed to store event")
            
    except json.JSONDecodeError as e:
        print(f"⚠ Invalid JSON: {e}")
    except Exception as e:
        print(f"✗ Error processing message: {e}")


def print_statistics():
    """Print current statistics"""
    global data_store
    
    stats = data_store.get_statistics()
    
    print(f"\n{'='*60}")
    print("📊 STATISTICS")
    print(f"{'='*60}")
    print(f"Total Bookings: {stats['total_bookings']}")
    print(f"Total Events: {stats['total_events']}")
    print(f"\nEvent Types:")
    for event_type, count in stats['event_types'].items():
        print(f"  - {event_type}: {count}")
    print(f"\nBookings by Status:")
    for status, count in stats['bookings_by_status'].items():
        print(f"  - {status}: {count}")
    print(f"\nData saved to: {STORAGE_FILE}")
    print(f"{'='*60}\n")


def main():
    global data_store
    
    print("="*60)
    print("🚀 BOOKING DATA SUBSCRIBER")
    print("="*60)
    print(f"Broker: {BROKER_HOST}:{BROKER_PORT}")
    print(f"Topic: {TOPIC_PATTERN}")
    print(f"Storage: {STORAGE_FILE}")
    print("="*60)
    print()
    
    # Initialize data store
    data_store = BookingDataStore(STORAGE_FILE)
    
    client = mqtt.Client(client_id=CLIENT_ID)
    client.on_connect = on_connect
    client.on_subscribe = on_subscribe
    client.on_message = on_message
    
    print(f"Connecting to {BROKER_HOST}:{BROKER_PORT}...")
    try:
        client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
    except Exception as e:
        print(f"✗ Failed to connect: {e}")
        return
    
    client.loop_start()
    
    try:
        print("✓ Subscriber running. Press Ctrl+C to stop.\n")
        
        last_stats_time = time.time()
        stats_interval = 30  # Print stats every 30 seconds
        
        while True:
            time.sleep(1)
            
            if time.time() - last_stats_time >= stats_interval:
                print_statistics()
                last_stats_time = time.time()
                
    except KeyboardInterrupt:
        print("\n\n⏹ Stopping subscriber...")
        print_statistics()
    finally:
        client.loop_stop()
        client.disconnect()
        print("✓ Disconnected from broker")

if __name__ == "__main__":
    main()
