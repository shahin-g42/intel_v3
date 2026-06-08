#!/bin/bash
# Start all Intel V3 Python services
cd /Users/shahin.konadath/Documents/Codex/intel_v3

echo "Starting Intel V3 services..."

uv run uvicorn api_gateway.server:app --host 0.0.0.0 --port 8000 --log-level info > logs/api-gateway.log 2>&1 &
echo "  API Gateway (8000) PID: $!"

uv run uvicorn interface_agent.server:app --host 0.0.0.0 --port 8001 --log-level info > logs/interface-agent.log 2>&1 &
echo "  Interface Agent (8001) PID: $!"

uv run uvicorn topic_manager.server:app --host 0.0.0.0 --port 8002 --log-level info > logs/topic-manager.log 2>&1 &
echo "  Topic Manager (8002) PID: $!"

uv run uvicorn exploration_swarm.server:app --host 0.0.0.0 --port 8003 --log-level info > logs/exploration-swarm.log 2>&1 &
echo "  Exploration Swarm (8003) PID: $!"

uv run uvicorn knowledge_enhancer.server:app --host 0.0.0.0 --port 8004 --log-level info > logs/knowledge-enhancer.log 2>&1 &
echo "  Knowledge Enhancer (8004) PID: $!"

uv run uvicorn vectorization_service.server:app --host 0.0.0.0 --port 8005 --log-level info > logs/vectorization-service.log 2>&1 &
echo "  Vectorization Service (8005) PID: $!"

uv run uvicorn graph_builder.server:app --host 0.0.0.0 --port 8006 --log-level info > logs/graph-builder.log 2>&1 &
echo "  Graph Builder (8006) PID: $!"

uv run uvicorn verification_service.server:app --host 0.0.0.0 --port 8007 --log-level info > logs/verification-service.log 2>&1 &
echo "  Verification Service (8007) PID: $!"

uv run uvicorn pipeline_orchestrator.server:app --host 0.0.0.0 --port 8008 --log-level info > logs/pipeline-orchestrator.log 2>&1 &
echo "  Pipeline Orchestrator (8008) PID: $!"

uv run uvicorn governance_service.server:app --host 0.0.0.0 --port 8017 --log-level info > logs/governance-service.log 2>&1 &
echo "  Governance Service (8017) PID: $!"

echo "Waiting 8 seconds for services to initialize..."
sleep 8

echo ""
echo "=== Service Health Check ==="
for port in 8000 8001 8002 8003 8004 8005 8006 8007 8008 8017; do
  status=$(curl -sf "http://localhost:$port/health" 2>/dev/null || curl -sf "http://localhost:$port/health/live" 2>/dev/null || echo "FAIL")
  echo "  Port $port: $status"
done
