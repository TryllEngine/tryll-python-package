"""GraphDescription builder and associated enums / dataclasses.

Mirrors the C++ ``Tryll::Client::GraphDescription`` / ``InferenceEngine``
types.  Enum values must stay in sync with ``tryll/schema/messages.fbs``.

This module exposes:

* :class:`GraphDescription` — fluent builder for a workflow graph sent
  to the server on ``CreateAgent``.
* The enums used by graph descriptions: :class:`InferenceEngine`,
  :class:`ModelStatus`.
* The typed node-parameter classes and their enums (``GenerateParams``,
  ``SamplingOverrides``, ``SendAnswer``, …), generated from ``nodes.fbs``.
  Import them from here: the generated module they come from is private.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import IntEnum
from typing import TYPE_CHECKING, Self

# Typed node-parameter DTOs and their enums (generated from nodes.fbs). The
# generated module's __all__ is the list, so a new node or enum is re-exported
# here with no edit to this file.
from tryll_client._generated import node_params as _node_params
from tryll_client._generated.graph_builder import GraphBuilderMixin
from tryll_client._generated.node_params import *  # noqa: F401,F403 (re-exported)
from tryll_client._generated.node_params import (
    NodeParamsBase,
    ToolDefinition,
    ToolParamDefinition,
)

# Stable public aliases (docs and older scenarios use the short names).
ToolDef = ToolDefinition
ToolParamDef = ToolParamDefinition

# The public names of this module: every generated node-parameter name, then
# the names defined below. tests/test_public_surface.py fails when a public
# class defined here is missing from the second part.
__all__ = _node_params.__all__ + [
    "ToolDef",
    "ToolParamDef",
    "InferenceEngine",
    "ModelRole",
    "MemoryPlacement",
    "HotwordBias",
    "ModelStatus",
    "ModelDependency",
    "TtsVoicePreset",
    "TtsInlineTag",
    "TtsEmotion",
    "TtsCapabilities",
    "ModelInfo",
    "LingotionLicenceStatus",
    "LingotionStatus",
    "StringStorageKind",
    "CancelMode",
    "TurnStatus",
    "NodeDesc",
    "GraphDescription",
]


class InferenceEngine(IntEnum):
    """Inference backend.  Mirrors the FlatBuffers ``InferenceEngine`` enum."""

    Mock = 0
    LlamaCpp = 1
    OnnxGenAI = 2
    WindowsML = 3
    OpenVino = 4
    TensorRtLlm = 5
    SherpaOnnx = 6
    OnnxRuntime = 7


class ModelRole(IntEnum):
    """What a model is for.  Mirrors the FlatBuffers ``ModelRole`` enum.

    Used to qualify an engine declaration in :meth:`TryllClient.create_session`.
    The role is redundant for lookup — the server reads each model's engine from
    its own catalog entry — and exists so a rejection can name what the mismatch
    actually is.
    """

    Language = 0
    Embedding = 1
    Stt = 2
    Tts = 3
    Vad = 4


class MemoryPlacement(IntEnum):
    """Where a model's weights should live.  Mirrors ``MemoryPlacement``.

    Always a *hint*: a host that cannot honour it downgrades and reports what it
    did, so read the resolved value back rather than assuming.  Which GPU API
    provides VRAM (CUDA / Vulkan / HIP) is a host decision and is deliberately
    not expressible here.

    ``Auto`` is all-or-nothing in this version — device memory when the host has
    a GPU, system memory otherwise.  It does not size offload to free memory.
    """

    Auto = 0
    Ram = 1
    Vram = 2


class HotwordBias(IntEnum):
    """Whether a session wants hotword biasing for one STT model.

    Overrides the model catalog's ``stt_hotwords_score``.  Unlike
    :class:`MemoryPlacement` this is not a downgradable hint: biasing needs
    beam-search decoding, which a recognizer fixes when it is constructed, so
    the answer selects *which recognizer* the session is served.  Two sessions
    that disagree about one model hold two recognizers between them.
    """

    #: Follow the model's catalog entry — biasing is on when its
    #: ``stt_hotwords_score`` is non-zero.  What a client that says nothing means.
    Default = 0
    #: Never bias this model.  Passing ``hotwords_storage_path`` to
    #: ``create_voice_input`` is then rejected with ``HotwordBiasDisabled``
    #: (4106) rather than silently biasing nothing.
    Off = 1
    #: Always bias this model, lexicon or not.  Beam-search decoding is in force
    #: for every session on it, costing a few percent of decode time and
    #: producing different transcripts than greedy — "on but unused" is not free.
    On = 2


class ModelStatus(IntEnum):
    """Status of a model as reported by the server."""

    Absent = 0
    Local = 1
    Downloading = 2
    Loaded = 3
    Downloaded = 4
    Incomplete = 5


@dataclass(frozen=True)
class ModelDependency:
    """Editor-facing status of one shared-asset dependency of a parent model."""

    id: str
    role: str
    status: ModelStatus
    size_bytes: int = 0
    folder: str = ""
    local_path: str = ""
    failure_reason: str = ""


@dataclass(frozen=True)
class TtsVoicePreset:
    """Catalog-advertised speaker/description preset."""

    id: str
    label: str
    description: str = ""


@dataclass(frozen=True)
class TtsInlineTag:
    """Model-native inline control token declared for authoring."""

    token: str
    kind: str = ""
    verification: str = ""


@dataclass(frozen=True)
class TtsEmotion:
    """One emotion a TTS model accepts (``DeliveryMode.emotion``). Lingotion."""

    name: str
    guide: str = ""


@dataclass(frozen=True)
class TtsCapabilities:
    """Structured TTS capabilities advertised by the catalog."""

    voice_description: bool = False
    delivery_instruction: bool = False
    reference_voice: bool = False
    speed: bool = False
    language_per_call: bool = False
    voice_presets: tuple[TtsVoicePreset, ...] = ()
    inline_tags: tuple[TtsInlineTag, ...] = ()
    #: Chatterbox-style exaggeration knob (``VoiceProfile.expressiveness``).
    expressiveness: bool = False
    #: Speaker ids the model accepts (``VoiceProfile.speaker_id``); 0 = undeclared.
    num_speakers: int = 0
    #: Accepts ``VoiceProfile.loudness`` / ``DeliveryMode.loudness_scale``.
    loudness: bool = False
    #: Emotions a delivery mode may name; empty = no emotion control.
    emotions: tuple[TtsEmotion, ...] = ()


@dataclass
class ModelInfo:
    """Summary information for one model returned by ``list_models()``."""

    name: str
    status: ModelStatus
    hf_repo: str
    size_bytes: int
    #: Languages this model can handle, as lowercase BCP-47 primary language subtags
    #: (``["en", "de", …]``).  Read this to build a language menu instead of
    #: hardcoding one.  An **empty list means undeclared**, not "supports
    #: nothing" — treat it as "no capability information".
    languages: tuple[str, ...] = ()
    dependencies: tuple[ModelDependency, ...] = ()
    tts_capabilities: TtsCapabilities | None = None
    #: In-process provider that registered the model: ``"lingotion"`` for a voice
    #: imported with :meth:`TryllClient.import_lingotion_pack`, empty otherwise.
    provider: str = ''
    #: Provider models: bytes of every file the model needs, shared files
    #: included; ``size_bytes`` then counts only its own files. 0 otherwise.
    footprint_bytes: int = 0
    #: What the model is for: ``"language"``, ``"embedding"``, ``"stt"``,
    #: ``"tts"`` or ``"vad"``. Filter on it to offer only the models a node
    #: can use. The catalog's word, a string as on the wire and in the other
    #: clients; it is not a :class:`ModelRole`.
    model_type: str = ''
    #: Inference engine that runs the model, as the catalog names it:
    #: ``"llama-cpp"``, ``"sherpa-onnx"`` or ``"onnx-runtime"``. A string
    #: too, not an :class:`InferenceEngine`.
    engine: str = ''
    #: Who the catalog entry is meant for: ``"public"``, ``"experimental"``,
    #: ``"internal"``, or empty when the catalog does not say.
    audience: str = ''
    #: Context window in tokens; 0 means the engine's default.
    context_size: int = 0
    #: File names the model consists of (what a download fetches).
    files: tuple[str, ...] = ()
    #: Sampling values the catalog recommends for the model, all nine set, or
    #: ``None`` when it declares none. A
    #: :class:`~tryll_client.graph.SamplingOverrides`, so it can be passed as
    #: ``sampling=`` of a node's params.
    default_sampling: SamplingOverrides | None = None
    #: Folder the model is in on the server's disk; empty when it is not there.
    local_path: str = ''
    #: Language models: ``"supported"`` or ``"unsupported"``, the catalog's
    #: word on tool calling. Empty for every other model. Advisory: whether
    #: tool calls work is decided by the model's chat template when an agent
    #: is created.
    tool_call_support: str = ''


class LingotionLicenceStatus(IntEnum):
    """Result of the server's Lingotion licence check. Mirrors ``messages.fbs``."""

    NotSet = 0
    Pending = 1
    Valid = 2
    Invalid = 3
    Unknown = 4


