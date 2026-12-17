"""Acquire project document observations without validation (DI-01–06)."""
from __future__ import annotations

from datetime import date
from pathlib import Path
from types import MappingProxyType

from yaml import YAMLError

from ddta_markdown import FencedBlock, MarkdownDocument, parse_file
from ddta_yaml import load_yaml

from .document_models import DocumentRecord, MetadataBlock, MetadataProblem
from .schema_models import DocumentSchemaSnapshot, DocumentTypeSchema

_METADATA_INFO = "yaml ddta-document"


def _freeze(value: object) -> object:
    """Detach safe YAML values from mutable parser-owned containers.

    Preserve unexpected safe scalar types for structural validation.
    Nested mappings, sequences and sets remain distinguishable.
    """
    if isinstance(value, dict):
        return MappingProxyType({
            key: _freeze(item) for key, item in value.items()
        })
    if isinstance(value, (list, tuple)):
        return tuple(_freeze(item) for item in value)
    if isinstance(value, set):
        return frozenset(_freeze(item) for item in value)
    if value is None or isinstance(
        value, (str, bool, int, float, bytes, date),
    ):
        return value
    raise TypeError(f"Unsupported YAML value type: {type(value).__name__}")


def _observe_metadata(fence: FencedBlock) -> MetadataBlock:
    """Acquire one eligible fence; preserve errors without inventing fields."""
    if not fence.closed or not fence.top_level:
        return MetadataBlock(fence)
    try:
        value = load_yaml(fence.content, key_policy="string", eager=True)
    # SafeLoader can raise native construction errors for malformed
    # explicitly tagged scalars (e.g. empty !!int or invalid !!bool).
    # Keep these editing-time failures as source evidence as well.
    except (
        YAMLError, ValueError, RecursionError, OverflowError,
        LookupError, AttributeError, TypeError,
    ) as exc:
        return MetadataBlock(fence, problem=MetadataProblem("yaml", str(exc)))
    if not isinstance(value, dict):
        return MetadataBlock(fence, problem=MetadataProblem(
            "root-type", "Document metadata must be a YAML mapping.",
        ))
    try:
        frozen = _freeze(value)
    except (TypeError, RecursionError) as exc:
        return MetadataBlock(fence, problem=MetadataProblem(
            "unsupported-value", str(exc),
        ))
    assert isinstance(frozen, MappingProxyType)
    return MetadataBlock(fence, values=frozen)


def _path_parts(project_path: str) -> tuple[str, ...]:
    """Require a project-relative logical path without silent normalization."""
    if not isinstance(project_path, str):
        raise TypeError("Project path must be a string")
    parts = tuple(project_path.split("/"))
    if ("\\" in project_path or ":" in project_path or "\x00" in project_path
            or any(part in ("", ".", "..") for part in parts)):
        raise ValueError("Expected relative project path with slash separators")
    return parts


def _declared_type(
    schema: DocumentSchemaSnapshot, blocks: tuple[MetadataBlock, ...],
) -> DocumentTypeSchema | None:
    """Resolve the single unambiguous written identity, if available."""
    if len(blocks) != 1 or blocks[0].values is None:
        return None
    written = blocks[0].values.get("id")
    if not isinstance(written, str):
        return None
    return schema.category_for_id(written)


def acquire_document(
    schema: DocumentSchemaSnapshot, document: MarkdownDocument, *,
    project_path: str,
) -> DocumentRecord:
    """Observe one caller-selected Markdown revision without another parse.

    Args:
        schema: Current normative schema snapshot.
        document: Already acquired Markdown source revision.
        project_path: Logical project-relative path with slash separators.

    Returns:
        Immutable observations even for incomplete or nonconforming text.

    Raises:
        ValueError: Invalid logical path.
        DocumentSchemaError: An identifier matches ambiguous normative rules.

    Notes:
        Filename and first directory component provide independent evidence.
        Case-folded comparison is used only for the directory and special
        filename observations; exact spelling remains in project_path.
        No path is discovered, read or modified by this function.
    """
    parts = _path_parts(project_path)
    filename = parts[-1]
    blocks = tuple(
        _observe_metadata(fence)
        for fence in document.find_fenced_blocks(info=_METADATA_INFO)
    )
    filename_type = (
        schema.category_for_id(filename[:-3])
        if filename.lower().endswith(".md") else None
    )
    directory_type = next((
        contract for contract in schema.categories.values()
        if len(parts) > 1
        and contract.identity.directory.casefold() == parts[0].casefold()
    ), None)
    return DocumentRecord(
        project_path=project_path,
        document=document,
        metadata_blocks=blocks,
        declared_type=_declared_type(schema, blocks),
        filename_type=filename_type,
        directory_type=directory_type,
        project_document_name=(
            filename.casefold() == schema.project_document.filename.casefold()
        ),
    )


def acquire_document_file(
    schema: DocumentSchemaSnapshot, path: str | Path, *, project_path: str,
) -> DocumentRecord:
    """Read one UTF-8 file via the shared service and acquire observations.

    Args:
        schema: Current normative schema snapshot.
        path: Physical path to read.
        project_path: Caller-supplied logical path within the project.

    Returns:
        The same representation as acquire_document for that revision.

    Raises:
        OSError: Source could not be read.
        UnicodeDecodeError: Source is not valid UTF-8.
        ValueError: Invalid logical path or ambiguous normative rules.
    """
    _path_parts(project_path)
    return acquire_document(
        schema, parse_file(path), project_path=project_path,
    )
