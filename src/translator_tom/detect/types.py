"""Types and base class for TRAPI version detection."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping
from typing import Any, Literal, TypedDict

from casefy import snakecase

__all__ = [
    "NO_MATCH",
    "CommunicationObject",
    "Confidence",
    "DetectionResult",
    "MatchSignal",
    "VersionDetector",
    "compatible_if",
    "registered_detectors",
]

Confidence = Literal["exact", "compatible", "unknown"]
"""
exact: The version is uniquely identified
compatible: The given object is compatible with the version
unknown: The given object is not matchable to a version
"""

MatchSignal = tuple[bool, Confidence]

# Supported TRAPI objects for version detection
CommunicationObject = Literal[
    "Query",
    "AsyncQuery",
    "Response",
    "AsyncQueryResponse",
    "AsyncQueryStatusResponse",
    "MetaKnowledgeGraph",
]

NO_MATCH: MatchSignal = (False, "unknown")


def compatible_if(present: bool) -> MatchSignal:
    """(True, "compatible") when the kind's required shape is present, else a no-match."""
    return (True, "compatible") if present else NO_MATCH


class DetectionResult(TypedDict):
    """Version detections for a dict.

    highest_exact/highest_compatible highest version for that confidence.
    versions maps every detected version to its confidence, highest version first.
    """

    highest_exact: str | None
    highest_compatible: str | None
    versions: dict[str, Confidence]


_DETECTORS: list[VersionDetector] = []


class VersionDetector(ABC):
    """Detector for one TRAPI version.

    Defines a match method for each type of communication object.
    Matches return (match, confidence) to cover ambiguities.
    """

    major_minor: tuple[int, int]

    def __init_subclass__(cls, **kwargs: Any) -> None:
        """Register each version detector by its unique major_minor."""
        super().__init_subclass__(**kwargs)
        major_minor = getattr(cls, "major_minor", None)
        if major_minor is None:
            raise TypeError(f"{cls.__name__} must set `major_minor`.")
        if any(detector.major_minor == major_minor for detector in _DETECTORS):
            raise ValueError(
                f"A detector for TRAPI {major_minor} is already registered."
            )

        _DETECTORS.append(cls())

    @property
    def version(self) -> str:
        """The `major.minor.x` family this detector recognizes."""
        return f"{self.major_minor[0]}.{self.major_minor[1]}.x"

    def match(self, kind: CommunicationObject, data: Mapping[str, Any]) -> MatchSignal:
        """Check for match against a specific object."""
        # Find appropriate match via snakecase
        probe: Callable[[Mapping[str, Any]], MatchSignal] = getattr(
            self, f"match_{snakecase(kind)}"
        )
        return probe(data)

    @abstractmethod
    def match_query(self, data: Mapping[str, Any]) -> MatchSignal:
        """Detect this version from a Query dict."""

    @abstractmethod
    def match_async_query(self, data: Mapping[str, Any]) -> MatchSignal:
        """Detect this version from an AsyncQuery dict."""

    @abstractmethod
    def match_response(self, data: Mapping[str, Any]) -> MatchSignal:
        """Detect this version from a Response dict."""

    @abstractmethod
    def match_async_query_response(self, data: Mapping[str, Any]) -> MatchSignal:
        """Detect this version from an AsyncQueryResponse dict."""

    @abstractmethod
    def match_async_query_status_response(self, data: Mapping[str, Any]) -> MatchSignal:
        """Detect this version from an AsyncQueryStatusResponse dict."""

    @abstractmethod
    def match_meta_knowledge_graph(self, data: Mapping[str, Any]) -> MatchSignal:
        """Detect this version from a MetaKnowledgeGraph dict."""


def registered_detectors() -> list[VersionDetector]:
    """Get presently registered detectors."""
    return _DETECTORS
