"""Resolve and check references in distinct passes (DV-R01–05)."""
from __future__ import annotations

from dataclasses import replace

from .index_models import DocumentIndex, DocumentRelation
from .relation_models import (
    ReferenceConstraintCheck, ReferenceResolution, ReferenceResolutionResult,
    ReferenceScope, RelationConstraintStatus,
)


def _resolve_reference(
    index: DocumentIndex, relation: DocumentRelation, *,
    coverage_complete: bool,
) -> ReferenceResolution:
    """Evaluate one observation without validating other relationship rules."""
    record = relation.source
    if record.project_document_name:
        return ReferenceResolution(
            relation, "not-applicable",
            reason="Project framing has no ordinary document relations.",
        )

    if not relation.effective or record.declared_type is None:
        return ReferenceResolution(
            relation, "not-evaluable",
            reason="Source has no single usable declared category.",
        )

    if relation.kind not in record.declared_type.metadata:
        return ReferenceResolution(
            relation, "not-applicable",
            reason="The source contract does not admit this reference field.",
        )

    if index.schema.category_for_id(relation.target_id) is None:
        return ReferenceResolution(
            relation, "not-applicable",
            reason="Reference format is a local structure constraint.",
        )

    observed = index.resolve_identifier(relation.target_id)
    excluded = tuple(
        occurrence for occurrence in observed.occurrences
        if occurrence.record.project_document_name
    )
    # Reuse the index's resolution semantics without treating illegal
    # metadata in a special-name file as an ordinary document identity.
    target = replace(observed, occurrences=tuple(
        occurrence for occurrence in observed.occurrences
        if not occurrence.record.project_document_name
    )) if excluded else observed

    status = target.status
    if status == "not-observed":
        if coverage_complete:
            return ReferenceResolution(
                relation, "missing", target, excluded,
                "No ordinary target observed in the complete usable scope.",
            )
        return ReferenceResolution(
            relation, "not-evaluable", target, excluded,
            "Incomplete coverage cannot demonstrate target absence.",
        )

    if status == "ambiguous":
        return ReferenceResolution(
            relation, status, target, excluded,
            "Competing ordinary identity declarations were observed.",
        )

    if status == "non-effective":
        return ReferenceResolution(
            relation, status, target, excluded,
            "The observed identity has no single usable metadata mapping.",
        )

    return ReferenceResolution(relation, "resolved", target, excluded)


def resolve_document_references(
    index: DocumentIndex, *, scope: ReferenceScope,
) -> ReferenceResolutionResult:
    """Evaluate the resolution of written document references.

    Args:
        index: Existing immutable index and normative snapshot.
        scope: Explicit declaration of complete or partial project coverage.

    Returns:
        All observed reference occurrences in deterministic index order,
        evidence of target resolution, and scope/acquisition limitations.

    Raises:
        ValueError: Unsupported scope declaration.
        DocumentSchemaError: A written identifier matches multiple normative
            category patterns.

    Notes:
        No file acquisition, graph traversal or structure validation is
        invoked. Invalid reference formats and forbidden fields remain
        structural concerns; their observed occurrences are not discarded.
        A resolved reference in a partial scope names an observed target
        only. Existence, ambiguity and absence are distinguished from
        compatibility or validity of the relation itself.

    References:
        DV-R01–03, DV-R07–10.
    """
    if scope not in ("complete", "partial"):
        raise ValueError(f"Unknown project scope: {scope!r}")

    unresolved = tuple(
        record.project_path for record in index.documents
        if not record.project_document_name and record.declared_type is None
    )
    coverage_complete = (
        scope == "complete" and not index.source_failures and not unresolved
    )
    # Each result retains its exact written relation, including repetitions.
    references = tuple(
        _resolve_reference(index, relation, coverage_complete=coverage_complete)
        for relation in index.relations
    )
    return ReferenceResolutionResult(
        scope, references, index.source_failures, unresolved,
    )


def _check_parent_category(
    reference: ReferenceResolution,
) -> RelationConstraintStatus:
    """Apply the effective source contract only to an observed parent."""
    if (reference.relation.kind != "parent"
            or reference.status == "not-applicable"):
        return "not-applicable"
    if reference.status != "resolved" or reference.target is None:
        return "not-evaluable"

    source_type = reference.relation.source.declared_type
    target = reference.target.document
    if source_type is None or target is None or target.declared_type is None:
        return "not-evaluable"
    return (
        "conform" if target.declared_type.category
        in source_type.parent.categories else "nonconform"
    )


def _check_self_reference(
    reference: ReferenceResolution,
) -> RelationConstraintStatus:
    """Compare exact written IDs, without selecting a competing target."""
    if reference.status == "not-applicable":
        return "not-applicable"
    # The resolution pass reaches target lookup only after establishing
    # a usable source category, permitted role and valid written target.
    # A missing or ambiguous target must not hide an exact self-reference.
    if reference.target is None:
        return "not-evaluable"
    return (
        "nonconform" if reference.relation.source.identifier
        == reference.relation.target_id else "conform"
    )


def check_reference_constraints(
    resolution: ReferenceResolutionResult,
) -> tuple[ReferenceConstraintCheck, ...]:
    """Evaluate target compatibility and self-reference independently.

    Args:
        resolution: Existing result of resolve_document_references.

    Returns:
        One immutable check per observed reference, in resolution order.
        Parent-category compatibility requires a resolved ordinary target.
        Dependency targets have no additional category restriction in v1.
        Self-reference compares exact written IDs for applicable references
        with a usable source identity, even when target resolution fails.

    Notes:
        Both rules are evaluated independently. A resolved self-parent may
        violate both. Repeated occurrences and incomplete scope are not
        removed. No parsing, resolution, classification or graph traversal
        is performed; retain the supplied resolution for its scope evidence.

    References:
        DV-R01–02, DV-R04–05, DV-R07–10.
    """
    return tuple(
        ReferenceConstraintCheck(
            reference, _check_parent_category(reference),
            _check_self_reference(reference),
        )
        for reference in resolution.references
    )
