"""Public dialog snapshot DTO plus canonical TDLG binary helpers.

The outer save container is owned by the game. Tryll only defines this
structure and the FlatBuffers encoding (file identifier ``TDLG``).
"""

from __future__ import annotations

import math
import struct
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Optional, Union

import flatbuffers

FORMAT_VERSION = 1
FILE_IDENTIFIER = b'TDLG'


class DialogCompatibility(IntEnum):
    """How strictly a dialog import checks the snapshot against the agent.

    Mirrors ``DialogCompatibility`` in ``messages.fbs``. Passed to
    ``AgentProxy.import_dialog`` and ``AgentProxy.load_dialog``.
    """

    #: The snapshot's graph signature must match the agent's graph, and an
    #: invalid projection window fails the whole import.
    Strict = 0
    #: A signature mismatch and unknown or oversized projection windows become
    #: warnings; the state that matches is still restored.
    AllowGraphMismatch = 1


# Older names for the two DialogCompatibility values.
COMPAT_STRICT = DialogCompatibility.Strict
COMPAT_ALLOW_GRAPH_MISMATCH = DialogCompatibility.AllowGraphMismatch

COMPONENT_SLOT = 1
COMPONENT_KNOWLEDGE = 2
COMPONENT_INTENTION = 3
COMPONENT_TOOL_CALL = 4
COMPONENT_TOOL_RESULT = 5
COMPONENT_SUMMARY = 6


@dataclass
class DialogProjectionWindow:
    """Where the token-budget window of one LLM node starts, saved so a restored
    dialog is trimmed the same way.
    """

    node_name: str
    window_start: int = 0


@dataclass
class DialogSlot:
    """One slot value written during an interaction (the user message, an
    instruction, or a node's output).
    """

    name: str = ''
    text: str = ''
    kind: int = 2
    history_role: int = 0
    producer: str = ''


@dataclass
class DialogKnowledgeChunk:
    """One retrieved record inside a :class:`DialogKnowledge` component."""

    id: str = ''
    text: str = ''
    distance: float = 0.0
    bm25_score: Optional[float] = None
    rank_dense: Optional[int] = None
    rank_sparse: Optional[int] = None


@dataclass
class DialogKnowledge:
    """The records a Retrieve node attached to an interaction."""

    source: str = ''
    chunks: list[DialogKnowledgeChunk] = field(default_factory=list)


@dataclass
class DialogIntention:
    """The intent a ClassifyIntent node attached to an interaction."""

    intent: str = ''


@dataclass
class DialogToolCall:
    """One tool call a ToolCall node made during an interaction."""

    tool_name: str = ''
    arguments: list[tuple[str, str]] = field(default_factory=list)
    arguments_json: str = ''
    dispatched: bool = False
    id: str = ''
    disposition: int = 1
    model_id: str = ''
    exchange_id: int = 0


@dataclass
class DialogToolResult:
    """The result the client returned for one tool call."""

    call_id: str = ''
    tool_name: str = ''
    text: str = ''
    exchange_id: int = 0


@dataclass
class DialogSummary:
    """Rolling conversation summary written by a Summarize node.

    ``covered_through`` is the index of the last interaction folded into
    ``text``, inclusive. The server rejects an import whose value is at or past
    the snapshot's interaction count.
    """

    text: str = ''
    covered_through: int = 0
    producer: str = ''


DialogComponent = Union[
    DialogSlot, DialogKnowledge, DialogIntention, DialogToolCall, DialogToolResult,
    DialogSummary,
]


@dataclass
class DialogInteractionSnapshot:
    """One interaction of a dialog: its components in the order they were added.

    ``interrupted`` is true for an interaction that was cancelled and kept.
    """

    interrupted: bool = False
    components: list[DialogComponent] = field(default_factory=list)


