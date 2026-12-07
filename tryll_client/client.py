"""TryllClient — synchronous TCP client for the Tryll server.

Threading model:
  - A background reader thread continuously receives frames and dispatches them
    to registered pending requests via threading.Event.
  - The main (calling) thread sends requests and blocks on the Event.
  - All access to _pending is protected by _lock.
  - User callbacks run on the reader thread. A call that blocks on the Event
    there could never be answered, so it raises at once (see
    TryllClient._check_not_reader_thread); send_message_nowait and
    resume_nowait are the calls for a callback.
"""

from __future__ import annotations

import logging
import os
import socket
import sys
import threading
import time
from concurrent.futures import Future
from dataclasses import asdict, dataclass, field, is_dataclass
from pathlib import Path
from typing import Any, Callable, Mapping, Optional, Sequence, TYPE_CHECKING

from tryll_client._generated.call_stubs import CallStubs
from tryll_client.client_identity import client_platform, client_runtime
from tryll_client.codec import (
    BODY_ACK,
    BODY_ANSWER_TEXT,
    BODY_CREATE_AGENT_RESPONSE,
    BODY_CREATE_SESSION_RESPONSE,
    BODY_CREATE_STRING_STORAGE_RESPONSE,
    BODY_CREATE_EMBEDDED_STRING_STORAGE_RESPONSE,
    BODY_CREATE_VOICE_INPUT_RESPONSE,
    BODY_DOWNLOAD_COMPLETE,
    BODY_DOWNLOAD_PROGRESS,
    BODY_ERROR_RESPONSE,
    BODY_LIST_MODELS_RESPONSE,
    BODY_LOAD_MODEL_RESPONSE,
    BODY_CONNECTION_READY,
    BODY_NODE_EVENT,
    BODY_TTS_AUDIO_FORMAT_FRAME,
    BODY_TTS_AUDIO_FRAME,
    BODY_TTS_VISEME_FRAME,
    BODY_TURN_COMPLETE,
    BODY_WIRE_TRANSCRIPT_UPDATE,
    VARIABLE_VALUE_STRING,
    VARIABLE_VALUE_STRING_SET,
    decode,
    encode_audio_buffer,
    encode_change_agent_param,
    encode_change_params,
    encode_create_session,
    encode_create_agent,
    encode_create_string_storage,
    encode_create_embedded_string_storage,
    encode_create_voice_input,
    encode_destroy_string_storage,
    encode_destroy_embedded_string_storage,
    encode_download_model_request,
    encode_list_models_request,
    encode_get_memory_consumption_request,
    encode_debug_command_request,
    encode_load_model_request,
    encode_resume,
    encode_append_interactions_request,
    encode_import_dialog_request,
    encode_ensure_mutable_kb_request,
    encode_enumerate_mutable_kbs_request,
    encode_mutable_kb_write_request,
    encode_mutable_kb_delete_request,
    encode_mutable_kb_clear_request,
    encode_mutable_kb_query_request,
    encode_mutable_kb_get_request,
    encode_mutable_kb_list_request,
    encode_mutable_kb_stats_request,
    encode_export_mutable_kb_request,
    encode_import_mutable_kb_request,
    encode_save_game_memory_request,
    encode_load_game_memory_request,
    encode_set_inference_throttle,
    encode_set_session_locale_request,
    encode_unload_model_request,
    encode_update_agent_variables,
)
from tryll_client.audio import VISEME_NAMES, TtsVisemeEvent
from tryll_client.errors import (
    ErrorCode,
    TryllConnectionError,
    TryllError,
    TryllTimeoutError,
    _error_from_code,
)
from tryll_client.graph import (CancelMode, GraphDescription, HotwordBias, InferenceEngine, LingotionLicenceStatus,
                                LingotionStatus, MemoryPlacement, ModelDependency,
                                ModelInfo, ModelRole, ModelStatus, SamplingOverrides,
                                StringStorageKind, TtsCapabilities,
                                TtsEmotion, TtsInlineTag, TtsVoicePreset, TurnStatus)
from tryll_client.memory import MemorySnapshot, snapshot_from_fields
from tryll_client.kv_cache import AgentKvCacheInitialization
from tryll_client.protocol import PROTOCOL_VERSION
from tryll_client.throttle import AgentWorkload
from tryll_client.variables import VariableDecl, infer_variable_type
from tryll_client.voice_input import TranscriptUpdateKind
from tryll_client.wire import FramingError, recv_frame, send_frame

if TYPE_CHECKING:
    from tryll_client.mkb_snapshot import GameMemoryLoadResult, GameMemorySaveResult
    from tryll_client.mutable_kb import MutableKb, MutableKbInfo
    from tryll_client.voice import VoiceProfile
    from tryll_client.voice_input import VoiceInput

try:
    from tryll_client._generated.dispatch_table import MESSAGE_KIND as _MESSAGE_KIND
except ImportError:
    _MESSAGE_KIND: dict[int, str] = {}

# One logger for the whole package: `logging.getLogger("tryll_client")` is the
# name users configure. The client never installs a handler of its own.
_log = logging.getLogger('tryll_client')

# Default for a TtsAudioFrame without a pcm field; shared so the audio path
# does not build one per chunk.
_EMPTY_PCM = memoryview(b'')

# Frames in a row that may fail to decode before the reader gives the stream up
# as lost. One bad frame is dropped and the connection stays up; this many with
# no good frame between them mean the peer is not sending Tryll messages.
_MAX_UNDECODABLE_FRAMES_IN_A_ROW = 3

# What a call that waits for the server says when it is made on the reader
# thread. Each place adds whether its request went out.
_ON_READER_THREAD = (
    "This call waits for the server's reply, but it was made on the client's "
    "reader thread, inside a callback. Only that thread reads replies, so the "
    "call could never return. In a callback use send_message_nowait() or "
    "resume_nowait(), which do not wait, or hand the work to another thread.")


# The least time connect() waits for ConnectionReady on a connection that
# opened, however much of its timeout the TCP connect used up (never more than
# the timeout itself).
_READY_WAIT_FLOOR_S = 1.0


def _open_connection(host: str, port: int, deadline: float | None) -> socket.socket:
    """Open the TCP connection to *host*, inside one deadline for all its addresses.

    ``socket.create_connection((host, port), timeout)`` alone is not enough
    for a host name with several addresses: it tries them in the resolver's
    order and gives each one the full timeout. On Windows ``localhost``
    resolves to ``::1`` first, the Tryll server listens on ``127.0.0.1`` by
    default, and the refusal of ``::1`` takes about two seconds: a connect
    with a shorter timeout never got to ``127.0.0.1``, and every other one
    lost two seconds.

    So the addresses are resolved here and tried one by one, IPv4 first. Each
    attempt gets an equal share of the time that is left (the last one all of
    it), so one address that does not answer cannot use up the deadline.
    *deadline* is a ``time.monotonic()`` value, or ``None`` for no limit.

    Raises:
        TimeoutError: The last address tried did not answer in its share, or
            the deadline passed before every address was tried.
        OSError: The name does not resolve, or the last address tried refused
            the connection or cannot be reached.
    """
    addresses = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    # Stable: IPv4 addresses first, each family in the resolver's order.
    addresses.sort(key=lambda info: info[0] != socket.AF_INET)
    last_error: OSError | None = None
    for index, info in enumerate(addresses):
        share = None
        if deadline is not None:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError('timed out') from last_error
            share = remaining / (len(addresses) - index)
        try:
            # One numeric address, so this is one attempt with one timeout.
            return socket.create_connection(info[4][:2], share)
        except OSError as ex:
            last_error = ex
    if last_error is None:
        raise OSError(f'{host} has no address')
    raise last_error


def _callback_name(cb: Callable[..., Any]) -> str:
    return getattr(cb, '__qualname__', None) or repr(cb)


def _call_logged(cb: Callable[..., Any], *args: object) -> None:
    """Call a per-request callback on the reader thread and log what it raises.

    Never re-raises an ``Exception``: the reader thread must keep running.
    """
    try:
        cb(*args)
    except Exception:
        _log.exception('Callback %s raised', _callback_name(cb))


def _as_enum(enum_type: type, value: int) -> int:
    """Return wire number *value* as *enum_type*, or unchanged when unknown.

    A user callback gets the enum member for a number this client knows. A
    newer server may send one it does not: the reader thread must not raise
    for that, so the callback then gets the plain ``int``.
    """
    try:
        return enum_type(value)
    except ValueError:
        return value


def _same_executable(intended: Path, actual: Path) -> bool:
    """POSIX exe identity: realpath equality, then samefile when both exist.

    Covers /private prefixes, symlinked build dirs and case-insensitive APFS.
    """
    if os.path.realpath(intended) == os.path.realpath(actual):
        return True
    try:
        return os.path.samefile(intended, actual)
    except OSError:
        return False


# ── Pending request bookkeeping ───────────────────────────────────────────────


@dataclass(frozen=True)
class LoadModelResult:
    """What a :meth:`TryllClient.load_model` call actually got.

    Both fields describe the load that happened, not the load that was asked for.
    ``placement`` is ``Ram`` when a ``Vram`` request could not be honoured (no GPU
    backend, or a CPU-only Sherpa ONNX Runtime build), and it is the *resident*
    value when another session already loaded the model the other way — placement
    is fixed at load time and deliberately is not part of the model cache key, so
    the first loader wins.

    ``backend`` is the device actually serving the model (``"cuda"``, ``"vulkan"``,
    ``"rocm"``, ``"cpu"``, or an ONNX Runtime provider), and is empty when the load
    resolved no backend. A client never chooses it: which GPU API is available is a
    host decision, process-wide and one-shot for llama.cpp and compile-time for
    Sherpa.
    """
    placement: 'MemoryPlacement'
    backend: str


@dataclass
class EmbeddedStorageInfo:
    """What :meth:`TryllClient.create_embedded_string_storage` created.

    ``record_count`` is the number of strings in the storage and
    ``embedding_dim`` the vector size of its embedding model.
    """

    name: str = ''
    record_count: int = 0
    embedding_dim: int = 0


@dataclass
class _Pending:
    event: threading.Event = field(default_factory=threading.Event)
    body_type: int = 0
    fields: dict = field(default_factory=dict)
    text_parts: list[str] = field(default_factory=list)
    answer_cb: Callable[[dict], None] | None = None
    progress_cb: Callable[[dict], None] | None = None
    debug_info: str = ''
    tokens_generated: int = 0
    # TurnComplete.status as the wire number; read by _send_message.
    status: int = 0
    t_send: float = 0.0
    t_first_answer: float | None = None
    answer_chunk_count: int = 0
    # Set for non-blocking sends (send_message_nowait): the reader thread resolves it
    # with a TurnResult on TurnComplete, or a TryllError on ErrorResponse.
    # When future_result_none is True (resume_nowait), success resolves to None.
    # When future_result_fields is True, success resolves to the reply's fields.
    future: 'Future | None' = None
    future_result_none: bool = False
    future_result_fields: bool = False
    req_id: int = 0
    owner: object | None = None
    # Agent whose call this is: a blocking call (send_message, cancel,
    # destroy, a variable flush, ...) or a future the caller holds
    # (send_message_nowait, resume_nowait). 0 for a request of no agent, and
    # for one whose answer no caller gets (the cancel of a timed-out turn,
    # the variable update sent ahead of a nowait call). When the connection
    # drops, that agent's caller gets the error from this entry, so its
    # error callback is not called as well (see _connection_lost).
    agent_id: int = 0
    # Called on the reader thread when the terminal reply arrives and is not
    # an ErrorResponse, before the event is set and the future resolved. For
    # client state that follows the server's answer: unlike a done-callback
    # of the future it also runs when the future was failed from elsewhere
    # first (agent._pass_flush_error). Not called for a lost connection.
    on_accepted: Callable[[], None] | None = None
    # Dataclass reply. The stub path reads this and does not call asdict.
    body: Any = None

    def on_answer_text(self, fields: dict) -> None:
        # perf_counter (not monotonic): monotonic is 15.6 ms-coarse on Windows,
        # which quantises sub-tick TTFTs and pairs with t_send (see _send_message).
        now = time.perf_counter()
        if self.t_first_answer is None:
            self.t_first_answer = now
        self.answer_chunk_count += 1
        self.text_parts.append(fields.get('text', ''))
        if self.answer_cb:
            _call_logged(self.answer_cb, fields)

    def on_download_progress(self, fields: dict) -> None:
        if self.progress_cb:
            _call_logged(self.progress_cb, fields)

    def complete(self, body_type: int, fields: dict, body: Any = None) -> None:
        self.body_type = body_type
        self.fields = fields
        self.body = body
        if body_type == BODY_TURN_COMPLETE:
            self.debug_info = fields.get('debug_info', '')
            self.tokens_generated = fields.get('tokens_generated', 0)
            self.status = fields.get('status', 0)
        if self.on_accepted is not None and body_type != BODY_ERROR_RESPONSE:
            self.on_accepted()
        self.event.set()
        # Resolve the future (send_message_nowait / resume_nowait), if any.
        if self.future is not None and not self.future.done():
            if body_type == BODY_ERROR_RESPONSE:
                self.future.set_exception(
                    _error_from_code(*_error_parts(self.body, self.fields)))
            elif self.future_result_none:
                self.future.set_result(None)
            elif self.future_result_fields:
                self._ensure_fields()
                self.future.set_result(self.fields)
            else:
                from tryll_client.agent import TurnResult
                try:
                    result = TurnResult(
                        text=self.response_text,
                        status=TurnStatus(self.fields.get('status', 0)),
                        ttft_s=self.ttft_s,
                        tokens_generated=self.tokens_generated,
                        debug_info=self.debug_info,
                    )
                except ValueError as ex:
                    # A status number this client does not know. The turn is
                    # over all the same, so the future must not stay open: fail
                    # it (MalformedMessage) instead of raising on the reader.
                    _log.error(
                        'TurnComplete for request %d has an unknown status: %s',
                        self.req_id, ex)
                    self.future.set_exception(TryllError(
                        f'Malformed TurnComplete: {ex}', code=5001))
                else:
                    self.future.set_result(result)

    def wait(self, timeout: float) -> tuple[int, dict]:
        """Block until the reply arrives. Returns ``(body_type, fields)``."""
        self.wait_body(timeout)
        self._ensure_fields()
        return self.body_type, self.fields

    def wait_body(self, timeout: float):
        """Block until the reply arrives. Returns the dataclass, or the fields dict.

        Raises:
            TryllError: At once, when the caller is the reader thread of the
                owning client: the reply could only be read by the thread
                that waits for it here. This is the last net under every
                waiting call. The calls themselves check before they send
                (``TryllClient._check_not_reader_thread``).
            TryllTimeoutError: No reply within *timeout*.
        """
        if (self.owner is not None and not self.event.is_set()
                and self.owner._on_reader_thread()):
            with self.owner._lock:
                self.owner._pending.pop(self.req_id, None)
            raise TryllError(
                f'{_ON_READER_THREAD} The request was sent; its reply is dropped.')
        if not self.event.wait(timeout):
            if self.owner is not None:
                with self.owner._lock:
                    self.owner._pending.pop(self.req_id, None)
            if not self.event.is_set():
                raise TryllTimeoutError(f"Timeout ({timeout}s) waiting for server response")
        if self.body_type == BODY_ERROR_RESPONSE:
            raise _error_from_code(*_error_parts(self.body, self.fields))
        if self.body is not None:
            return self.body
        return self.fields

    def _ensure_fields(self) -> None:
        """Materialise a dict for callers that still read ``fields``. Stub wait_body skips this."""
        if self.fields or self.body is None:
            return
        if is_dataclass(self.body):
            self.fields = asdict(self.body)

    @property
    def response_text(self) -> str:
        return ''.join(self.text_parts)

    @property
    def ttft_s(self) -> float | None:
        """Seconds from send to first AnswerText chunk (None if no chunks arrived)."""
        if self.t_first_answer is None:
            return None
        return self.t_first_answer - self.t_send


