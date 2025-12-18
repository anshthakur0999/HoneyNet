FROM python:3.11-slim

WORKDIR /app

# Install dependencies
RUN pip install --no-cache-dir asyncssh httpx cryptography

# Copy honeypot code
COPY honeypot.py .

# Expose SSH port
EXPOSE 2222

# Run honeypot
CMD ["python", "-u", "honeypot.py"]

