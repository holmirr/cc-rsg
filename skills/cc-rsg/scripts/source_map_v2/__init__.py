"""cc-rsg source-map v2 (role-typed, framework-aware, tree-sitter based).

Status: M0 — constitution (taxonomy) + schema 0.2.0 + three-layer skeleton.
Language extractors are added in later milestones (M2 TypeScript, M3 Python, ...).

Public surface:
    from source_map_v2 import build_source_map, SCHEMA_VERSION
"""

from __future__ import annotations

import os

from bootstrap_dependencies import ensure_source_map_dependencies

DEPENDENCY_WARNINGS: list[str] = []
_auto_install = os.environ.get("CC_RSG_AUTO_INSTALL", "1") != "0"
_bootstrap_warning = ensure_source_map_dependencies(enabled=_auto_install)
if _bootstrap_warning:
    DEPENDENCY_WARNINGS.append(_bootstrap_warning)

from .model import SCHEMA_VERSION, SourceMap, SourceUnit
from .pipeline import build_source_map

__all__ = ["build_source_map", "SourceMap", "SourceUnit", "SCHEMA_VERSION"]
