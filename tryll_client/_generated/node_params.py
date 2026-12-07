# AUTO-GENERATED — do not edit by hand.
# Source of truth: tryll/schema/nodes.fbs  +  tools/codegen/templates/python_node.py.j2
# See: docs/dev/codegen.md
"""Typed node-parameter DTOs for tryll-client.

Each class corresponds to one node-parameter table in nodes.fbs.
Fields match the schema field names exactly.  Optional scalar fields
(declared ``= null`` in the schema) are represented as ``Optional[T]``.
Sub-table fields are inlined as nested dataclasses.

Wire serialization delegates to flatc-generated Python bindings under
``tryll_client._generated.Tryll.NodeParams`` (see ``_generated/__init__.py``).
"""
from __future__ import annotations

from tryll_client._generated._fingerprint import CODEGEN_FINGERPRINT as _EXPECTED_FP
if _EXPECTED_FP != "5dafbcb50908":
    raise ImportError(
        "Tryll codegen mismatch: this module was generated against fingerprint "
        "5dafbcb50908 but _fingerprint.py reports " + _EXPECTED_FP +
        ". Run `cmake --build` in tryll/."
    )

from dataclasses import dataclass, field
from enum import IntEnum
from typing import Any, ClassVar, Optional

import flatbuffers

# Activate sys.path hook + verify flatc output exists (see _generated/__init__.py).
import tryll_client._generated  # noqa: F401


def _wire_table(params_name: str):
    """Load a flatc-generated table module (e.g. ``GenerateParams``)."""
    import importlib
    return importlib.import_module(
        f"tryll_client._generated.Tryll.NodeParams.{params_name}"
    )


def _wire_union_type():
    """Return the flatc ``NodeParams`` union discriminant class."""
    import importlib
    return importlib.import_module(
        "tryll_client._generated.Tryll.NodeParams.NodeParams"
    ).NodeParams


def _pack_string_vector(b: flatbuffers.Builder, strings: list[str]) -> int:
    if not strings:
        return 0
    offs = [b.CreateString(s) for s in strings]
    b.StartVector(4, len(offs), 4)
    for off in reversed(offs):
        b.PrependUOffsetTRelative(off)
    return b.EndVector(len(offs))


def _decode_fb_string(raw: bytes | None) -> str:
    if raw is None:
        return ""
    return raw.decode() if isinstance(raw, bytes) else str(raw)


# ── Enumerations ─────────────────────────────────────────────────────────────

class Placement(IntEnum):
    BeforeUserAsUser   = 0
    BeforeUserAsSystem = 1
    AfterUserAsUser    = 2
    AfterUserAsSystem  = 3


class SendAnswer(IntEnum):
    """Controls answer-text delivery to the client. Replaces the old `stream: bool`."""
    None_    = 0
    Whole    = 1
    Streamed = 2


class HistoryRole(IntEnum):
    """Controls whether/how a producer's slot output is replayed in later turns."""
    None_     = 0
    Assistant = 1
    User      = 2
    System    = 3


class CannedResponseSelectionStrategy(IntEnum):
    Random     = 0
    First      = 1
    RoundRobin = 2


class ToolCallMode(IntEnum):
    DetectOnly   = 0
    CallOrAnswer = 1
    RequireCall  = 2


class RetrievalMode(IntEnum):
    """RetrieveNode search path: dense HNSW, BM25 lexical, or RRF hybrid."""
    Dense   = 0
    Lexical = 1
    Hybrid  = 2


class IntentMatchMode(IntEnum):
    """ClassifyIntent score: closest example, or the label's centroid."""
    NearestExample = 0
    LabelCentroid  = 1
    LinearHead     = 2


class KnowledgeSourceKind(IntEnum):
    """How Retrieve addresses a knowledge source."""
    FromFile = 0
    FromName = 1


class ToolCallDisposition(IntEnum):
    """End-to-end ToolCall notify / pause / history policy."""
    RouteOnly            = 0
    Acknowledge          = 1
    Notify               = 2
    NotifyAndAcknowledge = 3
    Pause                = 4
    PauseAndAcknowledge  = 5
    AwaitResult          = 6


class BranchTest(IntEnum):
    """Predicate policy for BranchNode."""
    NonEmpty         = 0
    IsTrue           = 1
    Equals           = 2
    EqualsIgnoreCase = 3
    Contains         = 4
    Regex            = 5
    Expression       = 6


class NotifyClient(IntEnum):
    """When a ClassifyIntent / ClassifyIntentLLM node emits a NodeEvent."""
    Disabled = 0
    OnFound  = 1
    Always   = 2


class KvCacheType(IntEnum):
    """llama.cpp KV cache dtype. Inherit = model variant, then q8_0."""
    Inherit = 0
    F16     = 1
    Q8_0    = 2
    Q4_0    = 3


class AttributeKind(IntEnum):
    """How ClassifyAttributesLLM turns a scored distribution into a slot."""
    Choice = 0
    Boolean = 1
    Score = 2


class BooleanTrigger(IntEnum):
    """Which Boolean result takes the triggered exit."""
    Never = 0
    True_ = 1
    False_ = 2


class ScoreTrigger(IntEnum):
    """How a normalised Score compares with its threshold."""
    Never = 0
    AtOrAbove = 1
    Below = 2


class AttributeFailureRoute(IntEnum):
    """Exit taken when ClassifyAttributesLLM cannot score."""
    Default = 0
    Triggered = 1


# ── Base class ────────────────────────────────────────────────────────────────

class NodeParamsBase:
    """Marker base for generated node-parameter DTOs."""

    # True when the node speaks through the agent's voice (Speak,
    # GenerateAndSpeak); a graph containing one needs a VoiceProfile.
    # Generated from the schema's (tts_consumer) table attribute.
    IS_TTS_CONSUMER: ClassVar[bool] = False


# ── Sub-tables ────────────────────────────────────────────────────────────────

#  One option of a Choice or Score attribute. Boolean does not use this table:
#  its menu is fixed as A=True, B=False.
@dataclass
class ClassifyAttributeChoice:
    #  Value written to the output when this option wins. The model never sees  it. Must be unique within the attribute.
    id: Optional[str] = None
    #  Description of the option the model reads, listed as "A. <prompt>".
    prompt: Optional[str] = None
    #  Choice only. When this option is the answer, the node takes its  Triggered exit. Leave off for Score attributes.
    triggers: bool = False

    def pack(self, b: flatbuffers.Builder) -> int:
        _wire = _wire_table("ClassifyAttributeChoice")
        id_off = b.CreateString(self.id or "")
        prompt_off = b.CreateString(self.prompt or "")
        _wire.ClassifyAttributeChoiceStart(b)
        _wire.ClassifyAttributeChoiceAddId(b, id_off)
        _wire.ClassifyAttributeChoiceAddPrompt(b, prompt_off)
        _wire.ClassifyAttributeChoiceAddTriggers(b, self.triggers)
        return _wire.ClassifyAttributeChoiceEnd(b)

    @classmethod
    def unpack(cls, t) -> "ClassifyAttributeChoice":
        return cls(
            id=_decode_fb_string(t.Id()),
            prompt=_decode_fb_string(t.Prompt()),
            triggers=t.Triggers(),
        )


#  One specialist question scored in the same batched call as its siblings.
@dataclass
class ClassifyAttributeDef:
    #  Attribute name; the answer is written to <Output Name>_<Name>. Must be  unique within the node.
    name: Optional[str] = None
    #  Choice: picks one option and writes its id. Boolean: decides one  Statement, writes true or false. Score: writes a 0–1 level.
    kind: AttributeKind = AttributeKind.Choice
    #  Choice and Score only: the options, 2–26. For Score, order them from  lowest to highest.
    choices: list[ClassifyAttributeChoice] = None
    #  Boolean only. The statement judged true or false for the input.
    statement: Optional[str] = None
    #  Instructions for this attribute. Empty = a built-in default. Choice and  Score must include the intents_block tag; Boolean must include the statement tag.
    system_prompt: Optional[str] = None
    #  Choice: minimum probability of the winner. Boolean: probability of True  needed to answer true.
    threshold: float = 0.5
    #  Choice only. Minimum lead of the winner over the runner-up.
    margin: float = 0.15
    #  Choice only. Answer written when the winner is too weak: a choice id or  #uncertain. A choice id fires Triggered if that choice does.
    uncertain_choice: Optional[str] = None
    #  Boolean only. Which answer fires the node's Triggered exit: Never, True  or False.
    boolean_trigger: BooleanTrigger = BooleanTrigger.Never
    #  Score only. Fire the node's Triggered exit when the score is AtOrAbove  or Below Score Threshold, or Never.
    score_trigger: ScoreTrigger = ScoreTrigger.Never
    #  Score only. Level (0–1) that Score Trigger compares against.
    score_threshold: float = 0.5

    def pack(self, b: flatbuffers.Builder) -> int:
        _wire = _wire_table("ClassifyAttributeDef")
        name_off = b.CreateString(self.name or "")
        _choices_offs: list[int] = []
        if self.choices:
            _choices_offs = [item.pack(b) for item in self.choices]
        choices_vec = 0
        if _choices_offs:
            b.StartVector(4, len(_choices_offs), 4)
            for _off in reversed(_choices_offs):
                b.PrependUOffsetTRelative(_off)
            choices_vec = b.EndVector(len(_choices_offs))
        statement_off = b.CreateString(self.statement or "")
        system_prompt_off = b.CreateString(self.system_prompt or "")
        uncertain_choice_off = b.CreateString(self.uncertain_choice or "")
        _wire.ClassifyAttributeDefStart(b)
        _wire.ClassifyAttributeDefAddName(b, name_off)
        _wire.ClassifyAttributeDefAddKind(b, int(self.kind))
        if choices_vec:
            _wire.ClassifyAttributeDefAddChoices(b, choices_vec)
        _wire.ClassifyAttributeDefAddStatement(b, statement_off)
        _wire.ClassifyAttributeDefAddSystemPrompt(b, system_prompt_off)
        _wire.ClassifyAttributeDefAddThreshold(b, self.threshold)
        _wire.ClassifyAttributeDefAddMargin(b, self.margin)
        _wire.ClassifyAttributeDefAddUncertainChoice(b, uncertain_choice_off)
        _wire.ClassifyAttributeDefAddBooleanTrigger(b, int(self.boolean_trigger))
        _wire.ClassifyAttributeDefAddScoreTrigger(b, int(self.score_trigger))
        _wire.ClassifyAttributeDefAddScoreThreshold(b, self.score_threshold)
        return _wire.ClassifyAttributeDefEnd(b)

    @classmethod
    def unpack(cls, t) -> "ClassifyAttributeDef":
        return cls(
            name=_decode_fb_string(t.Name()),
            kind=AttributeKind(t.Kind()),
            choices=[ClassifyAttributeChoice.unpack(t.Choices(i)) for i in range(t.ChoicesLength())],
            statement=_decode_fb_string(t.Statement()),
            system_prompt=_decode_fb_string(t.SystemPrompt()),
            threshold=t.Threshold(),
            margin=t.Margin(),
            uncertain_choice=_decode_fb_string(t.UncertainChoice()),
            boolean_trigger=BooleanTrigger(t.BooleanTrigger()),
            score_trigger=ScoreTrigger(t.ScoreTrigger()),
            score_threshold=t.ScoreThreshold(),
        )


#  One class in ClassifyIntent's per-class threshold table.
@dataclass
class ClassifyIntentClassThreshold:
    #  Class name, as written in the metadata field named by Class Field.
    name: Optional[str] = None
    #  Max cosine distance for this class (0 = identical, 2 = opposite).
    threshold: float = 0.25
    #  How far the runner-up must trail. 0 = a near-tie still counts as Found.
    margin: float = 0.0
    #  LinearHead only: how far the runner-up's probability must trail for this  class. Negative = the node's Probability Margin. 0 = a near-tie still  counts as Found.
    probability_margin: float = -1.0

    def pack(self, b: flatbuffers.Builder) -> int:
        _wire = _wire_table("ClassifyIntentClassThreshold")
        name_off = b.CreateString(self.name or "")
        _wire.ClassifyIntentClassThresholdStart(b)
        _wire.ClassifyIntentClassThresholdAddName(b, name_off)
        _wire.ClassifyIntentClassThresholdAddThreshold(b, self.threshold)
        _wire.ClassifyIntentClassThresholdAddMargin(b, self.margin)
        _wire.ClassifyIntentClassThresholdAddProbabilityMargin(b, self.probability_margin)
        return _wire.ClassifyIntentClassThresholdEnd(b)

    @classmethod
    def unpack(cls, t) -> "ClassifyIntentClassThreshold":
        return cls(
            name=_decode_fb_string(t.Name()),
            threshold=t.Threshold(),
            margin=t.Margin(),
            probability_margin=t.ProbabilityMargin(),
        )


