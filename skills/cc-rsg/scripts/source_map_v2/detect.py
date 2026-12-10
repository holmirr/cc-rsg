"""cc-rsg source-map v2 — layer 1: framework detection.

Sniffs project manifests and directory conventions to decide which framework a
JavaScript/TypeScript project is using so extraction can account for its conventions.

Detection is best-effort and never raises: a repo with no recognised manifest
simply yields no framework hints. Each hint records the *evidence* that
triggered it, so the detection result is auditable.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

# language -> file extensions (single source of truth for language classification)
LANG_BY_EXT: dict[str, str] = {
    ".js": "javascript", ".jsx": "javascript", ".mjs": "javascript", ".cjs": "javascript",
    ".ts": "typescript", ".tsx": "typescript", ".mts": "typescript", ".cts": "typescript",
}


def language_for_path(path: str) -> str | None:
    return LANG_BY_EXT.get(Path(path).suffix.lower())


# Files that mark a project root (where manifests / framework signals live).
ROOT_MARKERS = ("package.json", ".git")


def find_project_root(target: Path, max_up: int = 8) -> Path:
    """Walk up from ``target`` to the nearest dir holding a root marker.

    Framework detection must look at the project root (where the manifests are),
    including when ``--target`` points to a source directory inside a package.
    """
    target = target.resolve()
    cur = target if target.is_dir() else target.parent
    for _ in range(max_up + 1):
        if any((cur / m).exists() for m in ROOT_MARKERS):
            return cur
        if cur.parent == cur:
            break
        cur = cur.parent
    return target if target.is_dir() else target.parent


def _read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _hint(lang: str, framework: str, confidence: str, evidence: str) -> dict[str, Any]:
    return {"lang": lang, "framework": framework, "confidence": confidence, "evidence": evidence}


def detect_frameworks(root: Path) -> list[dict[str, Any]]:
    """Return a list of framework hints for the project rooted at ``root``."""
    hints: list[dict[str, Any]] = []

    # --- JavaScript / TypeScript: package.json dependencies ---
    pkg = root / "package.json"
    if pkg.exists():
        try:
            data = json.loads(_read(pkg) or "{}")
            deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
        except json.JSONDecodeError:
            deps = {}
        for dep, fw in (("next", "nextjs"), ("@nestjs/core", "nestjs"),
                        ("express", "express"), ("fastify", "fastify"),
                        ("hono", "hono"), ("react", "react"),
                        ("vue", "vue"), ("expo", "expo")):
            if dep in deps:
                lang = "typescript" if (root / "tsconfig.json").exists() else "javascript"
                hints.append(_hint(lang, fw, "high", f"{dep} in package.json dependencies"))

    return hints


def framework_for_language(hints: list[dict[str, Any]], language: str) -> str | None:
    """Pick the highest-confidence framework hint for a language (or None)."""
    candidates = [h for h in hints if h["lang"] == language]
    # JavaScript and TypeScript may share a package and its framework dependencies.
    if not candidates and language in ("javascript", "typescript"):
        candidates = [h for h in hints if h["lang"] in ("javascript", "typescript")]
    if not candidates:
        return None
    order = {"high": 0, "medium": 1, "low": 2}
    candidates.sort(key=lambda h: order.get(h["confidence"], 9))
    return candidates[0]["framework"]
