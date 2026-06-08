#!/bin/bash
set -e
cd /Users/shahin.konadath/Documents/Codex/intel_v3
echo "Building Docker images..."
docker compose build 2>&1
echo "Build complete. Starting all services..."
docker compose up -d 2>&1
echo "All services started. Waiting for health checks..."
sleep 30
docker ps --format "table {{.Names}}\t{{.Status}}" | grep intel_v3
