"""Exception types for Tryll client errors.

Every failure of a call on a connection is a :class:`TryllError`: an error the
server reports, a reply that cannot be decoded, a timeout, a connection that
cannot be opened or is lost. ``code`` is a number from
``tryll/common/include/tryll/ErrorCodes.h``, delivered as an
:class:`ErrorCode` member when this client knows the number.

Two failures have a class of their own, so they can be caught on their own
and by the Python built-in they also are:

* :class:`TryllTimeoutError` (also a ``TimeoutError``), code ``Timeout``
  (1003): a call waited longer than its ``timeout`` for the server's reply.
* :class:`TryllConnectionError` (also a ``ConnectionError``), code
  ``ConnectionFailed`` (1001) when the TCP connection cannot be opened and
  ``ConnectionDropped`` (1002) when an open one is lost.

Both built-ins are ``OSError`` subclasses. A handler that lists ``OSError``,
``TimeoutError`` or ``ConnectionError`` before ``TryllError`` therefore takes
these two; put ``except TryllError`` first where the order matters. A
``concurrent.futures.TimeoutError`` from ``future.result(timeout)`` is the
same class as the built-in ``TimeoutError`` and is *not* a ``TryllError``: it
means the caller stopped waiting, the turn is still running.

``code`` is ``0`` for an error that has no number: a user callback that
raised (see ``AgentProxy.set_on_error``) and a few argument checks the client
makes before it sends anything.

Starting the server process is not a call on a connection, so
``ManagedServer.start`` and ``TryllClient.run_and_connect`` raise built-in
exceptions for it: ``FileNotFoundError``, ``OSError``, a plain
``TimeoutError`` when the port does not open in time, and
``ServerProcessExitedError`` (a ``RuntimeError`` with the ``exit_code``) as
soon as the process exits before its port opened.
"""


from tryll_client._generated.error_codes import ErrorCode as ErrorCode

__all__ = ["ErrorCode", "TryllError", "TryllTimeoutError", "TryllConnectionError"]


def _typed_code(code: int) -> int:
    """Return *code* as an :class:`ErrorCode` member when it is a known, non-zero number.

    Zero stays a plain ``0``, never ``ErrorCode.Ok``: an error must not read
    as success. A number this client does not know (a newer server) stays a
    plain ``int`` too.
    """
    if not code:
        return 0
    try:
        return ErrorCode(code)
    except ValueError:
        return int(code)


class TryllError(Exception):
    """Raised on server errors, protocol errors, timeouts and connection failures.

    Attributes:
        code: Error code from the server's ``ErrorCodes.h``
            ranges (1xxx connection, 2xxx session, 3xxx agent, 4xxx inference,
            5xxx protocol, 6xxx model management, 7xxx string storage,
            8xxx embedded storage and mutable knowledge bases). An
            :class:`ErrorCode` member for a number this client knows, so
            ``err.code == ErrorCode.AgentBusy`` and ``err.code == 3004`` both
            work, and it prints and serialises as the number. A plain ``int``
            for an unknown number, and a plain ``0`` for an error without a
            code.
    """

    def __init__(self, message: str, code: int = 0) -> None:
        """Initialise a Tryll client error.

        Args:
            message: Human-readable description of the failure, typically
                copied from the server's ``ErrorResponse.message`` field
                or synthesised locally (e.g. "Timeout (30s) waiting…").
            code: Numeric error code from ``ErrorCodes.h`` ranges, as an
                ``int`` or an :class:`ErrorCode`; zero for an error without
                a code.
        """
        super().__init__(message)
        self.code = _typed_code(code)

    def __str__(self) -> str:
        """Return the message, prefixed with ``[code]`` when non-zero."""
        if self.code:
            return f"[{int(self.code)}] {super().__str__()}"
        return super().__str__()


class TryllTimeoutError(TryllError, TimeoutError):
    """A call waited longer than its ``timeout`` for the server's reply.

    ``code`` is ``ErrorCode.Timeout`` (1003). The connection is still usable.
    Also a built-in ``TimeoutError``, so ``except TimeoutError`` catches it.
    """

    def __init__(self, message: str, code: int = ErrorCode.Timeout) -> None:
        """Initialise a timeout error; *code* defaults to ``Timeout`` (1003)."""
        super().__init__(message, code)


class TryllConnectionError(TryllError, ConnectionError):
    """The connection to the server could not be opened, or it was lost.

    ``code`` is ``ErrorCode.ConnectionFailed`` (1001) when the TCP connection
    cannot be opened and ``ErrorCode.ConnectionDropped`` (1002) when an open
    connection is closed or stops carrying Tryll frames. After 1002 the
    client is of no further use: connect again and create new agents. Also a
    built-in ``ConnectionError``, so ``except ConnectionError`` and
    ``except OSError`` catch it.
    """

    def __init__(self, message: str, code: int = ErrorCode.ConnectionDropped) -> None:
        """Initialise a connection error; *code* defaults to ``ConnectionDropped`` (1002)."""
        super().__init__(message, code)


def _error_from_code(message: str, code: int) -> TryllError:
    """Build the error class that belongs to *code*.

    The client makes the timeout and connection codes itself; every other
    code, from the server or unknown, is a plain :class:`TryllError`.
    """
    if code == ErrorCode.Timeout:
        return TryllTimeoutError(message, code)
    if code in (ErrorCode.ConnectionFailed, ErrorCode.ConnectionDropped):
        return TryllConnectionError(message, code)
    return TryllError(message, code)
