"""Build an immutable index over explicitly supplied project sources."""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from types import MappingProxyType
from typing import Iterable, Mapping, TypeVar

from ddta_markdown import MarkdownDocument, parse_file

from .document import _path_parts, acquire_document
from .document_models import DocumentRecord
from .index_models import (
    DocumentIndex, DocumentRelation, DocumentSourceFailure,
    IdentifierOccurrence,
)
from .schema_models import DocumentSchemaSnapshot

_K = TypeVar("_K")
_V = TypeVar("_V")


def _freeze_groups(
    groups: Mapping[_K, list[_V]],
) -> Mapping[_K, tuple[_V, ...]]:
    """Publish detached, immutable occurrence groups."""
    return MappingProxyType({
        key: tuple(values) for key, values in groups.items()
    })


def _unique_paths(paths: Iterable[str]) -> tuple[str, ...]:
    """Reject repeated logical paths; preserve exact spelling."""
    seen: set[str] = set()
    for path in paths:
        _path_parts(path)
        if path in seen:
            raise ValueError(f"Duplicate project source path: {path!r}")
        seen.add(path)
    return tuple(sorted(seen))


def _is_candidate(record: DocumentRecord) -> bool:
    """Recognize project-document evidence without requiring conformity."""
    return (
        record.project_document_name
        or record.filename_type is not None
        or record.directory_type is not None
        or bool(record.metadata_blocks)
    )


def _identifiers(
    schema: DocumentSchemaSnapshot, record: DocumentRecord,
) -> Iterable[IdentifierOccurrence]:
    """Yield every observable string identity, even in competing fences."""
    for position, block in enumerate(record.metadata_blocks):
        if block.values is None:
            continue
        identifier = block.values.get("id")
        if not isinstance(identifier, str):
            continue
        contract = schema.category_for_id(identifier)
        key = (contract.identity.sequence_key(identifier)
               if contract is not None else None)
        yield IdentifierOccurrence(record, position, identifier, contract, key)


def _relations(record: DocumentRecord) -> Iterable[DocumentRelation]:
    """Yield explicit string reference evidence in canonical role order."""
    for position, block in enumerate(record.metadata_blocks):
        if block.values is None:
            continue
        parent = block.values.get("parent")
        if isinstance(parent, str):
            yield DocumentRelation(record, position, "parent", parent)
        dependencies = block.values.get("dependsOn")
        if isinstance(dependencies, tuple):
            for item_index, target in enumerate(dependencies):
                if isinstance(target, str):
                    yield DocumentRelation(
                        record, position, "dependsOn", target, item_index,
                    )


def _build(
    schema: DocumentSchemaSnapshot,
    sources: Iterable[tuple[str, MarkdownDocument]],
    failures: tuple[DocumentSourceFailure, ...] = (),
) -> DocumentIndex:
    """Build all occurrence tables from one pass over the sorted sources."""
    documents: list[DocumentRecord] = []
    excluded: list[str] = []
    identifiers: dict[str, list[IdentifierOccurrence]] = defaultdict(list)
    sequences: dict[tuple[str, str], list[IdentifierOccurrence]] = defaultdict(
        list,
    )
    relations: list[DocumentRelation] = []
    outgoing: dict[str, list[DocumentRelation]] = defaultdict(list)
    incoming: dict[str, list[DocumentRelation]] = defaultdict(list)

    for path, source in sources:
        record = acquire_document(schema, source, project_path=path)
        if not _is_candidate(record):
            excluded.append(path)
            continue
        documents.append(record)
        for occurrence in _identifiers(schema, record):
            identifiers[occurrence.identifier].append(occurrence)
            if occurrence.document_type is not None:
                key = occurrence.sequence_key
                assert key is not None
                sequences[(occurrence.document_type.category, key)].append(
                    occurrence,
                )
        for relation in _relations(record):
            relations.append(relation)
            outgoing[path].append(relation)
            incoming[relation.target_id].append(relation)

    return DocumentIndex(
        schema=schema,
        documents=tuple(documents),
        by_path=MappingProxyType({
            record.project_path: record for record in documents
        }),
        by_identifier=_freeze_groups(identifiers),
        by_sequence=_freeze_groups(sequences),
        relations=tuple(relations),
        outgoing=_freeze_groups(outgoing),
        incoming=_freeze_groups(incoming),
        excluded_paths=tuple(excluded),
        source_failures=failures,
    )


