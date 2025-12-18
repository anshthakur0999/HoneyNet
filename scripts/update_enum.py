#!/usr/bin/env python3
"""Update PostgreSQL enum types for new honeypot types."""
import os
from sqlalchemy import create_engine, text

DATABASE_URL = os.environ.get(
    'DATABASE_URL',
    'postgresql+asyncpg://honeypot:honeypot_secret@localhost:5432/honeypot_network'
).replace('+asyncpg', '')  # Use sync driver

engine = create_engine(DATABASE_URL)

new_types = ['http_router', 'mysql', 'redis', 'elasticsearch']

with engine.connect() as conn:
    for t in new_types:
        try:
            conn.execute(text(f"ALTER TYPE honeypottype ADD VALUE IF NOT EXISTS '{t}'"))
            print(f"Added enum value: {t}")
        except Exception as e:
            print(f"Value {t} might already exist: {e}")
    conn.commit()

print("Done!")

