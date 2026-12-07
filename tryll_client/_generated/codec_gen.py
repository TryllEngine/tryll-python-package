# AUTO-GENERATED — do not edit by hand.
# Source of truth: tryll/schema/messages.fbs  +  tools/codegen/templates/protocol_codec_py.j2
# See: docs/dev/codegen.md
"""Generated FlatBuffers encode/decode helpers for the Tryll wire protocol.

- encode_<snake_name>(...) → bytes : encode a client→server message
- _decode_<snake_name>(body_pos, buf) → DataclassInstance : decode a server→client message

Manual-codec messages (codec:"manual") are excluded; hand-written versions remain in codec.py.
"""
from __future__ import annotations

from tryll_client._generated._fingerprint import CODEGEN_FINGERPRINT as _EXPECTED_FP
if _EXPECTED_FP != "5dafbcb50908":
    raise ImportError(
        "Tryll codegen mismatch: this module was generated against fingerprint "
        "5dafbcb50908 but _fingerprint.py reports " + _EXPECTED_FP +
        ". Run `cmake --build` in tryll/."
    )

import struct
import flatbuffers

from tryll_client._generated.message_body_consts import *  # noqa: F401, F403
from tryll_client._generated.messages_dataclasses import *  # noqa: F401, F403


# ── Low-level decode helpers ──────────────────────────────────────────────────


def _field_pos(buf: bytearray, tab_pos: int, field_idx: int) -> int:
    soffset = struct.unpack_from('<i', buf, tab_pos)[0]
    vtable_pos = tab_pos - soffset
    vtable_size = struct.unpack_from('<H', buf, vtable_pos)[0]
    entry_pos = vtable_pos + 4 + field_idx * 2
    if entry_pos + 2 > vtable_pos + vtable_size:
        return 0
    field_rel = struct.unpack_from('<H', buf, entry_pos)[0]
    return (tab_pos + field_rel) if field_rel != 0 else 0


def _u8(buf: bytearray, tab_pos: int, field_idx: int, default: int = 0) -> int:
    pos = _field_pos(buf, tab_pos, field_idx)
    return struct.unpack_from('<B', buf, pos)[0] if pos else default


def _u16(buf: bytearray, tab_pos: int, field_idx: int, default: int = 0) -> int:
    pos = _field_pos(buf, tab_pos, field_idx)
    return struct.unpack_from('<H', buf, pos)[0] if pos else default


def _u32(buf: bytearray, tab_pos: int, field_idx: int, default: int = 0) -> int:
    pos = _field_pos(buf, tab_pos, field_idx)
    return struct.unpack_from('<I', buf, pos)[0] if pos else default


def _u64(buf: bytearray, tab_pos: int, field_idx: int, default: int = 0) -> int:
    pos = _field_pos(buf, tab_pos, field_idx)
    return struct.unpack_from('<Q', buf, pos)[0] if pos else default


def _bool(buf: bytearray, tab_pos: int, field_idx: int, default: bool = False) -> bool:
    pos = _field_pos(buf, tab_pos, field_idx)
    return bool(struct.unpack_from('<B', buf, pos)[0]) if pos else default


def _float32(buf: bytearray, tab_pos: int, field_idx: int, default: float = 0.0) -> float:
    pos = _field_pos(buf, tab_pos, field_idx)
    return struct.unpack_from('<f', buf, pos)[0] if pos else default


def _float64(buf: bytearray, tab_pos: int, field_idx: int, default: float = 0.0) -> float:
    pos = _field_pos(buf, tab_pos, field_idx)
    return struct.unpack_from('<d', buf, pos)[0] if pos else default


def _i8(buf: bytearray, tab_pos: int, field_idx: int, default: int = 0) -> int:
    pos = _field_pos(buf, tab_pos, field_idx)
    return struct.unpack_from('<b', buf, pos)[0] if pos else default


def _i16(buf: bytearray, tab_pos: int, field_idx: int, default: int = 0) -> int:
    pos = _field_pos(buf, tab_pos, field_idx)
    return struct.unpack_from('<h', buf, pos)[0] if pos else default


def _i32(buf: bytearray, tab_pos: int, field_idx: int, default: int = 0) -> int:
    pos = _field_pos(buf, tab_pos, field_idx)
    return struct.unpack_from('<i', buf, pos)[0] if pos else default


def _i64(buf: bytearray, tab_pos: int, field_idx: int, default: int = 0) -> int:
    pos = _field_pos(buf, tab_pos, field_idx)
    return struct.unpack_from('<q', buf, pos)[0] if pos else default


def _decode_utf8_wire_bytes(raw: bytes | bytearray) -> str:
    return bytes(raw).decode('utf-8')


def _string(buf: bytearray, tab_pos: int, field_idx: int) -> str:
    pos = _field_pos(buf, tab_pos, field_idx)
    if not pos:
        return ''
    str_pos = pos + struct.unpack_from('<I', buf, pos)[0]
    length = struct.unpack_from('<I', buf, str_pos)[0]
    start = str_pos + 4
    end = start + length
    if end > len(buf):
        raise ValueError(
            f'FlatBuffers string extends past frame end (need {end} bytes, have {len(buf)})'
        )
    return _decode_utf8_wire_bytes(buf[start:end])


def _table(buf: bytearray, tab_pos: int, field_idx: int) -> int:
    pos = _field_pos(buf, tab_pos, field_idx)
    if not pos:
        return 0
    return pos + struct.unpack_from('<I', buf, pos)[0]


def _vector_of_strings(buf: bytearray, tab_pos: int, field_idx: int) -> list[str]:
    pos = _field_pos(buf, tab_pos, field_idx)
    if not pos:
        return []
    vec_pos = pos + struct.unpack_from('<I', buf, pos)[0]
    count = struct.unpack_from('<I', buf, vec_pos)[0]
    result: list[str] = []
    for i in range(count):
        ref_pos = vec_pos + 4 + i * 4
        str_pos = ref_pos + struct.unpack_from('<I', buf, ref_pos)[0]
        length = struct.unpack_from('<I', buf, str_pos)[0]
        start = str_pos + 4
        end = start + length
        if end > len(buf):
            raise ValueError(
                f'FlatBuffers string extends past frame end (need {end} bytes, have {len(buf)})'
            )
        result.append(_decode_utf8_wire_bytes(buf[start:end]))
    return result


def _vector_of_tables(buf: bytearray, tab_pos: int, field_idx: int) -> list[int]:
    pos = _field_pos(buf, tab_pos, field_idx)
    if not pos:
        return []
    vec_pos = pos + struct.unpack_from('<I', buf, pos)[0]
    count = struct.unpack_from('<I', buf, vec_pos)[0]
    result: list[int] = []
    for i in range(count):
        elem_pos = vec_pos + 4 + i * 4
        result.append(elem_pos + struct.unpack_from('<I', buf, elem_pos)[0])
    return result


def _vector_of_uint8(buf: bytearray, tab_pos: int, field_idx: int) -> bytes:
    pos = _field_pos(buf, tab_pos, field_idx)
    if not pos:
        return b''
    vec_pos = pos + struct.unpack_from('<I', buf, pos)[0]
    count = struct.unpack_from('<I', buf, vec_pos)[0]
    return bytes(buf[vec_pos + 4: vec_pos + 4 + count])


# ── Encode helper ─────────────────────────────────────────────────────────────


def _finish_message(b: flatbuffers.Builder, body_type: int, body_offset: int) -> bytes:
    b.StartObject(2)
    b.PrependUint8Slot(0, body_type, 0)
    b.PrependUOffsetTRelativeSlot(1, body_offset, 0)
    msg = b.EndObject()
    b.Finish(msg)
    return bytes(b.Output())


# ── Sub-table encode helpers ──────────────────────────────────────────────────


def _encode_session_model_config_subtable(b: flatbuffers.Builder, obj: 'SessionModelConfig') -> int:
    """Encode SessionModelConfig as a FlatBuffers sub-table offset."""
    _engines_elem_offs = [_encode_engine_selection_subtable(b, _e) for _e in (obj.engines or [])]
    if _engines_elem_offs:
        b.StartVector(4, len(_engines_elem_offs), 4)
        for _o in reversed(_engines_elem_offs):
            b.PrependUOffsetTRelative(_o)
        _engines_vec = b.EndVector(len(_engines_elem_offs))
    else:
        _engines_vec = 0
    _placement_hints_elem_offs = [_encode_model_placement_hint_subtable(b, _e) for _e in (obj.placement_hints or [])]
    if _placement_hints_elem_offs:
        b.StartVector(4, len(_placement_hints_elem_offs), 4)
        for _o in reversed(_placement_hints_elem_offs):
            b.PrependUOffsetTRelative(_o)
        _placement_hints_vec = b.EndVector(len(_placement_hints_elem_offs))
    else:
        _placement_hints_vec = 0
    b.StartObject(2)
    if _engines_vec:
        b.PrependUOffsetTRelativeSlot(0, _engines_vec, 0)
    if _placement_hints_vec:
        b.PrependUOffsetTRelativeSlot(1, _placement_hints_vec, 0)
    return b.EndObject()


def _decode_session_model_config(body_pos: int, buf: bytearray) -> 'SessionModelConfig':
    """Decode SessionModelConfig from a FlatBuffers sub-table."""
    if not body_pos:
        return SessionModelConfig()
    _engines = [_decode_engine_selection(_p, buf) for _p in _vector_of_tables(buf, body_pos, 0)]
    _placement_hints = [_decode_model_placement_hint(_p, buf) for _p in _vector_of_tables(buf, body_pos, 1)]
    return SessionModelConfig(
        engines=_engines,
        placement_hints=_placement_hints,
    )



def _encode_wire_audio_format_subtable(b: flatbuffers.Builder, obj: 'WireAudioFormat') -> int:
    """Encode WireAudioFormat as a FlatBuffers sub-table offset."""



    b.StartObject(3)
    b.PrependUint32Slot(0, obj.sample_rate, 0)
    b.PrependUint16Slot(1, obj.channels, 0)
    b.PrependUint16Slot(2, obj.bits_per_sample, 0)
    return b.EndObject()


def _decode_wire_audio_format(body_pos: int, buf: bytearray) -> 'WireAudioFormat':
    """Decode WireAudioFormat from a FlatBuffers sub-table."""
    if not body_pos:
        return WireAudioFormat()
    _sample_rate = _u32(buf, body_pos, 0, 0)
    _channels = _u16(buf, body_pos, 1, 0)
    _bits_per_sample = _u16(buf, body_pos, 2, 0)
    return WireAudioFormat(
        sample_rate=_sample_rate,
        channels=_channels,
        bits_per_sample=_bits_per_sample,
    )



