"""Immutable presentation roles and their source evidence (DP-01–08)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .document_models import DocumentRecord
from .nature_models import DocumentNatureSnapshot, NatureResolution
from .navigation_models import NavigationResult, NavigationVisit
from .schema_models import PerspectiveSchema
from .selection_models import DocumentSelection, DocumentSelectionItem

PerspectiveRole = Literal[
    "primary", "context", "unresolved", "project-document",
]
PerspectiveExclusion = Literal[
    "base-excluded", "nature-mismatch", "nature-unresolved",
]


@dataclass(frozen=True, slots=True)
class ContextContribution:
    """One ancestor visit, with its single-primary request and evidence."""

    walk: NavigationResult
    visit: NavigationVisit

    @property
    def primary(self) -> DocumentRecord:
        """Return the original primary record that requested this context."""
        return self.walk.visits[0].record


@dataclass(frozen=True, slots=True)
class PerspectiveItem:
    """One physical record, its nature, base selection and presentation result.

    A context contribution does not change the source's nature. The base
    item is absent for records reached only through context expansion.
    """

    nature_resolution: NatureResolution
    base_item: DocumentSelectionItem | None
    role: PerspectiveRole | None
    exclusion: PerspectiveExclusion | None
    context_contributions: tuple[ContextContribution, ...]

    @property
    def record(self) -> DocumentRecord:
        """Return the exact acquired record of this observation."""
        return self.nature_resolution.record

    @property
    def included(self) -> bool:
        """Whether the presentation assigns a role to this document."""
        return self.role is not None


@dataclass(frozen=True, slots=True)
class DocumentPerspective:
    """One declared presentation over a selection and nature snapshot.

    Items include rejected base candidates and newly reached context,
    ordered by logical path. Context walks retain all original evidence,
    including blocked edges. This is not a project validation result.
    """

    selection: DocumentSelection
    natures: DocumentNatureSnapshot
    name: str
    policy: PerspectiveSchema
    items: tuple[PerspectiveItem, ...]
    context_walks: tuple[NavigationResult, ...]

    @property
    def included(self) -> tuple[PerspectiveItem, ...]:
        """Return all items having an assigned presentation role."""
        return tuple(item for item in self.items if item.included)

    @property
    def excluded(self) -> tuple[PerspectiveItem, ...]:
        """Return base candidates that were not retained."""
        return tuple(item for item in self.items if not item.included)

    @property
    def primary(self) -> tuple[PerspectiveItem, ...]:
        """Return only primary items."""
        return tuple(item for item in self.items if item.role == "primary")

    @property
    def contextual(self) -> tuple[PerspectiveItem, ...]:
        """Return only contextual items, regardless of their actual nature."""
        return tuple(item for item in self.items if item.role == "context")

    @property
    def unresolved(self) -> tuple[PerspectiveItem, ...]:
        """Return retained unresolved candidates that have no context role."""
        return tuple(item for item in self.items if item.role == "unresolved")

    @property
    def project_documents(self) -> tuple[PerspectiveItem, ...]:
        """Return explicitly selected special project documents."""
        return tuple(item for item in self.items
                     if item.role == "project-document")

    @property
    def documents(self) -> tuple[DocumentRecord, ...]:
        """Return all included original records for downstream consumers."""
        return tuple(item.record for item in self.included)
