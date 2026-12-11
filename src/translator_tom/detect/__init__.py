"""TRAPI version detection for TRAPI communication-level dicts.

Covers:
- Query / AsyncQuery
- Response / AsyncQueryResponse / AsyncQueryStatusResponse
- MetaKnowledgeGraph
"""

from translator_tom.detect.detect import detect_version as detect_version
from translator_tom.detect.types import CommunicationObject as CommunicationObject
from translator_tom.detect.types import Confidence as Confidence
from translator_tom.detect.types import DetectionResult as DetectionResult
from translator_tom.detect.types import VersionDetector as VersionDetector

__all__ = [
    "CommunicationObject",
    "Confidence",
    "DetectionResult",
    "VersionDetector",
    "detect_version",
]