#  One intent label for ClassifyIntentLLM.  Order in the parent `intents`
#  vector is letter order: entry 0 is A, entry 1 is B, …
@dataclass
class ClassifyIntentEntry:
    #  Label written to the output when this intent wins. The model never sees  it. Must be unique among the intents.
    id: Optional[str] = None
    #  Description of the intent the model reads, listed as "A. <prompt>",  "B. <prompt>", … in Intents order.
    prompt: Optional[str] = None

    def pack(self, b: flatbuffers.Builder) -> int:
        _wire = _wire_table("ClassifyIntentEntry")
        id_off = b.CreateString(self.id or "")
        prompt_off = b.CreateString(self.prompt or "")
        _wire.ClassifyIntentEntryStart(b)
        _wire.ClassifyIntentEntryAddId(b, id_off)
        _wire.ClassifyIntentEntryAddPrompt(b, prompt_off)
        return _wire.ClassifyIntentEntryEnd(b)

    @classmethod
    def unpack(cls, t) -> "ClassifyIntentEntry":
        return cls(
            id=_decode_fb_string(t.Id()),
            prompt=_decode_fb_string(t.Prompt()),
        )


#  Backend context construction. Null fields inherit ModelVariant then server
#  config, except `n_outputs_max` which CreateContext defaults to 1.
#  Structural at the field: these are baked into llama_context_params at
#  context creation, so a change means a new context and a lost KV cache.
@dataclass
class ContextOverrides:
    #  Number format of the context memory (KV cache). Smaller types save  memory at some quality cost. Inherit = the model's setting, else q8_0.
    kv_cache_type: KvCacheType = KvCacheType.Inherit
    #  Keep the context memory on the GPU. Can only turn it off, not on for a  model placed in RAM. Unset = server and model placement decide.
    offload_kqv: Optional[bool] = None
    #  Tokens processed per GPU step; sizes the working buffers. Unset = the  model's setting.
    n_ubatch: Optional[int] = None
    #  Leave unset. Advanced: how many positions return scores per step.
    n_outputs_max: Optional[int] = None
    #  Most tokens sent to the model in one call while reading the prompt.  Unset = the model's setting.
    n_batch: Optional[int] = None

    def pack(self, b: flatbuffers.Builder) -> int:
        _wire = _wire_table("ContextOverrides")
        _wire.ContextOverridesStart(b)
        _wire.ContextOverridesAddKvCacheType(b, int(self.kv_cache_type))
        if self.offload_kqv is not None:
            _wire.ContextOverridesAddOffloadKqv(b, self.offload_kqv)
        if self.n_ubatch is not None:
            _wire.ContextOverridesAddNUbatch(b, self.n_ubatch)
        if self.n_outputs_max is not None:
            _wire.ContextOverridesAddNOutputsMax(b, self.n_outputs_max)
        if self.n_batch is not None:
            _wire.ContextOverridesAddNBatch(b, self.n_batch)
        return _wire.ContextOverridesEnd(b)

    @classmethod
    def unpack(cls, t) -> "ContextOverrides":
        return cls(
            kv_cache_type=KvCacheType(t.KvCacheType()),
            offload_kqv=t.OffloadKqv(),
            n_ubatch=t.NUbatch(),
            n_outputs_max=t.NOutputsMax(),
            n_batch=t.NBatch(),
        )


#  One string a node can store inline or as a Text ID.
@dataclass
class LocalizableText:
    #  The text. Tick Localized to store a Text ID from the workflow text table.
    text: Optional[str] = None

    def pack(self, b: flatbuffers.Builder) -> int:
        _wire = _wire_table("LocalizableText")
        text_off = b.CreateString(self.text or "")
        _wire.LocalizableTextStart(b)
        _wire.LocalizableTextAddText(b, text_off)
        return _wire.LocalizableTextEnd(b)

    @classmethod
    def unpack(cls, t) -> "LocalizableText":
        return cls(
            text=_decode_fb_string(t.Text()),
        )


#  One LoRA adapter applied to an LLM node's context.
#  The GGUF adapter must have been trained for the node's base model; a file
#  made for another base fails agent creation. Loaded once per model and shared
#  by every context that names the same file.
@dataclass
class LoraAdapter:
    #  LoRA adapter file (.gguf), relative to the storage root. Must be trained  for the same base model as the node's model.
    path: Optional[str] = None
    #  Adapter strength. 1 = as trained, 0 = off.
    scale: float = 1.0

    def pack(self, b: flatbuffers.Builder) -> int:
        _wire = _wire_table("LoraAdapter")
        path_off = b.CreateString(self.path or "")
        _wire.LoraAdapterStart(b)
        _wire.LoraAdapterAddPath(b, path_off)
        _wire.LoraAdapterAddScale(b, self.scale)
        return _wire.LoraAdapterEnd(b)

    @classmethod
    def unpack(cls, t) -> "LoraAdapter":
        return cls(
            path=_decode_fb_string(t.Path()),
            scale=t.Scale(),
        )


#  Changes to how the model behaves for one LLM node, applied to the node's
#  llama context after it is created. Kept apart from ContextOverrides, which
#  only sizes memory and batching. Control vectors (steering) will join here.
@dataclass
class ModelAdaptation:
    #  LoRA adapters applied together, up to 8, each file once. Order does not  matter. Empty = none.
    loras: list[LoraAdapter] = None

    def pack(self, b: flatbuffers.Builder) -> int:
        _wire = _wire_table("ModelAdaptation")
        _loras_offs: list[int] = []
        if self.loras:
            _loras_offs = [item.pack(b) for item in self.loras]
        loras_vec = 0
        if _loras_offs:
            b.StartVector(4, len(_loras_offs), 4)
            for _off in reversed(_loras_offs):
                b.PrependUOffsetTRelative(_off)
            loras_vec = b.EndVector(len(_loras_offs))
        _wire.ModelAdaptationStart(b)
        if loras_vec:
            _wire.ModelAdaptationAddLoras(b, loras_vec)
        return _wire.ModelAdaptationEnd(b)

    @classmethod
    def unpack(cls, t) -> "ModelAdaptation":
        return cls(
            loras=[LoraAdapter.unpack(t.Loras(i)) for i in range(t.LorasLength())],
        )


#  Bounded streaming cleanup of roleplay artifacts in Generate /
#  GenerateAndSpeak output (speaker prefixes and paired markup spans).
#  All flags default off. Budgets are UTF-8 byte counts. Missing wire
#  sub-table is treated by the server as an explicit all-default/off table;
#  generated clients still materialize the sub-table (same invariant as
#  SamplingOverrides). No on_change — nodes read live params at Execute.
@dataclass
class OutputFilterOverrides:
    #  Remove a leading speaker tag such as "Bob: " from the answer, once per turn.
    strip_speaker_prefix: bool = False
    #  Longest speaker tag Strip Speaker Prefix looks for, in bytes.
    max_prefix_bytes: int = 16
    #  Remove text between asterisks, such as *smiles*.
    strip_asterisk_spans: bool = False
    #  Remove text in parentheses, such as (laughs).
    strip_paren_spans: bool = False
    #  Remove text in square brackets, such as [aside].
    strip_bracket_spans: bool = False
    #  Longest span the strip options can remove, in bytes. Longer spans are  kept as they are.
    max_span_bytes: int = 64

    def pack(self, b: flatbuffers.Builder) -> int:
        _wire = _wire_table("OutputFilterOverrides")
        _wire.OutputFilterOverridesStart(b)
        _wire.OutputFilterOverridesAddStripSpeakerPrefix(b, self.strip_speaker_prefix)
        _wire.OutputFilterOverridesAddMaxPrefixBytes(b, self.max_prefix_bytes)
        _wire.OutputFilterOverridesAddStripAsteriskSpans(b, self.strip_asterisk_spans)
        _wire.OutputFilterOverridesAddStripParenSpans(b, self.strip_paren_spans)
        _wire.OutputFilterOverridesAddStripBracketSpans(b, self.strip_bracket_spans)
        _wire.OutputFilterOverridesAddMaxSpanBytes(b, self.max_span_bytes)
        return _wire.OutputFilterOverridesEnd(b)

    @classmethod
    def unpack(cls, t) -> "OutputFilterOverrides":
        return cls(
            strip_speaker_prefix=t.StripSpeakerPrefix(),
            max_prefix_bytes=t.MaxPrefixBytes(),
            strip_asterisk_spans=t.StripAsteriskSpans(),
            strip_paren_spans=t.StripParenSpans(),
            strip_bracket_spans=t.StripBracketSpans(),
            max_span_bytes=t.MaxSpanBytes(),
        )


#  Sparse sampling override block.
#  Null on any field means "inherit the selected model's default".
#  No per-field (on_change) attributes: the outer sub-table field carries one
#  callback that re-resolves the whole block and commits derived state.
@dataclass
class SamplingOverrides:
    #  Randomness of the output: 0 = always the most likely token, 2 = very  random. Unset = the model's default.
    temperature: Optional[float] = None
    #  Nucleus sampling: pick only from the most likely tokens that together  reach this probability (0–1). Unset = the model's default.
    top_p: Optional[float] = None
    #  Pick only from this many most likely tokens. Unset = the model's default.
    top_k: Optional[int] = None
    #  Drop tokens less likely than this fraction of the top token (0–1).  Unset = the model's default.
    min_p: Optional[float] = None
    #  Longest answer this node may generate, in tokens. Must be smaller than  Context Size. Unset = the model's default.
    max_tokens: Optional[int] = None
    #  Random seed; the same seed and input give the same output.  Unset = the model's default.
    seed: Optional[int] = None
    #  Penalty for repeating recent tokens; 1 = none, higher = less repetition.  Unset = the model's default.
    repeat_penalty: Optional[float] = None
    #  Penalty for any token already used, pushing toward new topics.  Unset = the model's default.
    presence_penalty: Optional[float] = None
    #  Penalty that grows with how often a token was already used.  Unset = the model's default.
    frequency_penalty: Optional[float] = None

    def pack(self, b: flatbuffers.Builder) -> int:
        _wire = _wire_table("SamplingOverrides")
        _wire.SamplingOverridesStart(b)
        if self.temperature is not None:
            _wire.SamplingOverridesAddTemperature(b, self.temperature)
        if self.top_p is not None:
            _wire.SamplingOverridesAddTopP(b, self.top_p)
        if self.top_k is not None:
            _wire.SamplingOverridesAddTopK(b, self.top_k)
        if self.min_p is not None:
            _wire.SamplingOverridesAddMinP(b, self.min_p)
        if self.max_tokens is not None:
            _wire.SamplingOverridesAddMaxTokens(b, self.max_tokens)
        if self.seed is not None:
            _wire.SamplingOverridesAddSeed(b, self.seed)
        if self.repeat_penalty is not None:
            _wire.SamplingOverridesAddRepeatPenalty(b, self.repeat_penalty)
        if self.presence_penalty is not None:
            _wire.SamplingOverridesAddPresencePenalty(b, self.presence_penalty)
        if self.frequency_penalty is not None:
            _wire.SamplingOverridesAddFrequencyPenalty(b, self.frequency_penalty)
        return _wire.SamplingOverridesEnd(b)

    @classmethod
    def unpack(cls, t) -> "SamplingOverrides":
        return cls(
            temperature=t.Temperature(),
            top_p=t.TopP(),
            top_k=t.TopK(),
            min_p=t.MinP(),
            max_tokens=t.MaxTokens(),
            seed=t.Seed(),
            repeat_penalty=t.RepeatPenalty(),
            presence_penalty=t.PresencePenalty(),
            frequency_penalty=t.FrequencyPenalty(),
        )


