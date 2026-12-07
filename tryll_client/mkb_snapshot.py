"""Public mutable-KB snapshot DTOs plus canonical TMKB binary helpers."""

from __future__ import annotations

import struct
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Optional

import flatbuffers

FORMAT_VERSION = 1
FILE_IDENTIFIER = b'TMKB'


class MutableKbCompatibility(IntEnum):
    """How strictly a mutable-KB import checks the snapshot. Mirrors
    ``MutableKbCompatibility`` in ``messages.fbs``.

    ``AllowSchemaDrift`` reports a schema difference as a warning instead of
    failing the import.
    """

    Strict = 0
    AllowSchemaDrift = 1


class MutableKbEmbedTiming(IntEnum):
    """When ``TryllClient.load_game_memory`` builds the embedding vectors.

    ``Now`` builds them during the load, ``Lazy`` on the first use of each
    store. ``Unspecified`` is rejected (8107).
    """

    Unspecified = 0
    Now = 1
    Lazy = 2


@dataclass
class MutableKbRecord:
    """One record of a mutable knowledge base: its id, text and timestamps in
    Unix milliseconds.
    """

    id: str = ''
    text: str = ''
    created_at_ms: int = 0
    updated_at_ms: int = 0


@dataclass
class MutableKbSnapshot:
    """All records of one mutable knowledge base, as returned by
    ``MutableKb.export`` and accepted by ``MutableKb.import_snapshot``.
    """

    name: str = ''
    schema_name: str = ''
    schema_fingerprint: str = ''
    embedding_model: str = ''
    write_generation: int = 0
    next_generated_id: int = 1
    records: list[MutableKbRecord] = field(default_factory=list)


@dataclass
class GameMemorySnapshot:
    """The content of a game-memory file: every mutable knowledge base of a
    session. See :func:`encode_game_memory` and :func:`decode_game_memory`.
    """

    format_version: int = FORMAT_VERSION
    saved_at_ms: int = 0
    save_id: str = ''
    stores: list[MutableKbSnapshot] = field(default_factory=list)


@dataclass
class MutableKbImportResult:
    """What ``MutableKb.import_snapshot`` restored: the store name, and the
    warnings of an ``AllowSchemaDrift`` import.
    """

    name: str = ''
    warnings: list[str] = field(default_factory=list)


@dataclass
class GameMemorySaveResult:
    """What ``TryllClient.save_game_memory`` wrote: the server's save time in
    Unix milliseconds and the number of stores.
    """

    saved_at_ms: int = 0
    store_count: int = 0


@dataclass
class GameMemoryLoadResult:
    """What ``TryllClient.load_game_memory`` restored: the number of stores, and
    the warnings of an ``AllowSchemaDrift`` load.
    """

    store_count: int = 0
    warnings: list[str] = field(default_factory=list)


def _create_string(builder: flatbuffers.Builder, value: str) -> int:
    return builder.CreateString(value) if value else 0


def _field_pos(buf: bytearray | bytes, tab_pos: int, field_idx: int) -> int:
    soffset = struct.unpack_from('<i', buf, tab_pos)[0]
    vtable_pos = tab_pos - soffset
    vtable_size = struct.unpack_from('<H', buf, vtable_pos)[0]
    entry_pos = vtable_pos + 4 + field_idx * 2
    if entry_pos + 2 > vtable_pos + vtable_size:
        return 0
    field_rel = struct.unpack_from('<H', buf, entry_pos)[0]
    return (tab_pos + field_rel) if field_rel != 0 else 0


def _string(buf: bytearray | bytes, tab_pos: int, field_idx: int) -> str:
    pos = _field_pos(buf, tab_pos, field_idx)
    if not pos:
        return ''
    off = struct.unpack_from('<I', buf, pos)[0]
    if off == 0:
        return ''
    str_pos = pos + off
    n = struct.unpack_from('<I', buf, str_pos)[0]
    return bytes(buf[str_pos + 4:str_pos + 4 + n]).decode()


