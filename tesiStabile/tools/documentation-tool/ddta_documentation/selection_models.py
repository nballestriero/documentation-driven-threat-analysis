"""Immutable document selection evidence (DL-01–07)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from .document_models import DocumentRecord
from .navigation_models import (
    DocumentNavigation, NavigationResult, NavigationVisit,
)

SelectionExclusion = Literal[
    "category-mismatch", "category-unresolved", "project-document-excluded",
]


@dataclass(frozen=True, slots=True)
class SelectionContribution:
    """One exact visit and its position in the selection's input walks."""

    walk_index: int
    visit: NavigationVisit


@dataclass(frozen=True, slots=True)
class DocumentSelectionItem:
    """One original candidate, its inclusion evidence, and filter outcome."""

    record: DocumentRecord
    explicit: bool
    contributions: tuple[SelectionContribution, ...]
    exclusion: SelectionExclusion | None

    @property
    def included(self) -> bool:
        """Whether the candidate passed the requested presentation filters."""
        return self.exclusion is None


@dataclass(frozen=True, slots=True)
class DocumentSelection:
    """Read-only union of explicit paths and bounded navigation results.

    Items are ordered by exact logical path. Rejected candidates remain
    visible, and the original walks and acquisition scope are retained.
    This is not a validation result or a claim of model completeness.
    """

    navigation: DocumentNavigation
    paths: tuple[str, ...]
    walks: tuple[NavigationResult, ...]
    categories: tuple[str, ...] | None
    include_project_document: bool
    items: tuple[DocumentSelectionItem, ...]

    @property
    def included(self) -> tuple[DocumentSelectionItem, ...]:
        """Return candidates retained by the requested filters."""
        return tuple(item for item in self.items if item.included)

    @property
    def excluded(self) -> tuple[DocumentSelectionItem, ...]:
        """Return original candidates and reasons for their exclusion."""
        return tuple(item for item in self.items if not item.included)

    @property
    def documents(self) -> tuple[DocumentRecord, ...]:
        """Return original selected records for downstream consumers."""
        return tuple(item.record for item in self.included)
