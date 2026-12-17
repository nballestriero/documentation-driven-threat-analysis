"""Immutable relational validation evidence and outcomes (DV-R01–11)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from ddta_markdown import SourceSpan

from .index_models import (
    DocumentRelation, DocumentSourceFailure, IdentifierOccurrence,
    IdentifierResolution,
)
from .schema_models import SchemaOrigin

ReferenceScope = Literal["complete", "partial"]
ReferenceStatus = Literal[
    "resolved", "missing", "ambiguous", "non-effective",
    "not-evaluable", "not-applicable",
]


@dataclass(frozen=True, slots=True)
class ReferenceResolution:
    """One written reference and its evidence in the supplied source set.

    The original relation retains the source record, fence and list index.
    Target resolution reuses the index model, restricted to ordinary
    documents. Excluded project-framing declarations remain observable.
    A resolved target is not a judgment of relationship conformance.
    """

    relation: DocumentRelation
    status: ReferenceStatus
    target: IdentifierResolution | None = None
    excluded_targets: tuple[IdentifierOccurrence, ...] = ()
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class ReferenceResolutionResult:
    """Bounded reference observations, not full relation validation.

    Coverage depends on the caller's explicit scope, source acquisition
    failures and unresolved identities of ordinary candidates. No source
    is located or read by this model. References retain index order.
    """

    scope: ReferenceScope
    references: tuple[ReferenceResolution, ...]
    source_failures: tuple[DocumentSourceFailure, ...]
    unresolved_identity_paths: tuple[str, ...]

    @property
    def coverage_complete(self) -> bool:
        """Whether the supplied scope supports global identity conclusions."""
        return (
            self.scope == "complete"
            and not self.source_failures
            and not self.unresolved_identity_paths
        )

    @property
    def complete(self) -> bool:
        """Whether the applicable observed references can all be evaluated.

        This does not certify local structural validity, target category
        compatibility, self-reference or absence of hierarchical cycles.
        A confirmed ambiguity or absence is an evaluable adverse outcome.
        """
        return self.coverage_complete and all(
            item.status not in ("not-evaluable", "non-effective")
            for item in self.references
        )


RelationConstraintStatus = Literal[
    "conform", "nonconform", "not-evaluable", "not-applicable",
]


@dataclass(frozen=True, slots=True)
class ReferenceConstraintCheck:
    """Independent DV-R04 and DV-R05 outcomes for one written reference.

    The reference carries the original occurrence and all resolution
    evidence. The effective source contract supplies the permitted parent
    categories and their normative origin; a resolved target supplies its
    own declaration and normative origin. No severity is assigned here.

    A conform outcome concerns only the respective constraint and the
    observed evidence; it does not certify resolution or project validity.
    """

    reference: ReferenceResolution
    parent_category: RelationConstraintStatus
    self_reference: RelationConstraintStatus


RelationValidationStatus = Literal["conform", "nonconform", "not-evaluable"]
RelationEvidenceRole = Literal["reference", "target", "excluded-target"]


@dataclass(frozen=True, slots=True)
class HierarchyCycle:
    """One observed multi-document parent cycle, in directed edge order.

    Each reference is an existing resolved parent occurrence; its target
    is the next source (including the last edge back to the first).
    Rotation begins at the lexicographically smallest logical path.
    Direct self references are handled separately by DV-R05.
    """

    references: tuple[ReferenceResolution, ...]

    @property
    def project_paths(self) -> tuple[str, ...]:
        """Return the ordered member paths, without a repeated endpoint."""
        return tuple(ref.relation.source.project_path
                     for ref in self.references)


@dataclass(frozen=True, slots=True)
class RelationEvidence:
    """Original fence location and the role of one observed declaration.

    The list index, if present, is logical and not a precise YAML offset.
    The entire fence is the available original coordinate interval.
    An identifier may be absent from an unusable source and is never
    synthesized from the physical path.
    """

    role: RelationEvidenceRole
    project_path: str
    source_id: str | None
    span: SourceSpan
    identifier: str | None
    field: str
    block_index: int
    item_index: int | None = None
    target_id: str | None = None
    effective: bool = True


@dataclass(frozen=True, slots=True)
class RelationFinding:
    """Confirmed relational rule violation, without policy or severity.

    Every finding retains the originating reference(s), original fence
    evidence and normative declaration origins. A cycle has one reference
    per member; it does not duplicate a direct self-reference finding.
    """

    code: str
    rule_id: str
    message: str
    field: str
    references: tuple[ReferenceResolution, ...]
    evidence: tuple[RelationEvidence, ...]
    normative_origins: tuple[SchemaOrigin, ...]


@dataclass(frozen=True, slots=True)
class ProjectRelationsResult:
    """Project-level relational judgment over explicitly supplied evidence.

    Confirmed violations remain available under incomplete coverage.
    Completeness is relative to applicable relational controls, not local
    document structure, RDF semantics or overall project quality.
    """

    resolution: ReferenceResolutionResult
    constraints: tuple[ReferenceConstraintCheck, ...]
    cycles: tuple[HierarchyCycle, ...]
    findings: tuple[RelationFinding, ...]
    profile: str = "project-relations"

    @property
    def scope(self) -> ReferenceScope:
        """Return the caller's original coverage declaration."""
        return self.resolution.scope

    @property
    def coverage_complete(self) -> bool:
        """Return whether global identity coverage is sufficient."""
        return self.resolution.coverage_complete

    @property
    def source_failures(self) -> tuple[DocumentSourceFailure, ...]:
        """Return original acquisition failures, not fabricated diagnostics."""
        return self.resolution.source_failures

    @property
    def cycle_complete(self) -> bool:
        """Whether the applicable observed parent graph is fully resolved.

        A missing, ambiguous or non-effective parent cannot certify a
        cycle-free hierarchy; other confirmed cycles remain observable.
        Structurally inadmissible occurrences are outside this check.
        """
        return self.coverage_complete and all(
            item.status in ("resolved", "not-applicable")
            for item in self.resolution.references
            if item.relation.kind == "parent"
        )

    @property
    def complete(self) -> bool:
        """Whether all applicable relational controls could be evaluated."""
        return (
            self.resolution.complete and self.cycle_complete
            and all(check.parent_category != "not-evaluable"
                    and check.self_reference != "not-evaluable"
                    for check in self.constraints)
        )

    @property
    def status(self) -> RelationValidationStatus:
        """Prioritize demonstrated violations over incomplete evaluation."""
        if self.findings:
            return "nonconform"
        return "conform" if self.complete else "not-evaluable"
