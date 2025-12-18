FROM python:3.11-slim

WORKDIR /app

RUN pip install --no-cache-dir httpx

COPY honeypot.py .

EXPOSE 1883

ENV HONEYPOT_PORT=1883
ENV API_URL=http://host.docker.internal:8000
ENV LOG_LEVEL=INFO

CMD ["python", "-u", "honeypot.py"]

