"""FlatBuffers encode/decode for the Tryll wire protocol.

Generated codecs are required. Non-manual messages are encoded and decoded by
``tryll_client._generated.codec_gen``. This module keeps the manual tables
(nested unions, raw PCM, snapshot blobs) and the public names that wrap them.
"""

from __future__ import annotations

import dataclasses
import struct
from dataclasses import dataclass
from typing import Any, Optional, TYPE_CHECKING

import flatbuffers

from tryll_client._generated import codec_gen as _codec_gen
from tryll_client._generated import messages_dataclasses as _dc_mod  # noqa: F401
from tryll_client._generated.message_body_consts import *  # noqa: F401,F403

if TYPE_CHECKING:
    from tryll_client.graph import GraphDescription

# ── DecodedMessage ────────────────────────────────────────────────────────────


@dataclass
class DecodedMessage:
    """A decoded Tryll wire frame.

    Attributes:
        body_type: The ``MessageBody`` union discriminant (one of the BODY_*
                   constants from ``message_body_consts``).
        body:      Typed dataclass from the generated codec, or ``None`` for a
                   manual table (read ``fields`` instead).

    The ``.fields`` property always returns a plain dict for backward
    compatibility with existing callers.
    """
    body_type: int
    body: Optional[Any]
    _fields_dict: Optional[dict] = dataclasses.field(default=None, repr=False)

    @property
    def fields(self) -> dict:
        if self._fields_dict is not None:
            return self._fields_dict
        if self.body is not None and dataclasses.is_dataclass(self.body):
            try:
                d = dataclasses.asdict(self.body)
                # Rename huggingface_repo → hf_repo expected by ModelInfo
                if self.body_type == BODY_LIST_MODELS_RESPONSE:
                    models = d.get('models', [])
                    for m in models:
                        if 'huggingface_repo' in m:
                            m['hf_repo'] = m.pop('huggingface_repo')
                return d
            except Exception:
                pass
        return {}


# ── VariableValue / VariableOp wire constants ────────────────────────────────
# Mirror Tryll.VariableValue / Tryll.VariableOp (schema-generated enum classes) —
# duplicated here rather than imported so this module stays self-contained
# before codegen has run. Keep in sync with tryll/schema/messages.fbs.

VARIABLE_VALUE_INT = 1
VARIABLE_VALUE_FLOAT = 2
VARIABLE_VALUE_STRING = 3
VARIABLE_VALUE_BOOL = 4
VARIABLE_VALUE_STRING_SET = 5

VARIABLE_OP_ASSIGN = 0
VARIABLE_OP_ADD_TO_SET = 1
VARIABLE_OP_REMOVE_FROM_SET = 2
VARIABLE_OP_RESET = 3


# ── Low-level struct-based decode helpers ─────────────────────────────────────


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


def _u16(buf: bytearray, tab_pos: int, field_idx: int) -> int:
    pos = _field_pos(buf, tab_pos, field_idx)
    return struct.unpack_from('<H', buf, pos)[0] if pos else 0


def _u32(buf: bytearray, tab_pos: int, field_idx: int) -> int:
    pos = _field_pos(buf, tab_pos, field_idx)
    return struct.unpack_from('<I', buf, pos)[0] if pos else 0


def _i32(buf: bytearray, tab_pos: int, field_idx: int, default: int = 0) -> int:
    pos = _field_pos(buf, tab_pos, field_idx)
    return struct.unpack_from('<i', buf, pos)[0] if pos else default


def _u64(buf: bytearray, tab_pos: int, field_idx: int) -> int:
    pos = _field_pos(buf, tab_pos, field_idx)
    return struct.unpack_from('<Q', buf, pos)[0] if pos else 0


def _i64(buf: bytearray, tab_pos: int, field_idx: int) -> int:
    pos = _field_pos(buf, tab_pos, field_idx)
    return struct.unpack_from('<q', buf, pos)[0] if pos else 0


def _bool(buf: bytearray, tab_pos: int, field_idx: int, default: bool = False) -> bool:
    pos = _field_pos(buf, tab_pos, field_idx)
    return bool(struct.unpack_from('<B', buf, pos)[0]) if pos else default


def _float32(buf: bytearray, tab_pos: int, field_idx: int) -> float:
    pos = _field_pos(buf, tab_pos, field_idx)
    return struct.unpack_from('<f', buf, pos)[0] if pos else 0.0


def _f64(buf: bytearray, tab_pos: int, field_idx: int) -> float:
    pos = _field_pos(buf, tab_pos, field_idx)
    return struct.unpack_from('<d', buf, pos)[0] if pos else 0.0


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


def _byte_vector(buf: bytearray, tab_pos: int, field_idx: int) -> memoryview:
    """Return a zero-copy memoryview over a `[uint8]` vector field, or an empty view."""
    pos = _field_pos(buf, tab_pos, field_idx)
    if not pos:
        return memoryview(b'')
    vec_pos = pos + struct.unpack_from('<I', buf, pos)[0]
    count = struct.unpack_from('<I', buf, vec_pos)[0]
    return memoryview(buf)[vec_pos + 4: vec_pos + 4 + count]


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


