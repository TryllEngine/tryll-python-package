"""AgentProxy — client-side handle for a server-side agent.

An :class:`AgentProxy` is returned by
:meth:`tryll_client.TryllClient.create_agent` and represents a single
server-side agent running a pre-built workflow graph.  The proxy is
single-session and not thread-safe beyond what the parent
:class:`TryllClient` provides.
"""

from __future__ import annotations

import copy
import logging
import typing
import warnings
from concurrent.futures import Future
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Callable, Sequence

from tryll_client.audio import TtsVisemeEvent


def _reply_get(body, name: str, default=None):
    if body is None:
        return default
    if isinstance(body, dict):
        return body.get(name, default)
    return getattr(body, name, default)
from tryll_client.dialog_snapshot import (
    DialogCompatibility,
    DialogFileLoadResult,
    DialogFileSaveResult,
    DialogImportResult,
    DialogSnapshot,
)
from tryll_client.errors import TryllConnectionError, TryllError, _error_from_code
from tryll_client.graph import CancelMode, TurnStatus
from tryll_client.kv_cache import (
    AgentKvCacheEvictResult,
    AgentKvCachePrefixStatus,
    AgentKvCachePrefillResult,
    AgentKvCacheResidency,
    AgentKvCacheStatus,
)
from tryll_client.variables import AgentVariables

if TYPE_CHECKING:
    from tryll_client.client import TryllClient
    from tryll_client.graph import NodeParamsBase
    from tryll_client.voice import VoiceProfile


__all__ = [
    "AgentProxy",
    "ToolResult",
    "TurnResult",
    "IntentClassifiedEvent",
    "IntentLlmLabelProb",
    "IntentLlmClassifiedEvent",
    "AttributeMeasurement",
    "AttributesClassifiedEvent",
]

# The package's one logger (see client.py).
_log = logging.getLogger('tryll_client')


@dataclass
class TurnResult:
    """Outcome of a turn started with :meth:`AgentProxy.send_message_nowait`.

    Delivered by resolving the returned :class:`concurrent.futures.Future` once
    ``TurnComplete`` arrives.  ``status`` distinguishes a normal completion from a
    cancelled one (:class:`~tryll_client.graph.TurnStatus`).
    """
    text: str
    status: TurnStatus
    ttft_s: float | None
    tokens_generated: int
    debug_info: str


@dataclass(frozen=True)
class ToolResult:
    """One model-visible result correlated to a tool-call ``call_id``."""

    call_id: str
    result: str


@dataclass
class IntentClassifiedEvent:
    """Embedding ClassifyIntent payload (``event_type="intent_classified"``)."""

    node_name: str
    intent: str
    record_id: str
    record_index: int
    distance: float
    not_found_reason: str
    status: str = ""
    runner_up_intent: str = ""
    runner_up_distance: float | None = None
    margin: float | None = None
    policy_class: str = ""
    # LinearHead match mode only.
    probability: float | None = None
    runner_up_probability: float | None = None

    @property
    def accepted(self) -> bool:
        return not self.not_found_reason

    @property
    def unsure(self) -> bool:
        if self.status:
            return self.status == "unsure"
        return self.not_found_reason == "below_margin"


@dataclass
class IntentLlmLabelProb:
    """One ``<label>.prob`` pair from ClassifyIntentLLM."""

    label: str
    prob: float


@dataclass
class IntentLlmClassifiedEvent:
    """ClassifyIntentLLM payload (``event_type="intent_llm_classified"``)."""

    node_name: str
    intent: str
    top_prob: float
    second_prob: float
    not_found_reason: str
    label_probs: list[IntentLlmLabelProb]

    @property
    def accepted(self) -> bool:
        return not self.not_found_reason


@dataclass
class AttributeMeasurement:
    """One attribute inside an ``attributes_classified`` event."""

    name: str
    kind: str
    value: str
    status: str
    triggered: bool
    probabilities: dict[str, float]
    top_prob: float | None = None
    second_prob: float | None = None
    p_true: float | None = None
    p_false: float | None = None
    expected_level: float | None = None
    score: float | None = None
    confidence: float | None = None


@dataclass
class AttributesClassifiedEvent:
    """ClassifyAttributesLLM payload (``event_type="attributes_classified"``)."""

    node_name: str
    exit: str
    status: str
    triggered_by: list[str]
    attributes: list[AttributeMeasurement]


def _event_float(raw: str | None) -> float | None:
    if raw is None or raw == "":
        return None
    try:
        return float(raw)
    except ValueError:
        return None


def parse_attributes_classified(
    node_name: str,
    kv_pairs: list[tuple[str, str]],
) -> AttributesClassifiedEvent:
    """Decode the flat string payload of an ``attributes_classified`` event."""
    kv = dict(kv_pairs)
    names: list[str] = []
    for key, _value in kv_pairs:
        if key.endswith(".kind"):
            names.append(key[: -len(".kind")])
    attributes: list[AttributeMeasurement] = []
    for name in names:
        probabilities: dict[str, float] = {}
        prefix = name + ".prob."
        for key, value in kv_pairs:
            if key.startswith(prefix):
                parsed = _event_float(value)
                probabilities[key[len(prefix):]] = 0.0 if parsed is None else parsed
        attributes.append(AttributeMeasurement(
            name=name,
            kind=kv.get(name + ".kind", ""),
            value=kv.get(name + ".value", ""),
            status=kv.get(name + ".status", ""),
            triggered=kv.get(name + ".triggered", "") == "true",
            probabilities=probabilities,
            top_prob=_event_float(kv.get(name + ".top_prob")),
            second_prob=_event_float(kv.get(name + ".second_prob")),
            p_true=_event_float(kv.get(name + ".p_true")),
            p_false=_event_float(kv.get(name + ".p_false")),
            expected_level=_event_float(kv.get(name + ".expected_level")),
            score=_event_float(kv.get(name + ".score")),
            confidence=_event_float(kv.get(name + ".confidence")),
        ))
    triggered_by = [part for part in kv.get("triggered_by", "").split(",") if part]
    return AttributesClassifiedEvent(
        node_name=node_name,
        exit=kv.get("exit", ""),
        status=kv.get("status", ""),
        triggered_by=triggered_by,
        attributes=attributes,
    )