@dataclass
class DialogSnapshot:
    """An agent's completed dialog, as returned by ``AgentProxy.export_dialog``.

    Pass it back to ``AgentProxy.import_dialog``, or turn it into bytes with
    :func:`encode_flatbuffer` and back with :func:`decode_flatbuffer` to keep
    it in your own save file. ``save_id`` is your own stamp; the server sets
    ``saved_at_ms``.
    """

    format_version: int = FORMAT_VERSION
    graph_signature: str = ''
    interactions: list[DialogInteractionSnapshot] = field(default_factory=list)
    next_tool_call_seq: int = 0
    next_exchange_id: int = 1
    projection_windows: list[DialogProjectionWindow] = field(default_factory=list)
    save_id: str = ''
    saved_at_ms: int = 0


@dataclass
class DialogImportResult:
    """What ``AgentProxy.import_dialog`` restored: the interaction count, and the
    warnings of an ``AllowGraphMismatch`` import.
    """

    interaction_count: int = 0
    warnings: list[str] = field(default_factory=list)


@dataclass
class DialogFileSaveResult:
    """What ``AgentProxy.save_dialog`` wrote: the server's save time in Unix
    milliseconds.
    """

    saved_at_ms: int = 0


@dataclass
class DialogFileLoadResult:
    """What ``AgentProxy.load_dialog`` restored: the interaction count, and the
    warnings of an ``AllowGraphMismatch`` load.
    """

    interaction_count: int = 0
    warnings: list[str] = field(default_factory=list)


def _create_string(builder: flatbuffers.Builder, value: str) -> int:
    return builder.CreateString(value) if value else 0


def _encode_slot(builder: flatbuffers.Builder, slot: DialogSlot) -> int:
    name = _create_string(builder, slot.name)
    text = _create_string(builder, slot.text)
    producer = _create_string(builder, slot.producer)
    builder.StartObject(5)
    if name:
        builder.PrependUOffsetTRelativeSlot(0, name, 0)
    if text:
        builder.PrependUOffsetTRelativeSlot(1, text, 0)
    builder.PrependUint8Slot(2, slot.kind, 0)
    builder.PrependUint8Slot(3, slot.history_role, 0)
    if producer:
        builder.PrependUOffsetTRelativeSlot(4, producer, 0)
    return builder.EndObject()


def _encode_chunk(builder: flatbuffers.Builder, chunk: DialogKnowledgeChunk) -> int:
    id_off = _create_string(builder, chunk.id)
    text_off = _create_string(builder, chunk.text)
    builder.StartObject(7)
    if id_off:
        builder.PrependUOffsetTRelativeSlot(0, id_off, 0)
    if text_off:
        builder.PrependUOffsetTRelativeSlot(1, text_off, 0)
    if math.isnan(chunk.distance):
        builder.PrependBoolSlot(3, True, False)
    else:
        builder.PrependFloat32Slot(2, chunk.distance, 0.0)
    if chunk.bm25_score is not None:
        builder.PrependFloat32Slot(4, chunk.bm25_score, 0.0)
    if chunk.rank_dense is not None:
        builder.PrependUint32Slot(5, chunk.rank_dense, 0)
    if chunk.rank_sparse is not None:
        builder.PrependUint32Slot(6, chunk.rank_sparse, 0)
    return builder.EndObject()


def _encode_knowledge(builder: flatbuffers.Builder, knowledge: DialogKnowledge) -> int:
    chunk_offs = [_encode_chunk(builder, chunk) for chunk in knowledge.chunks]
    builder.StartVector(4, len(chunk_offs), 4)
    for off in reversed(chunk_offs):
        builder.PrependUOffsetTRelative(off)
    chunks_vec = builder.EndVector()
    source = _create_string(builder, knowledge.source)
    builder.StartObject(2)
    if source:
        builder.PrependUOffsetTRelativeSlot(0, source, 0)
    builder.PrependUOffsetTRelativeSlot(1, chunks_vec, 0)
    return builder.EndObject()


def _encode_intention(builder: flatbuffers.Builder, intention: DialogIntention) -> int:
    intent = _create_string(builder, intention.intent)
    builder.StartObject(1)
    if intent:
        builder.PrependUOffsetTRelativeSlot(0, intent, 0)
    return builder.EndObject()