def _string_vector(buf: bytearray, tab_pos: int, field_idx: int) -> list[str]:
    """Decode a `[string]` vector field into a list[str]."""
    result: list[str] = []
    for str_pos in _vector_of_tables(buf, tab_pos, field_idx):
        length = struct.unpack_from('<I', buf, str_pos)[0]
        start = str_pos + 4
        end = start + length
        result.append(_decode_utf8_wire_bytes(buf[start:end]))
    return result


# ── Encode helper ─────────────────────────────────────────────────────────────


def _finish_message(b: flatbuffers.Builder, body_type: int, body_offset: int) -> bytes:
    b.StartObject(2)
    b.PrependUint8Slot(0, body_type, 0)
    b.PrependUOffsetTRelativeSlot(1, body_offset, 0)
    msg = b.EndObject()
    b.Finish(msg)
    return bytes(b.Output())


def _str_vec(b: flatbuffers.Builder, strings: list[str]) -> int:
    """Pre-encode a list[str] as a FlatBuffers vector of strings offset."""
    offs = [b.CreateString(s) for s in strings]
    b.StartVector(4, len(offs), 4)
    for o in reversed(offs):
        b.PrependUOffsetTRelative(o)
    return b.EndVector(len(offs))


def _encode_variable_value(b: flatbuffers.Builder, value_type: int, value: Any) -> int:
    """Build the `VariableValue` union member table for *value_type* and return its offset.

    *value_type* is one of the VARIABLE_VALUE_* constants.
    """
    if value_type == VARIABLE_VALUE_INT:
        b.StartObject(1)
        b.PrependInt64Slot(0, int(value), 0)
        return b.EndObject()
    if value_type == VARIABLE_VALUE_FLOAT:
        b.StartObject(1)
        b.PrependFloat64Slot(0, float(value), 0.0)
        return b.EndObject()
    if value_type == VARIABLE_VALUE_STRING:
        str_off = b.CreateString(value)
        b.StartObject(1)
        b.PrependUOffsetTRelativeSlot(0, str_off, 0)
        return b.EndObject()
    if value_type == VARIABLE_VALUE_BOOL:
        b.StartObject(1)
        b.PrependBoolSlot(0, bool(value), False)
        return b.EndObject()
    if value_type == VARIABLE_VALUE_STRING_SET:
        vec_off = _str_vec(b, list(value))
        b.StartObject(1)
        b.PrependUOffsetTRelativeSlot(0, vec_off, 0)
        return b.EndObject()
    raise ValueError(f'unknown VariableValue type tag: {value_type}')


def _encode_agent_variable(
    b: flatbuffers.Builder,
    name: str,
    value_type: int,
    value: Any,
    allow_output_substitution: bool = False,
) -> int:
    """Build one `AgentVariable` table and return its offset."""
    value_off = _encode_variable_value(b, value_type, value)
    name_off = b.CreateString(name)
    b.StartObject(4)
    b.PrependUOffsetTRelativeSlot(0, name_off, 0)
    b.PrependUint8Slot(1, value_type, 0)
    b.PrependUOffsetTRelativeSlot(2, value_off, 0)
    b.PrependBoolSlot(3, allow_output_substitution, False)
    return b.EndObject()


# ── Top-level decode ──────────────────────────────────────────────────────────


def decode(data: bytes | bytearray) -> DecodedMessage:
    """Decode a FlatBuffers Message frame into a DecodedMessage."""
    buf = bytearray(data)
    msg_pos = struct.unpack_from('<I', buf, 0)[0]

    body_type = _u8(buf, msg_pos, 0)   # Message.body_type (slot 0)
    body_pos = _table(buf, msg_pos, 1)  # Message.body (slot 1)

    if body_pos == 0:
        return DecodedMessage(body_type, None, {})

    snake = _body_type_to_snake(body_type)
    fn = getattr(_codec_gen, f'_decode_{snake}', None) if snake else None
    if fn is not None:
        return DecodedMessage(body_type, fn(body_pos, buf))
    if body_type == BODY_NODE_EVENT:
        return _decode_node_event_msg(body_type, body_pos, buf)
    if body_type == BODY_LIST_MODELS_RESPONSE:
        return _decode_list_models_response_msg(body_type, body_pos, buf)
    fields_fn = _MANUAL_FIELD_DECODERS.get(body_type)
    if fields_fn is not None:
        return DecodedMessage(body_type, None, fields_fn(body_pos, buf))
    return DecodedMessage(body_type, None, {})


# ── Body-type → snake_case name mapping ──────────────────────────────────────


_BODY_SNAKE: dict[int, str] = {}


def _body_type_to_snake(body_type: int) -> str:
    if not _BODY_SNAKE:
        import re
        gvars = globals()
        for k, v in gvars.items():
            if k.startswith('BODY_') and isinstance(v, int) and v != 0:
                snake = re.sub(r'([A-Z]+)([A-Z][a-z])', r'\1_\2',
                               re.sub(r'([a-z\d])([A-Z])', r'\1_\2',
                                      k[5:])).lower()
                _BODY_SNAKE[v] = snake
    return _BODY_SNAKE.get(body_type, '')