def build_document_index(
    schema: DocumentSchemaSnapshot,
    sources: Iterable[tuple[str, MarkdownDocument]], *,
    source_failures: Iterable[DocumentSourceFailure] = (),
) -> DocumentIndex:
    """Index already acquired Markdown revisions without reading files.

    Args:
        schema: Current normative schema shared by all observations.
        sources: Explicit pairs of logical project-relative path and
            Markdown snapshot; each exact path must occur only once.
        source_failures: Evidence supplied by a caller that owns source
            acquisition (e.g. Workspace), disjoint from acquired paths.

    Returns:
        Immutable candidate observations, excluded paths and source failures.

    Raises:
        ValueError: Invalid or repeated logical path or failure kind.
        TypeError: Invalid source or source failure representation.
        DocumentSchemaError: Ambiguous normative rules or sequence keys.

    References:
        DI-01, DI-05–12, DI-15.
    """
    pairs = tuple(sources)
    failures = tuple(source_failures)
    for failure in failures:
        if not isinstance(failure, DocumentSourceFailure):
            raise TypeError("Each failure must be a DocumentSourceFailure")
        if failure.kind not in ("io", "decode"):
            raise ValueError(f"Unknown source failure kind: {failure.kind!r}")
        if not isinstance(failure.message, str):
            raise TypeError("Source failure message must be a string")
    paths = _unique_paths(
        [path for path, _ in pairs]
        + [failure.project_path for failure in failures],
    )
    by_path = dict(pairs)
    if any(not isinstance(source, MarkdownDocument)
           for source in by_path.values()):
        raise TypeError("Each source must be a MarkdownDocument")
    return _build(
        schema, ((path, by_path[path]) for path in paths if path in by_path),
        tuple(sorted(failures, key=lambda failure: failure.project_path)),
    )


def build_document_index_from_files(
    schema: DocumentSchemaSnapshot, project_root: str | Path,
    project_paths: Iterable[str],
) -> DocumentIndex:
    """Read only explicitly named paths and build an index.

    Args:
        schema: Current normative schema.
        project_root: Physical directory containing the project.
        project_paths: Explicit project-relative paths with slash separators.

    Returns:
        Immutable candidate observations, excluded paths and unreadable
        source evidence. Unreadable sources are not deemed unrelated.

    Raises:
        ValueError: Invalid, repeated or escaping logical path.
        OSError: Project root cannot be resolved.
        DocumentSchemaError: An encountered normative rule is ambiguous.

    Notes:
        No discovery, directory enumeration or writes are performed. Resolved
        paths outside the project root are rejected before reading files.
        This is a local project boundary check, not an adversarial filesystem
        sandbox. File access and UTF-8 failures are retained individually.
    """
    paths = _unique_paths(project_paths)
    root = Path(project_root).resolve(strict=True)
    if not root.is_dir():
        raise NotADirectoryError(str(root))

    located: list[tuple[str, Path]] = []
    failures: list[DocumentSourceFailure] = []
    for path in paths:
        try:
            physical = (root / path).resolve()
        except (OSError, RuntimeError) as exc:
            failures.append(DocumentSourceFailure(path, "io", str(exc)))
            continue
        if not physical.is_relative_to(root):
            raise ValueError(f"Source resolves outside project root: {path!r}")
        located.append((path, physical))

    acquired: list[tuple[str, MarkdownDocument]] = []
    for path, physical in located:
        try:
            acquired.append((path, parse_file(physical)))
        except UnicodeDecodeError as exc:
            failures.append(DocumentSourceFailure(path, "decode", str(exc)))
        except OSError as exc:
            failures.append(DocumentSourceFailure(path, "io", str(exc)))
    return build_document_index(schema, acquired, source_failures=failures)