def _u64(buf: bytearray | bytes, tab_pos: int, field_idx: int, default: int = 0) -> int:
    pos = _field_pos(buf, tab_pos, field_idx)
    return struct.unpack_from('<Q', buf, pos)[0] if pos else default


def _u32(buf: bytearray | bytes, tab_pos: int, field_idx: int, default: int = 0) -> int:
    pos = _field_pos(buf, tab_pos, field_idx)
    return struct.unpack_from('<I', buf, pos)[0] if pos else default


def _vector_of_tables(buf: bytearray | bytes, tab_pos: int, field_idx: int) -> list[int]:
    pos = _field_pos(buf, tab_pos, field_idx)
    if not pos:
        return []
    off = struct.unpack_from('<I', buf, pos)[0]
    if off == 0:
        return []
    vec_pos = pos + off
    count = struct.unpack_from('<I', buf, vec_pos)[0]
    start = vec_pos + 4
    out: list[int] = []
    for i in range(count):
        elem_off = struct.unpack_from('<I', buf, start + i * 4)[0]
        if elem_off:
            out.append(start + i * 4 + elem_off)
    return out


def encode_persisted_mutable_kb(builder: flatbuffers.Builder, snapshot: MutableKbSnapshot) -> int:
    if not snapshot.name:
        raise ValueError('MutableKbSnapshot.name is required')
    if not snapshot.schema_name:
        raise ValueError('MutableKbSnapshot.schema_name is required')
    rec_offs: list[int] = []
    for rec in snapshot.records:
        if not rec.id:
            raise ValueError('PersistedKbRecord.id is required')
        id_off = builder.CreateString(rec.id)
        text_off = _create_string(builder, rec.text)
        builder.StartObject(4)
        builder.PrependUOffsetTRelativeSlot(0, id_off, 0)
        if text_off:
            builder.PrependUOffsetTRelativeSlot(1, text_off, 0)
        builder.PrependUint64Slot(2, rec.created_at_ms, 0)
        builder.PrependUint64Slot(3, rec.updated_at_ms, 0)
        rec_offs.append(builder.EndObject())
    rec_vec = 0
    if rec_offs:
        builder.StartVector(4, len(rec_offs), 4)
        for off in reversed(rec_offs):
            builder.PrependUOffsetTRelative(off)
        rec_vec = builder.EndVector()
    name = builder.CreateString(snapshot.name)
    schema = builder.CreateString(snapshot.schema_name)
    fingerprint = _create_string(builder, snapshot.schema_fingerprint)
    model = _create_string(builder, snapshot.embedding_model)
    builder.StartObject(7)
    builder.PrependUOffsetTRelativeSlot(0, name, 0)
    builder.PrependUOffsetTRelativeSlot(1, schema, 0)
    if fingerprint:
        builder.PrependUOffsetTRelativeSlot(2, fingerprint, 0)
    if model:
        builder.PrependUOffsetTRelativeSlot(3, model, 0)
    builder.PrependUint64Slot(4, snapshot.write_generation, 0)
    builder.PrependUint64Slot(5, snapshot.next_generated_id, 0)
    if rec_vec:
        builder.PrependUOffsetTRelativeSlot(6, rec_vec, 0)
    return builder.EndObject()


def decode_persisted_mutable_kb(buf: bytearray | bytes, pos: int) -> MutableKbSnapshot:
    name = _string(buf, pos, 0)
    schema_name = _string(buf, pos, 1)
    if not name:
        raise ValueError('PersistedMutableKb.name is required')
    if not schema_name:
        raise ValueError('PersistedMutableKb.schema_name is required')
    records = []
    seen_ids: set[str] = set()
    for rec_pos in _vector_of_tables(buf, pos, 6):
        rec_id = _string(buf, rec_pos, 0)
        if not rec_id:
            raise ValueError('PersistedKbRecord.id is required')
        if rec_id in seen_ids:
            raise ValueError(f"duplicate record id '{rec_id}'")
        seen_ids.add(rec_id)
        records.append(MutableKbRecord(
            id=rec_id,
            text=_string(buf, rec_pos, 1),
            created_at_ms=_u64(buf, rec_pos, 2),
            updated_at_ms=_u64(buf, rec_pos, 3),
        ))
    return MutableKbSnapshot(
        name=name,
        schema_name=schema_name,
        schema_fingerprint=_string(buf, pos, 2),
        embedding_model=_string(buf, pos, 3),
        write_generation=_u64(buf, pos, 4),
        next_generated_id=_u64(buf, pos, 5, 1),
        records=records,
    )