def _decode_export_dialog_response(pos: int, buf: bytearray) -> dict:
    from tryll_client.dialog_snapshot import decode_persisted_dialog_snapshot
    snapshot_pos = _table(buf, pos, 2)
    result = {
        'request_id': _u64(buf, pos, 0),
        'agent_id': _u64(buf, pos, 1),
    }
    if snapshot_pos:
        result['snapshot'] = decode_persisted_dialog_snapshot(buf, snapshot_pos)
    return result



def _decode_export_mutable_kb_response(pos: int, buf: bytearray) -> dict:
    from tryll_client.mkb_snapshot import decode_persisted_mutable_kb
    snapshot_pos = _table(buf, pos, 1)
    result = {'request_id': _u64(buf, pos, 0)}
    if snapshot_pos:
        result['snapshot'] = decode_persisted_mutable_kb(buf, snapshot_pos)
    return result


def _decode_tts_audio_format_frame(pos: int, buf: bytearray) -> dict:
    # TtsAudioFormatFrame: request_id (0), agent_id (1), format (2, WireAudioFormat
    # table → sample_rate u32/0, channels u16/1, bits_per_sample u16/2), node_name
    # (3, string — producing node's name, multi-sender attribution). Flattened so
    # client handlers read sample_rate/channels/bits_per_sample/node_name directly.
    # (codec:"manual" — not emitted by codec_gen; decoded inline here.)
    fmt_pos = _table(buf, pos, 2)
    return {
        'request_id':      _u64(buf, pos, 0),
        'agent_id':        _u64(buf, pos, 1),
        'sample_rate':     _u32(buf, fmt_pos, 0) if fmt_pos else 0,
        'channels':        _u16(buf, fmt_pos, 1) if fmt_pos else 0,
        'bits_per_sample': _u16(buf, fmt_pos, 2) if fmt_pos else 0,
        'node_name':       _string(buf, pos, 3),
    }


def _decode_variable_value(value_type: int, pos: int, buf: bytearray) -> Any:
    if value_type == VARIABLE_VALUE_INT:
        return _i64(buf, pos, 0)
    if value_type == VARIABLE_VALUE_FLOAT:
        return _f64(buf, pos, 0)
    if value_type == VARIABLE_VALUE_STRING:
        return _string(buf, pos, 0)
    if value_type == VARIABLE_VALUE_BOOL:
        return _bool(buf, pos, 0)
    if value_type == VARIABLE_VALUE_STRING_SET:
        return _string_vector(buf, pos, 0)
    return None


def _decode_agent_variable(tab_pos: int, buf: bytearray) -> dict:
    value_type = _u8(buf, tab_pos, 1)
    value_pos = _table(buf, tab_pos, 2)
    return {
        'name': _string(buf, tab_pos, 0),
        'value_type': value_type,
        'value': _decode_variable_value(value_type, value_pos, buf) if value_pos else None,
    }


def _decode_get_agent_variables_response(pos: int, buf: bytearray) -> dict:
    variable_positions = _vector_of_tables(buf, pos, 1)
    return {
        'request_id': _u64(buf, pos, 0),
        'variables': [_decode_agent_variable(vp, buf) for vp in variable_positions],
    }


def _decode_tts_audio_frame(pos: int, buf: bytearray) -> dict:
    # TtsAudioFrame: request_id (0), agent_id (1), pcm ([u8] slot 2), node_name
    # (3, string — producing node's name, multi-sender attribution). The pcm
    # memoryview is zero-copy over the wire buffer — callers needing to outlive
    # dispatch must copy (e.g. bytes(pcm)). (codec:"manual" — decoded inline here.)
    return {
        'request_id': _u64(buf, pos, 0),
        'agent_id':   _u64(buf, pos, 1),
        'pcm':        _byte_vector(buf, pos, 2),
        'node_name':  _string(buf, pos, 3),
    }




def _decode_node_event_msg(body_type: int, body_pos: int, buf: bytearray) -> DecodedMessage:
    kv_positions = _vector_of_tables(buf, body_pos, 4)
    kv_pairs: list[tuple[str, str]] = [
        (_string(buf, kp, 0), _string(buf, kp, 1))
        for kp in kv_positions
    ]
    fields = {
        'request_id': _u64(buf, body_pos, 0),
        'agent_id': _u64(buf, body_pos, 1),
        'node_name': _string(buf, body_pos, 2),
        'event_type': _string(buf, body_pos, 3),
        'kv_pairs': kv_pairs,
    }
    return DecodedMessage(body_type, None, fields)


