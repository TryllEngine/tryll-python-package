# AUTO-GENERATED — do not edit by hand.
# Source of truth: tryll/schema/nodes.fbs  +  tools/codegen/templates/python_converter.py.j2
# See: docs/dev/codegen.md
"""Wire converters and dotted-path helpers for node parameters.

Keeps flatc-generated Python classes at the codec boundary.
Public tryll-client code imports only from node_params.py (DTO types).
"""
from __future__ import annotations

from tryll_client._generated._fingerprint import CODEGEN_FINGERPRINT as _EXPECTED_FP
if _EXPECTED_FP != "5dafbcb50908":
    raise ImportError(
        "Tryll codegen mismatch: this module was generated against fingerprint "
        "5dafbcb50908 but _fingerprint.py reports " + _EXPECTED_FP +
        ". Run `cmake --build` in tryll/."
    )

import typing
from typing import Any

import flatbuffers

import tryll_client._generated  # noqa: F401 — sys.path for flatc Tryll.* imports

from .node_params import (
    _wire_union_type,
    NodeParamsBase,
    ClassifyAttributeChoice,
    ClassifyAttributeDef,
    ClassifyIntentClassThreshold,
    ClassifyIntentEntry,
    ContextOverrides,
    LocalizableText,
    LoraAdapter,
    ModelAdaptation,
    OutputFilterOverrides,
    SamplingOverrides,
    ToolDefinition,
    ToolParamDefinition,
    GenerateParams,
    RegexGuardrailParams,
    CannedResponseParams,
    ToolCallParams,
    RetrieveParams,
    InstructionParams,
    ClassifyIntentParams,
    ClassifyIntentLLMParams,
    IntentToInstructionParams,
    GenerateAndSpeakParams,
    SpeakParams,
    PauseParams,
    TransformParams,
    BranchParams,
    WriteToMemoryParams,
    SummarizeParams,
    ClassifyAttributesLLMParams,
)


def _unwrap_optional(t: type) -> type:
    origin = getattr(t, "__origin__", None)
    if origin is typing.Union:
        args = [a for a in t.__args__ if a is not type(None)]
        return args[0] if args else t
    return t


def get_dotted_type(cls: type, path: str) -> type:
    """Return the Python leaf type for a dotted attribute path (e.g. ``sampling.temperature``)."""
    t: type = cls
    for part in path.split("."):
        hints = typing.get_type_hints(t)
        if part not in hints:
            raise KeyError(f"Unknown attribute '{part}' on {t.__name__}")
        t = _unwrap_optional(hints[part])
    return t


def set_dotted(params: NodeParamsBase, path: str, value: Any) -> None:
    """Set a nested DTO field using a dotted path."""
    parts = path.split(".")
    obj = params
    for part in parts[:-1]:
        sub = getattr(obj, part)
        if sub is None:
            sub_t = _unwrap_optional(typing.get_type_hints(type(obj))[part])
            sub = sub_t()
            setattr(obj, part, sub)
        obj = sub
    setattr(obj, parts[-1], value)


def pack_node_params(params: NodeParamsBase, builder: flatbuffers.Builder) -> tuple[int, int]:
    """Serialize a DTO to FlatBuffers.  Returns (offset, union_type_ordinal)."""
    if isinstance(params, GenerateParams):
        return params.pack(builder)
    if isinstance(params, RegexGuardrailParams):
        return params.pack(builder)
    if isinstance(params, CannedResponseParams):
        return params.pack(builder)
    if isinstance(params, ToolCallParams):
        return params.pack(builder)
    if isinstance(params, RetrieveParams):
        return params.pack(builder)
    if isinstance(params, InstructionParams):
        return params.pack(builder)
    if isinstance(params, ClassifyIntentParams):
        return params.pack(builder)
    if isinstance(params, ClassifyIntentLLMParams):
        return params.pack(builder)
    if isinstance(params, IntentToInstructionParams):
        return params.pack(builder)
    if isinstance(params, GenerateAndSpeakParams):
        return params.pack(builder)
    if isinstance(params, SpeakParams):
        return params.pack(builder)
    if isinstance(params, PauseParams):
        return params.pack(builder)
    if isinstance(params, TransformParams):
        return params.pack(builder)
    if isinstance(params, BranchParams):
        return params.pack(builder)
    if isinstance(params, WriteToMemoryParams):
        return params.pack(builder)
    if isinstance(params, SummarizeParams):
        return params.pack(builder)
    if isinstance(params, ClassifyAttributesLLMParams):
        return params.pack(builder)
    raise TypeError(f"Unknown NodeParamsBase subclass: {type(params)}")


def unpack_node_params(fb_params: Any, params_type_ordinal: int) -> NodeParamsBase:
    """Deserialize a FlatBuffers union table to a DTO."""
    _NP = _wire_union_type()
    if params_type_ordinal == _NP.GenerateParams:
        return GenerateParams.unpack(fb_params)
    if params_type_ordinal == _NP.RegexGuardrailParams:
        return RegexGuardrailParams.unpack(fb_params)
    if params_type_ordinal == _NP.CannedResponseParams:
        return CannedResponseParams.unpack(fb_params)
    if params_type_ordinal == _NP.ToolCallParams:
        return ToolCallParams.unpack(fb_params)
    if params_type_ordinal == _NP.RetrieveParams:
        return RetrieveParams.unpack(fb_params)
    if params_type_ordinal == _NP.InstructionParams:
        return InstructionParams.unpack(fb_params)
    if params_type_ordinal == _NP.ClassifyIntentParams:
        return ClassifyIntentParams.unpack(fb_params)
    if params_type_ordinal == _NP.ClassifyIntentLLMParams:
        return ClassifyIntentLLMParams.unpack(fb_params)
    if params_type_ordinal == _NP.IntentToInstructionParams:
        return IntentToInstructionParams.unpack(fb_params)
    if params_type_ordinal == _NP.GenerateAndSpeakParams:
        return GenerateAndSpeakParams.unpack(fb_params)
    if params_type_ordinal == _NP.SpeakParams:
        return SpeakParams.unpack(fb_params)
    if params_type_ordinal == _NP.PauseParams:
        return PauseParams.unpack(fb_params)
    if params_type_ordinal == _NP.TransformParams:
        return TransformParams.unpack(fb_params)
    if params_type_ordinal == _NP.BranchParams:
        return BranchParams.unpack(fb_params)
    if params_type_ordinal == _NP.WriteToMemoryParams:
        return WriteToMemoryParams.unpack(fb_params)
    if params_type_ordinal == _NP.SummarizeParams:
        return SummarizeParams.unpack(fb_params)
    if params_type_ordinal == _NP.ClassifyAttributesLLMParams:
        return ClassifyAttributesLLMParams.unpack(fb_params)
    raise ValueError(f"Unknown node params union ordinal: {params_type_ordinal}")