def _encode_tool_call(builder: flatbuffers.Builder, call: DialogToolCall) -> int:
    arguments = sorted(call.arguments, key=lambda item: item[0])
    pair_offs: list[int] = []
    for key, value in arguments:
        key_off = builder.CreateString(key)
        value_off = _create_string(builder, value)
        builder.StartObject(2)
        builder.PrependUOffsetTRelativeSlot(0, key_off, 0)
        if value_off:
            builder.PrependUOffsetTRelativeSlot(1, value_off, 0)
        pair_offs.append(builder.EndObject())
    builder.StartVector(4, len(pair_offs), 4)
    for off in reversed(pair_offs):
        builder.PrependUOffsetTRelative(off)
    args_vec = builder.EndVector()
    tool_name = _create_string(builder, call.tool_name)
    arguments_json = _create_string(builder, call.arguments_json)
    call_id = _create_string(builder, call.id)
    model_id = _create_string(builder, call.model_id)
    builder.StartObject(8)
    if tool_name:
        builder.PrependUOffsetTRelativeSlot(0, tool_name, 0)
    builder.PrependUOffsetTRelativeSlot(1, args_vec, 0)
    if arguments_json:
        builder.PrependUOffsetTRelativeSlot(2, arguments_json, 0)
    builder.PrependBoolSlot(3, call.dispatched, False)
    if call_id:
        builder.PrependUOffsetTRelativeSlot(4, call_id, 0)
    builder.PrependUint8Slot(5, call.disposition, 0)
    if model_id:
        builder.PrependUOffsetTRelativeSlot(6, model_id, 0)
    builder.PrependUint64Slot(7, call.exchange_id, 0)
    return builder.EndObject()


def _encode_tool_result(builder: flatbuffers.Builder, result: DialogToolResult) -> int:
    call_id = _create_string(builder, result.call_id)
    tool_name = _create_string(builder, result.tool_name)
    text = _create_string(builder, result.text)
    builder.StartObject(4)
    if call_id:
        builder.PrependUOffsetTRelativeSlot(0, call_id, 0)
    if tool_name:
        builder.PrependUOffsetTRelativeSlot(1, tool_name, 0)
    if text:
        builder.PrependUOffsetTRelativeSlot(2, text, 0)
    builder.PrependUint64Slot(3, result.exchange_id, 0)
    return builder.EndObject()


def _encode_summary(builder: flatbuffers.Builder, summary: 'DialogSummary') -> int:
    text = _create_string(builder, summary.text)
    producer = _create_string(builder, summary.producer)
    builder.StartObject(3)
    if text:
        builder.PrependUOffsetTRelativeSlot(0, text, 0)
    builder.PrependUint32Slot(1, summary.covered_through, 0)
    if producer:
        builder.PrependUOffsetTRelativeSlot(2, producer, 0)
    return builder.EndObject()


def _encode_component(builder: flatbuffers.Builder, component: DialogComponent) -> tuple[int, int]:
    if isinstance(component, DialogSlot):
        return COMPONENT_SLOT, _encode_slot(builder, component)
    if isinstance(component, DialogKnowledge):
        return COMPONENT_KNOWLEDGE, _encode_knowledge(builder, component)
    if isinstance(component, DialogIntention):
        return COMPONENT_INTENTION, _encode_intention(builder, component)
    if isinstance(component, DialogToolCall):
        return COMPONENT_TOOL_CALL, _encode_tool_call(builder, component)
    if isinstance(component, DialogToolResult):
        return COMPONENT_TOOL_RESULT, _encode_tool_result(builder, component)
    if isinstance(component, DialogSummary):
        return COMPONENT_SUMMARY, _encode_summary(builder, component)
    raise TypeError(f'Unsupported dialog component type: {type(component)!r}')


def _encode_component_entry(builder: flatbuffers.Builder, component: DialogComponent) -> int:
    kind, offset = _encode_component(builder, component)
    builder.StartObject(2)
    builder.PrependUint8Slot(0, kind, 0)
    builder.PrependUOffsetTRelativeSlot(1, offset, 0)
    return builder.EndObject()