def _decode_tts_capabilities(tab_pos: int, buf: bytearray) -> dict | None:
    if not tab_pos:
        return None
    presets = [
        {
            'id': _string(buf, pp, 0),
            'label': _string(buf, pp, 1),
            'description': _string(buf, pp, 2),
        }
        for pp in _vector_of_tables(buf, tab_pos, 5)
    ]
    tags = [
        {
            'token': _string(buf, tp, 0),
            'kind': _string(buf, tp, 1),
            'verification': _string(buf, tp, 2),
        }
        for tp in _vector_of_tables(buf, tab_pos, 6)
    ]
    return {
        'voice_description': _bool(buf, tab_pos, 0),
        'delivery_instruction': _bool(buf, tab_pos, 1),
        'reference_voice': _bool(buf, tab_pos, 2),
        'speed': _bool(buf, tab_pos, 3),
        'language_per_call': _bool(buf, tab_pos, 4),
        'voice_presets': presets,
        'inline_tags': tags,
        'expressiveness': _bool(buf, tab_pos, 7),
        'num_speakers': _i32(buf, tab_pos, 8, 0),
        'loudness': _bool(buf, tab_pos, 9),
        'emotions': [
            {'name': _string(buf, ep, 0), 'guide': _string(buf, ep, 1)}
            for ep in _vector_of_tables(buf, tab_pos, 10)
        ],
    }


def _decode_model_sampling(tab_pos: int, buf: bytearray) -> dict | None:
    # ModelSampling: the catalog's recommended sampling for a model. The
    # server writes all nine fields; a field equal to its schema default (0)
    # is left out of the buffer and reads back as 0.
    if not tab_pos:
        return None
    return {
        'temperature': _float32(buf, tab_pos, 0),
        'top_p': _float32(buf, tab_pos, 1),
        'top_k': _i32(buf, tab_pos, 2),
        'min_p': _float32(buf, tab_pos, 3),
        'max_tokens': _i32(buf, tab_pos, 4),
        'seed': _u32(buf, tab_pos, 5),
        'repeat_penalty': _float32(buf, tab_pos, 6),
        'presence_penalty': _float32(buf, tab_pos, 7),
        'frequency_penalty': _float32(buf, tab_pos, 8),
    }


def _decode_list_models_response_msg(body_type: int, body_pos: int, buf: bytearray) -> DecodedMessage:
    model_positions = _vector_of_tables(buf, body_pos, 1)
    models = []
    for mp in model_positions:
        dependencies = [
            {
                'id': _string(buf, dp, 0),
                'role': _string(buf, dp, 1),
                'status': _u8(buf, dp, 2),
                'size_bytes': _u64(buf, dp, 3),
                'folder': _string(buf, dp, 4),
                'local_path': _string(buf, dp, 5),
                'failure_reason': _string(buf, dp, 6),
            }
            for dp in _vector_of_tables(buf, mp, 14)
        ]
        models.append({
            'name': _string(buf, mp, 0),
            'status': _u8(buf, mp, 1),
            'hf_repo': _string(buf, mp, 2),
            'size_bytes': _u64(buf, mp, 3),
            # "language" | "embedding" | "stt" | "tts" | "vad".
            'model_type': _string(buf, mp, 4),
            # Resolved engine name, e.g. "llama-cpp" | "sherpa-onnx".
            'engine': _string(buf, mp, 5),
            # "public" | "experimental" | "internal" | "".
            'audience': _string(buf, mp, 6),
            # Slot 7 is tool_call_format: deprecated, always empty, not read.
            # Context window in tokens; 0 == engine default.
            'context_size': _i32(buf, mp, 8),
            'files': _vector_of_strings(buf, mp, 9),
            # None when the model has no explicit defaults.
            'default_sampling': _decode_model_sampling(_table(buf, mp, 10), buf),
            # On-disk directory; empty when the model is not on disk.
            'local_path': _string(buf, mp, 11),
            # Advisory "supported" | "unsupported" for language models; empty
            # for non-language models / older servers.
            'tool_call_support': _string(buf, mp, 12),
            # Catalog-declared BCP-47 primary language coverage. Empty means
            # undeclared, not "supports nothing".
            'languages': _vector_of_strings(buf, mp, 13),
            'dependencies': dependencies,
            'tts_capabilities': _decode_tts_capabilities(_table(buf, mp, 15), buf),
            # "lingotion" for an imported Lingotion voice; empty for catalog models.
            'provider': _string(buf, mp, 16),
            # Provider models: every file the model needs, shared ones included.
            'footprint_bytes': _u64(buf, mp, 17),
        })
    fields = {
        'request_id': _u64(buf, body_pos, 0),
        'models': models,
    }
    return DecodedMessage(body_type, None, fields)


# Manual tables the generator does not decode. Looked up from decode().
_MANUAL_FIELD_DECODERS = {
    BODY_EXPORT_DIALOG_RESPONSE: _decode_export_dialog_response,
    BODY_EXPORT_MUTABLE_KB_RESPONSE: _decode_export_mutable_kb_response,
    BODY_TTS_AUDIO_FORMAT_FRAME: _decode_tts_audio_format_frame,
    BODY_TTS_AUDIO_FRAME: _decode_tts_audio_frame,
    BODY_GET_AGENT_VARIABLES_RESPONSE: _decode_get_agent_variables_response,
}


# ── Encode functions ──────────────────────────────────────────────────────────
# Manual tables only. Generated encode_* names are rebound below.


