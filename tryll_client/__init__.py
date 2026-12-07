"""tryll_client — Python client library for the Tryll server.

Quick start::

    from tryll_client import TryllClient, GraphDescription
    from tryll_client.graph import GenerateParams, SamplingOverrides, SendAnswer

    graph = (GraphDescription()
        .add_generate("generate", GenerateParams(
            system_prompt="You are a helpful assistant.",
            send=SendAnswer.Streamed,
            sampling=SamplingOverrides(temperature=0.0, seed=42),
            # default_exit defaults to "" = END
        ))
        .set_start_node("generate")
        .set_default_model_name("Llama 3.2 3B Instruct (Q4_K_M)"))

    with TryllClient.connect("127.0.0.1", 9100) as client:
        client.create_session()
        with client.create_agent(graph) as agent:
            response = agent.send_message("Hello!")

The ``with`` blocks destroy the agent and close the connection. Without them,
call ``agent.destroy()`` and ``client.shutdown()``.

Public surface:
    The names in ``tryll_client.__all__``, the names in
    ``tryll_client.graph.__all__`` (the graph builder, the node-parameter
    classes and their enums) and the submodules the API reference documents.
    ``tryll_client._generated``, ``codec`` and ``wire`` are private and can
    change in any release.

Prerequisites:
    The released wheel already contains the generated code. A source
    checkout must run the CMake build for tryll/ at least once to generate
    FlatBuffers Python code into tryll_client/_generated/.
    Run: cmake --build tryll/build
"""

from tryll_client._version import __version__

# Wire bindings (flatc) and sys.path bootstrap for Tryll.NodeParams.* imports.
import tryll_client._generated  # noqa: F401

from tryll_client.agent import (
    AgentProxy,
    AttributeMeasurement,
    AttributesClassifiedEvent,
    IntentClassifiedEvent,
    IntentLlmClassifiedEvent,
    IntentLlmLabelProb,
    ToolResult,
    TurnResult,
)
from tryll_client.audio import VISEME_NAMES, TtsVisemeEvent, WavWriter
from tryll_client.client import (
    ConnectedSession,
    EmbeddedStorageInfo,
    LoadModelResult,
    TryllClient,
)
from tryll_client.dialog_snapshot import (
    DialogCompatibility,
    DialogComponent,
    DialogFileLoadResult,
    DialogFileSaveResult,
    DialogImportResult,
    DialogIntention,
    DialogInteractionSnapshot,
    DialogKnowledge,
    DialogKnowledgeChunk,
    DialogProjectionWindow,
    DialogSlot,
    DialogSnapshot,
    DialogSummary,
    DialogToolCall,
    DialogToolResult,
)
from tryll_client.errors import (
    ErrorCode,
    TryllConnectionError,
    TryllError,
    TryllTimeoutError,
)
from tryll_client.graph import (
    CancelMode,
    GraphDescription,
    InferenceEngine,
    HotwordBias,
    LingotionLicenceStatus,
    LingotionStatus,
    MemoryPlacement,
    ModelDependency,
    ModelInfo,
    ModelRole,
    ModelStatus,
    StringStorageKind,
    TtsCapabilities,
    TtsEmotion,
    TtsInlineTag,
    TtsVoicePreset,
    TurnStatus,
)
from tryll_client.managed_server import ManagedServer, ServerProcessExitedError
from tryll_client.memory import (
    InferenceConsumerClass,
    MemoryComponent,
    MemoryComponentDevice,
    MemoryDevice,
    MemoryOwnerKind,
    MemorySnapshot,
    MemoryTier,
)
from tryll_client.kv_cache import (
    AgentKvCacheEvictResult,
    AgentKvCacheInitialization,
    AgentKvCachePrefixStatus,
    AgentKvCachePrefillResult,
    AgentKvCacheResidency,
    AgentKvCacheStatus,
)
from tryll_client.protocol import PROTOCOL_VERSION
from tryll_client.server_install import LicenceNotAcceptedError, ServerInstallError
from tryll_client.throttle import AgentWorkload
from tryll_client.voice import DeliveryMode, VoicePreparation, VoiceProfile
from tryll_client.voice_input import TranscriptUpdateKind, VoiceInput
from tryll_client.variables import AgentVariables, VariableDecl
from tryll_client.mutable_kb import (
    MutableKb,
    MutableKbHit,
    MutableKbInfo,
    MutableKbListPage,
    MutableKbStats,
    MutableKbUpsert,
    MutableKbWriteResult,
)
from tryll_client.mkb_snapshot import (
    GameMemoryLoadResult,
    GameMemorySaveResult,
    GameMemorySnapshot,
    MutableKbCompatibility,
    MutableKbEmbedTiming,
    MutableKbImportResult,
    MutableKbRecord,
    MutableKbSnapshot,
)

