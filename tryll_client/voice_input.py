"""VoiceInput — client-side handle for a server-side voice-input session.

Returned by :meth:`tryll_client.TryllClient.create_voice_input`.  Mirrors the
C++ :class:`Tryll::VoiceInput` API: ``begin_utterance``, ``send_audio_buffer``,
``end_utterance``, ``cancel_utterance``, ``set_on_transcript_update``, and
``destroy``.  Owns the server-side handle id and automatically cancels any
active utterance plus destroys the handle on ``__exit__`` / ``__del__``.

Threading: this class is NOT internally synchronized.  All method calls must
come from the same thread, or be externally serialized.  The transcript
callback is invoked on the client reader thread — keep it brief and
non-blocking.
"""

from __future__ import annotations

from enum import IntEnum
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:
    from tryll_client.client import TryllClient


__all__ = ["TranscriptUpdateKind", "VoiceInput"]


class TranscriptUpdateKind(IntEnum):
    """Classifies a transcript update.  Mirror of the wire enum (same ordinals)."""

    SpeechStart    = 0
    Partial        = 1
    SegmentFinal   = 2
    UtteranceFinal = 3


class VoiceInput:
    """Handle for one server-side voice-input session.

    Use via the context-manager protocol for guaranteed teardown::

        with client.create_voice_input(model_name="Whisper Tiny EN (int8)") as vi:
            vi.set_on_transcript_update(my_cb)
            vi.begin_utterance(auto_finish_on_silence=False)
            vi.send_audio_buffer(pcm_bytes)
            vi.end_utterance()
    """

    def __init__(self, client: 'TryllClient', voice_input_id: int) -> None:
        self._client = client
        self._voice_input_id = voice_input_id
        self._utterance_active = False
        self._destroyed = False

    @property
    def voice_input_id(self) -> int:
        return self._voice_input_id

    @property
    def is_utterance_active(self) -> bool:
        return self._utterance_active

    def set_on_transcript_update(
        self,
        cb: Callable[[TranscriptUpdateKind, str, int], None] | None,
    ) -> None:
        """Register (or clear) a callback for ``WireTranscriptUpdate`` frames.

        Callback signature: ``(kind: TranscriptUpdateKind, text: str,
        audio_ms_consumed: int)``.  ``kind`` is an ``IntEnum`` member, so
        comparing it with the wire number still works; a number this client
        does not know (a newer server) arrives as a plain ``int``.  Called on the
        reader thread — must return quickly and must not call blocking client
        methods.  To start a turn from an ``UtteranceFinal``, call
        ``AgentProxy.send_message_nowait`` (the blocking ``send_message`` raises
        ``TryllError`` on this thread).
        """
        if cb is not None:
            self._client._register_transcript_update_callback(self._voice_input_id, cb)
        else:
            self._client._unregister_transcript_update_callback(self._voice_input_id)

    def begin_utterance(
        self,
        auto_finish_on_silence: bool = True,
        max_utterance_ms: int = 60000,
        timeout: float = 10.0,
    ) -> None:
        """Open a new utterance on this handle.

        The server transcribes only. On ``UtteranceFinal``, send the text
        yourself (``send_message_nowait`` from the transcript callback, or
        ``send_message`` from another thread).
        """
        self._client._begin_utterance(
            self._voice_input_id,
            auto_finish_on_silence,
            max_utterance_ms,
            timeout,
        )
        self._utterance_active = True

    def send_audio_buffer(self, pcm: bytes) -> None:
        """Push a block of int16 LE PCM bytes to the server.

        Fire-and-forget — the server processes audio asynchronously.
        ``pcm`` must match the audio format declared at ``create_voice_input``.
        """
        self._client._send_audio_buffer(self._voice_input_id, pcm)

    def end_utterance(self, timeout: float = 60.0) -> None:
        """Commit the current utterance (push-to-talk release)."""
        self._client._end_utterance(self._voice_input_id, timeout)
        self._utterance_active = False

    def cancel_utterance(self, timeout: float = 10.0) -> None:
        """Cancel the active utterance without producing a transcript."""
        self._client._cancel_utterance(self._voice_input_id, timeout)
        self._utterance_active = False

    def destroy(self, timeout: float = 10.0) -> None:
        """Release the server-side handle.  Idempotent."""
        if self._destroyed:
            return
        if self._utterance_active:
            try:
                self.cancel_utterance(timeout=timeout)
            except Exception:
                pass
        self._client._unregister_transcript_update_callback(self._voice_input_id)
        try:
            self._client._destroy_voice_input(self._voice_input_id, timeout)
        finally:
            self._destroyed = True

    def __enter__(self) -> 'VoiceInput':
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.destroy()

    def __del__(self) -> None:
        if not self._destroyed:
            try:
                self.destroy(timeout=2.0)
            except Exception:
                pass
