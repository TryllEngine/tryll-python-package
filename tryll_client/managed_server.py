"""managed_server — spawn a tryll_server child process and wait for TCP readiness.

Typical usage::

    from pathlib import Path
    from tryll_client import TryllClient, ManagedServer

    with ManagedServer.start(exe=Path("C:/tryll/tryll_server.exe"), port=9100) as srv:
        client = TryllClient.connect(srv.host, srv.port)
        client.create_session(...)
        # … use client …
        client.shutdown()

The executable.  ``exe`` is optional for :class:`ManagedServer`.  Without it
the server is looked for, in this order: the environment variable
``TRYLL_SERVER_EXE``, then the per-user server cache that ``tryll-client
install`` fills (see :mod:`tryll_client.server_install`).  Nothing is
downloaded at start.  :func:`start_server_process` always takes the path.

Errors.  Starting a process is not a call on a connection, so nothing here
raises :class:`~tryll_client.errors.TryllError`.  A start fails with a
built-in exception: ``FileNotFoundError`` (no executable; without ``exe`` the
message says to run ``tryll-client install``), ``OSError`` (the
process cannot be spawned, no free port), :class:`ServerProcessExitedError`
(it exited before its port opened; raised as soon as the process is gone, with
its ``exit_code``) or a plain ``TimeoutError`` (the port, or
``ConnectionReady``, did not come in time).  A server taken from the cache
also needs the Tryll licence to be accepted, else the start raises
:class:`~tryll_client.server_install.LicenceNotAcceptedError`.  That ``TimeoutError`` is on
purpose not a ``TryllTimeoutError``: code 1003 means a reply did not arrive
on an open connection, and a caller that handles a slow server start should
not have to tell it from a slow reply by reading the message.
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, NamedTuple, Sequence

# The public names of this module. Every other helper below is private; it
# stays importable by name because the client's own tests use it.
__all__ = [
    "ManagedServer",
    "ServerProcess",
    "ServerProcessExitedError",
    "start_server_process",
    "stop_server_process",
    "wait_for_tcp",
    "wait_for_connection_ready",
    "connection_ready_identity",
    "server_crash_info",
]


# ── Stand-alone helpers (importable by qa-and-eval) ──────────────────────────


_DEFAULT_PORT = 9100

# Process exit code the server returns when it cannot bind its listen port
# because the address is already in use (EADDRINUSE).  Must match
# Tryll::ServerExitPortInUse in tryll/common/include/tryll/Protocol.h.  Lets the
# launcher detect a port collision and retry on a fresh free port.
_SERVER_EXIT_PORT_IN_USE = 3

# CreateProcessW accepts 32767 UTF-16 code units. Stay under that so a long
# path fails in the launcher with a clear error instead of a truncated command.
_MAX_WINDOWS_LAUNCH_CODE_UNITS = 30000


def windows_command_code_units(cmd: Sequence[str]) -> int:
    """UTF-16 code units of the Windows command line ``cmd`` would become."""
    joined = subprocess.list2cmdline(list(cmd))
    return len(joined.encode('utf-16-le')) // 2


def _isolated_child_kwargs() -> dict[str, Any]:
    """Popen kwargs that keep the server out of the caller's Ctrl+C.

    Windows: a new process group. POSIX: a new process group (like the C++
    client's POSIX_SPAWN_SETPGROUP), so a terminal SIGINT to the caller's
    foreground group does not reach the server. terminate()/kill() still
    signal the pid directly.
    """
    if sys.platform == 'win32':
        return {'creationflags': subprocess.CREATE_NEW_PROCESS_GROUP}  # type: ignore[attr-defined]
    return {'process_group': 0}


def _reject_oversized_windows_command(cmd: Sequence[str]) -> None:
    if sys.platform != 'win32':
        return
    units = windows_command_code_units(cmd)
    if units > _MAX_WINDOWS_LAUNCH_CODE_UNITS:
        raise OSError(
            f'ManagedServer: launch command is {units} UTF-16 code units, '
            f'above the {_MAX_WINDOWS_LAUNCH_CODE_UNITS} limit. '
            'Shorten paths or extra arguments.')


class ServerProcessExitedError(RuntimeError):
    """Raised by :func:`wait_for_tcp`, :meth:`ManagedServer.start` and
    ``TryllClient.run_and_connect`` when the server process exits before its
    TCP port ever opens.

    *exit_code* is the process's exit code; *port_conflict* is ``True`` when
    it equals :data:`_SERVER_EXIT_PORT_IN_USE`, so callers can special-case a
    bind collision (retry on a fresh port) versus any other early exit
    (report the real failure instead of a generic timeout).
    """

    def __init__(self, exit_code: int) -> None:
        self.exit_code = exit_code
        self.port_conflict = exit_code == _SERVER_EXIT_PORT_IN_USE
        message = f'server process exited with code {exit_code} before its port opened'
        if self.port_conflict:
            message += ' (port already in use)'
        super().__init__(message)


# Hard cap for readiness waits when a live child process is being watched.
# A cold start (DLL paging + first-run antivirus scan of a freshly built exe,
# plus pre-listen engine init) can push readiness well past a caller's nominal
# timeout, yet the process is alive and warming — killing/aborting then discards
# the warmup. So while the child is alive we keep waiting up to this cap rather
# than giving up at the nominal timeout.
_ALIVE_HARD_CAP_SEC = 120.0


def wait_for_tcp(
    host: str,
    port: int,
    timeout_sec: float,
    poll_interval: float = 0.25,
    proc: subprocess.Popen[bytes] | None = None,
) -> None:
    """Block until *host*:*port* accepts a TCP connection or the wait expires.

    If *proc* is given, it is polled each iteration; a process that has
    already exited raises :class:`ServerProcessExitedError` immediately
    instead of waiting (e.g. a port collision, exit code 3 — see
    :data:`_SERVER_EXIT_PORT_IN_USE`).  While the process is still alive the
    wait is extended to :data:`_ALIVE_HARD_CAP_SEC` (a slow-but-alive cold
    start is tolerated rather than treated as fatal); *timeout_sec* is the
    floor and, when no *proc* is given, the only bound.

    Raises :class:`TimeoutError` if the port does not open before the effective
    cap and the process (if given) is still running.
    """
    hard_cap = timeout_sec if proc is None else max(timeout_sec, _ALIVE_HARD_CAP_SEC)
    _wait_for_tcp_until(host, port, hard_cap, poll_interval, proc)


def _wait_for_tcp_until(
    host: str,
    port: int,
    hard_cap: float,
    poll_interval: float,
    proc: subprocess.Popen[bytes] | None,
) -> None:
    """The loop of :func:`wait_for_tcp`, bounded by *hard_cap* exactly.

    :meth:`ManagedServer.start` calls it with its ``start_timeout`` and the
    child: a child that exits is reported at once, and one that stays alive
    without opening its port is given no more than ``start_timeout``.
    """
    deadline = time.monotonic() + hard_cap
    last_exc: OSError | None = None
    while time.monotonic() < deadline:
        if proc is not None:
            exit_code = proc.poll()
            if exit_code is not None:
                raise ServerProcessExitedError(exit_code)
        try:
            with socket.create_connection((host, port), timeout=1.0):
                return
        except OSError as exc:
            last_exc = exc
            time.sleep(poll_interval)
    msg = f'Timeout ({hard_cap:.0f}s) waiting for {host}:{port} to accept connections'
    if last_exc:
        msg += f' (last error: {last_exc})'
    raise TimeoutError(msg)


def connection_ready_identity(client: object) -> dict:
    """Extract ConnectionReady identity fields from a connected ``TryllClient``."""
    return {
        'exe_path': getattr(client, 'server_exe_path', '') or '',
        'build_config': getattr(client, 'server_build_config', '') or '',
        'version': getattr(client, 'server_version', '') or '',
        'run_id': getattr(client, 'server_run_id', '') or '',
        'managed': bool(getattr(client, 'server_managed', False)),
        'idle_timeout_seconds': int(getattr(client, 'server_idle_timeout_seconds', 0) or 0),
        'mode': getattr(client, 'server_mode', '') or '',
        'protocol_version': int(getattr(client, 'server_protocol_version', 0) or 0),
        'codegen_fingerprint': getattr(client, 'server_codegen_fingerprint', '') or '',
    }


def wait_for_connection_ready(
    host: str,
    port: int,
    timeout_sec: float,
    proc: subprocess.Popen[bytes] | None = None,
    connect_timeout: float = 5.0,
    poll_interval: float = 0.25,
) -> dict:
    """Block until the server delivers ``ConnectionReady`` on *host*:*port*.

    Stronger than :func:`wait_for_tcp`: readiness means the application-level
    ``ConnectionReady`` hello was actually received, not merely that the TCP
    port accepts.  This closes the cold-start gap where the port accepts a
    connection well before the server has finished starting and can service it
    (the "ConnectionReady-late" failure mode) — a TCP-only check would declare
    "ready" prematurely.

    Like :func:`wait_for_tcp`, it keeps trying while *proc* (if given) is alive,
    bounded by :data:`_ALIVE_HARD_CAP_SEC`, and short-circuits with
    :class:`ServerProcessExitedError` the instant the child exits.  Raises
    :class:`TimeoutError` if the cap elapses while the child is still alive.

    Returns the ConnectionReady identity dict (exe_path, build_config, version,
    run_id, managed, idle_timeout_seconds, protocol_version, codegen_fingerprint)
    captured from the successful probe connection.
    """
    # Lazy import: TryllClient pulls in the wire/codec stack, and importing it
    # at module load would create a cycle (client imports are one-directional
    # away from this module).
    from tryll_client.client import TryllClient
    from tryll_client.errors import ErrorCode, TryllError

    hard_cap = timeout_sec if proc is None else max(timeout_sec, _ALIVE_HARD_CAP_SEC)
    deadline = time.monotonic() + hard_cap
    last_reason = 'no connection attempt completed'
    while time.monotonic() < deadline:
        if proc is not None:
            exit_code = proc.poll()
            if exit_code is not None:
                raise ServerProcessExitedError(exit_code)
        try:
            client = TryllClient.connect(host, port, timeout=connect_timeout)
        except TryllError as exc:
            # TryllError before OSError: the connect errors are both
            # (TryllConnectionError is a ConnectionError, TryllTimeoutError a
            # TimeoutError), so an OSError handler in front would take them
            # all and report every one as a closed port.
            if exc.code == ErrorCode.ConnectionFailed or isinstance(
                    exc.__cause__, TimeoutError):
                # Port not open yet (refused / unreachable) — keep waiting.
                # A TCP connect that ran into connect_timeout is the same
                # case: connect() raises a TryllTimeoutError for it, with the
                # socket's TimeoutError as its cause. The wait for
                # ConnectionReady times out without a cause.
                last_reason = f'port not open ({exc})'
            else:
                # Opened but no valid ConnectionReady: still warming (the wait
                # timed out or the server closed the connection), or (rare for
                # a self-spawned server) a protocol mismatch. Either way, keep
                # waiting while the child is alive rather than aborting.
                last_reason = f'no ConnectionReady ({exc})'
            time.sleep(poll_interval)
            continue
        except OSError as exc:
            # A socket error that did not come from the connect itself.
            last_reason = f'port not open ({exc})'
            time.sleep(poll_interval)
            continue
        # ConnectionReady received. Snapshot identity, then close the probe
        # connection; the caller opens its own connection for the actual run.
        identity = connection_ready_identity(client)
        client.shutdown()
        return identity
    raise TimeoutError(
        f'Timeout ({hard_cap:.0f}s) waiting for ConnectionReady from {host}:{port} '
        f'(last: {last_reason})'
    )


def _pick_free_port(host: str = '127.0.0.1', attempts: int = 3) -> int:
    """Bind an ephemeral socket to port 0, read the OS-assigned port, and close.

    The tiny TOCTOU window between this close and the server's bind() is
    acceptable: the server exits with EADDRINUSE on a collision and the caller
    can retry with another free port.

    Retries a few times before giving up, since the probe can fail transiently
    under port exhaustion or an odd network stack. Returns 0 only when every
    attempt failed — the caller treats that as a launch error rather than
    silently falling back to the shared default port.
    """
    for attempt in range(1, attempts + 1):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind((host, 0))
                return s.getsockname()[1]
        except OSError:
            if attempt < attempts:
                time.sleep(0.05)
    return 0


# Default idle-shutdown grace period (seconds) for launchers in this module.
# An auto-launched server is disposable — nothing here kills the process on
# teardown (see ManagedServer.stop / .terminate) — so it must be told to
# self-exit once no session is using it, or it leaks until the machine
# reboots. Callers with their own explicit reap strategy (e.g. the QA
# harness) should pass 0.
_DEFAULT_IDLE_SHUTDOWN_TIMEOUT = 60


def _append_idle_shutdown_arg(
    extra_args: Sequence[str],
    idle_shutdown_timeout: int,
) -> list[str]:
    """Append ``--idle-shutdown-timeout <N>`` to *extra_args* when appropriate.

    No-op when *idle_shutdown_timeout* is 0 (standalone) or the caller already
    passed the flag explicitly in *extra_args*.
    """
    args = list(extra_args)
    if idle_shutdown_timeout > 0 and '--idle-shutdown-timeout' not in args:
        args += ['--idle-shutdown-timeout', str(idle_shutdown_timeout)]
    return args


def _force_python_launcher(extra_args: Sequence[str]) -> list[str]:
    """This process is the Python SDK, so the server origin is always python.

    A caller-supplied ``--launcher`` is removed, including a bare flag or a
    value that looks like another flag, and ``--launcher python`` is prepended.
    """
    kept: list[str] = []
    index = 0
    args = list(extra_args)
    while index < len(args):
        if args[index] == '--launcher':
            if index + 1 < len(args) and not args[index + 1].startswith('-'):
                index += 2
            else:
                index += 1
            continue
        kept.append(args[index])
        index += 1
    return ['--launcher', 'python', *kept]


class ServerProcess(NamedTuple):
    """Return value of :func:`start_server_process`.

    *proc* is the spawned child. *port* is the port it was actually told to
    bind — when the caller left *port* at its default, :func:`start_server_process`
    auto-allocates a free ephemeral one, so this is the only way a direct
    caller can learn which port that turned out to be (the process was
    launched with ``--port <port>``, not the caller's original default).
    """

    proc: subprocess.Popen[bytes]
    port: int


def start_server_process(
    exe: Path,
    port: int = _DEFAULT_PORT,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    log_dir: Path | None = None,
    extra_args: Sequence[str] = (),
    host: str = '127.0.0.1',
    idle_shutdown_timeout: int = _DEFAULT_IDLE_SHUTDOWN_TIMEOUT,
) -> ServerProcess:
    """Start *exe* as a child process, passing ``--port <port>`` on the command line.

    *cwd* defaults to the executable's directory (where ``data/`` usually lives).

    *log_dir* is the directory where ``server_stdout.txt`` and
    ``server_stderr.txt`` are written.  Defaults to the executable's directory.
    Pass ``Path(os.devnull)`` to suppress output entirely.

    *extra_args* is appended to the command line after ``--port <port>``; use it
    to pass server-startup flags such as ``--telemetry-level``.

    When *port* is the default (9100) the function allocates a free ephemeral
    port automatically so every launcher gets its own isolated port.  Pass an
    explicit port to override.

    *idle_shutdown_timeout* is passed as ``--idle-shutdown-timeout <N>`` (default
    60s) so the server self-exits once no session is using it — nothing calling
    this function kills the process on teardown. Pass 0 for a standalone server
    that should run until explicitly stopped (e.g. via :func:`stop_server_process`),
    or if *extra_args* already includes the flag.

    Returns:
        A :class:`ServerProcess` carrying the child process and the port it
        was actually launched on — read ``.port`` rather than assuming the
        caller's *port* argument, since it may have been auto-allocated.
    """
    if port == _DEFAULT_PORT:
        picked = _pick_free_port(host)
        if not picked:
            raise OSError(
                'failed to allocate a free port after several attempts '
                '(port exhaustion?); refusing to silently fall back to the '
                f'shared default port {_DEFAULT_PORT}')
        port = picked

    workdir = cwd if cwd is not None else exe.parent
    log_root = log_dir if log_dir is not None else exe.parent

    stdout_path = log_root / 'server_stdout.txt'
    stderr_path = log_root / 'server_stderr.txt'
    print(f'[managed] Server stdout -> {stdout_path}')
    print(f'[managed] Server stderr -> {stderr_path}')

    stdout_file = open(stdout_path, 'w', encoding='utf-8')   # noqa: WPS515
    stderr_file = open(stderr_path, 'w', encoding='utf-8')   # noqa: WPS515

    args = _force_python_launcher(
        _append_idle_shutdown_arg(extra_args, idle_shutdown_timeout))

    proc = subprocess.Popen(
        [str(exe), '--port', str(port), *args],
        cwd=str(workdir),
        env=env,
        stdout=stdout_file,
        stderr=stderr_file,
        **_isolated_child_kwargs(),
    )
    return ServerProcess(proc, port)


def stop_server_process(
    proc: subprocess.Popen[bytes],
    *,
    terminate_timeout: float = 8.0,
) -> None:
    """Terminate *proc*; ``kill`` if it does not exit within *terminate_timeout*."""
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=terminate_timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5.0)


def server_crash_info(proc: subprocess.Popen[bytes]) -> tuple[bool, int | None]:
    """Classify whether *proc* crashed, based on whether it exited on its own.

    The robust signal is "did the process exit *before* we asked it to stop":

    * ``poll()`` is ``None`` — still running; the caller will ``terminate()`` it,
      which on Windows yields a nonzero exit code that must NOT be mistaken for a
      crash.  Returns ``(False, None)``.
    * exited with code ``0`` — clean self-exit (unusual for the managed server).
      Returns ``(False, 0)``.
    * exited with a nonzero code — crashed (e.g. ``0xC0000005`` access violation).
      Returns ``(True, code)``.

    Call this *before* :func:`stop_server_process`.
    """
    code = proc.poll()
    if code is None:
        return (False, None)
    return (code != 0, code)


# ── ManagedServer ─────────────────────────────────────────────────────────────


class ManagedServer:
    """RAII handle around a child ``tryll_server`` process.

    Use as a context manager (recommended), or call :meth:`stop` explicitly::

        with ManagedServer.start(exe=Path("..."), port=9100) as srv:
            client = TryllClient.connect(srv.host, srv.port)
            ...

    Without *exe* the server is found by
    :func:`~tryll_client.server_install.resolve_server_exe`: the environment
    variable ``TRYLL_SERVER_EXE``, then the server ``tryll-client install``
    put in the per-user cache. Nothing is downloaded at start.
    The server is always launched with ``--port <port>`` so the caller's port
    takes precedence over whatever is in ``server-config.json``, and (unless
    *idle_shutdown_timeout* is 0) with ``--idle-shutdown-timeout <N>`` so it
    self-exits once no session is using it — :meth:`stop` releases our handle
    but does not kill the process.
    """

    def __init__(
        self,
        *,
        exe: Path | str | None = None,
        host: str = '127.0.0.1',
        port: int = 9100,
        cwd: Path | None = None,
        extra_args: Sequence[str] = (),
        stdout: Path | None = None,
        stderr: Path | None = None,
        start_timeout: float = 30.0,
        stop_timeout: float = 8.0,
        idle_shutdown_timeout: int = _DEFAULT_IDLE_SHUTDOWN_TIMEOUT,
    ) -> None:
        # None: found when the server is started (resolve_server_exe).
        self._exe: Path | None = Path(exe) if exe is not None else None
        self._host        = host
        self._port        = port
        self._cwd         = cwd
        self._extra_args  = list(extra_args)
        self._stdout      = stdout
        self._stderr      = stderr
        self._start_timeout = start_timeout
        self._stop_timeout  = stop_timeout
        self._idle_shutdown_timeout = idle_shutdown_timeout
        self._proc: subprocess.Popen[bytes] | None = None

    # ── Factory ───────────────────────────────────────────────────────────────

    @classmethod
    def start(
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
        idle_shutdown_timeout: int = _DEFAULT_IDLE_SHUTDOWN_TIMEOUT,
    ) -> 'ManagedServer':
        """Spawn the server and block until its TCP port is ready.

        Args:
            exe:           Path to ``tryll_server[.exe]``.  Optional: without it
                           the server is the one ``TRYLL_SERVER_EXE`` names,
                           else the one ``tryll-client install`` put in the
                           per-user cache (see
                           :func:`~tryll_client.server_install.resolve_server_exe`).
                           Nothing is downloaded here.
            host:         Host string for the TCP ready-probe (default ``127.0.0.1``).
            port:          TCP port; passed as ``--port`` to the server (default 9100).
            cwd:           Working directory for the child process (defaults to
                           ``exe.parent``).
            extra_args:    Additional CLI arguments appended after the structured flags.
            mode:          ``--mode`` value (``tryll-dev``, ``client-dev``, ``client-prod``).
            project_name:  ``--project-name``.
            project_id:    ``--project-id`` (32 hexadecimal characters).
            project_dir:   ``--project-dir``.
            storage_root:  ``--storage-root``.
            log_dir:       ``--log-dir``.
            stdout:        File path for child stdout redirection (``None`` = discard).
            stderr:        File path for child stderr redirection (``None`` = discard).
            start_timeout: Seconds to wait for the TCP port to open (default 30).
            stop_timeout:  Seconds to wait for clean exit on :meth:`terminate` (default 8).
            idle_shutdown_timeout: Seconds of idle (zero sessions, no in-flight
                downloads) after which the server self-exits; passed as
                ``--idle-shutdown-timeout <N>`` (default 60). :meth:`stop` does
                **not** kill the process — it relies on this timer — so pass 0
                only when the caller has its own explicit reap strategy (e.g.
                the QA harness, which always calls :func:`stop_server_process`).

        Returns:
            A :class:`ManagedServer` whose port is accepting connections.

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
                               opens (a wrong ``mode``, a missing project
                               argument, a port that is taken). Raised as
                               soon as the process is gone, not after
                               *start_timeout*; ``exit_code`` is its code.
            TimeoutError:      If the server is still running and its port
                               does not open within *start_timeout*.
            OSError:           If the process cannot be spawned.
        """
        flags: list[str] = []
        def _flag(name: str, value: Path | str | None) -> None:
            if value:
                flags.extend([name, str(value)])
        _flag('--mode', mode)
        _flag('--project-name', project_name)
        _flag('--project-id', project_id)
        _flag('--project-dir', project_dir)
        _flag('--storage-root', storage_root)
        _flag('--log-dir', log_dir)
        ms = cls(
            exe=exe,
            host=host,
            port=port,
            cwd=cwd,
            extra_args=[*flags, *extra_args],
            stdout=stdout,
            stderr=stderr,
            start_timeout=start_timeout,
            stop_timeout=stop_timeout,
            idle_shutdown_timeout=idle_shutdown_timeout,
        )
        ms._spawn_and_wait()
        return ms

    # ── Properties ────────────────────────────────────────────────────────────

    @property
    def exe(self) -> Path | None:
        """Path of the server executable. ``None`` until the server is
        started when no ``exe`` was given; after the start it is the
        executable that was found."""
        return self._exe

    @property
    def host(self) -> str:
        """Host string to pass to :func:`TryllClient.connect`."""
        return self._host

    @property
    def port(self) -> int:
        """TCP port the server is listening on."""
        return self._port

    @property
    def pid(self) -> int:
        """PID of the child process, or -1 if not running."""
        return self._proc.pid if self._proc is not None else -1

    @property
    def is_running(self) -> bool:
        """``True`` while the child process is alive."""
        return self._proc is not None and self._proc.poll() is None

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    def stop(self, *, timeout: float | None = None) -> None:  # noqa: ARG002
        """Release the process handle without killing the server.

        The server self-exits via its idle-shutdown timer (managed mode).
        Callers that need an immediate, guaranteed stop (e.g. spawn succeeded
        but connect/handshake failed, so no session was ever created and
        nothing else can be relying on this process) should call
        :meth:`terminate` instead. The QA harness uses
        :func:`stop_server_process` directly for the same reason.
        """
        # Just drop our reference; the server self-exits when idle.
        self._proc = None

    def terminate(self, *, timeout: float | None = None) -> None:
        """Immediately hard-kill the child process, if still running.

        Idempotent — safe to call more than once. After :meth:`stop` (which
        leaving the ``with`` block and ``ConnectedSession.shutdown()`` call)
        it does nothing: the handle is already released, so call it before.
        Call it only when this server is yours alone: another program can
        connect to its port after the handshake and rely on it staying up
        until its own idle timeout.
        """
        proc = self._proc
        self._proc = None
        if proc is not None:
            stop_server_process(
                proc,
                terminate_timeout=timeout if timeout is not None else self._stop_timeout,
            )

    def __enter__(self) -> 'ManagedServer':
        return self

    def __exit__(self, *exc: object) -> None:
        self.stop()

    # ── Internal ──────────────────────────────────────────────────────────────

    def _spawn_and_wait(self) -> None:
        # Lazy import: server_install is needed only to find a server.
        from tryll_client.server_install import resolve_server_exe

        # No exe given: TRYLL_SERVER_EXE, then the per-user cache. Never a
        # download; a missing server is a FileNotFoundError that says what to run.
        exe = resolve_server_exe(self._exe).expanduser().resolve()
        if not exe.is_file():
            raise FileNotFoundError(f'ManagedServer: server executable not found: {exe}')
        if self._exe is None:
            self._exe = exe

        workdir = self._cwd if self._cwd is not None else exe.parent

        stdout_fh = None
        stderr_fh = None
        if self._stdout is not None:
            Path(self._stdout).parent.mkdir(parents=True, exist_ok=True)
            stdout_fh = open(self._stdout, 'w', encoding='utf-8')  # noqa: WPS515
        if self._stderr is not None:
            Path(self._stderr).parent.mkdir(parents=True, exist_ok=True)
            stderr_fh = open(self._stderr, 'w', encoding='utf-8')  # noqa: WPS515

        # When the caller left the default port we auto-allocate a free one.
        # Because there is a tiny TOCTOU window between picking the port and the
        # server binding it, the server exits with _SERVER_EXIT_PORT_IN_USE on a
        # collision; we then retry on a freshly allocated port.  An explicit port
        # is authoritative — no retry.
        auto_port = (self._port == _DEFAULT_PORT)
        max_attempts = 4 if auto_port else 1

        extra_args = _force_python_launcher(
            _append_idle_shutdown_arg(self._extra_args, self._idle_shutdown_timeout))

        for attempt in range(1, max_attempts + 1):
            if auto_port:
                picked = _pick_free_port(self._host)
                if not picked:
                    raise OSError(
                        'failed to allocate a free port after several attempts '
                        '(port exhaustion?); refusing to silently fall back to the '
                        f'shared default port {_DEFAULT_PORT}')
                self._port = picked

            cmd = [str(exe), '--port', str(self._port), *extra_args]
            _reject_oversized_windows_command(cmd)
            proc = subprocess.Popen(
                cmd,
                cwd=str(workdir),
                stdout=stdout_fh if stdout_fh is not None else subprocess.DEVNULL,
                stderr=stderr_fh if stderr_fh is not None else subprocess.DEVNULL,
                **_isolated_child_kwargs(),
            )
            self._proc = proc

            try:
                # The child is watched: an exit before the port opens is
                # reported at once, not when start_timeout is over.
                _wait_for_tcp_until(
                    self._host, self._port, self._start_timeout, 0.25, proc)
                return  # ready
            except TimeoutError:
                ret = proc.poll()
                if ret is None:
                    # Still running but never opened the port — a genuine
                    # timeout.  Force-kill our own failed child and propagate.
                    stop_server_process(proc)
                    self._proc = None
                    raise
                # It exited between the last poll and the deadline.
                exited = ServerProcessExitedError(ret)
            except ServerProcessExitedError as exc:
                exited = exc

            self._proc = None
            if exited.port_conflict and auto_port and attempt < max_attempts:
                print(
                    f'[managed] Port {self._port} was taken before the server '
                    f'could bind (attempt {attempt}/{max_attempts}); retrying '
                    f'on a new free port'
                )
                continue
            raise exited from None
