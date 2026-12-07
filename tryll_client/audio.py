"""Audio helpers — WAV capture for streaming TTS playback.

Stdlib-only.  :class:`WavWriter` consumes the TTS audio frames the server
emits during a turn (see :meth:`tryll_client.AgentProxy.set_on_tts_audio_format`
and :meth:`tryll_client.AgentProxy.set_on_tts_audio`) and writes them to a
16-bit mono WAV file.
"""

from __future__ import annotations

import wave
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from tryll_client.agent import AgentProxy

__all__ = ["TtsVisemeEvent", "VISEME_NAMES", "WavWriter"]

# Oculus 15-viseme set, indexed by the wire value (``WireViseme`` in messages.fbs).
VISEME_NAMES: tuple[str, ...] = (
    "sil", "PP", "FF", "TH", "DD", "kk", "CH", "SS",
    "nn", "RR", "aa", "E", "ih", "oh", "ou",
)


@dataclass(frozen=True)
class TtsVisemeEvent:
    """One step of a TTS viseme track (see :meth:`AgentProxy.set_on_tts_visemes`).

    ``sample_offset`` counts samples from the start of the turn's TTS audio, at
    the sample rate announced by the format callback. The viseme holds until the
    next event's offset. ``viseme`` is the Oculus name (``"sil"`` is rest);
    ``weight`` is how open the shape is (0..1, from loudness; closures and rests
    are always 1.0).
    """

    sample_offset: int
    viseme: str
    weight: float


class WavWriter:
    """Write streaming TTS audio to a 16-bit mono WAV file.

    Lazily opens the output file on the first format callback, appends every
    TTS audio chunk, and closes the file on :meth:`on_turn_complete` (or
    explicit :meth:`close`).

    ``TtsAudioFrame`` does not carry an ``is_final`` flag — end-of-stream is
    signalled by ``TurnComplete``.  Use :meth:`bind_to` (which wires all three
    callbacks) or register :meth:`on_turn_complete` yourself.

    **Single producer per instance.** A ``WavWriter`` captures exactly one TTS
    producer per turn — a second :meth:`on_format` call before :meth:`close`
    raises :class:`RuntimeError` instead of silently reopening (and truncating)
    the file. This is not a limitation in practice: the voice loop recreates a
    fresh writer for every turn, and GenerateAndSpeak/Speak each emit at most
    one producer per turn. A graph with two TTS-emitting nodes active in the
    same turn needs one ``WavWriter`` per node (keyed by ``node_name``), not
    one shared instance.
    """

    def __init__(self, output_path: str | Path) -> None:
        """Bind a sink path; the file is created lazily on the format callback."""
        self._path = Path(output_path)
        self._wav: wave.Wave_write | None = None
        self._opened_for: str | None = None

    def on_format(self, node_name: str, sample_rate: int, channels: int, bits_per_sample: int) -> None:
        """Open the output file using the announced format.

        Raises :class:`RuntimeError` if called a second time before
        :meth:`close` — multi-producer capture into a single ``WavWriter`` is
        not supported (see the class docstring); allowing it would silently
        truncate the first producer's audio.
        """
        if self._wav is not None:
            raise RuntimeError(
                "WavWriter does not support multi-producer capture: on_format "
                f"was already called for node '{self._opened_for}', and calling "
                f"it again for node '{node_name}' would truncate that producer's "
                "audio. Use one WavWriter per producer node instead."
            )
        if channels != 1 or bits_per_sample != 16:
            raise ValueError(
                f"WavWriter only supports 16-bit mono; got {channels}ch {bits_per_sample}bit"
            )
        self._path.parent.mkdir(parents=True, exist_ok=True)
        self._wav = wave.open(str(self._path), "wb")
        self._wav.setnchannels(1)
        self._wav.setsampwidth(2)
        self._wav.setframerate(sample_rate)
        self._opened_for = node_name

    def on_audio(self, node_name: str, pcm: memoryview) -> None:
        """Append one TTS chunk. Silently drops chunks that arrive before format.

        ``node_name`` is accepted for signature compatibility (see
        :meth:`on_format`) but unused.
        """
        if self._wav is None or len(pcm) == 0:
            return
        self._wav.writeframesraw(bytes(pcm))

    def on_turn_complete(self, status: int = 0, debug_info: str = '',
                         tokens_generated: int = 0) -> None:
        """Close the file. Signature matches :meth:`AgentProxy.set_on_turn_complete`."""
        self.close()

    def close(self) -> None:
        """Close the underlying file. Idempotent."""
        if self._wav is not None:
            self._wav.close()
            self._wav = None

    @classmethod
    def bind_to(cls, agent: "AgentProxy", output_path: str | Path) -> "WavWriter":
        """Create a :class:`WavWriter` and wire it to *agent*'s TTS callbacks.

        Registers :meth:`on_format`, :meth:`on_audio`, and
        :meth:`on_turn_complete` on *agent*.  Note that this overrides any
        previously registered ``turn_complete`` callback on the agent — wire
        the three handlers manually if you need a custom turn-complete sink.
        """
        w = cls(output_path)
        agent.set_on_tts_audio_format(w.on_format)
        agent.set_on_tts_audio(w.on_audio)
        agent.set_on_turn_complete(w.on_turn_complete)
        return w

    def __enter__(self) -> "WavWriter":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
