"""Shared methods for version detection."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from typing import Any

__all__ = [
    "has_qedge_constraint_lists",
    "has_qedge_constraints_object",
    "kg_edges",
    "meta_edges",
    "node_bindings",
    "qedges",
]


def kg_edges(message: Mapping[str, Any]) -> Iterator[Mapping[str, Any]]:
    """Yield the knowledge_graph edge dicts of a message."""
    kg = message.get("knowledge_graph")
    edges = kg.get("edges") if isinstance(kg, dict) else None
    if isinstance(edges, dict):
        yield from (edge for edge in edges.values() if isinstance(edge, dict))


def node_bindings(message: Mapping[str, Any]) -> Iterator[Any]:
    """Yield the node_binding values of every result in a message."""
    results = message.get("results")
    if not isinstance(results, list):
        return
    for result in results:
        bindings = result.get("node_bindings") if isinstance(result, dict) else None
        if isinstance(bindings, dict):
            yield from bindings.values()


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


def has_qedge_constraints_object(message: Mapping[str, Any]) -> bool:
    """A query_graph edge carries a `constraints` object (2.0 folds constraints there)."""
    return any(isinstance(edge.get("constraints"), dict) for edge in qedges(message))


def has_qedge_constraint_lists(message: Mapping[str, Any]) -> bool:
    """A query_graph edge carries 1.6's `qualifier_constraints`/`attribute_constraints`."""
    return any(
        "qualifier_constraints" in edge or "attribute_constraints" in edge
        for edge in qedges(message)
    )
