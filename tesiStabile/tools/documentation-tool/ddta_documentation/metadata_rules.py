"""Shared metadata constraints for validation and document construction."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Mapping

from .schema_models import DocumentSchemaSnapshot, MetadataField


@dataclass(frozen=True, slots=True)
class MetadataViolation:
    """One metadata constraint failure without source or severity policy."""

    field: str
    code: str
    message: str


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


def metadata_violations(
    schema: DocumentSchemaSnapshot, fields: Mapping[str, MetadataField],
    metadata: Mapping[str, object], *, additional_metadata: bool,
) -> tuple[MetadataViolation, ...]:
    """Evaluate the same declared metadata rules for all consumers.

    Args:
        schema: Current normative snapshot, including reference ID patterns.
        fields: Effective category fields, or common fields for unresolved ID.
        metadata: Acquired or prepared mapping (reference lists are tuples).
        additional_metadata: Effective policy for undeclared fields.

    Returns:
        Ordered, unclassified constraint failures, without source coordinates.

    References:
        DV-S03, DG-08.
    """
    issues: list[MetadataViolation] = []
    for name, spec in fields.items():
        if name not in metadata:
            if spec.required:
                issues.append(MetadataViolation(
                    name, "METADATA-FIELD-MISSING",
                    f"Required metadata field {name!r} is missing.",
                ))
            continue
        issues.extend(
            MetadataViolation(name, code, message)
            for code, message in _field_violations(
                schema, name, spec, metadata[name],
            )
        )
    if not additional_metadata:
        for name in sorted(set(metadata) - set(fields)):
            code = ("METADATA-FORBIDDEN" if name in schema.common.metadata
                    else "METADATA-UNKNOWN")
            issues.append(MetadataViolation(
                name, code, f"Metadata field {name!r} is not allowed.",
            ))
    return tuple(issues)