def _encode_interaction(builder: flatbuffers.Builder, interaction: DialogInteractionSnapshot) -> int:
    entries = [_encode_component_entry(builder, component) for component in interaction.components]
    builder.StartVector(4, len(entries), 4)
    for offset in reversed(entries):
        builder.PrependUOffsetTRelative(offset)
    entries_vec = builder.EndVector()
    builder.StartObject(2)
    builder.PrependBoolSlot(0, interaction.interrupted, False)
    builder.PrependUOffsetTRelativeSlot(1, entries_vec, 0)
    return builder.EndObject()


def encode_persisted_dialog_snapshot(
    builder: flatbuffers.Builder, snapshot: DialogSnapshot,
) -> int:
    """Encode as a nested table offset (no file identifier)."""
    interaction_offs = [
        _encode_interaction(builder, item) for item in snapshot.interactions
    ]
    builder.StartVector(4, len(interaction_offs), 4)
    for offset in reversed(interaction_offs):
        builder.PrependUOffsetTRelative(offset)
    interactions_vec = builder.EndVector()

    window_offs: list[int] = []
    for window in snapshot.projection_windows:
        name = builder.CreateString(window.node_name)
        builder.StartObject(2)
        builder.PrependUOffsetTRelativeSlot(0, name, 0)
        builder.PrependUint32Slot(1, window.window_start, 0)
        window_offs.append(builder.EndObject())
    builder.StartVector(4, len(window_offs), 4)
    for offset in reversed(window_offs):
        builder.PrependUOffsetTRelative(offset)
    windows_vec = builder.EndVector()

    signature = _create_string(builder, snapshot.graph_signature)
    save_id = _create_string(builder, snapshot.save_id)
    builder.StartObject(8)
    builder.PrependUint32Slot(0, snapshot.format_version, FORMAT_VERSION)
    if signature:
        builder.PrependUOffsetTRelativeSlot(1, signature, 0)
    builder.PrependUOffsetTRelativeSlot(2, interactions_vec, 0)
    builder.PrependUint64Slot(3, snapshot.next_tool_call_seq, 0)
    # The wire schema defaults this field to 0 even though 0 is reserved.
    # Always write it: otherwise valid 1 was omitted by the old hand encoder
    # and generated readers decoded it as the invalid reserved value 0.
    force_defaults = builder.forceDefaults
    builder.ForceDefaults(True)
    builder.PrependUint64Slot(4, snapshot.next_exchange_id, 0)
    builder.ForceDefaults(force_defaults)
    builder.PrependUOffsetTRelativeSlot(5, windows_vec, 0)
    if save_id:
        builder.PrependUOffsetTRelativeSlot(6, save_id, 0)
    builder.PrependUint64Slot(7, snapshot.saved_at_ms, 0)
    return builder.EndObject()


def encode_flatbuffer(snapshot: DialogSnapshot) -> bytes:
    builder = flatbuffers.Builder(1024)
    offset = encode_persisted_dialog_snapshot(builder, snapshot)
    builder.Finish(offset, FILE_IDENTIFIER)
    return bytes(builder.Output())


def _field_pos(buf: bytearray, tab_pos: int, field_idx: int) -> int:
    soffset = struct.unpack_from('<i', buf, tab_pos)[0]
    vtable_pos = tab_pos - soffset
    vtable_size = struct.unpack_from('<H', buf, vtable_pos)[0]
    entry_pos = vtable_pos + 4 + field_idx * 2
    if entry_pos + 2 > vtable_pos + vtable_size:
        return 0
    field_rel = struct.unpack_from('<H', buf, entry_pos)[0]
    return (tab_pos + field_rel) if field_rel else 0


def _u8(buf: bytearray, tab_pos: int, field_idx: int) -> int:
    pos = _field_pos(buf, tab_pos, field_idx)
    return struct.unpack_from('<B', buf, pos)[0] if pos else 0


def _u32(buf: bytearray, tab_pos: int, field_idx: int) -> int:
    pos = _field_pos(buf, tab_pos, field_idx)
    return struct.unpack_from('<I', buf, pos)[0] if pos else 0


def _u64(buf: bytearray, tab_pos: int, field_idx: int) -> int:
    pos = _field_pos(buf, tab_pos, field_idx)
    return struct.unpack_from('<Q', buf, pos)[0] if pos else 0


