"""KV-cache lifecycle types for server-side agents."""

from dataclasses import dataclass
from enum import IntEnum

__all__ = [
    "AgentKvCacheInitialization",
    "AgentKvCacheResidency",
    "AgentKvCachePrefixStatus",
    "AgentKvCacheStatus",
    "AgentKvCachePrefillResult",
    "AgentKvCacheEvictResult",
]


class AgentKvCacheInitialization(IntEnum):
    AllocateOnly = 0
    Prefill = 1
    DeferAllocation = 2


class AgentKvCacheResidency(IntEnum):
    Evicted = 0
    Resident = 1


class AgentKvCachePrefixStatus(IntEnum):
    NotCurrent = 0
    Current = 1


@dataclass(frozen=True)
class AgentKvCacheStatus:
    agent_id: int
    applicable: bool
    residency: AgentKvCacheResidency
    prefix_status: AgentKvCachePrefixStatus
    eligible_node_count: int
    debug_info: str = ""


@dataclass(frozen=True)
class AgentKvCachePrefillResult(AgentKvCacheStatus):
    contexts_created: int = 0
    tokens_decoded: int = 0
    tokens_reused: int = 0


@dataclass(frozen=True)
class AgentKvCacheEvictResult(AgentKvCacheStatus):
    contexts_evicted: int = 0