#  A callable tool definition used for prompt construction by ToolCallNode.
#  The server does not execute tools; these are schema-only for SLM prompting.
@dataclass
class ToolDefinition:
    #  Tool name the model uses to call it, and the game receives with the call.
    name: Optional[str] = None
    #  What the tool does; the model reads this to decide when to call it.
    description: Optional[str] = None
    #  Values the model must supply when it calls this tool.
    parameters: list[ToolParamDefinition] = None

    def pack(self, b: flatbuffers.Builder) -> int:
        _wire = _wire_table("ToolDefinition")
        name_off = b.CreateString(self.name or "")
        description_off = b.CreateString(self.description or "")
        _parameters_offs: list[int] = []
        if self.parameters:
            _parameters_offs = [item.pack(b) for item in self.parameters]
        parameters_vec = 0
        if _parameters_offs:
            b.StartVector(4, len(_parameters_offs), 4)
            for _off in reversed(_parameters_offs):
                b.PrependUOffsetTRelative(_off)
            parameters_vec = b.EndVector(len(_parameters_offs))
        _wire.ToolDefinitionStart(b)
        _wire.ToolDefinitionAddName(b, name_off)
        _wire.ToolDefinitionAddDescription(b, description_off)
        if parameters_vec:
            _wire.ToolDefinitionAddParameters(b, parameters_vec)
        return _wire.ToolDefinitionEnd(b)

    @classmethod
    def unpack(cls, t) -> "ToolDefinition":
        return cls(
            name=_decode_fb_string(t.Name()),
            description=_decode_fb_string(t.Description()),
            parameters=[ToolParamDefinition.unpack(t.Parameters(i)) for i in range(t.ParametersLength())],
        )


#  One named parameter in a tool's schema (used in SLM prompt construction).
@dataclass
class ToolParamDefinition:
    #  Parameter name the model fills in when it calls the tool.
    name: Optional[str] = None
    #  JSON Schema type of the value, such as "string", "number" or "boolean".
    type: Optional[str] = None
    #  What the parameter means; the model reads this to fill it in.
    description: Optional[str] = None

    def pack(self, b: flatbuffers.Builder) -> int:
        _wire = _wire_table("ToolParamDefinition")
        name_off = b.CreateString(self.name or "")
        type_off = b.CreateString(self.type or "")
        description_off = b.CreateString(self.description or "")
        _wire.ToolParamDefinitionStart(b)
        _wire.ToolParamDefinitionAddName(b, name_off)
        _wire.ToolParamDefinitionAddType(b, type_off)
        _wire.ToolParamDefinitionAddDescription(b, description_off)
        return _wire.ToolParamDefinitionEnd(b)

    @classmethod
    def unpack(cls, t) -> "ToolParamDefinition":
        return cls(
            name=_decode_fb_string(t.Name()),
            type=_decode_fb_string(t.Type()),
            description=_decode_fb_string(t.Description()),
        )



# ── Node parameter dataclasses ────────────────────────────────────────────────

#  LLM-driven text generation node.
#  Renders a Mustache template, runs sampling, produces a streamed AnswerText.
@dataclass
class GenerateParams(NodeParamsBase):
    #  Language model this node runs. Empty = the workflow's Default Model Name.
    model_name: Optional[str] = None
    #  Context window for this node, in tokens; must fit the model's trained  maximum. 0 = the model's own size, else the server default.
    context_size: int = 0
    #  System message the model reads before the dialog. Empty = none.
    system_prompt: Optional[str] = None
    #  Name later nodes use to read this node's answer (in their Input, or as  the slot.<name> tag). Empty = this node's name.
    output_name: Optional[str] = None
    #  Text this node answers: the player's message or an earlier node's  output. Empty = the player's message.
    input: Optional[str] = None
    #  Mustache text added next to the Input (where: see Placement), for example  the slot.<name> tag or retrieved knowledge. Empty = none.
    template: Optional[str] = None
    #  Where Template goes: before or after the Input, as a system or a user  message.
    placement: Placement = Placement.BeforeUserAsSystem
    #  How the answer reaches the game: Streamed (token by token), Whole (once,  at the end), or None (kept for later nodes only).
    send: SendAnswer = SendAnswer.Streamed
    #  Whether later turns remember this answer as an assistant message.  None = forgotten after this turn.
    history_role: HistoryRole = HistoryRole.Assistant
    #  Overrides for the model's sampling settings (temperature, top-p, max  tokens…). Unset values keep the model's own.
    sampling: SamplingOverrides = None
    #  GBNF grammar the answer must follow; needs a `root` rule. Empty = free  text. Use it to force a format, such as JSON or a fixed set of lines.
    grammar: Optional[str] = None
    #  Node to run after the answer is generated. Empty = end the turn.
    default_exit: Optional[str] = None
    #  Replace __NAME__ markers in the answer with the values of agent  variables that allow output substitution. Not case-sensitive.
    substitute_agent_variables: bool = False
    #  Removes roleplay artifacts from the answer: "Bob:" prefixes, *actions*,  (asides), [notes]. All off by default.
    output_filter: OutputFilterOverrides = None
    #  Advanced memory and batching settings for this node's model (KV cache  type, GPU offload, batch sizes). Unset = inherit.
    context: ContextOverrides = None
    #  LoRA adapters applied to this node's model. Empty = the base model.
    adaptation: ModelAdaptation = None

    def pack(self, b: flatbuffers.Builder) -> tuple[int, int]:
        _wire = _wire_table("GenerateParams")
        _NP = _wire_union_type()
        model_name_off = b.CreateString(self.model_name or "")
        system_prompt_off = b.CreateString(self.system_prompt or "")
        output_name_off = b.CreateString(self.output_name or "")
        input_off = b.CreateString(self.input or "")
        template_off = b.CreateString(self.template or "")
        sampling_off = (self.sampling or SamplingOverrides()).pack(b)
        grammar_off = b.CreateString(self.grammar or "")
        default_exit_off = b.CreateString(self.default_exit or "")
        output_filter_off = (self.output_filter or OutputFilterOverrides()).pack(b)
        context_off = self.context.pack(b) if self.context is not None else 0
        adaptation_off = self.adaptation.pack(b) if self.adaptation is not None else 0
        _wire.GenerateParamsStart(b)
        _wire.GenerateParamsAddModelName(b, model_name_off)
        _wire.GenerateParamsAddContextSize(b, self.context_size)
        _wire.GenerateParamsAddSystemPrompt(b, system_prompt_off)
        _wire.GenerateParamsAddOutputName(b, output_name_off)
        _wire.GenerateParamsAddInput(b, input_off)
        _wire.GenerateParamsAddTemplate(b, template_off)
        _wire.GenerateParamsAddPlacement(b, int(self.placement))
        _wire.GenerateParamsAddSend(b, int(self.send))
        _wire.GenerateParamsAddHistoryRole(b, int(self.history_role))
        _wire.GenerateParamsAddSampling(b, sampling_off)
        _wire.GenerateParamsAddGrammar(b, grammar_off)
        _wire.GenerateParamsAddDefaultExit(b, default_exit_off)
        _wire.GenerateParamsAddSubstituteAgentVariables(b, self.substitute_agent_variables)
        _wire.GenerateParamsAddOutputFilter(b, output_filter_off)
        if context_off:
            _wire.GenerateParamsAddContext(b, context_off)
        if adaptation_off:
            _wire.GenerateParamsAddAdaptation(b, adaptation_off)
        return _wire.GenerateParamsEnd(b), _NP.GenerateParams

    @classmethod
    def unpack(cls, t) -> "GenerateParams":
        return cls(
            model_name=_decode_fb_string(t.ModelName()),
            context_size=t.ContextSize(),
            system_prompt=_decode_fb_string(t.SystemPrompt()),
            output_name=_decode_fb_string(t.OutputName()),
            input=_decode_fb_string(t.Input()),
            template=_decode_fb_string(t.Template()),
            placement=Placement(t.Placement()),
            send=SendAnswer(t.Send()),
            history_role=HistoryRole(t.HistoryRole()),
            sampling=SamplingOverrides.unpack(t.Sampling()) if t.Sampling() else None,
            grammar=_decode_fb_string(t.Grammar()),
            default_exit=_decode_fb_string(t.DefaultExit()),
            substitute_agent_variables=t.SubstituteAgentVariables(),
            output_filter=OutputFilterOverrides.unpack(t.OutputFilter()) if t.OutputFilter() else None,
            context=ContextOverrides.unpack(t.Context()) if t.Context() else None,
            adaptation=ModelAdaptation.unpack(t.Adaptation()) if t.Adaptation() else None,
        )


#  Regex guardrail node backed by session string storage.
#  Branches on whether the node's input slot text matches a pattern in the
#  storage.  Resolution priority (factory): named string_storage →
#  inline_strings → server-wide default (default-guardrail-patterns.txt from
#  server-config).
@dataclass
class RegexGuardrailParams(NodeParamsBase):
    #  File of regex patterns, one per line. Used instead of Inline Strings.  Both empty = the server's default patterns.
    string_storage: Optional[str] = None
    #  Regex patterns typed here; used when String Storage is empty.
    inline_strings: list[str] = None
    #  Text checked against the patterns: the player's message or an earlier  node's output. Empty = the player's message.
    input: Optional[str] = None
    #  Node to run when the Input matches a pattern. Empty = end the turn.
    triggered_exit: Optional[str] = None
    #  Node to run when no pattern matches. Empty = end the turn.
    not_triggered_exit: Optional[str] = None

    def pack(self, b: flatbuffers.Builder) -> tuple[int, int]:
        _wire = _wire_table("RegexGuardrailParams")
        _NP = _wire_union_type()
        string_storage_off = b.CreateString(self.string_storage or "")
        inline_strings_vec = _pack_string_vector(b, self.inline_strings or [])
        input_off = b.CreateString(self.input or "")
        triggered_exit_off = b.CreateString(self.triggered_exit or "")
        not_triggered_exit_off = b.CreateString(self.not_triggered_exit or "")
        _wire.RegexGuardrailParamsStart(b)
        _wire.RegexGuardrailParamsAddStringStorage(b, string_storage_off)
        if inline_strings_vec:
            _wire.RegexGuardrailParamsAddInlineStrings(b, inline_strings_vec)
        _wire.RegexGuardrailParamsAddInput(b, input_off)
        _wire.RegexGuardrailParamsAddTriggeredExit(b, triggered_exit_off)
        _wire.RegexGuardrailParamsAddNotTriggeredExit(b, not_triggered_exit_off)
        return _wire.RegexGuardrailParamsEnd(b), _NP.RegexGuardrailParams

    @classmethod
    def unpack(cls, t) -> "RegexGuardrailParams":
        return cls(
            string_storage=_decode_fb_string(t.StringStorage()),
            inline_strings=[_decode_fb_string(t.InlineStrings(i)) for i in range(t.InlineStringsLength())],
            input=_decode_fb_string(t.Input()),
            triggered_exit=_decode_fb_string(t.TriggeredExit()),
            not_triggered_exit=_decode_fb_string(t.NotTriggeredExit()),
        )


