FROM python:3.11-slim

WORKDIR /app

# Install dependencies
RUN pip install --no-cache-dir fastapi uvicorn httpx jinja2 python-multipart

# Copy honeypot code
COPY app.py .
COPY templates templates/
COPY static static/

# Expose HTTP port
EXPOSE 8080

# Run honeypot
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8080"]

