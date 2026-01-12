import time
import json
import random
import paho.mqtt.client as mqtt
from datetime import datetime, timedelta
import os

# Default configuration
DEFAULT_CONFIG = {
    "broker_host": "localhost",
    "broker_port": 1883,
    "topic_prefix": "washngo/laundry-a/bookings",
    "machine_id": "machine-a"
}

def load_config(config_path=None):
    """Load configuration from JSON file or use defaults"""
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
MACHINE_ID = config.get("machine_id", "machine-a")

# Topics for different booking events
TOPIC_BOOKING_CREATED = f"{TOPIC_PREFIX}/{MACHINE_ID}/created"
TOPIC_BOOKING_STARTED = f"{TOPIC_PREFIX}/{MACHINE_ID}/started"
TOPIC_BOOKING_COMPLETED = f"{TOPIC_PREFIX}/{MACHINE_ID}/completed"
TOPIC_BOOKING_CANCELLED = f"{TOPIC_PREFIX}/{MACHINE_ID}/cancelled"

CLIENT_ID = f"booking-publisher-{MACHINE_ID}"


class BookingGenerator:
    """Generates realistic booking data for a laundromat machine"""
    
    def __init__(self, machine_id):
        self.machine_id = machine_id
        self.booking_counter = 1000
        
        # Operating hours: 6 AM to 11 PM
        self.opening_hour = 6
        self.closing_hour = 23
        
        # Base price
        self.base_price = 3.50
    
    def generate_customer_id(self):
        return f"CUST{random.randint(1000, 9999)}"
    
    def generate_booking_for_day(self, target_date=None):
        if target_date is None:
            target_date = datetime.now().date()
        
        bookings = []
        
        num_bookings = random.randint(8, 15)
        
        current_time = datetime.combine(target_date, datetime.min.time()) + timedelta(hours=self.opening_hour)
        end_time = datetime.combine(target_date, datetime.min.time()) + timedelta(hours=self.closing_hour)
        
        for _ in range(num_bookings):
            # Check if we still have time left in the day
            remaining_minutes = int((end_time - current_time).total_seconds() / 60)
            
            if remaining_minutes <= 0:
                break
            
            # Generate a random start time within the remaining window
            random_minutes = random.randint(0, min(remaining_minutes, 120))  # Max 2 hours ahead
            start_time = current_time + timedelta(minutes=random_minutes)
            
            if start_time >= end_time:
                break
            
            booking = self.create_booking(start_time)
            bookings.append(booking)
            
            # Add spacing between bookings (30-60 minutes)
            current_time = start_time + timedelta(minutes=random.randint(30, 60))
        
        bookings.sort(key=lambda x: x['start_time'])
        
        return bookings
    
    def create_booking(self, start_time):
        self.booking_counter += 1
        
        price = round(self.base_price + random.uniform(-0.5, 1.0), 2)
        
        booking = {
            "booking_id": f"BK{self.booking_counter:06d}",
            "machine_id": self.machine_id,
            "customer_id": self.generate_customer_id(),
            "start_time": start_time.isoformat(),
            "price": price,
            "currency": "EUR",
            "payment_method": "card",
            "status": "pending",
            "created_at": (start_time - timedelta(hours=random.randint(1, 24))).isoformat()
        }
        
        return booking
    
    def get_booking_events(self, booking):
        events = []
        
        # Event 1: Booking Created
        created_event = {
            "event_type": "booking_created",
            "timestamp": booking["created_at"],
            "booking_id": booking["booking_id"],
            "machine_id": booking["machine_id"],
            "customer_id": booking["customer_id"],
            "start_time": booking["start_time"],
            "price": booking["price"],
            "currency": booking["currency"],
            "payment_method": booking["payment_method"],
            "status": "pending"
        }
        events.append(("created", created_event))
        
        # Event 2: Booking Started
        started_event = {
            "event_type": "booking_started",
            "timestamp": booking["start_time"],
            "booking_id": booking["booking_id"],
            "machine_id": booking["machine_id"],
            "customer_id": booking["customer_id"],
            "status": "active"
        }
        events.append(("started", started_event))
        
        # Event 3: Booking Completed (simplified - no cancellations)
        # Assume completion happens 45 minutes after start
        end_time = datetime.fromisoformat(booking["start_time"]) + timedelta(minutes=45)
        completed_event = {
            "event_type": "booking_completed",
            "timestamp": end_time.isoformat(),
            "booking_id": booking["booking_id"],
            "machine_id": booking["machine_id"],
            "customer_id": booking["customer_id"],
            "status": "completed"
        }
        events.append(("completed", completed_event))
        
        return events