#  Canned-response node backed by session string storage.
#  Resolution priority (factory): named string_storage → lines →
#  server-wide default (default-canned-responses.txt from server-config).
@dataclass
class CannedResponseParams(NodeParamsBase):
    #  File of responses, one per line. Used instead of Lines.  Both empty = the server's default responses.
    string_storage: Optional[str] = None
    #  Which response comes next: Random, First (always the first), or  RoundRobin (each in turn).
    selection_strategy: CannedResponseSelectionStrategy = CannedResponseSelectionStrategy.RoundRobin
    #  Name later nodes use to read the chosen response (in their Input, or as  the slot.<name> tag). Empty = this node's name.
    output_name: Optional[str] = None
    #  How the response reaches the game: Whole (in one piece), Streamed, or  None (kept for later nodes only).
    send: SendAnswer = SendAnswer.Whole
    #  Whether later turns remember this response as an assistant message.  None = forgotten after this turn.
    history_role: HistoryRole = HistoryRole.Assistant
    #  Node to run after the response. Empty = end the turn.
    default_exit: Optional[str] = None
    #  Responses typed here; used when String Storage is empty.
    lines: list[LocalizableText] = None

    def pack(self, b: flatbuffers.Builder) -> tuple[int, int]:
        _wire = _wire_table("CannedResponseParams")
        _NP = _wire_union_type()
        string_storage_off = b.CreateString(self.string_storage or "")
        output_name_off = b.CreateString(self.output_name or "")
        default_exit_off = b.CreateString(self.default_exit or "")
        _lines_offs: list[int] = []
        if self.lines:
            _lines_offs = [item.pack(b) for item in self.lines]
        lines_vec = 0
        if _lines_offs:
            b.StartVector(4, len(_lines_offs), 4)
            for _off in reversed(_lines_offs):
                b.PrependUOffsetTRelative(_off)
            lines_vec = b.EndVector(len(_lines_offs))
        _wire.CannedResponseParamsStart(b)
        _wire.CannedResponseParamsAddStringStorage(b, string_storage_off)
        _wire.CannedResponseParamsAddSelectionStrategy(b, int(self.selection_strategy))
        _wire.CannedResponseParamsAddOutputName(b, output_name_off)
        _wire.CannedResponseParamsAddSend(b, int(self.send))
        _wire.CannedResponseParamsAddHistoryRole(b, int(self.history_role))
        _wire.CannedResponseParamsAddDefaultExit(b, default_exit_off)
        if lines_vec:
            _wire.CannedResponseParamsAddLines(b, lines_vec)
        return _wire.CannedResponseParamsEnd(b), _NP.CannedResponseParams

    @classmethod
    def unpack(cls, t) -> "CannedResponseParams":
        return cls(
            string_storage=_decode_fb_string(t.StringStorage()),
            selection_strategy=CannedResponseSelectionStrategy(t.SelectionStrategy()),
            output_name=_decode_fb_string(t.OutputName()),
            send=SendAnswer(t.Send()),
            history_role=HistoryRole(t.HistoryRole()),
            default_exit=_decode_fb_string(t.DefaultExit()),
            lines=[LocalizableText.unpack(t.Lines(i)) for i in range(t.LinesLength())],
        )


#  LLM-driven tool-call node.
#  Constructs a tool-call prompt, runs sampling, parses the result.
@dataclass
class ToolCallParams(NodeParamsBase):
    #  Language model this node runs. Empty = the workflow's Default Model Name.
    model_name: Optional[str] = None
    #  Context window for this node, in tokens; must fit the model's trained  maximum. 0 = 2048.
    context_size: int = 0
    #  System message the model reads before the dialog. Empty = none.
    system_prompt: Optional[str] = None
    #  Text the model reads to decide on a tool call: the player's message or  an earlier node's output. Empty = the player's message.
    input: Optional[str] = None
    #  Not used. Kept so older workflows still load.
    tool_call_format: Optional[str] = None
    #  Tools the model may call, each with a name, description and parameters.  The game carries out the call; the server only detects it.
    tools: list[ToolDefinition] = None
    #  DetectOnly: call a tool or say nothing. CallOrAnswer: call a tool or  answer in text. RequireCall: must call a tool.
    mode: ToolCallMode = ToolCallMode.CallOrAnswer
    #  Allow several tool calls in one turn, if the model's chat template  supports it.
    parallel_tool_calls: bool = False
    #  Overrides for the model's sampling settings (temperature, top-p, max  tokens…). Unset values keep the model's own.
    sampling: SamplingOverrides = None
    #  Node to run when the model calls a tool. Empty = end the turn.
    tool_called_exit: Optional[str] = None
    #  Node to run when no tool is called (under CallOrAnswer, after the text  answer). Empty = end the turn.
    no_tool_called_exit: Optional[str] = None
    #  After a call: whether to tell the game (Notify), wait for it (Pause,  AwaitResult), and record an acknowledgement in history (…Acknowledge).
    disposition: ToolCallDisposition = ToolCallDisposition.Acknowledge
    #  Tool result recorded in history by the …Acknowledge dispositions.  Empty = "ok".
    acknowledge_text: Optional[str] = None
    #  How long a pausing Disposition waits for the game, in ms. 0 = the server  default (wait forever in released builds). On timeout the turn ends.
    pause_timeout_ms: int = 0
    #  Advanced memory and batching settings for this node's model (KV cache  type, GPU offload, batch sizes). Unset = inherit.
    context: ContextOverrides = None
    #  LoRA adapters applied to this node's model. Empty = the base model.
    adaptation: ModelAdaptation = None

    def pack(self, b: flatbuffers.Builder) -> tuple[int, int]:
        _wire = _wire_table("ToolCallParams")
        _NP = _wire_union_type()
        model_name_off = b.CreateString(self.model_name or "")
        system_prompt_off = b.CreateString(self.system_prompt or "")
        input_off = b.CreateString(self.input or "")
        tool_call_format_off = b.CreateString(self.tool_call_format or "")
        _tools_offs: list[int] = []
        if self.tools:
            _tools_offs = [item.pack(b) for item in self.tools]
        tools_vec = 0
        if _tools_offs:
            b.StartVector(4, len(_tools_offs), 4)
            for _off in reversed(_tools_offs):
                b.PrependUOffsetTRelative(_off)
            tools_vec = b.EndVector(len(_tools_offs))
        sampling_off = (self.sampling or SamplingOverrides()).pack(b)
        tool_called_exit_off = b.CreateString(self.tool_called_exit or "")
        no_tool_called_exit_off = b.CreateString(self.no_tool_called_exit or "")
        acknowledge_text_off = b.CreateString(self.acknowledge_text or "")
        context_off = self.context.pack(b) if self.context is not None else 0
        adaptation_off = self.adaptation.pack(b) if self.adaptation is not None else 0
        _wire.ToolCallParamsStart(b)
        _wire.ToolCallParamsAddModelName(b, model_name_off)
        _wire.ToolCallParamsAddContextSize(b, self.context_size)
        _wire.ToolCallParamsAddSystemPrompt(b, system_prompt_off)
        _wire.ToolCallParamsAddInput(b, input_off)
        _wire.ToolCallParamsAddToolCallFormat(b, tool_call_format_off)
        if tools_vec:
            _wire.ToolCallParamsAddTools(b, tools_vec)
        _wire.ToolCallParamsAddMode(b, int(self.mode))
        _wire.ToolCallParamsAddParallelToolCalls(b, self.parallel_tool_calls)
        _wire.ToolCallParamsAddSampling(b, sampling_off)
        _wire.ToolCallParamsAddToolCalledExit(b, tool_called_exit_off)
        _wire.ToolCallParamsAddNoToolCalledExit(b, no_tool_called_exit_off)
        _wire.ToolCallParamsAddDisposition(b, int(self.disposition))
        _wire.ToolCallParamsAddAcknowledgeText(b, acknowledge_text_off)
        _wire.ToolCallParamsAddPauseTimeoutMs(b, self.pause_timeout_ms)
        if context_off:
            _wire.ToolCallParamsAddContext(b, context_off)
        if adaptation_off:
            _wire.ToolCallParamsAddAdaptation(b, adaptation_off)
        return _wire.ToolCallParamsEnd(b), _NP.ToolCallParams

    @classmethod
    def unpack(cls, t) -> "ToolCallParams":
        return cls(
            model_name=_decode_fb_string(t.ModelName()),
            context_size=t.ContextSize(),
            system_prompt=_decode_fb_string(t.SystemPrompt()),
            input=_decode_fb_string(t.Input()),
            tool_call_format=_decode_fb_string(t.ToolCallFormat()),
            tools=[ToolDefinition.unpack(t.Tools(i)) for i in range(t.ToolsLength())],
            mode=ToolCallMode(t.Mode()),
            parallel_tool_calls=t.ParallelToolCalls(),
            sampling=SamplingOverrides.unpack(t.Sampling()) if t.Sampling() else None,
            tool_called_exit=_decode_fb_string(t.ToolCalledExit()),
            no_tool_called_exit=_decode_fb_string(t.NoToolCalledExit()),
            disposition=ToolCallDisposition(t.Disposition()),
            acknowledge_text=_decode_fb_string(t.AcknowledgeText()),
            pause_timeout_ms=t.PauseTimeoutMs(),
            context=ContextOverrides.unpack(t.Context()) if t.Context() else None,
            adaptation=ModelAdaptation.unpack(t.Adaptation()) if t.Adaptation() else None,
        )


#  RAG retrieval node.  Embeds the HumanMessage, searches an embedded storage,
#  and attaches a KnowledgeComponent to the current interaction.
@dataclass
class RetrieveParams(NodeParamsBase):
    #  Embedded knowledge file to search. Used when Source Kind is From File;  leave empty with From Name.
    embedded_string_storage: Optional[str] = None
    #  Text to search with: the player's message or an earlier node's output.  Empty = the player's message.
    input: Optional[str] = None
    #  How many matching chunks to return.
    top_k: int = 2
    #  Max cosine distance for a chunk to count (0 = identical, 2 = opposite).  0 = no limit. Ignored in Lexical mode.
    threshold: float = 0.5
    #  Dense = match by meaning. Lexical = match by keywords (BM25).  Hybrid = both, merged.
    retrieval_mode: RetrievalMode = RetrievalMode.Dense
    #  Hybrid only: how strongly the merge favours top-ranked hits. Higher =  flatter. 60 is the standard value.
    rrf_k: int = 60
    #  Name templates use for these results: the knowledge_<source> tag.  Empty = this node's name.
    source: Optional[str] = None
    #  JSON filter on chunk metadata; only matching chunks are searched.  Empty = no filter.
    filter: Optional[str] = None
    #  Node to run when at least one chunk is found. Empty = end the turn.
    found_exit: Optional[str] = None
    #  Node to run when nothing is found. Empty = end the turn.
    not_found_exit: Optional[str] = None
    #  Memory store to search, by name. Used when Source Kind is From Name.  May include agent variables (var.*).
    storage_name: Optional[str] = None
    #  Record schema of the store. Required with From Name; with From File,  checked against the file.
    schema: Optional[str] = None
    #  From File = a prebuilt knowledge file. From Name = a memory store the  game fills during play (Write To Memory).
    source_kind: KnowledgeSourceKind = KnowledgeSourceKind.FromFile

    def pack(self, b: flatbuffers.Builder) -> tuple[int, int]:
        _wire = _wire_table("RetrieveParams")
        _NP = _wire_union_type()
        embedded_string_storage_off = b.CreateString(self.embedded_string_storage or "")
        input_off = b.CreateString(self.input or "")
        source_off = b.CreateString(self.source or "")
        filter_off = b.CreateString(self.filter or "")
        found_exit_off = b.CreateString(self.found_exit or "")
        not_found_exit_off = b.CreateString(self.not_found_exit or "")
        storage_name_off = b.CreateString(self.storage_name or "")
        schema_off = b.CreateString(self.schema or "")
        _wire.RetrieveParamsStart(b)
        _wire.RetrieveParamsAddEmbeddedStringStorage(b, embedded_string_storage_off)
        _wire.RetrieveParamsAddInput(b, input_off)
        _wire.RetrieveParamsAddTopK(b, self.top_k)
        _wire.RetrieveParamsAddThreshold(b, self.threshold)
        _wire.RetrieveParamsAddRetrievalMode(b, int(self.retrieval_mode))
        _wire.RetrieveParamsAddRrfK(b, self.rrf_k)
        _wire.RetrieveParamsAddSource(b, source_off)
        _wire.RetrieveParamsAddFilter(b, filter_off)
        _wire.RetrieveParamsAddFoundExit(b, found_exit_off)
        _wire.RetrieveParamsAddNotFoundExit(b, not_found_exit_off)
        _wire.RetrieveParamsAddStorageName(b, storage_name_off)
        _wire.RetrieveParamsAddSchema(b, schema_off)
        _wire.RetrieveParamsAddSourceKind(b, int(self.source_kind))
        return _wire.RetrieveParamsEnd(b), _NP.RetrieveParams

    @classmethod
    def unpack(cls, t) -> "RetrieveParams":
        return cls(
            embedded_string_storage=_decode_fb_string(t.EmbeddedStringStorage()),
            input=_decode_fb_string(t.Input()),
            top_k=t.TopK(),
            threshold=t.Threshold(),
            retrieval_mode=RetrievalMode(t.RetrievalMode()),
            rrf_k=t.RrfK(),
            source=_decode_fb_string(t.Source()),
            filter=_decode_fb_string(t.Filter()),
            found_exit=_decode_fb_string(t.FoundExit()),
            not_found_exit=_decode_fb_string(t.NotFoundExit()),
            storage_name=_decode_fb_string(t.StorageName()),
            schema=_decode_fb_string(t.Schema()),
            source_kind=KnowledgeSourceKind(t.SourceKind()),
        )