def _encode_session_model_config(
    b: 'flatbuffers.Builder',
    engines: 'list[tuple[int, int]]',
    placement_hints: 'dict[str, int]',
    hotword_hints: 'Optional[dict[str, int]]' = None,
) -> int:
    """Build a SessionModelConfig sub-table and return its offset.

    FlatBuffers requires nested tables and vectors to be finished before the
    parent object starts, which is why this is a separate step rather than
    inline. Returns 0 when there is nothing to declare.
    """
    hotword_hints = hotword_hints or {}
    if not engines and not placement_hints and not hotword_hints:
        return 0

    engine_offs = []
    for role, engine in engines:
        b.StartObject(2)
        b.PrependUint8Slot(0, int(role), 0)
        b.PrependUint8Slot(1, int(engine), 0)
        engine_offs.append(b.EndObject())

    # One table per model carries every opinion this session has about it, so a
    # model named by only one of the two maps still gets a single entry with the
    # other field left at its default.  The server refuses a model named twice,
    # so the two maps have to be merged here rather than emitted separately.
    hint_offs = []
    for name in list(placement_hints) + [
            n for n in hotword_hints if n not in placement_hints]:
        name_off = b.CreateString(name)
        b.StartObject(3)
        b.PrependUOffsetTRelativeSlot(0, name_off, 0)
        b.PrependUint8Slot(1, int(placement_hints.get(name, 0)), 0)
        b.PrependUint8Slot(2, int(hotword_hints.get(name, 0)), 0)
        hint_offs.append(b.EndObject())

    engines_vec = 0
    if engine_offs:
        b.StartVector(4, len(engine_offs), 4)
        for off in reversed(engine_offs):
            b.PrependUOffsetTRelative(off)
        engines_vec = b.EndVector()

    hints_vec = 0
    if hint_offs:
        b.StartVector(4, len(hint_offs), 4)
        for off in reversed(hint_offs):
            b.PrependUOffsetTRelative(off)
        hints_vec = b.EndVector()

    b.StartObject(2)
    if engines_vec:
        b.PrependUOffsetTRelativeSlot(0, engines_vec, 0)
    if hints_vec:
        b.PrependUOffsetTRelativeSlot(1, hints_vec, 0)
    return b.EndObject()


def encode_create_session_request(
    request_id: int,
    game_name: str = '',
    locale: str = '',
    engines: 'Optional[list[tuple[int, int]]]' = None,
    placement_hints: 'Optional[dict[str, int]]' = None,
    hotword_hints: 'Optional[dict[str, int]]' = None,
    client_runtime: str = '',
    client_platform: str = '',
) -> bytes:
    """Protocol v34 layout. Fields are request_id, game_name, locale,
    model_config, client_runtime, client_platform. The last two are filled by
    the SDK. Empty strings are omitted and the server reads them as unknown."""
    b = flatbuffers.Builder(256)
    cfg_off = _encode_session_model_config(
        b, engines or [], placement_hints or {}, hotword_hints or {})
    gn_off = b.CreateString(game_name) if game_name else 0
    loc_off = b.CreateString(locale) if locale else 0
    runtime_off = b.CreateString(client_runtime) if client_runtime else 0
    platform_off = b.CreateString(client_platform) if client_platform else 0
    b.StartObject(6)
    b.PrependUint64Slot(0, request_id, 0)
    if gn_off:
        b.PrependUOffsetTRelativeSlot(1, gn_off, 0)
    if loc_off:
        b.PrependUOffsetTRelativeSlot(2, loc_off, 0)
    if cfg_off:
        b.PrependUOffsetTRelativeSlot(3, cfg_off, 0)
    if runtime_off:
        b.PrependUOffsetTRelativeSlot(4, runtime_off, 0)
    if platform_off:
        b.PrependUOffsetTRelativeSlot(5, platform_off, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_CREATE_SESSION_REQUEST, req)


# ── Manual carve-out encoders ─────────────────────────────────────────────────


def encode_audio_buffer(voice_input_id: int, pcm: bytes) -> bytes:
    """AudioBuffer (codec: "manual"): voice_input_id (slot 0), pcm ([uint8], slot 1).

    Fire-and-forget streaming frame — no request_id.  *pcm* must be int16 LE
    samples at the format declared in CreateVoiceInputRequest.
    """
    b = flatbuffers.Builder(len(pcm) + 64)
    pcm_vec = b.CreateByteVector(bytes(pcm))
    b.StartObject(2)
    b.PrependUint64Slot(0, voice_input_id, 0)
    b.PrependUOffsetTRelativeSlot(1, pcm_vec, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_AUDIO_BUFFER, req)


