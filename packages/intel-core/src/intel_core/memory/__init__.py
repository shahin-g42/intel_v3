"""Intel V3 — Memory layer.

Inspired by Mem0 2026, ReasoningBank, MemSkill, A-MEM:
- MultiScopeMemory: Composable identity scoping
- MultiSignalRetrieval: Semantic + BM25 + entity matching
- ReasoningBank: Experience-driven reasoning memory
- ProceduralMemory: Learned workflows and processes
- ActorAwareMemory: Provenance tracking
- StalenessDetector: Detect confidently wrong facts
"""

from intel_core.memory.multi_scope import MultiScopeMemory
from intel_core.memory.multi_signal import MultiSignalRetrieval
from intel_core.memory.reasoning_bank import ReasoningBank
from intel_core.memory.procedural import ProceduralMemory
from intel_core.memory.actor_aware import ActorAwareMemory
from intel_core.memory.staleness import StalenessDetector
from intel_core.memory.typed import TypedMemoryService

__all__ = [
    "MultiScopeMemory",
    "MultiSignalRetrieval",
    "ReasoningBank",
    "ProceduralMemory",
    "ActorAwareMemory",
    "StalenessDetector",
    "TypedMemoryService",
]
