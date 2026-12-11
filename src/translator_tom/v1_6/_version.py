"""TRAPI schema version and detector for the 1.6 model package."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from translator_tom.detect._shared import (
    has_qedge_constraint_lists,
    has_qedge_constraints_object,
    kg_edges,
    node_bindings,
)
from translator_tom.detect.types import MatchSignal, VersionDetector, compatible_if

SCHEMA_VERSION = "1.6.0"


class _Detector(VersionDetector):
    """TRAPI 1.6 detection."""

    major_minor = (1, 6)

    def match_query(self, data: Mapping[str, Any]) -> MatchSignal:
        return self._query_signal(data)

    def match_async_query(self, data: Mapping[str, Any]) -> MatchSignal:
        return self._query_signal(data)

    def match_response(self, data: Mapping[str, Any]) -> MatchSignal:
        return self._signal(data)

    def match_async_query_response(self, data: Mapping[str, Any]) -> MatchSignal:
        return compatible_if("job_id" in data)  # version-identical to 2.0

    def match_async_query_status_response(self, data: Mapping[str, Any]) -> MatchSignal:
        return compatible_if("status" in data)  # version-identical to 2.0

    def match_meta_knowledge_graph(self, data: Mapping[str, Any]) -> MatchSignal:
        # Can't be exact because 1.6 is forward-compatible to 2.0
        return compatible_if("nodes" in data and "edges" in data)

    def _query_signal(self, data: Mapping[str, Any]) -> MatchSignal:
        """Query_graph structure decides; log_level/bypass_cache are only a fallback.

        These top-level flags are optional and can ride along on a 2.0 query via
        extra=allow, so they defer to a 2.0-specific query_graph rather than override it.
        """
        signal = self._signal(data)
        if signal == (True, "exact"):
            return signal
        message = data.get("message")
        contrary = isinstance(message, dict) and has_qedge_constraints_object(message)
        if ("log_level" in data or "bypass_cache" in data) and not contrary:
            return (True, "exact")
        return signal

    def _signal(self, data: Mapping[str, Any]) -> MatchSignal:
        """Exact on a 1.6 message marker, else compatible if the dict carries a message."""
        if self._has_marker(data):
            return (True, "exact")
        return compatible_if("message" in data)

    def _has_marker(self, data: Mapping[str, Any]) -> bool:
        """Message carries a structure that only exists in 1.6."""
        message = data.get("message")
        if not isinstance(message, dict):
            return False
        edge = next(kg_edges(message), None)
        if edge is not None:
            # KL/AT are required in 2.0, so lacking it means 1.6
            return "knowledge_level" not in edge and "agent_type" not in edge
        if any(isinstance(binding, list) for binding in node_bindings(message)):
            return True

        # 1.6 keeps separate constraint lists instead of a folded object
        return has_qedge_constraint_lists(message)
