#!/bin/bash
# Start all pipeline services for local development
# Each service runs on its own port as defined in docker-compose

set -e

VENV="/Users/shahin.konadath/Documents/Codex/intel_v3/.venv"
ROOT="/Users/shahin.konadath/Documents/Codex/intel_v3"

# Common env vars for all services
export INTEL_SERVICE_HOST=localhost
export INTEL_MONGODB_HOST=127.0.0.1
export INTEL_MONGODB_REPLICA_SET=rs0
export INTEL_MONGODB_DATABASE=intel_v3
export INTEL_REDIS_HOST=127.0.0.1
export INTEL_KAFKA_BOOTSTRAP_SERVERS=localhost:9092
export INTEL_HUGEGRAPH_HOST=127.0.0.1
export INTEL_FALKORDB_HOST=127.0.0.1
export INTEL_FALKORDB_PORT=6380
export INTEL_QDRANT_HOST=127.0.0.1
export INTEL_LLM_BASE_URL=https://llm.audarai.com/v1
export INTEL_LLM_MODEL_NAME=Qwen/Qwen3.6-35B-A3B
export INTEL_LLM_API_KEY=334fe438dd360c9614a2ce8654d53362c35e86278f0071e9c1e5cddd605f9847
export INTEL_EMBEDDING_URL=https://embed.audarai.com/v1
export INTEL_EMBEDDING_API_KEY=334fe438dd360c9614a2ce8654d53362c35e86278f0071e9c1e5cddd605f9847
export INTEL_EMBEDDING_MODEL=Qwen/Qwen3-Embedding-8B
export INTEL_EMBEDDING_DIMENSIONS=4096

LOG_DIR="$ROOT/logs"
mkdir -p "$LOG_DIR"

start_service() {
    local name=$1
    local port=$2
    local dir="$ROOT/packages/$name"
    local log="$LOG_DIR/${name}.log"

    if [ ! -d "$dir" ]; then
        echo "ERROR: $dir not found"
        return 1
    fi

    echo "Starting $name on port $port..."
    cd "$dir"
    $VENV/bin/uvicorn ${name//-/_}.server:app --host 0.0.0.0 --port "$port" > "$log" 2>&1 &
    echo "  PID: $! (log: $log)"
}

# Kill existing services on these ports
for port in 8002 8003 8004 8005 8006 8007 8008; do
    kill $(lsof -ti:$port) 2>/dev/null || true
done
sleep 1

# Start pipeline services
start_service topic-manager 8002
start_service exploration-swarm 8003
start_service knowledge-enhancer 8004
start_service vectorization-service 8005
start_service graph-builder 8006
start_service verification-service 8007
start_service pipeline-orchestrator 8008

echo ""
echo "All services starting. Checking health in 8s..."
sleep 8

echo ""
echo "=== Health Checks ==="
for svc in "topic-manager:8002" "exploration-swarm:8003" "knowledge-enhancer:8004" "vectorization-service:8005" "graph-builder:8006" "verification-service:8007" "pipeline-orchestrator:8008"; do
    name="${svc%%:*}"
    port="${svc##*:}"
    status=$(curl -sf "http://localhost:$port/health" 2>/dev/null | head -c 100 || echo "FAILED")
    echo "  $name ($port): $status"
done