def _pass_flush_error(
    flush: Future | None,
    call: Future,
    call_name: str,
    agent_id: int,
) -> Future:
    """Give *call* the error of the variable update that was sent ahead of it.

    *flush* is what ``AgentVariables._flush_ahead_of_nowait`` returned: ``None``
    when nothing was sent without waiting, or the Future of a batch the server
    has not answered yet. If the server rejects that batch, the frame of
    *call* is on its way already. Nobody waits for *flush*, so its error goes
    to *call*, the Future the caller holds, and to the log as a warning,
    because a Future returned inside a callback is often dropped.

    Returns *call*.
    """
    if flush is None:
        return call

    def _done(done: Future) -> None:
        error = done.exception()
        # A lost connection fails *call* through its own entry.
        if error is None or isinstance(error, TryllConnectionError):
            return
        reason = error.args[0] if error.args else str(error)
        failure = _error_from_code(
            f"Agent variables could not be updated ahead of {call_name}: {reason}. "
            f"{call_name} itself was sent already and is not undone: a turn it "
            "starts or continues runs with the old values.",
            getattr(error, 'code', 0))
        failure.__cause__ = error
        _log.warning('Agent %d: %s', agent_id, failure)
        if not call.done():
            call.set_exception(failure)

    flush.add_done_callback(_done)
    return call