#  Plain instruction node.  Attaches a kind=Instruction SlotComponent to the
#  current interaction so downstream Mustache templates can reference it.
@dataclass
class InstructionParams(NodeParamsBase):
    #  Text later nodes can insert into their prompts, as the slot.<Output Name> tag  or through the #instructions list.
    instruction: Optional[str] = None
    #  Name later nodes use to read the Instruction (in their Input, or as  the slot.<name> tag). Empty = this node's name.
    output_name: Optional[str] = None
    #  Node to run next. Empty = end the turn.
    default_exit: Optional[str] = None

    def pack(self, b: flatbuffers.Builder) -> tuple[int, int]:
        _wire = _wire_table("InstructionParams")
        _NP = _wire_union_type()
        instruction_off = b.CreateString(self.instruction or "")
        output_name_off = b.CreateString(self.output_name or "")
        default_exit_off = b.CreateString(self.default_exit or "")
        _wire.InstructionParamsStart(b)
        _wire.InstructionParamsAddInstruction(b, instruction_off)
        _wire.InstructionParamsAddOutputName(b, output_name_off)
        _wire.InstructionParamsAddDefaultExit(b, default_exit_off)
        return _wire.InstructionParamsEnd(b), _NP.InstructionParams

    @classmethod
    def unpack(cls, t) -> "InstructionParams":
        return cls(
            instruction=_decode_fb_string(t.Instruction()),
            output_name=_decode_fb_string(t.OutputName()),
            default_exit=_decode_fb_string(t.DefaultExit()),
        )


#  Intent classification node (embedding-based).
#  Searches a labelled embedded storage and attaches an IntentionComponent
#  on Found and on Unsure.
@dataclass
class ClassifyIntentParams(NodeParamsBase):
    #  Embedded file of example phrases, each labelled with its intent.
    embedded_string_storage: Optional[str] = None
    #  Text to classify: the player's message or an earlier node's output.  Empty = the player's message.
    input: Optional[str] = None
    #  Metadata field in that file that holds each example's intent label.
    metadata_field: Optional[str] = None
    #  Max cosine distance of the closest example (0 = identical,  2 = opposite). Farther = Not Found.
    threshold: float = 0.25
    #  JSON filter on example metadata; only matching examples are compared.  Empty = no filter.
    filter: Optional[str] = None
    #  When to send the game an intent_classified event: Disabled, OnFound  (Found exit only), or Always.
    notify_client: NotifyClient = NotifyClient.Disabled
    #  How many closest examples to report in diagnostics. Routing always uses  the closest one.
    diagnostic_topk: int = 5
    #  Node to run when the closest example is within Threshold.  Empty = end the turn.
    found_exit: Optional[str] = None
    #  Node to run when no example is close enough. Empty = end the turn.
    not_found_exit: Optional[str] = None
    #  Nearest Example scores the closest phrasing. Label Centroid scores the  centre of the label's phrasings. Linear Head ranks labels by a classifier  trained on all phrasings at bake time; Probability Margin decides Unsure.
    match_mode: IntentMatchMode = IntentMatchMode.NearestExample
    #  How far the next-best label must trail the winner. 0 (the default) never  takes the Unsure exit, so existing graphs route exactly as before.
    margin: float = 0.0
    #  When on, each label's class (Class Field) may supply its own threshold  and margin. A class with no entry uses the node's Threshold and Margin.  Turn this on when some intents are costlier to get wrong than others.
    per_class_thresholds: bool = False
    #  Metadata field that names each example's class. Required while  Per-class Thresholds is on. Every example of one label must agree.
    class_field: Optional[str] = None
    #  Threshold, margin and probability margin for the classes that should  not use the node's.
    class_thresholds: list[ClassifyIntentClassThreshold] = None
    #  Node to run when the best label is close enough but the runner-up is  too close to call. Empty = end the turn. The event still carries the  best label, with not_found_reason "below_margin".
    unsure_exit: Optional[str] = None
    #  Checked on the winning label's nearest example, after the threshold  and before the margin. A failing label is Not Found with reason  "gated", and the runner-up does not take its place. Empty = no gate.
    gate_filter: Optional[str] = None
    #  Linear Head only: how far the winner's probability must lead the  runner-up's (0-1). Less = Unsure. Margin is not used in that mode.  A class threshold entry can set its own.
    probability_margin: float = 0.25

    def pack(self, b: flatbuffers.Builder) -> tuple[int, int]:
        _wire = _wire_table("ClassifyIntentParams")
        _NP = _wire_union_type()
        embedded_string_storage_off = b.CreateString(self.embedded_string_storage or "")
        input_off = b.CreateString(self.input or "")
        metadata_field_off = b.CreateString(self.metadata_field or "")
        filter_off = b.CreateString(self.filter or "")
        found_exit_off = b.CreateString(self.found_exit or "")
        not_found_exit_off = b.CreateString(self.not_found_exit or "")
        class_field_off = b.CreateString(self.class_field or "")
        _class_thresholds_offs: list[int] = []
        if self.class_thresholds:
            _class_thresholds_offs = [item.pack(b) for item in self.class_thresholds]
        class_thresholds_vec = 0
        if _class_thresholds_offs:
            b.StartVector(4, len(_class_thresholds_offs), 4)
            for _off in reversed(_class_thresholds_offs):
                b.PrependUOffsetTRelative(_off)
            class_thresholds_vec = b.EndVector(len(_class_thresholds_offs))
        unsure_exit_off = b.CreateString(self.unsure_exit or "")
        gate_filter_off = b.CreateString(self.gate_filter or "")
        _wire.ClassifyIntentParamsStart(b)
        _wire.ClassifyIntentParamsAddEmbeddedStringStorage(b, embedded_string_storage_off)
        _wire.ClassifyIntentParamsAddInput(b, input_off)
        _wire.ClassifyIntentParamsAddMetadataField(b, metadata_field_off)
        _wire.ClassifyIntentParamsAddThreshold(b, self.threshold)
        _wire.ClassifyIntentParamsAddFilter(b, filter_off)
        _wire.ClassifyIntentParamsAddNotifyClient(b, int(self.notify_client))
        _wire.ClassifyIntentParamsAddDiagnosticTopk(b, self.diagnostic_topk)
        _wire.ClassifyIntentParamsAddFoundExit(b, found_exit_off)
        _wire.ClassifyIntentParamsAddNotFoundExit(b, not_found_exit_off)
        _wire.ClassifyIntentParamsAddMatchMode(b, int(self.match_mode))
        _wire.ClassifyIntentParamsAddMargin(b, self.margin)
        _wire.ClassifyIntentParamsAddPerClassThresholds(b, self.per_class_thresholds)
        _wire.ClassifyIntentParamsAddClassField(b, class_field_off)
        if class_thresholds_vec:
            _wire.ClassifyIntentParamsAddClassThresholds(b, class_thresholds_vec)
        _wire.ClassifyIntentParamsAddUnsureExit(b, unsure_exit_off)
        _wire.ClassifyIntentParamsAddGateFilter(b, gate_filter_off)
        _wire.ClassifyIntentParamsAddProbabilityMargin(b, self.probability_margin)
        return _wire.ClassifyIntentParamsEnd(b), _NP.ClassifyIntentParams

    @classmethod
    def unpack(cls, t) -> "ClassifyIntentParams":
        return cls(
            embedded_string_storage=_decode_fb_string(t.EmbeddedStringStorage()),
            input=_decode_fb_string(t.Input()),
            metadata_field=_decode_fb_string(t.MetadataField()),
            threshold=t.Threshold(),
            filter=_decode_fb_string(t.Filter()),
            notify_client=NotifyClient(t.NotifyClient()),
            diagnostic_topk=t.DiagnosticTopk(),
            found_exit=_decode_fb_string(t.FoundExit()),
            not_found_exit=_decode_fb_string(t.NotFoundExit()),
            match_mode=IntentMatchMode(t.MatchMode()),
            margin=t.Margin(),
            per_class_thresholds=t.PerClassThresholds(),
            class_field=_decode_fb_string(t.ClassField()),
            class_thresholds=[ClassifyIntentClassThreshold.unpack(t.ClassThresholds(i)) for i in range(t.ClassThresholdsLength())],
            unsure_exit=_decode_fb_string(t.UnsureExit()),
            gate_filter=_decode_fb_string(t.GateFilter()),
            probability_margin=t.ProbabilityMargin(),
        )