def encode_create_agent(
    request_id: int,
    graph: 'GraphDescription',
    default_model_name: str,
    enable_diagnostics: bool = False,
    maintain_dialogue_history: bool = True,
    variables: Optional[list[tuple[str, int, Any, bool]]] = None,
    kv_cache_initialization: int = 0,
    workload: int = 0,
    voice: Optional[Any] = None,
) -> bytes:
    """CreateAgentRequest with embedded GraphDescription.

    *variables* declares this agent's per-agent variables as a list of
    (name, value_type, initial_value, allow_output_substitution) tuples, where
    value_type is one of the VARIABLE_VALUE_* constants. Omit or pass None/[]
    to declare none.

    *kv_cache_initialization* is an ``AgentKvCacheInitialization`` ordinal
    (0=AllocateOnly, 1=Prefill, 2=DeferAllocation).

    *workload* is an ``AgentWorkload`` ordinal (0=Interactive, 1=Background).
    Whether a human ever waits on this agent's turns — set Background for
    world-logic/evaluator agents so the inference scheduler paces or defers
    their work first under GPU pressure. Purely a scheduling hint.

    *voice* is the agent's :class:`~tryll_client.voice.VoiceProfile`
    (protocol v27); required when any node of the graph speaks.
    """
    from tryll_client._generated.codec_gen import _encode_voice_profile_subtable
    from tryll_client._generated.node_params_codec import pack_node_params
    b = flatbuffers.Builder(2048)

    node_desc_offsets: list[int] = []
    for node in graph.nodes:
        params_offset, params_type = pack_node_params(node.params, b)
        name_str = b.CreateString(node.name)
        b.StartObject(3)
        b.PrependUOffsetTRelativeSlot(0, name_str, 0)
        b.PrependUint8Slot(1, params_type, 0)
        b.PrependUOffsetTRelativeSlot(2, params_offset, 0)
        node_desc_offsets.append(b.EndObject())

    b.StartVector(4, len(node_desc_offsets), 4)
    for off in reversed(node_desc_offsets):
        b.PrependUOffsetTRelative(off)
    nodes_vec = b.EndVector(len(node_desc_offsets))

    start_node_str = b.CreateString(graph.start_node)
    b.StartObject(2)
    b.PrependUOffsetTRelativeSlot(0, nodes_vec, 0)
    b.PrependUOffsetTRelativeSlot(1, start_node_str, 0)
    graph_offset = b.EndObject()

    variable_offsets = [
        _encode_agent_variable(b, var_name, var_type, var_value, allow_substitution)
        for var_name, var_type, var_value, allow_substitution in (variables or [])
    ]
    b.StartVector(4, len(variable_offsets), 4)
    for off in reversed(variable_offsets):
        b.PrependUOffsetTRelative(off)
    variables_vec = b.EndVector(len(variable_offsets))

    voice_offset = _encode_voice_profile_subtable(b, voice) if voice is not None else 0

    model_str = b.CreateString(default_model_name)
    b.StartObject(9)
    b.PrependUint64Slot(0, request_id, 0)
    b.PrependUOffsetTRelativeSlot(1, graph_offset, 0)
    b.PrependUOffsetTRelativeSlot(2, model_str, 0)
    b.PrependBoolSlot(3, enable_diagnostics, False)
    b.PrependBoolSlot(4, maintain_dialogue_history, True)
    b.PrependUOffsetTRelativeSlot(5, variables_vec, 0)
    b.PrependUint8Slot(6, kv_cache_initialization, 0)
    b.PrependUint8Slot(7, workload, 0)
    if voice_offset:
        b.PrependUOffsetTRelativeSlot(8, voice_offset, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_CREATE_AGENT_REQUEST, req)



def encode_change_params(
    request_id: int,
    agent_id: int,
    node_name: str,
    params: object,
) -> bytes:
    """ChangeAgentParamRequest with typed NodeParams union."""
    from tryll_client._generated.node_params_codec import pack_node_params
    b = flatbuffers.Builder(512)
    params_offset, params_type = pack_node_params(params, b)
    node_off = b.CreateString(node_name)
    b.StartObject(5)
    b.PrependUint64Slot(0, request_id, 0)
    b.PrependUint64Slot(1, agent_id, 0)
    b.PrependUOffsetTRelativeSlot(2, node_off, 0)
    b.PrependUint8Slot(3, params_type, 0)
    b.PrependUOffsetTRelativeSlot(4, params_offset, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_CHANGE_AGENT_PARAM_REQUEST, req)


def encode_update_agent_variables(
    request_id: int,
    agent_id: int,
    updates: list[tuple[str, int, Optional[int], Any]],
) -> bytes:
    """UpdateAgentVariablesRequest (codec: "manual") — one batched mutation frame.

    *updates* is a list of (name, op, value_type, value) tuples: op is one of
    the VARIABLE_OP_* constants; value_type is one of the VARIABLE_VALUE_*
    constants, or None for VariableOp.Reset (which carries no value — *value*
    is ignored in that case).
    """
    b = flatbuffers.Builder(512)
    update_offsets: list[int] = []
    for name, op, value_type, value in updates:
        value_off = _encode_variable_value(b, value_type, value) if value_type is not None else 0
        name_off = b.CreateString(name)
        b.StartObject(4)
        b.PrependUOffsetTRelativeSlot(0, name_off, 0)
        b.PrependUint8Slot(1, op, 0)
        b.PrependUint8Slot(2, value_type or 0, 0)
        b.PrependUOffsetTRelativeSlot(3, value_off, 0)
        update_offsets.append(b.EndObject())

    b.StartVector(4, len(update_offsets), 4)
    for off in reversed(update_offsets):
        b.PrependUOffsetTRelative(off)
    updates_vec = b.EndVector(len(update_offsets))

    b.StartObject(3)
    b.PrependUint64Slot(0, request_id, 0)
    b.PrependUint64Slot(1, agent_id, 0)
    b.PrependUOffsetTRelativeSlot(2, updates_vec, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_UPDATE_AGENT_VARIABLES_REQUEST, req)


