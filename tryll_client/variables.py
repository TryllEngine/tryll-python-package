"""AgentVariables — per-agent typed variable mirror with deferred-flush staging.

Mirrors the store declared at ``create_agent(variables=...)`` time: a mapping-
like local cache seeded from the declaration, pre-validated locally (unknown
name / type mismatch raise immediately — no wire round-trip), with mutations
coalesced per name and flushed as one batched ``UpdateAgentVariablesRequest``
immediately before the agent's next ``send_message``/``send_message_nowait``/
``resume``/``change_param``/``change_params`` call (never before ``cancel``).

Staged writes are coalesced per name (last value wins for scalars; a minimal
add/remove delta, or a whole-set assign, whichever is smaller, for sets) so
rapid repeated writes never grow the batch unboundedly. A rejected flush is
recovered rather than silently dropped: a transient ``AgentBusy`` re-stages the
batch behind any newer writes; a hard rejection re-syncs the affected names from
the server so the optimistic mirror never stays diverged. Either way the error
propagates to the caller.

A flush waits for the server's answer, which the client's reader thread cannot
do for itself. ``send_message_nowait`` and ``resume_nowait`` called there, in a
callback, send the batch without waiting (``_flush_ahead_of_nowait``); every
other flush on that thread raises at once and leaves the writes staged.

Same shape as the C++ client's ``Tryll::Client::AgentVariables`` — see
``tryll/clients/cpp/include/tryll/AgentVariables.h``.
"""

from __future__ import annotations

import threading
from concurrent.futures import Future
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Iterator, Optional

from tryll_client.codec import (
    VARIABLE_OP_ADD_TO_SET,
    VARIABLE_OP_ASSIGN,
    VARIABLE_OP_REMOVE_FROM_SET,
    VARIABLE_OP_RESET,
    VARIABLE_VALUE_BOOL,
    VARIABLE_VALUE_FLOAT,
    VARIABLE_VALUE_INT,
    VARIABLE_VALUE_STRING,
    VARIABLE_VALUE_STRING_SET,
)
from tryll_client.errors import TryllConnectionError, TryllError

if TYPE_CHECKING:
    from tryll_client.client import TryllClient

__all__ = ["AgentVariables", "VariableDecl", "infer_variable_type"]

# AgentBusy — the one flush error that is transient (a turn is still running).
_AGENT_BUSY = 3004

_TYPE_NAMES = {
    VARIABLE_VALUE_INT: "int",
    VARIABLE_VALUE_FLOAT: "float",
    VARIABLE_VALUE_STRING: "string",
    VARIABLE_VALUE_BOOL: "bool",
    VARIABLE_VALUE_STRING_SET: "string set",
}


@dataclass
class VariableDecl:
    """One agent-variable value plus immutable declaration metadata."""

    value: Any
    allow_output_substitution: bool = False


def infer_variable_type(value: Any) -> int:
    """Infer the VARIABLE_VALUE_* wire tag for a native Python value.

    ``bool`` must be checked before ``int`` since ``bool`` is an ``int``
    subclass in Python.
    """
    if isinstance(value, bool):
        return VARIABLE_VALUE_BOOL
    if isinstance(value, int):
        return VARIABLE_VALUE_INT
    if isinstance(value, float):
        return VARIABLE_VALUE_FLOAT
    if isinstance(value, str):
        return VARIABLE_VALUE_STRING
    if isinstance(value, (set, frozenset, list, tuple)):
        return VARIABLE_VALUE_STRING_SET
    raise TryllError(f"unsupported agent variable value type: {type(value).__name__}")


def _normalize_set(value: Any) -> list[str]:
    """Canonicalize a string-set value: sorted, de-duplicated, str-only.

    Non-string elements are rejected (rather than silently ``str()``-coerced)
    so the local mirror and the server agree on set membership.
    """
    items = list(value)
    for v in items:
        if not isinstance(v, str):
            raise TryllError(
                f"string-set elements must be str, got {type(v).__name__}", 3014
            )
    return sorted(set(items))