class _TurnFuture(Future):
    """The Future ``send_message_nowait`` and ``resume_nowait`` return.

    A plain :class:`concurrent.futures.Future`, but for one case: only the
    reader thread can resolve it, so waiting for it on that thread
    (``result()`` in a callback) could never end. That raises
    :class:`TryllError` at once. Reading a Future that is already done is
    fine on any thread.
    """

    def __init__(self, client: 'TryllClient') -> None:
        super().__init__()
        self._client = client

    def result(self, timeout: float | None = None):
        self._check_wait()
        return super().result(timeout)

    def exception(self, timeout: float | None = None):
        self._check_wait()
        return super().exception(timeout)

    def _check_wait(self) -> None:
        if not self.done() and self._client._on_reader_thread():
            raise TryllError(
                "This Future is resolved by the client's reader thread, and "
                "result() / exception() was called on that thread, inside a "
                "callback, before it was done: the wait could never end. Use "
                "add_done_callback(), or wait for it on another thread.")


# ── TryllClient ───────────────────────────────────────────────────────────────


def _reply_get(body: Any, name: str, default: Any = None) -> Any:
    if body is None:
        return default
    if isinstance(body, dict):
        return body.get(name, default)
    return getattr(body, name, default)


def _error_parts(body: Any, fields: dict) -> tuple[str, int]:
    if isinstance(body, dict):
        return body.get('message', 'Unknown error'), body.get('code', 0)
    if body is not None and not isinstance(body, dict):
        message = getattr(body, 'message', None)
        code = getattr(body, 'code', None)
        if message is not None or code is not None:
            return message or 'Unknown error', code or 0
    return fields.get('message', 'Unknown error'), fields.get('code', 0)