def _encode_memory_snapshot_subtable(b: flatbuffers.Builder, obj: 'MemorySnapshot') -> int:
    """Encode MemorySnapshot as a FlatBuffers sub-table offset."""






    _devices_elem_offs = [_encode_memory_device_subtable(b, _e) for _e in (obj.devices or [])]
    if _devices_elem_offs:
        b.StartVector(4, len(_devices_elem_offs), 4)
        for _o in reversed(_devices_elem_offs):
            b.PrependUOffsetTRelative(_o)
        _devices_vec = b.EndVector(len(_devices_elem_offs))
    else:
        _devices_vec = 0
    _components_elem_offs = [_encode_memory_component_subtable(b, _e) for _e in (obj.components or [])]
    if _components_elem_offs:
        b.StartVector(4, len(_components_elem_offs), 4)
        for _o in reversed(_components_elem_offs):
            b.PrependUOffsetTRelative(_o)
        _components_vec = b.EndVector(len(_components_elem_offs))
    else:
        _components_vec = 0
    b.StartObject(8)
    b.PrependInt64Slot(0, obj.captured_at_ms, 0)
    b.PrependUint64Slot(1, obj.process_working_set_bytes, 0)
    b.PrependUint64Slot(2, obj.process_private_bytes, 0)
    b.PrependBoolSlot(3, obj.process_available, False)
    b.PrependBoolSlot(4, obj.backend_initialized, False)
    b.PrependUint64Slot(5, obj.unattributed_ram_bytes, 0)
    if _devices_vec:
        b.PrependUOffsetTRelativeSlot(6, _devices_vec, 0)
    if _components_vec:
        b.PrependUOffsetTRelativeSlot(7, _components_vec, 0)
    return b.EndObject()


def _decode_memory_snapshot(body_pos: int, buf: bytearray) -> 'MemorySnapshot':
    """Decode MemorySnapshot from a FlatBuffers sub-table."""
    if not body_pos:
        return MemorySnapshot()
    _captured_at_ms = _i64(buf, body_pos, 0, 0)
    _process_working_set_bytes = _u64(buf, body_pos, 1, 0)
    _process_private_bytes = _u64(buf, body_pos, 2, 0)
    _process_available = _bool(buf, body_pos, 3, False)
    _backend_initialized = _bool(buf, body_pos, 4, False)
    _unattributed_ram_bytes = _u64(buf, body_pos, 5, 0)
    _devices = [_decode_memory_device(_p, buf) for _p in _vector_of_tables(buf, body_pos, 6)]
    _components = [_decode_memory_component(_p, buf) for _p in _vector_of_tables(buf, body_pos, 7)]
    return MemorySnapshot(
        captured_at_ms=_captured_at_ms,
        process_working_set_bytes=_process_working_set_bytes,
        process_private_bytes=_process_private_bytes,
        process_available=_process_available,
        backend_initialized=_backend_initialized,
        unattributed_ram_bytes=_unattributed_ram_bytes,
        devices=_devices,
        components=_components,
    )



def _encode_mutable_kb_info_subtable(b: flatbuffers.Builder, obj: 'MutableKbInfo') -> int:
    """Encode MutableKbInfo as a FlatBuffers sub-table offset."""
    _name_off = b.CreateString(obj.name) if obj.name else 0
    _schema_off = b.CreateString(obj.schema) if obj.schema else 0




    b.StartObject(6)
    if _name_off:
        b.PrependUOffsetTRelativeSlot(0, _name_off, 0)
    if _schema_off:
        b.PrependUOffsetTRelativeSlot(1, _schema_off, 0)
    b.PrependUint32Slot(2, obj.live_count, 0)
    b.PrependUint64Slot(3, obj.write_generation, 0)
    b.PrependBoolSlot(4, obj.materialized, False)
    b.PrependUint64Slot(5, obj.bytes_estimate, 0)
    return b.EndObject()


def _decode_mutable_kb_info(body_pos: int, buf: bytearray) -> 'MutableKbInfo':
    """Decode MutableKbInfo from a FlatBuffers sub-table."""
    if not body_pos:
        return MutableKbInfo()
    _name = _string(buf, body_pos, 0)
    _schema = _string(buf, body_pos, 1)
    _live_count = _u32(buf, body_pos, 2, 0)
    _write_generation = _u64(buf, body_pos, 3, 0)
    _materialized = _bool(buf, body_pos, 4, False)
    _bytes_estimate = _u64(buf, body_pos, 5, 0)
    return MutableKbInfo(
        name=_name,
        schema=_schema,
        live_count=_live_count,
        write_generation=_write_generation,
        materialized=_materialized,
        bytes_estimate=_bytes_estimate,
    )



def _encode_mutable_kb_upsert_subtable(b: flatbuffers.Builder, obj: 'MutableKbUpsert') -> int:
    """Encode MutableKbUpsert as a FlatBuffers sub-table offset."""
    _id_off = b.CreateString(obj.id) if obj.id else 0
    _text_off = b.CreateString(obj.text) if obj.text else 0
    b.StartObject(2)
    if _id_off:
        b.PrependUOffsetTRelativeSlot(0, _id_off, 0)
    if _text_off:
        b.PrependUOffsetTRelativeSlot(1, _text_off, 0)
    return b.EndObject()


def _decode_mutable_kb_upsert(body_pos: int, buf: bytearray) -> 'MutableKbUpsert':
    """Decode MutableKbUpsert from a FlatBuffers sub-table."""
    if not body_pos:
        return MutableKbUpsert()
    _id = _string(buf, body_pos, 0)
    _text = _string(buf, body_pos, 1)
    return MutableKbUpsert(
        id=_id,
        text=_text,
    )



def _encode_mutable_kb_write_result_subtable(b: flatbuffers.Builder, obj: 'MutableKbWriteResult') -> int:
    """Encode MutableKbWriteResult as a FlatBuffers sub-table offset."""
    _id_off = b.CreateString(obj.id) if obj.id else 0


    _error_off = b.CreateString(obj.error) if obj.error else 0
    b.StartObject(4)
    if _id_off:
        b.PrependUOffsetTRelativeSlot(0, _id_off, 0)
    b.PrependBoolSlot(1, obj.inserted, False)
    b.PrependBoolSlot(2, obj.accepted, False)
    if _error_off:
        b.PrependUOffsetTRelativeSlot(3, _error_off, 0)
    return b.EndObject()


def _decode_mutable_kb_write_result(body_pos: int, buf: bytearray) -> 'MutableKbWriteResult':
    """Decode MutableKbWriteResult from a FlatBuffers sub-table."""
    if not body_pos:
        return MutableKbWriteResult()
    _id = _string(buf, body_pos, 0)
    _inserted = _bool(buf, body_pos, 1, False)
    _accepted = _bool(buf, body_pos, 2, False)
    _error = _string(buf, body_pos, 3)
    return MutableKbWriteResult(
        id=_id,
        inserted=_inserted,
        accepted=_accepted,
        error=_error,
    )



def _encode_mutable_kb_hit_subtable(b: flatbuffers.Builder, obj: 'MutableKbHit') -> int:
    """Encode MutableKbHit as a FlatBuffers sub-table offset."""
    _id_off = b.CreateString(obj.id) if obj.id else 0
    _text_off = b.CreateString(obj.text) if obj.text else 0

    b.StartObject(3)
    if _id_off:
        b.PrependUOffsetTRelativeSlot(0, _id_off, 0)
    if _text_off:
        b.PrependUOffsetTRelativeSlot(1, _text_off, 0)
    b.PrependFloat32Slot(2, obj.distance, 0.0)
    return b.EndObject()


def _decode_mutable_kb_hit(body_pos: int, buf: bytearray) -> 'MutableKbHit':
    """Decode MutableKbHit from a FlatBuffers sub-table."""
    if not body_pos:
        return MutableKbHit()
    _id = _string(buf, body_pos, 0)
    _text = _string(buf, body_pos, 1)
    _distance = _float32(buf, body_pos, 2, 0.0)
    return MutableKbHit(
        id=_id,
        text=_text,
        distance=_distance,
    )



def _encode_mutable_kb_record_subtable(b: flatbuffers.Builder, obj: 'MutableKbRecord') -> int:
    """Encode MutableKbRecord as a FlatBuffers sub-table offset."""
    _id_off = b.CreateString(obj.id) if obj.id else 0
    _text_off = b.CreateString(obj.text) if obj.text else 0


    b.StartObject(4)
    if _id_off:
        b.PrependUOffsetTRelativeSlot(0, _id_off, 0)
    if _text_off:
        b.PrependUOffsetTRelativeSlot(1, _text_off, 0)
    b.PrependUint64Slot(2, obj.created_at_ms, 0)
    b.PrependUint64Slot(3, obj.updated_at_ms, 0)
    return b.EndObject()


def _decode_mutable_kb_record(body_pos: int, buf: bytearray) -> 'MutableKbRecord':
    """Decode MutableKbRecord from a FlatBuffers sub-table."""
    if not body_pos:
        return MutableKbRecord()
    _id = _string(buf, body_pos, 0)
    _text = _string(buf, body_pos, 1)
    _created_at_ms = _u64(buf, body_pos, 2, 0)
    _updated_at_ms = _u64(buf, body_pos, 3, 0)
    return MutableKbRecord(
        id=_id,
        text=_text,
        created_at_ms=_created_at_ms,
        updated_at_ms=_updated_at_ms,
    )



def _encode_viseme_event_list_subtable(b: flatbuffers.Builder, obj: 'VisemeEventList') -> int:
    """Encode VisemeEventList as a FlatBuffers sub-table offset."""
    _events_elem_offs = [_encode_viseme_event_subtable(b, _e) for _e in (obj.events or [])]
    if _events_elem_offs:
        b.StartVector(4, len(_events_elem_offs), 4)
        for _o in reversed(_events_elem_offs):
            b.PrependUOffsetTRelative(_o)
        _events_vec = b.EndVector(len(_events_elem_offs))
    else:
        _events_vec = 0
    b.StartObject(1)
    if _events_vec:
        b.PrependUOffsetTRelativeSlot(0, _events_vec, 0)
    return b.EndObject()


def _decode_viseme_event_list(body_pos: int, buf: bytearray) -> 'VisemeEventList':
    """Decode VisemeEventList from a FlatBuffers sub-table."""
    if not body_pos:
        return VisemeEventList()
    _events = [_decode_viseme_event(_p, buf) for _p in _vector_of_tables(buf, body_pos, 0)]
    return VisemeEventList(
        events=_events,
    )



