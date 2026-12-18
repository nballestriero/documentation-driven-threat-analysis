"""Immutable observations of effective document nature (NT-01–07)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Mapping

from .document_models import DocumentRecord
from .navigation_models import DocumentNavigation
from .relation_models import ReferenceConstraintCheck

NatureStatus = Literal["resolved", "unresolved", "not-applicable"]
NatureUnresolvedReason = Literal[
    "identity-unresolved", "parent-not-observed", "parent-unusable",
    "parent-nature-unresolved", "inheritance-cycle",
]


@dataclass(frozen=True, slots=True)
class NatureResolution:
    """One exact record and its nature evidence, not a validity result.

    Only inheritance consults parent checks. inherited_from names the
    admissible immediate target, even if its nature is unresolved.
    """

    record: DocumentRecord
    status: NatureStatus
    nature: str | None = None
    reason: NatureUnresolvedReason | None = None
    parent_checks: tuple[ReferenceConstraintCheck, ...] = ()
    inherited_from: DocumentRecord | None = None


@dataclass(frozen=True, slots=True)
class DocumentNatureSnapshot:
    """Nature observations for one navigation revision, keyed by exact path."""

    navigation: DocumentNavigation
    resolutions: tuple[NatureResolution, ...]
    by_path: Mapping[str, NatureResolution]

    def trace(self, project_path: str) -> tuple[NatureResolution, ...]:
        """Follow retained inheritance evidence without resolving again.

        Args:
            project_path: Exact observed logical source path.

        Returns:
            Original results, beginning with the requested document and
            ending at a local or blocked observation, or before repetition.

        Raises:
            ValueError: Path is not present in this snapshot.

        References:
            NT-05, NT-06.
        """
        if project_path not in self.by_path:
            raise ValueError(f"Unknown document path: {project_path!r}")
        result: list[NatureResolution] = []
        seen: set[str] = set()
        current = self.by_path[project_path]
        while current.record.project_path not in seen:
            result.append(current)
            seen.add(current.record.project_path)
            if current.inherited_from is None:
                break
            current = self.by_path[current.inherited_from.project_path]
        return tuple(result)
