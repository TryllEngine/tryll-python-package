# AUTO-GENERATED — do not edit by hand.
# Source of truth: tryll/schema/nodes.fbs  +  tools/codegen/templates/python_builder.py.j2
# See: docs/dev/codegen.md
"""Generated ``add_<node>`` builder methods for GraphDescription.

``tryll_client.graph.GraphDescription`` inherits :class:`GraphBuilderMixin`, so
the methods are real ones: editors complete them, type checkers check their
params, and the API reference lists them.

This module must not import ``tryll_client.graph`` (that module imports this one).
"""
from __future__ import annotations

from typing import Self

from tryll_client._generated._fingerprint import CODEGEN_FINGERPRINT as _EXPECTED_FP
if _EXPECTED_FP != "5dafbcb50908":
    raise ImportError(
        "Tryll codegen mismatch: this module was generated against fingerprint "
        "5dafbcb50908 but _fingerprint.py reports " + _EXPECTED_FP +
        ". Run `cmake --build` in tryll/."
    )

from tryll_client._generated.node_params import NodeParamsBase
from tryll_client._generated.node_params import GenerateParams
from tryll_client._generated.node_params import RegexGuardrailParams
from tryll_client._generated.node_params import CannedResponseParams
from tryll_client._generated.node_params import ToolCallParams
from tryll_client._generated.node_params import RetrieveParams
from tryll_client._generated.node_params import InstructionParams
from tryll_client._generated.node_params import ClassifyIntentParams
from tryll_client._generated.node_params import ClassifyIntentLLMParams
from tryll_client._generated.node_params import IntentToInstructionParams
from tryll_client._generated.node_params import GenerateAndSpeakParams
from tryll_client._generated.node_params import SpeakParams
from tryll_client._generated.node_params import PauseParams
from tryll_client._generated.node_params import TransformParams
from tryll_client._generated.node_params import BranchParams
from tryll_client._generated.node_params import WriteToMemoryParams
from tryll_client._generated.node_params import SummarizeParams
from tryll_client._generated.node_params import ClassifyAttributesLLMParams

__all__ = ["GraphBuilderMixin"]