def _encode_voice_profile_subtable(b: flatbuffers.Builder, obj: 'VoiceProfile') -> int:
    """Encode VoiceProfile as a FlatBuffers sub-table offset."""
    # (required): an empty name is still present, and the server rejects it.
    _tts_model_name_off = b.CreateString(obj.tts_model_name or "")

    _reference_voice_off = b.CreateString(obj.reference_voice) if obj.reference_voice else 0
    _voice_description_off = b.CreateString(obj.voice_description) if obj.voice_description else 0

    _lang_off = b.CreateString(obj.lang) if obj.lang else 0



    _delivery_modes_elem_offs = [_encode_delivery_mode_subtable(b, _e) for _e in (obj.delivery_modes or [])]
    if _delivery_modes_elem_offs:
        b.StartVector(4, len(_delivery_modes_elem_offs), 4)
        for _o in reversed(_delivery_modes_elem_offs):
            b.PrependUOffsetTRelative(_o)
        _delivery_modes_vec = b.EndVector(len(_delivery_modes_elem_offs))
    else:
        _delivery_modes_vec = 0
    _default_delivery_mode_off = b.CreateString(obj.default_delivery_mode) if obj.default_delivery_mode else 0


    b.StartObject(13)
    if _tts_model_name_off:
        b.PrependUOffsetTRelativeSlot(0, _tts_model_name_off, 0)
    b.PrependInt32Slot(1, obj.speaker_id, 0)
    if _reference_voice_off:
        b.PrependUOffsetTRelativeSlot(2, _reference_voice_off, 0)
    if _voice_description_off:
        b.PrependUOffsetTRelativeSlot(3, _voice_description_off, 0)
    b.PrependFloat32Slot(4, obj.speed, 1.0)
    if _lang_off:
        b.PrependUOffsetTRelativeSlot(5, _lang_off, 0)
    b.PrependFloat32Slot(6, obj.expressiveness, 0.5)
    b.PrependInt8Slot(7, obj.prepare, 0)
    b.PrependBoolSlot(8, obj.emit_visemes, False)
    if _delivery_modes_vec:
        b.PrependUOffsetTRelativeSlot(9, _delivery_modes_vec, 0)
    if _default_delivery_mode_off:
        b.PrependUOffsetTRelativeSlot(10, _default_delivery_mode_off, 0)
    b.PrependFloat32Slot(11, obj.loudness, 1.0)
    b.PrependFloat32Slot(12, obj.sentence_gap_ms, 400.0)
    return b.EndObject()


def _decode_voice_profile(body_pos: int, buf: bytearray) -> 'VoiceProfile':
    """Decode VoiceProfile from a FlatBuffers sub-table."""
    if not body_pos:
        return VoiceProfile()
    _tts_model_name = _string(buf, body_pos, 0)
    _speaker_id = _i32(buf, body_pos, 1, 0)
    _reference_voice = _string(buf, body_pos, 2)
    _voice_description = _string(buf, body_pos, 3)
    _speed = _float32(buf, body_pos, 4, 1.0)
    _lang = _string(buf, body_pos, 5)
    _expressiveness = _float32(buf, body_pos, 6, 0.5)
    _prepare = _i8(buf, body_pos, 7, 0)
    _emit_visemes = _bool(buf, body_pos, 8, False)
    _delivery_modes = [_decode_delivery_mode(_p, buf) for _p in _vector_of_tables(buf, body_pos, 9)]
    _default_delivery_mode = _string(buf, body_pos, 10)
    _loudness = _float32(buf, body_pos, 11, 1.0)
    _sentence_gap_ms = _float32(buf, body_pos, 12, 400.0)
    return VoiceProfile(
        tts_model_name=_tts_model_name,
        speaker_id=_speaker_id,
        reference_voice=_reference_voice,
        voice_description=_voice_description,
        speed=_speed,
        lang=_lang,
        expressiveness=_expressiveness,
        prepare=_prepare,
        emit_visemes=_emit_visemes,
        delivery_modes=_delivery_modes,
        default_delivery_mode=_default_delivery_mode,
        loudness=_loudness,
        sentence_gap_ms=_sentence_gap_ms,
    )



def _encode_engine_selection_subtable(b: flatbuffers.Builder, obj: 'EngineSelection') -> int:
    """Encode EngineSelection as a FlatBuffers sub-table offset."""


    b.StartObject(2)
    b.PrependUint8Slot(0, obj.role, 0)
    b.PrependUint8Slot(1, obj.engine, 0)
    return b.EndObject()


def _decode_engine_selection(body_pos: int, buf: bytearray) -> 'EngineSelection':
    """Decode EngineSelection from a FlatBuffers sub-table."""
    if not body_pos:
        return EngineSelection()
    _role = _u8(buf, body_pos, 0, 0)
    _engine = _u8(buf, body_pos, 1, 0)
    return EngineSelection(
        role=_role,
        engine=_engine,
    )



def _encode_model_placement_hint_subtable(b: flatbuffers.Builder, obj: 'ModelPlacementHint') -> int:
    """Encode ModelPlacementHint as a FlatBuffers sub-table offset."""
    _model_name_off = b.CreateString(obj.model_name) if obj.model_name else 0


    b.StartObject(3)
    if _model_name_off:
        b.PrependUOffsetTRelativeSlot(0, _model_name_off, 0)
    b.PrependUint8Slot(1, obj.placement, 0)
    b.PrependUint8Slot(2, obj.hotwords, 0)
    return b.EndObject()


def _decode_model_placement_hint(body_pos: int, buf: bytearray) -> 'ModelPlacementHint':
    """Decode ModelPlacementHint from a FlatBuffers sub-table."""
    if not body_pos:
        return ModelPlacementHint()
    _model_name = _string(buf, body_pos, 0)
    _placement = _u8(buf, body_pos, 1, 0)
    _hotwords = _u8(buf, body_pos, 2, 0)
    return ModelPlacementHint(
        model_name=_model_name,
        placement=_placement,
        hotwords=_hotwords,
    )



def _encode_memory_device_subtable(b: flatbuffers.Builder, obj: 'MemoryDevice') -> int:
    """Encode MemoryDevice as a FlatBuffers sub-table offset."""

    _name_off = b.CreateString(obj.name) if obj.name else 0
    _description_off = b.CreateString(obj.description) if obj.description else 0
    _kind_off = b.CreateString(obj.kind) if obj.kind else 0






    b.StartObject(10)
    b.PrependInt32Slot(0, obj.index, -1)
    if _name_off:
        b.PrependUOffsetTRelativeSlot(1, _name_off, 0)
    if _description_off:
        b.PrependUOffsetTRelativeSlot(2, _description_off, 0)
    if _kind_off:
        b.PrependUOffsetTRelativeSlot(3, _kind_off, 0)
    b.PrependUint64Slot(4, obj.total_bytes, 0)
    b.PrependUint64Slot(5, obj.free_bytes, 0)
    b.PrependUint64Slot(6, obj.self_model_bytes, 0)
    b.PrependUint64Slot(7, obj.self_context_bytes, 0)
    b.PrependUint64Slot(8, obj.self_compute_bytes, 0)
    b.PrependUint64Slot(9, obj.other_bytes, 0)
    return b.EndObject()


def _decode_memory_device(body_pos: int, buf: bytearray) -> 'MemoryDevice':
    """Decode MemoryDevice from a FlatBuffers sub-table."""
    if not body_pos:
        return MemoryDevice()
    _index = _i32(buf, body_pos, 0, -1)
    _name = _string(buf, body_pos, 1)
    _description = _string(buf, body_pos, 2)
    _kind = _string(buf, body_pos, 3)
    _total_bytes = _u64(buf, body_pos, 4, 0)
    _free_bytes = _u64(buf, body_pos, 5, 0)
    _self_model_bytes = _u64(buf, body_pos, 6, 0)
    _self_context_bytes = _u64(buf, body_pos, 7, 0)
    _self_compute_bytes = _u64(buf, body_pos, 8, 0)
    _other_bytes = _u64(buf, body_pos, 9, 0)
    return MemoryDevice(
        index=_index,
        name=_name,
        description=_description,
        kind=_kind,
        total_bytes=_total_bytes,
        free_bytes=_free_bytes,
        self_model_bytes=_self_model_bytes,
        self_context_bytes=_self_context_bytes,
        self_compute_bytes=_self_compute_bytes,
        other_bytes=_other_bytes,
    )



def _encode_memory_component_subtable(b: flatbuffers.Builder, obj: 'MemoryComponent') -> int:
    """Encode MemoryComponent as a FlatBuffers sub-table offset."""
    _kind_off = b.CreateString(obj.kind) if obj.kind else 0
    _name_off = b.CreateString(obj.name) if obj.name else 0


    _estimate_basis_off = b.CreateString(obj.estimate_basis) if obj.estimate_basis else 0




    _per_device_elem_offs = [_encode_memory_component_device_subtable(b, _e) for _e in (obj.per_device or [])]
    if _per_device_elem_offs:
        b.StartVector(4, len(_per_device_elem_offs), 4)
        for _o in reversed(_per_device_elem_offs):
            b.PrependUOffsetTRelative(_o)
        _per_device_vec = b.EndVector(len(_per_device_elem_offs))
    else:
        _per_device_vec = 0


    _node_name_off = b.CreateString(obj.node_name) if obj.node_name else 0







    b.StartObject(20)
    if _kind_off:
        b.PrependUOffsetTRelativeSlot(0, _kind_off, 0)
    if _name_off:
        b.PrependUOffsetTRelativeSlot(1, _name_off, 0)
    b.PrependUint8Slot(2, obj.owner, 2)
    b.PrependUint8Slot(3, obj.tier, 0)
    if _estimate_basis_off:
        b.PrependUOffsetTRelativeSlot(4, _estimate_basis_off, 0)
    b.PrependUint64Slot(5, obj.ram_bytes, 0)
    b.PrependUint64Slot(6, obj.vram_bytes, 0)
    b.PrependUint64Slot(7, obj.ram_bytes_high, 0)
    b.PrependInt32Slot(8, obj.device_index, -1)
    if _per_device_vec:
        b.PrependUOffsetTRelativeSlot(9, _per_device_vec, 0)
    b.PrependUint64Slot(10, obj.session_id, 0)
    b.PrependUint64Slot(11, obj.agent_id, 0)
    if _node_name_off:
        b.PrependUOffsetTRelativeSlot(12, _node_name_off, 0)
    b.PrependUint32Slot(13, obj.used_tokens, 0)
    b.PrependUint32Slot(14, obj.capacity_tokens, 0)
    b.PrependBoolSlot(15, obj.resident, True)
    b.PrependBoolSlot(16, obj.occupancy_stale, False)
    b.PrependUint64Slot(17, obj.compute_bytes, 0)
    b.PrependUint8Slot(18, obj.consumer_class, 0)
    b.PrependInt64Slot(19, obj.last_turn_at_ms, 0)
    return b.EndObject()


