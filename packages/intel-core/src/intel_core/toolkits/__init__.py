"""Agno-compatible toolkits for Jarvis and other agents.

- GraphRAGToolkit: Dual-path retrieval (HugeGraph + FalkorDB + Qdrant)
- VaneToolkit: Web search via Vane/SearXNG
- GovernanceToolkit: Audit logging, permission checks
- SimulationToolkit: OASIS simulation launch, agent interview
- ReasoningBankToolkit: Strategy retrieval, extraction, consolidation
"""

from intel_core.toolkits.graph_rag import GraphRAGToolkit
from intel_core.toolkits.vane import VaneToolkit
from intel_core.toolkits.governance import GovernanceToolkit
from intel_core.toolkits.simulation import SimulationToolkit
from intel_core.toolkits.reasoning_bank import ReasoningBankToolkit

__all__ = [
    "GraphRAGToolkit",
    "VaneToolkit",
    "GovernanceToolkit",
    "SimulationToolkit",
    "ReasoningBankToolkit",
]
