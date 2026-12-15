"""TRAPI schema version and detector for the 1.6 model package."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from translator_tom.detect._shared import (
    has_kl_at_edge,
    has_kl_less_edge,
    has_list_bindings,
    has_object_bindings,
    has_qedge_constraint_lists,
    has_qedge_constraints_object,
)
from translator_tom.detect.types import (
    NO_MATCH,
    MatchSignal,
    VersionDetector,
    compatible_if,
)

SCHEMA_VERSION = "1.6.0"


class _Detector(VersionDetector):
    """TRAPI 1.6 detection."""

    major_minor = (1, 6)

    def match_query(self, data: Mapping[str, Any]) -> MatchSignal:
        if self._has_marker(data):
            return (True, "exact")
        if self._has_contrary(data):
            return NO_MATCH
        message = data.get("message")
        contrary = isinstance(message, dict) and has_qedge_constraints_object(message)
        # log_level/bypass_cache are 1.6-only but defer to a 2.0-specific query_graph
        if ("log_level" in data or "bypass_cache" in data) and not contrary:
            return (True, "exact")
        return compatible_if("message" in data)

    def match_async_query(self, data: Mapping[str, Any]) -> MatchSignal:
        return self.match_query(data)  # AsyncQuery matches like Query

    def match_response(self, data: Mapping[str, Any]) -> MatchSignal:
        if self._has_marker(data):
            return (True, "exact")
        if self._has_contrary(data):
            return NO_MATCH
        return compatible_if("message" in data)

    def match_async_query_response(self, data: Mapping[str, Any]) -> MatchSignal:
        return compatible_if("job_id" in data)  # version-identical to 2.0

    def match_async_query_status_response(self, data: Mapping[str, Any]) -> MatchSignal:
        return compatible_if("status" in data)  # version-identical to 2.0

    def match_meta_knowledge_graph(self, data: Mapping[str, Any]) -> MatchSignal:
        # Can't be exact because 1.6 is forward-compatible to 2.0
        return compatible_if("nodes" in data and "edges" in data)

    def _has_marker(self, data: Mapping[str, Any]) -> bool:
        """Message carries a structure that only 1.6 can represent."""
        message = data.get("message")
        if not isinstance(message, dict):
            return False
        return (
            has_kl_less_edge(message)
            or has_list_bindings(message)
            or has_qedge_constraint_lists(message)
        )

    def _has_contrary(self, data: Mapping[str, Any]) -> bool:
        """Message carries a 2.0-only structure that 1.6 cannot validate."""
        message = data.get("message")
        if not isinstance(message, dict):
            return False
        return has_object_bindings(message) or has_kl_at_edge(message)