def _decode_memory_component(body_pos: int, buf: bytearray) -> 'MemoryComponent':
    """Decode MemoryComponent from a FlatBuffers sub-table."""
    if not body_pos:
        return MemoryComponent()
    _kind = _string(buf, body_pos, 0)
    _name = _string(buf, body_pos, 1)
    _owner = _u8(buf, body_pos, 2, 2)
    _tier = _u8(buf, body_pos, 3, 0)
    _estimate_basis = _string(buf, body_pos, 4)
    _ram_bytes = _u64(buf, body_pos, 5, 0)
    _vram_bytes = _u64(buf, body_pos, 6, 0)
    _ram_bytes_high = _u64(buf, body_pos, 7, 0)
    _device_index = _i32(buf, body_pos, 8, -1)
    _per_device = [_decode_memory_component_device(_p, buf) for _p in _vector_of_tables(buf, body_pos, 9)]
    _session_id = _u64(buf, body_pos, 10, 0)
    _agent_id = _u64(buf, body_pos, 11, 0)
    _node_name = _string(buf, body_pos, 12)
    _used_tokens = _u32(buf, body_pos, 13, 0)
    _capacity_tokens = _u32(buf, body_pos, 14, 0)
    _resident = _bool(buf, body_pos, 15, True)
    _occupancy_stale = _bool(buf, body_pos, 16, False)
    _compute_bytes = _u64(buf, body_pos, 17, 0)
    _consumer_class = _u8(buf, body_pos, 18, 0)
    _last_turn_at_ms = _i64(buf, body_pos, 19, 0)
    return MemoryComponent(
        kind=_kind,
        name=_name,
        owner=_owner,
        tier=_tier,
        estimate_basis=_estimate_basis,
        ram_bytes=_ram_bytes,
        vram_bytes=_vram_bytes,
        ram_bytes_high=_ram_bytes_high,
        device_index=_device_index,
        per_device=_per_device,
        session_id=_session_id,
        agent_id=_agent_id,
        node_name=_node_name,
        used_tokens=_used_tokens,
        capacity_tokens=_capacity_tokens,
        resident=_resident,
        occupancy_stale=_occupancy_stale,
        compute_bytes=_compute_bytes,
        consumer_class=_consumer_class,
        last_turn_at_ms=_last_turn_at_ms,
    )



def _encode_viseme_event_subtable(b: flatbuffers.Builder, obj: 'VisemeEvent') -> int:
    """Encode VisemeEvent as a FlatBuffers sub-table offset."""



    b.StartObject(3)
    b.PrependUint32Slot(0, obj.sample_offset, 0)
    b.PrependUint8Slot(1, obj.viseme, 0)
    b.PrependFloat32Slot(2, obj.weight, 1.0)
    return b.EndObject()


def _decode_viseme_event(body_pos: int, buf: bytearray) -> 'VisemeEvent':
    """Decode VisemeEvent from a FlatBuffers sub-table."""
    if not body_pos:
        return VisemeEvent()
    _sample_offset = _u32(buf, body_pos, 0, 0)
    _viseme = _u8(buf, body_pos, 1, 0)
    _weight = _float32(buf, body_pos, 2, 1.0)
    return VisemeEvent(
        sample_offset=_sample_offset,
        viseme=_viseme,
        weight=_weight,
    )



def _encode_delivery_mode_subtable(b: flatbuffers.Builder, obj: 'DeliveryMode') -> int:
    """Encode DeliveryMode as a FlatBuffers sub-table offset."""
    _name_off = b.CreateString(obj.name) if obj.name else 0
    _reference_voice_off = b.CreateString(obj.reference_voice) if obj.reference_voice else 0
    _instruction_off = b.CreateString(obj.instruction) if obj.instruction else 0


    _emotion_off = b.CreateString(obj.emotion) if obj.emotion else 0


    b.StartObject(8)
    if _name_off:
        b.PrependUOffsetTRelativeSlot(0, _name_off, 0)
    if _reference_voice_off:
        b.PrependUOffsetTRelativeSlot(1, _reference_voice_off, 0)
    if _instruction_off:
        b.PrependUOffsetTRelativeSlot(2, _instruction_off, 0)
    b.PrependFloat32Slot(3, obj.expressiveness, -1.0)
    b.PrependFloat32Slot(4, obj.speed_scale, 1.0)
    if _emotion_off:
        b.PrependUOffsetTRelativeSlot(5, _emotion_off, 0)
    b.PrependFloat32Slot(6, obj.loudness_scale, 1.0)
    b.PrependFloat32Slot(7, obj.sentence_gap_ms, -1.0)
    return b.EndObject()


def _decode_delivery_mode(body_pos: int, buf: bytearray) -> 'DeliveryMode':
    """Decode DeliveryMode from a FlatBuffers sub-table."""
    if not body_pos:
        return DeliveryMode()
    _name = _string(buf, body_pos, 0)
    _reference_voice = _string(buf, body_pos, 1)
    _instruction = _string(buf, body_pos, 2)
    _expressiveness = _float32(buf, body_pos, 3, -1.0)
    _speed_scale = _float32(buf, body_pos, 4, 1.0)
    _emotion = _string(buf, body_pos, 5)
    _loudness_scale = _float32(buf, body_pos, 6, 1.0)
    _sentence_gap_ms = _float32(buf, body_pos, 7, -1.0)
    return DeliveryMode(
        name=_name,
        reference_voice=_reference_voice,
        instruction=_instruction,
        expressiveness=_expressiveness,
        speed_scale=_speed_scale,
        emotion=_emotion,
        loudness_scale=_loudness_scale,
        sentence_gap_ms=_sentence_gap_ms,
    )



def _encode_memory_component_device_subtable(b: flatbuffers.Builder, obj: 'MemoryComponentDevice') -> int:
    """Encode MemoryComponentDevice as a FlatBuffers sub-table offset."""



    b.StartObject(3)
    b.PrependInt32Slot(0, obj.device_index, -1)
    b.PrependUint64Slot(1, obj.bytes, 0)
    b.PrependUint64Slot(2, obj.compute_bytes, 0)
    return b.EndObject()


def _decode_memory_component_device(body_pos: int, buf: bytearray) -> 'MemoryComponentDevice':
    """Decode MemoryComponentDevice from a FlatBuffers sub-table."""
    if not body_pos:
        return MemoryComponentDevice()
    _device_index = _i32(buf, body_pos, 0, -1)
    _bytes = _u64(buf, body_pos, 1, 0)
    _compute_bytes = _u64(buf, body_pos, 2, 0)
    return MemoryComponentDevice(
        device_index=_device_index,
        bytes=_bytes,
        compute_bytes=_compute_bytes,
    )




# ── Decode functions (server → client) ───────────────────────────────────────

def _decode_connection_ready(body_pos: int, buf: bytearray) -> 'ConnectionReady':
    """Decode ConnectionReady from FlatBuffers bytes."""
    if not body_pos:
        return ConnectionReady()
    return ConnectionReady(
        protocol_version=_u32(buf, body_pos, 0, 0),
        codegen_fingerprint=_string(buf, body_pos, 1),
        exe_path=_string(buf, body_pos, 2),
        build_config=_string(buf, body_pos, 3),
        version=_string(buf, body_pos, 4),
        run_id=_string(buf, body_pos, 5),
        managed=_bool(buf, body_pos, 6, False),
        idle_timeout_seconds=_u32(buf, body_pos, 7, 0),
        mode=_string(buf, body_pos, 8),
    )


def _decode_create_session_response(body_pos: int, buf: bytearray) -> 'CreateSessionResponse':
    """Decode CreateSessionResponse from FlatBuffers bytes."""
    if not body_pos:
        return CreateSessionResponse()
    return CreateSessionResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        session_id=_u64(buf, body_pos, 1, 0),
    )


def _decode_create_agent_response(body_pos: int, buf: bytearray) -> 'CreateAgentResponse':
    """Decode CreateAgentResponse from FlatBuffers bytes."""
    if not body_pos:
        return CreateAgentResponse()
    return CreateAgentResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        agent_id=_u64(buf, body_pos, 1, 0),
    )


def _decode_answer_text(body_pos: int, buf: bytearray) -> 'AnswerText':
    """Decode AnswerText from FlatBuffers bytes."""
    if not body_pos:
        return AnswerText()
    return AnswerText(
        request_id=_u64(buf, body_pos, 0, 0),
        agent_id=_u64(buf, body_pos, 1, 0),
        text=_string(buf, body_pos, 2),
        is_delta=_bool(buf, body_pos, 3, False),
        is_final=_bool(buf, body_pos, 4, False),
        node_name=_string(buf, body_pos, 5),
    )


def _decode_turn_complete(body_pos: int, buf: bytearray) -> 'TurnComplete':
    """Decode TurnComplete from FlatBuffers bytes."""
    if not body_pos:
        return TurnComplete()
    return TurnComplete(
        request_id=_u64(buf, body_pos, 0, 0),
        agent_id=_u64(buf, body_pos, 1, 0),
        status=_u8(buf, body_pos, 2, 0),
        debug_info=_string(buf, body_pos, 3),
        tokens_generated=_u32(buf, body_pos, 4, 0),
    )


def _decode_error_response(body_pos: int, buf: bytearray) -> 'ErrorResponse':
    """Decode ErrorResponse from FlatBuffers bytes."""
    if not body_pos:
        return ErrorResponse()
    return ErrorResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        code=_u32(buf, body_pos, 1, 0),
        message=_string(buf, body_pos, 2),
        agent_id=_u64(buf, body_pos, 3, 0),
    )


def _decode_ack(body_pos: int, buf: bytearray) -> 'Ack':
    """Decode Ack from FlatBuffers bytes."""
    if not body_pos:
        return Ack()
    return Ack(
        request_id=_u64(buf, body_pos, 0, 0),
        agent_id=_u64(buf, body_pos, 1, 0),
        warning=_string(buf, body_pos, 2),
    )


def _decode_download_progress(body_pos: int, buf: bytearray) -> 'DownloadProgress':
    """Decode DownloadProgress from FlatBuffers bytes."""
    if not body_pos:
        return DownloadProgress()
    return DownloadProgress(
        request_id=_u64(buf, body_pos, 0, 0),
        model_name=_string(buf, body_pos, 1),
        bytes_downloaded=_u64(buf, body_pos, 2, 0),
        total_bytes=_u64(buf, body_pos, 3, 0),
        percent=_float32(buf, body_pos, 4, 0.0),
    )


def _decode_download_complete(body_pos: int, buf: bytearray) -> 'DownloadComplete':
    """Decode DownloadComplete from FlatBuffers bytes."""
    if not body_pos:
        return DownloadComplete()
    return DownloadComplete(
        request_id=_u64(buf, body_pos, 0, 0),
        model_name=_string(buf, body_pos, 1),
        success=_bool(buf, body_pos, 2, False),
        error=_string(buf, body_pos, 3),
    )


def _decode_create_string_storage_response(body_pos: int, buf: bytearray) -> 'CreateStringStorageResponse':
    """Decode CreateStringStorageResponse from FlatBuffers bytes."""
    if not body_pos:
        return CreateStringStorageResponse()
    return CreateStringStorageResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        name=_string(buf, body_pos, 1),
    )


def _decode_load_model_response(body_pos: int, buf: bytearray) -> 'LoadModelResponse':
    """Decode LoadModelResponse from FlatBuffers bytes."""
    if not body_pos:
        return LoadModelResponse()
    return LoadModelResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        placement_resolved=_u8(buf, body_pos, 1, 0),
        backend=_string(buf, body_pos, 2),
    )


