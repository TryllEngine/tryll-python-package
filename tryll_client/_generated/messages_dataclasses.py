# AUTO-GENERATED — do not edit by hand.
# Source of truth: tryll/schema/messages.fbs  +  tools/codegen/templates/protocol_dataclasses_py.j2
# See: docs/dev/codegen.md
"""Typed dataclasses for every Tryll wire-protocol message body (union members).

Generated from messages.bfbs.  Manual-codec messages are included so that
the hand-written decoders in codec.py can return these typed instances.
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

@dataclass
class SessionModelConfig:
    engines: list = field(default_factory=list)
    placement_hints: list = field(default_factory=list)

@dataclass
class WireAudioFormat:
    sample_rate: int = 0
    channels: int = 0
    bits_per_sample: int = 0

@dataclass
class MemorySnapshot:
    captured_at_ms: int = 0
    process_working_set_bytes: int = 0
    process_private_bytes: int = 0
    process_available: bool = False
    backend_initialized: bool = False
    unattributed_ram_bytes: int = 0
    devices: list = field(default_factory=list)
    components: list = field(default_factory=list)

@dataclass
class MutableKbInfo:
    name: str = ''
    schema: str = ''
    live_count: int = 0
    write_generation: int = 0
    materialized: bool = False
    bytes_estimate: int = 0

@dataclass
class MutableKbUpsert:
    id: str = ''
    text: str = ''

@dataclass
class MutableKbWriteResult:
    id: str = ''
    inserted: bool = False
    accepted: bool = False
    error: str = ''

@dataclass
class MutableKbHit:
    id: str = ''
    text: str = ''
    distance: float = 0.0

@dataclass
class MutableKbRecord:
    id: str = ''
    text: str = ''
    created_at_ms: int = 0
    updated_at_ms: int = 0

@dataclass
class VisemeEventList:
    events: list = field(default_factory=list)

@dataclass
class VoiceProfile:
    tts_model_name: str = ''
    speaker_id: int = 0
    reference_voice: str = ''
    voice_description: str = ''
    speed: float = 1.0
    lang: str = ''
    expressiveness: float = 0.5
    prepare: int = 0
    emit_visemes: bool = False
    delivery_modes: list = field(default_factory=list)
    default_delivery_mode: str = ''
    loudness: float = 1.0
    sentence_gap_ms: float = 400.0

@dataclass
class EngineSelection:
    role: int = 0
    engine: int = 0

@dataclass
class ModelPlacementHint:
    model_name: str = ''
    placement: int = 0
    hotwords: int = 0

@dataclass
class MemoryDevice:
    index: int = -1
    name: str = ''
    description: str = ''
    kind: str = ''
    total_bytes: int = 0
    free_bytes: int = 0
    self_model_bytes: int = 0
    self_context_bytes: int = 0
    self_compute_bytes: int = 0
    other_bytes: int = 0

@dataclass
class MemoryComponent:
    kind: str = ''
    name: str = ''
    owner: int = 2
    tier: int = 0
    estimate_basis: str = ''
    ram_bytes: int = 0
    vram_bytes: int = 0
    ram_bytes_high: int = 0
    device_index: int = -1
    per_device: list = field(default_factory=list)
    session_id: int = 0
    agent_id: int = 0
    node_name: str = ''
    used_tokens: int = 0
    capacity_tokens: int = 0
    resident: bool = True
    occupancy_stale: bool = False
    compute_bytes: int = 0
    consumer_class: int = 0
    last_turn_at_ms: int = 0

@dataclass
class VisemeEvent:
    sample_offset: int = 0
    viseme: int = 0
    weight: float = 1.0

@dataclass
class DeliveryMode:
    name: str = ''
    reference_voice: str = ''
    instruction: str = ''
    expressiveness: float = -1.0
    speed_scale: float = 1.0
    emotion: str = ''
    loudness_scale: float = 1.0
    sentence_gap_ms: float = -1.0

@dataclass
class MemoryComponentDevice:
    device_index: int = -1
    bytes: int = 0
    compute_bytes: int = 0


@dataclass
class ConnectionReady:
    protocol_version: int = 0
    codegen_fingerprint: str = ''
    exe_path: str = ''
    build_config: str = ''
    version: str = ''
    run_id: str = ''
    managed: bool = False
    idle_timeout_seconds: int = 0
    mode: str = ''

@dataclass
class CreateSessionRequest:
    request_id: int = 0
    game_name: str = ''
    locale: str = ''
    model_config: object = None
    client_runtime: str = ''
    client_platform: str = ''

@dataclass
class CreateSessionResponse:
    request_id: int = 0
    session_id: int = 0

@dataclass
class CreateAgentRequest:
    request_id: int = 0
    graph: object = None
    default_model_name: str = ''
    enable_diagnostics: bool = False
    maintain_dialogue_history: bool = True
    variables: list = field(default_factory=list)
    kv_cache_initialization: int = 0
    workload: int = 0
    voice: object = None

@dataclass
class CreateAgentResponse:
    request_id: int = 0
    agent_id: int = 0

@dataclass
class SendMessageRequest:
    request_id: int = 0
    agent_id: int = 0
    text: str = ''

@dataclass
class DestroyAgentRequest:
    request_id: int = 0
    agent_id: int = 0

@dataclass
class AnswerText:
    request_id: int = 0
    agent_id: int = 0
    text: str = ''
    is_delta: bool = False
    is_final: bool = False
    node_name: str = ''

@dataclass
class TurnComplete:
    request_id: int = 0
    agent_id: int = 0
    status: int = 0
    debug_info: str = ''
    tokens_generated: int = 0

@dataclass
class ErrorResponse:
    request_id: int = 0
    code: int = 0
    message: str = ''
    agent_id: int = 0

@dataclass
class Ack:
    request_id: int = 0
    agent_id: int = 0
    warning: str = ''

@dataclass
class ListModelsRequest:
    request_id: int = 0

@dataclass
class ListModelsResponse:
    request_id: int = 0
    models: list = field(default_factory=list)

@dataclass
class DownloadModelRequest:
    request_id: int = 0
    model_name: str = ''

@dataclass
class DownloadProgress:
    request_id: int = 0
    model_name: str = ''
    bytes_downloaded: int = 0
    total_bytes: int = 0
    percent: float = 0.0

@dataclass
class DownloadComplete:
    request_id: int = 0
    model_name: str = ''
    success: bool = False
    error: str = ''

@dataclass
class CreateStringStorageRequest:
    request_id: int = 0
    name: str = ''
    kind: int = 0
    strings: list[str] = field(default_factory=list)
    keys: list[str] = field(default_factory=list)
    file_path: str = ''

@dataclass
class CreateStringStorageResponse:
    request_id: int = 0
    name: str = ''

@dataclass
class DestroyStringStorageRequest:
    request_id: int = 0
    name: str = ''

@dataclass
class NodeEvent:
    request_id: int = 0
    agent_id: int = 0
    node_name: str = ''
    event_type: str = ''
    kv_pairs: list = field(default_factory=list)

@dataclass
class LoadModelRequest:
    request_id: int = 0
    model_name: str = ''
    placement: int = 0
    placement_is_override: bool = False

@dataclass
class LoadModelResponse:
    request_id: int = 0
    placement_resolved: int = 0
    backend: str = ''

@dataclass
class UnloadModelRequest:
    request_id: int = 0
    model_name: str = ''

@dataclass
class CreateEmbeddedStringStorageRequest:
    request_id: int = 0
    name: str = ''
    config_path: str = ''
    strings: list[str] = field(default_factory=list)
    embedding_model: str = ''

@dataclass
class CreateEmbeddedStringStorageResponse:
    request_id: int = 0
    name: str = ''
    record_count: int = 0
    embedding_dim: int = 0

@dataclass
class DestroyEmbeddedStringStorageRequest:
    request_id: int = 0
    name: str = ''

@dataclass
class ChangeAgentParamRequest:
    request_id: int = 0
    agent_id: int = 0
    node_name: str = ''
    params: object = None

@dataclass
class CreateVoiceInputRequest:
    request_id: int = 0
    model_name: str = ''
    input_format: object = None
    vad_threshold: float = 0.5
    vad_min_silence_ms: int = 1000
    vad_speech_pad_ms: int = 250
    hotwords_storage_path: str = ''
    hotwords_score: float = 1.5

@dataclass
class CreateVoiceInputResponse:
    request_id: int = 0
    voice_input_id: int = 0

@dataclass
class BeginUtteranceRequest:
    request_id: int = 0
    voice_input_id: int = 0
    auto_finish_on_silence: bool = True
    max_utterance_ms: int = 60000

@dataclass
class AudioBuffer:
    voice_input_id: int = 0
    pcm: bytes = b''

@dataclass
class EndUtteranceRequest:
    request_id: int = 0
    voice_input_id: int = 0

@dataclass
class CancelUtteranceRequest:
    request_id: int = 0
    voice_input_id: int = 0

@dataclass
class WireTranscriptUpdate:
    voice_input_id: int = 0
    text: str = ''
    kind: int = 0
    audio_ms_consumed: int = 0

@dataclass
class DestroyVoiceInputRequest:
    request_id: int = 0
    voice_input_id: int = 0

@dataclass
class TtsAudioFormatFrame:
    request_id: int = 0
    agent_id: int = 0
    format: object = None
    node_name: str = ''

@dataclass
class TtsAudioFrame:
    request_id: int = 0
    agent_id: int = 0
    pcm: bytes = b''
    node_name: str = ''

@dataclass
class DeleteModelRequest:
    request_id: int = 0
    model_name: str = ''

@dataclass
class DebugCommandRequest:
    request_id: int = 0
    command: str = ''
    payload: str = ''

@dataclass
class DebugCommandResponse:
    request_id: int = 0
    result: str = ''

@dataclass
class CancelRequest:
    request_id: int = 0
    agent_id: int = 0
    mode: int = 0

@dataclass
class ResumeAgentRequest:
    request_id: int = 0
    agent_id: int = 0
    resume_node: str = ''
    tool_results: list = field(default_factory=list)

@dataclass
class UpdateAgentVariablesRequest:
    request_id: int = 0
    agent_id: int = 0
    updates: list = field(default_factory=list)

@dataclass
class GetAgentVariablesRequest:
    request_id: int = 0
    agent_id: int = 0
    names: list[str] = field(default_factory=list)

@dataclass
class GetAgentVariablesResponse:
    request_id: int = 0
    variables: list = field(default_factory=list)

@dataclass
class PrefillAgentKvCacheRequest:
    request_id: int = 0
    agent_id: int = 0

@dataclass
class PrefillAgentKvCacheResponse:
    request_id: int = 0
    agent_id: int = 0
    applicable: bool = True
    residency: int = 0
    prefix_status: int = 0
    eligible_node_count: int = 0
    contexts_created: int = 0
    tokens_decoded: int = 0
    tokens_reused: int = 0
    debug_info: str = ''

@dataclass
class EvictAgentKvCacheRequest:
    request_id: int = 0
    agent_id: int = 0

@dataclass
class EvictAgentKvCacheResponse:
    request_id: int = 0
    agent_id: int = 0
    applicable: bool = True
    residency: int = 0
    prefix_status: int = 0
    eligible_node_count: int = 0
    contexts_evicted: int = 0
    debug_info: str = ''

@dataclass
class GetAgentKvCacheStatusRequest:
    request_id: int = 0
    agent_id: int = 0

@dataclass
class GetAgentKvCacheStatusResponse:
    request_id: int = 0
    agent_id: int = 0
    applicable: bool = True
    residency: int = 0
    prefix_status: int = 0
    eligible_node_count: int = 0
    debug_info: str = ''

@dataclass
class AppendInteractionsRequest:
    request_id: int = 0
    agent_id: int = 0
    interactions: list = field(default_factory=list)

@dataclass
class AppendInteractionsResponse:
    request_id: int = 0
    agent_id: int = 0
    appended_count: int = 0

@dataclass
class RemoveInteractionsFromEndRequest:
    request_id: int = 0
    agent_id: int = 0
    count: int = 0

@dataclass
class RemoveInteractionsFromEndResponse:
    request_id: int = 0
    agent_id: int = 0
    removed_count: int = 0

@dataclass
class SetInferenceThrottle:
    throttle: float = 0.0

@dataclass
class SetSessionLocaleRequest:
    request_id: int = 0
    locale: str = ''

@dataclass
class ExportDialogRequest:
    request_id: int = 0
    agent_id: int = 0

@dataclass
class ExportDialogResponse:
    request_id: int = 0
    agent_id: int = 0
    snapshot: object = None

@dataclass
class ImportDialogRequest:
    request_id: int = 0
    agent_id: int = 0
    snapshot: object = None
    compatibility: int = 0

@dataclass
class ImportDialogResponse:
    request_id: int = 0
    agent_id: int = 0
    interaction_count: int = 0
    warnings: list[str] = field(default_factory=list)

@dataclass
class GetMemoryConsumptionRequest:
    request_id: int = 0

@dataclass
class GetMemoryConsumptionResponse:
    request_id: int = 0
    snapshot: object = None

@dataclass
class EnsureMutableKbRequest:
    request_id: int = 0
    name: str = ''
    schema: str = ''

@dataclass
class EnsureMutableKbResponse:
    request_id: int = 0
    name: str = ''
    schema: str = ''
    created: bool = False

@dataclass
class EnumerateMutableKbsRequest:
    request_id: int = 0

@dataclass
class EnumerateMutableKbsResponse:
    request_id: int = 0
    stores: list = field(default_factory=list)

@dataclass
class MutableKbWriteRequest:
    request_id: int = 0
    name: str = ''
    schema: str = ''
    records: list = field(default_factory=list)

@dataclass
class MutableKbWriteResponse:
    request_id: int = 0
    results: list = field(default_factory=list)

@dataclass
class MutableKbDeleteRequest:
    request_id: int = 0
    name: str = ''
    ids: list[str] = field(default_factory=list)

@dataclass
class MutableKbDeleteResponse:
    request_id: int = 0
    deleted_count: int = 0

@dataclass
class MutableKbClearRequest:
    request_id: int = 0
    name: str = ''

@dataclass
class MutableKbClearResponse:
    request_id: int = 0
    cleared_count: int = 0

@dataclass
class MutableKbQueryRequest:
    request_id: int = 0
    name: str = ''
    query_text: str = ''
    top_k: int = 4
    retrieval_mode: int = 0

@dataclass
class MutableKbQueryResponse:
    request_id: int = 0
    hits: list = field(default_factory=list)

@dataclass
class MutableKbGetRequest:
    request_id: int = 0
    name: str = ''
    id: str = ''

@dataclass
class MutableKbGetResponse:
    request_id: int = 0
    found: bool = False
    id: str = ''
    text: str = ''
    created_at_ms: int = 0
    updated_at_ms: int = 0

@dataclass
class MutableKbListRequest:
    request_id: int = 0
    name: str = ''
    offset: int = 0
    limit: int = 50

@dataclass
class MutableKbListResponse:
    request_id: int = 0
    records: list = field(default_factory=list)
    next_offset: int = 0
    has_more: bool = False

@dataclass
class MutableKbStatsRequest:
    request_id: int = 0
    name: str = ''

@dataclass
class MutableKbStatsResponse:
    request_id: int = 0
    live_count: int = 0
    tombstoned_count: int = 0
    slot_count: int = 0
    write_generation: int = 0
    bytes_estimate: int = 0
    materialized: bool = False

@dataclass
class ExportMutableKbRequest:
    request_id: int = 0
    name: str = ''

@dataclass
class ExportMutableKbResponse:
    request_id: int = 0
    snapshot: object = None

@dataclass
class ImportMutableKbRequest:
    request_id: int = 0
    snapshot: object = None
    compatibility: int = 0

@dataclass
class ImportMutableKbResponse:
    request_id: int = 0
    name: str = ''
    warnings: list[str] = field(default_factory=list)

@dataclass
class SaveGameMemoryRequest:
    request_id: int = 0
    path: str = ''
    save_id: str = ''

@dataclass
class SaveGameMemoryResponse:
    request_id: int = 0
    saved_at_ms: int = 0
    store_count: int = 0

@dataclass
class LoadGameMemoryRequest:
    request_id: int = 0
    path: str = ''
    compatibility: int = 0
    embed_timing: int = 0

@dataclass
class LoadGameMemoryResponse:
    request_id: int = 0
    store_count: int = 0
    warnings: list[str] = field(default_factory=list)

@dataclass
class SaveDialogRequest:
    request_id: int = 0
    agent_id: int = 0
    path: str = ''
    save_id: str = ''

@dataclass
class SaveDialogResponse:
    request_id: int = 0
    agent_id: int = 0
    saved_at_ms: int = 0

@dataclass
class LoadDialogRequest:
    request_id: int = 0
    agent_id: int = 0
    path: str = ''
    compatibility: int = 0

@dataclass
class LoadDialogResponse:
    request_id: int = 0
    agent_id: int = 0
    interaction_count: int = 0
    warnings: list[str] = field(default_factory=list)

@dataclass
class TtsVisemeFrame:
    request_id: int = 0
    agent_id: int = 0
    node_name: str = ''
    events: object = None

@dataclass
class SetAgentVoiceRequest:
    request_id: int = 0
    agent_id: int = 0
    voice: object = None

@dataclass
class SetAgentDeliveryModeRequest:
    request_id: int = 0
    agent_id: int = 0
    mode: str = ''
    intensity: float = 1.0

@dataclass
class ImportLingotionPackRequest:
    request_id: int = 0
    pack_path: str = ''

@dataclass
class ImportLingotionPackResponse:
    request_id: int = 0
    added_models: list[str] = field(default_factory=list)

@dataclass
class GetLingotionStatusRequest:
    request_id: int = 0

@dataclass
class GetLingotionStatusResponse:
    request_id: int = 0
    enabled: bool = False
    available: bool = False
    unavailable_reason: str = ''
    folder: str = ''
    licence: int = 0
    voice_count: int = 0

