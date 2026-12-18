"""Compose explicit document selections without another walk (DL-01–07)."""
from __future__ import annotations

from collections import defaultdict
from typing import Iterable

from .document_models import DocumentRecord
from .navigation import _canonical_paths
from .navigation_models import DocumentNavigation, NavigationResult
from .selection_models import (
    DocumentSelection, DocumentSelectionItem, SelectionContribution,
    SelectionExclusion,
)


def _canonical_categories(
    navigation: DocumentNavigation, categories: Iterable[str] | None,
) -> tuple[str, ...] | None:
    """Validate exact category names using the current normative snapshot."""
    if categories is None:
        return None
    if isinstance(categories, str):
        raise ValueError("Expected an iterable of exact schema categories.")
    values = tuple(categories)
    if any(not isinstance(value, str)
           or value not in navigation.index.schema.categories
           for value in values):
        raise ValueError("Every requested category must exist in the schema.")
    return tuple(sorted(set(values)))


def _exclusion(
    record: DocumentRecord, categories: frozenset[str] | None,
    include_project_document: bool,
) -> SelectionExclusion | None:
    """Apply presentation filters without inferring identity from location."""
    if record.project_document_name:
        return (None if include_project_document
                else "project-document-excluded")
    if categories is None:
        return None
    if record.declared_type is None:
        return "category-unresolved"
    if record.declared_type.category not in categories:
        return "category-mismatch"
    return None


def select_documents(
    navigation: DocumentNavigation, *,
    paths: Iterable[str] = (),
    walks: Iterable[NavigationResult] = (),
    categories: Iterable[str] | None = None,
    include_project_document: bool = True,
) -> DocumentSelection:
    """Unite explicit paths and completed walks, then filter candidates.

    Args:
        navigation: Shared immutable document navigation snapshot.
        paths: Exact logical paths selected directly, without traversal.
        walks: Previously executed walks on that same navigation instance.
        categories: Exact normative category allowlist. None disables the
            category filter, while an empty collection allows no category.
        include_project_document: Retain already selected Project Framing
            candidates independently of the ordinary category filter.

    Returns:
        Immutable candidates in logical path order, with included records,
        excluded records and every original supporting visit.

    Raises:
        ValueError: Invalid path, category, flag or foreign walk/record.

    Notes:
        Filters apply after the explicit union and cannot affect the walk's
        connectivity. A project document is never added implicitly. An empty
        request selects nothing. No new resolution, traversal, parsing,
        acquisition, validity judgment or RDF composition is performed.

    References:
        DL-01–07, DN-01–07.
    """
    if type(include_project_document) is not bool:
        raise ValueError("include_project_document must be a boolean.")
    direct = _canonical_paths(navigation.index, paths)
    category_names = _canonical_categories(navigation, categories)
    allowed = (None if category_names is None
               else frozenset(category_names))
    supplied_walks = tuple(walks)

    # Keep one physical record per path and all original contributions.
    # This union deliberately cannot expand one walk using another's result.
    explicit = set(direct)
    contributions: dict[str, list[SelectionContribution]] = defaultdict(list)
    for position, walk in enumerate(supplied_walks):
        if (not isinstance(walk, NavigationResult)
                or walk.navigation is not navigation):
            raise ValueError("Every walk must belong to this navigation view.")
        for visit in walk.visits:
            record = visit.record
            path = record.project_path
            if navigation.index.by_path.get(path) is not record:
                raise ValueError("Walk contains a foreign document revision.")
            contributions[path].append(SelectionContribution(position, visit))

    items: list[DocumentSelectionItem] = []
    for path in sorted(explicit | contributions.keys()):
        record = navigation.index.by_path[path]
        items.append(DocumentSelectionItem(
            record, path in explicit, tuple(contributions.get(path, ())),
            _exclusion(record, allowed, include_project_document),
        ))
    return DocumentSelection(
        navigation, direct, supplied_walks, category_names,
        include_project_document, tuple(items),
    )