def _decode_create_embedded_string_storage_response(body_pos: int, buf: bytearray) -> 'CreateEmbeddedStringStorageResponse':
    """Decode CreateEmbeddedStringStorageResponse from FlatBuffers bytes."""
    if not body_pos:
        return CreateEmbeddedStringStorageResponse()
    return CreateEmbeddedStringStorageResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        name=_string(buf, body_pos, 1),
        record_count=_u32(buf, body_pos, 2, 0),
        embedding_dim=_u32(buf, body_pos, 3, 0),
    )


def _decode_create_voice_input_response(body_pos: int, buf: bytearray) -> 'CreateVoiceInputResponse':
    """Decode CreateVoiceInputResponse from FlatBuffers bytes."""
    if not body_pos:
        return CreateVoiceInputResponse()
    return CreateVoiceInputResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        voice_input_id=_u64(buf, body_pos, 1, 0),
    )


def _decode_wire_transcript_update(body_pos: int, buf: bytearray) -> 'WireTranscriptUpdate':
    """Decode WireTranscriptUpdate from FlatBuffers bytes."""
    if not body_pos:
        return WireTranscriptUpdate()
    return WireTranscriptUpdate(
        voice_input_id=_u64(buf, body_pos, 0, 0),
        text=_string(buf, body_pos, 1),
        kind=_u8(buf, body_pos, 2, 0),
        audio_ms_consumed=_u32(buf, body_pos, 3, 0),
    )


def _decode_debug_command_response(body_pos: int, buf: bytearray) -> 'DebugCommandResponse':
    """Decode DebugCommandResponse from FlatBuffers bytes."""
    if not body_pos:
        return DebugCommandResponse()
    return DebugCommandResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        result=_string(buf, body_pos, 1),
    )


def _decode_prefill_agent_kv_cache_response(body_pos: int, buf: bytearray) -> 'PrefillAgentKvCacheResponse':
    """Decode PrefillAgentKvCacheResponse from FlatBuffers bytes."""
    if not body_pos:
        return PrefillAgentKvCacheResponse()
    return PrefillAgentKvCacheResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        agent_id=_u64(buf, body_pos, 1, 0),
        applicable=_bool(buf, body_pos, 2, True),
        residency=_u8(buf, body_pos, 3, 0),
        prefix_status=_u8(buf, body_pos, 4, 0),
        eligible_node_count=_u32(buf, body_pos, 5, 0),
        contexts_created=_u32(buf, body_pos, 6, 0),
        tokens_decoded=_u32(buf, body_pos, 7, 0),
        tokens_reused=_u32(buf, body_pos, 8, 0),
        debug_info=_string(buf, body_pos, 9),
    )


def _decode_evict_agent_kv_cache_response(body_pos: int, buf: bytearray) -> 'EvictAgentKvCacheResponse':
    """Decode EvictAgentKvCacheResponse from FlatBuffers bytes."""
    if not body_pos:
        return EvictAgentKvCacheResponse()
    return EvictAgentKvCacheResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        agent_id=_u64(buf, body_pos, 1, 0),
        applicable=_bool(buf, body_pos, 2, True),
        residency=_u8(buf, body_pos, 3, 0),
        prefix_status=_u8(buf, body_pos, 4, 0),
        eligible_node_count=_u32(buf, body_pos, 5, 0),
        contexts_evicted=_u32(buf, body_pos, 6, 0),
        debug_info=_string(buf, body_pos, 7),
    )


def _decode_get_agent_kv_cache_status_response(body_pos: int, buf: bytearray) -> 'GetAgentKvCacheStatusResponse':
    """Decode GetAgentKvCacheStatusResponse from FlatBuffers bytes."""
    if not body_pos:
        return GetAgentKvCacheStatusResponse()
    return GetAgentKvCacheStatusResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        agent_id=_u64(buf, body_pos, 1, 0),
        applicable=_bool(buf, body_pos, 2, True),
        residency=_u8(buf, body_pos, 3, 0),
        prefix_status=_u8(buf, body_pos, 4, 0),
        eligible_node_count=_u32(buf, body_pos, 5, 0),
        debug_info=_string(buf, body_pos, 6),
    )


def _decode_append_interactions_response(body_pos: int, buf: bytearray) -> 'AppendInteractionsResponse':
    """Decode AppendInteractionsResponse from FlatBuffers bytes."""
    if not body_pos:
        return AppendInteractionsResponse()
    return AppendInteractionsResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        agent_id=_u64(buf, body_pos, 1, 0),
        appended_count=_u32(buf, body_pos, 2, 0),
    )


def _decode_remove_interactions_from_end_response(body_pos: int, buf: bytearray) -> 'RemoveInteractionsFromEndResponse':
    """Decode RemoveInteractionsFromEndResponse from FlatBuffers bytes."""
    if not body_pos:
        return RemoveInteractionsFromEndResponse()
    return RemoveInteractionsFromEndResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        agent_id=_u64(buf, body_pos, 1, 0),
        removed_count=_u32(buf, body_pos, 2, 0),
    )


def _decode_import_dialog_response(body_pos: int, buf: bytearray) -> 'ImportDialogResponse':
    """Decode ImportDialogResponse from FlatBuffers bytes."""
    if not body_pos:
        return ImportDialogResponse()
    return ImportDialogResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        agent_id=_u64(buf, body_pos, 1, 0),
        interaction_count=_u32(buf, body_pos, 2, 0),
        warnings=_vector_of_strings(buf, body_pos, 3),
    )


def _decode_get_memory_consumption_response(body_pos: int, buf: bytearray) -> 'GetMemoryConsumptionResponse':
    """Decode GetMemoryConsumptionResponse from FlatBuffers bytes."""
    if not body_pos:
        return GetMemoryConsumptionResponse()
    return GetMemoryConsumptionResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        snapshot=_decode_memory_snapshot(_table(buf, body_pos, 1), buf),
    )


def _decode_ensure_mutable_kb_response(body_pos: int, buf: bytearray) -> 'EnsureMutableKbResponse':
    """Decode EnsureMutableKbResponse from FlatBuffers bytes."""
    if not body_pos:
        return EnsureMutableKbResponse()
    return EnsureMutableKbResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        name=_string(buf, body_pos, 1),
        schema=_string(buf, body_pos, 2),
        created=_bool(buf, body_pos, 3, False),
    )


def _decode_enumerate_mutable_kbs_response(body_pos: int, buf: bytearray) -> 'EnumerateMutableKbsResponse':
    """Decode EnumerateMutableKbsResponse from FlatBuffers bytes."""
    if not body_pos:
        return EnumerateMutableKbsResponse()
    return EnumerateMutableKbsResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        stores=[_decode_mutable_kb_info(_p, buf) for _p in _vector_of_tables(buf, body_pos, 1)],
    )


def _decode_mutable_kb_write_response(body_pos: int, buf: bytearray) -> 'MutableKbWriteResponse':
    """Decode MutableKbWriteResponse from FlatBuffers bytes."""
    if not body_pos:
        return MutableKbWriteResponse()
    return MutableKbWriteResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        results=[_decode_mutable_kb_write_result(_p, buf) for _p in _vector_of_tables(buf, body_pos, 1)],
    )


def _decode_mutable_kb_delete_response(body_pos: int, buf: bytearray) -> 'MutableKbDeleteResponse':
    """Decode MutableKbDeleteResponse from FlatBuffers bytes."""
    if not body_pos:
        return MutableKbDeleteResponse()
    return MutableKbDeleteResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        deleted_count=_u32(buf, body_pos, 1, 0),
    )


def _decode_mutable_kb_clear_response(body_pos: int, buf: bytearray) -> 'MutableKbClearResponse':
    """Decode MutableKbClearResponse from FlatBuffers bytes."""
    if not body_pos:
        return MutableKbClearResponse()
    return MutableKbClearResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        cleared_count=_u32(buf, body_pos, 1, 0),
    )


def _decode_mutable_kb_query_response(body_pos: int, buf: bytearray) -> 'MutableKbQueryResponse':
    """Decode MutableKbQueryResponse from FlatBuffers bytes."""
    if not body_pos:
        return MutableKbQueryResponse()
    return MutableKbQueryResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        hits=[_decode_mutable_kb_hit(_p, buf) for _p in _vector_of_tables(buf, body_pos, 1)],
    )


def _decode_mutable_kb_get_response(body_pos: int, buf: bytearray) -> 'MutableKbGetResponse':
    """Decode MutableKbGetResponse from FlatBuffers bytes."""
    if not body_pos:
        return MutableKbGetResponse()
    return MutableKbGetResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        found=_bool(buf, body_pos, 1, False),
        id=_string(buf, body_pos, 2),
        text=_string(buf, body_pos, 3),
        created_at_ms=_u64(buf, body_pos, 4, 0),
        updated_at_ms=_u64(buf, body_pos, 5, 0),
    )


def _decode_mutable_kb_list_response(body_pos: int, buf: bytearray) -> 'MutableKbListResponse':
    """Decode MutableKbListResponse from FlatBuffers bytes."""
    if not body_pos:
        return MutableKbListResponse()
    return MutableKbListResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        records=[_decode_mutable_kb_record(_p, buf) for _p in _vector_of_tables(buf, body_pos, 1)],
        next_offset=_u32(buf, body_pos, 2, 0),
        has_more=_bool(buf, body_pos, 3, False),
    )


def _decode_mutable_kb_stats_response(body_pos: int, buf: bytearray) -> 'MutableKbStatsResponse':
    """Decode MutableKbStatsResponse from FlatBuffers bytes."""
    if not body_pos:
        return MutableKbStatsResponse()
    return MutableKbStatsResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        live_count=_u32(buf, body_pos, 1, 0),
        tombstoned_count=_u32(buf, body_pos, 2, 0),
        slot_count=_u32(buf, body_pos, 3, 0),
        write_generation=_u64(buf, body_pos, 4, 0),
        bytes_estimate=_u64(buf, body_pos, 5, 0),
        materialized=_bool(buf, body_pos, 6, False),
    )


def _decode_import_mutable_kb_response(body_pos: int, buf: bytearray) -> 'ImportMutableKbResponse':
    """Decode ImportMutableKbResponse from FlatBuffers bytes."""
    if not body_pos:
        return ImportMutableKbResponse()
    return ImportMutableKbResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        name=_string(buf, body_pos, 1),
        warnings=_vector_of_strings(buf, body_pos, 2),
    )


def _decode_save_game_memory_response(body_pos: int, buf: bytearray) -> 'SaveGameMemoryResponse':
    """Decode SaveGameMemoryResponse from FlatBuffers bytes."""
    if not body_pos:
        return SaveGameMemoryResponse()
    return SaveGameMemoryResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        saved_at_ms=_u64(buf, body_pos, 1, 0),
        store_count=_u32(buf, body_pos, 2, 0),
    )


