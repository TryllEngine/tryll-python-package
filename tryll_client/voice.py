"""Agent voice (protocol v27).

One :class:`VoiceProfile` per agent: the TTS model, the base identity, visemes
and named :class:`DeliveryMode` entries. Pass it to
:meth:`TryllClient.create_agent` (``voice=``), change it with
:meth:`AgentProxy.set_voice`, and pick a mode with
:meth:`AgentProxy.set_delivery_mode`.

The dataclasses are generated from ``tryll/schema/voice.fbs``.
Spec: ``docs/research/voice/agent-voice-delivery-modes-spec.md``.
"""

from __future__ import annotations

from enum import IntEnum

from tryll_client._generated.messages_dataclasses import DeliveryMode, VoiceProfile

__all__ = ["DeliveryMode", "VoicePreparation", "VoiceProfile"]


class VoicePreparation(IntEnum):
    """When the server prepares reference clips. Mirrors ``VoicePreparation``
    in ``voice.fbs``; use it for ``VoiceProfile.prepare``."""

    Eager = 0
    """Every clip (base plus all modes) when the voice is set. The default."""
    Lazy = 1
    """Each clip on first use. For experiments."""
