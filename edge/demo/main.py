import asyncio
from typing import Dict, List, Optional
import aiohttp

import machines
from machines import WashingMachineManager

API_BASE_URL = "http://localhost:8080/api"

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

    await machine.unlock_door()
    
    print(f"\nStarting cycle on {machine.name}...")
    success = await machine.start_cycle()
    
    if success:
        print(f"✓ Washing cycle started successfully on Machine {machine_id}!")
    else:
        print(f"✗ Failed to start washing cycle.")


async def enable_logging_temporarily():
    """Enable logging for 10 seconds"""
    print("\n📊 Enabling logs for 10 seconds...\n")
    machines.LOGGING_ENABLED = True
    await asyncio.sleep(10)
    machines.LOGGING_ENABLED = False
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
