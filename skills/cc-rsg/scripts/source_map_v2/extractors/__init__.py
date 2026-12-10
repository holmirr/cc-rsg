"""cc-rsg source-map v2 — JavaScript and TypeScript extractor registry.

When the optional parser is unavailable, the pipeline emits coarse
file-level units and a warning.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Callable

from ..model import SourceUnit


class Extractor(ABC):
    """Base class for a per-language source-unit extractor.

    Subclasses declare ``language`` and emit role-typed ``SourceUnit`` objects.
    They must only emit kinds that are registered in ``taxonomy`` so role typing
    stays centralised.
    """

    language: str = ""

    def prescan(self, sources: dict[str, str]) -> dict:
        """Optional whole-language pass before per-file extraction.

        ``sources`` maps path -> text for every file of this language. Return a
        ``context`` dict handed to each ``extract`` call. Default: no context.
        """
        return {}

    @abstractmethod
    def extract(
        self,
        path: str,
        source: str,
        id_factory: Callable[[], str],
        framework: str | None = None,
        context: dict | None = None,
    ) -> list[SourceUnit]:
        ...


_REGISTRY: dict[str, Extractor] = {}


def register(extractor: Extractor) -> Extractor:
    """Register an extractor instance under its declared language."""
    if not extractor.language:
        raise ValueError(f"{extractor!r} has no language set")
    _REGISTRY[extractor.language] = extractor
    return extractor


def get_extractor(language: str) -> Extractor | None:
    return _REGISTRY.get(language)


def supported_languages() -> list[str]:
    return sorted(_REGISTRY.keys())


# Importing registers the bundled extractor when its optional parser is available.
from . import typescript_ext
