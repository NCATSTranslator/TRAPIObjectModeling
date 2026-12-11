"""Detect the TRAPI version of a raw dict used in communication.

See detect_version() for more information.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from translator_tom.detect.types import (
    CommunicationObject,
    DetectionResult,
    registered_detectors,
)

if TYPE_CHECKING:
    from translator_tom.detect.types import Confidence, VersionDetector

__all__ = ["detect_version"]


def _ensure_registered() -> None:
    """Import each version's detector so it self-registers.

    Imports are sys.modules-cached, so re-runs are cheap.
    """
    import translator_tom.v1_6._version  # noqa: PLC0415 | registration side effect
    import translator_tom.v2_0._version  # noqa: F401, PLC0415 | registration side effect


def detect_version(
    data: Mapping[str, Any], kind: CommunicationObject
) -> DetectionResult:
    """Detect the TRAPI version of a raw dict used in communication.

    Covers:
    - Query / AsyncQuery
    - Response / AsyncQueryResponse / AsyncQueryStatusResponse
    - MetaKnowledgeGraph

    Version defaults to schema_version, or is structurally inferred if not present.
    Confidence provides different levels:
    - exact: The version is uniquely identified
    - compatible: The given object is compatible with the version
    - unknown: The given object is not matchable to a version

    Versions are in `major.minor.x` format since bugfix version detection is infeasible

    Args:
        data: An un-parsed TRAPI communication object.
        kind: Which object `data` is (see "Covers").

    Returns:
        The highest exact/compatible version and every version's confidence. If no
        version matches, every version is reported as "unknown".

    Raises:
        ValueError: `schema_version` is present but TRAPI version is unsupported.
    """
    _ensure_registered()
    detectors = registered_detectors()

    raw = data.get("schema_version")
    parsed = _parse_schema_version(raw)
    if parsed is not None:
        for detector in detectors:
            if detector.major_minor == parsed:
                return _result([("exact", detector)])
        supported = ", ".join(sorted(detector.version for detector in detectors))
        raise ValueError(
            f"Unsupported TRAPI schema_version {raw!r}; supported: {supported}."
        )

    scored: list[tuple[Confidence, VersionDetector]] = []
    for detector in detectors:
        matched, confidence = detector.match(kind, data)
        if matched:
            scored.append((confidence, detector))

    if not scored:
        scored = [("unknown", detector) for detector in detectors]

    return _result(scored)


def _result(scored: list[tuple[Confidence, VersionDetector]]) -> DetectionResult:
    """Build a DetectionResult, versions ordered highest-first."""
    ordered = sorted(scored, key=lambda item: item[1].major_minor, reverse=True)

    return DetectionResult(
        highest_exact=_first_version(ordered, "exact"),
        highest_compatible=_first_version(ordered, "compatible"),
        versions={detector.version: confidence for confidence, detector in ordered},
    )


def _first_version(
    ordered: list[tuple[Confidence, VersionDetector]], confidence: Confidence
) -> str | None:
    """The first version at `confidence` in verison-descending list, or None."""
    return next(
        (detector.version for conf, detector in ordered if conf == confidence), None
    )


def _parse_schema_version(raw: Any) -> tuple[int, int] | None:
    """Parse a `schema_version` string to (major, minor), or None if not two integers."""
    if not isinstance(raw, str):
        return None

    major, _, rest = raw.partition(".")
    minor = rest.partition(".")[0]
    if not (major.isdigit() and minor.isdigit()):
        return None
    return (int(major), int(minor))