def _bool(buf: bytearray, tab_pos: int, field_idx: int) -> bool:
    pos = _field_pos(buf, tab_pos, field_idx)
    return bool(struct.unpack_from('<B', buf, pos)[0]) if pos else False


def _f32(buf: bytearray, tab_pos: int, field_idx: int) -> float:
    pos = _field_pos(buf, tab_pos, field_idx)
    return struct.unpack_from('<f', buf, pos)[0] if pos else 0.0


def _has(buf: bytearray, tab_pos: int, field_idx: int) -> bool:
    return _field_pos(buf, tab_pos, field_idx) != 0


def _string(buf: bytearray, tab_pos: int, field_idx: int) -> str:
    pos = _field_pos(buf, tab_pos, field_idx)
    if not pos:
        return ''
    str_pos = pos + struct.unpack_from('<I', buf, pos)[0]
    length = struct.unpack_from('<I', buf, str_pos)[0]
    start = str_pos + 4
    return bytes(buf[start:start + length]).decode('utf-8')


def _table(buf: bytearray, tab_pos: int, field_idx: int) -> int:
    pos = _field_pos(buf, tab_pos, field_idx)
    if not pos:
        return 0
    return pos + struct.unpack_from('<I', buf, pos)[0]


def _vector_of_tables(
    buf: bytearray, tab_pos: int, field_idx: int, *, allow_null: bool = True,
) -> list[int]:
    pos = _field_pos(buf, tab_pos, field_idx)
    if not pos:
        return []
    vec_pos = pos + struct.unpack_from('<I', buf, pos)[0]
    count = struct.unpack_from('<I', buf, vec_pos)[0]
    result: list[int] = []
    for i in range(count):
        elem_pos = vec_pos + 4 + i * 4
        rel = struct.unpack_from('<I', buf, elem_pos)[0]
        if rel == 0:
            if not allow_null:
                raise ValueError('Null table in vector')
            result.append(0)
            continue
        result.append(elem_pos + rel)
    return result




def _decode_chunk(buf: bytearray, pos: int) -> DialogKnowledgeChunk:
    distance = (
        float('nan') if _bool(buf, pos, 3) else _f32(buf, pos, 2)
    )
    return DialogKnowledgeChunk(
        id=_string(buf, pos, 0),
        text=_string(buf, pos, 1),
        distance=distance,
        bm25_score=_f32(buf, pos, 4) if _has(buf, pos, 4) else None,
        rank_dense=_u32(buf, pos, 5) if _has(buf, pos, 5) else None,
        rank_sparse=_u32(buf, pos, 6) if _has(buf, pos, 6) else None,
    )


def _decode_component(buf: bytearray, kind: int, pos: int) -> DialogComponent:
    if kind == COMPONENT_SLOT:
        return DialogSlot(
            name=_string(buf, pos, 0),
            text=_string(buf, pos, 1),
            kind=_u8(buf, pos, 2),
            history_role=_u8(buf, pos, 3),
            producer=_string(buf, pos, 4),
        )
    if kind == COMPONENT_KNOWLEDGE:
        return DialogKnowledge(
            source=_string(buf, pos, 0),
            chunks=[_decode_chunk(buf, chunk) for chunk in _vector_of_tables(buf, pos, 1)],
        )
    if kind == COMPONENT_INTENTION:
        return DialogIntention(intent=_string(buf, pos, 0))
    if kind == COMPONENT_TOOL_CALL:
        arguments: list[tuple[str, str]] = []
        for pair_pos in _vector_of_tables(buf, pos, 1):
            arguments.append((_string(buf, pair_pos, 0), _string(buf, pair_pos, 1)))
        return DialogToolCall(
            tool_name=_string(buf, pos, 0),
            arguments=arguments,
            arguments_json=_string(buf, pos, 2),
            dispatched=_bool(buf, pos, 3),
            id=_string(buf, pos, 4),
            disposition=_u8(buf, pos, 5),
            model_id=_string(buf, pos, 6),
            exchange_id=_u64(buf, pos, 7),
        )
    if kind == COMPONENT_TOOL_RESULT:
        return DialogToolResult(
            call_id=_string(buf, pos, 0),
            tool_name=_string(buf, pos, 1),
            text=_string(buf, pos, 2),
            exchange_id=_u64(buf, pos, 3),
        )
    if kind == COMPONENT_SUMMARY:
        return DialogSummary(
            text=_string(buf, pos, 0),
            covered_through=_u32(buf, pos, 1),
            producer=_string(buf, pos, 2),
        )
    raise ValueError(f'Unknown PersistedComponent union arm: {kind}')


