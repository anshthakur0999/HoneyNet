#!/usr/bin/env python3
"""Restart all honeypots with updated configuration."""
import httpx
import time

API_URL = "http://localhost:8000"

def main():
    # Get all honeypots
    r = httpx.get(f"{API_URL}/api/honeypots")
    honeypots = r.json()["honeypots"]

    print("Restarting honeypots with updated API URL...")
    print()

    for hp in honeypots:
        hp_id = hp["id"]
        hp_name = hp["name"]
        hp_type = hp["type"]
        hp_port = hp["port"]
        
        # Stop old container if running
        try:
            httpx.post(f"{API_URL}/api/honeypots/{hp_id}/stop", timeout=10)
        except:
            pass
        
        time.sleep(0.5)
        
        # Start new container
        try:
            r = httpx.post(f"{API_URL}/api/honeypots/{hp_id}/start", timeout=30)
            if r.status_code == 200:
                print(f"  Started: {hp_name} ({hp_type}) on port {hp_port}")
            else:
                print(f"  Failed: {hp_name} - {r.text}")
        except Exception as e:
            print(f"  Error: {hp_name} - {e}")
        
        time.sleep(1)

    print()
    print("All honeypots restarted!")

if __name__ == "__main__":
    main()