#  Intent classification node (LLM first-token logprob over letter candidates).
#  Scores labels via a dedicated LLM, attaches an IntentionComponent on found,
#  and writes the decision to slot.<output_name>.
@dataclass
class ClassifyIntentLLMParams(NodeParamsBase):
    #  Language model that scores the intents. Empty = the workflow's Default  Model Name.
    model_name: Optional[str] = None
    #  Context window for this node, in tokens; must fit the model's trained  maximum. 0 = 2048.
    context_size: int = 0
    #  Instructions for the classifier. Must include the intents_block tag (the  lettered intent list); the letters tag ("A, B, C") is optional.
    system_prompt: Optional[str] = None
    #  The intents to choose from, 2–26. Each has an id (the label written to  the output) and a description the model reads.
    intents: list[ClassifyIntentEntry] = None
    #  Text to classify: the player's message or an earlier node's output.  Empty = the player's message.
    input: Optional[str] = None
    #  Name later nodes use to read the result: the winning intent id, or Not  Found Intent. Empty = this node's name.
    output_name: Optional[str] = None
    #  How many earlier dialog turns the classifier sees. 0 = the current  message only.
    history_turns: int = 2
    #  Minimum probability (0–1) the winning intent needs; below it = Not Found.
    threshold: float = 0.5
    #  Minimum lead (0–1) of the winner over the runner-up; less = Not Found.
    margin: float = 0.15
    #  Sharpens (below 1) or flattens (above 1) the probabilities before  Threshold and Margin. 0 = unchanged.
    temperature: float = 0.0
    #  When to send the game an intent_llm_classified event: Disabled, OnFound  (Found exit only), or Always.
    notify_client: NotifyClient = NotifyClient.Disabled
    #  Intent id that means "none of these": if it wins, take Not Found. Also  the output on Not Found. May be #uncertain or empty.
    not_found_intent: Optional[str] = None
    #  Node to run when an intent wins clearly (passes Threshold and Margin).  Empty = end the turn.
    found_exit: Optional[str] = None
    #  Node to run when no intent wins clearly. Empty = end the turn.
    not_found_exit: Optional[str] = None
    #  Advanced memory and batching settings for this node's model (KV cache  type, GPU offload, batch sizes). Unset = inherit.
    context: ContextOverrides = None
    #  LoRA adapters applied to this node's model. Empty = the base model.
    adaptation: ModelAdaptation = None

    def pack(self, b: flatbuffers.Builder) -> tuple[int, int]:
        _wire = _wire_table("ClassifyIntentLLMParams")
        _NP = _wire_union_type()
        model_name_off = b.CreateString(self.model_name or "")
        system_prompt_off = b.CreateString(self.system_prompt or "")
        _intents_offs: list[int] = []
        if self.intents:
            _intents_offs = [item.pack(b) for item in self.intents]
        intents_vec = 0
        if _intents_offs:
            b.StartVector(4, len(_intents_offs), 4)
            for _off in reversed(_intents_offs):
                b.PrependUOffsetTRelative(_off)
            intents_vec = b.EndVector(len(_intents_offs))
        input_off = b.CreateString(self.input or "")
        output_name_off = b.CreateString(self.output_name or "")
        not_found_intent_off = b.CreateString(self.not_found_intent or "")
        found_exit_off = b.CreateString(self.found_exit or "")
        not_found_exit_off = b.CreateString(self.not_found_exit or "")
        context_off = self.context.pack(b) if self.context is not None else 0
        adaptation_off = self.adaptation.pack(b) if self.adaptation is not None else 0
        _wire.ClassifyIntentLLMParamsStart(b)
        _wire.ClassifyIntentLLMParamsAddModelName(b, model_name_off)
        _wire.ClassifyIntentLLMParamsAddContextSize(b, self.context_size)
        _wire.ClassifyIntentLLMParamsAddSystemPrompt(b, system_prompt_off)
        if intents_vec:
            _wire.ClassifyIntentLLMParamsAddIntents(b, intents_vec)
        _wire.ClassifyIntentLLMParamsAddInput(b, input_off)
        _wire.ClassifyIntentLLMParamsAddOutputName(b, output_name_off)
        _wire.ClassifyIntentLLMParamsAddHistoryTurns(b, self.history_turns)
        _wire.ClassifyIntentLLMParamsAddThreshold(b, self.threshold)
        _wire.ClassifyIntentLLMParamsAddMargin(b, self.margin)
        _wire.ClassifyIntentLLMParamsAddTemperature(b, self.temperature)
        _wire.ClassifyIntentLLMParamsAddNotifyClient(b, int(self.notify_client))
        _wire.ClassifyIntentLLMParamsAddNotFoundIntent(b, not_found_intent_off)
        _wire.ClassifyIntentLLMParamsAddFoundExit(b, found_exit_off)
        _wire.ClassifyIntentLLMParamsAddNotFoundExit(b, not_found_exit_off)
        if context_off:
            _wire.ClassifyIntentLLMParamsAddContext(b, context_off)
        if adaptation_off:
            _wire.ClassifyIntentLLMParamsAddAdaptation(b, adaptation_off)
        return _wire.ClassifyIntentLLMParamsEnd(b), _NP.ClassifyIntentLLMParams

    @classmethod
    def unpack(cls, t) -> "ClassifyIntentLLMParams":
        return cls(
            model_name=_decode_fb_string(t.ModelName()),
            context_size=t.ContextSize(),
            system_prompt=_decode_fb_string(t.SystemPrompt()),
            intents=[ClassifyIntentEntry.unpack(t.Intents(i)) for i in range(t.IntentsLength())],
            input=_decode_fb_string(t.Input()),
            output_name=_decode_fb_string(t.OutputName()),
            history_turns=t.HistoryTurns(),
            threshold=t.Threshold(),
            margin=t.Margin(),
            temperature=t.Temperature(),
            notify_client=NotifyClient(t.NotifyClient()),
            not_found_intent=_decode_fb_string(t.NotFoundIntent()),
            found_exit=_decode_fb_string(t.FoundExit()),
            not_found_exit=_decode_fb_string(t.NotFoundExit()),
            context=ContextOverrides.unpack(t.Context()) if t.Context() else None,
            adaptation=ModelAdaptation.unpack(t.Adaptation()) if t.Adaptation() else None,
        )


#  Maps an intent label to an instruction text from a Map-kind string storage.
#  Resolution priority (factory): named string_storage → inline_keys + instructions
#  (Map-kind in-memory storage built from the equal-length pair).
@dataclass
class IntentToInstructionParams(NodeParamsBase):
    #  Storage file that maps intent labels to instruction text. Used instead  of Inline Keys and Instructions.
    string_storage: Optional[str] = None
    #  Intent labels, paired by position with Instructions. Used when String  Storage is empty.
    inline_keys: list[str] = None
    #  Name later nodes use to read the chosen instruction (in their Input, or  as the slot.<name> tag). Empty = this node's name.
    output_name: Optional[str] = None
    #  Node to run next. Empty = end the turn.
    default_exit: Optional[str] = None
    #  Instruction text for each label in Inline Keys, in the same order.
    instructions: list[LocalizableText] = None

    def pack(self, b: flatbuffers.Builder) -> tuple[int, int]:
        _wire = _wire_table("IntentToInstructionParams")
        _NP = _wire_union_type()
        string_storage_off = b.CreateString(self.string_storage or "")
        inline_keys_vec = _pack_string_vector(b, self.inline_keys or [])
        output_name_off = b.CreateString(self.output_name or "")
        default_exit_off = b.CreateString(self.default_exit or "")
        _instructions_offs: list[int] = []
        if self.instructions:
            _instructions_offs = [item.pack(b) for item in self.instructions]
        instructions_vec = 0
        if _instructions_offs:
            b.StartVector(4, len(_instructions_offs), 4)
            for _off in reversed(_instructions_offs):
                b.PrependUOffsetTRelative(_off)
            instructions_vec = b.EndVector(len(_instructions_offs))
        _wire.IntentToInstructionParamsStart(b)
        _wire.IntentToInstructionParamsAddStringStorage(b, string_storage_off)
        if inline_keys_vec:
            _wire.IntentToInstructionParamsAddInlineKeys(b, inline_keys_vec)
        _wire.IntentToInstructionParamsAddOutputName(b, output_name_off)
        _wire.IntentToInstructionParamsAddDefaultExit(b, default_exit_off)
        if instructions_vec:
            _wire.IntentToInstructionParamsAddInstructions(b, instructions_vec)
        return _wire.IntentToInstructionParamsEnd(b), _NP.IntentToInstructionParams

    @classmethod
    def unpack(cls, t) -> "IntentToInstructionParams":
        return cls(
            string_storage=_decode_fb_string(t.StringStorage()),
            inline_keys=[_decode_fb_string(t.InlineKeys(i)) for i in range(t.InlineKeysLength())],
            output_name=_decode_fb_string(t.OutputName()),
            default_exit=_decode_fb_string(t.DefaultExit()),
            instructions=[LocalizableText.unpack(t.Instructions(i)) for i in range(t.InstructionsLength())],
        )


#  LLM-driven text generation + streaming TTS synthesis in a single fused node.
#  Streams LLM tokens, segments them into sentences, synthesizes each sentence
#  on a dedicated TTS strand, and emits PCM frames via OnTtsAudio callbacks.
#  The voice (model, speaker, delivery mode, visemes) belongs to the agent:
#  CreateAgentRequest.voice. Agent creation fails without one (3025).
@dataclass
class GenerateAndSpeakParams(NodeParamsBase):
    IS_TTS_CONSUMER: ClassVar[bool] = True
    #  Language model this node runs. Empty = the workflow's Default Model Name.
    model_name: Optional[str] = None
    #  Context window for this node, in tokens; must fit the model's trained  maximum. 0 = the model's own size, else the server default.
    context_size: int = 0
    #  System message the model reads before the dialog. Empty = none.
    system_prompt: Optional[str] = None
    #  Text this node answers: the player's message or an earlier node's  output. Empty = the player's message.
    input: Optional[str] = None
    #  Mustache text added next to the Input (where: see Placement), for example  the slot.<name> tag or retrieved knowledge. Empty = none.
    template: Optional[str] = None
    #  Where Template goes: before or after the Input, as a system or a user  message.
    placement: Placement = Placement.BeforeUserAsSystem
    #  Name later nodes use to read this node's answer (in their Input, or as  the slot.<name> tag). Empty = this node's name.
    output_name: Optional[str] = None
    #  Whether later turns remember this answer as an assistant message.  None = forgotten after this turn.
    history_role: HistoryRole = HistoryRole.Assistant
    #  Overrides for the model's sampling settings (temperature, top-p, max  tokens…). Unset values keep the model's own.
    sampling: SamplingOverrides = None
    #  GBNF grammar the spoken answer must follow; needs a `root` rule. Empty =  free text. Use it to limit speech to a fixed set of lines.
    grammar: Optional[str] = None
    #  Minimum length of a spoken chunk before a sentence end cuts it (CJK  characters count double). Lower = speech starts sooner, more TTS calls.
    min_sentence_chars: int = 12
    #  Lets the first chunk end early, at a comma, dash or space once it is  this long, so speech starts sooner. 0 = off; try 48.
    first_chunk_max_chars: int = 0
    #  Node to run after the answer is generated and spoken. Empty = end the  turn.
    default_exit: Optional[str] = None
    #  Replace __NAME__ markers in the answer with the values of agent  variables that allow output substitution. Not case-sensitive.
    substitute_agent_variables: bool = False
    #  Removes roleplay artifacts before they are spoken: "Bob:" prefixes,  *actions*, (asides), [notes]. All off by default.
    output_filter: OutputFilterOverrides = None
    #  Advanced memory and batching settings for this node's model (KV cache  type, GPU offload, batch sizes). Unset = inherit.
    context: ContextOverrides = None
    #  LoRA adapters applied to this node's model. Empty = the base model.
    adaptation: ModelAdaptation = None

    def pack(self, b: flatbuffers.Builder) -> tuple[int, int]:
        _wire = _wire_table("GenerateAndSpeakParams")
        _NP = _wire_union_type()
        model_name_off = b.CreateString(self.model_name or "")
        system_prompt_off = b.CreateString(self.system_prompt or "")
        input_off = b.CreateString(self.input or "")
        template_off = b.CreateString(self.template or "")
        output_name_off = b.CreateString(self.output_name or "")
        sampling_off = (self.sampling or SamplingOverrides()).pack(b)
        grammar_off = b.CreateString(self.grammar or "")
        default_exit_off = b.CreateString(self.default_exit or "")
        output_filter_off = (self.output_filter or OutputFilterOverrides()).pack(b)
        context_off = self.context.pack(b) if self.context is not None else 0
        adaptation_off = self.adaptation.pack(b) if self.adaptation is not None else 0
        _wire.GenerateAndSpeakParamsStart(b)
        _wire.GenerateAndSpeakParamsAddModelName(b, model_name_off)
        _wire.GenerateAndSpeakParamsAddContextSize(b, self.context_size)
        _wire.GenerateAndSpeakParamsAddSystemPrompt(b, system_prompt_off)
        _wire.GenerateAndSpeakParamsAddInput(b, input_off)
        _wire.GenerateAndSpeakParamsAddTemplate(b, template_off)
        _wire.GenerateAndSpeakParamsAddPlacement(b, int(self.placement))
        _wire.GenerateAndSpeakParamsAddOutputName(b, output_name_off)
        _wire.GenerateAndSpeakParamsAddHistoryRole(b, int(self.history_role))
        _wire.GenerateAndSpeakParamsAddSampling(b, sampling_off)
        _wire.GenerateAndSpeakParamsAddGrammar(b, grammar_off)
        _wire.GenerateAndSpeakParamsAddMinSentenceChars(b, self.min_sentence_chars)
        _wire.GenerateAndSpeakParamsAddFirstChunkMaxChars(b, self.first_chunk_max_chars)
        _wire.GenerateAndSpeakParamsAddDefaultExit(b, default_exit_off)
        _wire.GenerateAndSpeakParamsAddSubstituteAgentVariables(b, self.substitute_agent_variables)
        _wire.GenerateAndSpeakParamsAddOutputFilter(b, output_filter_off)
        if context_off:
            _wire.GenerateAndSpeakParamsAddContext(b, context_off)
        if adaptation_off:
            _wire.GenerateAndSpeakParamsAddAdaptation(b, adaptation_off)
        return _wire.GenerateAndSpeakParamsEnd(b), _NP.GenerateAndSpeakParams

    @classmethod
    def unpack(cls, t) -> "GenerateAndSpeakParams":
        return cls(
            model_name=_decode_fb_string(t.ModelName()),
            context_size=t.ContextSize(),
            system_prompt=_decode_fb_string(t.SystemPrompt()),
            input=_decode_fb_string(t.Input()),
            template=_decode_fb_string(t.Template()),
            placement=Placement(t.Placement()),
            output_name=_decode_fb_string(t.OutputName()),
            history_role=HistoryRole(t.HistoryRole()),
            sampling=SamplingOverrides.unpack(t.Sampling()) if t.Sampling() else None,
            grammar=_decode_fb_string(t.Grammar()),
            min_sentence_chars=t.MinSentenceChars(),
            first_chunk_max_chars=t.FirstChunkMaxChars(),
            default_exit=_decode_fb_string(t.DefaultExit()),
            substitute_agent_variables=t.SubstituteAgentVariables(),
            output_filter=OutputFilterOverrides.unpack(t.OutputFilter()) if t.OutputFilter() else None,
            context=ContextOverrides.unpack(t.Context()) if t.Context() else None,
            adaptation=ModelAdaptation.unpack(t.Adaptation()) if t.Adaptation() else None,
        )


