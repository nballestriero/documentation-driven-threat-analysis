"""Global structure checks over the shared occurrence index (DV-S05/10)."""
from __future__ import annotations

from .index_models import DocumentIndex, IdentifierOccurrence
from .structure import validate_document_structure
from .structure_models import (
    ProjectStructureResult, StructureCheckResult, StructureEvidence,
    StructureFinding, StructureScope, _evidence, _finding,
)

_UNIQUENESS = "DV-S05"
_FRAMING = "DV-S10"


def _ordinary_occurrences(
    occurrences: tuple[IdentifierOccurrence, ...],
) -> tuple[IdentifierOccurrence, ...]:
    """Select observed valid IDs of ordinary documents, including disputes."""
    return tuple(
        occurrence for occurrence in occurrences
        if occurrence.document_type is not None
        and not occurrence.record.project_document_name
    )


def _occurrence_evidence(
    occurrences: tuple[IdentifierOccurrence, ...],
) -> tuple[StructureEvidence, ...]:
    """Preserve every original fence involved in a cross-document conflict."""
    return tuple(
        _evidence(item.record, item.block.fence.span)
        for item in occurrences
    )


def _uniqueness_check(
    index: DocumentIndex, scope: StructureScope,
) -> StructureCheckResult:
    """Compare stored identity and sequence groups without parsing IDs."""
    issues: list[StructureFinding] = []
    for identifier, group in index.by_identifier.items():
        occurrences = _ordinary_occurrences(group)
        paths = {item.record.project_path for item in occurrences}
        if len(paths) < 2:
            continue
        origins = tuple(dict.fromkeys(
            item.document_type.origin for item in occurrences
            if item.document_type is not None
        ))
        issues.append(_finding(
            _UNIQUENESS, "ID-DUPLICATE",
            f"Identifier {identifier!r} is declared in multiple documents.",
            _occurrence_evidence(occurrences), origins, field="id",
        ))

    for (category, key), group in index.by_sequence.items():
        occurrences = _ordinary_occurrences(group)
        # Repetition of the same ID is already reported above. A genuine
        # sequence conflict requires different IDs in different documents.
        # With both cardinalities >1, at least one such pair exists.
        if (len({item.identifier for item in occurrences}) < 2
                or len({item.record.project_path
                        for item in occurrences}) < 2):
            continue
        issues.append(_finding(
            _UNIQUENESS, "SEQUENCE-DUPLICATE",
            f"Category {category!r} repeats progression key {key!r} "
            "across different document identifiers.",
            _occurrence_evidence(occurrences),
            (index.schema.categories[category].origin,),
            field="identity.sequenceKeyPattern",
        ))

    reasons = []
    if scope == "partial":
        reasons.append("Only a partial project scope was supplied.")
    if index.source_failures:
        reasons.append("Some project sources could not be acquired.")
    if any(record.declared_type is None for record in index.documents
           if not record.project_document_name):
        reasons.append("Some ordinary candidates have unresolved identities.")
    return StructureCheckResult(
        _UNIQUENESS, tuple(issues), " ".join(reasons) or None,
    )


def _framing_check(
    index: DocumentIndex, scope: StructureScope,
) -> StructureCheckResult:
    """Evaluate special-name cardinality, without repeating local checks."""
    contract = index.schema.project_document
    candidates = index.find_documents(project_document_name=True)
    root_present = any(record.project_path == contract.filename
                       for record in candidates)
    # A failed source at the expected exact path is not proof of absence.
    root_failed = any(failure.project_path == contract.filename
                      for failure in index.source_failures)
    named_failures = any(
        failure.project_path.rsplit("/", 1)[-1].casefold()
        == contract.filename.casefold()
        for failure in index.source_failures
    )
    issues: list[StructureFinding] = []
    origins = (contract.origin,)
    if (contract.min_count and not root_present
            and scope == "complete" and not root_failed):
        evidence = (StructureEvidence(contract.filename, None, None),)
        evidence += tuple(_evidence(record, None) for record in candidates)
        issues.append(_finding(
            _FRAMING, "PROJECT-DOCUMENT-MISSING",
            f"Required project-root document {contract.filename!r} "
            "was not observed at its declared path.",
            evidence, origins, field="identity.filename",
        ))
    if len(candidates) > contract.max_count:
        issues.append(_finding(
            _FRAMING, "PROJECT-DOCUMENT-DUPLICATE",
            f"Expected at most {contract.max_count} project framing "
            f"document(s); observed {len(candidates)}.",
            tuple(_evidence(record, None) for record in candidates),
            origins, field="cardinality.max",
        ))

    reasons = []
    if scope == "partial":
        reasons.append("Only a partial project scope was supplied.")
    if named_failures:
        reasons.append("Some special-name sources could not be acquired.")
    return StructureCheckResult(
        _FRAMING, tuple(issues), " ".join(reasons) or None,
    )


def validate_project_structure(
    index: DocumentIndex, *, scope: StructureScope,
) -> ProjectStructureResult:
    """Validate local and global structure on exactly the supplied scope.

    Args:
        index: Existing immutable index, including its normative snapshot.
        scope: Explicit caller assertion of complete or partial project
            coverage. Physical acquisition failures remain independent.

    Returns:
        Immutable local outcomes and two global checks, with source
        failures and confirmed violations retained independently.

    Raises:
        ValueError: Unsupported scope declaration.

    Notes:
        No filesystem discovery, re-acquisition, RDF processing, or target
        resolution. Even a complete structural result is not a judgment
        of relationship validity or design quality.

    References:
        DV-S01–14.
    """
    if scope not in ("complete", "partial"):
        raise ValueError(f"Unknown project scope: {scope!r}")
    documents = tuple(
        validate_document_structure(index, record.project_path)
        for record in index.documents
    )
    return ProjectStructureResult(
        scope=scope,
        documents=documents,
        checks=(_uniqueness_check(index, scope),
                _framing_check(index, scope)),
        source_failures=index.source_failures,
    )
