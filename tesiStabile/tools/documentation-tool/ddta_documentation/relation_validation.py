"""Aggregate independent relational rules over one immutable document index."""
from __future__ import annotations

from collections.abc import Iterable

from .index_models import DocumentIndex, IdentifierOccurrence
from .relation_cycles import find_hierarchy_cycles
from .relation_models import (
    HierarchyCycle, ProjectRelationsResult, ReferenceConstraintCheck,
    ReferenceResolution, ReferenceScope, RelationEvidence,
    RelationEvidenceRole, RelationFinding,
)
from .relations import check_reference_constraints, resolve_document_references
from .schema_models import SchemaOrigin


def _reference_evidence(reference: ReferenceResolution) -> RelationEvidence:
    """Locate a written occurrence at its original metadata fence."""
    relation = reference.relation
    source = relation.source
    return RelationEvidence(
        "reference", source.project_path, source.document.source_id,
        relation.block.fence.span, source.identifier, relation.kind,
        relation.block_index, relation.item_index, relation.target_id,
        relation.effective,
    )


def _identity_evidence(
    occurrence: IdentifierOccurrence, role: RelationEvidenceRole,
) -> RelationEvidence:
    """Retain the actual observed target declaration, even if excluded."""
    record = occurrence.record
    return RelationEvidence(
        role, record.project_path, record.document.source_id,
        occurrence.block.fence.span, occurrence.identifier, "id",
        occurrence.block_index, effective=occurrence.effective,
    )


def _origins(
    index: DocumentIndex, references: Iterable[ReferenceResolution],
) -> tuple[SchemaOrigin, ...]:
    """Collect relevant contract declarations once, in evidence order."""
    origins: list[SchemaOrigin] = []
    for reference in references:
        source_type = reference.relation.source.declared_type
        if source_type is not None:
            origins.extend((source_type.common_origin, source_type.origin))
        if reference.target is not None:
            for occurrence in reference.target.occurrences:
                if occurrence.document_type is not None:
                    origins.append(occurrence.document_type.origin)
        if reference.excluded_targets:
            origins.append(index.schema.project_document.origin)
    # SchemaOrigin and SourceSpan are immutable value objects.
    return tuple(dict.fromkeys(origins))


def _reference_finding(
    index: DocumentIndex, reference: ReferenceResolution, rule: str,
    suffix: str, message: str,
) -> RelationFinding:
    """Construct a violation with source and all observed target evidence."""
    evidence = [_reference_evidence(reference)]
    if reference.target is not None:
        evidence.extend(_identity_evidence(occurrence, "target")
                        for occurrence in reference.target.occurrences)
    evidence.extend(_identity_evidence(occurrence, "excluded-target")
                    for occurrence in reference.excluded_targets)
    return RelationFinding(
        f"DDTA-DOC-{suffix}", rule, message, reference.relation.kind,
        (reference,), tuple(evidence), _origins(index, (reference,)),
    )


def _reference_findings(
    index: DocumentIndex, check: ReferenceConstraintCheck,
) -> Iterable[RelationFinding]:
    """Recognize only adverse outcomes established by the earlier passes."""
    reference = check.reference
    relation = reference.relation
    target_id = relation.target_id
    if reference.status == "missing":
        yield _reference_finding(
            index, reference, "DV-R03", "REFERENCE-MISSING",
            f"No ordinary document declares the referenced ID {target_id!r} "
            "in the complete usable scope.",
        )
    elif reference.status == "ambiguous":
        yield _reference_finding(
            index, reference, "DV-R03", "REFERENCE-AMBIGUOUS",
            f"Multiple ordinary declarations match reference {target_id!r}.",
        )
    elif reference.status == "non-effective":
        yield _reference_finding(
            index, reference, "DV-R03", "REFERENCE-NON-EFFECTIVE",
            f"Reference {target_id!r} has an observed identity but no single "
            "usable target metadata declaration.",
        )

    if check.parent_category == "nonconform":
        # The constraint pass establishes both source and target contracts.
        source_type = relation.source.declared_type
        target = reference.target.document if reference.target else None
        assert source_type is not None and target is not None
        assert target.declared_type is not None
        allowed = ", ".join(source_type.parent.categories)
        yield _reference_finding(
            index, reference, "DV-R04", "PARENT-CATEGORY",
            f"Parent {target_id!r} has category "
            f"{target.declared_type.category!r}; allowed categories for "
            f"{source_type.category!r}: {allowed}.",
        )
    if check.self_reference == "nonconform":
        yield _reference_finding(
            index, reference, "DV-R05", "SELF-REFERENCE",
            f"{relation.kind} references its own declared ID {target_id!r}.",
        )


def _cycle_finding(
    index: DocumentIndex, cycle: HierarchyCycle,
) -> RelationFinding:
    """Report one cycle with each participating written parent occurrence."""
    paths = cycle.project_paths
    description = " -> ".join((*paths, paths[0]))
    # Each resolved target is already the next member's source fence.
    # Preserve other declarations excluded by the reference resolver.
    evidence = tuple(_reference_evidence(ref) for ref in cycle.references)
    evidence += tuple(
        _identity_evidence(occurrence, "excluded-target")
        for ref in cycle.references for occurrence in ref.excluded_targets
    )
    return RelationFinding(
        "DDTA-DOC-PARENT-CYCLE", "DV-R06",
        f"Observed parent cycle: {description}.", "parent",
        cycle.references,
        evidence, _origins(index, cycle.references),
    )


def validate_project_relations(
    index: DocumentIndex, *, scope: ReferenceScope,
) -> ProjectRelationsResult:
    """Resolve, check and aggregate applicable explicit project relations.

    Args:
        index: Existing immutable Document Index and normative snapshot.
        scope: Explicit declaration of complete or partial project coverage.

    Returns:
        Resolution observations, per-reference constraints, canonical
        cycles and confirmed unclassified findings. Scope completeness
        remains independent of adverse logical outcomes.

    Raises:
        ValueError: Unsupported scope declaration.
        DocumentSchemaError: A reference matches competing schema patterns.

    Notes:
        No file acquisition, structure validation or policy loading. A
        missing, ambiguous or non-effective target is a distinct adverse
        resolution outcome, not a second fabricated category violation.
        An observed cycle is retained even if another check is incomplete.
        Findings follow reference order (resolution, category, self), then
        cycle order. Nothing is inferred from RDF or transitive relations.

    References:
        DV-R01–11.
    """
    resolution = resolve_document_references(index, scope=scope)
    constraints = check_reference_constraints(resolution)
    cycles = find_hierarchy_cycles(resolution)
    findings = tuple(finding for check in constraints
                     for finding in _reference_findings(index, check))
    findings += tuple(_cycle_finding(index, cycle) for cycle in cycles)
    return ProjectRelationsResult(resolution, constraints, cycles, findings)