#  Standalone TTS-only node.  Voices its `input`-resolved slot (any upstream
#  node's output — Generate, CannedResponse, etc. — or `user_message` itself),
#  segments it into sentences, and synthesizes each on a dedicated TTS strand,
#  emitting PCM frames via OnTtsAudio callbacks.  Unlike GenerateAndSpeak it
#  runs no LLM inference, so it can voice canned/scripted lines or any
#  upstream-produced answer without paying for a generation pass.
#  The voice belongs to the agent (CreateAgentRequest.voice); agent creation
#  fails without one (3025).
@dataclass
class SpeakParams(NodeParamsBase):
    IS_TTS_CONSUMER: ClassVar[bool] = True
    #  Text to speak: the player's message or an earlier node's output (for  example a Canned Response). Empty = the player's message.
    input: Optional[str] = None
    #  Minimum length of a spoken chunk before a sentence end cuts it (CJK  characters count double). Lower = speech starts sooner, more TTS calls.
    min_sentence_chars: int = 12
    #  Node to run after the text is spoken. Empty = end the turn.
    default_exit: Optional[str] = None
    #  Lets the first chunk end early, at a comma, dash or space once it is  this long, so speech starts sooner. 0 = off; try 48.
    first_chunk_max_chars: int = 0

    def pack(self, b: flatbuffers.Builder) -> tuple[int, int]:
        _wire = _wire_table("SpeakParams")
        _NP = _wire_union_type()
        input_off = b.CreateString(self.input or "")
        default_exit_off = b.CreateString(self.default_exit or "")
        _wire.SpeakParamsStart(b)
        _wire.SpeakParamsAddInput(b, input_off)
        _wire.SpeakParamsAddMinSentenceChars(b, self.min_sentence_chars)
        _wire.SpeakParamsAddDefaultExit(b, default_exit_off)
        _wire.SpeakParamsAddFirstChunkMaxChars(b, self.first_chunk_max_chars)
        return _wire.SpeakParamsEnd(b), _NP.SpeakParams

    @classmethod
    def unpack(cls, t) -> "SpeakParams":
        return cls(
            input=_decode_fb_string(t.Input()),
            min_sentence_chars=t.MinSentenceChars(),
            default_exit=_decode_fb_string(t.DefaultExit()),
            first_chunk_max_chars=t.FirstChunkMaxChars(),
        )


#  No-op node.  The executor pauses the turn after this node exits, giving the
#  client a chance to inspect/mutate agent state (via ChangeAgentParam) before
#  the graph continues. Resume with ResumeAgentRequest.
@dataclass
class PauseParams(NodeParamsBase):
    #  Node to run when the game resumes without choosing one. Empty = end the  turn.
    default_exit: Optional[str] = None
    #  How long to wait for the game to resume, in ms. 0 = forever. Set a limit  unless the game always resumes.
    pause_timeout_ms: int = 0
    #  Node to run if the wait times out, such as a fallback line. Empty = end  the turn as timed out. Unused when Pause Timeout Ms is 0.
    timeout_exit: Optional[str] = None

    def pack(self, b: flatbuffers.Builder) -> tuple[int, int]:
        _wire = _wire_table("PauseParams")
        _NP = _wire_union_type()
        default_exit_off = b.CreateString(self.default_exit or "")
        timeout_exit_off = b.CreateString(self.timeout_exit or "")
        _wire.PauseParamsStart(b)
        _wire.PauseParamsAddDefaultExit(b, default_exit_off)
        _wire.PauseParamsAddPauseTimeoutMs(b, self.pause_timeout_ms)
        _wire.PauseParamsAddTimeoutExit(b, timeout_exit_off)
        return _wire.PauseParamsEnd(b), _NP.PauseParams

    @classmethod
    def unpack(cls, t) -> "PauseParams":
        return cls(
            default_exit=_decode_fb_string(t.DefaultExit()),
            pause_timeout_ms=t.PauseTimeoutMs(),
            timeout_exit=_decode_fb_string(t.TimeoutExit()),
        )


#  Model-free input-composition node.  Renders a Mustache template over
#  `user_message` and the current turn's slots into its own slot; performs no
#  inference and never emits on the wire (`send = None`, `history_role = none`,
#  fixed). Typical use: query rewriting, fan-out composition feeding a
#  downstream Retrieve/Generate `input`.
@dataclass
class TransformParams(NodeParamsBase):
    #  Mustache text this node outputs. Can use the tags user_message,  slot.<name>, knowledge_<source> and #instructions.
    template: Optional[str] = None
    #  Name later nodes use to read the rendered text (in their Input, or as  the slot.<name> tag). Empty = this node's name.
    output_name: Optional[str] = None
    #  Node to run next. Empty = end the turn.
    default_exit: Optional[str] = None

    def pack(self, b: flatbuffers.Builder) -> tuple[int, int]:
        _wire = _wire_table("TransformParams")
        _NP = _wire_union_type()
        template_off = b.CreateString(self.template or "")
        output_name_off = b.CreateString(self.output_name or "")
        default_exit_off = b.CreateString(self.default_exit or "")
        _wire.TransformParamsStart(b)
        _wire.TransformParamsAddTemplate(b, template_off)
        _wire.TransformParamsAddOutputName(b, output_name_off)
        _wire.TransformParamsAddDefaultExit(b, default_exit_off)
        return _wire.TransformParamsEnd(b), _NP.TransformParams

    @classmethod
    def unpack(cls, t) -> "TransformParams":
        return cls(
            template=_decode_fb_string(t.Template()),
            output_name=_decode_fb_string(t.OutputName()),
            default_exit=_decode_fb_string(t.DefaultExit()),
        )


#  Conditional routing node. Evaluates a test against a turn-local slot or
#  an agent variable and takes then_exit or else_exit. Reader-only: no model,
#  no slot write, no wire emission.
@dataclass
class BranchParams(NodeParamsBase):
    #  What to check: NonEmpty, IsTrue (bool Variable), Equals,  EqualsIgnoreCase, Contains, Regex (against Values), or Expression  (Condition).
    test: BranchTest = BranchTest.NonEmpty
    #  Text to test: the player's message or an earlier node's output. Empty =  the player's message. Leave empty when Variable is set.
    input: Optional[str] = None
    #  Agent variable to test instead of Input. Leave empty to test Input.
    variable: Optional[str] = None
    #  Values for Equals, EqualsIgnoreCase, Contains and Regex; the test passes  if any one matches.
    values: list[str] = None
    #  JSON condition for the Expression test, over agent variables and  {"slot":"<name>"} values. Unused by other tests.
    condition: Optional[str] = None
    #  Send the game a branch_taken event with the exit taken.
    notify_client: bool = False
    #  Node to run when the test passes. Empty = end the turn.
    then_exit: Optional[str] = None
    #  Node to run when the test fails or the value to test is missing.  Empty = end the turn.
    else_exit: Optional[str] = None

    def pack(self, b: flatbuffers.Builder) -> tuple[int, int]:
        _wire = _wire_table("BranchParams")
        _NP = _wire_union_type()
        input_off = b.CreateString(self.input or "")
        variable_off = b.CreateString(self.variable or "")
        values_vec = _pack_string_vector(b, self.values or [])
        condition_off = b.CreateString(self.condition or "")
        then_exit_off = b.CreateString(self.then_exit or "")
        else_exit_off = b.CreateString(self.else_exit or "")
        _wire.BranchParamsStart(b)
        _wire.BranchParamsAddTest(b, int(self.test))
        _wire.BranchParamsAddInput(b, input_off)
        _wire.BranchParamsAddVariable(b, variable_off)
        if values_vec:
            _wire.BranchParamsAddValues(b, values_vec)
        _wire.BranchParamsAddCondition(b, condition_off)
        _wire.BranchParamsAddNotifyClient(b, self.notify_client)
        _wire.BranchParamsAddThenExit(b, then_exit_off)
        _wire.BranchParamsAddElseExit(b, else_exit_off)
        return _wire.BranchParamsEnd(b), _NP.BranchParams

    @classmethod
    def unpack(cls, t) -> "BranchParams":
        return cls(
            test=BranchTest(t.Test()),
            input=_decode_fb_string(t.Input()),
            variable=_decode_fb_string(t.Variable()),
            values=[_decode_fb_string(t.Values(i)) for i in range(t.ValuesLength())],
            condition=_decode_fb_string(t.Condition()),
            notify_client=t.NotifyClient(),
            then_exit=_decode_fb_string(t.ThenExit()),
            else_exit=_decode_fb_string(t.ElseExit()),
        )


#  Upsert the current input slot into a named mutable store.
#  An empty `input` reads the player's message. Only when that resolved text
#  is empty does the node write nothing and take written_exit; only real write
#  failures take failed_exit.
@dataclass
class WriteToMemoryParams(NodeParamsBase):
    #  Memory store to write to, by name; it lasts for the session. May include  agent variables (var.*).
    storage_name: Optional[str] = None
    #  Record schema of the store. Nodes that read the same store must use the  same schema.
    schema: Optional[str] = None
    #  Text to store: the player's message or an earlier node's output.  Empty = the player's message.
    input: Optional[str] = None
    #  Record id; writing an existing id replaces that record. May include  agent variables (var.*). Empty = add a new record each time.
    id: Optional[str] = None
    #  Node to run after the write, or when the text to store is empty  (nothing is written). Empty = end the turn.
    written_exit: Optional[str] = None
    #  Node to run when the store rejects the write (for example, the store  is full). Empty = end the turn.
    failed_exit: Optional[str] = None

    def pack(self, b: flatbuffers.Builder) -> tuple[int, int]:
        _wire = _wire_table("WriteToMemoryParams")
        _NP = _wire_union_type()
        storage_name_off = b.CreateString(self.storage_name or "")
        schema_off = b.CreateString(self.schema or "")
        input_off = b.CreateString(self.input or "")
        id_off = b.CreateString(self.id or "")
        written_exit_off = b.CreateString(self.written_exit or "")
        failed_exit_off = b.CreateString(self.failed_exit or "")
        _wire.WriteToMemoryParamsStart(b)
        _wire.WriteToMemoryParamsAddStorageName(b, storage_name_off)
        _wire.WriteToMemoryParamsAddSchema(b, schema_off)
        _wire.WriteToMemoryParamsAddInput(b, input_off)
        _wire.WriteToMemoryParamsAddId(b, id_off)
        _wire.WriteToMemoryParamsAddWrittenExit(b, written_exit_off)
        _wire.WriteToMemoryParamsAddFailedExit(b, failed_exit_off)
        return _wire.WriteToMemoryParamsEnd(b), _NP.WriteToMemoryParams

    @classmethod
    def unpack(cls, t) -> "WriteToMemoryParams":
        return cls(
            storage_name=_decode_fb_string(t.StorageName()),
            schema=_decode_fb_string(t.Schema()),
            input=_decode_fb_string(t.Input()),
            id=_decode_fb_string(t.Id()),
            written_exit=_decode_fb_string(t.WrittenExit()),
            failed_exit=_decode_fb_string(t.FailedExit()),
        )


