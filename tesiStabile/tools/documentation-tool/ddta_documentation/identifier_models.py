"""Immutable assisted identifier proposals (DG-01–07)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .document_models import DocumentRecord
from .index_models import DocumentIndex, DocumentRelation, IdentifierOccurrence
from .schema_models import GeneratedIdentity, IdentityGenerationGroup

SuggestionScope = Literal["complete", "partial"]
SuggestionStatus = Literal[
    "suggested", "manual-only", "incomplete", "outside-domain", "exhausted",
]
OccupancyKind = Literal["metadata", "filename"]


@dataclass(frozen=True, slots=True)
class IdentifierOccupancy:
    """Observed use or conservative filename/identity alias of a sequence.

    A missing number means a valid observed key cannot be mapped to the
    declared construction domain. Filename evidence never proves that the
    corresponding identifier was declared in metadata.
    """

    project_path: str
    identifier: str
    sequence_key: str
    number: int | None
    kind: OccupancyKind
    occurrence: IdentifierOccurrence | None = None
    case_alias: bool = False


@dataclass(frozen=True, slots=True)
class IdentifierProposal:
    """One alternative for a proposed ordinal, not an allocated identity."""

    identity: GeneratedIdentity
    project_path: str
    incoming_references: tuple[DocumentRelation, ...]

    @property
    def identifier(self) -> str:
        """Return the proposed written identifier."""
        return self.identity.identifier

    @property
    def variant(self) -> str | None:
        """Return the declared construction alternative, if any."""
        return self.identity.variant


@dataclass(frozen=True, slots=True)
class IdentifierSuggestion:
    """Result tied to one immutable index and caller-asserted source scope.

    All proposals are alternatives of the same group. None is created or
    reserved by this result. The stored index retains acquisition failures.
    """

    index: DocumentIndex
    category: str
    variant: str | None
    scope: SuggestionScope
    status: SuggestionStatus
    occupancy: tuple[IdentifierOccupancy, ...] = ()
    unreadable_metadata: tuple[DocumentRecord, ...] = ()
    group: IdentityGenerationGroup | None = None
    proposals: tuple[IdentifierProposal, ...] = ()

    @property
    def outside_domain(self) -> tuple[IdentifierOccupancy, ...]:
        """Return observed sequences whose ordinal is not interpretable."""
        return tuple(item for item in self.occupancy if item.number is None)

    @property
    def highest_observed(self) -> int | None:
        """Return the highest mapped ordinal, even in a blocked result."""
        return max(
            (item.number for item in self.occupancy
             if item.number is not None),
            default=None,
        )