class AgentProxy:
    """Handle for one server-side agent created via ``TryllClient.create_agent()``.

    The proxy exposes the user-facing turn API — :meth:`send_message` and
    :meth:`destroy` — and caches diagnostics from the last completed turn
    on ``last_*`` properties.

    It is a context manager: leaving the ``with`` block calls
    :meth:`destroy`::

        with client.create_agent(graph) as agent:
            print(agent.send_message("Hello"))
    """

    def __init__(
        self,
        client: 'TryllClient',
        agent_id: int,
        node_baselines: dict[str, 'NodeParamsBase'] | None = None,
        variables: dict[str, tuple[int, Any]] | None = None,
    ) -> None:
        """Bind the proxy to its owning client and server-side agent id.

        Args:
            client: Parent :class:`TryllClient` used to send and receive
                wire messages on behalf of this agent.
            agent_id: Server-assigned agent identifier returned in the
                ``CreateAgentResponse``.
            node_baselines: Deep-copied params per graph node name, captured
                at ``create_agent`` time.  Used by :meth:`change_param` to
                apply single-field mutations without caller-side bookkeeping.
            variables: ``{name: (value_type, initial_value)}`` declared at
                ``create_agent`` time, used to seed :attr:`variables`.
        """
        self._client = client
        self._agent_id = agent_id
        self._node_baselines: dict[str, NodeParamsBase] = node_baselines or {}
        self.variables = AgentVariables(client, agent_id, variables)
        self._last_debug_info: str = ''
        self._last_ttft_s: float | None = None
        self._last_answer_chunk_count: int = 0
        self._last_tokens_generated: int = 0
        self._last_turn_status: TurnStatus | None = None
        self._on_tool_call: Callable[[str, str], None] | None = None
        # Set once the server has acknowledged destroy(); read by __exit__.
        self._destroyed = False

    def __enter__(self) -> 'AgentProxy':
        return self

    def __exit__(self, *exc: object) -> None:
        """Destroy the agent when the ``with`` block ends.

        A :class:`~tryll_client.errors.TryllError` from :meth:`destroy` is
        logged as a warning and not raised. A block that ends because the
        connection was lost would otherwise raise the destroy failure in
        place of the error that ended it. Call :meth:`destroy` yourself to
        get its error.
        """
        if self._destroyed:
            return  # destroy() was called inside the block
        try:
            self.destroy()
        except TryllError as ex:
            _log.warning(
                'Agent %d was not destroyed at the end of its with block: %s',
                self._agent_id, ex)

    @property
    def agent_id(self) -> int:
        """Server-assigned agent identifier for this proxy."""
        return self._agent_id

    @property
    def client(self) -> 'TryllClient':
        """The :class:`TryllClient` that created this agent (read-only).

        Use it for the session-wide calls that are not on the agent, such as
        ``set_inference_throttle`` or ``ensure_mutable_kb``.
        """
        return self._client

    @property
    def last_debug_info(self) -> str:
        """JSON diagnostics string from the most recent ``send_message`` call.

        Returns:
            Server-produced JSON document attached to ``TurnComplete``
            when diagnostics were enabled on agent creation; otherwise an
            empty string.  Empty string also before the first turn.
        """
        return self._last_debug_info

    @property
    def last_ttft_s(self) -> float | None:
        """Time-to-first-token in seconds for the most recent turn.

        Returns:
            Seconds elapsed from ``send_message`` invocation to the first
            streamed ``AnswerText`` chunk, or ``None`` if no chunks
            arrived (e.g. canned-response paths that skip streaming).
        """
        return self._last_ttft_s

    @property
    def last_answer_chunk_count(self) -> int:
        """Number of ``AnswerText`` chunks received for the last turn.

        Typically one chunk per generated token when streaming; useful
        for verifying the stream was delivered incrementally.
        """
        return self._last_answer_chunk_count

    @property
    def last_tokens_generated(self) -> int:
        """Server-reported generated token count for the last turn.

        Authoritative for both streaming and non-streaming modes.  Zero
        if the server has not yet completed a turn.
        """
        return self._last_tokens_generated

    @property
    def last_turn_status(self) -> TurnStatus | None:
        """How the turn of the most recent ``send_message`` call ended.

        :meth:`send_message` returns the text for every status, so read this
        to tell a complete answer from a cut one:

        * ``TurnStatus.Success``: the turn ran to its end.
        * ``TurnStatus.Cancelled``: :meth:`cancel` stopped it; the text is
          what was produced until then.
        * ``TurnStatus.PauseTimedOut``: a pause was not resumed within its
          deadline and the server gave the turn up.

        A failed turn does not get here: ``send_message`` raises for it.

        Returns:
            A :class:`~tryll_client.graph.TurnStatus` member, or the plain
            wire number when this client does not know it (a newer server).
            ``None`` before the first ``send_message``, while one is running,
            and after one that raised.
        """
        return self._last_turn_status

    def set_on_answer_text(self, cb: Callable[[str, str, bool, bool], None] | None) -> None:
        """Register (or clear) a persistent callback for streaming text chunks.

        The callback is invoked on the reader thread for every ``AnswerText``
        frame received for this agent.

        The callback signature is ``(node_name: str, text: str, is_delta: bool,
        is_final: bool)``. ``node_name`` identifies which node in the workflow
        graph produced this text (multi-sender attribution); existing callers
        that only need the text can ignore it. Must return quickly and must
        not call blocking client methods.

        Call with ``None`` to unregister the current callback.

        Args:
            cb: Callable invoked with ``(node_name, text, is_delta, is_final)``,
                or ``None`` to clear.
        """
        if cb is not None:
            self._client._register_answer_text_callback(self._agent_id, cb)
        else:
            self._client._unregister_answer_text_callback(self._agent_id)

    def set_on_turn_complete(
        self,
        cb: Callable[[TurnStatus, str, int], None] | None,
    ) -> None:
        """Register (or clear) a persistent callback for turn-complete notifications.

        The callback is invoked on the reader thread once per ``TurnComplete``
        frame for this agent.  Covers client-initiated turns (via
        :meth:`send_message`).

        The callback signature is
        ``(status: TurnStatus, debug_info: str, tokens_generated: int)``.
        ``status`` is a :class:`~tryll_client.graph.TurnStatus` member
        (``Success``, ``Error``, ``Cancelled``, ``PauseTimedOut``). It is an
        ``IntEnum``, so comparing it with the wire number still works. A
        number this client does not know (a newer server) arrives as a plain
        ``int``.

        Call with ``None`` to unregister the current callback.

        Args:
            cb: Callable invoked with ``(status, debug_info, tokens_generated)``,
                or ``None`` to clear.
        """
        if cb is not None:
            self._client._register_turn_complete_callback(self._agent_id, cb)
        else:
            self._client._unregister_turn_complete_callback(self._agent_id)

    def set_on_tool_call(self, cb: Callable[[str, str], None] | None) -> None:
        """Register (or clear) a callback for tool-call notifications.

        The callback is invoked on the reader thread for every
        ``NodeEvent`` frame with ``event_type == "tool_call"`` the server
        sends for this agent — i.e. when the graph has a ``ToolCall`` node
        with a notifying disposition (Notify / NotifyAndAcknowledge /
        Pause / PauseAndAcknowledge / AwaitResult).  It must return
        quickly and must not call any blocking :class:`TryllClient` or
        :class:`AgentProxy` methods.

        The callback signature is ``(tool_name: str, arguments_json: str)``
        where ``arguments_json`` is a compact JSON object, e.g.
        ``'{"city": "Berlin"}'``.  Parse it with :func:`json.loads` as
        needed.

        Call with ``None`` to unregister the current callback.

        Args:
            cb: Callable invoked with ``(tool_name, arguments_json)``, or
                ``None`` to clear.
        """
        self._on_tool_call = cb
        if cb is not None:
            self._client._register_tool_call_callback(self._agent_id, cb)
        else:
            self._client._unregister_tool_call_callback(self._agent_id)

    def set_on_tool_call_with_id(
        self,
        cb: Callable[[str, str, str], None] | None,
    ) -> None:
        """Register a call-ID-aware tool-call callback.

        The callback receives ``(call_id, tool_name, arguments_json)`` on the
        reader thread. Echo ``call_id`` in a :class:`ToolResult` passed through
        the keyword-only ``tool_results`` argument of :meth:`resume_nowait`
        (preferred from this callback) or :meth:`resume` (only from a
        non-reader thread). The legacy :meth:`set_on_tool_call` callback
        remains supported.
        """
        if cb is not None:
            self._client._register_tool_call_with_id_callback(self._agent_id, cb)
        else:
            self._client._unregister_tool_call_with_id_callback(self._agent_id)

    def set_on_error(self, cb: Callable[[TryllError], None] | None) -> None:
        """Register (or clear) the per-agent error callback.

        It reports the errors of this agent that no call receives. Fired on
        the reader thread, with a :class:`~tryll_client.errors.TryllError`,
        in three cases:

        * One of this agent's callbacks (answer text, turn complete, tool
          call, paused, node event, TTS audio, etc.) raises. ``code`` is 0.
          The exception is always logged first on the ``tryll_client``
          logger, whether or not an error callback is set: with its
          traceback the first time a callback raises that exception type,
          with one line for each repeat.
        * The server sends an ``ErrorResponse`` that names this agent and no
          call is waiting for it, for example the answer to a request whose
          caller already ran into its timeout. It is logged as a warning
          too.
        * The connection is lost: once, with a
          :class:`~tryll_client.errors.TryllConnectionError`
          (``ConnectionDropped``, 1002). Not when this side closes it with
          ``TryllClient.shutdown()``.

        It is not fired for an error a caller gets: when :meth:`send_message`
        or another blocking call raises, or the future of
        :meth:`send_message_nowait` / :meth:`resume_nowait` holds the
        exception, that is the report. For a lost connection this means: an
        agent with a call that is waiting at that moment (any blocking call
        of this agent, or one of those two futures) gets the error from
        that call and its callback is not called. It is not fired for a
        turn that ends with ``TurnStatus.Error`` either: that arrives
        through :meth:`set_on_turn_complete`, and the server's
        ``ErrorResponse`` for it goes to the call that started the turn.

        The error callback itself should not raise; if it does, that failure
        is logged and goes no further, to protect the reader.
        """
        if cb is not None:
            self._client._register_error_callback(self._agent_id, cb)
        else:
            self._client._unregister_error_callback(self._agent_id)

    def set_on_intent_classified(
        self,
        cb: Callable[[IntentClassifiedEvent], None] | None,
    ) -> None:
        """Register (or clear) the embedding ClassifyIntent callback.

        Fired on the reader thread for every ``NodeEvent`` with
        ``event_type == "intent_classified"``. Call with ``None`` to unregister.
        """
        if cb is not None:
            self._client._register_intent_classified_callback(self._agent_id, cb)
        else:
            self._client._unregister_intent_classified_callback(self._agent_id)

    def set_on_intent_llm_classified(
        self,
        cb: Callable[[IntentLlmClassifiedEvent], None] | None,
    ) -> None:
        """Register (or clear) the ClassifyIntentLLM callback.

        Fired on the reader thread for every ``NodeEvent`` with
        ``event_type == "intent_llm_classified"``. Call with ``None`` to unregister.
        """
        if cb is not None:
            self._client._register_intent_llm_classified_callback(self._agent_id, cb)
        else:
            self._client._unregister_intent_llm_classified_callback(self._agent_id)

    def set_on_attributes_classified(
        self,
        cb: Callable[[AttributesClassifiedEvent], None] | None,
    ) -> None:
        """Register (or clear) the ClassifyAttributesLLM callback.

        Fired on the reader thread for every ``NodeEvent`` with
        ``event_type == "attributes_classified"``. Call with ``None`` to unregister.
        """
        if cb is not None:
            self._client._register_attributes_classified_callback(self._agent_id, cb)
        else:
            self._client._unregister_attributes_classified_callback(self._agent_id)

    def set_on_paused(self, cb: Callable[[str, str], None] | None) -> None:
        """Register (or clear) a callback for pause notifications.

        Fired on the reader thread for every ``NodeEvent`` with
        ``event_type == "paused"`` — emitted by the executor when it pauses
        the turn between nodes (see the ``Pause`` node and pausing
        ``ToolCallDisposition`` values). While paused, the agent still
        counts as busy for :meth:`send_message`, but
        :meth:`change_params` / :meth:`change_param` are allowed.

        The callback signature is ``(node_name: str, pending_exit: str)``
        where ``pending_exit`` is the exit route that will be taken on a
        plain (non-jump) :meth:`resume`.

        Call with ``None`` to unregister.
        """
        if cb is not None:
            self._client._register_paused_callback(self._agent_id, cb)
        else:
            self._client._unregister_paused_callback(self._agent_id)

    @property
    def paused_node(self) -> str:
        """Node this agent's turn is currently paused after; ``''`` when not paused.

        A non-empty value means the server is holding the turn open until
        :meth:`resume` (or :meth:`cancel`) — until then :meth:`send_message`
        keeps failing with ``AgentBusy`` (3004).
        """
        return self._client._get_paused_node(self._agent_id)

    def set_on_tts_audio_format(
        self,
        cb: Callable[[str, int, int, int], None] | None,
    ) -> None:
        """Register (or clear) a callback for the TTS audio format frame.

        Emitted by the server exactly once per turn that produces TTS audio,
        before the first :meth:`set_on_tts_audio` callback. The callback
        signature is ``(node_name: str, sample_rate: int, channels: int,
        bits_per_sample: int)`` — ``node_name`` is the producing node's name
        (multi-sender attribution; empty string if the server omitted it).
        Fired on the reader thread — must return quickly and must not call
        blocking client methods.

        Call with ``None`` to unregister.
        """
        if cb is not None:
            self._client._register_tts_audio_format_callback(self._agent_id, cb)
        else:
            self._client._unregister_tts_audio_format_callback(self._agent_id)

    def set_on_tts_audio(
        self,
        cb: Callable[[str, memoryview], None] | None,
    ) -> None:
        """Register (or clear) a callback for streaming TTS audio chunks.

        Fired on the reader thread for every ``TtsAudioFrame`` received for
        this agent. The callback signature is ``(node_name: str, pcm:
        memoryview)`` — ``node_name`` is the producing node's name
        (multi-sender attribution; matches the preceding
        :meth:`set_on_tts_audio_format` call for the same producer). The
        ``pcm`` argument is a zero-copy ``memoryview`` over int16 LE PCM at
        the format declared by the preceding format callback. The view is
        valid only during the call — copy with ``bytes(pcm)`` or
        ``np.frombuffer(pcm, dtype=np.int16).copy()`` if needed.

        ``TtsAudioFrame`` carries no ``is_final`` flag — end-of-stream is
        signalled by ``TurnComplete``. Wire :meth:`set_on_turn_complete`
        (or close your sink in the surrounding ``with``-block) to flush.

        Call with ``None`` to unregister.
        """
        if cb is not None:
            self._client._register_tts_audio_callback(self._agent_id, cb)
        else:
            self._client._unregister_tts_audio_callback(self._agent_id)

    def set_on_tts_visemes(
        self,
        cb: Callable[[str, list[TtsVisemeEvent]], None] | None,
    ) -> None:
        """Register (or clear) a callback for the TTS viseme track.

        Only sent when the agent's voice has ``emit_visemes`` on. Fired on the
        reader thread once per synthesized sentence, after that sentence's audio
        frames. The callback signature is ``(node_name: str, events:
        list[TtsVisemeEvent])``. Offsets are turn-absolute (samples since the
        turn's first TTS sample, at the rate from
        :meth:`set_on_tts_audio_format`) and non-decreasing across frames, so
        the frames of a turn concatenate into one track.

        Call with ``None`` to unregister.
        """
        if cb is not None:
            self._client._register_tts_viseme_callback(self._agent_id, cb)
        else:
            self._client._unregister_tts_viseme_callback(self._agent_id)

    def set_on_node_event(
        self,
        cb: Callable[[str, str, list[tuple[str, str]]], None] | None,
    ) -> None:
        """Register (or clear) a generic ``NodeEvent`` fallback callback.

        Fired on the reader thread for any ``NodeEvent`` whose
        ``event_type`` is unrecognised or whose typed callback (e.g.
        :meth:`set_on_tool_call`, :meth:`set_on_intent_classified`) is
        not registered.  When a typed callback handles the event, this
        one is NOT invoked for that event.

        The callback signature is
        ``(node_name: str, event_type: str, kv_pairs: list[tuple[str, str]])``.

        Call with ``None`` to unregister.
        """
        if cb is not None:
            self._client._register_node_event_callback(self._agent_id, cb)
        else:
            self._client._unregister_node_event_callback(self._agent_id)

    def send_message(self, text: str, timeout: float = 120.0) -> str:
        """Send a user message and return the complete assistant response.

        Blocks until ``TurnComplete`` is received from the server,
        accumulating all ``AnswerText`` chunks into a single string.
        Diagnostics from ``TurnComplete`` (``debug_info``,
        ``tokens_generated``) are cached on the ``last_*`` properties.

        The text is returned for every way a turn can end without an error:
        a cancelled turn and a pause that timed out return what was produced
        until then. :attr:`last_turn_status` says which it was. A turn that
        fails raises: the server sends an ``ErrorResponse`` (``InferenceFailed``,
        4001) for it ahead of ``TurnComplete``.

        Args:
            text: User-turn text to send to the agent.
            timeout: Maximum seconds to wait for ``TurnComplete``.

        Returns:
            The full concatenated assistant response text.

        Raises:
            TryllTimeoutError: ``timeout`` elapsed before ``TurnComplete``
                arrived (``Timeout``, 1003). The client then cancels the turn
                with ``CancelMode.StopAndKeep``, so the agent does not stay
                busy with an answer nobody waits for; it does not wait for
                the cancel to be confirmed. A turn that is paused at that
                moment is not cancelled, because a pause can be open on
                purpose for longer than the timeout: call :meth:`resume` or
                :meth:`cancel`. The error text says which of the two happened.
            TryllConnectionError: The connection was lost
                (``ConnectionDropped``, 1002).
            TryllError: On server-reported errors (``AgentBusy`` 3004, a
                failed turn with ``InferenceFailed`` 4001) and decode
                failures. Also at once, with nothing sent, when it is called
                inside a callback: callbacks run on the client's reader
                thread, the only thread that could read the reply. This
                holds for every call that waits for the server. Inside a
                callback use :meth:`send_message_nowait` and
                :meth:`resume_nowait`.
        """
        self._last_turn_status = None
        self.variables.flush_if_dirty()
        req_id = self._client._next_id()
        response, debug_info, ttft_s, chunk_count, tokens_generated, status = (
            self._client._send_message(req_id, self._agent_id, text, timeout))
        self._last_debug_info = debug_info
        self._last_ttft_s = ttft_s
        self._last_answer_chunk_count = chunk_count
        self._last_tokens_generated = tokens_generated
        self._last_turn_status = status
        return response

    def send_message_nowait(self, text: str) -> Future[TurnResult]:
        """Send a user message without blocking; return a Future for the result.

        Unlike :meth:`send_message`, this returns immediately so the caller can act
        mid-turn (e.g. watch streaming callbacks and call :meth:`cancel`). The
        Future resolves with a :class:`TurnResult` on ``TurnComplete`` (including a
        cancelled turn, where ``status == TurnStatus.Cancelled``) or raises
        :class:`~tryll_client.errors.TryllError` on a server error.

        The Future is a :class:`concurrent.futures.Future`, not an asyncio
        awaitable. Wait for it via ``fut.result(timeout)``, which raises
        ``concurrent.futures.TimeoutError`` (the built-in ``TimeoutError``, not
        a ``TryllError``) if the turn does not finish in time. That only ends
        the wait: the turn runs on, and nothing cancels it for you. Streaming
        chunks still arrive via the ``set_on_answer_text`` /
        ``set_on_tts_audio`` callbacks.

        Note: use :meth:`cancel` to cancel the turn — do **not** call ``fut.cancel()``,
        which only cancels a scheduled call, not the server-side turn.

        Safe to call inside a callback (on the client's reader thread), with
        two differences there:

        * Staged :attr:`variables` are sent without waiting for the server's
          answer, in a frame ahead of the message, so the turn runs with the
          new values. If the server rejects that update, the message is
          already on its way: the error is logged as a warning and set on the
          returned Future, and a turn the message starts runs with the old
          values. Elsewhere a rejected update raises here and no message is
          sent.
        * ``fut.result()`` on a Future that is not done raises
          :class:`~tryll_client.errors.TryllError` at once: only the reader
          thread can resolve it. Use ``fut.add_done_callback``, or wait on
          another thread.
        """
        flush = self.variables._flush_ahead_of_nowait()
        req_id = self._client._next_id()
        future = self._client._send_message_nowait(req_id, self._agent_id, text)
        return _pass_flush_error(flush, future, 'send_message_nowait', self._agent_id)

    def send_message_async(self, text: str) -> Future[TurnResult]:
        """Deprecated: the old name of :meth:`send_message_nowait`."""
        warnings.warn(
            "AgentProxy.send_message_async is deprecated; use send_message_nowait "
            "(same arguments, same Future)",
            DeprecationWarning,
            stacklevel=2,
        )
        return self.send_message_nowait(text)

    def set_voice(self, voice: 'VoiceProfile', timeout: float = 60.0) -> str | None:
        """Replace this agent's voice (protocol v27).

        Admitted only while the agent is idle. The server validates the profile
        and prepares its clips before swapping; on failure the old voice stays.
        The active delivery mode is kept when the new profile defines a mode of
        the same name, otherwise the new profile's ``default_delivery_mode``
        applies and this returns the server's Ack warning. ``None`` means the
        mode was kept.

        Raises:
            TryllError: AgentBusy (3004), InvalidVoiceProfile (3023),
                AgentVoiceRequired (3025), ModelLanguageUnsupported (3017).
        """
        return self._client._call_set_agent_voice(self._agent_id, voice, timeout=timeout)

    def set_delivery_mode(
        self, mode: str, intensity: float = 1.0, timeout: float = 10.0,
    ) -> None:
        """Switch the active delivery mode of this agent's voice (protocol v27).

        Admitted at any time, including mid-turn: it applies from the next
        sentence handed to the TTS model. *mode* is one of the voice's
        ``delivery_modes`` names, or ``"neutral"``. *intensity* (0..1) scales
        the mode where the model can (speed_scale, Chatterbox expressiveness,
        the Maya1 intensity word).

        Raises:
            TryllError: UnknownDeliveryMode (3024), AgentVoiceRequired (3025).
        """
        self._client._call_set_agent_delivery_mode(
            self._agent_id, mode, float(intensity), timeout=timeout)

    def change_param(
        self,
        node_name: str,
        path: str,
        value: Any,
        timeout: float = 30.0,
    ) -> None:
        """Apply a single-field mutation using a dotted attribute path.

        Clones the baseline params captured at ``create_agent``, coerces
        *value* to the leaf field type (when *value* is a string), assigns
        it along the dotted path, and sends the full params object.  On
        success the baseline is updated so later mutations compose.

        Example::

            agent.change_param("generate", "sampling.temperature", "0.5")

        Args:
            node_name: Instance name of the target node.
            path:      Dotted path to the field (e.g. ``"sampling.temperature"``).
            value:     New value (string from JSON/dialog scripts, or a native
                Python value).
            timeout:   Maximum seconds to wait for the server ``Ack``.

        Raises:
            TryllError: If *node_name* is unknown (code 3005) or the server
                reports another error.
        """
        from tryll_client._generated.node_params_codec import (
            get_dotted_type,
            set_dotted,
        )

        baseline = self._node_baselines.get(node_name)
        if baseline is None:
            raise TryllError(f"Unknown node: {node_name}", code=3005)

        field_type = get_dotted_type(type(baseline), path)
        coerced = self._coerce_param_value(value, field_type)
        mutated = copy.deepcopy(baseline)
        set_dotted(mutated, path, coerced)
        self.change_params(node_name, mutated, timeout=timeout)

    @staticmethod
    def _coerce_param_value(value: Any, field_type: type) -> Any:
        """Coerce a dialog/JSON string (or passthrough value) to *field_type*."""
        if not isinstance(value, str):
            return value

        origin = getattr(field_type, '__origin__', None)
        if origin is typing.Union:
            args = [a for a in field_type.__args__ if a is not type(None)]
            field_type = args[0] if args else str
            origin = getattr(field_type, '__origin__', None)

        if field_type is bool or field_type is type(True):
            return value.lower() not in ('false', '0', '')
        if field_type is int:
            return int(value)
        if field_type is float:
            return float(value)
        if field_type is str:
            return value
        if hasattr(field_type, '__mro__') and any(
            c.__name__ == 'IntEnum' for c in field_type.__mro__
        ):
            try:
                return field_type(int(value))
            except (ValueError, KeyError):
                return field_type[value]
        if origin in (list, set, frozenset, tuple):
            raise TryllError(
                f"Cannot coerce a str to container type {field_type!r}; pass a "
                "real list/sequence of values instead of a bare string "
                "(a str would otherwise be iterated into single characters).",
                code=3007,
            )
        return value

    def change_params(
        self,
        node_name: str,
        params: "NodeParamsBase",
        timeout: float = 30.0,
    ) -> None:
        """Apply a typed node-parameter update to a workflow node at runtime.

        The typed params object must match the concrete type of the target node.
        Structural fields must match the create-time values or the server
        returns ``ParamNotMutable``.  On success, updates the internal baseline
        used by :meth:`change_param`.

        Args:
            node_name: Instance name of the target node.
            params:    Typed node parameters (generated DTO).
            timeout:   Maximum seconds to wait for the server ``Ack``.

        Raises:
            TryllError: On server-reported errors (``AgentBusy`` 3004,
                ``UnknownNode`` 3005, ``ParamNotMutable`` 3006,
                ``InvalidParamValue`` 3007) or timeout.
        """
        self.variables.flush_if_dirty()
        req_id = self._client._next_id()
        self._client._change_params(req_id, self._agent_id, node_name, params, timeout)
        if node_name in self._node_baselines:
            self._node_baselines[node_name] = copy.deepcopy(params)

    def destroy(self, timeout: float = 30.0) -> None:
        """Request agent destruction on the server and wait for ``Ack``.

        After this call returns, the proxy is no longer usable; further
        ``send_message`` calls will raise :class:`TryllError`. Every callback
        registered on the agent is dropped before the request is sent, so
        none of them is called once ``destroy()`` has started, not even for
        the rest of a turn the destroy interrupts.

        Args:
            timeout: Maximum seconds to wait for the ``Ack`` response.

        Raises:
            TryllError: On server-reported errors or timeout. The callbacks
                are gone then too. Called inside a callback, it raises at
                once and changes nothing: the callbacks stay and no request
                is sent (see :meth:`send_message`).
        """
        # A refused call must leave the agent as it was, callbacks included.
        self._client._check_not_reader_thread()
        # Before the request, not after the Ack: the server acknowledges at
        # once and cancels a running turn on its own time, so the frames of
        # that turn can arrive on either side of the Ack. Dropping the
        # callbacks first is the only order in which a caller may free what
        # its callbacks use and then call destroy().
        self._client._unregister_all_agent_callbacks(self._agent_id)
        req_id = self._client._next_id()
        self._client._destroy_agent(req_id, self._agent_id, timeout)
        self._destroyed = True

    def cancel(
        self,
        mode: CancelMode = CancelMode.StopAndKeep,
        timeout: float = 30.0,
    ) -> None:
        """Cooperatively cancel the agent's in-flight turn and wait for ``Ack``.

        The active ``send_message`` ends with ``TurnStatus.Cancelled``.  Call this
        from a different thread than the blocking ``send_message`` to interrupt a
        turn mid-flight.  No-op server-side if the agent is idle.

        Args:
            mode: :class:`~tryll_client.graph.CancelMode` — ``StopAndKeep``
                (default) keeps the partial interaction; ``StopAndDiscard``
                removes it as if the turn never happened. The wire numbers
                0 and 1 are accepted too.
            timeout: Maximum seconds to wait for the ``Ack`` response.

        Raises:
            TryllError: On server-reported errors or timeout.
        """
        req_id = self._client._next_id()
        self._client._cancel(req_id, self._agent_id, int(mode), timeout)

    def resume(
        self,
        resume_node: str = '',
        timeout: float = 30.0,
        *,
        tool_results: Sequence[ToolResult | tuple[str, str]] = (),
    ) -> None:
        """Resume a turn that is currently paused and wait for ``Ack``.

        **Not for the reader thread** (tool-call / paused callbacks): the Ack
        could never be read there, so the call raises
        :class:`~tryll_client.errors.TryllError` at once and sends nothing.
        Use :meth:`resume_nowait` from those callbacks instead.

        Args:
            resume_node: Empty continues via the paused node's pending exit
                route; non-empty jumps to that node by name (must exist in
                the agent's graph).
            timeout: Maximum seconds to wait for the ``Ack`` response.
            tool_results: Complete result batch for the paused tool-call pass.
                Each result must echo the ``call_id`` surfaced by
                :meth:`set_on_tool_call_with_id`. Typed :class:`ToolResult`
                values are preferred; ``(call_id, result)`` pairs are accepted
                for codec-level compatibility.

        Raises:
            TryllError: ``AgentNotPaused`` (3012) if the agent is not
                currently paused, ``UnknownNode`` (3005) if ``resume_node``
                does not name a node in the graph, or on timeout.
        """
        self.variables.flush_if_dirty()
        req_id = self._client._next_id()
        wire_results = [
            (item.call_id, item.result)
            if isinstance(item, ToolResult)
            else (str(item[0]), str(item[1]))
            for item in tool_results
        ]
        self._client._resume(
            req_id,
            self._agent_id,
            resume_node,
            wire_results,
            timeout,
        )

    def resume_nowait(
        self,
        resume_node: str = '',
        *,
        tool_results: Sequence[ToolResult | tuple[str, str]] = (),
    ) -> Future[None]:
        """Resume a paused turn without blocking; returns a Future for the Ack.

        Safe to call from reader-thread callbacks. The Future (a
        :class:`concurrent.futures.Future`, not an asyncio awaitable) resolves
        to ``None`` on success or raises :class:`TryllError` on failure.

        Inside a callback, staged :attr:`variables` go out in a frame ahead
        of the resume without a wait for the server's answer, so the resumed
        turn runs with the new values; a rejected update is logged and set
        on the returned Future, as for :meth:`send_message_nowait`. Do not
        call ``result()`` on the Future inside a callback.
        """
        flush = self.variables._flush_ahead_of_nowait()
        req_id = self._client._next_id()
        wire_results = [
            (item.call_id, item.result)
            if isinstance(item, ToolResult)
            else (str(item[0]), str(item[1]))
            for item in tool_results
        ]
        future = self._client._resume_nowait(
            req_id,
            self._agent_id,
            resume_node,
            wire_results,
        )
        return _pass_flush_error(flush, future, 'resume_nowait', self._agent_id)

    def resume_async(
        self,
        resume_node: str = '',
        *,
        tool_results: Sequence[ToolResult | tuple[str, str]] = (),
    ) -> Future[None]:
        """Deprecated: the old name of :meth:`resume_nowait`."""
        warnings.warn(
            "AgentProxy.resume_async is deprecated; use resume_nowait "
            "(same arguments, same Future)",
            DeprecationWarning,
            stacklevel=2,
        )
        return self.resume_nowait(resume_node, tool_results=tool_results)

    @staticmethod
    def _kv_cache_status(fields: dict) -> AgentKvCacheStatus:
        return AgentKvCacheStatus(
            agent_id=fields.get("agent_id", 0),
            applicable=fields.get("applicable", True),
            residency=AgentKvCacheResidency(fields.get("residency", 0)),
            prefix_status=AgentKvCachePrefixStatus(fields.get("prefix_status", 0)),
            eligible_node_count=fields.get("eligible_node_count", 0),
            debug_info=fields.get("debug_info", ""),
        )

    def prefill_kv_cache(self, timeout: float = 30.0) -> AgentKvCachePrefillResult:
        """Synchronise eligible language-model contexts to the reusable prefix."""
        self.variables.flush_if_dirty()
        fields = self._client._prefill_agent_kv_cache(
            self._client._next_id(), self._agent_id, timeout)
        status = self._kv_cache_status(fields)
        return AgentKvCachePrefillResult(
            **status.__dict__,
            contexts_created=fields.get("contexts_created", 0),
            tokens_decoded=fields.get("tokens_decoded", 0),
            tokens_reused=fields.get("tokens_reused", 0),
        )

    def evict_kv_cache(self, timeout: float = 30.0) -> AgentKvCacheEvictResult:
        """Release eligible raw contexts while retaining agent state."""
        self.variables.flush_if_dirty()
        fields = self._client._evict_agent_kv_cache(
            self._client._next_id(), self._agent_id, timeout)
        status = self._kv_cache_status(fields)
        return AgentKvCacheEvictResult(
            **status.__dict__,
            contexts_evicted=fields.get("contexts_evicted", 0),
        )

    def get_kv_cache_status(self, timeout: float = 30.0) -> AgentKvCacheStatus:
        """Return aggregate residency and reusable-prefix state."""
        self.variables.flush_if_dirty()
        return self._kv_cache_status(self._client._get_agent_kv_cache_status(
            self._client._next_id(), self._agent_id, timeout))

    def append_interactions(
        self,
        interactions: Sequence[tuple[str | None, str | None]],
        timeout: float = 30.0,
    ) -> int:
        """Append scripted user/assistant interactions without running the graph.

        Each item is ``(user_message, assistant_message)``. Empty / ``None``
        strings omit that side; both empty → skipped. Idle-only
        (``AgentBusy`` 3004 while running/paused).

        Returns:
            Number of interactions actually appended.
        """
        self.variables.flush_if_dirty()
        pairs = [
            ('' if user is None else str(user),
             '' if assistant is None else str(assistant))
            for user, assistant in interactions
        ]
        fields = self._client._append_interactions(
            self._client._next_id(), self._agent_id, pairs, timeout)
        return int(fields.get('appended_count', 0))

    def remove_interactions_from_end(
        self,
        count: int,
        timeout: float = 30.0,
    ) -> int:
        """Remove whole interactions from the end of the dialog.

        ``count == 0`` is a no-op; ``count >= size`` clears all. Idle-only.

        Returns:
            Number of interactions actually removed.

        Raises:
            ValueError: If *count* is negative.
            TryllError: On server-reported errors (``AgentBusy`` 3004) or timeout.
        """
        if count < 0:
            raise ValueError('count must be >= 0')
        self.variables.flush_if_dirty()
        fields = self._client._remove_interactions_from_end(
            self._client._next_id(), self._agent_id, int(count), timeout)
        return int(fields.get('removed_count', 0))

    def export_dialog(self, timeout: float = 30.0) -> DialogSnapshot:
        """Return the agent's completed dialog as an owned snapshot. Idle-only."""
        self.variables.flush_if_dirty()
        fields = self._client._export_dialog(
            self._client._next_id(), self._agent_id, timeout)
        snapshot = fields.get('snapshot')
        if isinstance(snapshot, DialogSnapshot):
            return snapshot
        raise TryllError('ExportDialogResponse missing snapshot', 3018)

    def import_dialog(
        self,
        snapshot: DialogSnapshot,
        compatibility: DialogCompatibility = DialogCompatibility.Strict,
        timeout: float = 30.0,
    ) -> DialogImportResult:
        """Replace the agent's dialog with *snapshot*. Idle-only. Never appends.

        Args:
            snapshot: A :class:`~tryll_client.dialog_snapshot.DialogSnapshot`
                from :meth:`export_dialog`.
            compatibility: :class:`~tryll_client.dialog_snapshot.DialogCompatibility`.
                ``Strict`` (default) fails when the snapshot was made with a
                different graph; ``AllowGraphMismatch`` restores what matches
                and reports the rest as warnings.
            timeout: Maximum seconds to wait for the reply.

        Returns:
            The number of interactions restored, and any warnings.
        """
        self.variables.flush_if_dirty()
        body = self._client._import_dialog(
            self._client._next_id(), self._agent_id, snapshot, int(compatibility),
            timeout)
        warnings = _reply_get(body, 'warnings') or []
        if isinstance(warnings, tuple):
            warnings = list(warnings)
        return DialogImportResult(
            interaction_count=int(_reply_get(body, 'interaction_count', 0) or 0),
            warnings=list(warnings),
        )

    def save_dialog(
        self, path: str, save_id: str, timeout: float = 30.0,
    ) -> DialogFileSaveResult:
        """Write the agent's dialog to a TDLG file on the server. Idle-only."""
        self.variables.flush_if_dirty()
        body = self._client._save_dialog(
            self._client._next_id(), self._agent_id, path, save_id, timeout)
        return DialogFileSaveResult(saved_at_ms=int(_reply_get(body, 'saved_at_ms', 0) or 0))

    def load_dialog(
        self,
        path: str,
        compatibility: DialogCompatibility = DialogCompatibility.Strict,
        timeout: float = 30.0,
    ) -> DialogFileLoadResult:
        """Replace the agent's dialog from a TDLG file. Idle-only.

        Args:
            path: Path of a TDLG file on the server, as passed to
                :meth:`save_dialog`.
            compatibility: :class:`~tryll_client.dialog_snapshot.DialogCompatibility`,
                as for :meth:`import_dialog`.
            timeout: Maximum seconds to wait for the reply.

        Returns:
            The number of interactions restored, and any warnings.
        """
        self.variables.flush_if_dirty()
        body = self._client._load_dialog(
            self._client._next_id(), self._agent_id, path, int(compatibility), timeout)
        warnings = _reply_get(body, 'warnings') or []
        if isinstance(warnings, tuple):
            warnings = list(warnings)
        return DialogFileLoadResult(
            interaction_count=int(_reply_get(body, 'interaction_count', 0) or 0),
            warnings=list(warnings),
        )