class TryllClient(CallStubs):
    """Synchronous TCP session to the Tryll server.

    Usage::

        with TryllClient.connect("127.0.0.1", 9100) as client:
            client.create_session([(ModelRole.Language, InferenceEngine.LlamaCpp)])
            graph = GraphDescription().add_node(...).set_start_node(...)
            # Exit fields (e.g. default_exit="") live on each node's typed params
            with client.create_agent(graph) as agent:
                response = agent.send_message("Hello")

    Leaving the inner ``with`` block destroys the agent, leaving the outer one
    calls :meth:`shutdown`. Without ``with``, call ``agent.destroy()`` and
    ``client.shutdown()`` (or its alias :meth:`close`) yourself.
    """

    def __init__(self, sock: socket.socket) -> None:
        self._sock = sock
        self._lock = threading.Lock()
        # Separate from _lock, which guards the request-id counter and the
        # pending/callback maps. A frame is a length prefix plus a payload
        # written with one sendall(), and sendall() may make partial writes —
        # so two threads sending concurrently can interleave bytes and produce
        # a garbage length or FlatBuffer, killing the whole session. This is a
        # real path, not a theoretical one: AgentProxy._cancel() is documented
        # to run on a different thread from a blocking send, and
        # set_inference_throttle() is meant to be driven by a game-load loop
        # alongside agent traffic. Held only for the duration of the write, and
        # never together with _lock, so a blocking send cannot stall reply
        # dispatch. See finding 7 in
        # docs/review/inference-throttle-and-consumer-classes/code-review.md.
        self._write_lock = threading.Lock()
        self._pending: dict[int, _Pending] = {}
        self._tool_call_callbacks: dict[int, Callable[[str, str], None]] = {}
        self._tool_call_with_id_callbacks: dict[
            int, Callable[[str, str, str], None]
        ] = {}
        self._intent_classified_callbacks: dict[int, Callable[..., None]] = {}
        self._intent_llm_classified_callbacks: dict[int, Callable[..., None]] = {}
        self._attributes_classified_callbacks: dict[int, Callable[..., None]] = {}
        self._paused_callbacks: dict[int, Callable[[str, str], None]] = {}
        # Node each agent's turn is currently parked after; an entry exists only
        # while that agent is paused. Diagnostic — see AgentProxy.paused_node.
        self._paused_nodes: dict[int, str] = {}
        # Agents whose tool_call frames since their last pause (or turn end) were
        # delivered to a typed tool-call callback. That callback can answer with
        # resume_nowait(tool_results=[...]), so the following pause is resumable
        # even without set_on_paused. Read and cleared by the pause it precedes.
        self._tool_call_observed: set[int] = set()
        self._node_event_callbacks: dict[
            int, Callable[[str, str, list[tuple[str, str]]], None]
        ] = {}
        self._answer_text_callbacks: dict[int, Callable[[str, bool, bool], None]] = {}
        self._turn_complete_callbacks: dict[int, Callable[[TurnStatus, str, int], None]] = {}
        self._error_callbacks: dict[int, Callable[[TryllError], None]] = {}
        self._tts_audio_format_callbacks: dict[int, Callable[[str, int, int, int], None]] = {}
        self._tts_audio_callbacks: dict[int, Callable[[str, memoryview], None]] = {}
        self._tts_viseme_callbacks: dict[
            int, Callable[[str, list[TtsVisemeEvent]], None]
        ] = {}
        self._transcript_update_callbacks: dict[
            int, Callable[[TranscriptUpdateKind, str, int], None]
        ] = {}
        # How often each user callback has raised, keyed by (agent id or None,
        # callback name, exception type). Decides between a traceback and a
        # short line in _report_callback_failure.
        self._callback_failures: dict[tuple[int | None, str, type], int] = {}
        # Frames since the last good one that could not be decoded; touched by
        # the reader thread only (see _handle_frame).
        self._undecodable_frames = 0
        self._request_counter = 0
        self._session_id: int = 0
        self._connect_error: TryllError | None = None
        # Set by shutdown(). A connection this side closed is not a lost one:
        # the reader then ends without calling the agents' error callbacks.
        self._shutdown_requested = False
        # Why the reader thread ended, once it has (see _connection_lost).
        # No reply can arrive after that, so _register refuses every new
        # request with ConnectionDropped. Guarded by _lock.
        self._lost_reason: str | None = None
        self._ready_event = threading.Event()
        self._reader = threading.Thread(target=self._reader_loop, daemon=True, name='tryll-reader')
        self._reader.start()

    @classmethod
    def connect(
        cls,
        host: str = '127.0.0.1',
        port: int = 9100,
        timeout: float = 30.0,
    ) -> 'TryllClient':
        """Connect to the Tryll server and wait for ConnectionReady.

        The returned client is a context manager: ``with
        TryllClient.connect(...) as client:`` calls :meth:`shutdown` when the
        block ends.

        Args:
            host: Server host name or address.
            port: Server TCP port.
            timeout: Maximum seconds for the whole call: opening the TCP
                connection, then waiting for the server's
                ``ConnectionReady``. It ends with the call and does not
                limit how long the open connection may stay quiet. A host
                name with several addresses (``localhost`` is ``127.0.0.1``
                and ``::1``) is tried address by address, IPv4 first, and
                the addresses share the time. A connection that opened gets
                at least one second for ``ConnectionReady`` (or *timeout*,
                if that is shorter), so the call can take that much longer.

        Raises:
            TryllConnectionError: ``ConnectionFailed`` (1001) when the TCP
                connection cannot be opened (nothing listens on the port,
                the host is unreachable); the socket error is its
                ``__cause__``. ``ConnectionDropped`` (1002) when the peer
                closes the connection, or sends no Tryll frames, before
                ``ConnectionReady``; this is reported at once, not after
                *timeout*.
            TryllTimeoutError: ``Timeout`` (1003) when the TCP connection
                does not open within *timeout* (a host that does not answer;
                the socket's ``TimeoutError`` is its ``__cause__``), or no
                ``ConnectionReady`` arrives in what is left of it. On
                Windows the refusal of a local port takes about two seconds
                to arrive, so with a shorter *timeout* a port nothing
                listens on ends here, not in ``ConnectionFailed``.
            TryllError: ``ProtocolVersionMismatch`` (5004) when the server
                speaks another protocol version.
        """
        deadline = None if timeout is None else time.monotonic() + timeout
        try:
            sock = _open_connection(host, port, deadline)
        except TimeoutError as ex:
            # Before OSError: the socket's timeout is one, and it is not
            # "nothing listens there".
            raise TryllTimeoutError(
                f"Timeout ({timeout}s) opening the connection to {host}:{port}") from ex
        except OSError as ex:
            raise TryllConnectionError(
                f"Cannot connect to {host}:{port}: {ex}", ErrorCode.ConnectionFailed) from ex
        # The connect leaves its timeout on the socket. It was for the
        # connect only: the reader thread blocks in recv() for as long as the
        # server has nothing to say, and with the timeout left on it would
        # take a quiet connection for a lost one. Back to blocking before
        # that thread starts.
        sock.settimeout(None)
        client = cls(sock)
        if deadline is None:
            remaining = None
        else:
            # The server greets a new connection at once. A TCP connect that
            # used up nearly all of the deadline must not turn the open
            # connection into a ConnectionReady timeout, hence the floor.
            remaining = max(
                deadline - time.monotonic(), min(timeout, _READY_WAIT_FLOOR_S))
        if not client._ready_event.wait(remaining):
            client.shutdown()
            raise TryllTimeoutError(
                f"Timeout ({timeout}s) waiting for ConnectionReady from {host}:{port}")
        if client._connect_error is not None:
            err = client._connect_error
            client.shutdown()
            raise err
        return client

    @classmethod
    def run_and_connect(
        cls,
        *,
        exe: Path | str | None = None,
        host: str = '127.0.0.1',
        port: int = 9100,
        cwd: Path | None = None,
        extra_args: Sequence[str] = (),
        mode: str = '',
        project_name: str = '',
        project_id: str = '',
        project_dir: Path | str | None = None,
        storage_root: Path | str | None = None,
        log_dir: Path | str | None = None,
        stdout: Path | None = None,
        stderr: Path | None = None,
        start_timeout: float = 30.0,
        stop_timeout: float = 8.0,
        connect_timeout: float = 30.0,
        idle_shutdown_timeout: int = 60,
    ) -> 'ConnectedSession':
        """Spawn tryll_server and connect — recommended one-call factory.

        Starts a local server process (passing ``--port <port>`` and, unless
        *idle_shutdown_timeout* is 0, ``--idle-shutdown-timeout <N>`` on the
        command line), waits for its TCP port to be ready, then opens a
        session. The returned :class:`ConnectedSession` owns both the server
        process and the client; use it as a context manager to guarantee
        clean teardown::

            with TryllClient.run_and_connect(exe=Path("..."), port=9100) as session:
                session.client.create_session([(ModelRole.Language, InferenceEngine.LlamaCpp)])
                with session.client.create_agent(graph) as agent:
                    print(agent.send_message("hi"))

        If the connected server's advertised ``exe_path`` does not match *exe*
        (a stranger raced us onto the port), the connection is torn down, the
        wrong process is hard-killed, and a fresh server is spawned on a new
        free port — up to a few attempts before raising.

        Without *exe* the server is the one the environment variable
        ``TRYLL_SERVER_EXE`` names, else the one ``tryll-client install`` put
        in the per-user cache. Nothing is downloaded here: with no server
        installed the call raises ``FileNotFoundError``.

        Args:
            exe:             Path to ``tryll_server[.exe]``.  Optional; see
                             above and
                             :func:`~tryll_client.server_install.resolve_server_exe`.
            host:           Host for TCP probe and :meth:`connect` (default ``127.0.0.1``).
            port:            Port passed as ``--port`` to the server (default 9100).
            cwd:             Working directory for the child process (defaults to
                             ``exe.parent``).
            extra_args:      Additional CLI arguments after ``--port <port>``.
            mode:            ``--mode`` value. A shipped (Production) server, such as
                             the one bundled in the Unity or Unreal plugin, accepts
                             only ``client-dev``, which also needs *project_name*,
                             *project_dir* and *project_id*; without them the
                             server exits with code 4.
            project_name:    ``--project-name``.
            project_id:      ``--project-id`` (32 hexadecimal characters).
            project_dir:     ``--project-dir``.
            storage_root:    ``--storage-root`` (default ``<project_dir>/TryllStorage``
                             in ``client-dev``).
            log_dir:         ``--log-dir``.
            stdout:          File path for child stdout (``None`` = discard).
            stderr:          File path for child stderr (``None`` = discard).
            start_timeout:   Seconds to wait for the TCP port to open (default 30).
            stop_timeout:    Seconds to wait for graceful server exit (default 8).
            connect_timeout: Seconds for :meth:`connect`, that is the TCP
                             connect plus the wait for ``ConnectionReady``
                             (default 30).
            idle_shutdown_timeout: Seconds of idle after which the launched server
                self-exits (default 60); see :meth:`ManagedServer.start`. Pass 0
                only when the caller has its own explicit reap strategy.

        Returns:
            A :class:`ConnectedSession` whose server is running and client is
            connected.

        Raises:
            FileNotFoundError: If *exe* does not exist, or no *exe* was given
                               and no server is installed (the message says
                               to run ``tryll-client install``).
            LicenceNotAcceptedError: If the server comes from the per-user
                               cache and the Tryll licence is not accepted
                               (``tryll-client licence --accept``). A server
                               named by *exe* or ``TRYLL_SERVER_EXE`` is not
                               checked.
            ServerProcessExitedError: If the server exits before its port
                               opens (a missing project argument in
                               ``client-dev``, for example). Raised as soon
                               as the process is gone; ``exit_code`` is its
                               code.
            TimeoutError:      If the server is still running and its port
                               does not open within *start_timeout*.
                               Both are built-in classes or subclasses of
                               one: starting the process is not a call on a
                               connection, so neither is a ``TryllError``.
            TryllError:        If the session handshake fails (see
                               :meth:`connect`), or identity verification
                               keeps failing after a few retries.
        """
        from tryll_client.managed_server import ManagedServer
        from tryll_client.server_install import resolve_server_exe

        # Found once, before the first start: the identity check below
        # compares the connected server with this path.
        exe = resolve_server_exe(exe)

        # See TryllClient::RunAndConnect (C++) for the identical rationale:
        # auto-launch expects to reach the server it just spawned; a mismatch
        # means a stranger raced us onto the port. Fail closed rather than
        # silently adopting it.
        max_identity_attempts = 3
        last_mismatch_reason = ''

        for attempt in range(1, max_identity_attempts + 1):
            server = ManagedServer.start(
                exe=exe,
                host=host,
                port=port,
                cwd=cwd,
                extra_args=extra_args,
                mode=mode,
                project_name=project_name,
                project_id=project_id,
                project_dir=project_dir,
                storage_root=storage_root,
                log_dir=log_dir,
                stdout=stdout,
                stderr=stderr,
                start_timeout=start_timeout,
                stop_timeout=stop_timeout,
                idle_shutdown_timeout=idle_shutdown_timeout,
            )
            try:
                client = cls.connect(server.host, server.port, timeout=connect_timeout)
            except BaseException:
                # Spawn succeeded but connect/handshake failed: this process is
                # ours and no session was ever created on it, so hard-kill it
                # immediately rather than leaving it to self-exit on its idle
                # timer (or forever, if the caller passed idle_shutdown_timeout=0).
                server.terminate()
                raise

            server_exe = client.server_exe_path
            if server_exe:
                try:
                    intended = Path(exe).expanduser().resolve()
                    actual = Path(server_exe).resolve()
                    if sys.platform == 'win32':
                        mismatch = intended != actual
                    else:
                        mismatch = not _same_executable(intended, actual)
                except OSError:
                    mismatch = False

                if mismatch:
                    last_mismatch_reason = (
                        f"connected server exe '{actual}' does not match "
                        f"the launched exe '{intended}'"
                    )
                    _log.warning(
                        "%s - a stranger is holding the port (attempt %d/%d); "
                        "disconnecting and retrying on a fresh port",
                        last_mismatch_reason, attempt, max_identity_attempts,
                    )
                    client.shutdown()
                    server.terminate()
                    continue

            return ConnectedSession(server=server, client=client)

        raise TryllError(
            f'TryllClient.run_and_connect: gave up after {max_identity_attempts} '
            f'attempts - {last_mismatch_reason}'
        )


    @property
    def session_id(self) -> int:
        return self._session_id

    def set_session_locale(self, locale: str, timeout: float = 30.0) -> None:
        """Change the session language without tearing the session down.

        Same BCP-47 grammar as :meth:`create_session`'s ``locale``; an empty
        string *clears* the locale, restoring pre-locale behaviour everywhere.

            Applies to every agent, existing and future, from its next turn: TTS
            language and the locale template keys are read per turn, not captured.
            A new voice input picks up the new STT language hint; one already open
            keeps its recognizer. Storage paths re-resolve on the next load, but
            content already bound to a node (a Retrieve KB, canned lines) does NOT
            swap - those params are structural. Use this for the voice + template
            half of a language change; switching authored content still means
            recreating agents.

        Not turn-atomic: a turn already running may render its prompt under the
        old locale and synthesize under the new one. Send it between turns if
        that matters.

        Args:
            locale: BCP-47 tag (``"de"``, ``"pt-BR"``), or ``''`` to clear.
            timeout: Maximum seconds to wait for the server ``Ack``.

        Raises:
            TryllError: ``InvalidLocale`` (2004) when the tag is malformed.
        """
        self._call_set_session_locale(locale, timeout=timeout)

    def create_session(
        self,
        engines: 'Optional[Sequence[tuple[ModelRole | int, InferenceEngine | int]]]' = None,
        game_name: str = '',
        timeout: float = 30.0,
        locale: str = '',
        placement_hints: 'Optional[Mapping[str, MemoryPlacement | int]]' = None,
        hotword_hints: 'Optional[Mapping[str, HotwordBias | int]]' = None,
    ) -> None:
        """Create the logical session for this connection (mandatory, one-shot).

        Sends CreateSessionRequest and waits for CreateSessionResponse, which
        carries the server-allocated ``session_id`` (stored on :attr:`session_id`).
        Must be called exactly once after :meth:`connect` and before
        :meth:`create_agent` or any model/storage/voice call — those are rejected
        with ``SessionNotReady`` until the session exists.  A second call is
        rejected by the server with ``SessionAlreadyExists``.

        Args:
            engines: Optional, advisory: the engines this session expects to
                touch, as ``(role, engine)`` pairs — for example
                ``[(ModelRole.Language, InferenceEngine.LlamaCpp),
                (ModelRole.Tts, InferenceEngine.SherpaOnnx)]``.

                Passing nothing is legal and normal.  A model's engine comes from
                the server's catalog, so a load works whether or not this named the
                engine it needs; what the hint buys is *timing*, letting the server
                initialise those engines' backends at CreateSession rather than at
                first use.  Worth stating when that cost is large (an ORT CUDA cold
                start was measured in tens of seconds), or when a harness wants
                determinism about which engines a run touched.

                Only an out-of-range ordinal is rejected, with
                ``InvalidEngineSet`` (2005); a duplicate pair is logged and
                ignored.  One role may name several engines.
            game_name: Integration identifier for telemetry grouping (e.g. ``"qa-and-eval"``).
                       Leave empty for anonymous sessions.
            timeout: Maximum seconds to wait for the server response.
            placement_hints: Optional per-model memory placement, e.g.
                ``{"Llama 3.1 8B": MemoryPlacement.Ram}``.  Sparse: a model you do
                not list means :attr:`MemoryPlacement.Auto`.  These are *hints* —
                a host that cannot honour one downgrades it and reports what it
                actually did, so read the result from :meth:`load_model` rather
                than assuming.  ``LoadModelRequest.placement`` overrides a hint
                for a single load.
            hotword_hints: Optional per-model hotword biasing, e.g.
                ``{"Parakeet TDT 0.6B v3 (int8)": HotwordBias.On}``.  Sparse: a
                model you do not list follows its catalog entry, which biases
                when that entry sets a non-zero ``stt_hotwords_score``.

                Unlike ``placement_hints`` this is not downgradable.  Biasing
                needs beam-search decoding, which a recognizer fixes when it is
                built, so this selects *which recognizer* the session gets — and
                two sessions that disagree about one model hold two of them.
                ``On`` costs a few percent of decode time and changes that
                model's transcripts whether or not you pass a lexicon; ``Off``
                makes :meth:`create_voice_input` reject a
                ``hotwords_storage_path`` with ``HotwordBiasDisabled`` (4106)
                rather than accept it and bias nothing.
            locale: Optional session language as a BCP-47 tag (``"de"``, ``"de-DE"``,
                ``"pt-BR"``).  One setting the whole voice + text stack derives from:
                the default ``lang`` of every agent voice (``VoiceProfile.lang``), the
                language hint for multilingual STT models, ``loc/<locale>/`` siblings
                prefix relative storage paths prefer, and the ``language`` Mustache
                key a prompt can write a "reply in X" directive against.  Empty
                (default) leaves every one of those at its pre-locale behaviour.
                A malformed tag is rejected with ``InvalidLocale`` (2004).
        """
        body = self._rpc(
            lambda req_id: encode_create_session(
                req_id,
                [(int(role), int(engine)) for role, engine in (engines or [])],
                game_name=game_name,
                locale=locale,
                placement_hints={k: int(v) for k, v in (placement_hints or {}).items()},
                hotword_hints={k: int(v) for k, v in (hotword_hints or {}).items()},
                client_runtime=client_runtime(),
                client_platform=client_platform()),
            timeout)
        self._session_id = _reply_get(body, 'session_id', 0) or 0

    def set_inference_throttle(self, level: float) -> None:
        """Report how hard the server should yield the GPU back to the game.

        Fire-and-forget: no response, no error surfaced locally. Never sent
        automatically — a session that never calls this runs unthrottled,
        identically to a client on an older protocol version.

        Args:
            level: 0 = full speed (default), 1 = maximum yielding. Clamped
                server-side; out-of-range values do not raise here.
        """
        self._send_set_inference_throttle(float(level))

    def create_string_storage(
        self,
        name: str,
        strings: list[str] | None = None,
        file_path: str | None = None,
        timeout: float = 10.0,
    ) -> None:
        """Create a named StringStorage on the server.

        Provide either *strings* (inline list) or *file_path* (server-side file path).
        The storage can then be referenced by name in node params via ``string_storage``.
        """
        self._rpc(
            lambda req_id: encode_create_string_storage(
                req_id, name, strings=strings, file_path=file_path),
            timeout)

    def create_keyed_string_storage(
        self,
        name: str,
        keys: list[str],
        values: list[str],
        kind: StringStorageKind = StringStorageKind.Map,
        timeout: float = 10.0,
    ) -> None:
        """Create a Map or Multimap-kind StringStorage on the server.

        *keys* and *values* must be the same length.
        For ``Map`` kind all keys must be unique.

        The storage can then be referenced by name in ``IntentToInstructionNode``
        (and other keyed-consumer nodes) via the ``string_storage`` param.
        """
        self._call_create_string_storage(
            name, int(kind), values, keys, None, timeout=timeout)

    def destroy_string_storage(self, name: str, timeout: float = 10.0) -> None:
        """Destroy a named StringStorage on the server.

        Nodes that already hold the storage are unaffected.
        """
        self._call_destroy_string_storage(name, timeout=timeout)

    # The class lives at module level (and in the package root) now. The old
    # spelling ``TryllClient.EmbeddedStorageInfo`` stays as an alias.
    EmbeddedStorageInfo = EmbeddedStorageInfo

    def create_embedded_string_storage(
        self,
        name: str,
        config_path: str | None = None,
        strings: list[str] | None = None,
        embedding_model: str | None = None,
        timeout: float | None = None,
    ) -> EmbeddedStorageInfo:
        """Create a named EmbeddedStringStorage on the server.

        Path A: supply *config_path* (server-side ``*.json``).
        Path B: supply *strings* (inline list) + *embedding_model*.
        Returns an EmbeddedStorageInfo with record_count and embedding_dim.
        """
        if timeout is None:
            timeout = 120.0
        body = self._call_create_embedded_string_storage(
            name, config_path, strings, embedding_model, timeout=timeout)
        return EmbeddedStorageInfo(
            name=_reply_get(body, 'name', name) or name,
            record_count=_reply_get(body, 'record_count', 0) or 0,
            embedding_dim=_reply_get(body, 'embedding_dim', 0) or 0,
        )

    def ensure_mutable_kb(
        self,
        name: str,
        schema: str,
        timeout: float = 60.0,
    ) -> MutableKb:
        """Experimental: get-or-create a named mutable knowledge base."""
        from tryll_client.mutable_kb import MutableKb

        body = self._call_ensure_mutable_kb(name, schema, timeout=timeout)
        return MutableKb(
            self,
            _reply_get(body, 'name', name) or name,
            _reply_get(body, 'schema', schema) or schema,
        )

    def enumerate_mutable_kbs(self, timeout: float = 10.0) -> list[MutableKbInfo]:
        from tryll_client.mutable_kb import MutableKbInfo

        body = self._call_enumerate_mutable_kbs(timeout=timeout)
        stores = []
        for row in (_reply_get(body, 'stores') or []):
            stores.append(MutableKbInfo(
                name=_reply_get(row, 'name', '') or '',
                schema=_reply_get(row, 'schema', '') or '',
                live_count=int(_reply_get(row, 'live_count', 0) or 0),
                write_generation=int(_reply_get(row, 'write_generation', 0) or 0),
                materialized=bool(_reply_get(row, 'materialized', False)),
                bytes_estimate=int(_reply_get(row, 'bytes_estimate', 0) or 0),
            ))
        return stores

    def save_game_memory(
        self,
        path: str,
        save_id: str,
        timeout: float = 60.0,
    ) -> GameMemorySaveResult:
        from tryll_client.mkb_snapshot import GameMemorySaveResult

        body = self._call_save_game_memory(path, save_id, timeout=timeout)
        return GameMemorySaveResult(
            saved_at_ms=int(_reply_get(body, 'saved_at_ms', 0) or 0),
            store_count=int(_reply_get(body, 'store_count', 0) or 0),
        )

    def load_game_memory(
        self,
        path: str,
        embed_timing: int,
        compatibility: int = 0,
        timeout: float = 120.0,
    ) -> GameMemoryLoadResult:
        """Load a GameMemory file. ``embed_timing`` is required (Now or Lazy)."""
        from tryll_client.mkb_snapshot import (
            GameMemoryLoadResult,
            MutableKbEmbedTiming,
        )

        if int(embed_timing) not in (
            int(MutableKbEmbedTiming.Now),
            int(MutableKbEmbedTiming.Lazy),
        ):
            raise TryllError(
                'load_game_memory requires embed_timing Now or Lazy', 8107)
        body = self._call_load_game_memory(
            path, int(compatibility), int(embed_timing), timeout=timeout)
        warnings = _reply_get(body, 'warnings') or []
        if isinstance(warnings, tuple):
            warnings = list(warnings)
        return GameMemoryLoadResult(
            store_count=int(_reply_get(body, 'store_count', 0) or 0),
            warnings=list(warnings),
        )

    def _mutable_kb_write(self, name: str, schema: str, records: list, timeout: float) -> dict:
        from tryll_client.mutable_kb import MutableKbUpsert

        wire = []
        for rec in records:
            if isinstance(rec, MutableKbUpsert):
                wire.append(rec)
            elif isinstance(rec, dict):
                wire.append(MutableKbUpsert(id=rec.get('id', ''), text=rec.get('text', '')))
            else:
                wire.append(rec)
        return self._call_mutable_kb_write(name, schema, wire, timeout=timeout)

    def _mutable_kb_delete(self, name: str, ids: list[str], timeout: float) -> dict:
        return self._call_mutable_kb_delete(name, ids, timeout=timeout)

    def _mutable_kb_clear(self, name: str, timeout: float) -> dict:
        return self._call_mutable_kb_clear(name, timeout=timeout)

    def _mutable_kb_query(
        self, name: str, query_text: str, top_k: int, retrieval_mode: int, timeout: float,
    ) -> dict:
        return self._call_mutable_kb_query(
            name, query_text, top_k, retrieval_mode, timeout=timeout)

    def _mutable_kb_get(self, name: str, record_id: str, timeout: float) -> dict:
        return self._call_mutable_kb_get(name, record_id, timeout=timeout)

    def _mutable_kb_list(self, name: str, offset: int, limit: int, timeout: float) -> dict:
        return self._call_mutable_kb_list(name, offset, limit, timeout=timeout)

    def _mutable_kb_stats(self, name: str, timeout: float) -> dict:
        return self._call_mutable_kb_stats(name, timeout=timeout)

    def _export_mutable_kb(self, name: str, timeout: float) -> dict:
        return self._call_export_mutable_kb(name, timeout=timeout)

    def _import_mutable_kb(self, snapshot: object, compatibility: int, timeout: float) -> dict:
        return self._call_import_mutable_kb(
            lambda req_id: encode_import_mutable_kb_request(req_id, snapshot, compatibility),
            timeout=timeout)

    def _save_dialog(self, req_id: int, agent_id: int, path: str, save_id: str, timeout: float):
        return self._call_save_dialog(
            agent_id, path, save_id, timeout=timeout, request_id=req_id)

    def _load_dialog(
        self, req_id: int, agent_id: int, path: str, compatibility: int, timeout: float,
    ):
        return self._call_load_dialog(
            agent_id, path, compatibility, timeout=timeout, request_id=req_id)

    def destroy_embedded_string_storage(self, name: str, timeout: float = 10.0) -> None:
        """Destroy a named EmbeddedStringStorage on the server.

        Nodes that already hold the storage are unaffected.
        """
        self._call_destroy_embedded_string_storage(name, timeout=timeout)

    def create_voice_input(
        self,
        model_name: str,
        sample_rate: int = 16000,
        channels: int = 1,
        bits_per_sample: int = 16,
        vad_threshold: float = 0.5,
        vad_min_silence_ms: int = 1000,
        vad_speech_pad_ms: int = 250,
        hotwords_storage_path: str = '',
        hotwords_score: float = 1.5,
        timeout: float = 30.0,
    ) -> 'VoiceInput':
        """Create a server-side VoiceInput session for speech-to-text.

        Returns a :class:`~tryll_client.voice_input.VoiceInput` handle managing the
        server-side session.  Use as a context manager (recommended) for guaranteed
        cleanup.

        Args:
            model_name: Catalog name of the STT model, e.g.
                ``"Parakeet TDT 0.6B v3 (int8)"``.
            sample_rate: Sample rate of audio buffers you will push (Hz).
            channels: Channel count (1 = mono, typical for mic capture).
            bits_per_sample: Bit depth of raw PCM samples (only 16-bit is supported).
            vad_threshold: Silero VAD speech-probability threshold (0.0–1.0).
            vad_min_silence_ms: Silence duration (ms) that closes a speech segment.
            vad_speech_pad_ms: Padding (ms) added around detected speech.
            hotwords_storage_path: Relative path (resolved against the session
                storage folder) to a ``StringStorage`` (kind=List) config whose
                phrases the STT decoder will bias toward.  Loaded on demand — no
                prior ``create_string_storage`` needed.  Pass an empty string
                (default) to disable hotword biasing.
            hotwords_score: How strongly matched phrases are weighted against
                one another during beam search.  Measured on Parakeet TDT
                0.6B v3: 1.8 recovered 5 of 8 target terms, 2.5 recovered 6
                of 8.  A lexicon line may override this for itself by ending
                with ``:<number>``.
            timeout: Maximum seconds to wait for the server response.

        Raises:
            TryllError: If the model cannot be found, the hotwords
                storage file is missing, or the request times out.
        """
        from tryll_client.voice_input import VoiceInput

        body = self._rpc(
            lambda req_id: encode_create_voice_input(
                req_id, model_name,
                sample_rate, channels, bits_per_sample,
                vad_threshold, vad_min_silence_ms, vad_speech_pad_ms,
                hotwords_storage_path, hotwords_score,
            ),
            timeout)
        return VoiceInput(self, _reply_get(body, 'voice_input_id'))

    _DEFAULT_CREATE_AGENT_TIMEOUT = 30.0

    def create_agent(
        self,
        graph: GraphDescription,
        enable_diagnostics: bool = False,
        timeout: float | None = None,
        maintain_dialogue_history: bool = True,
        variables: dict[str, Any] | None = None,
        kv_cache_initialization: AgentKvCacheInitialization | int =
            AgentKvCacheInitialization.AllocateOnly,
        workload: AgentWorkload | int = AgentWorkload.Interactive,
        voice: 'VoiceProfile | None' = None,
    ) -> 'AgentProxy':
        """Create a server-side agent and return a proxy handle.

        Args:
            graph: Fully-built graph description.
            enable_diagnostics: When True the server serialises per-node execution
                data into TurnComplete.debug_info for every turn.
            timeout: Maximum seconds to wait for the response.  Defaults to 30 s.
            maintain_dialogue_history: When True (default) the agent keeps its full
                dialogue history. When False the history is discarded after each
                turn — a stateless agent, useful for technical/classification
                agents that should not store or project prior turns.
            variables: Declares this agent's per-agent variables — a
                ``{name: initial_value}`` mapping. Values may be consumed from
                Mustache templates as ``{{var.<name>}}`` and the
                Retrieve/ClassifyIntent filter grammar as ``{"var": "<name>"}``.
                Values may instead be ``VariableDecl(initial_value,
                allow_output_substitution=True)`` to permit output marker
                substitution for that declaration. Plain values default the
                permission to False. The wire type is
                inferred from each value (``bool``/``int``/``float``/``str``/
                ``set`` or ``list`` of ``str``) and locked for the agent's
                lifetime; this is the complete declaration — later writes to
                undeclared names raise ``TryllError`` (3013).
            workload: :class:`AgentWorkload` (or its ordinal). Whether a human
                ever waits on this agent's turns — pass
                ``AgentWorkload.Background`` for world-logic/evaluator agents so
                the inference scheduler paces or defers their work first under
                GPU pressure. Purely a scheduling hint; it never changes node
                semantics. Fixed for the agent's lifetime — it is not a node
                parameter, so ``change_param`` cannot alter it; recreate the
                agent instead.
            voice: The agent's :class:`~tryll_client.voice.VoiceProfile`
                (protocol v27). Required when any node speaks (Speak,
                GenerateAndSpeak): creation fails with AgentVoiceRequired
                (3025) without it. Change it later with
                :meth:`AgentProxy.set_voice`.
        """
        from copy import deepcopy

        from tryll_client.agent import AgentProxy

        if timeout is None:
            timeout = self._DEFAULT_CREATE_AGENT_TIMEOUT

        declared: dict[str, tuple[int, Any]] = {}
        wire_variables: list[tuple[str, int, Any, bool]] = []
        for name, entry in (variables or {}).items():
            if isinstance(entry, VariableDecl):
                value = entry.value
                allow_output_substitution = entry.allow_output_substitution
            else:
                value = entry
                allow_output_substitution = False

            value_type = infer_variable_type(value)
            if allow_output_substitution and value_type == VARIABLE_VALUE_STRING_SET:
                raise TryllError(
                    f"variable '{name}': allow_output_substitution is not "
                    f"supported for set<string>",
                    code=3015,
                )
            if (
                allow_output_substitution
                and value_type == VARIABLE_VALUE_STRING
                and isinstance(value, str)
                and len(value.encode('utf-8')) > 2048
            ):
                raise TryllError(
                    f"variable '{name}': enabled substitution string exceeds "
                    f"2048 UTF-8 bytes",
                    code=3015,
                )
            if allow_output_substitution and (
                '__' in name or name.endswith('_')
            ):
                raise TryllError(
                    f"variable '{name}': allow_output_substitution requires a "
                    f"marker-safe name (no '__', must not end with '_')",
                    code=3015,
                )
            declared[name] = (value_type, value)
            wire_variables.append(
                (name, value_type, value, bool(allow_output_substitution))
            )

        body = self._call_create_agent(
            lambda req_id: encode_create_agent(
                req_id, graph, graph.default_model_name, enable_diagnostics,
                maintain_dialogue_history, wire_variables, int(kv_cache_initialization),
                int(workload), voice,
            ),
            timeout=timeout)
        node_baselines = {
            node.name: deepcopy(node.params) for node in graph.nodes
        }
        return AgentProxy(
            self, _reply_get(body, 'agent_id'), node_baselines=node_baselines, variables=declared,
        )

    def list_models(self, timeout: float = 10.0) -> list[ModelInfo]:
        """Request every model in the server's catalog.

        Each :class:`~tryll_client.graph.ModelInfo` says what the model is
        (``model_type``, ``engine``, ``audience``), where it is (``status``,
        ``local_path``, ``files``) and what the catalog declares for it
        (``context_size``, ``default_sampling``, ``tool_call_support``,
        ``languages``, ``tts_capabilities``).
        """
        fields = self._call_list_models(timeout=timeout)
        if not isinstance(fields, dict):
            fields = {'models': _reply_get(fields, 'models') or []}
        return [
            ModelInfo(
                name=m['name'],
                status=ModelStatus(m['status']),
                hf_repo=m['hf_repo'],
                size_bytes=m['size_bytes'],
                languages=tuple(m.get('languages') or ()),
                dependencies=tuple(
                    ModelDependency(
                        id=d['id'],
                        role=d['role'],
                        status=ModelStatus(d['status']),
                        size_bytes=d.get('size_bytes', 0),
                        folder=d.get('folder', ''),
                        local_path=d.get('local_path', ''),
                        failure_reason=d.get('failure_reason', ''),
                    )
                    for d in (m.get('dependencies') or ())
                ),
                model_type=m.get('model_type') or '',
                engine=m.get('engine') or '',
                audience=m.get('audience') or '',
                context_size=m.get('context_size') or 0,
                files=tuple(m.get('files') or ()),
                default_sampling=(
                    SamplingOverrides(**sampling)
                    if (sampling := m.get('default_sampling'))
                    else None
                ),
                local_path=m.get('local_path') or '',
                tool_call_support=m.get('tool_call_support') or '',
                tts_capabilities=(
                    TtsCapabilities(
                        voice_description=caps.get('voice_description', False),
                        delivery_instruction=caps.get('delivery_instruction', False),
                        reference_voice=caps.get('reference_voice', False),
                        speed=caps.get('speed', False),
                        language_per_call=caps.get('language_per_call', False),
                        expressiveness=caps.get('expressiveness', False),
                        num_speakers=caps.get('num_speakers', 0),
                        loudness=caps.get('loudness', False),
                        emotions=tuple(
                            TtsEmotion(name=e.get('name', ''), guide=e.get('guide', ''))
                            for e in (caps.get('emotions') or ())
                        ),
                        voice_presets=tuple(
                            TtsVoicePreset(
                                id=p.get('id', ''),
                                label=p.get('label', ''),
                                description=p.get('description', ''),
                            )
                            for p in (caps.get('voice_presets') or ())
                        ),
                        inline_tags=tuple(
                            TtsInlineTag(
                                token=t.get('token', ''),
                                kind=t.get('kind', ''),
                                verification=t.get('verification', ''),
                            )
                            for t in (caps.get('inline_tags') or ())
                        ),
                    )
                    if (caps := m.get('tts_capabilities'))
                    else None
                ),
                provider=m.get('provider') or '',
                footprint_bytes=m.get('footprint_bytes') or 0,
            )
            for m in fields.get('models', [])
        ]

    def import_lingotion_pack(self, pack_path: 'str | os.PathLike[str]', timeout: float = 600.0) -> list[str]:
        """Import a ``.lingotion`` voice pack into the server's Lingotion folder.

        ``pack_path`` is a path on the server's machine. Every voice and size in
        the pack becomes a TTS model named ``Lingotion: <voice> (<size>)``, listed
        by :meth:`list_models` at once. Returns the names of the models added
        (empty when they were all installed already).

        Raises :class:`TryllError` with 6010 when Lingotion is unavailable, 6011
        when Lingotion rejects the pack, 6009 in Client Prod.
        """
        body = self._call_import_lingotion_pack(os.fspath(pack_path), timeout=timeout)
        return list(_reply_get(body, 'added_models') or [])

    def delete_model(self, model_name: str, timeout: float = 300.0) -> None:
        """Delete a model's files. For a Lingotion voice, delete it from the
        Lingotion folder and drop it from the model list (no restart).

        Raises :class:`TryllError` with 6012 when an agent still uses the model.
        """
        self._call_delete_model(model_name, timeout=timeout)

    def get_lingotion_status(self, timeout: float = 10.0) -> LingotionStatus:
        """Whether Lingotion voices are available and how the licence check went."""
        body = self._call_get_lingotion_status(timeout=timeout)
        return LingotionStatus(
            enabled=bool(_reply_get(body, 'enabled', False)),
            available=bool(_reply_get(body, 'available', False)),
            unavailable_reason=_reply_get(body, 'unavailable_reason', '') or '',
            folder=_reply_get(body, 'folder', '') or '',
            licence=LingotionLicenceStatus(_reply_get(body, 'licence', 0) or 0),
            voice_count=int(_reply_get(body, 'voice_count', 0) or 0),
        )

    def get_memory_consumption(self, timeout: float = 10.0) -> MemorySnapshot:
        """Pull a server-wide RAM/VRAM snapshot.

        Session-scoped (must follow create_session) but the numbers cover every
        session on the process — the same view as the server monitor. Never
        fails with AgentBusy.
        """
        body = self._call_get_memory_consumption(timeout=timeout)
        return snapshot_from_fields({'snapshot': _reply_get(body, 'snapshot')})

    def load_model(
        self,
        model_name: str,
        timeout: float = 300.0,
        placement: 'MemoryPlacement | int | None' = None,
    ) -> LoadModelResult:
        """Explicitly load and pin a model into memory.

        The model stays in memory until :meth:`unload_model` is called,
        regardless of whether any agents are using it.
        Raises :class:`TryllError` if the model cannot be resolved or loaded.

        Args:
            placement: Where to put this model, for this load only, overriding any
                per-model hint the session declared.  ``None`` (the default) means
                "no opinion" — the session hint applies.  Passing
                :attr:`MemoryPlacement.Auto` is therefore a real override meaning
                "host policy", which is distinct from not asking: without that
                distinction a stale ``Ram``/``Vram`` hint could never be undone for
                the lifetime of the session.

                Still a hint — an unsatisfiable value is downgraded, not an error.

        Returns:
            :class:`LoadModelResult` — where the model actually ended up and which
            backend is serving it.  Read this rather than assuming the request was
            honoured: a ``Vram`` request on a host with no GPU backend reports
            ``Ram``, and a model another session already loaded reports its
            resident placement.  A mismatch against an explicit request is also
            logged at warning level.
        """
        body = self._call_load_model(
            model_name,
            int(placement) if placement is not None else 0,
            placement is not None,
            timeout=timeout)
        resolved = MemoryPlacement(_reply_get(body, 'placement_resolved', 0) or 0)
        result = LoadModelResult(
            placement=resolved, backend=_reply_get(body, 'backend', '') or '')

        # Only compared when this call actually asked for something. Without an
        # explicit placement the session's hint applies, and the client would have
        # to re-derive that hint to know whether the answer differs — so a
        # difference there is not something this call can honestly report on.
        if placement is not None and MemoryPlacement(int(placement)) not in (
                MemoryPlacement.Auto, resolved):
            _log.warning(
                'load_model(%r): asked for %s, got %s (backend %r). An '
                'unsatisfiable request is downgraded rather than failed, and a '
                'model already resident under a different placement keeps the '
                'resident one.',
                model_name, MemoryPlacement(int(placement)).name, resolved.name,
                result.backend)
        return result

    def unload_model(self, model_name: str, timeout: float = 30.0) -> None:
        """Unpin a previously pinned model.

        If no agents are currently using the model it is freed immediately;
        otherwise it will be freed when the last agent using it is destroyed.
        """
        self._call_unload_model(model_name, timeout=timeout)

    def download_model(
        self,
        model_name: str,
        on_progress: Callable[[str, int, int, float], None] | None = None,
        timeout: float = 1800.0,
    ) -> None:
        """Initiate a model download on the server and block until complete.

        *on_progress* is called with (model_name, bytes_downloaded, total_bytes, percent)
        for each progress frame received. Raises TryllError on failure: with the
        server's code when it rejects the request, and with ``DownloadFailed``
        (6001) and the server's reason when the download itself fails.
        """
        self._check_not_reader_thread()
        req_id = self._next_id()
        data = encode_download_model_request(req_id, model_name)

        def _progress_dispatch(fields: dict) -> None:
            if on_progress:
                # Keyed by a request, not an agent: a failure is logged only.
                self._invoke_user_callback(
                    None,
                    on_progress,
                    fields.get('model_name', ''),
                    fields.get('bytes_downloaded', 0),
                    fields.get('total_bytes', 0),
                    fields.get('percent', 0.0),
                )

        pending = _Pending(progress_cb=_progress_dispatch)
        self._register(req_id, pending)
        self._send_request(req_id, data)
        _, fields = pending.wait(timeout)
        if not fields.get('success', False):
            # DownloadComplete carries a reason but no code of its own.
            raise TryllError(
                fields.get('error') or 'Download failed', ErrorCode.DownloadFailed)

    def send_debug_command(
        self,
        command: str,
        payload: str = "",
        *,
        await_response: bool = True,
        timeout: float = 10.0,
    ) -> str:
        """Send a dev-only debug command to the server.

        The server handles this only in non-Production builds with
        ``debug_commands.enabled = true``; otherwise it returns a TryllError.

        ``command`` is a verb (e.g. ``"crash"``); ``payload`` is verb-specific
        (for ``crash`` it is the mode token: ``nullderef`` | ``abort`` | ``throw``
        | ``throw_posted`` | ``stackoverflow`` | ``fastfail``; empty defaults to
        ``nullderef``).

        Set ``await_response=False`` for fatal verbs like ``crash`` that kill the
        server and never reply — the call sends the frame and returns immediately;
        the caller detects success via the ensuing TCP disconnect.  When
        ``await_response`` is True, returns the server's ``result`` string.
        """
        req_id = self._next_id()
        data = encode_debug_command_request(req_id, command, payload)
        if not await_response:
            self._send(data)
            return ""
        self._check_not_reader_thread()
        pending = _Pending()
        self._register(req_id, pending)
        self._send_request(req_id, data)
        _, fields = pending.wait(timeout)
        return fields.get('result', '')

    def wait_for_disconnect(self, timeout: float = 10.0) -> bool:
        """Block until the server drops the connection, or *timeout* elapses.

        The reader thread exits when the socket reaches EOF / resets (e.g. the
        server process died), so joining it is a reliable disconnect signal.
        Returns True if the connection dropped within *timeout*. Used after a
        fatal debug command (``crash``) whose only success signal is the drop.
        """
        self._reader.join(timeout)
        return not self._reader.is_alive()

    def shutdown(self) -> None:
        """Close the socket and stop the reader thread.

        Calls still waiting for a reply fail with ``ConnectionDropped``
        (1002). The agents' error callbacks are not called for a connection
        this side closes. Safe to call more than once.
        """
        self._shutdown_requested = True
        try:
            self._sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            self._sock.close()
        except OSError:
            pass

    def close(self) -> None:
        """Alias of :meth:`shutdown`, the name Python resources usually have."""
        self.shutdown()

    def __enter__(self) -> 'TryllClient':
        return self

    def __exit__(self, *exc: object) -> None:
        self.shutdown()


    # ── Internal ──────────────────────────────────────────────────────────────

    def _send(self, data: bytes) -> None:
        """Write one frame, serialized against every other sender.

        The single outbound path for this client — nothing in this module calls
        send_frame() directly. See _write_lock's note in __init__.

        Raises:
            TryllConnectionError: ``ConnectionDropped`` (1002) when the socket
                is closed or the write fails; the socket error is its
                ``__cause__``.
        """
        try:
            with self._write_lock:
                send_frame(self._sock, data)
        except OSError as ex:
            raise TryllConnectionError(
                f'Connection closed: cannot send ({ex})', ErrorCode.ConnectionDropped) from ex

    def _send_request(self, req_id: int, data: bytes) -> None:
        """Send the frame of a request that has a waiting entry.

        A frame that cannot be written gets no reply, so the entry is removed
        before the error goes to the caller.
        """
        try:
            self._send(data)
        except BaseException:
            with self._lock:
                self._pending.pop(req_id, None)
            raise

    def _on_reader_thread(self) -> bool:
        """True when the caller is this client's reader thread, that is,
        inside one of its callbacks."""
        return threading.current_thread() is self._reader

    def _check_not_reader_thread(self) -> None:
        """Refuse a call that waits for a reply when it is made in a callback.

        The reader thread is the only one that reads replies. A call that
        waits for one there would block the thread that has to deliver it,
        until its timeout (120 s for ``send_message``), with every other
        frame of the connection stuck behind it. Called before anything is
        sent, so a refused call has no effect on the server.

        Raises:
            TryllError: The caller is the reader thread. Code 0.
        """
        if self._on_reader_thread():
            raise TryllError(f'{_ON_READER_THREAD} Nothing was sent.')

    def _next_id(self) -> int:
        with self._lock:
            self._request_counter += 1
            return self._request_counter

    def _register(self, req_id: int, pending: _Pending) -> None:
        """Add the waiting entry of a request that is about to be sent.

        Raises:
            TryllConnectionError: ``ConnectionDropped`` (1002) when the
                reader thread has ended. Nothing would read the reply, and
                the first write after the server closed the connection can
                still succeed, so without this check the call would wait
                for its whole timeout. Nothing is sent and no entry is left.
        """
        pending.req_id = req_id
        pending.owner = self
        with self._lock:
            if self._lost_reason is not None:
                raise TryllConnectionError(
                    f'{self._lost_reason}: the request was not sent',
                    ErrorCode.ConnectionDropped)
            self._pending[req_id] = pending

    def _rpc(
        self,
        encode,
        timeout: float,
        expected: type | None = None,
        request_id: int | None = None,
        *,
        as_fields: bool = False,
        agent_id: int = 0,
    ):
        """Register, send, and return the reply. No asdict unless ``as_fields``.

        ``request_id`` reuses an id the caller already allocated. ``expected`` is
        the generated dataclass of the request's terminal body. A different
        dataclass is a protocol error (MalformedMessage, 5001). ``agent_id`` is
        the agent the request is for, 0 for none; the generated stubs pass it
        (see ``_Pending.agent_id``).

        Raises :class:`TryllError` at once, and sends nothing, when called on
        the reader thread (see :meth:`_check_not_reader_thread`).
        """
        self._check_not_reader_thread()
        req_id = self._next_id() if request_id is None else int(request_id)
        # Encode first: a request that cannot be built leaves no waiting entry.
        data = encode(req_id)
        pending = _Pending(agent_id=agent_id)
        self._register(req_id, pending)
        self._send_request(req_id, data)
        body = pending.wait_body(timeout)
        if expected is not None and is_dataclass(body) and not isinstance(body, expected):
            raise TryllError("unexpected reply", ErrorCode.MalformedMessage)
        if as_fields:
            pending._ensure_fields()
            if pending.fields:
                return pending.fields
            if isinstance(body, dict):
                return body
            return {}
        return body

    def _register_error_callback(
        self, agent_id: int, cb: Callable[[TryllError], None]
    ) -> None:
        with self._lock:
            self._error_callbacks[agent_id] = cb

    def _unregister_error_callback(self, agent_id: int) -> None:
        with self._lock:
            self._error_callbacks.pop(agent_id, None)

    def _invoke_user_callback(
        self,
        agent_id: int | None,
        cb: Callable[..., None],
        *args: object,
    ) -> None:
        """Invoke a user callback; log a failure and surface it via the per-agent
        error callback.

        *agent_id* is ``None`` for a callback that belongs to no agent (transcript
        updates are keyed by a voice input, download progress by a request): a
        failure there is logged only.

        Never re-raises an ``Exception``: the reader thread must keep running.
        """
        try:
            cb(*args)
        except Exception as ex:
            self._report_callback_failure(agent_id, cb, ex)

    def _report_callback_failure(
        self,
        agent_id: int | None,
        cb: Callable[..., None],
        ex: Exception,
    ) -> None:
        """Failure half of :meth:`_invoke_user_callback`: always log, then call the
        agent's error callback if one is set.

        Split out so a hot path (TTS audio) can call its callback inline and
        pay for nothing here unless the callback raises. The error callback
        itself is guarded: its failure is logged and goes no further.

        The traceback is logged for the first failure of a callback with a
        given exception type; a repeat gets one line. A callback with a bug
        raises on every audio chunk or token, and a traceback for each would
        flood the log and slow the only frame reader. The error callback is
        called every time.
        """
        name = _callback_name(cb)
        who = name if agent_id is None else f'{name} of agent {agent_id}'
        key = (agent_id, name, type(ex))
        with self._lock:
            failures = self._callback_failures.get(key, 0) + 1
            self._callback_failures[key] = failures
            err_cb = None if agent_id is None else self._error_callbacks.get(agent_id)
        if failures == 1:
            _log.exception('User callback %s raised', who, exc_info=ex)
        else:
            _log.error(
                'User callback %s raised again (%d times now): %s: %s',
                who, failures, type(ex).__name__, ex)
        if err_cb is None:
            return
        self._call_error_callback(
            agent_id, err_cb, TryllError(f'Client callback failed: {ex}', code=0))

    @staticmethod
    def _call_error_callback(
        agent_id: int,
        cb: Callable[[TryllError], None],
        error: TryllError,
    ) -> None:
        """Call an agent's error callback. If it raises, that is logged and
        goes no further: it runs on the reader thread."""
        try:
            cb(error)
        except Exception:
            _log.exception('Error callback of agent %d raised', agent_id)

    def _register_tool_call_callback(self, agent_id: int, cb: Callable[[str, str], None]) -> None:
        with self._lock:
            self._tool_call_callbacks[agent_id] = cb

    def _unregister_tool_call_callback(self, agent_id: int) -> None:
        with self._lock:
            self._tool_call_callbacks.pop(agent_id, None)

    def _register_tool_call_with_id_callback(
        self,
        agent_id: int,
        cb: Callable[[str, str, str], None],
    ) -> None:
        with self._lock:
            self._tool_call_with_id_callbacks[agent_id] = cb

    def _unregister_tool_call_with_id_callback(self, agent_id: int) -> None:
        with self._lock:
            self._tool_call_with_id_callbacks.pop(agent_id, None)

    def _register_intent_classified_callback(
        self,
        agent_id: int,
        cb: Callable[..., None],
    ) -> None:
        with self._lock:
            self._intent_classified_callbacks[agent_id] = cb

    def _unregister_intent_classified_callback(self, agent_id: int) -> None:
        with self._lock:
            self._intent_classified_callbacks.pop(agent_id, None)

    def _register_intent_llm_classified_callback(
        self,
        agent_id: int,
        cb: Callable[..., None],
    ) -> None:
        with self._lock:
            self._intent_llm_classified_callbacks[agent_id] = cb

    def _unregister_intent_llm_classified_callback(self, agent_id: int) -> None:
        with self._lock:
            self._intent_llm_classified_callbacks.pop(agent_id, None)

    def _register_attributes_classified_callback(
        self,
        agent_id: int,
        cb: Callable[..., None],
    ) -> None:
        with self._lock:
            self._attributes_classified_callbacks[agent_id] = cb

    def _unregister_attributes_classified_callback(self, agent_id: int) -> None:
        with self._lock:
            self._attributes_classified_callbacks.pop(agent_id, None)

    def _register_paused_callback(self, agent_id: int, cb: Callable[[str, str], None]) -> None:
        with self._lock:
            self._paused_callbacks[agent_id] = cb

    def _unregister_paused_callback(self, agent_id: int) -> None:
        with self._lock:
            self._paused_callbacks.pop(agent_id, None)

    def _get_paused_node(self, agent_id: int) -> str:
        with self._lock:
            return self._paused_nodes.get(agent_id, '')

    def _register_node_event_callback(
        self,
        agent_id: int,
        cb: Callable[[str, str, list[tuple[str, str]]], None],
    ) -> None:
        with self._lock:
            self._node_event_callbacks[agent_id] = cb

    def _unregister_node_event_callback(self, agent_id: int) -> None:
        with self._lock:
            self._node_event_callbacks.pop(agent_id, None)

    def _register_answer_text_callback(self, agent_id: int, cb: Callable[[str, bool, bool], None]) -> None:
        with self._lock:
            self._answer_text_callbacks[agent_id] = cb

    def _unregister_answer_text_callback(self, agent_id: int) -> None:
        with self._lock:
            self._answer_text_callbacks.pop(agent_id, None)

    def _register_turn_complete_callback(self, agent_id: int, cb: Callable) -> None:
        with self._lock:
            self._turn_complete_callbacks[agent_id] = cb

    def _unregister_turn_complete_callback(self, agent_id: int) -> None:
        with self._lock:
            self._turn_complete_callbacks.pop(agent_id, None)

    def _register_tts_audio_format_callback(
        self,
        agent_id: int,
        cb: Callable[[str, int, int, int], None],
    ) -> None:
        with self._lock:
            self._tts_audio_format_callbacks[agent_id] = cb

    def _unregister_tts_audio_format_callback(self, agent_id: int) -> None:
        with self._lock:
            self._tts_audio_format_callbacks.pop(agent_id, None)

    def _register_tts_audio_callback(
        self,
        agent_id: int,
        cb: Callable[[str, memoryview], None],
    ) -> None:
        with self._lock:
            self._tts_audio_callbacks[agent_id] = cb

    def _unregister_tts_audio_callback(self, agent_id: int) -> None:
        with self._lock:
            self._tts_audio_callbacks.pop(agent_id, None)

    def _register_tts_viseme_callback(
        self,
        agent_id: int,
        cb: Callable[[str, list[TtsVisemeEvent]], None],
    ) -> None:
        with self._lock:
            self._tts_viseme_callbacks[agent_id] = cb

    def _unregister_tts_viseme_callback(self, agent_id: int) -> None:
        with self._lock:
            self._tts_viseme_callbacks.pop(agent_id, None)

    def _register_transcript_update_callback(
        self,
        voice_input_id: int,
        cb: Callable[[TranscriptUpdateKind, str, int], None],
    ) -> None:
        """Register a callback for WireTranscriptUpdate frames for this voice input.

        Callback signature: (kind: TranscriptUpdateKind, text: str,
        audio_ms_consumed: int). ``kind`` is a plain int for a number this
        client does not know.
        """
        with self._lock:
            self._transcript_update_callbacks[voice_input_id] = cb

    def _unregister_transcript_update_callback(self, voice_input_id: int) -> None:
        with self._lock:
            self._transcript_update_callbacks.pop(voice_input_id, None)

    def _unregister_all_agent_callbacks(self, agent_id: int) -> None:
        """Drop everything this client holds for an agent that no longer exists.

        Every per-agent callback map, plus the pause bookkeeping. Called by
        ``AgentProxy.destroy``. A new per-agent map added in ``__init__`` must
        be added here too.
        """
        with self._lock:
            for callbacks in (
                self._tool_call_callbacks,
                self._tool_call_with_id_callbacks,
                self._intent_classified_callbacks,
                self._intent_llm_classified_callbacks,
                self._attributes_classified_callbacks,
                self._paused_callbacks,
                self._node_event_callbacks,
                self._answer_text_callbacks,
                self._turn_complete_callbacks,
                self._error_callbacks,
                self._tts_audio_format_callbacks,
                self._tts_audio_callbacks,
                self._tts_viseme_callbacks,
            ):
                callbacks.pop(agent_id, None)
            self._paused_nodes.pop(agent_id, None)
            self._tool_call_observed.discard(agent_id)
            for key in [k for k in self._callback_failures if k[0] == agent_id]:
                del self._callback_failures[key]

    def _reader_loop(self) -> None:
        try:
            while True:
                # A closed or reset socket ends the loop from here, and so
                # does a stream that carries no Tryll frames (FramingError,
                # from either call). _handle_frame keeps what goes wrong with
                # one frame to that frame.
                data = recv_frame(self._sock)
                self._handle_frame(data)
        except (ConnectionError, OSError):
            self._connection_lost('Connection closed')
            # The peer closed, but this side's socket is still open, and a
            # write to it can succeed once more. Close it, so a send that
            # waits for no reply (audio, throttle) fails at once as well.
            self.shutdown()
        except FramingError as ex:
            # Not a Tryll frame stream any more (lost framing, or a peer that
            # is not a Tryll server). Reading on would only produce more
            # garbage while the waiting calls run into their timeouts, so say
            # it once, release the waiters and close.
            _log.error('Lost the frame stream (%s); closing the connection', ex)
            self._connection_lost(f'Connection closed: {ex}')
            self.shutdown()
        except Exception:
            # Last net. Without it the thread would end without a sound and
            # every waiting call would hang until its own timeout (1800 s for
            # download_model). The connection is of no use without a reader,
            # so close it: later sends then fail at once instead of waiting.
            _log.exception('Reader thread failed; closing the connection')
            self._connection_lost('Connection closed: reader thread failed')
            self.shutdown()
        except BaseException:
            # SystemExit or KeyboardInterrupt (sys.exit() in a callback, for
            # example) is not the client's to swallow, but it ends the reader
            # just the same: release the waiters, then let it through.
            self._connection_lost('Connection closed: reader thread stopped')
            self.shutdown()
            raise

    def _connection_lost(self, message: str) -> None:
        """The reader thread is ending: tell everyone who would wait for it.

        In this order: ``connect()`` if it still waits for ConnectionReady
        (it then fails at once, not after its timeout), every waiting call
        (``ConnectionDropped``, 1002), and the error callback of every agent
        that has one. From here on :meth:`_register` refuses new requests
        with the same error.

        An error callback is called once per agent, and only for what no
        caller receives. An agent with a call that is waiting (``send_message``
        or any other blocking call of the agent, or a future from
        ``send_message_nowait`` / ``resume_nowait``) gets the error from that
        call, so its callback is not called as well. No callback is called
        when this side closed the connection (:meth:`shutdown`).
        """
        notify_agents = not self._shutdown_requested
        # Before the waiting calls are failed: a request is either in
        # _pending by then, or it is refused by _register.
        with self._lock:
            self._lost_reason = message
        if not self._ready_event.is_set():
            self._connect_error = TryllConnectionError(
                f'{message} before ConnectionReady', ErrorCode.ConnectionDropped)
            self._ready_event.set()
        told = self._fail_all_pending(ErrorCode.ConnectionDropped, message)
        if not notify_agents:
            return
        with self._lock:
            callbacks = [
                (agent_id, cb) for agent_id, cb in self._error_callbacks.items()
                if agent_id not in told
            ]
        for agent_id, cb in callbacks:
            self._call_error_callback(
                agent_id, cb, TryllConnectionError(message, ErrorCode.ConnectionDropped))

    def _handle_frame(self, data: bytes) -> None:
        """Decode and dispatch one frame on the reader thread.

        A frame that cannot be decoded or handled (a malformed table, an enum
        number this client does not know) is logged and dropped: one bad frame
        must not close a healthy connection. If it was the reply to a request,
        that request ends with its own timeout.

        Raises:
            FramingError: ``_MAX_UNDECODABLE_FRAMES_IN_A_ROW`` frames in a row
                could not be decoded. That is not one bad frame but a stream
                that carries no Tryll messages; ``_reader_loop`` closes the
                connection on it.
        """
        try:
            msg = decode(data)
            if msg.body_type == 0:
                # MessageBody.NONE. No Tryll message is without a body, and it
                # is what a run of zero bytes decodes to.
                raise ValueError('the message has no body')
        except Exception as ex:
            self._undecodable_frames += 1
            if self._undecodable_frames >= _MAX_UNDECODABLE_FRAMES_IN_A_ROW:
                raise FramingError(
                    f'{self._undecodable_frames} frames in a row could not be '
                    f'decoded, the last one: {ex}') from ex
            _log.exception(
                'Dropped a frame that could not be decoded (%d bytes)', len(data))
            return
        self._undecodable_frames = 0
        try:
            self._dispatch(msg)
        except Exception:
            _log.exception(
                'Dropped a frame that could not be handled (body type %d)', msg.body_type)

    def _fail_all_pending(self, code: int, message: str) -> set[int]:
        """Fail every waiting call with *code*.

        Returns the ids of the agents that had a call among them.
        """
        with self._lock:
            pending = list(self._pending.values())
            self._pending.clear()
        for item in pending:
            item.complete(BODY_ERROR_RESPONSE, {'message': message, 'code': int(code)})
        return {item.agent_id for item in pending if item.agent_id}

    # ── Per-kind dispatch handlers ─────────────────────────────────────────────

    # Server identity fields from ConnectionReady — populated after connect.
    server_exe_path: str = ''
    server_build_config: str = ''
    server_version: str = ''
    server_run_id: str = ''
    server_managed: bool = False
    server_idle_timeout_seconds: int = 0
    server_mode: str = ''
    server_protocol_version: int = 0
    server_codegen_fingerprint: str = ''

    def _on_connection_ready(self, fields: dict) -> None:
        # Connection-level hello (protocol v4): carries protocol_version,
        # codegen_fingerprint, and server-process identity.  The session_id is
        # delivered later by CreateSessionResponse (see create_session()).
        protocol_version = fields.get('protocol_version', 0)
        if protocol_version != PROTOCOL_VERSION:
            self._connect_error = TryllError(
                f"Protocol version mismatch: server={protocol_version}, client={PROTOCOL_VERSION}",
                code=5004,
            )
            self._ready_event.set()
            return
        server_fp = fields.get('codegen_fingerprint', '')
        if server_fp:
            try:
                from tryll_client._generated._fingerprint import CODEGEN_FINGERPRINT as _client_fp
                if server_fp != _client_fp:
                    _log.warning(
                        "Codegen fingerprint mismatch: server=%s, client=%s",
                        server_fp, _client_fp,
                    )
            except ImportError:
                pass  # codegen not run yet — skip check

        # Record server identity for callers that want to verify they connected
        # to the intended build (exe_path match, build_config advisory).
        self.server_exe_path = fields.get('exe_path', '')
        self.server_build_config = fields.get('build_config', '')
        self.server_version = fields.get('version', '')
        self.server_run_id = fields.get('run_id', '')
        self.server_managed = fields.get('managed', False)
        self.server_idle_timeout_seconds = fields.get('idle_timeout_seconds', 0)
        self.server_mode = fields.get('mode', '') or ''
        self.server_protocol_version = int(protocol_version or 0)
        self.server_codegen_fingerprint = str(server_fp or '')

        if self.server_exe_path:
            _log.debug(
                "ConnectionReady: exe=%s config=%s version=%s run_id=%s managed=%s idle_timeout=%ss",
                self.server_exe_path, self.server_build_config, self.server_version,
                self.server_run_id, self.server_managed, self.server_idle_timeout_seconds,
            )

        self._ready_event.set()

    def _on_answer_text(self, fields: dict) -> None:
        agent_id = fields.get('agent_id', 0)
        req_id = fields.get('request_id', 0)
        # Fire the per-agent persistent callback.
        with self._lock:
            answer_cb = self._answer_text_callbacks.get(agent_id)
        if answer_cb:
            self._invoke_user_callback(
                agent_id,
                answer_cb,
                fields.get('node_name', ''),
                fields.get('text', ''),
                fields.get('is_delta', False),
                fields.get('is_final', False),
            )
        # Also feed the request_id-keyed pending (used by blocking send_message).
        with self._lock:
            pending = self._pending.get(req_id)
        if pending:
            pending.on_answer_text(fields)

    def _on_node_event(self, fields: dict) -> None:
        agent_id = fields.get('agent_id', 0)
        event_type = fields.get('event_type', '')
        node_name = fields.get('node_name', '')
        kv_pairs: list[tuple[str, str]] = fields.get('kv_pairs', [])
        kv_dict = dict(kv_pairs)

        dispatched_typed = False

        if event_type == 'tool_call':
            with self._lock:
                cb = self._tool_call_callbacks.get(agent_id)
                cb_with_id = self._tool_call_with_id_callbacks.get(agent_id)
            if cb_with_id:
                self._invoke_user_callback(
                    agent_id,
                    cb_with_id,
                    kv_dict.get('call_id', ''),
                    kv_dict.get('tool_name', ''),
                    kv_dict.get('arguments_json', ''),
                )
                dispatched_typed = True
            if cb:
                self._invoke_user_callback(
                    agent_id,
                    cb,
                    kv_dict.get('tool_name', ''),
                    kv_dict.get('arguments_json', ''),
                )
                dispatched_typed = True
            if dispatched_typed:
                with self._lock:
                    self._tool_call_observed.add(agent_id)
        elif event_type == 'intent_classified':
            with self._lock:
                cb_intent = self._intent_classified_callbacks.get(agent_id)
            if cb_intent:
                from tryll_client.agent import IntentClassifiedEvent
                try:
                    record_index = int(kv_dict.get('record_index', '0') or 0)
                except ValueError:
                    record_index = 0
                try:
                    distance = float(kv_dict.get('distance', '0') or 0.0)
                except ValueError:
                    distance = 0.0
                not_found_reason = kv_dict.get('not_found_reason', '')
                status = kv_dict.get('status', '')
                if not status:
                    if not not_found_reason:
                        status = 'found'
                    elif not_found_reason == 'below_margin':
                        status = 'unsure'
                    else:
                        status = 'not_found'

                def _optional_float(key: str) -> float | None:
                    raw = kv_dict.get(key, '')
                    if raw == '':
                        return None
                    try:
                        return float(raw)
                    except ValueError:
                        return None

                self._invoke_user_callback(
                    agent_id,
                    cb_intent,
                    IntentClassifiedEvent(
                        node_name=node_name,
                        intent=kv_dict.get('intent', ''),
                        record_id=kv_dict.get('record_id', ''),
                        record_index=record_index,
                        distance=distance,
                        not_found_reason=not_found_reason,
                        status=status,
                        runner_up_intent=kv_dict.get('runner_up_intent', ''),
                        runner_up_distance=_optional_float('runner_up_distance'),
                        margin=_optional_float('margin'),
                        policy_class=kv_dict.get('policy_class', ''),
                        probability=_optional_float('probability'),
                        runner_up_probability=_optional_float('runner_up_probability'),
                    ),
                )
                dispatched_typed = True
        elif event_type == 'intent_llm_classified':
            with self._lock:
                cb_llm = self._intent_llm_classified_callbacks.get(agent_id)
            if cb_llm:
                from tryll_client.agent import IntentLlmClassifiedEvent, IntentLlmLabelProb
                def _f(key: str) -> float:
                    try:
                        return float(kv_dict.get(key, '0') or 0.0)
                    except ValueError:
                        return 0.0
                label_probs: list[IntentLlmLabelProb] = []
                for k, v in kv_pairs:
                    if k in ('top_prob', 'second_prob') or not k.endswith('.prob') or len(k) <= 5:
                        continue
                    try:
                        label_probs.append(IntentLlmLabelProb(k[:-5], float(v)))
                    except ValueError:
                        label_probs.append(IntentLlmLabelProb(k[:-5], 0.0))
                self._invoke_user_callback(
                    agent_id,
                    cb_llm,
                    IntentLlmClassifiedEvent(
                        node_name=node_name,
                        intent=kv_dict.get('intent', ''),
                        top_prob=_f('top_prob'),
                        second_prob=_f('second_prob'),
                        not_found_reason=kv_dict.get('not_found_reason', ''),
                        label_probs=label_probs,
                    ),
                )
                dispatched_typed = True
        elif event_type == 'attributes_classified':
            with self._lock:
                cb_attrs = self._attributes_classified_callbacks.get(agent_id)
            if cb_attrs:
                from tryll_client.agent import parse_attributes_classified
                self._invoke_user_callback(
                    agent_id,
                    cb_attrs,
                    parse_attributes_classified(node_name, kv_pairs),
                )
                dispatched_typed = True
        elif event_type == 'paused':
            with self._lock:
                self._paused_nodes[agent_id] = node_name
                cb_paused = self._paused_callbacks.get(agent_id)
                has_generic = agent_id in self._node_event_callbacks
                tool_call_observed = agent_id in self._tool_call_observed
                self._tool_call_observed.discard(agent_id)
            if cb_paused:
                self._invoke_user_callback(
                    agent_id,
                    cb_paused,
                    node_name,
                    kv_dict.get('exit_route', ''),
                )
                dispatched_typed = True
            elif not has_generic and not tool_call_observed:
                # Neither a typed pause callback nor the generic NodeEvent fallback is
                # registered, and no tool-call callback saw a call this pause could be
                # answering, so nothing in this process will ever call resume() — the
                # turn stays open until cancel() or teardown. Only the client can
                # notice this; the server has no idea what the client subscribed to.
                _log.warning(
                    "Agent %d paused at node '%s' and nothing can resume it: no "
                    "set_on_paused or set_on_node_event callback is registered and no "
                    "tool-call callback received a call for this pause. The turn "
                    "stays open and further send_message calls fail with AgentBusy "
                    "(3004). Register set_on_paused and call resume(), answer the "
                    "tool call with resume(tool_results=[ToolResult(call_id, result)]) "
                    "or resume_nowait(...), or call cancel().",
                    agent_id,
                    node_name,
                )

        if not dispatched_typed:
            with self._lock:
                cb_generic = self._node_event_callbacks.get(agent_id)
            if cb_generic:
                self._invoke_user_callback(
                    agent_id,
                    cb_generic,
                    node_name,
                    event_type,
                    kv_pairs,
                )

    def _on_download_progress(self, fields: dict) -> None:
        req_id = fields.get('request_id', 0)
        with self._lock:
            pending = self._pending.get(req_id)
        if pending:
            pending.on_download_progress(fields)

    def _on_tts_audio_format_frame(self, fields: dict) -> None:
        # Streamed once per turn before the first TtsAudioFrame; routed by agent_id.
        agent_id = fields.get('agent_id', 0)
        with self._lock:
            cb_fmt = self._tts_audio_format_callbacks.get(agent_id)
        if cb_fmt:
            self._invoke_user_callback(
                agent_id,
                cb_fmt,
                fields.get('node_name', ''),
                fields.get('sample_rate', 0),
                fields.get('channels', 0),
                fields.get('bits_per_sample', 0),
            )

    def _on_tts_audio_frame(self, fields: dict) -> None:
        # Streamed mid-turn; routed by agent_id. End-of-stream is signalled by
        # TurnComplete (TtsAudioFrame has no is_final field).
        agent_id = fields.get('agent_id', 0)
        with self._lock:
            cb_audio = self._tts_audio_callbacks.get(agent_id)
        if cb_audio:
            # Called inline instead of through _invoke_user_callback: this runs
            # once per audio chunk, and the helper's *args would build a tuple
            # each time. Only a failure takes the shared path.
            try:
                cb_audio(fields.get('node_name', ''), fields.get('pcm', _EMPTY_PCM))
            except Exception as ex:
                self._report_callback_failure(agent_id, cb_audio, ex)

    def _on_tts_viseme_frame(self, fields: dict) -> None:
        # Streamed once per synthesized sentence; routed by agent_id. Handled here
        # even with no callback so _dispatch never treats it as a terminal RESP.
        agent_id = fields.get('agent_id', 0)
        with self._lock:
            cb = self._tts_viseme_callbacks.get(agent_id)
        if not cb:
            return
        raw = (fields.get('events') or {}).get('events') or []
        events = [
            TtsVisemeEvent(
                sample_offset=e.get('sample_offset', 0),
                viseme=(VISEME_NAMES[e.get('viseme', 0)]
                        if 0 <= e.get('viseme', 0) < len(VISEME_NAMES)
                        else str(e.get('viseme', 0))),
                weight=e.get('weight', 1.0),
            )
            for e in raw
        ]
        self._invoke_user_callback(agent_id, cb, fields.get('node_name', ''), events)

    def _on_transcript_update(self, fields: dict) -> None:
        voice_input_id = fields.get('voice_input_id', 0)
        with self._lock:
            cb = self._transcript_update_callbacks.get(voice_input_id)
        if cb:
            # Keyed by a voice input, not an agent: a failure is logged only.
            self._invoke_user_callback(
                None,
                cb,
                _as_enum(TranscriptUpdateKind, fields.get('kind', 0)),
                fields.get('text', ''),
                fields.get('audio_ms_consumed', 0),
            )

    # Table of NOTIF and STREAM early-return handlers keyed by body_type.
    # Populated lazily after all methods are defined (see _build_dispatch_table).
    _NOTIF_STREAM_HANDLERS: dict[int, Any] = {}

    @classmethod
    def _build_dispatch_table(cls) -> None:
        cls._NOTIF_STREAM_HANDLERS = {
            BODY_CONNECTION_READY:         cls._on_connection_ready,
            BODY_ANSWER_TEXT:              cls._on_answer_text,
            BODY_NODE_EVENT:               cls._on_node_event,
            BODY_DOWNLOAD_PROGRESS:        cls._on_download_progress,
            BODY_TTS_AUDIO_FORMAT_FRAME:   cls._on_tts_audio_format_frame,
            BODY_TTS_AUDIO_FRAME:          cls._on_tts_audio_frame,
            BODY_TTS_VISEME_FRAME:         cls._on_tts_viseme_frame,
            BODY_WIRE_TRANSCRIPT_UPDATE:   cls._on_transcript_update,
        }

    def _on_turn_complete_fanout(self, fields: dict) -> None:
        """Fire per-agent TurnComplete callback; pending resolution follows in _dispatch."""
        agent_id = fields.get('agent_id', 0)
        with self._lock:
            # However the turn ended, any pause it was parked in is over too.
            self._paused_nodes.pop(agent_id, None)
            self._tool_call_observed.discard(agent_id)
            turn_cb = self._turn_complete_callbacks.get(agent_id)
        if turn_cb:
            self._invoke_user_callback(
                agent_id,
                turn_cb,
                _as_enum(TurnStatus, fields.get('status', 0)),
                fields.get('debug_info', ''),
                fields.get('tokens_generated', 0),
            )

    def _dispatch(self, msg, fields=None) -> None:
        # Tests and older callers pass (body_type, fields). The reader passes a
        # DecodedMessage so the stub path can keep the dataclass.
        if fields is not None or isinstance(msg, int):
            body_type = msg
            handler = self._NOTIF_STREAM_HANDLERS.get(body_type)
            if handler is not None:
                handler(self, fields)
                return
            req_id = (fields or {}).get('request_id', 0)
            if body_type == BODY_TURN_COMPLETE:
                self._on_turn_complete_fanout(fields or {})
            with self._lock:
                pending = self._pending.pop(req_id, None)
            if pending:
                pending.complete(body_type, fields or {})
            elif body_type == BODY_ERROR_RESPONSE:
                self._on_unmatched_error(req_id, None, fields or {})
            return

        # NOTIF/STREAM fast path: look up pre-built handler; call and return.
        handler = self._NOTIF_STREAM_HANDLERS.get(msg.body_type)
        if handler is not None:
            handler(self, msg.fields)
            return

        body = msg.body
        if msg._fields_dict is not None:
            fields = msg._fields_dict
            req_id = fields.get('request_id', 0)
        elif body is not None:
            fields = {}
            req_id = getattr(body, 'request_id', 0) or 0
        else:
            fields = msg.fields
            req_id = fields.get('request_id', 0)

        # TurnComplete fires the per-agent callback before resolving pending.
        if msg.body_type == BODY_TURN_COMPLETE:
            if body is not None and not fields:
                fields = {
                    'agent_id': getattr(body, 'agent_id', 0) or 0,
                    'status': getattr(body, 'status', 0) or 0,
                    'debug_info': getattr(body, 'debug_info', '') or '',
                    'tokens_generated': getattr(body, 'tokens_generated', 0) or 0,
                    'request_id': req_id,
                }
            self._on_turn_complete_fanout(fields)

        with self._lock:
            pending = self._pending.pop(req_id, None)
        if pending:
            pending.complete(msg.body_type, fields, body)
        elif msg.body_type == BODY_ERROR_RESPONSE:
            self._on_unmatched_error(req_id, body, fields)

    def _on_unmatched_error(self, req_id: int, body: Any, fields: dict) -> None:
        """An ErrorResponse no call is waiting for: log it, and report it to
        the agent it names.

        No caller receives such an error. It answers a request whose caller
        stopped waiting (a timeout), or it belongs to no request at all: the
        server sends ``ServerShuttingDown`` (2001) and ``MalformedMessage``
        (5001) with request id 0. The error callback is called only when the
        response names an agent (``agent_id``) and that agent has one.
        """
        message, code = _error_parts(body, fields)
        agent_id = _reply_get(body if body is not None else fields, 'agent_id', 0) or 0
        error = _error_from_code(message, code)
        if agent_id:
            _log.warning(
                'ErrorResponse for agent %d matches no waiting call (request %d): %s',
                agent_id, req_id, error)
        else:
            _log.warning(
                'ErrorResponse matches no waiting call (request %d): %s', req_id, error)
            return
        with self._lock:
            err_cb = self._error_callbacks.get(agent_id)
        if err_cb is not None:
            self._call_error_callback(agent_id, err_cb, error)

    def _send_message(
        self,
        req_id: int,
        agent_id: int,
        text: str,
        timeout: float,
    ) -> tuple[str, str, float | None, int, int, int]:
        """Called by AgentProxy. Returns (response_text, debug_info, ttft_s,
        chunk_count, tokens_generated, status).

        ``status`` is the :class:`TurnStatus` the turn ended with, or the
        plain wire number when this client does not know it.

        Raises:
            TryllTimeoutError: No ``TurnComplete`` within *timeout*. The turn
                is then cancelled on the server, unless it is paused (see
                :meth:`_turn_timed_out`).
        """
        from tryll_client.codec import encode_send_message

        self._check_not_reader_thread()
        data = encode_send_message(req_id, agent_id, text)
        pending = _Pending(agent_id=agent_id)
        # perf_counter to pair with t_first_answer (see _Pending.on_answer_text).
        pending.t_send = time.perf_counter()
        self._register(req_id, pending)
        self._send_request(req_id, data)
        try:
            pending.wait(timeout)
        except TryllTimeoutError as ex:
            raise self._turn_timed_out(agent_id, timeout) from ex
        return (
            pending.response_text,
            pending.debug_info,
            pending.ttft_s,
            pending.answer_chunk_count,
            pending.tokens_generated,
            _as_enum(TurnStatus, pending.status),
        )

    def _turn_timed_out(self, agent_id: int, timeout: float) -> TryllTimeoutError:
        """Build the error for a ``send_message`` that ran out of time, and
        cancel the turn it was waiting for.

        Without a cancel the turn would keep running on the server and the
        agent would answer every later message with ``AgentBusy``. One
        ``CancelRequest`` (``CancelMode.StopAndKeep``) is sent and nobody
        waits for its reply: there is no second timeout, and a cancel that
        cannot be sent is logged, never raised.

        A paused turn is not cancelled. A pause can be open on purpose for
        longer than the timeout (the game is still working on a tool
        result), so the error only says that the turn is paused.
        """
        with self._lock:
            paused_node = self._paused_nodes.get(agent_id)
        if paused_node is not None:
            return TryllTimeoutError(
                f"Timeout ({timeout}s) waiting for the turn to complete: the turn is "
                f"paused at node '{paused_node}' and was not cancelled. It stays open "
                "until resume() (or resume_nowait()) continues it or cancel() ends it.")
        try:
            from tryll_client._generated import codec_gen

            req_id = self._next_id()
            data = codec_gen.encode_cancel_request(
                request_id=req_id, agent_id=agent_id, mode=int(CancelMode.StopAndKeep))
            # Nobody waits for this entry. It is here so the Ack (or an error
            # for an agent that is gone) is taken as the reply it is.
            self._register(req_id, _Pending())
            self._send_request(req_id, data)
            cancel_note = (
                "the turn was cancelled with CancelMode.StopAndKeep "
                "(what it produced so far stays in the dialog)")
        except Exception as ex:
            _log.warning(
                'Could not cancel the timed-out turn of agent %d: %s', agent_id, ex)
            cancel_note = f"the turn could not be cancelled ({ex})"
        return TryllTimeoutError(
            f"Timeout ({timeout}s) waiting for the turn to complete: {cancel_note}")

    def _send_message_nowait(self, req_id: int, agent_id: int, text: str) -> Future:
        """Called by AgentProxy. Sends the turn and returns immediately with a Future
        resolved (on the reader thread) with a TurnResult on TurnComplete, or a
        TryllError on ErrorResponse. The caller waits via ``future.result(timeout)``.
        """
        from tryll_client.codec import encode_send_message

        data = encode_send_message(req_id, agent_id, text)
        pending = _Pending(future=_TurnFuture(self), agent_id=agent_id)
        pending.t_send = time.perf_counter()
        self._register(req_id, pending)
        self._send_request(req_id, data)
        return pending.future

    def _destroy_agent(self, req_id: int, agent_id: int, timeout: float) -> None:
        """Called by AgentProxy."""
        self._call_destroy_agent(agent_id, timeout=timeout, request_id=req_id)

    def _cancel(self, req_id: int, agent_id: int, mode: int, timeout: float) -> None:
        """Called by AgentProxy. Sends CancelRequest and waits for the Ack.

        Intended to be called from a different thread than a blocking
        ``send_message`` so a turn can be cancelled mid-flight.
        """
        self._call_cancel(agent_id, mode, timeout=timeout, request_id=req_id)

    def _resume(
        self,
        req_id: int,
        agent_id: int,
        resume_node: str,
        tool_results: Sequence[tuple[str, str]],
        timeout: float,
    ) -> None:
        """Called by AgentProxy. Sends ResumeAgentRequest and waits for the Ack.

        Raises TryllError (AgentNotPaused 3012 / UnknownNode 3005) if the
        agent is not currently paused, or resume_node names an unknown node.

        Raises TryllError at once when called from the reader thread, where
        the Ack could never be read. Use :meth:`_resume_nowait` from
        tool-call / paused callbacks.
        """
        self._call_resume_agent(
            lambda request_id: encode_resume(
                request_id, agent_id, resume_node, tool_results),
            timeout=timeout, request_id=req_id, agent_id=agent_id)
        # Ack received (_rpc raises otherwise): the turn is running again, so
        # ``paused_node`` must stop naming a parked node. A rejected resume
        # (3005 / 3016) leaves the turn paused and retryable, so the name still
        # applies there — hence only on the success path.
        with self._lock:
            self._paused_nodes.pop(agent_id, None)

    def _resume_nowait(
        self,
        req_id: int,
        agent_id: int,
        resume_node: str,
        tool_results: Sequence[tuple[str, str]],
    ) -> Future:
        """Non-blocking resume. Returns a Future resolved with ``None`` on Ack.

        Safe to call from reader-thread callbacks (tool_call / paused).
        """
        data = encode_resume(req_id, agent_id, resume_node, tool_results)

        def _clear_paused_node() -> None:
            # Only on the Ack — a rejected resume leaves the turn paused (see
            # _resume). From the reply itself, not from the Future: the caller
            # can find that one failed already, by a variable update that was
            # sent ahead of this resume and rejected (agent._pass_flush_error),
            # while the resume is accepted and the turn runs again.
            with self._lock:
                self._paused_nodes.pop(agent_id, None)

        pending = _Pending(
            future=_TurnFuture(self), future_result_none=True, agent_id=agent_id,
            on_accepted=_clear_paused_node)
        self._register(req_id, pending)
        self._send_request(req_id, data)
        return pending.future

    def _change_param(
        self,
        req_id: int,
        agent_id: int,
        node_name: str,
        param_name: str,
        param_value: str,
        timeout: float,
    ) -> None:
        """Called by AgentProxy (legacy KV form)."""
        self._call_change_agent_param(
            lambda request_id: encode_change_agent_param(
                request_id, agent_id, node_name, param_name, param_value),
            timeout=timeout, request_id=req_id, agent_id=agent_id)

    def _change_params(
        self,
        req_id: int,
        agent_id: int,
        node_name: str,
        params: object,
        timeout: float,
    ) -> None:
        """Called by AgentProxy.change_params — sends a typed ChangeAgentParamRequest."""
        self._call_change_agent_param(
            lambda request_id: encode_change_params(
                request_id, agent_id, node_name, params),
            timeout=timeout, request_id=req_id, agent_id=agent_id)

    def _update_agent_variables(
        self,
        req_id: int,
        agent_id: int,
        updates: list[tuple[str, int, int | None, Any]],
        timeout: float,
    ) -> None:
        """Called by AgentVariables.flush_if_dirty — sends a batched UpdateAgentVariablesRequest.

        Raises TryllError (AgentBusy 3004 while the agent is running,
        UnknownVariable 3013, VariableTypeMismatch 3014, InvalidVariableValue
        3015) on the first invalid/rejected update.
        """
        self._call_update_agent_variables(
            lambda request_id: encode_update_agent_variables(
                request_id, agent_id, updates),
            timeout=timeout, request_id=req_id, agent_id=agent_id)

    def _update_agent_variables_nowait(
        self,
        req_id: int,
        agent_id: int,
        updates: list[tuple[str, int, int | None, Any]],
    ) -> Future:
        """:meth:`_update_agent_variables` without the wait, for the reader thread.

        Called by AgentVariables._flush_ahead_of_nowait. Sends the batch and
        returns a Future that the reader thread resolves with ``None`` on the
        Ack, or with the TryllError of an ErrorResponse.
        """
        data = encode_update_agent_variables(req_id, agent_id, updates)
        pending = _Pending(future=Future(), future_result_none=True)
        self._register(req_id, pending)
        self._send_request(req_id, data)
        return pending.future

    def _get_agent_variables(
        self,
        req_id: int,
        agent_id: int,
        names: list[str],
        timeout: float,
    ) -> list[dict]:
        """Called by AgentVariables.sync_from_server — sends GetAgentVariablesRequest.

        Returns a list of ``{'name', 'value_type', 'value'}`` dicts for the
        requested names (or every declared variable when *names* is empty).
        """
        fields = self._call_get_agent_variables(
            agent_id, names, timeout=timeout, request_id=req_id, as_fields=True)
        return fields.get('variables', [])

    def _get_agent_variables_nowait(
        self,
        req_id: int,
        agent_id: int,
        names: list[str],
    ) -> Future:
        """:meth:`_get_agent_variables` without the wait, for the reader thread.

        Returns a Future that the reader thread resolves with the reply's
        fields (``{'variables': [...]}``), or with a TryllError.
        """
        from tryll_client._generated import codec_gen

        data = codec_gen.encode_get_agent_variables_request(
            request_id=req_id, agent_id=agent_id, names=names)
        pending = _Pending(future=Future(), future_result_fields=True)
        self._register(req_id, pending)
        self._send_request(req_id, data)
        return pending.future

    def _prefill_agent_kv_cache(self, req_id: int, agent_id: int, timeout: float) -> dict:
        return self._call_prefill_agent_kv_cache(
            agent_id, timeout=timeout, request_id=req_id, as_fields=True)

    def _evict_agent_kv_cache(self, req_id: int, agent_id: int, timeout: float) -> dict:
        return self._call_evict_agent_kv_cache(
            agent_id, timeout=timeout, request_id=req_id, as_fields=True)

    def _get_agent_kv_cache_status(self, req_id: int, agent_id: int, timeout: float) -> dict:
        return self._call_get_agent_kv_cache_status(
            agent_id, timeout=timeout, request_id=req_id, as_fields=True)

    def _append_interactions(
        self,
        req_id: int,
        agent_id: int,
        interactions: list[tuple[str, str]],
        timeout: float,
    ) -> dict:
        return self._call_append_interactions(
            lambda request_id: encode_append_interactions_request(
                request_id, agent_id, interactions),
            timeout=timeout, request_id=req_id, as_fields=True, agent_id=agent_id)

    def _remove_interactions_from_end(
        self,
        req_id: int,
        agent_id: int,
        count: int,
        timeout: float,
    ) -> dict:
        return self._call_remove_interactions_from_end(
            agent_id, count, timeout=timeout, request_id=req_id, as_fields=True)

    def _export_dialog(self, req_id: int, agent_id: int, timeout: float) -> dict:
        return self._call_export_dialog(
            agent_id, timeout=timeout, request_id=req_id, as_fields=True)

    def _import_dialog(
        self,
        req_id: int,
        agent_id: int,
        snapshot: object,
        compatibility: int,
        timeout: float,
    ) -> dict:
        return self._call_import_dialog(
            lambda request_id: encode_import_dialog_request(
                request_id, agent_id, snapshot, compatibility),
            timeout=timeout, request_id=req_id, as_fields=True, agent_id=agent_id)

    def _begin_utterance(
        self,
        voice_input_id: int,
        auto_finish_on_silence: bool,
        max_utterance_ms: int,
        timeout: float,
    ) -> None:
        self._call_begin_utterance(
            voice_input_id, auto_finish_on_silence, max_utterance_ms, timeout=timeout)

    def _send_audio_buffer(self, voice_input_id: int, pcm: bytes) -> None:
        """Fire-and-forget; no request_id, no ack."""
        data = encode_audio_buffer(voice_input_id, pcm)
        self._send(data)

    def _end_utterance(self, voice_input_id: int, timeout: float) -> None:
        self._call_end_utterance(voice_input_id, timeout=timeout)

    def _cancel_utterance(self, voice_input_id: int, timeout: float) -> None:
        self._call_cancel_utterance(voice_input_id, timeout=timeout)

    def _destroy_voice_input(self, voice_input_id: int, timeout: float) -> None:
        self._call_destroy_voice_input(voice_input_id, timeout=timeout)


