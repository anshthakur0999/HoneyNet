FROM python:3.11-slim

WORKDIR /app

# Install dependencies
RUN pip install --no-cache-dir httpx asyncio

# Copy honeypot code
COPY honeypot.py .

# Expose telnet port
EXPOSE 2323

# Run honeypot
CMD ["python", "-u", "honeypot.py"]

