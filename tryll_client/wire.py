"""Low-level TCP framing: 4-byte little-endian length prefix + payload."""

import socket
import struct

from tryll_client.protocol import MAX_FRAME_PAYLOAD_BYTES


class FramingError(Exception):
    """The bytes on the socket are not a Tryll frame stream.

    Raised for a length prefix outside ``[1, MAX_FRAME_PAYLOAD_BYTES]``, the
    range the server and the C++ client enforce (``IsValidPayloadLength`` in
    ``tryll/common/include/tryll/Protocol.h``). After it the position of the
    next frame is unknown, so the connection cannot be used any more.
    """


def send_frame(sock: socket.socket, data: bytes) -> None:
    """Send a length-prefixed frame over the socket."""
    header = struct.pack('<I', len(data))
    sock.sendall(header + data)


def recv_frame(sock: socket.socket) -> bytes:
    """Receive one length-prefixed frame, blocking until complete.

    Raises:
        ConnectionError: The peer closed the connection.
        FramingError: The length prefix is zero or above the frame limit. A
            peer that is not a Tryll server (an HTTP banner reads as a length
            of over a gigabyte) is reported at once instead of blocking in
            ``recv`` for bytes that never come.
    """
    header = _recv_exact(sock, 4)
    length = struct.unpack('<I', header)[0]
    if not 0 < length <= MAX_FRAME_PAYLOAD_BYTES:
        raise FramingError(
            f'frame length {length} is out of range [1, {MAX_FRAME_PAYLOAD_BYTES}]')
    return _recv_exact(sock, length)


def _recv_exact(sock: socket.socket, n: int) -> bytes:
    chunks: list[bytes] = []
    received = 0
    while received < n:
        chunk = sock.recv(n - received)
        if not chunk:
            raise ConnectionError("Connection closed by remote host")
        chunks.append(chunk)
        received += len(chunk)
    return b''.join(chunks)