def encode_resume_agent_request(
    request_id: int,
    agent_id: int,
    resume_node: str = '',
    tool_results: list[tuple[str, str]] | None = None,
) -> bytes:
    """ResumeAgentRequest (codec: "manual") with optional tool-call results."""
    b = flatbuffers.Builder(512)
    result_offsets: list[int] = []
    for call_id, result in (tool_results or []):
        call_id_off = b.CreateString(call_id)
        result_off = b.CreateString(result)
        b.StartObject(2)
        b.PrependUOffsetTRelativeSlot(0, call_id_off, 0)
        b.PrependUOffsetTRelativeSlot(1, result_off, 0)
        result_offsets.append(b.EndObject())

    b.StartVector(4, len(result_offsets), 4)
    for off in reversed(result_offsets):
        b.PrependUOffsetTRelative(off)
    results_vec = b.EndVector()
    resume_node_off = b.CreateString(resume_node) if resume_node else 0

    b.StartObject(4)
    b.PrependUint64Slot(0, request_id, 0)
    b.PrependUint64Slot(1, agent_id, 0)
    if resume_node_off:
        b.PrependUOffsetTRelativeSlot(2, resume_node_off, 0)
    b.PrependUOffsetTRelativeSlot(3, results_vec, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_RESUME_AGENT_REQUEST, req)


# ── Backward-compat aliases ────────────────────────────────────────────────────
# Keep old call-site names working after the rename to _request suffix.


def encode_create_session(
    request_id: int,
    engines: 'list[tuple[int, int]]',
    game_name: str = '',
    locale: str = '',
    placement_hints: 'Optional[dict[str, int]]' = None,
    hotword_hints: 'Optional[dict[str, int]]' = None,
    client_runtime: str = '',
    client_platform: str = '',
) -> bytes:
    return encode_create_session_request(
        request_id=request_id,
        game_name=game_name,
        hotword_hints=hotword_hints,
        locale=locale,
        engines=engines,
        placement_hints=placement_hints,
        client_runtime=client_runtime,
        client_platform=client_platform,
    )


def encode_send_message(request_id: int, agent_id: int, text: str) -> bytes:
    return encode_send_message_request(request_id=request_id, agent_id=agent_id, text=text)


def encode_destroy_agent(request_id: int, agent_id: int) -> bytes:
    return encode_destroy_agent_request(request_id=request_id, agent_id=agent_id)


def encode_cancel(request_id: int, agent_id: int, mode: int = 0) -> bytes:
    return encode_cancel_request(request_id=request_id, agent_id=agent_id, mode=mode)


def encode_resume(
    request_id: int,
    agent_id: int,
    resume_node: str = '',
    tool_results: list[tuple[str, str]] | None = None,
) -> bytes:
    return encode_resume_agent_request(
        request_id=request_id,
        agent_id=agent_id,
        resume_node=resume_node,
        tool_results=tool_results,
    )


def encode_destroy_string_storage(request_id: int, name: str) -> bytes:
    return encode_destroy_string_storage_request(request_id=request_id, name=name)


def encode_destroy_embedded_string_storage(request_id: int, name: str) -> bytes:
    return encode_destroy_embedded_string_storage_request(request_id=request_id, name=name)


def encode_create_string_storage(
    request_id: int,
    name: str,
    strings: list[str] | None = None,
    file_path: str | None = None,
    kind: int = 0,
    keys: list[str] | None = None,
) -> bytes:
    return encode_create_string_storage_request(
        request_id=request_id,
        name=name,
        kind=kind,
        strings=strings,
        keys=keys,
        file_path=file_path or '',
    )


def encode_create_embedded_string_storage(
    request_id: int,
    name: str,
    config_path: str | None = None,
    strings: list[str] | None = None,
    embedding_model: str | None = None,
) -> bytes:
    return encode_create_embedded_string_storage_request(
        request_id=request_id,
        name=name,
        config_path=config_path or '',
        strings=strings,
        embedding_model=embedding_model or '',
    )


def encode_create_voice_input(
    request_id: int,
    model_name: str,
    sample_rate: int = 16000,
    channels: int = 1,
    bits_per_sample: int = 16,
    vad_threshold: float = 0.5,
    vad_min_silence_ms: int = 1000,
    vad_speech_pad_ms: int = 250,
    hotwords_storage_path: str = '',
    hotwords_score: float = 1.5,
) -> bytes:
    class _Fmt:
        pass
    fmt = _Fmt()
    fmt.sample_rate = sample_rate
    fmt.channels = channels
    fmt.bits_per_sample = bits_per_sample
    return encode_create_voice_input_request(
        request_id=request_id,
        model_name=model_name,
        input_format=fmt,
        vad_threshold=vad_threshold,
        vad_min_silence_ms=vad_min_silence_ms,
        vad_speech_pad_ms=vad_speech_pad_ms,
        hotwords_storage_path=hotwords_storage_path,
        hotwords_score=hotwords_score,
    )


