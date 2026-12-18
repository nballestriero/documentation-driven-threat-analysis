"""Shared projections of native documentary reference candidates."""
from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ddta_documentation import DocumentIndex, DocumentTypeSchema


def reference_candidates(
    index: DocumentIndex, contract: DocumentTypeSchema,
    field_name: str, identifier: str | None,
) -> list[dict]:
    """Offer observed targets matching the declared field restrictions.

    Candidates are conservative, not a proof of relationship validity.
    Resolution ambiguity, a special project document and self references
    are excluded. Existing graph cycles and unresolved coverage remain
    the concern of the independent Relations Validator.
    """
    field = contract.metadata[field_name]
    result = []
    for target in sorted(index.by_identifier):
        if target == identifier:
            continue
        resolution = index.resolve_identifier(target)
        record = resolution.document
        if (record is None or record.project_document_name
                or record.declared_type is None):
            continue
        if field.allowed_values is not None and target not in field.allowed_values:
            continue
        if (field_name == "parent"
                and record.declared_type.category not in contract.parent.categories):
            continue
        title = record.metadata.get("title") if record.metadata else None
        result.append({
            "identifier": target, "category": record.declared_type.category,
            "projectPath": record.project_path,
            "title": title if isinstance(title, str) else None,
        })
    return result
