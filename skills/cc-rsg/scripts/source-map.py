#!/usr/bin/env python3
"""Compatibility entrypoint for the cc-rsg source-map v2 extractor.

Phase 2 continues to invoke ``source-map.py``, while this module delegates to
``source_map_v2`` for role-typed JavaScript/TypeScript units and schema 0.2.0.
"""

from __future__ import annotations

import sys
from pathlib import Path


def build_source_map(
    target_path: Path,
    exclude_globs: list[str],
) -> dict:
    """Return the v2 source map payload for callers of the v1 module API."""
    from source_map_v2 import build_source_map as build_v2_source_map

    return build_v2_source_map(target_path, exclude_globs).to_dict()


def main(argv: list[str] | None = None) -> int:
    """Run the v2 extractor through the legacy Phase 2 entrypoint."""
    from source_map_v2.__main__ import main as v2_main

    forwarded = list(sys.argv[1:] if argv is None else argv)
    if not any(arg == "--output" or arg.startswith("--output=") for arg in forwarded):
        forwarded.extend(["--output", ".cc-rsg/source-map.json"])
    return v2_main(forwarded)


if __name__ == "__main__":
    sys.exit(main())
