"""Detect the TRAPI version of a JSON file for a given communication object.

Installed as the ``tom-detect-version`` command (also runnable via
``python -m translator_tom.scripts.detect_version``)::

    tom-detect-version Response response.json
    tom-detect-version Query query.json --json

``kind`` is which transmission-level object the file holds (e.g. Response, Query,
MetaKnowledgeGraph). The highest exact/compatible version and every version's confidence
are printed; ``--json`` emits the detection result as a JSON object instead.

Detection reads the raw dict (no model construction) and trusts ``schema_version`` when
present, otherwise infers the version structurally.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import TYPE_CHECKING, get_args

import msgspec

from translator_tom import CommunicationObject, detect_version
from translator_tom.scripts._common import load_json_or_report

if TYPE_CHECKING:
    from collections.abc import Sequence


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tom-detect-version",
        description="Detect the TRAPI version of a JSON communication object.",
    )
    parser.add_argument(
        "kind",
        choices=get_args(CommunicationObject),
        help="which transmission-level object the file holds, e.g. Response",
    )
    parser.add_argument("file", help="path to a JSON file")
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit the detection result as JSON instead of readable text",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Detect the TRAPI version of the file named on the command line."""
    args = _build_parser().parse_args(argv)

    data, code = load_json_or_report(Path(args.file))
    if data is None:
        return code
    if not isinstance(data, dict):
        print(f"✗ {args.file} is not a JSON object", file=sys.stderr)
        return 1

    # schema_version may name a version TOM does not support
    try:
        result = detect_version(data, args.kind)
    except ValueError as exc:
        print(f"✗ {exc}", file=sys.stderr)
        return 1

    if args.json:
        sys.stdout.buffer.write(msgspec.json.encode(result) + b"\n")
        return 0

    print(f"✓ Detected version for {args.file} as {args.kind}:")
    print(f"  highest exact:      {result['highest_exact'] or '—'}")
    print(f"  highest compatible: {result['highest_compatible'] or '—'}")
    for version, confidence in result["versions"].items():
        print(f"    {version}: {confidence}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