class AgentVariables:
    """Mapping-like local mirror of one agent's declared per-agent variables."""

    def __init__(
        self,
        client: 'TryllClient',
        agent_id: int,
        declared: Optional[dict[str, tuple[int, Any]]] = None,
    ) -> None:
        """Seed the mirror from the declaration passed to ``create_agent``.

        Args:
            client: Parent :class:`~tryll_client.client.TryllClient`.
            agent_id: Server-assigned agent id this store belongs to.
            declared: ``{name: (value_type, initial_value)}`` — the exact
                declaration sent in ``CreateAgentRequest.variables``.
        """
        declared = declared or {}
        self._client = client
        self._agent_id = agent_id
        self._declared: dict[str, int] = {name: vtype for name, (vtype, _) in declared.items()}
        # Normalize declared string-sets so the mirror, reset baseline, and
        # server all agree on membership/order.
        self._initial: dict[str, Any] = {}
        for name, (vtype, val) in declared.items():
            self._initial[name] = _normalize_set(val) if vtype == VARIABLE_VALUE_STRING_SET else val
        self._values: dict[str, Any] = {name: self._copy(val) for name, val in self._initial.items()}

        # Coalesced staged writes, keyed by name in first-touch order. Each
        # entry is {"wholesale": bool, "adds": set[str], "removes": set[str]}.
        self._pending_order: list[str] = []
        self._pending: dict[str, dict] = {}
        # The batch awaiting an ack (empty when none in flight), kept so a
        # rejected flush can re-stage (AgentBusy) or re-sync (hard error).
        self._in_flight_order: list[str] = []
        self._in_flight: dict[str, dict] = {}
        # Names in batches that were sent without waiting
        # (_flush_ahead_of_nowait) and are not answered yet, with the number
        # of such batches per name. More than one can be on its way.
        self._unanswered: dict[str, int] = {}

    # ── mapping-like introspection ──────────────────────────────────────────

    def is_declared(self, name: str) -> bool:
        return name in self._declared

    def declared_type(self, name: str) -> Optional[int]:
        return self._declared.get(name)

    def snapshot(self) -> dict[str, Any]:
        """Return a deep copy of every declared variable's current local value."""
        return {name: self._copy(val) for name, val in self._values.items()}

    def __contains__(self, name: object) -> bool:
        return name in self._declared

    def __iter__(self) -> Iterator[str]:
        return iter(self._declared)

    def __len__(self) -> int:
        return len(self._declared)

    def __getitem__(self, name: str) -> Any:
        self._require_declared(name)
        return self._copy(self._values[name])

    def __setitem__(self, name: str, value: Any) -> None:
        self.set(name, value)

    def get(self, name: str, default: Any = None) -> Any:
        if name not in self._declared:
            return default
        return self._copy(self._values[name])

    @property
    def is_dirty(self) -> bool:
        return bool(self._pending_order)

    # ── mutation ─────────────────────────────────────────────────────────────

    def set(self, name: str, value: Any) -> None:
        """Stage an ``Assign`` — *value*'s inferred type must match the declaration.

        A plain Python ``int`` is accepted for a variable declared ``float``
        (matches the filter grammar's int-to-float promotion); every other
        type mismatch raises immediately, before anything is queued for the
        wire.
        """
        expected = self._require_declared(name)
        actual = infer_variable_type(value)
        if actual != expected:
            if expected == VARIABLE_VALUE_FLOAT and actual == VARIABLE_VALUE_INT:
                value = float(value)
            else:
                raise TryllError(
                    f"variable '{name}' expects {_TYPE_NAMES[expected]}, "
                    f"got {_TYPE_NAMES[actual]}",
                    3014,
                )
        if expected == VARIABLE_VALUE_STRING_SET:
            value = _normalize_set(value)
        self._values[name] = value
        # Coalesce: a whole-value assign supersedes any prior op for this name.
        entry = self._touch_pending(name)
        entry["mode"] = "assign"
        entry["adds"].clear()
        entry["removes"].clear()

    def add_to_set(self, name: str, element: str) -> None:
        """Stage an idempotent ``AddToSet`` — *name* must be a declared string set."""
        expected = self._require_declared(name)
        if expected != VARIABLE_VALUE_STRING_SET:
            raise TryllError(f"variable '{name}' is not a string set", 3014)
        if not isinstance(element, str):
            raise TryllError(
                f"string-set elements must be str, got {type(element).__name__}", 3014
            )
        current = set(self._values.get(name) or [])
        current.add(element)
        self._values[name] = sorted(current)
        entry = self._touch_pending(name)
        if entry["mode"] is None:
            entry["removes"].discard(element)
            entry["adds"].add(element)
        else:
            # An edit after a wholesale assign/reset: fold into an assign of
            # the final mirror value (a pure Reset no longer describes it).
            entry["mode"] = "assign"

    def remove_from_set(self, name: str, element: str) -> None:
        """Stage an idempotent ``RemoveFromSet`` — *name* must be a declared string set."""
        expected = self._require_declared(name)
        if expected != VARIABLE_VALUE_STRING_SET:
            raise TryllError(f"variable '{name}' is not a string set", 3014)
        if not isinstance(element, str):
            raise TryllError(
                f"string-set elements must be str, got {type(element).__name__}", 3014
            )
        current = set(self._values.get(name) or [])
        current.discard(element)
        self._values[name] = sorted(current)
        entry = self._touch_pending(name)
        if entry["mode"] is None:
            entry["adds"].discard(element)
            entry["removes"].add(element)
        else:
            entry["mode"] = "assign"

    def reset(self, name: str) -> None:
        """Stage a ``Reset`` — restores the ``create_agent``-time initial value."""
        self._require_declared(name)
        self._values[name] = self._copy(self._initial[name])
        entry = self._touch_pending(name)
        entry["mode"] = "reset"
        entry["adds"].clear()
        entry["removes"].clear()

    def stage_batch(self, ops: list[tuple[str, str, Any]]) -> None:
        """Stage a batch atomically: validate+stage every op, or roll back all.

        *ops* is a list of ``(op_name, name, value)`` where ``op_name`` is one
        of ``assign`` / ``add_to_set`` / ``remove_from_set`` / ``reset`` (the
        ``value`` is ignored for ``reset``). On the first invalid op the mirror
        and staged queue are restored to their pre-call state and the error is
        re-raised, so a rejected batch leaves nothing dirty — mirroring the
        server's own validate-all-then-apply atomicity.
        """
        checkpoint = self._snapshot_state()
        try:
            for op_name, name, value in ops:
                if op_name == 'assign':
                    self.set(name, value)
                elif op_name == 'add_to_set':
                    self.add_to_set(name, value)
                elif op_name == 'remove_from_set':
                    self.remove_from_set(name, value)
                elif op_name == 'reset':
                    self.reset(name)
                else:
                    raise TryllError(f"unknown variable op '{op_name}'", 3015)
        except TryllError:
            self._restore_state(checkpoint)
            raise

    # ── flush / sync ─────────────────────────────────────────────────────────

    def flush_if_dirty(self, timeout: float = 10.0) -> None:
        """Send every staged mutation as one batched ``UpdateAgentVariablesRequest``.

        Called automatically at the top of ``send_message``,
        ``send_message_nowait``, ``resume``, ``change_param``, and
        ``change_params`` — deliberately *not* before ``cancel``. No-op when
        nothing is staged.

        The batch is retained in-flight until acknowledged. On a transient
        ``AgentBusy`` it is re-staged behind any newer writes and the error is
        re-raised; on a hard rejection the affected names are re-synced from the
        server before re-raising, so a rejected batch never leaves the mirror
        silently diverged.

        Raises:
            TryllError: What the server rejects (see above). Also at once,
                with nothing sent and every write still staged, when it is
                called on the client's reader thread, inside a callback: the
                flush waits for an answer that only that thread could read.
        """
        if not self._pending_order:
            return
        # Before the batch moves, so a refused flush leaves the writes staged.
        self._client._check_not_reader_thread()
        updates = self._build_wire_batch()
        # Move the coalesced batch in-flight so a rejection can recover it.
        self._in_flight_order = self._pending_order
        self._in_flight = self._pending
        self._pending_order = []
        self._pending = {}

        req_id = self._client._next_id()
        try:
            self._client._update_agent_variables(req_id, self._agent_id, updates, timeout)
        except TryllError as exc:
            self._recover_from_failed_flush(exc, timeout)
            raise
        else:
            self._in_flight_order = []
            self._in_flight = {}

    def _flush_ahead_of_nowait(self) -> Optional[Future]:
        """The flush of ``send_message_nowait`` and ``resume_nowait``.

        Off the client's reader thread this is :meth:`flush_if_dirty`: it
        waits for the server's answer, raises what the server rejects, and
        returns ``None``.

        On the reader thread, inside a callback, nothing may wait. The batch
        is sent and this returns at once, with a Future for the server's
        answer (``None`` when nothing is staged). The caller sends its own
        frame right behind it. The server takes the two in that order, so
        the turn runs with the new values.

        A batch the server rejects is recovered when its answer arrives, as
        in :meth:`flush_if_dirty`: re-staged on ``AgentBusy``, re-synced from
        the server otherwise. The frame behind it is on its way by then and
        is not held back, so the caller has to pass the Future's error on.
        """
        # Identity, so that only a real reader thread takes this path.
        if threading.current_thread() is not self._client._reader:
            self.flush_if_dirty()
            return None
        if not self._pending_order:
            return None
        updates = self._build_wire_batch()
        order, batch = self._pending_order, self._pending
        self._pending_order = []
        self._pending = {}
        for name in order:
            self._unanswered[name] = self._unanswered.get(name, 0) + 1

        req_id = self._client._next_id()
        try:
            future = self._client._update_agent_variables_nowait(
                req_id, self._agent_id, updates)
        except TryllError as exc:
            # Not sent (the connection is closed): recover as for a rejection.
            self._nowait_flush_answered(order, batch, exc)
            raise
        future.add_done_callback(
            lambda done: self._nowait_flush_answered(order, batch, done.exception()))
        return future

    def _nowait_flush_answered(
        self,
        order: list[str],
        batch: dict[str, dict],
        exc: Optional[BaseException],
    ) -> None:
        """The server answered a batch of :meth:`_flush_ahead_of_nowait`.

        Runs on the reader thread. *exc* is ``None`` for an Ack.
        """
        for name in order:
            left = self._unanswered.get(name, 0) - 1
            if left > 0:
                self._unanswered[name] = left
            else:
                self._unanswered.pop(name, None)
        if exc is None or isinstance(exc, TryllConnectionError):
            # An Ack, or a connection that is gone: no server left to
            # reconcile the mirror with.
            return
        resync = self._restage_or_names_to_resync(exc, order, batch)
        if resync:
            self._sync_from_server_nowait(resync)

    def _recover_from_failed_flush(self, exc: TryllError, timeout: float) -> None:
        # Take ownership of the in-flight batch and clear it first, so the
        # hard-error re-sync below is not skipped by its own in-flight guard.
        in_flight_order = self._in_flight_order
        in_flight = self._in_flight
        self._in_flight_order = []
        self._in_flight = {}

        resync = self._restage_or_names_to_resync(exc, in_flight_order, in_flight)
        if resync:
            try:
                self.sync_from_server(resync, timeout)
            except TryllError:
                pass  # best-effort; the original error still propagates

    def _restage_or_names_to_resync(
        self,
        exc: BaseException,
        order: list[str],
        batch: dict[str, dict],
    ) -> list[str]:
        """Recover the staging state from a failed batch.

        Returns the names whose mirror value must be fetched from the server
        (empty after a transient ``AgentBusy``, where the batch is re-staged).
        """
        if getattr(exc, 'code', None) == _AGENT_BUSY:
            # Transient: re-stage in-flight entries not superseded by a newer
            # staged write (newer wins), to retry on the next interaction.
            for name in order:
                if name in self._pending:
                    continue
                entry = batch[name]
                if name in self._unanswered:
                    # A later batch for this name is still on its way. The
                    # mirror holds the value that is meant to win, so send
                    # that whole value, not this batch's older delta.
                    entry = {"mode": "assign", "adds": set(), "removes": set()}
                self._pending_order.append(name)
                self._pending[name] = entry
            return []
        # Hard rejection: re-sync the affected names (skipping any with a
        # newer staged write) so the optimistic mirror is reconciled.
        return [n for n in order if n not in self._pending]

    def sync_from_server(
        self,
        names: Optional[list[str]] = None,
        timeout: float = 10.0,
    ) -> None:
        """Refresh the local mirror from the server's authoritative current values.

        Names with a locally newer (staged or in-flight) write are skipped, so a
        server snapshot never clobbers an unsent local change.

        Args:
            names: Variable names to fetch; empty/``None`` fetches all
                declared variables.
        """
        req_id = self._client._next_id()
        remote = self._client._get_agent_variables(req_id, self._agent_id, names or [], timeout)
        self._apply_remote(remote)

    def _sync_from_server_nowait(self, names: list[str]) -> None:
        """:meth:`sync_from_server` for the reader thread: ask, and apply the
        answer when it arrives. Best-effort, like the re-sync of a waiting
        flush."""
        try:
            future = self._client._get_agent_variables_nowait(
                self._client._next_id(), self._agent_id, names)
        except TryllError:
            return

        def _apply(done: Future) -> None:
            if done.exception() is None:
                self._apply_remote(done.result().get('variables', []))

        future.add_done_callback(_apply)

    def _apply_remote(self, remote: list[dict]) -> None:
        """Take the server's values into the mirror, but not over a newer
        local write (staged, in flight, or sent and not answered yet)."""
        for entry in remote:
            name = entry['name']
            if name in self._pending or name in self._in_flight or name in self._unanswered:
                continue
            value = entry['value']
            if self._declared.get(name) == VARIABLE_VALUE_STRING_SET:
                value = _normalize_set(value)
            self._values[name] = value

    # ── internals ────────────────────────────────────────────────────────────

    @staticmethod
    def _copy(value: Any) -> Any:
        """Return a defensive copy of a set value (lists are mutable) so callers
        cannot mutate the mirror in place; scalars are returned as-is."""
        return list(value) if isinstance(value, list) else value

    def _snapshot_state(self) -> tuple:
        """Deep-ish copy of the mutable staging state, for stage_batch rollback."""
        return (
            {k: self._copy(v) for k, v in self._values.items()},
            list(self._pending_order),
            {k: {"mode": e["mode"], "adds": set(e["adds"]), "removes": set(e["removes"])}
             for k, e in self._pending.items()},
        )

    def _restore_state(self, checkpoint: tuple) -> None:
        values, order, pending = checkpoint
        self._values = {k: self._copy(v) for k, v in values.items()}
        self._pending_order = list(order)
        self._pending = {
            k: {"mode": e["mode"], "adds": set(e["adds"]), "removes": set(e["removes"])}
            for k, e in pending.items()
        }

    def _touch_pending(self, name: str) -> dict:
        entry = self._pending.get(name)
        if entry is None:
            # mode: None (pure set delta) | "assign" | "reset".
            entry = {"mode": None, "adds": set(), "removes": set()}
            self._pending[name] = entry
            self._pending_order.append(name)
        return entry

    def _build_wire_batch(self) -> list[tuple[str, int, Optional[int], Any]]:
        """Coalesce staged writes into a minimal wire batch (see class doc)."""
        wire: list[tuple[str, int, Optional[int], Any]] = []
        for name in self._pending_order:
            entry = self._pending.get(name)
            if entry is None:
                continue
            mode = entry["mode"]
            if mode == "reset":
                # Preserve the explicit Reset — smaller wire than assigning the
                # initial (esp. a large set) and clearer intent.
                wire.append((name, VARIABLE_OP_RESET, None, None))
                continue
            if mode == "assign":
                # Whole-value replacement: emit the final mirror value.
                wire.append((name, VARIABLE_OP_ASSIGN, self._declared[name], self._values[name]))
                continue
            # Pure set delta — emit incremental ops, unless a whole-set assign
            # would encode smaller (fewer elements): §6.3 "smaller encoding".
            adds = sorted(entry["adds"])
            removes = sorted(entry["removes"])
            current = self._values.get(name) or []
            if len(adds) + len(removes) <= len(current):
                for el in adds:
                    wire.append((name, VARIABLE_OP_ADD_TO_SET, VARIABLE_VALUE_STRING, el))
                for el in removes:
                    wire.append((name, VARIABLE_OP_REMOVE_FROM_SET, VARIABLE_VALUE_STRING, el))
            else:
                wire.append((name, VARIABLE_OP_ASSIGN, VARIABLE_VALUE_STRING_SET, list(current)))
        return wire

    def _require_declared(self, name: str) -> int:
        value_type = self._declared.get(name)
        if value_type is None:
            raise TryllError(f"unknown agent variable '{name}'", 3013)
        return value_type
