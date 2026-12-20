"""Explicit, immutable visualization knowledge (VIS-API01/02)."""
from __future__ import annotations

from dataclasses import dataclass, field

from ddta_vocabulary.api import Registry

from .graphic_catalog import Catalog
from .revisions import revision


@dataclass(frozen=True)
class VisualizationKnowledge:
    """Reuse an acquired vocabulary and graphic catalog across requests.

    The projection capability scope is not the semantic visibility filter.
    Inactive vocabulary is still available knowledge. The revision is derived
    once from all available explicit declarations and compiled graphic rules.
    """

    registry: Registry
    catalog: Catalog
    projection_modules: tuple[str, ...]
    revision: str = field(init=False)

    def __post_init__(self) -> None:
        """Hash semantic knowledge without file paths or active UI state."""
        modules = tuple(sorted(set(self.projection_modules)))
        object.__setattr__(self, "projection_modules", modules)
        sources = self.registry.report()["sources"]
        vocabulary = sorted(
            ({"module": item["module"], "triples": item["triples"]}
             for item in sources), key=lambda item: item["module"],
        )
        object.__setattr__(self, "revision", revision({
            "vocabulary": vocabulary,
            "catalog": self.catalog.revision,
            "projectionModules": modules,
            "projectionContract": "ddta-projection-v2",
        }))
