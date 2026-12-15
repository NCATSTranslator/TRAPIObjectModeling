"""Shared methods for version detection."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from typing import Any

__all__ = [
    "has_kl_at_edge",
    "has_kl_less_edge",
    "has_list_bindings",
    "has_object_bindings",
    "has_qedge_constraint_lists",
    "has_qedge_constraints_object",
    "kg_edges",
    "meta_edges",
    "qedges",
]


def kg_edges(message: Mapping[str, Any]) -> Iterator[Mapping[str, Any]]:
    """Yield the knowledge_graph edge dicts of a message."""
    kg = message.get("knowledge_graph")
    edges = kg.get("edges") if isinstance(kg, dict) else None
    if isinstance(edges, dict):
        yield from (edge for edge in edges.values() if isinstance(edge, dict))


def qedges(message: Mapping[str, Any]) -> Iterator[Mapping[str, Any]]:
    """Yield the query_graph edge dicts of a message."""
    qg = message.get("query_graph")
    edges = qg.get("edges") if isinstance(qg, dict) else None
    if isinstance(edges, dict):
        yield from (edge for edge in edges.values() if isinstance(edge, dict))


def meta_edges(data: Mapping[str, Any]) -> Iterator[Mapping[str, Any]]:
    """Yield the edge dicts of a MetaKnowledgeGraph dict."""
    edges = data.get("edges")
    if isinstance(edges, list):
        yield from (edge for edge in edges if isinstance(edge, dict))


def _binding_values(message: Mapping[str, Any]) -> Iterator[Any]:
    """Yield node/edge/path binding values."""
    results = message.get("results")
    if not isinstance(results, list):
        return
    for result in results:
        if not isinstance(result, dict):
            continue
        node_bindings = result.get("node_bindings")
        if isinstance(node_bindings, dict):
            yield from node_bindings.values()
        analyses = result.get("analyses")
        if not isinstance(analyses, list):
            continue
        for analysis in analyses:
            if not isinstance(analysis, dict):
                continue
            for key in ("edge_bindings", "path_bindings"):
                binding_map = analysis.get(key)
                if isinstance(binding_map, dict):
                    yield from binding_map.values()


def has_list_bindings(message: Mapping[str, Any]) -> bool:
    """A binding maps to a 1.6-style list of bindings."""
    return any(isinstance(binding, list) for binding in _binding_values(message))


def has_object_bindings(message: Mapping[str, Any]) -> bool:
    """A binding maps to a 2.0-style single binding object."""
    return any(isinstance(binding, dict) for binding in _binding_values(message))


def has_kl_at_edge(message: Mapping[str, Any]) -> bool:
    """A knowledge_graph edge has first-class knowledge_level/agent_type."""
    return any(
        "knowledge_level" in edge or "agent_type" in edge for edge in kg_edges(message)
    )


def has_kl_less_edge(message: Mapping[str, Any]) -> bool:
    """A knowledge_graph edge lacks knowledge_level/agent_type."""
    return any(
        "knowledge_level" not in edge and "agent_type" not in edge
        for edge in kg_edges(message)
    )


def has_qedge_constraints_object(message: Mapping[str, Any]) -> bool:
    """A query_graph edge carries a `constraints` object (2.0 folds constraints there)."""
    return any(isinstance(edge.get("constraints"), dict) for edge in qedges(message))


def has_qedge_constraint_lists(message: Mapping[str, Any]) -> bool:
    """A query_graph edge carries 1.6's `qualifier_constraints`/`attribute_constraints`."""
    return any(
        "qualifier_constraints" in edge or "attribute_constraints" in edge
        for edge in qedges(message)
    )