def on_connect(client, userdata, flags, rc):

    if rc == 0:
        print(f"Connected to MQTT broker at {BROKER_HOST}:{BROKER_PORT}")
    else:
        print(f"Failed to connect, return code {rc}")


def on_publish(client, userdata, mid):

    pass  # Silent to avoid spam


def publish_booking_events(client, generator, target_date=None, realtime=False):
    bookings = generator.generate_booking_for_day(target_date)
    
    print(f"\n{'='*60}")
    print(f"Generated {len(bookings)} bookings for {target_date or datetime.now().date()}")
    print(f"Machine: {generator.machine_id}")
    print(f"{'='*60}\n")
    
    all_events = []
    for booking in bookings:
        events = generator.get_booking_events(booking)
        all_events.extend(events)
    
    # Sort all events by timestamp
    all_events.sort(key=lambda x: x[1]["timestamp"])
    
    if realtime:
        print("Publishing events in REALTIME mode (simulated time compression)...")
        publish_events_realtime(client, all_events)
    else:
        print("Publishing all events IMMEDIATELY...")
        publish_events_immediate(client, all_events)


def publish_events_immediate(client, events):
    for event_type, event_data in events:
        topic = get_topic_for_event(event_type)
        
        result = client.publish(topic, json.dumps(event_data), qos=1, retain=False)
        
        if result[0] == 0:
            print(f"✓ Published {event_type}: {event_data['booking_id']} at {event_data['timestamp']}")
        else:
            print(f"✗ Failed to publish {event_type}: {event_data['booking_id']}")
        
        # Small delay to avoid overwhelming the broker
        time.sleep(0.1)
    
    print(f"\n✓ Published {len(events)} events successfully!")


def publish_events_realtime(client, events):
    print("Note: Time is compressed - 1 hour = 1 second for simulation\n")
    
    start_time = datetime.fromisoformat(events[0][1]["timestamp"])
    real_start = time.time()
    
    for event_type, event_data in events:
        event_time = datetime.fromisoformat(event_data["timestamp"])
        
        # Calculate how long to wait (compressed time: 1 hour = 1 second)
        time_diff = (event_time - start_time).total_seconds()
        compressed_wait = time_diff / 3600  # 1 hour = 1 second
        
        # Wait until it's time to publish this event
        elapsed = time.time() - real_start
        wait_time = compressed_wait - elapsed
        
        if wait_time > 0:
            print(f"Waiting {wait_time:.2f}s until {event_time.strftime('%H:%M')}...")
            time.sleep(wait_time)
        
        # Publish the event
        topic = get_topic_for_event(event_type)
        result = client.publish(topic, json.dumps(event_data), qos=1, retain=False)
        
        if result[0] == 0:
            print(f"✓ [{event_time.strftime('%H:%M')}] {event_type}: {event_data['booking_id']}")
        else:
            print(f"✗ Failed to publish {event_type}: {event_data['booking_id']}")
    
    print(f"\n✓ Published {len(events)} events in realtime mode!")


def get_topic_for_event(event_type):
    if event_type == "created":
        return TOPIC_BOOKING_CREATED
    elif event_type == "started":
        return TOPIC_BOOKING_STARTED
    elif event_type == "completed":
        return TOPIC_BOOKING_COMPLETED
    elif event_type == "cancelled":
        return TOPIC_BOOKING_CANCELLED
    else:
        return f"{TOPIC_PREFIX}/{MACHINE_ID}/unknown"


def main():
    generator = BookingGenerator(MACHINE_ID)
    
    client = mqtt.Client(client_id=CLIENT_ID)
    client.on_connect = on_connect
    client.on_publish = on_publish
    
    print(f"Connecting to MQTT broker at {BROKER_HOST}:{BROKER_PORT}...")
    client.connect(BROKER_HOST, BROKER_PORT, keepalive=60)
    
    client.loop_start()
    
    try:
        time.sleep(2)
        
        publish_booking_events(client, generator, realtime=False)
        
        time.sleep(2)
        
    except KeyboardInterrupt:
        print("\nStopping booking publisher...")
    
    finally:
        client.loop_stop()
        client.disconnect()
        print("Disconnected from broker.")


if __name__ == "__main__":
    main()
