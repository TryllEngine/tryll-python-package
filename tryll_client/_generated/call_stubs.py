# AUTO-GENERATED — do not edit by hand.
# Source of truth: tryll/schema/messages.fbs  +  tools/codegen/templates/protocol_call_stubs_python.py.j2
# See: docs/dev/codegen.md
"""Call-stub mixin. Each method encodes, registers, sends, and returns the reply dataclass.

Ack requests return None. SendMessage and DownloadModel have no stub (streaming).
AudioBuffer stays manual. Manual-codec requests take ``encode(request_id) -> bytes``.

A request with an ``agent_id`` field passes the id on to ``_rpc``, which keeps it on
the waiting entry: when the connection drops, that agent's caller gets the error
from this call, so the agent's error callback is not called as well. The stub of a
manual-codec request cannot see the id inside ``encode`` and takes it as the
keyword ``agent_id``.
"""
from __future__ import annotations

from tryll_client._generated._fingerprint import CODEGEN_FINGERPRINT as _EXPECTED_FP
if _EXPECTED_FP != "5dafbcb50908":
    raise ImportError(
        "Tryll codegen mismatch: this module was generated against fingerprint "
        "5dafbcb50908 but _fingerprint.py reports " + _EXPECTED_FP +
        ". Run `cmake --build` in tryll/."
    )