def _decode_load_game_memory_response(body_pos: int, buf: bytearray) -> 'LoadGameMemoryResponse':
    """Decode LoadGameMemoryResponse from FlatBuffers bytes."""
    if not body_pos:
        return LoadGameMemoryResponse()
    return LoadGameMemoryResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        store_count=_u32(buf, body_pos, 1, 0),
        warnings=_vector_of_strings(buf, body_pos, 2),
    )


def _decode_save_dialog_response(body_pos: int, buf: bytearray) -> 'SaveDialogResponse':
    """Decode SaveDialogResponse from FlatBuffers bytes."""
    if not body_pos:
        return SaveDialogResponse()
    return SaveDialogResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        agent_id=_u64(buf, body_pos, 1, 0),
        saved_at_ms=_u64(buf, body_pos, 2, 0),
    )


def _decode_load_dialog_response(body_pos: int, buf: bytearray) -> 'LoadDialogResponse':
    """Decode LoadDialogResponse from FlatBuffers bytes."""
    if not body_pos:
        return LoadDialogResponse()
    return LoadDialogResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        agent_id=_u64(buf, body_pos, 1, 0),
        interaction_count=_u32(buf, body_pos, 2, 0),
        warnings=_vector_of_strings(buf, body_pos, 3),
    )


def _decode_tts_viseme_frame(body_pos: int, buf: bytearray) -> 'TtsVisemeFrame':
    """Decode TtsVisemeFrame from FlatBuffers bytes."""
    if not body_pos:
        return TtsVisemeFrame()
    return TtsVisemeFrame(
        request_id=_u64(buf, body_pos, 0, 0),
        agent_id=_u64(buf, body_pos, 1, 0),
        node_name=_string(buf, body_pos, 2),
        events=_decode_viseme_event_list(_table(buf, body_pos, 3), buf),
    )


def _decode_import_lingotion_pack_response(body_pos: int, buf: bytearray) -> 'ImportLingotionPackResponse':
    """Decode ImportLingotionPackResponse from FlatBuffers bytes."""
    if not body_pos:
        return ImportLingotionPackResponse()
    return ImportLingotionPackResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        added_models=_vector_of_strings(buf, body_pos, 1),
    )


def _decode_get_lingotion_status_response(body_pos: int, buf: bytearray) -> 'GetLingotionStatusResponse':
    """Decode GetLingotionStatusResponse from FlatBuffers bytes."""
    if not body_pos:
        return GetLingotionStatusResponse()
    return GetLingotionStatusResponse(
        request_id=_u64(buf, body_pos, 0, 0),
        enabled=_bool(buf, body_pos, 1, False),
        available=_bool(buf, body_pos, 2, False),
        unavailable_reason=_string(buf, body_pos, 3),
        folder=_string(buf, body_pos, 4),
        licence=_u8(buf, body_pos, 5, 0),
        voice_count=_u32(buf, body_pos, 6, 0),
    )




# ── Encode functions (client → server) ───────────────────────────────────────

def encode_create_session_request(    request_id: int = 0,    game_name: Optional[str] = None,    locale: Optional[str] = None,    model_config: Optional[Any] = None,    client_runtime: Optional[str] = None,    client_platform: Optional[str] = None,) -> bytes:
    """Encode CreateSessionRequest → bytes."""
    b = flatbuffers.Builder(256)

    _game_name_off = b.CreateString(game_name) if game_name else 0
    _locale_off = b.CreateString(locale) if locale else 0
    _model_config_off = _encode_session_model_config_subtable(b, model_config) if model_config is not None else 0
    _client_runtime_off = b.CreateString(client_runtime) if client_runtime else 0
    _client_platform_off = b.CreateString(client_platform) if client_platform else 0
    b.StartObject(6)
    b.PrependUint64Slot(0, request_id, 0)
    if _game_name_off:
        b.PrependUOffsetTRelativeSlot(1, _game_name_off, 0)
    if _locale_off:
        b.PrependUOffsetTRelativeSlot(2, _locale_off, 0)
    if _model_config_off:
        b.PrependUOffsetTRelativeSlot(3, _model_config_off, 0)
    if _client_runtime_off:
        b.PrependUOffsetTRelativeSlot(4, _client_runtime_off, 0)
    if _client_platform_off:
        b.PrependUOffsetTRelativeSlot(5, _client_platform_off, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_CREATE_SESSION_REQUEST, req)


def encode_send_message_request(    request_id: int = 0,    agent_id: int = 0,    text: Optional[str] = None,) -> bytes:
    """Encode SendMessageRequest → bytes."""
    b = flatbuffers.Builder(256)


    _text_off = b.CreateString(text) if text else 0
    b.StartObject(3)
    b.PrependUint64Slot(0, request_id, 0)
    b.PrependUint64Slot(1, agent_id, 0)
    if _text_off:
        b.PrependUOffsetTRelativeSlot(2, _text_off, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_SEND_MESSAGE_REQUEST, req)


def encode_destroy_agent_request(    request_id: int = 0,    agent_id: int = 0,) -> bytes:
    """Encode DestroyAgentRequest → bytes."""
    b = flatbuffers.Builder(256)


    b.StartObject(2)
    b.PrependUint64Slot(0, request_id, 0)
    b.PrependUint64Slot(1, agent_id, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_DESTROY_AGENT_REQUEST, req)


def encode_list_models_request(    request_id: int = 0,) -> bytes:
    """Encode ListModelsRequest → bytes."""
    b = flatbuffers.Builder(256)

    b.StartObject(1)
    b.PrependUint64Slot(0, request_id, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_LIST_MODELS_REQUEST, req)


def encode_download_model_request(    request_id: int = 0,    model_name: Optional[str] = None,) -> bytes:
    """Encode DownloadModelRequest → bytes."""
    b = flatbuffers.Builder(256)

    _model_name_off = b.CreateString(model_name) if model_name else 0
    b.StartObject(2)
    b.PrependUint64Slot(0, request_id, 0)
    if _model_name_off:
        b.PrependUOffsetTRelativeSlot(1, _model_name_off, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_DOWNLOAD_MODEL_REQUEST, req)


def encode_create_string_storage_request(    request_id: int = 0,    name: Optional[str] = None,    kind: StringStorageKind = 0,    strings: Optional[Any] = None,    keys: Optional[Any] = None,    file_path: Optional[str] = None,) -> bytes:
    """Encode CreateStringStorageRequest → bytes."""
    b = flatbuffers.Builder(256)

    _name_off = b.CreateString(name) if name else 0

    _strings_offs = [b.CreateString(s) for s in (strings or [])]
    if _strings_offs:
        b.StartVector(4, len(_strings_offs), 4)
        for _o in reversed(_strings_offs):
            b.PrependUOffsetTRelative(_o)
        _strings_vec = b.EndVector(len(_strings_offs))
    else:
        _strings_vec = 0
    _keys_offs = [b.CreateString(s) for s in (keys or [])]
    if _keys_offs:
        b.StartVector(4, len(_keys_offs), 4)
        for _o in reversed(_keys_offs):
            b.PrependUOffsetTRelative(_o)
        _keys_vec = b.EndVector(len(_keys_offs))
    else:
        _keys_vec = 0
    _file_path_off = b.CreateString(file_path) if file_path else 0
    b.StartObject(6)
    b.PrependUint64Slot(0, request_id, 0)
    if _name_off:
        b.PrependUOffsetTRelativeSlot(1, _name_off, 0)
    b.PrependUint8Slot(2, kind, 0)
    if _strings_vec:
        b.PrependUOffsetTRelativeSlot(3, _strings_vec, 0)
    if _keys_vec:
        b.PrependUOffsetTRelativeSlot(4, _keys_vec, 0)
    if _file_path_off:
        b.PrependUOffsetTRelativeSlot(5, _file_path_off, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_CREATE_STRING_STORAGE_REQUEST, req)


def encode_destroy_string_storage_request(    request_id: int = 0,    name: Optional[str] = None,) -> bytes:
    """Encode DestroyStringStorageRequest → bytes."""
    b = flatbuffers.Builder(256)

    _name_off = b.CreateString(name) if name else 0
    b.StartObject(2)
    b.PrependUint64Slot(0, request_id, 0)
    if _name_off:
        b.PrependUOffsetTRelativeSlot(1, _name_off, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_DESTROY_STRING_STORAGE_REQUEST, req)


def encode_load_model_request(    request_id: int = 0,    model_name: Optional[str] = None,    placement: MemoryPlacement = 0,    placement_is_override: bool = False,) -> bytes:
    """Encode LoadModelRequest → bytes."""
    b = flatbuffers.Builder(256)

    _model_name_off = b.CreateString(model_name) if model_name else 0


    b.StartObject(4)
    b.PrependUint64Slot(0, request_id, 0)
    if _model_name_off:
        b.PrependUOffsetTRelativeSlot(1, _model_name_off, 0)
    b.PrependUint8Slot(2, placement, 0)
    b.PrependBoolSlot(3, placement_is_override, False)
    req = b.EndObject()
    return _finish_message(b, BODY_LOAD_MODEL_REQUEST, req)


def encode_unload_model_request(    request_id: int = 0,    model_name: Optional[str] = None,) -> bytes:
    """Encode UnloadModelRequest → bytes."""
    b = flatbuffers.Builder(256)

    _model_name_off = b.CreateString(model_name) if model_name else 0
    b.StartObject(2)
    b.PrependUint64Slot(0, request_id, 0)
    if _model_name_off:
        b.PrependUOffsetTRelativeSlot(1, _model_name_off, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_UNLOAD_MODEL_REQUEST, req)


def encode_create_embedded_string_storage_request(    request_id: int = 0,    name: Optional[str] = None,    config_path: Optional[str] = None,    strings: Optional[Any] = None,    embedding_model: Optional[str] = None,) -> bytes:
    """Encode CreateEmbeddedStringStorageRequest → bytes."""
    b = flatbuffers.Builder(256)

    _name_off = b.CreateString(name) if name else 0
    _config_path_off = b.CreateString(config_path) if config_path else 0
    _strings_offs = [b.CreateString(s) for s in (strings or [])]
    if _strings_offs:
        b.StartVector(4, len(_strings_offs), 4)
        for _o in reversed(_strings_offs):
            b.PrependUOffsetTRelative(_o)
        _strings_vec = b.EndVector(len(_strings_offs))
    else:
        _strings_vec = 0
    _embedding_model_off = b.CreateString(embedding_model) if embedding_model else 0
    b.StartObject(5)
    b.PrependUint64Slot(0, request_id, 0)
    if _name_off:
        b.PrependUOffsetTRelativeSlot(1, _name_off, 0)
    if _config_path_off:
        b.PrependUOffsetTRelativeSlot(2, _config_path_off, 0)
    if _strings_vec:
        b.PrependUOffsetTRelativeSlot(3, _strings_vec, 0)
    if _embedding_model_off:
        b.PrependUOffsetTRelativeSlot(4, _embedding_model_off, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_CREATE_EMBEDDED_STRING_STORAGE_REQUEST, req)


