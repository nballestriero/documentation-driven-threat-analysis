"""Immutable navigation views over shared document evidence (DN-01–07)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Mapping

from .document_models import DocumentRecord
from .index_models import DocumentIndex
from .relation_models import (
    ReferenceConstraintCheck, ReferenceResolutionResult,
)

NavigationDirection = Literal[
    "ancestors", "descendants", "dependencies", "dependents",
]


@dataclass(frozen=True, slots=True)
class DocumentNavigation:
    """One bounded, read-only adjacency view of the existing index.

    Outgoing checks include every written reference. Incoming checks are
    attached to physical paths only when their targets resolve. A check
    may describe an inadmissible edge; adjacency is not conformance.
    """

    index: DocumentIndex
    resolution: ReferenceResolutionResult
    checks: tuple[ReferenceConstraintCheck, ...]
    outgoing: Mapping[str, tuple[ReferenceConstraintCheck, ...]]
    incoming: Mapping[str, tuple[ReferenceConstraintCheck, ...]]


@dataclass(frozen=True, slots=True)
class NavigationVisit:
    """Original document and minimum number of hops from any seed."""

    record: DocumentRecord
    depth: int


@dataclass(frozen=True, slots=True)
class NavigationResult:
    """A bounded walk, not a certificate of project or branch completeness.

    The checks retain each original written occurrence examined during
    expansion. Traversed edges include back/cross edges whose endpoint was
    already visited. Blocked edges are not used to reach another document.
    """

    navigation: DocumentNavigation
    seeds: tuple[str, ...]
    direction: NavigationDirection
    max_depth: int | None
    visits: tuple[NavigationVisit, ...]
    traversed: tuple[ReferenceConstraintCheck, ...]
    blocked: tuple[ReferenceConstraintCheck, ...]

    @property
    def documents(self) -> tuple[DocumentRecord, ...]:
        """Return the original selected records in breadth-first order."""
        return tuple(visit.record for visit in self.visits)

    @property
    def boundary(self) -> tuple[NavigationVisit, ...]:
        """Return visits at the depth limit, not expanded by this walk.

        These records may or may not have further applicable edges. An
        unlimited walk has no depth boundary.
        """
        return tuple(
            visit for visit in self.visits if visit.depth == self.max_depth
        )