@dataclass(frozen=True)
class LingotionStatus:
    """What :meth:`TryllClient.get_lingotion_status` reports."""

    enabled: bool
    available: bool
    unavailable_reason: str
    folder: str
    licence: LingotionLicenceStatus
    voice_count: int


class StringStorageKind(IntEnum):
    """Kind of a StringStorage.  Mirrors ``StringStorageKind`` in ``messages.fbs``."""

    List = 0
    Map = 1
    Multimap = 2


class CancelMode(IntEnum):
    """How a mid-turn cancel treats the in-flight interaction.  Mirrors ``CancelMode`` in ``messages.fbs``."""

    StopAndKeep = 0     # stop generating; keep the partial interaction in history
    StopAndDiscard = 1  # stop and discard the last interaction, as if the turn never happened


class TurnStatus(IntEnum):
    """Outcome of a workflow turn, as reported in ``TurnComplete``.  Mirrors ``TurnStatus`` in ``messages.fbs``."""

    Success = 0
    Error = 1
    Cancelled = 2
    #: A between-node pause outlived its ``pause_timeout_ms`` budget and the
    #: pausing node authored no ``timeout_exit``, so the server abandoned the
    #: turn.  Nobody requested this — the client simply never called
    #: :meth:`~tryll_client.agent.AgentProxy.resume` — which is what makes it
    #: distinct from ``Cancelled``.  The partial interaction is kept.
    PauseTimedOut = 3