def encode_destroy_embedded_string_storage_request(    request_id: int = 0,    name: Optional[str] = None,) -> bytes:
    """Encode DestroyEmbeddedStringStorageRequest → bytes."""
    b = flatbuffers.Builder(256)

    _name_off = b.CreateString(name) if name else 0
    b.StartObject(2)
    b.PrependUint64Slot(0, request_id, 0)
    if _name_off:
        b.PrependUOffsetTRelativeSlot(1, _name_off, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_DESTROY_EMBEDDED_STRING_STORAGE_REQUEST, req)


def encode_create_voice_input_request(    request_id: int = 0,    model_name: Optional[str] = None,    input_format: Optional[Any] = None,    vad_threshold: float = 0.5,    vad_min_silence_ms: int = 1000,    vad_speech_pad_ms: int = 250,    hotwords_storage_path: Optional[str] = None,    hotwords_score: float = 1.5,) -> bytes:
    """Encode CreateVoiceInputRequest → bytes."""
    b = flatbuffers.Builder(256)

    _model_name_off = b.CreateString(model_name) if model_name else 0
    _input_format_off = _encode_wire_audio_format_subtable(b, input_format) if input_format is not None else 0



    _hotwords_storage_path_off = b.CreateString(hotwords_storage_path) if hotwords_storage_path else 0

    b.StartObject(8)
    b.PrependUint64Slot(0, request_id, 0)
    if _model_name_off:
        b.PrependUOffsetTRelativeSlot(1, _model_name_off, 0)
    if _input_format_off:
        b.PrependUOffsetTRelativeSlot(2, _input_format_off, 0)
    b.PrependFloat32Slot(3, vad_threshold, 0.5)
    b.PrependUint32Slot(4, vad_min_silence_ms, 1000)
    b.PrependUint32Slot(5, vad_speech_pad_ms, 250)
    if _hotwords_storage_path_off:
        b.PrependUOffsetTRelativeSlot(6, _hotwords_storage_path_off, 0)
    b.PrependFloat32Slot(7, hotwords_score, 1.5)
    req = b.EndObject()
    return _finish_message(b, BODY_CREATE_VOICE_INPUT_REQUEST, req)


def encode_begin_utterance_request(    request_id: int = 0,    voice_input_id: int = 0,    auto_finish_on_silence: bool = True,    max_utterance_ms: int = 60000,) -> bytes:
    """Encode BeginUtteranceRequest → bytes."""
    b = flatbuffers.Builder(256)




    b.StartObject(4)
    b.PrependUint64Slot(0, request_id, 0)
    b.PrependUint64Slot(1, voice_input_id, 0)
    b.PrependBoolSlot(2, auto_finish_on_silence, True)
    b.PrependUint32Slot(3, max_utterance_ms, 60000)
    req = b.EndObject()
    return _finish_message(b, BODY_BEGIN_UTTERANCE_REQUEST, req)


def encode_end_utterance_request(    request_id: int = 0,    voice_input_id: int = 0,) -> bytes:
    """Encode EndUtteranceRequest → bytes."""
    b = flatbuffers.Builder(256)


    b.StartObject(2)
    b.PrependUint64Slot(0, request_id, 0)
    b.PrependUint64Slot(1, voice_input_id, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_END_UTTERANCE_REQUEST, req)


def encode_cancel_utterance_request(    request_id: int = 0,    voice_input_id: int = 0,) -> bytes:
    """Encode CancelUtteranceRequest → bytes."""
    b = flatbuffers.Builder(256)


    b.StartObject(2)
    b.PrependUint64Slot(0, request_id, 0)
    b.PrependUint64Slot(1, voice_input_id, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_CANCEL_UTTERANCE_REQUEST, req)


def encode_destroy_voice_input_request(    request_id: int = 0,    voice_input_id: int = 0,) -> bytes:
    """Encode DestroyVoiceInputRequest → bytes."""
    b = flatbuffers.Builder(256)


    b.StartObject(2)
    b.PrependUint64Slot(0, request_id, 0)
    b.PrependUint64Slot(1, voice_input_id, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_DESTROY_VOICE_INPUT_REQUEST, req)


def encode_delete_model_request(    request_id: int = 0,    model_name: Optional[str] = None,) -> bytes:
    """Encode DeleteModelRequest → bytes."""
    b = flatbuffers.Builder(256)

    _model_name_off = b.CreateString(model_name) if model_name else 0
    b.StartObject(2)
    b.PrependUint64Slot(0, request_id, 0)
    if _model_name_off:
        b.PrependUOffsetTRelativeSlot(1, _model_name_off, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_DELETE_MODEL_REQUEST, req)


def encode_debug_command_request(    request_id: int = 0,    command: Optional[str] = None,    payload: Optional[str] = None,) -> bytes:
    """Encode DebugCommandRequest → bytes."""
    b = flatbuffers.Builder(256)

    _command_off = b.CreateString(command) if command else 0
    _payload_off = b.CreateString(payload) if payload else 0
    b.StartObject(3)
    b.PrependUint64Slot(0, request_id, 0)
    if _command_off:
        b.PrependUOffsetTRelativeSlot(1, _command_off, 0)
    if _payload_off:
        b.PrependUOffsetTRelativeSlot(2, _payload_off, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_DEBUG_COMMAND_REQUEST, req)


def encode_cancel_request(    request_id: int = 0,    agent_id: int = 0,    mode: CancelMode = 0,) -> bytes:
    """Encode CancelRequest → bytes."""
    b = flatbuffers.Builder(256)



    b.StartObject(3)
    b.PrependUint64Slot(0, request_id, 0)
    b.PrependUint64Slot(1, agent_id, 0)
    b.PrependUint8Slot(2, mode, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_CANCEL_REQUEST, req)


def encode_get_agent_variables_request(    request_id: int = 0,    agent_id: int = 0,    names: Optional[Any] = None,) -> bytes:
    """Encode GetAgentVariablesRequest → bytes."""
    b = flatbuffers.Builder(256)


    _names_offs = [b.CreateString(s) for s in (names or [])]
    if _names_offs:
        b.StartVector(4, len(_names_offs), 4)
        for _o in reversed(_names_offs):
            b.PrependUOffsetTRelative(_o)
        _names_vec = b.EndVector(len(_names_offs))
    else:
        _names_vec = 0
    b.StartObject(3)
    b.PrependUint64Slot(0, request_id, 0)
    b.PrependUint64Slot(1, agent_id, 0)
    if _names_vec:
        b.PrependUOffsetTRelativeSlot(2, _names_vec, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_GET_AGENT_VARIABLES_REQUEST, req)


def encode_prefill_agent_kv_cache_request(    request_id: int = 0,    agent_id: int = 0,) -> bytes:
    """Encode PrefillAgentKvCacheRequest → bytes."""
    b = flatbuffers.Builder(256)


    b.StartObject(2)
    b.PrependUint64Slot(0, request_id, 0)
    b.PrependUint64Slot(1, agent_id, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_PREFILL_AGENT_KV_CACHE_REQUEST, req)


def encode_evict_agent_kv_cache_request(    request_id: int = 0,    agent_id: int = 0,) -> bytes:
    """Encode EvictAgentKvCacheRequest → bytes."""
    b = flatbuffers.Builder(256)


    b.StartObject(2)
    b.PrependUint64Slot(0, request_id, 0)
    b.PrependUint64Slot(1, agent_id, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_EVICT_AGENT_KV_CACHE_REQUEST, req)


def encode_get_agent_kv_cache_status_request(    request_id: int = 0,    agent_id: int = 0,) -> bytes:
    """Encode GetAgentKvCacheStatusRequest → bytes."""
    b = flatbuffers.Builder(256)


    b.StartObject(2)
    b.PrependUint64Slot(0, request_id, 0)
    b.PrependUint64Slot(1, agent_id, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_GET_AGENT_KV_CACHE_STATUS_REQUEST, req)


def encode_remove_interactions_from_end_request(    request_id: int = 0,    agent_id: int = 0,    count: int = 0,) -> bytes:
    """Encode RemoveInteractionsFromEndRequest → bytes."""
    b = flatbuffers.Builder(256)



    b.StartObject(3)
    b.PrependUint64Slot(0, request_id, 0)
    b.PrependUint64Slot(1, agent_id, 0)
    b.PrependUint32Slot(2, count, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_REMOVE_INTERACTIONS_FROM_END_REQUEST, req)


def encode_set_inference_throttle(    throttle: float = 0.0,) -> bytes:
    """Encode SetInferenceThrottle → bytes."""
    b = flatbuffers.Builder(256)

    b.StartObject(1)
    b.PrependFloat32Slot(0, throttle, 0.0)
    req = b.EndObject()
    return _finish_message(b, BODY_SET_INFERENCE_THROTTLE, req)


def encode_set_session_locale_request(    request_id: int = 0,    locale: Optional[str] = None,) -> bytes:
    """Encode SetSessionLocaleRequest → bytes."""
    b = flatbuffers.Builder(256)

    _locale_off = b.CreateString(locale) if locale else 0
    b.StartObject(2)
    b.PrependUint64Slot(0, request_id, 0)
    if _locale_off:
        b.PrependUOffsetTRelativeSlot(1, _locale_off, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_SET_SESSION_LOCALE_REQUEST, req)


def encode_export_dialog_request(    request_id: int = 0,    agent_id: int = 0,) -> bytes:
    """Encode ExportDialogRequest → bytes."""
    b = flatbuffers.Builder(256)


    b.StartObject(2)
    b.PrependUint64Slot(0, request_id, 0)
    b.PrependUint64Slot(1, agent_id, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_EXPORT_DIALOG_REQUEST, req)


def encode_get_memory_consumption_request(    request_id: int = 0,) -> bytes:
    """Encode GetMemoryConsumptionRequest → bytes."""
    b = flatbuffers.Builder(256)

    b.StartObject(1)
    b.PrependUint64Slot(0, request_id, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_GET_MEMORY_CONSUMPTION_REQUEST, req)


def encode_ensure_mutable_kb_request(    request_id: int = 0,    name: str = "",    schema: str = "",) -> bytes:
    """Encode EnsureMutableKbRequest → bytes."""
    b = flatbuffers.Builder(256)

    _name_off = b.CreateString(name) if name else 0
    _schema_off = b.CreateString(schema) if schema else 0
    b.StartObject(3)
    b.PrependUint64Slot(0, request_id, 0)
    if _name_off:
        b.PrependUOffsetTRelativeSlot(1, _name_off, 0)
    if _schema_off:
        b.PrependUOffsetTRelativeSlot(2, _schema_off, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_ENSURE_MUTABLE_KB_REQUEST, req)


def encode_enumerate_mutable_kbs_request(    request_id: int = 0,) -> bytes:
    """Encode EnumerateMutableKbsRequest → bytes."""
    b = flatbuffers.Builder(256)

    b.StartObject(1)
    b.PrependUint64Slot(0, request_id, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_ENUMERATE_MUTABLE_KBS_REQUEST, req)


