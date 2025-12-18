#!/bin/bash

# Build all honeypot Docker images

echo "🔨 Building Honeypot Images..."

# Telnet Honeypot
echo "Building Telnet Honeypot..."
docker build -t honeypot-telnet ./honeypots/telnet

# SSH Honeypot
echo "Building SSH Honeypot..."
docker build -t honeypot-ssh ./honeypots/ssh

# HTTP Camera Honeypot
echo "Building HTTP Camera Honeypot..."
docker build -t honeypot-http-camera ./honeypots/http_camera

# MQTT Honeypot
echo "Building MQTT Honeypot..."
docker build -t honeypot-mqtt ./honeypots/mqtt

# FTP Honeypot
echo "Building FTP Honeypot..."
docker build -t honeypot-ftp ./honeypots/ftp

# HTTP Router Honeypot
echo "Building HTTP Router Honeypot..."
docker build -t honeypot-http-router ./honeypots/http_router

# MySQL Honeypot
echo "Building MySQL Honeypot..."
docker build -t honeypot-mysql ./honeypots/mysql

# Redis Honeypot
echo "Building Redis Honeypot..."
docker build -t honeypot-redis ./honeypots/redis

# Elasticsearch Honeypot
echo "Building Elasticsearch Honeypot..."
docker build -t honeypot-elasticsearch ./honeypots/elasticsearch

echo "✅ All honeypot images built successfully!"
echo ""
echo "Available images:"
docker images | grep honeypot

