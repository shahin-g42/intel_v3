#!/bin/bash
# Intel V3 — Health Check Script
# Verifies all ~50 services are running and healthy

set -e

echo "========================================"
echo "Intel V3 — Health Check"
echo "========================================"

SERVICES=(
    "api-gateway:8000"
    "interface-agent:8001"
    "topic-manager:8002"
    "exploration-swarm:8003"
    "knowledge-enhancer:8004"
    "vectorization-service:8005"
    "graph-builder:8006"
    "verification-service:8007"
    "pipeline-orchestrator:8008"
    "governance-service:8010"
    "rich-response-orchestrator:8011"
    "forecasting-engine:8012"
    "simulation-engine:8013"
    "agentic-orchestrator:8014"
    "self-evolution-engine:8015"
)

HEALTHY=0
UNHEALTHY=0

for svc in "${SERVICES[@]}"; do
    name="${svc%%:*}"
    port="${svc##*:}"
    
    if curl -sf "http://localhost:${port}/health" > /dev/null 2>&1; then
        echo "  [OK]   ${name} (:${port})"
        HEALTHY=$((HEALTHY + 1))
    else
        echo "  [FAIL] ${name} (:${port})"
        UNHEALTHY=$((UNHEALTHY + 1))
    fi
done

echo ""
echo "========================================"
echo "Results: ${HEALTHY} healthy, ${UNHEALTHY} unhealthy"
echo "========================================"

exit ${UNHEALTHY}
