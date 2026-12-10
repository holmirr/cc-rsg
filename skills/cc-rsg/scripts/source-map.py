#!/usr/bin/env python3
"""
cc-rsg source-map.py

Scans the target codebase, extracts "source units", and produces
`.cc-rsg/source-map.json`.

Extracts JavaScript/TypeScript exports and file-level units for related
views, styles, and project configuration using regular expressions.

Usage:
    python3 source-map.py \\
        --target ./src \\
        --output .cc-rsg/source-map.json \\
        --exclude-globs '**/test/**,**/vendor/**,**/node_modules/**'

Output schema (source-map.json):
    {
      "schema_version": "0.1.0",
      "target_root": "<input target>",
      "generated_at": "<ISO 8601>",
      "stats": {
        "files_scanned": N,
        "files_excluded": K,
        "units_total": M,
        "by_kind": {"js_export": ..., "config_file": ...}
      },
      "units": [
        {
          "id": "SRC-0001",
          "path": "<relative to repo root>",
          "line_range": [start, end],   // 1-indexed inclusive
          "kind": "js_export",
          "name": "Issue",
          "signature": "export class Issue {",
          "fingerprint": "sha1:..."
        },
        ...
      ]
    }
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import re
import sys
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable


# ----------------------------------------------------------------------------
# Source-unit definition
# ----------------------------------------------------------------------------

@dataclass
class SourceUnit:
    id: str
    path: str
    line_range: tuple[int, int]
    kind: str
    name: str
    signature: str
    fingerprint: str


# ----------------------------------------------------------------------------
# Per-language extraction rules
# ----------------------------------------------------------------------------

JS_EXPORT_RE = re.compile(
    r"^\s*export\s+(?:default\s+)?(?:async\s+|abstract\s+|declare\s+)?"
    r"(?:(?:function\s*\*?|class|const\s+enum|const|let|var|interface|type|enum)\s+)?"
    r"([A-Za-z_$][\w$]*)"
)
COMMONJS_EXPORT_RE = re.compile(
    r"^\s*(?:(?:module\.)?exports\.([A-Za-z_$][\w$]*)|module\.exports)\s*=(?!=)"
)


def fingerprint(text: str) -> str:
    return "sha1:" + hashlib.sha1(text.encode("utf-8", errors="replace")).hexdigest()[:16]


def extract_js_units(rel_path: str, source: str, id_factory) -> Iterable[SourceUnit]:
    for i, line in enumerate(source.splitlines()):
        export = JS_EXPORT_RE.match(line) or COMMONJS_EXPORT_RE.match(line)
        if export:
            yield SourceUnit(
                id=id_factory(),
                path=rel_path,
                line_range=(i + 1, i + 1),
                kind="js_export",
                name=export.group(1) or "module.exports",
                signature=line.strip(),
                fingerprint=fingerprint(line),
            )


def extract_file_unit(rel_path: str, source: str, kind: str, id_factory) -> SourceUnit:
    """File-granularity coarse unit (used for views, styles, and configuration)."""
    lines = source.splitlines()
    name = Path(rel_path).name
    return SourceUnit(
        id=id_factory(),
        path=rel_path,
        line_range=(1, max(len(lines), 1)),
        kind=kind,
        name=name,
        signature=lines[0].strip() if lines else name,
        fingerprint=fingerprint(source),
    )


# ----------------------------------------------------------------------------
# File classification and dispatch
# ----------------------------------------------------------------------------

def classify_file(rel_path: str) -> str | None:
    """Return the extraction kind for a JS/TS source file or related project file."""
    path = Path(rel_path.lower())
    if path.suffix in {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".mts", ".cts"}:
        return "js_export"
    if path.suffix in {".html", ".vue", ".svelte"}:
        return "view_file"
    if (path.suffix in {".yml", ".yaml", ".toml", ".ini", ".conf", ".cfg"}
            or path.name == "package.json"
            or path.match("tsconfig*.json")):
        return "config_file"
    if path.suffix in {".css", ".scss", ".sass", ".less"}:
        return "style_file"
    return None


def matches_any(rel_path: str, globs: list[str]) -> bool:
    return any(fnmatch.fnmatch(rel_path, g) for g in globs)


def iter_target_files(target: Path, exclude_globs: list[str]) -> Iterable[Path]:
    for p in target.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(target.parent)
        rel_str = str(rel)
        if matches_any(rel_str, exclude_globs):
            continue
        yield p


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------

DEFAULT_EXCLUDES = [
    "**/.git/**",
    "**/node_modules/**",
    "**/tmp/**",
    "**/log/**",
    "**/coverage/**",
    "**/public/assets/**",
    "**/.next/**",
    "**/.cc-rsg/**",
    "**/dist/**",
    "**/build/**",
]


def build_source_map(
    target_path: Path,
    exclude_globs: list[str],
) -> dict:
    units: list[SourceUnit] = []
    files_scanned = 0
    files_excluded = 0
    next_id = [0]

    def id_factory() -> str:
        next_id[0] += 1
        return f"SRC-{next_id[0]:04d}"

    base = target_path.parent

    for file_path in iter_target_files(target_path, exclude_globs):
        rel_path = str(file_path.relative_to(base))
        kind = classify_file(rel_path)
        if kind is None:
            files_excluded += 1
            continue
        files_scanned += 1
        try:
            source = file_path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            try:
                source = file_path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue

        if kind == "js_export":
            units.extend(extract_js_units(rel_path, source, id_factory))
        else:
            units.append(extract_file_unit(rel_path, source, kind, id_factory))

    # Statistics
    by_kind: dict[str, int] = {}
    for u in units:
        by_kind[u.kind] = by_kind.get(u.kind, 0) + 1

    return {
        "schema_version": "0.1.0",
        "target_root": target_path.name,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "stats": {
            "files_scanned": files_scanned,
            "files_excluded": files_excluded,
            "units_total": len(units),
            "by_kind": by_kind,
        },
        "units": [
            {
                "id": u.id,
                "path": u.path,
                "line_range": list(u.line_range),
                "kind": u.kind,
                "name": u.name,
                "signature": u.signature[:240],  # truncate overly long lines
                "fingerprint": u.fingerprint,
            }
            for u in units
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="cc-rsg source map extractor")
    parser.add_argument("--target", required=True, help="Target codebase root (directory)")
    parser.add_argument(
        "--output",
        default=".cc-rsg/source-map.json",
        help="Output path for source-map.json",
    )
    parser.add_argument(
        "--exclude-globs",
        default=",".join(DEFAULT_EXCLUDES),
        help="Comma-separated glob patterns to exclude",
    )
    args = parser.parse_args(argv)

    target_path = Path(args.target).resolve()
    if not target_path.is_dir():
        print(f"ERROR: target not a directory: {target_path}", file=sys.stderr)
        return 2

    exclude_globs = [g.strip() for g in args.exclude_globs.split(",") if g.strip()]
    out = build_source_map(target_path, exclude_globs)

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(out, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    stats = out["stats"]
    print(
        f"source-map.py: {stats['units_total']} units extracted from "
        f"{stats['files_scanned']} files (excluded: {stats['files_excluded']}). "
        f"Written to {output_path}"
    )
    print(f"  by kind: {stats['by_kind']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
