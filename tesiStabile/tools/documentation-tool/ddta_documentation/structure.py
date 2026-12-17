"""Local document structure checks over the shared index (DV-S01–09)."""
from __future__ import annotations

from collections import Counter
from typing import Mapping

from .document_models import DocumentRecord
from .index_models import DocumentIndex
from .schema_models import (
    DocumentSchemaSnapshot, DocumentTypeSchema, MetadataField,
)
from .structure_content import _CONTENT_RULES, _content_checks
from .structure_models import (
    StructureCheckResult, StructureFinding, StructureValidationResult,
    _document_evidence, _evidence, _finding,
)

_METADATA = "DV-S02"
_FIELDS = "DV-S03"
_IDENTITY = "DV-S04"
_LOCAL_RULES = (_METADATA, _FIELDS, _IDENTITY, *_CONTENT_RULES)


def _metadata_check(
    schema: DocumentSchemaSnapshot, record: DocumentRecord,
) -> StructureCheckResult:
    """Check fence cardinality, eligibility, position and acquisition."""
    blocks = record.metadata_blocks
    origins = (schema.common.origin,)
    issues: list[StructureFinding] = []
    if not blocks:
        issues.append(_finding(
            _METADATA, "METADATA-MISSING", "Document metadata is missing.",
            (_document_evidence(record),), origins,
        ))
    elif len(blocks) > 1:
        issues.append(_finding(
            _METADATA, "METADATA-DUPLICATE",
            "Exactly one document metadata fence is allowed.",
            tuple(_evidence(record, block.fence.span) for block in blocks),
            origins,
        ))

    for i, block in enumerate(blocks):
        fence = block.fence
        anchor = (_evidence(record, fence.span),)
        if not fence.top_level:
            issues.append(_finding(
                _METADATA, "METADATA-NESTED",
                "Document metadata must be a top-level fence.",
                anchor, origins,
            ))
        if not fence.closed:
            issues.append(_finding(
                _METADATA, "METADATA-UNCLOSED",
                "Document metadata fence is not closed.", anchor, origins,
            ))
        if (i == 0 and fence.top_level
                and record.document.source[:fence.span.start].strip()):
            issues.append(_finding(
                _METADATA, "METADATA-POSITION",
                "Document metadata must precede document content.",
                anchor, origins,
            ))
        if block.problem is not None:
            issues.append(_finding(
                _METADATA, "METADATA-INVALID",
                f"Metadata acquisition failed: {block.problem.message}",
                anchor, origins,
            ))
    return StructureCheckResult(_METADATA, tuple(issues))


def _reference_valid(schema: DocumentSchemaSnapshot, value: str) -> bool:
    """Check reference syntax, not target existence or parent category."""
    return schema.category_for_id(value) is not None


def _field_violations(
    schema: DocumentSchemaSnapshot, name: str, spec: MetadataField,
    value: object,
) -> tuple[tuple[str, str], ...]:
    """Evaluate the supported field vocabulary without category branches.

    Return code suffix and description for each observed violation.
    A wrong type suppresses checks requiring the correct type.
    """
    if spec.type in ("string", "documentReference"):
        if not isinstance(value, str):
            return (("METADATA-TYPE", f"{name!r} must be a string."),)
        if (spec.allowed_values is not None
                and value not in spec.allowed_values):
            return (("METADATA-VALUE",
                     f"{name!r} is outside its declared value domain."),)
        if name == "title" and not value.strip():
            return (("METADATA-VALUE", "Document title must not be blank."),)
        if spec.type == "documentReference" and not _reference_valid(
            schema, value,
        ):
            return (("REFERENCE-FORMAT",
                     f"{name!r} is not a document identifier."),)
        return ()
    if spec.type != "documentReferenceList":
        raise ValueError(f"Unsupported metadata field type: {spec.type!r}")
    if not isinstance(value, tuple):
        return (("METADATA-TYPE", f"{name!r} must be a reference list."),)
    issues: list[tuple[str, str]] = []
    for i, item in enumerate(value):
        if not isinstance(item, str):
            issues.append(("METADATA-TYPE",
                           f"{name}[{i}] must be a string."))
        elif not _reference_valid(schema, item):
            issues.append(("REFERENCE-FORMAT",
                           f"{name}[{i}] is not a document identifier."))
    if spec.unique_items:
        counts = Counter(item for item in value if isinstance(item, str))
        for item, count in counts.items():
            if count > 1:
                issues.append(("REFERENCE-DUPLICATE",
                               f"{name!r} repeats reference {item!r}."))
    return tuple(issues)


