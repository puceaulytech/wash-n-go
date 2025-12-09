#!/usr/bin/env python3
"""
Test script for NFC Service
Simulates NFC scans with various customer IDs
"""

import json
import os
from datetime import datetime

def load_bookings(bookings_file):
    """Load bookings from JSON file"""
    try:
        with open(bookings_file, 'r') as f:
            return json.load(f)
    except Exception as e:
        print(f"Error loading bookings: {e}")
        return None

def find_test_customers(bookings_file):
    """Find customers with pending reservations for testing"""
    data = load_bookings(bookings_file)
    if not data:
        return []
    
    bookings = data.get("bookings", {})
    current_time = datetime.now()
    
    test_customers = []
    
    for booking_id, booking in bookings.items():
        events = booking.get("events", [])
        
        for event in events:
            event_data = event.get("data", {})
            
            if (event_data.get("event_type") == "booking_created" and
                event_data.get("status") == "pending"):
                
                customer_id = event_data.get("customer_id")
                machine_id = event_data.get("machine_id")
                start_time_str = event_data.get("start_time")
                
                if start_time_str:
                    try:
                        start_time = datetime.fromisoformat(start_time_str)
                        
                        # Check if not already started
                        already_started = any(
                            e.get("data", {}).get("event_type") == "booking_started" and
                            e.get("data", {}).get("machine_id") == machine_id and
                            e.get("data", {}).get("customer_id") == customer_id
                            for e in events
                        )
                        
                        if not already_started:
                            test_customers.append({
                                "customer_id": customer_id,
                                "booking_id": booking_id,
                                "machine_id": machine_id,
                                "start_time": start_time_str,
                                "ready": current_time >= start_time,
                                "time_until_start": (start_time - current_time).total_seconds() if start_time > current_time else 0
                            })
                    except ValueError:
                        continue
    
    return test_customers

def main():
    bookings_file = "../booking/data/laundry-a/bookings.json"
    
    print("="*60)
    print("🧪 NFC SERVICE TEST HELPER")
    print("="*60)
    print()
    
    if not os.path.exists(bookings_file):
        print(f"❌ Bookings file not found: {bookings_file}")
        print("   Please ensure the booking service has created some bookings first.")
        return
    
    print(f"📂 Loading bookings from: {bookings_file}")
    test_customers = find_test_customers(bookings_file)
    
    if not test_customers:
        print("\n❌ No pending reservations found for testing")
        print("   Create some bookings first using the booking system")
        return
    
    print(f"\n✓ Found {len(test_customers)} pending reservation(s)\n")
    
    # Separate ready and not ready
    ready = [c for c in test_customers if c["ready"]]
    not_ready = [c for c in test_customers if not c["ready"]]
    
    if ready:
        print("✅ READY TO ACTIVATE (current time >= start_time):")
        print("-" * 60)
        for i, customer in enumerate(ready, 1):
            print(f"{i}. Customer ID: {customer['customer_id']}")
            print(f"   Booking ID: {customer['booking_id']}")
            print(f"   Machine ID: {customer['machine_id']}")
            print(f"   Start Time: {customer['start_time']}")
            print()
    
    if not_ready:
        print("⏳ NOT YET READY (start time in future):")
        print("-" * 60)
        for i, customer in enumerate(not_ready, 1):
            minutes_until = int(customer['time_until_start'] / 60)
            print(f"{i}. Customer ID: {customer['customer_id']}")
            print(f"   Booking ID: {customer['booking_id']}")
            print(f"   Machine ID: {customer['machine_id']}")
            print(f"   Start Time: {customer['start_time']}")
            print(f"   Time until start: {minutes_until} minutes")
            print()
    
    print("="*60)
    print("📝 TEST INSTRUCTIONS:")
    print("="*60)
    print("1. Run the NFC service: python nfc_service.py")
    print("2. Enter one of the customer IDs listed above")
    print("3. For READY customers, the booking should activate")
    print("4. For NOT READY customers, you'll get an error message")
    print()
    
    if ready:
        print("💡 TIP: Try this customer ID first:")
        print(f"   {ready[0]['customer_id']}")
        print()

if __name__ == "__main__":
    main()