# Build the dispatch table now that all TryllClient methods are defined.
TryllClient._build_dispatch_table()


# ── ConnectedSession ──────────────────────────────────────────────────────────


class ConnectedSession:
    """RAII wrapper that owns a :class:`~tryll_client.managed_server.ManagedServer`
    and a connected :class:`TryllClient`.

    Obtain via :meth:`TryllClient.run_and_connect`.  Use as a context manager
    (recommended) to guarantee teardown in the right order — client first, then
    server::

        with TryllClient.run_and_connect(port=9100) as session:
            session.client.create_session([(ModelRole.Language, InferenceEngine.LlamaCpp)])
            with session.client.create_agent(graph) as agent:
                print(agent.send_message("hi"))

    The inner ``with`` destroys the agent before the session shuts down.
    Shutting down does not kill the server: it exits by itself once idle.
    To stop it at once, call ``session.client.shutdown()`` and then
    ``session.server.terminate()`` before the block ends.
    """

    def __init__(self, *, server: object, client: 'TryllClient') -> None:
        self._server = server
        self._client = client

    @property
    def client(self) -> 'TryllClient':
        """The connected :class:`TryllClient`."""
        return self._client

    @property
    def server(self) -> object:
        """The running :class:`~tryll_client.managed_server.ManagedServer`."""
        return self._server

    def shutdown(self) -> None:
        """Shut the client down, then let go of the server
        (``ManagedServer.stop()``): it exits by itself once idle.  Idempotent.
        """
        try:
            self._client.shutdown()
        finally:
            self._server.stop()  # type: ignore[union-attr]

    def __enter__(self) -> 'ConnectedSession':
        return self

    def __exit__(self, *exc: object) -> None:
        self.shutdown()
