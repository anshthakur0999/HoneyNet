FROM python:3.11-slim

WORKDIR /app

RUN pip install --no-cache-dir fastapi uvicorn jinja2 python-multipart httpx

COPY app.py .
RUN mkdir -p templates static

EXPOSE 8081

ENV HONEYPOT_PORT=8081
ENV API_URL=http://host.docker.internal:8000
ENV LOG_LEVEL=INFO

CMD ["python", "-u", "app.py"]

