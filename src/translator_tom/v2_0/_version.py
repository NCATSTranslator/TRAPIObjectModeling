"""TRAPI schema version and detector for the 2.0 model package."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from translator_tom.detect._shared import (
    has_qedge_constraint_lists,
    has_qedge_constraints_object,
    kg_edges,
    meta_edges,
    node_bindings,
)
from translator_tom.detect.types import MatchSignal, VersionDetector, compatible_if

if TYPE_CHECKING:
    from collections.abc import Mapping

SCHEMA_VERSION = "2.0.0"


class _Detector(VersionDetector):
    """TRAPI 2.0 detection."""

    major_minor = (2, 0)

    def match_query(self, data: Mapping[str, Any]) -> MatchSignal:
        return self._query_signal(data)

    def match_async_query(self, data: Mapping[str, Any]) -> MatchSignal:
        return self._query_signal(data)

    def match_response(self, data: Mapping[str, Any]) -> MatchSignal:
        return self._signal(data)

    def match_async_query_response(self, data: Mapping[str, Any]) -> MatchSignal:
        return compatible_if("job_id" in data)  # version-identical to 1.6

    def match_async_query_status_response(self, data: Mapping[str, Any]) -> MatchSignal:
        return compatible_if("status" in data)  # version-identical to 1.6

    def match_meta_knowledge_graph(self, data: Mapping[str, Any]) -> MatchSignal:
        # KL/AT and sources on MetaKG are 2.0-specific, but not required
        if any(
            "knowledge_levels" in edge or "agent_types" in edge or "sources" in edge
            for edge in meta_edges(data)
        ):
            return (True, "exact")
        return compatible_if("nodes" in data and "edges" in data)

    def _query_signal(self, data: Mapping[str, Any]) -> MatchSignal:
        signal = self._signal(data)
        if signal == (True, "exact"):
            return signal
        message = data.get("message")
        contrary = isinstance(message, dict) and has_qedge_constraint_lists(message)
        # Fallback if nothing else conclusive
        if "parameters" in data and not contrary:
            return (True, "exact")
        return signal

    def _signal(self, data: Mapping[str, Any]) -> MatchSignal:
        """Exact on a 2.0 message marker, else compatible if the dict carries a message."""
        if self._has_marker(data):
            return (True, "exact")
        return compatible_if("message" in data)

    def _has_marker(self, data: Mapping[str, Any]) -> bool:
        """Message carries a structure that only exists in 2.0."""
        message = data.get("message")
        if not isinstance(message, dict):
            return False

        # KL/AT are required on edge level
        if any("knowledge_level" in e or "agent_type" in e for e in kg_edges(message)):
            return True
        # Binding structure changed in 2.0
        if any(isinstance(binding, dict) for binding in node_bindings(message)):
            return True
        # Constraints folded into a single object in 2.0
        return has_qedge_constraints_object(message)
