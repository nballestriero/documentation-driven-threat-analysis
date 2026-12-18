"""Compose captured RDF contributions, delegating any acquisition."""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from types import MappingProxyType
from typing import Iterable, Mapping

from rdflib import BNode

from ddta_rdf import RdfSource, Triple, acquire_source

from .document import _path_parts
from .index_models import DocumentSourceFailure
from .perspective_models import DocumentPerspective
from .relation_models import ReferenceScope
from .selection_models import DocumentSelection
from .turtle_context_models import ContextSource, TripleOrigin, TurtleContext


def _check_root(root: Path) -> None:
    """Require the caller's original absolute root, not a temporary CWD."""
    if not root.is_absolute() or ".." in root.parts:
        raise ValueError("Expected an absolute project root without parent traversal")


def _source_path(root: Path, logical_path: str, rdf: RdfSource | None) -> Path:
    """Check exact logical/physical association without filesystem access."""
    path = root.joinpath(*_path_parts(logical_path))
    if rdf is not None and (not rdf.path.is_absolute()
                            or rdf.path.as_uri() != path.as_uri()):
        raise ValueError(f"RDF source path mismatch: {logical_path}")
    return path


def _capture(
    root: Path, selection: DocumentSelection | DocumentPerspective | None,
    scope: ReferenceScope, sources: Iterable[ContextSource],
    failures: tuple[DocumentSourceFailure, ...],
) -> TurtleContext:
    """Create the immutable available union and inverse provenance index.

    A blank node must belong to exactly one parsed region. Reject instead of
    silently merging independent bnode scopes if supplied data is inconsistent.
    """
    entries = tuple(sorted(sources, key=lambda item: item.project_path))
    if len({item.path for item in entries}) != len(entries):
        raise ValueError("Duplicate physical RDF source in context")
    by_triple: dict[Triple, list[TripleOrigin]] = defaultdict(list)
    blank_scopes: dict[BNode, tuple[str, int]] = {}
    for entry in entries:
        if entry.status != "ready":
            continue
        assert entry.rdf is not None
        for number, contribution in enumerate(entry.rdf.contributions):
            region = (entry.project_path, number)
            for triple in contribution.triples:
                for term in triple:
                    if isinstance(term, BNode):
                        if blank_scopes.setdefault(term, region) != region:
                            raise ValueError("Blank node shared by independent RDF regions")
                by_triple[triple].append(TripleOrigin(entry, contribution, triple))
    return TurtleContext(
        root, selection, scope, entries, failures,
        MappingProxyType({triple: tuple(origins)
                          for triple, origins in by_triple.items()}),
    )


def compose_document_context(
    selection: DocumentSelection | DocumentPerspective, *,
    project_root: Path, sources: Mapping[str, RdfSource] | None = None,
) -> TurtleContext:
    """Compose the included records of one captured selection (TC-01–06).

    Args:
        selection: Explicit document selection or declared perspective.
        project_root: Original absolute root used for relative Turtle IRIs.
        sources: Optional existing contributions keyed by exact logical path.
            If omitted, acquire the selected Markdown snapshots once via the
            shared RDF service. If supplied, missing entries remain unavailable;
            no fallback or reparse is performed. Extra entries are ignored.
    Returns:
        An immutable context retaining document roles and provenance.
    Raises:
        ValueError: Source path or Markdown revision mismatch.
    Notes:
        A provided contribution must retain the identical Markdown snapshot
        object used by the index, not just an equal text or identifier.
        The composer neither repeats navigation nor applies validation rules.
    """
    _check_root(project_root)
    base = (selection.selection if isinstance(selection, DocumentPerspective)
            else selection)
    entries = []
    for item in selection.included:
        record = item.record
        logical = record.project_path
        if base.navigation.index.by_path.get(logical) is not record:
            raise ValueError(f"Selection record revision mismatch: {logical}")
        rdf = sources.get(logical) if sources is not None else None
        path = _source_path(project_root, logical, rdf)
        if sources is None:
            rdf = acquire_source(path, record.document.source,
                                 markdown=record.document)
        if rdf is not None and (rdf.markdown is not record.document
                                or rdf.text != record.document.source):
            raise ValueError(f"RDF source revision mismatch: {logical}")
        role = item.role if isinstance(selection, DocumentPerspective) else "selected"
        assert role is not None
        entries.append(ContextSource(logical, path, role, record, rdf))
    return _capture(project_root, selection, base.navigation.resolution.scope,
                    entries, base.navigation.index.source_failures)


def compose_project_context(
    sources: Mapping[str, RdfSource], *, project_root: Path,
    scope: ReferenceScope = "partial",
    source_failures: Iterable[DocumentSourceFailure] = (),
) -> TurtleContext:
    """Compose explicitly configured project RDF sources (TC-07).

    The caller selects model sources (Markdown or standalone TTL) and
    supplies acquisition failures. No discovery, knowledge loading or
    document-category filter is performed. Scope is a caller declaration,
    not independently verified. An omitted expected path must be reported
    as a source failure by the caller.
    """
    _check_root(project_root)
    if scope not in ("complete", "partial"):
        raise ValueError(f"Unknown source scope: {scope!r}")
    failures = tuple(sorted(source_failures, key=lambda item: item.project_path))
    entries = [
        ContextSource(logical, _source_path(project_root, logical, rdf),
                      "project", None, rdf)
        for logical, rdf in sources.items()
    ]
    seen = set(sources)
    for failure in failures:
        logical = failure.project_path
        if logical in seen:
            raise ValueError(f"Duplicate project source path: {logical}")
        seen.add(logical)
        path = _source_path(project_root, logical, None)
        entries.append(ContextSource(logical, path, "project", None, None, failure))
    return _capture(project_root, None, scope, entries, failures)