@dataclass
class NodeDesc:
    """One node of a :class:`GraphDescription`: its name and its typed params."""

    name: str
    """Graph-unique node name."""

    params: NodeParamsBase
    """Typed node parameters.  One concrete subclass per node type."""


class GraphDescription(GraphBuilderMixin):
    """Fluent builder for a workflow graph sent to the server.

    Typical usage::

        graph = (GraphDescription()
                 .add_generate("gen", GenerateParams(
                     model_name="qwen2.5-0.5b-instruct",
                     system_prompt="You are helpful."))
                 .set_start_node("gen"))
        agent = client.create_agent(graph)
    """

    def __init__(self) -> None:
        self.nodes: list[NodeDesc] = []
        self.start_node: str = ''
        self.default_model_name: str = ''

    def add_node(self, name: str, params: NodeParamsBase) -> Self:
        """Generic typed node add; accepts any concrete NodeParamsBase subclass.

        The typed ``add_<node>`` methods (``add_generate``, ``add_retrieve``, …)
        call this one.
        """
        self.nodes.append(NodeDesc(name, params))
        return self

    # ── Wiring ────────────────────────────────────────────────────────────────
    #
    # Protocol v2: wiring lives on each node's typed params.  Set the
    # ``<exit_name>_exit`` field on the params dataclass directly before
    # ``add_<nodetype>()``; empty string ("") = END.

    def set_start_node(self, name: str) -> Self:
        """Set the entry-point node name."""
        self.start_node = name
        return self

    def set_default_model_name(self, name: str) -> Self:
        """Set the fallback model name for nodes that need one."""
        self.default_model_name = name
        return self
