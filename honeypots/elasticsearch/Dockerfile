FROM python:3.11-slim

WORKDIR /app

RUN pip install --no-cache-dir fastapi uvicorn httpx

COPY honeypot.py .

EXPOSE 9200

ENV HONEYPOT_PORT=9200
ENV API_URL=http://host.docker.internal:8000
ENV LOG_LEVEL=INFO

CMD ["python", "-u", "honeypot.py"]

