"""tree-sitter helpers for JavaScript and TypeScript.

tree-sitter is an OPTIONAL dependency (design risk #1): if it (or a grammar) is
not installed, ``have(language)`` returns False and the language extractor does
not register, so the pipeline falls back to file-level units + a loud warning.
"""

from __future__ import annotations

from functools import lru_cache

try:
    import tree_sitter as _ts
    _HAVE_CORE = True
except ImportError:
    _HAVE_CORE = False


@lru_cache(maxsize=None)
def _parser(language: str):
    if not _HAVE_CORE:
        return None
    try:
        import tree_sitter_typescript as grammar

        if language == "typescript":
            lang = _ts.Language(grammar.language_typescript())
        elif language == "tsx":
            lang = _ts.Language(grammar.language_tsx())
        else:
            return None
        return _ts.Parser(lang)
    except Exception:
        return None


def have(language: str) -> bool:
    return _parser(language) is not None


def parse(language: str, source: str):
    p = _parser(language)
    if p is None:
        raise RuntimeError(f"tree-sitter parser for {language!r} unavailable")
    return p.parse(source.encode("utf-8", "replace")), source.encode("utf-8", "replace")


def text(node, src_bytes: bytes) -> str:
    return src_bytes[node.start_byte:node.end_byte].decode("utf-8", "replace")


def field(node, name: str):
    return node.child_by_field_name(name)


def line_range(node) -> tuple[int, int]:
    return (node.start_point[0] + 1, node.end_point[0] + 1)


def _first_string(node, src_bytes: bytes) -> str | None:
    if node.type == "string":
        for child in node.named_children:
            if child.type == "string_fragment":
                return text(child, src_bytes)
        return text(node, src_bytes).strip("\"'`@")
    for child in node.named_children:
        literal = _first_string(child, src_bytes)
        if literal is not None:
            return literal
    return None


def first_string_arg(call_node, src_bytes: bytes) -> str | None:
    """Find the first string in the call arguments."""
    args = field(call_node, "arguments")
    return _first_string(args, src_bytes) if args is not None else None