def encode_flatbuffer(snapshot: MutableKbSnapshot) -> bytes:
    builder = flatbuffers.Builder(1024)
    root = encode_persisted_mutable_kb(builder, snapshot)
    builder.Finish(root, file_identifier=FILE_IDENTIFIER)
    return bytes(builder.Output())


def decode_flatbuffer(data: bytes | bytearray) -> MutableKbSnapshot:
    buf = bytearray(data)
    if len(buf) < 8 or bytes(buf[4:8]) != FILE_IDENTIFIER:
        raise ValueError('Buffer is not a valid TMKB store snapshot')
    root = struct.unpack_from('<I', buf, 0)[0]
    if root < 8 or root >= len(buf):
        raise ValueError('Buffer is not a valid TMKB store snapshot')
    try:
        return decode_persisted_mutable_kb(buf, root)
    except (struct.error, IndexError, UnicodeDecodeError) as exc:
        raise ValueError('Buffer is not a valid TMKB store snapshot') from exc


def encode_game_memory(snapshot: GameMemorySnapshot) -> bytes:
    if snapshot.format_version == 0:
        raise ValueError('format_version must not be 0')
    builder = flatbuffers.Builder(1024)
    store_offs = [encode_persisted_mutable_kb(builder, store) for store in snapshot.stores]
    stores_vec = 0
    if store_offs:
        builder.StartVector(4, len(store_offs), 4)
        for off in reversed(store_offs):
            builder.PrependUOffsetTRelative(off)
        stores_vec = builder.EndVector()
    save_id = _create_string(builder, snapshot.save_id)
    builder.StartObject(4)
    builder.PrependUint32Slot(0, snapshot.format_version, 1)
    builder.PrependUint64Slot(1, snapshot.saved_at_ms, 0)
    if save_id:
        builder.PrependUOffsetTRelativeSlot(2, save_id, 0)
    if stores_vec:
        builder.PrependUOffsetTRelativeSlot(3, stores_vec, 0)
    root = builder.EndObject()
    builder.Finish(root, file_identifier=FILE_IDENTIFIER)
    return bytes(builder.Output())


def decode_game_memory(data: bytes | bytearray) -> GameMemorySnapshot:
    buf = bytearray(data)
    if len(buf) < 8 or bytes(buf[4:8]) != FILE_IDENTIFIER:
        raise ValueError('Buffer is not a valid TMKB GameMemory snapshot')
    root = struct.unpack_from('<I', buf, 0)[0]
    if root <= 0 or root >= len(buf):
        raise ValueError('Buffer is not a valid TMKB GameMemory snapshot')
    try:
        format_version = _u32(buf, root, 0, 1)
        if format_version == 0:
            raise ValueError('format_version must not be 0')
        if format_version > FORMAT_VERSION:
            raise ValueError('Unsupported GameMemory format_version')
        stores = [decode_persisted_mutable_kb(buf, pos) for pos in _vector_of_tables(buf, root, 3)]
        seen_names = [store.name for store in stores]
        if len(seen_names) != len(set(seen_names)):
            raise ValueError('duplicate store name in GameMemory snapshot')
        return GameMemorySnapshot(
            format_version=format_version,
            saved_at_ms=_u64(buf, root, 1),
            save_id=_string(buf, root, 2),
            stores=stores,
        )
    except (struct.error, IndexError, UnicodeDecodeError) as exc:
        raise ValueError('Buffer is not a valid TMKB GameMemory snapshot') from exc
