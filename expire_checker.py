import time
import requests
import schedule
from datetime import datetime

API_URL = "http://127.0.0.1:5000/api/expire_pending_auctions"

def check_and_expire():
    """Check for pending auctions older than 15 minutes and expire them"""
    try:
        print(f"[{datetime.now().strftime('%H:%M:%S')}]  Checking for expired pending auctions...")
        response = requests.post(API_URL, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            if data.get('status') == 'success':
                count = data.get('count', 0)
                if count > 0:
                    print(f" Expired {count} pending auction(s)")
                else:
                    print("✓ No pending auctions to expire")
        else:
            print(f" Error: Status code {response.status_code}")
            
    except requests.exceptions.ConnectionError:
        print("Cannot connect to Flask server. Make sure it's running on port 5000")
    except requests.exceptions.Timeout:
        print(" Request timeout")
    except Exception as e:
        print(f"Error: {e}")

def main():
    print("=" * 70)
    print(" AUCTION EXPIRY CHECKER STARTED")
    print("=" * 70)
    print("This script checks every 2 minutes for PENDING auctions that are")
    print("older than 15 minutes and marks them as expired.")
    print("")
    print("NOTE: This only affects PENDING auctions (not started by seller).")
    print("      Active auctions expire automatically based on their end_date.")
    print("")
    print(" Make sure Flask server is running on http://127.0.0.1:5000")
    print("=" * 70)
    print("")
    
    # Run immediately on start
    check_and_expire()
    
    # Schedule to run every 2 minutes
    schedule.every(2).minutes.do(check_and_expire)
    
    print("\n✓ Scheduler running. Press Ctrl+C to stop.\n")
    
    # Keep running
    try:
        while True:
            schedule.run_pending()
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\n Expiry checker stopped.")

if __name__ == "__main__":
    # Install schedule if not present
    try:
        import schedule
    except ImportError:
        print("Installing required package 'schedule'...")
        import subprocess
        subprocess.check_call(['pip', 'install', 'schedule'])
        import schedule
    
    main()