class CallStubs:
    """Mixin for TryllClient. Methods call ``self._rpc``."""



    def _send_set_inference_throttle(self, throttle):
        from tryll_client._generated import codec_gen
        self._send(codec_gen.encode_set_inference_throttle(
            throttle))


    def _call_create_session(self, game_name, locale, model_config, client_runtime, client_platform, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """CreateSession."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import CreateSessionResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_create_session_request(
                request_id=request_id, game_name=game_name, locale=locale, model_config=model_config, client_runtime=client_runtime, client_platform=client_platform),
            timeout,
            expected=CreateSessionResponse,
            request_id=request_id,
            as_fields=as_fields)
        return body


    def _call_create_agent(self, encode, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """CreateAgent."""
        from tryll_client._generated.messages_dataclasses import CreateAgentResponse
        body = self._rpc(
            encode, timeout, expected=CreateAgentResponse,
            request_id=request_id, as_fields=as_fields)
        return body


    def _call_destroy_agent(self, agent_id, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """DestroyAgent."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import Ack
        body = self._rpc(
            lambda request_id: codec_gen.encode_destroy_agent_request(
                request_id=request_id, agent_id=agent_id),
            timeout,
            expected=Ack,
            request_id=request_id,
            as_fields=as_fields,
            agent_id=agent_id)
        # Empty on every ack except a SetAgentVoice mode fallback.
        return getattr(body, "warning", None) or None


    def _call_list_models(self, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """ListModels."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import ListModelsResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_list_models_request(
                request_id=request_id),
            timeout,
            expected=ListModelsResponse,
            request_id=request_id,
            as_fields=as_fields)
        return body


    def _call_create_string_storage(self, name, kind, strings, keys, file_path, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """CreateStringStorage."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import CreateStringStorageResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_create_string_storage_request(
                request_id=request_id, name=name, kind=kind, strings=strings, keys=keys, file_path=file_path),
            timeout,
            expected=CreateStringStorageResponse,
            request_id=request_id,
            as_fields=as_fields)
        return body


    def _call_destroy_string_storage(self, name, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """DestroyStringStorage."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import Ack
        body = self._rpc(
            lambda request_id: codec_gen.encode_destroy_string_storage_request(
                request_id=request_id, name=name),
            timeout,
            expected=Ack,
            request_id=request_id,
            as_fields=as_fields)
        # Empty on every ack except a SetAgentVoice mode fallback.
        return getattr(body, "warning", None) or None


    def _call_load_model(self, model_name, placement, placement_is_override, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """LoadModel."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import LoadModelResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_load_model_request(
                request_id=request_id, model_name=model_name, placement=placement, placement_is_override=placement_is_override),
            timeout,
            expected=LoadModelResponse,
            request_id=request_id,
            as_fields=as_fields)
        return body


    def _call_unload_model(self, model_name, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """UnloadModel."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import Ack
        body = self._rpc(
            lambda request_id: codec_gen.encode_unload_model_request(
                request_id=request_id, model_name=model_name),
            timeout,
            expected=Ack,
            request_id=request_id,
            as_fields=as_fields)
        # Empty on every ack except a SetAgentVoice mode fallback.
        return getattr(body, "warning", None) or None


    def _call_create_embedded_string_storage(self, name, config_path, strings, embedding_model, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """CreateEmbeddedStringStorage."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import CreateEmbeddedStringStorageResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_create_embedded_string_storage_request(
                request_id=request_id, name=name, config_path=config_path, strings=strings, embedding_model=embedding_model),
            timeout,
            expected=CreateEmbeddedStringStorageResponse,
            request_id=request_id,
            as_fields=as_fields)
        return body


    def _call_destroy_embedded_string_storage(self, name, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """DestroyEmbeddedStringStorage."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import Ack
        body = self._rpc(
            lambda request_id: codec_gen.encode_destroy_embedded_string_storage_request(
                request_id=request_id, name=name),
            timeout,
            expected=Ack,
            request_id=request_id,
            as_fields=as_fields)
        # Empty on every ack except a SetAgentVoice mode fallback.
        return getattr(body, "warning", None) or None


    def _call_change_agent_param(self, encode, *, timeout: float, request_id: int | None = None, as_fields: bool = False, agent_id: int = 0):
        """ChangeAgentParam."""
        from tryll_client._generated.messages_dataclasses import Ack
        body = self._rpc(
            encode, timeout, expected=Ack,
            request_id=request_id, as_fields=as_fields, agent_id=agent_id)
        # Empty on every ack except a SetAgentVoice mode fallback.
        return getattr(body, "warning", None) or None


    def _call_create_voice_input(self, model_name, input_format, vad_threshold, vad_min_silence_ms, vad_speech_pad_ms, hotwords_storage_path, hotwords_score, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """CreateVoiceInput."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import CreateVoiceInputResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_create_voice_input_request(
                request_id=request_id, model_name=model_name, input_format=input_format, vad_threshold=vad_threshold, vad_min_silence_ms=vad_min_silence_ms, vad_speech_pad_ms=vad_speech_pad_ms, hotwords_storage_path=hotwords_storage_path, hotwords_score=hotwords_score),
            timeout,
            expected=CreateVoiceInputResponse,
            request_id=request_id,
            as_fields=as_fields)
        return body


    def _call_begin_utterance(self, voice_input_id, auto_finish_on_silence, max_utterance_ms, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """BeginUtterance."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import Ack
        body = self._rpc(
            lambda request_id: codec_gen.encode_begin_utterance_request(
                request_id=request_id, voice_input_id=voice_input_id, auto_finish_on_silence=auto_finish_on_silence, max_utterance_ms=max_utterance_ms),
            timeout,
            expected=Ack,
            request_id=request_id,
            as_fields=as_fields)
        # Empty on every ack except a SetAgentVoice mode fallback.
        return getattr(body, "warning", None) or None


    def _call_end_utterance(self, voice_input_id, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """EndUtterance."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import Ack
        body = self._rpc(
            lambda request_id: codec_gen.encode_end_utterance_request(
                request_id=request_id, voice_input_id=voice_input_id),
            timeout,
            expected=Ack,
            request_id=request_id,
            as_fields=as_fields)
        # Empty on every ack except a SetAgentVoice mode fallback.
        return getattr(body, "warning", None) or None


    def _call_cancel_utterance(self, voice_input_id, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """CancelUtterance."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import Ack
        body = self._rpc(
            lambda request_id: codec_gen.encode_cancel_utterance_request(
                request_id=request_id, voice_input_id=voice_input_id),
            timeout,
            expected=Ack,
            request_id=request_id,
            as_fields=as_fields)
        # Empty on every ack except a SetAgentVoice mode fallback.
        return getattr(body, "warning", None) or None


    def _call_destroy_voice_input(self, voice_input_id, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """DestroyVoiceInput."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import Ack
        body = self._rpc(
            lambda request_id: codec_gen.encode_destroy_voice_input_request(
                request_id=request_id, voice_input_id=voice_input_id),
            timeout,
            expected=Ack,
            request_id=request_id,
            as_fields=as_fields)
        # Empty on every ack except a SetAgentVoice mode fallback.
        return getattr(body, "warning", None) or None


    def _call_delete_model(self, model_name, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """DeleteModel."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import Ack
        body = self._rpc(
            lambda request_id: codec_gen.encode_delete_model_request(
                request_id=request_id, model_name=model_name),
            timeout,
            expected=Ack,
            request_id=request_id,
            as_fields=as_fields)
        # Empty on every ack except a SetAgentVoice mode fallback.
        return getattr(body, "warning", None) or None


    def _call_debug_command(self, command, payload, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """DebugCommand. May never reply."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import DebugCommandResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_debug_command_request(
                request_id=request_id, command=command, payload=payload),
            timeout,
            expected=DebugCommandResponse,
            request_id=request_id,
            as_fields=as_fields)
        return body


    def _call_cancel(self, agent_id, mode, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """Cancel."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import Ack
        body = self._rpc(
            lambda request_id: codec_gen.encode_cancel_request(
                request_id=request_id, agent_id=agent_id, mode=mode),
            timeout,
            expected=Ack,
            request_id=request_id,
            as_fields=as_fields,
            agent_id=agent_id)
        # Empty on every ack except a SetAgentVoice mode fallback.
        return getattr(body, "warning", None) or None


    def _call_resume_agent(self, encode, *, timeout: float, request_id: int | None = None, as_fields: bool = False, agent_id: int = 0):
        """ResumeAgent."""
        from tryll_client._generated.messages_dataclasses import Ack
        body = self._rpc(
            encode, timeout, expected=Ack,
            request_id=request_id, as_fields=as_fields, agent_id=agent_id)
        # Empty on every ack except a SetAgentVoice mode fallback.
        return getattr(body, "warning", None) or None


    def _call_update_agent_variables(self, encode, *, timeout: float, request_id: int | None = None, as_fields: bool = False, agent_id: int = 0):
        """UpdateAgentVariables."""
        from tryll_client._generated.messages_dataclasses import Ack
        body = self._rpc(
            encode, timeout, expected=Ack,
            request_id=request_id, as_fields=as_fields, agent_id=agent_id)
        # Empty on every ack except a SetAgentVoice mode fallback.
        return getattr(body, "warning", None) or None


    def _call_get_agent_variables(self, agent_id, names, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """GetAgentVariables."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import GetAgentVariablesResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_get_agent_variables_request(
                request_id=request_id, agent_id=agent_id, names=names),
            timeout,
            expected=GetAgentVariablesResponse,
            request_id=request_id,
            as_fields=as_fields,
            agent_id=agent_id)
        return body


    def _call_prefill_agent_kv_cache(self, agent_id, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """PrefillAgentKvCache."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import PrefillAgentKvCacheResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_prefill_agent_kv_cache_request(
                request_id=request_id, agent_id=agent_id),
            timeout,
            expected=PrefillAgentKvCacheResponse,
            request_id=request_id,
            as_fields=as_fields,
            agent_id=agent_id)
        return body


    def _call_evict_agent_kv_cache(self, agent_id, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """EvictAgentKvCache."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import EvictAgentKvCacheResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_evict_agent_kv_cache_request(
                request_id=request_id, agent_id=agent_id),
            timeout,
            expected=EvictAgentKvCacheResponse,
            request_id=request_id,
            as_fields=as_fields,
            agent_id=agent_id)
        return body


    def _call_get_agent_kv_cache_status(self, agent_id, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """GetAgentKvCacheStatus."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import GetAgentKvCacheStatusResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_get_agent_kv_cache_status_request(
                request_id=request_id, agent_id=agent_id),
            timeout,
            expected=GetAgentKvCacheStatusResponse,
            request_id=request_id,
            as_fields=as_fields,
            agent_id=agent_id)
        return body


    def _call_append_interactions(self, encode, *, timeout: float, request_id: int | None = None, as_fields: bool = False, agent_id: int = 0):
        """AppendInteractions."""
        from tryll_client._generated.messages_dataclasses import AppendInteractionsResponse
        body = self._rpc(
            encode, timeout, expected=AppendInteractionsResponse,
            request_id=request_id, as_fields=as_fields, agent_id=agent_id)
        return body


    def _call_remove_interactions_from_end(self, agent_id, count, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """RemoveInteractionsFromEnd."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import RemoveInteractionsFromEndResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_remove_interactions_from_end_request(
                request_id=request_id, agent_id=agent_id, count=count),
            timeout,
            expected=RemoveInteractionsFromEndResponse,
            request_id=request_id,
            as_fields=as_fields,
            agent_id=agent_id)
        return body


    def _call_set_session_locale(self, locale, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """SetSessionLocale."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import Ack
        body = self._rpc(
            lambda request_id: codec_gen.encode_set_session_locale_request(
                request_id=request_id, locale=locale),
            timeout,
            expected=Ack,
            request_id=request_id,
            as_fields=as_fields)
        # Empty on every ack except a SetAgentVoice mode fallback.
        return getattr(body, "warning", None) or None


    def _call_export_dialog(self, agent_id, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """ExportDialog."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import ExportDialogResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_export_dialog_request(
                request_id=request_id, agent_id=agent_id),
            timeout,
            expected=ExportDialogResponse,
            request_id=request_id,
            as_fields=as_fields,
            agent_id=agent_id)
        return body


    def _call_import_dialog(self, encode, *, timeout: float, request_id: int | None = None, as_fields: bool = False, agent_id: int = 0):
        """ImportDialog."""
        from tryll_client._generated.messages_dataclasses import ImportDialogResponse
        body = self._rpc(
            encode, timeout, expected=ImportDialogResponse,
            request_id=request_id, as_fields=as_fields, agent_id=agent_id)
        return body


    def _call_get_memory_consumption(self, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """GetMemoryConsumption."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import GetMemoryConsumptionResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_get_memory_consumption_request(
                request_id=request_id),
            timeout,
            expected=GetMemoryConsumptionResponse,
            request_id=request_id,
            as_fields=as_fields)
        return body


    def _call_ensure_mutable_kb(self, name, schema, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """EnsureMutableKb."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import EnsureMutableKbResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_ensure_mutable_kb_request(
                request_id=request_id, name=name, schema=schema),
            timeout,
            expected=EnsureMutableKbResponse,
            request_id=request_id,
            as_fields=as_fields)
        return body


    def _call_enumerate_mutable_kbs(self, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """EnumerateMutableKbs."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import EnumerateMutableKbsResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_enumerate_mutable_kbs_request(
                request_id=request_id),
            timeout,
            expected=EnumerateMutableKbsResponse,
            request_id=request_id,
            as_fields=as_fields)
        return body


    def _call_mutable_kb_write(self, name, schema, records, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """MutableKbWrite."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import MutableKbWriteResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_mutable_kb_write_request(
                request_id=request_id, name=name, schema=schema, records=records),
            timeout,
            expected=MutableKbWriteResponse,
            request_id=request_id,
            as_fields=as_fields)
        return body


    def _call_mutable_kb_delete(self, name, ids, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """MutableKbDelete."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import MutableKbDeleteResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_mutable_kb_delete_request(
                request_id=request_id, name=name, ids=ids),
            timeout,
            expected=MutableKbDeleteResponse,
            request_id=request_id,
            as_fields=as_fields)
        return body


    def _call_mutable_kb_clear(self, name, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """MutableKbClear."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import MutableKbClearResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_mutable_kb_clear_request(
                request_id=request_id, name=name),
            timeout,
            expected=MutableKbClearResponse,
            request_id=request_id,
            as_fields=as_fields)
        return body


    def _call_mutable_kb_query(self, name, query_text, top_k, retrieval_mode, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """MutableKbQuery."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import MutableKbQueryResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_mutable_kb_query_request(
                request_id=request_id, name=name, query_text=query_text, top_k=top_k, retrieval_mode=retrieval_mode),
            timeout,
            expected=MutableKbQueryResponse,
            request_id=request_id,
            as_fields=as_fields)
        return body


    def _call_mutable_kb_get(self, name, id, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """MutableKbGet."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import MutableKbGetResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_mutable_kb_get_request(
                request_id=request_id, name=name, id=id),
            timeout,
            expected=MutableKbGetResponse,
            request_id=request_id,
            as_fields=as_fields)
        return body


    def _call_mutable_kb_list(self, name, offset, limit, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """MutableKbList."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import MutableKbListResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_mutable_kb_list_request(
                request_id=request_id, name=name, offset=offset, limit=limit),
            timeout,
            expected=MutableKbListResponse,
            request_id=request_id,
            as_fields=as_fields)
        return body


    def _call_mutable_kb_stats(self, name, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """MutableKbStats."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import MutableKbStatsResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_mutable_kb_stats_request(
                request_id=request_id, name=name),
            timeout,
            expected=MutableKbStatsResponse,
            request_id=request_id,
            as_fields=as_fields)
        return body


    def _call_export_mutable_kb(self, name, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """ExportMutableKb."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import ExportMutableKbResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_export_mutable_kb_request(
                request_id=request_id, name=name),
            timeout,
            expected=ExportMutableKbResponse,
            request_id=request_id,
            as_fields=as_fields)
        return body


    def _call_import_mutable_kb(self, encode, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """ImportMutableKb."""
        from tryll_client._generated.messages_dataclasses import ImportMutableKbResponse
        body = self._rpc(
            encode, timeout, expected=ImportMutableKbResponse,
            request_id=request_id, as_fields=as_fields)
        return body


    def _call_save_game_memory(self, path, save_id, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """SaveGameMemory."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import SaveGameMemoryResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_save_game_memory_request(
                request_id=request_id, path=path, save_id=save_id),
            timeout,
            expected=SaveGameMemoryResponse,
            request_id=request_id,
            as_fields=as_fields)
        return body


    def _call_load_game_memory(self, path, compatibility, embed_timing, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """LoadGameMemory."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import LoadGameMemoryResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_load_game_memory_request(
                request_id=request_id, path=path, compatibility=compatibility, embed_timing=embed_timing),
            timeout,
            expected=LoadGameMemoryResponse,
            request_id=request_id,
            as_fields=as_fields)
        return body


    def _call_save_dialog(self, agent_id, path, save_id, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """SaveDialog."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import SaveDialogResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_save_dialog_request(
                request_id=request_id, agent_id=agent_id, path=path, save_id=save_id),
            timeout,
            expected=SaveDialogResponse,
            request_id=request_id,
            as_fields=as_fields,
            agent_id=agent_id)
        return body


    def _call_load_dialog(self, agent_id, path, compatibility, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """LoadDialog."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import LoadDialogResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_load_dialog_request(
                request_id=request_id, agent_id=agent_id, path=path, compatibility=compatibility),
            timeout,
            expected=LoadDialogResponse,
            request_id=request_id,
            as_fields=as_fields,
            agent_id=agent_id)
        return body


    def _call_set_agent_voice(self, agent_id, voice, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """SetAgentVoice."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import Ack
        body = self._rpc(
            lambda request_id: codec_gen.encode_set_agent_voice_request(
                request_id=request_id, agent_id=agent_id, voice=voice),
            timeout,
            expected=Ack,
            request_id=request_id,
            as_fields=as_fields,
            agent_id=agent_id)
        # Empty on every ack except a SetAgentVoice mode fallback.
        return getattr(body, "warning", None) or None


    def _call_set_agent_delivery_mode(self, agent_id, mode, intensity, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """SetAgentDeliveryMode."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import Ack
        body = self._rpc(
            lambda request_id: codec_gen.encode_set_agent_delivery_mode_request(
                request_id=request_id, agent_id=agent_id, mode=mode, intensity=intensity),
            timeout,
            expected=Ack,
            request_id=request_id,
            as_fields=as_fields,
            agent_id=agent_id)
        # Empty on every ack except a SetAgentVoice mode fallback.
        return getattr(body, "warning", None) or None


    def _call_import_lingotion_pack(self, pack_path, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """ImportLingotionPack."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import ImportLingotionPackResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_import_lingotion_pack_request(
                request_id=request_id, pack_path=pack_path),
            timeout,
            expected=ImportLingotionPackResponse,
            request_id=request_id,
            as_fields=as_fields)
        return body


    def _call_get_lingotion_status(self, *, timeout: float, request_id: int | None = None, as_fields: bool = False):
        """GetLingotionStatus."""
        from tryll_client._generated import codec_gen
        from tryll_client._generated.messages_dataclasses import GetLingotionStatusResponse
        body = self._rpc(
            lambda request_id: codec_gen.encode_get_lingotion_status_request(
                request_id=request_id),
            timeout,
            expected=GetLingotionStatusResponse,
            request_id=request_id,
            as_fields=as_fields)
        return body
