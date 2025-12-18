#!/usr/bin/env python3
"""Test the attacks over time API."""
import httpx

r = httpx.get("http://localhost:8000/api/analytics/attacks-over-time?days=14")
data = r.json()

print("Attacks Over Time (14 days):")
print("-" * 30)
for d in data["data"]:
    bar = "#" * min(d["count"], 50)
    print(f"  {d['date']}: {d['count']:3} {bar}")