def encode_change_agent_param(
    request_id: int,
    agent_id: int,
    node_name: str,
    param_name: str,
    param_value: str,
) -> bytes:
    """Deprecated KV-style change — kept for backward compat; raises NotImplementedError."""
    raise NotImplementedError(
        "encode_change_agent_param is deprecated; use encode_change_params with "
        "a typed NodeParamsBase DTO instead."
    )


def encode_append_interactions_request(
    request_id: int,
    agent_id: int,
    interactions: list[tuple[str, str]] | None = None,
) -> bytes:
    """AppendInteractionsRequest (codec: "manual") — nested [DialogInteraction].

    *interactions* is a list of ``(user_message, assistant_message)`` tuples.
    Empty strings omit that side; both empty → skipped server-side.
    """
    b = flatbuffers.Builder(512)
    pair_offs: list[int] = []
    for user_message, assistant_message in (interactions or []):
        user_off = b.CreateString(user_message) if user_message else 0
        assistant_off = b.CreateString(assistant_message) if assistant_message else 0
        b.StartObject(2)
        if user_off:
            b.PrependUOffsetTRelativeSlot(0, user_off, 0)
        if assistant_off:
            b.PrependUOffsetTRelativeSlot(1, assistant_off, 0)
        pair_offs.append(b.EndObject())

    b.StartVector(4, len(pair_offs), 4)
    for off in reversed(pair_offs):
        b.PrependUOffsetTRelative(off)
    interactions_vec = b.EndVector()

    b.StartObject(3)
    b.PrependUint64Slot(0, request_id, 0)
    b.PrependUint64Slot(1, agent_id, 0)
    b.PrependUOffsetTRelativeSlot(2, interactions_vec, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_APPEND_INTERACTIONS_REQUEST, req)


def encode_import_dialog_request(
    request_id: int,
    agent_id: int,
    snapshot: Any,
    compatibility: int = 0,
) -> bytes:
    """ImportDialogRequest (codec: "manual") — nested PersistedDialogSnapshot."""
    from tryll_client.dialog_snapshot import encode_persisted_dialog_snapshot

    b = flatbuffers.Builder(1024)
    snapshot_off = encode_persisted_dialog_snapshot(b, snapshot)
    b.StartObject(4)
    b.PrependUint64Slot(0, request_id, 0)
    b.PrependUint64Slot(1, agent_id, 0)
    b.PrependUOffsetTRelativeSlot(2, snapshot_off, 0)
    b.PrependUint8Slot(3, compatibility, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_IMPORT_DIALOG_REQUEST, req)


def encode_import_mutable_kb_request(
    request_id: int,
    snapshot: Any,
    compatibility: int = 0,
) -> bytes:
    """ImportMutableKbRequest (codec: "manual") — nested PersistedMutableKb."""
    from tryll_client.mkb_snapshot import encode_persisted_mutable_kb

    b = flatbuffers.Builder(1024)
    snapshot_off = encode_persisted_mutable_kb(b, snapshot)
    b.StartObject(3)
    b.PrependUint64Slot(0, request_id, 0)
    b.PrependUOffsetTRelativeSlot(1, snapshot_off, 0)
    b.PrependUint8Slot(2, compatibility, 0)
    req = b.EndObject()
    return _finish_message(b, BODY_IMPORT_MUTABLE_KB_REQUEST, req)



# Rebind non-manual encode_* from the generated codec so the public API always
# exercises generated code. Manual encoders for nested tables / special shapes
# stay as the inline implementations above (and are skipped here).
# Backward-compat shims (encode_create_voice_input, encode_create_session,
# etc.) are also kept; they delegate to the encode_*_request names, which are
# rebound here when generated.
_MANUAL_ENCODE_NAMES = frozenset({
    'encode_create_agent',
    'encode_create_agent_request',
    'encode_change_params',
    'encode_change_params_request',
    'encode_change_agent_param',
    'encode_update_agent_variables',
    'encode_update_agent_variables_request',
    'encode_resume',
    'encode_resume_agent_request',
    'encode_append_interactions_request',
    'encode_import_dialog_request',
    'encode_import_mutable_kb_request',
    'encode_audio_buffer',
    # Public signature takes engine tuples and hint dicts and merges them into
    # one SessionModelConfig. The generated encoder takes a model_config object.
    'encode_create_session_request',
})
import sys as _sys
_self = _sys.modules[__name__]
for _name in dir(_codec_gen):
    if _name.startswith('encode_') and _name not in _MANUAL_ENCODE_NAMES:
        setattr(_self, _name, getattr(_codec_gen, _name))
del _sys, _self