# The public names of the package. Node-parameter classes and their enums are
# not here: import them from tryll_client.graph.
__all__ = [
    "__version__",
    "PROTOCOL_VERSION",
    "VoiceProfile",
    "DeliveryMode",
    "VoicePreparation",
    "TryllClient",
    "ConnectedSession",
    "AgentProxy",
    "ToolResult",
    "TurnResult",
    "TurnStatus",
    "CancelMode",
    "IntentClassifiedEvent",
    "IntentLlmClassifiedEvent",
    "IntentLlmLabelProb",
    "AttributesClassifiedEvent",
    "AttributeMeasurement",
    "AgentVariables",
    "VariableDecl",
    "LoadModelResult",
    "EmbeddedStorageInfo",
    "StringStorageKind",
    "TryllError",
    "TryllTimeoutError",
    "TryllConnectionError",
    "ErrorCode",
    "WavWriter",
    "TtsVisemeEvent",
    "VISEME_NAMES",
    "VoiceInput",
    "TranscriptUpdateKind",
    "GraphDescription",
    "InferenceEngine",
    "HotwordBias",
    "MemoryPlacement",
    "ModelRole",
    "ManagedServer",
    "ServerProcessExitedError",
    "ServerInstallError",
    "LicenceNotAcceptedError",
    "MemorySnapshot",
    "MemoryTier",
    "MemoryOwnerKind",
    "InferenceConsumerClass",
    "MemoryDevice",
    "MemoryComponent",
    "MemoryComponentDevice",
    "ModelDependency",
    "LingotionLicenceStatus",
    "LingotionStatus",
    "ModelInfo",
    "ModelStatus",
    "TtsCapabilities",
    "TtsEmotion",
    "TtsInlineTag",
    "TtsVoicePreset",
    "AgentKvCacheInitialization",
    "AgentKvCacheResidency",
    "AgentKvCachePrefixStatus",
    "AgentKvCacheStatus",
    "AgentKvCachePrefillResult",
    "AgentKvCacheEvictResult",
    "AgentWorkload",
    "DialogSnapshot",
    "DialogInteractionSnapshot",
    "DialogComponent",
    "DialogSlot",
    "DialogKnowledge",
    "DialogKnowledgeChunk",
    "DialogIntention",
    "DialogToolCall",
    "DialogToolResult",
    "DialogSummary",
    "DialogProjectionWindow",
    "DialogCompatibility",
    "DialogImportResult",
    "DialogFileSaveResult",
    "DialogFileLoadResult",
    "MutableKb",
    "MutableKbInfo",
    "MutableKbUpsert",
    "MutableKbRecord",
    "MutableKbHit",
    "MutableKbWriteResult",
    "MutableKbListPage",
    "MutableKbStats",
    "MutableKbCompatibility",
    "MutableKbEmbedTiming",
    "MutableKbSnapshot",
    "MutableKbImportResult",
    "GameMemorySnapshot",
    "GameMemorySaveResult",
    "GameMemoryLoadResult",
]
