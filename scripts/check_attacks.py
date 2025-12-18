#!/usr/bin/env python3
"""Check recent attacks."""
import httpx
import json

r = httpx.get("http://localhost:8000/api/attacks?page_size=10")
data = r.json()
print(f"Total attacks: {data['total']}")
print()

for attack in data["attacks"][:10]:
    attack_type = attack.get("attack_type", "unknown")
    protocol = attack.get("protocol", "unknown")
    command = attack.get("command")
    creds = attack.get("credentials", {})
    username = creds.get("username", "") if creds else ""
    
    if command:
        print(f"  {attack_type:20} | {protocol:8} | cmd: {command[:40]}")
    else:
        print(f"  {attack_type:20} | {protocol:8} | user: {username}")