def _fields_check(
    schema: DocumentSchemaSnapshot, record: DocumentRecord,
) -> StructureCheckResult:
    """Check effective metadata, falling back only to the common contract.

    Filename and directory observations cannot select a category. With an
    unresolved ID, common violations remain observable but category-specific
    applicability is incomplete.
    """
    metadata = record.metadata
    if metadata is None:
        return StructureCheckResult(
            _FIELDS, incomplete_reason="No single usable metadata mapping.",
        )
    contract = record.declared_type
    fields: Mapping[str, MetadataField] = (
        contract.metadata if contract is not None else schema.common.metadata
    )
    additional = (contract.additional_metadata if contract is not None
                  else schema.common.additional_metadata)
    origins = ((schema.common.origin, contract.origin) if contract is not None
               else (schema.common.origin,))
    anchor = (_evidence(record, record.metadata_blocks[0].fence.span),)
    issues: list[StructureFinding] = []
    for name, spec in fields.items():
        if name not in metadata:
            if spec.required:
                issues.append(_finding(
                    _FIELDS, "METADATA-FIELD-MISSING",
                    f"Required metadata field {name!r} is missing.",
                    anchor, origins, field=name,
                ))
            continue
        for code, message in _field_violations(
            schema, name, spec, metadata[name],
        ):
            issues.append(_finding(
                _FIELDS, code, message, anchor, origins, field=name,
            ))

    if not additional:
        for name in sorted(set(metadata) - set(fields)):
            code = ("METADATA-FORBIDDEN" if name in schema.common.metadata
                    else "METADATA-UNKNOWN")
            issues.append(_finding(
                _FIELDS, code, f"Metadata field {name!r} is not allowed.",
                anchor, origins, field=name,
            ))
    reason = ("Category-specific metadata rules cannot be determined."
              if contract is None else None)
    return StructureCheckResult(_FIELDS, tuple(issues), reason)


def _identity_check(
    schema: DocumentSchemaSnapshot, record: DocumentRecord,
) -> StructureCheckResult:
    """Check the written identifier and exact declared layout."""
    identifier = record.identifier
    if identifier is None:
        return StructureCheckResult(
            _IDENTITY, incomplete_reason="No usable string identifier.",
        )
    contract = record.declared_type
    anchor = (_evidence(record, record.metadata_blocks[0].fence.span),)
    if contract is None:
        origins = tuple(item.origin for item in schema.categories.values())
        return StructureCheckResult(_IDENTITY, (_finding(
            _IDENTITY, "ID-FORMAT",
            f"Identifier {identifier!r} matches no declared category.",
            anchor, origins, field="id",
        ),), "Category-specific layout cannot be determined.")

    identity = contract.identity
    origins = (contract.origin,)
    parts = record.project_path.split("/")
    filename = identity.filename.format(id=identifier)
    issues: list[StructureFinding] = []
    if parts[-1] != filename:
        issues.append(_finding(
            _IDENTITY, "FILENAME",
            f"Expected filename {filename!r}, found {parts[-1]!r}.",
            anchor, origins, field="identity.filename",
        ))
    if parts[:-1] != [identity.directory]:
        issues.append(_finding(
            _IDENTITY, "DIRECTORY",
            f"Expected direct placement in {identity.directory!r}.",
            anchor, origins, field="identity.directory",
        ))
    return StructureCheckResult(_IDENTITY, tuple(issues))


def _project_document_checks(
    schema: DocumentSchemaSnapshot, record: DocumentRecord,
) -> tuple[StructureCheckResult, ...]:
    """Apply the local fixed-name contract, not ordinary metadata rules."""
    contract = schema.project_document
    origins = (contract.origin,)
    metadata_findings = ()
    if not contract.metadata_allowed and record.metadata_blocks:
        metadata_findings = (_finding(
            _METADATA, "METADATA-FORBIDDEN",
            "The project framing document does not allow DDTA metadata.",
            tuple(_evidence(record, block.fence.span)
                  for block in record.metadata_blocks),
            origins,
        ),)
    placement_findings = ()
    if record.project_path != contract.filename:
        placement_findings = (_finding(
            _IDENTITY, "PROJECT-DOCUMENT-PLACEMENT",
            f"Expected project-root path {contract.filename!r}.",
            (_evidence(record, None),), origins,
        ),)
    return (
        StructureCheckResult(_METADATA, metadata_findings),
        StructureCheckResult(_IDENTITY, placement_findings),
    )


def validate_document_structure(
    index: DocumentIndex, project_path: str,
) -> StructureValidationResult:
    """Validate the applicable local structure of one indexed candidate.

    Args:
        index: Existing immutable index and its own normative snapshot.
        project_path: Exact logical path of an indexed candidate or failure.

    Returns:
        Unclassified observations and logical check outcomes. This
        profile covers local document structure, not project-wide checks.
        An unreadable supplied source returns incomplete outcomes.

    Raises:
        ValueError: Path is not a candidate or recorded source failure.
        DocumentSchemaError: A reference matches ambiguous normative rules.

    Notes:
        No I/O, reparsing, ID repair, global or relational validation.
        Project framing uses its fixed-name contract even when misplaced.

    References:
        DV-S01–04, DV-S06–09, DV-S11–14.
    """
    record = index.by_path.get(project_path)
    if record is None:
        failure = next((item for item in index.source_failures
                        if item.project_path == project_path), None)
        if failure is None:
            raise ValueError(
                f"No indexed document candidate: {project_path!r}",
            )
        checks = tuple(StructureCheckResult(
            rule, incomplete_reason=failure.message,
        ) for rule in _LOCAL_RULES)
        return StructureValidationResult(project_path, checks, failure)

    schema = index.schema
    if record.project_document_name:
        checks = _project_document_checks(schema, record)
    else:
        checks = (
            _metadata_check(schema, record),
            _fields_check(schema, record),
            _identity_check(schema, record),
        )
    return StructureValidationResult(
        project_path, checks + _content_checks(schema, record),
    )
