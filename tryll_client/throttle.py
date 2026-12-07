"""Manual inference throttle types for server-side agents and sessions."""

from enum import IntEnum

__all__ = [
    "AgentWorkload",
]


class AgentWorkload(IntEnum):
    """Whether a human ever waits on an agent's turns.

    Purely a scheduling hint for the inference budget controller — it never
    changes node semantics. Set Background for world-logic/evaluator agents
    so their work is paced or deferred first under GPU pressure.
    """
    Interactive = 0
    Background = 1