class GraphBuilderMixin:
    """The typed ``add_<node>`` methods of ``GraphDescription``, one per node type.

    Each method is :meth:`add_node` with the params class of its node fixed.
    Wiring lives on the params: set the ``<exit_name>_exit`` fields to the name
    of the next node; an empty string ends the turn.
    """

    def add_node(self, name: str, params: NodeParamsBase) -> Self:
        """Add a node of any type. ``GraphDescription`` implements this."""
        raise NotImplementedError

    def add_generate(self, name: str, params: GenerateParams) -> Self:
        """Add a Generate node to the graph.

        Args:
            name: Graph-unique node name. The ``*_exit`` fields of other nodes
                and ``set_start_node`` refer to the node by this name.
            params: Typed parameters of the node, including its exit wiring.

        Returns:
            This graph, so calls can be chained.
        """
        return self.add_node(name, params)

    def add_regex_guardrail(self, name: str, params: RegexGuardrailParams) -> Self:
        """Add a RegexGuardrail node to the graph.

        Args:
            name: Graph-unique node name. The ``*_exit`` fields of other nodes
                and ``set_start_node`` refer to the node by this name.
            params: Typed parameters of the node, including its exit wiring.

        Returns:
            This graph, so calls can be chained.
        """
        return self.add_node(name, params)

    def add_canned_response(self, name: str, params: CannedResponseParams) -> Self:
        """Add a CannedResponse node to the graph.

        Args:
            name: Graph-unique node name. The ``*_exit`` fields of other nodes
                and ``set_start_node`` refer to the node by this name.
            params: Typed parameters of the node, including its exit wiring.

        Returns:
            This graph, so calls can be chained.
        """
        return self.add_node(name, params)

    def add_tool_call(self, name: str, params: ToolCallParams) -> Self:
        """Add a ToolCall node to the graph.

        Args:
            name: Graph-unique node name. The ``*_exit`` fields of other nodes
                and ``set_start_node`` refer to the node by this name.
            params: Typed parameters of the node, including its exit wiring.

        Returns:
            This graph, so calls can be chained.
        """
        return self.add_node(name, params)

    def add_retrieve(self, name: str, params: RetrieveParams) -> Self:
        """Add a Retrieve node to the graph.

        Args:
            name: Graph-unique node name. The ``*_exit`` fields of other nodes
                and ``set_start_node`` refer to the node by this name.
            params: Typed parameters of the node, including its exit wiring.

        Returns:
            This graph, so calls can be chained.
        """
        return self.add_node(name, params)

    def add_instruction(self, name: str, params: InstructionParams) -> Self:
        """Add a Instruction node to the graph.

        Args:
            name: Graph-unique node name. The ``*_exit`` fields of other nodes
                and ``set_start_node`` refer to the node by this name.
            params: Typed parameters of the node, including its exit wiring.

        Returns:
            This graph, so calls can be chained.
        """
        return self.add_node(name, params)

    def add_classify_intent(self, name: str, params: ClassifyIntentParams) -> Self:
        """Add a ClassifyIntent node to the graph.

        Args:
            name: Graph-unique node name. The ``*_exit`` fields of other nodes
                and ``set_start_node`` refer to the node by this name.
            params: Typed parameters of the node, including its exit wiring.

        Returns:
            This graph, so calls can be chained.
        """
        return self.add_node(name, params)

    def add_classify_intent_llm(self, name: str, params: ClassifyIntentLLMParams) -> Self:
        """Add a ClassifyIntentLLM node to the graph.

        Args:
            name: Graph-unique node name. The ``*_exit`` fields of other nodes
                and ``set_start_node`` refer to the node by this name.
            params: Typed parameters of the node, including its exit wiring.

        Returns:
            This graph, so calls can be chained.
        """
        return self.add_node(name, params)

    def add_intent_to_instruction(self, name: str, params: IntentToInstructionParams) -> Self:
        """Add a IntentToInstruction node to the graph.

        Args:
            name: Graph-unique node name. The ``*_exit`` fields of other nodes
                and ``set_start_node`` refer to the node by this name.
            params: Typed parameters of the node, including its exit wiring.

        Returns:
            This graph, so calls can be chained.
        """
        return self.add_node(name, params)

    def add_generate_and_speak(self, name: str, params: GenerateAndSpeakParams) -> Self:
        """Add a GenerateAndSpeak node to the graph.

        Args:
            name: Graph-unique node name. The ``*_exit`` fields of other nodes
                and ``set_start_node`` refer to the node by this name.
            params: Typed parameters of the node, including its exit wiring.

        Returns:
            This graph, so calls can be chained.
        """
        return self.add_node(name, params)

    def add_speak(self, name: str, params: SpeakParams) -> Self:
        """Add a Speak node to the graph.

        Args:
            name: Graph-unique node name. The ``*_exit`` fields of other nodes
                and ``set_start_node`` refer to the node by this name.
            params: Typed parameters of the node, including its exit wiring.

        Returns:
            This graph, so calls can be chained.
        """
        return self.add_node(name, params)

    def add_pause(self, name: str, params: PauseParams) -> Self:
        """Add a Pause node to the graph.

        Args:
            name: Graph-unique node name. The ``*_exit`` fields of other nodes
                and ``set_start_node`` refer to the node by this name.
            params: Typed parameters of the node, including its exit wiring.

        Returns:
            This graph, so calls can be chained.
        """
        return self.add_node(name, params)

    def add_transform(self, name: str, params: TransformParams) -> Self:
        """Add a Transform node to the graph.

        Args:
            name: Graph-unique node name. The ``*_exit`` fields of other nodes
                and ``set_start_node`` refer to the node by this name.
            params: Typed parameters of the node, including its exit wiring.

        Returns:
            This graph, so calls can be chained.
        """
        return self.add_node(name, params)

    def add_branch(self, name: str, params: BranchParams) -> Self:
        """Add a Branch node to the graph.

        Args:
            name: Graph-unique node name. The ``*_exit`` fields of other nodes
                and ``set_start_node`` refer to the node by this name.
            params: Typed parameters of the node, including its exit wiring.

        Returns:
            This graph, so calls can be chained.
        """
        return self.add_node(name, params)

    def add_write_to_memory(self, name: str, params: WriteToMemoryParams) -> Self:
        """Add a WriteToMemory node to the graph.

        Args:
            name: Graph-unique node name. The ``*_exit`` fields of other nodes
                and ``set_start_node`` refer to the node by this name.
            params: Typed parameters of the node, including its exit wiring.

        Returns:
            This graph, so calls can be chained.
        """
        return self.add_node(name, params)

    def add_summarize(self, name: str, params: SummarizeParams) -> Self:
        """Add a Summarize node to the graph.

        Args:
            name: Graph-unique node name. The ``*_exit`` fields of other nodes
                and ``set_start_node`` refer to the node by this name.
            params: Typed parameters of the node, including its exit wiring.

        Returns:
            This graph, so calls can be chained.
        """
        return self.add_node(name, params)

    def add_classify_attributes_llm(self, name: str, params: ClassifyAttributesLLMParams) -> Self:
        """Add a ClassifyAttributesLLM node to the graph.

        Args:
            name: Graph-unique node name. The ``*_exit`` fields of other nodes
                and ``set_start_node`` refer to the node by this name.
            params: Typed parameters of the node, including its exit wiring.

        Returns:
            This graph, so calls can be chained.
        """
        return self.add_node(name, params)