def _validate_tool_pairing(interaction: DialogInteractionSnapshot) -> None:
    call_ids: set[str] = set()
    call_exchange: dict[str, int] = {}
    for component in interaction.components:
        if isinstance(component, DialogToolCall):
            if component.id:
                call_ids.add(component.id)
                call_exchange[component.id] = component.exchange_id
            continue
        if isinstance(component, DialogToolResult) and component.call_id:
            if component.call_id not in call_ids:
                raise ValueError(
                    'Tool result call_id has no matching tool call in the same interaction'
                )
            expected = call_exchange.get(component.call_id, 0)
            if expected != 0 and component.exchange_id != 0 and expected != component.exchange_id:
                raise ValueError('Tool result exchange_id does not match its tool call')


def _validate_snapshot(snapshot: DialogSnapshot) -> None:
    if snapshot.format_version == 0:
        raise ValueError('format_version must not be 0')
    if snapshot.format_version > FORMAT_VERSION:
        raise ValueError('Unsupported dialog snapshot format_version')
    if snapshot.next_exchange_id == 0:
        raise ValueError('next_exchange_id 0 is reserved')
    for interaction in snapshot.interactions:
        _validate_tool_pairing(interaction)
    for window in snapshot.projection_windows:
        if not window.node_name:
            raise ValueError('Projection window missing node_name')


def decode_persisted_dialog_snapshot(buf: bytearray, pos: int) -> DialogSnapshot:
    if pos == 0:
        return DialogSnapshot()
    snapshot = DialogSnapshot(
        format_version=_u32(buf, pos, 0) if _has(buf, pos, 0) else FORMAT_VERSION,
        graph_signature=_string(buf, pos, 1),
        next_tool_call_seq=_u64(buf, pos, 3),
        next_exchange_id=_u64(buf, pos, 4) if _has(buf, pos, 4) else 1,
    )
    for interaction_pos in _vector_of_tables(buf, pos, 2, allow_null=False):
        components: list[DialogComponent] = []
        for entry_pos in _vector_of_tables(buf, interaction_pos, 1, allow_null=False):
            kind = _u8(buf, entry_pos, 0)
            value_pos = _table(buf, entry_pos, 1)
            if not value_pos:
                raise ValueError('Null PersistedComponent')
            components.append(_decode_component(buf, kind, value_pos))
        snapshot.interactions.append(DialogInteractionSnapshot(
            interrupted=_bool(buf, interaction_pos, 0),
            components=components,
        ))
    for window_pos in _vector_of_tables(buf, pos, 5, allow_null=False):
        snapshot.projection_windows.append(DialogProjectionWindow(
            node_name=_string(buf, window_pos, 0),
            window_start=_u32(buf, window_pos, 1),
        ))
    snapshot.save_id = _string(buf, pos, 6)
    snapshot.saved_at_ms = _u64(buf, pos, 7)
    _validate_snapshot(snapshot)
    return snapshot


def decode_flatbuffer(data: bytes | bytearray) -> DialogSnapshot:
    buf = bytearray(data)
    if len(buf) < 8 or bytes(buf[4:8]) != FILE_IDENTIFIER:
        raise ValueError('Dialog snapshot file identifier is not TDLG')
    root = struct.unpack_from('<I', buf, 0)[0]
    if root < 8 or root >= len(buf):
        raise ValueError('Dialog snapshot failed FlatBuffers verification')
    try:
        return decode_persisted_dialog_snapshot(buf, root)
    except (struct.error, IndexError, UnicodeDecodeError) as exc:
        raise ValueError('Dialog snapshot failed FlatBuffers verification') from exc