#  Rolling conversation summary. Every time the history since the last fold
#  crosses a trigger, this node compresses the older interactions (everything
#  outside `keep_recent_turns`) into a SummaryComponent. Generate-class
#  projection then renders that summary at the end of its system message and
#  replays history only from `covered_through + 1`, so a long dialogue stays
#  coherent at a fixed token cost instead of being trimmed away. Place it last
#  in the graph, after the node that produced the player-facing reply.
@dataclass
class SummarizeParams(NodeParamsBase):
    #  Language model that writes the summaries. Empty = the workflow's Default  Model Name. Prefer a plain instruct model over a roleplay fine-tune.
    model_name: Optional[str] = None
    #  Context window for this node, in tokens; must fit the model's trained  maximum. 0 = 2048.
    context_size: int = 0
    #  Instructions for the summarizer. Empty = the built-in default (third  person, named speakers, no speculation).
    system_prompt: Optional[str] = None
    #  Request sent to the summarizer. Can use the tags previous_summary, #turns  (index, user, assistant) and max_summary_tokens. Empty = built-in.
    template: Optional[str] = None
    #  Summarize when unsummarized history reaches this many tokens. Keep it  below the point where the reply node trims history. 0 = off.
    trigger_tokens: int = 1024
    #  Summarize every N turns. 0 = off. With both triggers off, the node does  nothing.
    trigger_turns: int = 0
    #  Latest turns never summarized; they are always replayed word for word.  Max 512.
    keep_recent_turns: int = 3
    #  Longest summary, in tokens. Must leave at least 64 tokens of Context  Size free.
    max_summary_tokens: int = 256
    #  Overrides for the model's sampling settings (temperature, top-p, max  tokens…). Unset values keep the model's own.
    sampling: SamplingOverrides = None
    #  Send the game a summarized event after each summary.
    notify_client: bool = False
    #  Must stay on: summarize inside the turn that triggered it, which adds the  summary time to that turn. Background mode is not available yet.
    run_inline: bool = True
    #  Node to run next, whether or not a summary was written. Empty = end the  turn.
    default_exit: Optional[str] = None
    #  Advanced memory and batching settings for this node's model (KV cache  type, GPU offload, batch sizes). Unset = inherit.
    context: ContextOverrides = None
    #  LoRA adapters applied to this node's model. Empty = the base model.
    adaptation: ModelAdaptation = None

    def pack(self, b: flatbuffers.Builder) -> tuple[int, int]:
        _wire = _wire_table("SummarizeParams")
        _NP = _wire_union_type()
        model_name_off = b.CreateString(self.model_name or "")
        system_prompt_off = b.CreateString(self.system_prompt or "")
        template_off = b.CreateString(self.template or "")
        sampling_off = (self.sampling or SamplingOverrides()).pack(b)
        default_exit_off = b.CreateString(self.default_exit or "")
        context_off = self.context.pack(b) if self.context is not None else 0
        adaptation_off = self.adaptation.pack(b) if self.adaptation is not None else 0
        _wire.SummarizeParamsStart(b)
        _wire.SummarizeParamsAddModelName(b, model_name_off)
        _wire.SummarizeParamsAddContextSize(b, self.context_size)
        _wire.SummarizeParamsAddSystemPrompt(b, system_prompt_off)
        _wire.SummarizeParamsAddTemplate(b, template_off)
        _wire.SummarizeParamsAddTriggerTokens(b, self.trigger_tokens)
        _wire.SummarizeParamsAddTriggerTurns(b, self.trigger_turns)
        _wire.SummarizeParamsAddKeepRecentTurns(b, self.keep_recent_turns)
        _wire.SummarizeParamsAddMaxSummaryTokens(b, self.max_summary_tokens)
        _wire.SummarizeParamsAddSampling(b, sampling_off)
        _wire.SummarizeParamsAddNotifyClient(b, self.notify_client)
        _wire.SummarizeParamsAddRunInline(b, self.run_inline)
        _wire.SummarizeParamsAddDefaultExit(b, default_exit_off)
        if context_off:
            _wire.SummarizeParamsAddContext(b, context_off)
        if adaptation_off:
            _wire.SummarizeParamsAddAdaptation(b, adaptation_off)
        return _wire.SummarizeParamsEnd(b), _NP.SummarizeParams

    @classmethod
    def unpack(cls, t) -> "SummarizeParams":
        return cls(
            model_name=_decode_fb_string(t.ModelName()),
            context_size=t.ContextSize(),
            system_prompt=_decode_fb_string(t.SystemPrompt()),
            template=_decode_fb_string(t.Template()),
            trigger_tokens=t.TriggerTokens(),
            trigger_turns=t.TriggerTurns(),
            keep_recent_turns=t.KeepRecentTurns(),
            max_summary_tokens=t.MaxSummaryTokens(),
            sampling=SamplingOverrides.unpack(t.Sampling()) if t.Sampling() else None,
            notify_client=t.NotifyClient(),
            run_inline=t.RunInline(),
            default_exit=_decode_fb_string(t.DefaultExit()),
            context=ContextOverrides.unpack(t.Context()) if t.Context() else None,
            adaptation=ModelAdaptation.unpack(t.Adaptation()) if t.Adaptation() else None,
        )


#  Several specialist classifiers scored in one cached batched call.
#  Each attribute writes slot.<output_name>_<name>. triggered_exit is taken
#  when any attribute's own rule fires.
@dataclass
class ClassifyAttributesLLMParams(NodeParamsBase):
    #  Language model that scores the attributes. Empty = the workflow's  Default Model Name.
    model_name: Optional[str] = None
    #  Context window for this node, in tokens. 0 = sized automatically from  the attribute prompts.
    context_size: int = 0
    #  Questions to classify, 1–16, all scored in one pass. Each writes its  answer to <Output Name>_<attribute Name>.
    attributes: list[ClassifyAttributeDef] = None
    #  Text to classify: the player's message or an earlier node's output.  Empty = the player's message.
    input: Optional[str] = None
    #  How many earlier dialog turns the classifier sees. 0 = the current  message only.
    history_turns: int = 0
    #  Sharpens (below 1) or flattens (above 1) every attribute's  probabilities before its thresholds. 0 = unchanged.
    temperature: float = 0.0
    #  Exit to take if scoring fails: Default (fail open) or Triggered (fail  closed).
    on_failure: AttributeFailureRoute = AttributeFailureRoute.Default
    #  When to send the game an attributes_classified event: Disabled, OnFound  (Triggered exit only), or Always.
    notify_client: NotifyClient = NotifyClient.Disabled
    #  Prefix of this node's results: each attribute writes  <Output Name>_<attribute Name>. Empty = this node's name.
    output_name: Optional[str] = None
    #  Node to run when no attribute fires. Empty = end the turn.
    default_exit: Optional[str] = None
    #  Node to run when any attribute fires (or scoring fails and On Failure is  Triggered). Empty = end the turn.
    triggered_exit: Optional[str] = None
    #  Advanced memory and batching settings for this node's model (KV cache  type, GPU offload, batch sizes). Unset = inherit.
    context: ContextOverrides = None
    #  LoRA adapters applied to this node's model. Empty = the base model.
    adaptation: ModelAdaptation = None

    def pack(self, b: flatbuffers.Builder) -> tuple[int, int]:
        _wire = _wire_table("ClassifyAttributesLLMParams")
        _NP = _wire_union_type()
        model_name_off = b.CreateString(self.model_name or "")
        _attributes_offs: list[int] = []
        if self.attributes:
            _attributes_offs = [item.pack(b) for item in self.attributes]
        attributes_vec = 0
        if _attributes_offs:
            b.StartVector(4, len(_attributes_offs), 4)
            for _off in reversed(_attributes_offs):
                b.PrependUOffsetTRelative(_off)
            attributes_vec = b.EndVector(len(_attributes_offs))
        input_off = b.CreateString(self.input or "")
        output_name_off = b.CreateString(self.output_name or "")
        default_exit_off = b.CreateString(self.default_exit or "")
        triggered_exit_off = b.CreateString(self.triggered_exit or "")
        context_off = self.context.pack(b) if self.context is not None else 0
        adaptation_off = self.adaptation.pack(b) if self.adaptation is not None else 0
        _wire.ClassifyAttributesLLMParamsStart(b)
        _wire.ClassifyAttributesLLMParamsAddModelName(b, model_name_off)
        _wire.ClassifyAttributesLLMParamsAddContextSize(b, self.context_size)
        if attributes_vec:
            _wire.ClassifyAttributesLLMParamsAddAttributes(b, attributes_vec)
        _wire.ClassifyAttributesLLMParamsAddInput(b, input_off)
        _wire.ClassifyAttributesLLMParamsAddHistoryTurns(b, self.history_turns)
        _wire.ClassifyAttributesLLMParamsAddTemperature(b, self.temperature)
        _wire.ClassifyAttributesLLMParamsAddOnFailure(b, int(self.on_failure))
        _wire.ClassifyAttributesLLMParamsAddNotifyClient(b, int(self.notify_client))
        _wire.ClassifyAttributesLLMParamsAddOutputName(b, output_name_off)
        _wire.ClassifyAttributesLLMParamsAddDefaultExit(b, default_exit_off)
        _wire.ClassifyAttributesLLMParamsAddTriggeredExit(b, triggered_exit_off)
        if context_off:
            _wire.ClassifyAttributesLLMParamsAddContext(b, context_off)
        if adaptation_off:
            _wire.ClassifyAttributesLLMParamsAddAdaptation(b, adaptation_off)
        return _wire.ClassifyAttributesLLMParamsEnd(b), _NP.ClassifyAttributesLLMParams

    @classmethod
    def unpack(cls, t) -> "ClassifyAttributesLLMParams":
        return cls(
            model_name=_decode_fb_string(t.ModelName()),
            context_size=t.ContextSize(),
            attributes=[ClassifyAttributeDef.unpack(t.Attributes(i)) for i in range(t.AttributesLength())],
            input=_decode_fb_string(t.Input()),
            history_turns=t.HistoryTurns(),
            temperature=t.Temperature(),
            on_failure=AttributeFailureRoute(t.OnFailure()),
            notify_client=NotifyClient(t.NotifyClient()),
            output_name=_decode_fb_string(t.OutputName()),
            default_exit=_decode_fb_string(t.DefaultExit()),
            triggered_exit=_decode_fb_string(t.TriggeredExit()),
            context=ContextOverrides.unpack(t.Context()) if t.Context() else None,
            adaptation=ModelAdaptation.unpack(t.Adaptation()) if t.Adaptation() else None,
        )



# Union of all concrete node parameter types (for type hints).
NodeParams = (
    GenerateParams |
    RegexGuardrailParams |
    CannedResponseParams |
    ToolCallParams |
    RetrieveParams |
    InstructionParams |
    ClassifyIntentParams |
    ClassifyIntentLLMParams |
    IntentToInstructionParams |
    GenerateAndSpeakParams |
    SpeakParams |
    PauseParams |
    TransformParams |
    BranchParams |
    WriteToMemoryParams |
    SummarizeParams |
    ClassifyAttributesLLMParams
)

# Every public class of this module, in source order. tryll_client.graph
# re-exports exactly this list, so a class missing here is not public API.
# The enums are literal text above, so a new one needs its name added here by
# hand; tests/test_public_surface.py fails when one is missing.
__all__ = [
    "Placement",
    "SendAnswer",
    "HistoryRole",
    "CannedResponseSelectionStrategy",
    "ToolCallMode",
    "RetrievalMode",
    "IntentMatchMode",
    "KnowledgeSourceKind",
    "ToolCallDisposition",
    "BranchTest",
    "NotifyClient",
    "KvCacheType",
    "AttributeKind",
    "BooleanTrigger",
    "ScoreTrigger",
    "AttributeFailureRoute",
    "NodeParamsBase",
    "ClassifyAttributeChoice",
    "ClassifyAttributeDef",
    "ClassifyIntentClassThreshold",
    "ClassifyIntentEntry",
    "ContextOverrides",
    "LocalizableText",
    "LoraAdapter",
    "ModelAdaptation",
    "OutputFilterOverrides",
    "SamplingOverrides",
    "ToolDefinition",
    "ToolParamDefinition",
    "GenerateParams",
    "RegexGuardrailParams",
    "CannedResponseParams",
    "ToolCallParams",
    "RetrieveParams",
    "InstructionParams",
    "ClassifyIntentParams",
    "ClassifyIntentLLMParams",
    "IntentToInstructionParams",
    "GenerateAndSpeakParams",
    "SpeakParams",
    "PauseParams",
    "TransformParams",
    "BranchParams",
    "WriteToMemoryParams",
    "SummarizeParams",
    "ClassifyAttributesLLMParams",
]
