"""Session-scoped mutable knowledge-base handle (experimental)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Optional

from tryll_client.errors import TryllError
from tryll_client.mkb_snapshot import (
    MutableKbCompatibility,
    MutableKbImportResult,
    # One record class for the whole client: get() and list() return the same
    # type a snapshot holds.
    MutableKbRecord,
    MutableKbSnapshot,
)

if TYPE_CHECKING:
    from tryll_client.client import TryllClient


def _reply_get(body, name: str, default=None):
    if body is None:
        return default
    if isinstance(body, dict):
        return body.get(name, default)
    return getattr(body, name, default)


@dataclass
class MutableKbUpsert:
    """One record to insert or replace with :meth:`MutableKb.write`.

    An empty ``id`` lets the server generate one.
    """

    id: str = ''
    text: str = ''


@dataclass
class MutableKbWriteResult:
    """The outcome of one record of a :meth:`MutableKb.write` call.

    ``accepted`` is false when the server refused the record; ``error`` then
    says why. ``inserted`` is true for a new record and false for a replaced one.
    """

    id: str = ''
    inserted: bool = False
    accepted: bool = False
    error: str = ''


@dataclass
class MutableKbHit:
    """One search result of :meth:`MutableKb.query`, best first."""

    id: str = ''
    text: str = ''
    distance: float = 0.0


@dataclass
class MutableKbListPage:
    """One page of records from :meth:`MutableKb.list`.

    While ``has_more`` is true, pass ``next_offset`` as the next ``offset``.
    """

    records: list[MutableKbRecord] = field(default_factory=list)
    next_offset: int = 0
    has_more: bool = False


@dataclass
class MutableKbStats:
    """Record and size counts of one mutable knowledge base (:meth:`MutableKb.stats`).

    ``tombstoned_count`` counts deleted record slots the server still holds.
    ``materialized`` is false while records loaded with ``Lazy`` embed timing
    have no vectors yet.
    """

    live_count: int = 0
    tombstoned_count: int = 0
    slot_count: int = 0
    write_generation: int = 0
    bytes_estimate: int = 0
    materialized: bool = False


@dataclass
class MutableKbInfo:
    """Summary of one mutable knowledge base of the session."""

    name: str = ''
    schema: str = ''
    live_count: int = 0
    write_generation: int = 0
    materialized: bool = False
    bytes_estimate: int = 0


class MutableKb:
    """Experimental handle for one named mutable knowledge base."""

    def __init__(self, client: 'TryllClient', name: str, schema: str) -> None:
        self._client = client
        self.name = name
        self.schema = schema

    def write(
        self,
        records: list[MutableKbUpsert] | list[dict],
        timeout: float = 30.0,
    ) -> list[MutableKbWriteResult]:
        payload = []
        for rec in records:
            if isinstance(rec, MutableKbUpsert):
                payload.append({'id': rec.id, 'text': rec.text})
            else:
                payload.append({'id': rec.get('id', ''), 'text': rec.get('text', '')})
        body = self._client._mutable_kb_write(
            self.name, self.schema, payload, timeout)
        return [
            MutableKbWriteResult(
                id=_reply_get(row, 'id', '') or '',
                inserted=bool(_reply_get(row, 'inserted', False)),
                accepted=bool(_reply_get(row, 'accepted', False)),
                error=_reply_get(row, 'error', '') or '',
            )
            for row in (_reply_get(body, 'results') or [])
        ]

    def delete(self, ids: list[str], timeout: float = 10.0) -> int:
        body = self._client._mutable_kb_delete(self.name, ids, timeout)
        return int(_reply_get(body, 'deleted_count', 0) or 0)

    def clear(self, timeout: float = 10.0) -> int:
        body = self._client._mutable_kb_clear(self.name, timeout)
        return int(_reply_get(body, 'cleared_count', 0) or 0)

    def query(
        self,
        query_text: str,
        top_k: int = 4,
        retrieval_mode: int = 0,
        timeout: float = 30.0,
    ) -> list[MutableKbHit]:
        body = self._client._mutable_kb_query(
            self.name, query_text, top_k, retrieval_mode, timeout)
        return [
            MutableKbHit(
                id=_reply_get(row, 'id', '') or '',
                text=_reply_get(row, 'text', '') or '',
                distance=float(_reply_get(row, 'distance', 0.0) or 0.0),
            )
            for row in (_reply_get(body, 'hits') or [])
        ]

    def get(self, record_id: str, timeout: float = 10.0) -> Optional[MutableKbRecord]:
        body = self._client._mutable_kb_get(self.name, record_id, timeout)
        if not _reply_get(body, 'found'):
            return None
        return MutableKbRecord(
            id=_reply_get(body, 'id', '') or '',
            text=_reply_get(body, 'text', '') or '',
            created_at_ms=int(_reply_get(body, 'created_at_ms', 0) or 0),
            updated_at_ms=int(_reply_get(body, 'updated_at_ms', 0) or 0),
        )

    def list(self, offset: int = 0, limit: int = 50, timeout: float = 10.0) -> MutableKbListPage:
        body = self._client._mutable_kb_list(self.name, offset, limit, timeout)
        return MutableKbListPage(
            records=[
                MutableKbRecord(
                    id=_reply_get(row, 'id', '') or '',
                    text=_reply_get(row, 'text', '') or '',
                    created_at_ms=int(_reply_get(row, 'created_at_ms', 0) or 0),
                    updated_at_ms=int(_reply_get(row, 'updated_at_ms', 0) or 0),
                )
                for row in (_reply_get(body, 'records') or [])
            ],
            next_offset=int(_reply_get(body, 'next_offset', 0) or 0),
            has_more=bool(_reply_get(body, 'has_more', False)),
        )

    def stats(self, timeout: float = 10.0) -> MutableKbStats:
        body = self._client._mutable_kb_stats(self.name, timeout)
        return MutableKbStats(
            live_count=int(_reply_get(body, 'live_count', 0) or 0),
            tombstoned_count=int(_reply_get(body, 'tombstoned_count', 0) or 0),
            slot_count=int(_reply_get(body, 'slot_count', 0) or 0),
            write_generation=int(_reply_get(body, 'write_generation', 0) or 0),
            bytes_estimate=int(_reply_get(body, 'bytes_estimate', 0) or 0),
            materialized=bool(_reply_get(body, 'materialized', False)),
        )

    def export(self, timeout: float = 30.0) -> MutableKbSnapshot:
        body = self._client._export_mutable_kb(self.name, timeout)
        snapshot = _reply_get(body, 'snapshot')
        if isinstance(snapshot, MutableKbSnapshot):
            return snapshot
        raise TryllError('ExportMutableKbResponse missing snapshot', 8105)

    def import_snapshot(
        self,
        snapshot: MutableKbSnapshot,
        compatibility: MutableKbCompatibility | int = MutableKbCompatibility.Strict,
        timeout: float = 60.0,
    ) -> MutableKbImportResult:
        if snapshot.name != self.name:
            raise TryllError(
                f"snapshot.name must match store name '{self.name}'", 8105)
        body = self._client._import_mutable_kb(snapshot, int(compatibility), timeout)
        warnings = _reply_get(body, 'warnings') or []
        if isinstance(warnings, tuple):
            warnings = list(warnings)
        return MutableKbImportResult(
            name=_reply_get(body, 'name', self.name) or self.name,
            warnings=list(warnings),
        )