def encode_mutable_kb_write_request(    request_id: int = 0,    name: str = "",    schema: str = "",    records: Optional[Any] = None,) -> bytes:
    """Encode MutableKbWriteRequest → bytes."""
    b = flatbuffers.Builder(256)

    _name_off = b.CreateString(name) if name else 0
    _schema_off = b.CreateString(schema) if schema else 0
    _records_elem_offs = [_encode_mutable_kb_upsert_subtable(b, _e) for _e in (records or [])]
    if _records_elem_offs:
        b.StartVector(4, len(_records_elem_offs), 4)
        for _o in reversed(_records_elem_offs):
            b.PrependUOffsetTRelative(_o)
        _records_vec = b.EndVector(len(_records_elem_offs))
    else:
        _records_vec = 0
    b.StartObject(4)
    b.PrependUint64Slot(0, request_id, 0)
    if _name_off:
        b.PrependUOffsetTRelativeSlot(1, _name_off, 0)
    if _schema_off:
        b.PrependUOffsetTRelativeSlot(2, _schema_off, 0)
    if _records_vec:
        b.PrependUOffsetTRelativeSlot(3, _records_vec, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_MUTABLE_KB_WRITE_REQUEST, req)


def encode_mutable_kb_delete_request(    request_id: int = 0,    name: str = "",    ids: Optional[Any] = None,) -> bytes:
    """Encode MutableKbDeleteRequest → bytes."""
    b = flatbuffers.Builder(256)

    _name_off = b.CreateString(name) if name else 0
    _ids_offs = [b.CreateString(s) for s in (ids or [])]
    if _ids_offs:
        b.StartVector(4, len(_ids_offs), 4)
        for _o in reversed(_ids_offs):
            b.PrependUOffsetTRelative(_o)
        _ids_vec = b.EndVector(len(_ids_offs))
    else:
        _ids_vec = 0
    b.StartObject(3)
    b.PrependUint64Slot(0, request_id, 0)
    if _name_off:
        b.PrependUOffsetTRelativeSlot(1, _name_off, 0)
    if _ids_vec:
        b.PrependUOffsetTRelativeSlot(2, _ids_vec, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_MUTABLE_KB_DELETE_REQUEST, req)


def encode_mutable_kb_clear_request(    request_id: int = 0,    name: str = "",) -> bytes:
    """Encode MutableKbClearRequest → bytes."""
    b = flatbuffers.Builder(256)

    _name_off = b.CreateString(name) if name else 0
    b.StartObject(2)
    b.PrependUint64Slot(0, request_id, 0)
    if _name_off:
        b.PrependUOffsetTRelativeSlot(1, _name_off, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_MUTABLE_KB_CLEAR_REQUEST, req)


def encode_mutable_kb_query_request(    request_id: int = 0,    name: str = "",    query_text: Optional[str] = None,    top_k: int = 4,    retrieval_mode: RetrievalMode = 0,) -> bytes:
    """Encode MutableKbQueryRequest → bytes."""
    b = flatbuffers.Builder(256)

    _name_off = b.CreateString(name) if name else 0
    _query_text_off = b.CreateString(query_text) if query_text else 0


    b.StartObject(5)
    b.PrependUint64Slot(0, request_id, 0)
    if _name_off:
        b.PrependUOffsetTRelativeSlot(1, _name_off, 0)
    if _query_text_off:
        b.PrependUOffsetTRelativeSlot(2, _query_text_off, 0)
    b.PrependUint32Slot(3, top_k, 4)
    b.PrependUint8Slot(4, retrieval_mode, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_MUTABLE_KB_QUERY_REQUEST, req)


def encode_mutable_kb_get_request(    request_id: int = 0,    name: str = "",    id: str = "",) -> bytes:
    """Encode MutableKbGetRequest → bytes."""
    b = flatbuffers.Builder(256)

    _name_off = b.CreateString(name) if name else 0
    _id_off = b.CreateString(id) if id else 0
    b.StartObject(3)
    b.PrependUint64Slot(0, request_id, 0)
    if _name_off:
        b.PrependUOffsetTRelativeSlot(1, _name_off, 0)
    if _id_off:
        b.PrependUOffsetTRelativeSlot(2, _id_off, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_MUTABLE_KB_GET_REQUEST, req)


def encode_mutable_kb_list_request(    request_id: int = 0,    name: str = "",    offset: int = 0,    limit: int = 50,) -> bytes:
    """Encode MutableKbListRequest → bytes."""
    b = flatbuffers.Builder(256)

    _name_off = b.CreateString(name) if name else 0


    b.StartObject(4)
    b.PrependUint64Slot(0, request_id, 0)
    if _name_off:
        b.PrependUOffsetTRelativeSlot(1, _name_off, 0)
    b.PrependUint32Slot(2, offset, 0)
    b.PrependUint32Slot(3, limit, 50)
    req = b.EndObject()
    return _finish_message(b, BODY_MUTABLE_KB_LIST_REQUEST, req)


def encode_mutable_kb_stats_request(    request_id: int = 0,    name: str = "",) -> bytes:
    """Encode MutableKbStatsRequest → bytes."""
    b = flatbuffers.Builder(256)

    _name_off = b.CreateString(name) if name else 0
    b.StartObject(2)
    b.PrependUint64Slot(0, request_id, 0)
    if _name_off:
        b.PrependUOffsetTRelativeSlot(1, _name_off, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_MUTABLE_KB_STATS_REQUEST, req)


def encode_export_mutable_kb_request(    request_id: int = 0,    name: str = "",) -> bytes:
    """Encode ExportMutableKbRequest → bytes."""
    b = flatbuffers.Builder(256)

    _name_off = b.CreateString(name) if name else 0
    b.StartObject(2)
    b.PrependUint64Slot(0, request_id, 0)
    if _name_off:
        b.PrependUOffsetTRelativeSlot(1, _name_off, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_EXPORT_MUTABLE_KB_REQUEST, req)


def encode_save_game_memory_request(    request_id: int = 0,    path: str = "",    save_id: str = "",) -> bytes:
    """Encode SaveGameMemoryRequest → bytes."""
    b = flatbuffers.Builder(256)

    _path_off = b.CreateString(path) if path else 0
    _save_id_off = b.CreateString(save_id) if save_id else 0
    b.StartObject(3)
    b.PrependUint64Slot(0, request_id, 0)
    if _path_off:
        b.PrependUOffsetTRelativeSlot(1, _path_off, 0)
    if _save_id_off:
        b.PrependUOffsetTRelativeSlot(2, _save_id_off, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_SAVE_GAME_MEMORY_REQUEST, req)


def encode_load_game_memory_request(    request_id: int = 0,    path: str = "",    compatibility: MutableKbCompatibility = 0,    embed_timing: MutableKbEmbedTiming = 0,) -> bytes:
    """Encode LoadGameMemoryRequest → bytes."""
    b = flatbuffers.Builder(256)

    _path_off = b.CreateString(path) if path else 0


    b.StartObject(4)
    b.PrependUint64Slot(0, request_id, 0)
    if _path_off:
        b.PrependUOffsetTRelativeSlot(1, _path_off, 0)
    b.PrependUint8Slot(2, compatibility, 0)
    b.PrependUint8Slot(3, embed_timing, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_LOAD_GAME_MEMORY_REQUEST, req)


def encode_save_dialog_request(    request_id: int = 0,    agent_id: int = 0,    path: str = "",    save_id: str = "",) -> bytes:
    """Encode SaveDialogRequest → bytes."""
    b = flatbuffers.Builder(256)


    _path_off = b.CreateString(path) if path else 0
    _save_id_off = b.CreateString(save_id) if save_id else 0
    b.StartObject(4)
    b.PrependUint64Slot(0, request_id, 0)
    b.PrependUint64Slot(1, agent_id, 0)
    if _path_off:
        b.PrependUOffsetTRelativeSlot(2, _path_off, 0)
    if _save_id_off:
        b.PrependUOffsetTRelativeSlot(3, _save_id_off, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_SAVE_DIALOG_REQUEST, req)


def encode_load_dialog_request(    request_id: int = 0,    agent_id: int = 0,    path: str = "",    compatibility: DialogCompatibility = 0,) -> bytes:
    """Encode LoadDialogRequest → bytes."""
    b = flatbuffers.Builder(256)


    _path_off = b.CreateString(path) if path else 0

    b.StartObject(4)
    b.PrependUint64Slot(0, request_id, 0)
    b.PrependUint64Slot(1, agent_id, 0)
    if _path_off:
        b.PrependUOffsetTRelativeSlot(2, _path_off, 0)
    b.PrependUint8Slot(3, compatibility, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_LOAD_DIALOG_REQUEST, req)


def encode_set_agent_voice_request(    request_id: int = 0,    agent_id: int = 0,    voice: Optional[Any] = None,) -> bytes:
    """Encode SetAgentVoiceRequest → bytes."""
    b = flatbuffers.Builder(256)


    _voice_off = _encode_voice_profile_subtable(b, voice) if voice is not None else 0
    b.StartObject(3)
    b.PrependUint64Slot(0, request_id, 0)
    b.PrependUint64Slot(1, agent_id, 0)
    if _voice_off:
        b.PrependUOffsetTRelativeSlot(2, _voice_off, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_SET_AGENT_VOICE_REQUEST, req)


def encode_set_agent_delivery_mode_request(    request_id: int = 0,    agent_id: int = 0,    mode: Optional[str] = None,    intensity: float = 1.0,) -> bytes:
    """Encode SetAgentDeliveryModeRequest → bytes."""
    b = flatbuffers.Builder(256)


    _mode_off = b.CreateString(mode) if mode else 0

    b.StartObject(4)
    b.PrependUint64Slot(0, request_id, 0)
    b.PrependUint64Slot(1, agent_id, 0)
    if _mode_off:
        b.PrependUOffsetTRelativeSlot(2, _mode_off, 0)
    b.PrependFloat32Slot(3, intensity, 1.0)
    req = b.EndObject()
    return _finish_message(b, BODY_SET_AGENT_DELIVERY_MODE_REQUEST, req)


def encode_import_lingotion_pack_request(    request_id: int = 0,    pack_path: str = "",) -> bytes:
    """Encode ImportLingotionPackRequest → bytes."""
    b = flatbuffers.Builder(256)

    _pack_path_off = b.CreateString(pack_path) if pack_path else 0
    b.StartObject(2)
    b.PrependUint64Slot(0, request_id, 0)
    if _pack_path_off:
        b.PrependUOffsetTRelativeSlot(1, _pack_path_off, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_IMPORT_LINGOTION_PACK_REQUEST, req)


def encode_get_lingotion_status_request(    request_id: int = 0,) -> bytes:
    """Encode GetLingotionStatusRequest → bytes."""
    b = flatbuffers.Builder(256)

    b.StartObject(1)
    b.PrependUint64Slot(0, request_id, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_GET_LINGOTION_STATUS_REQUEST, req)


