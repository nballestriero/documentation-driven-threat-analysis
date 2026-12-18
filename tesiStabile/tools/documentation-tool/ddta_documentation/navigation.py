"""Directional navigation over existing document evidence (DN-01–07)."""
from __future__ import annotations

from collections import defaultdict, deque
from types import MappingProxyType
from typing import Iterable

from .document_models import DocumentRecord
from .index_models import DocumentIndex
from .navigation_models import (
    DocumentNavigation, NavigationDirection, NavigationResult, NavigationVisit,
)
from .relation_models import ReferenceConstraintCheck, ReferenceScope
from .relations import check_reference_constraints, resolve_document_references


def _resolved_target(
    check: ReferenceConstraintCheck,
) -> DocumentRecord | None:
    """Return only the target selected by the shared reference resolver."""
    reference = check.reference
    if reference.status == "resolved" and reference.target is not None:
        return reference.target.document
    return None


def build_document_navigation(
    index: DocumentIndex, *, scope: ReferenceScope,
) -> DocumentNavigation:
    """Prepare a reusable navigation view of an existing document index.

    Args:
        index: Captured immutable document evidence.
        scope: Explicit declaration of complete or partial project coverage.

    Returns:
        Immutable indexes of the original reference checks by source path
        and resolved target path. No written observation is discarded.

    Notes:
        The shared resolver and per-reference constraint checks run once
        per view. This does not execute either project validator, discover
        new files, parse Markdown/YAML/RDF or classify findings.

    References:
        DN-01, DN-02, DN-05, DN-06, DN-07.
    """
    resolution = resolve_document_references(index, scope=scope)
    checks = check_reference_constraints(resolution)
    outgoing: dict[str, list[ReferenceConstraintCheck]] = defaultdict(list)
    incoming: dict[str, list[ReferenceConstraintCheck]] = defaultdict(list)
    for check in checks:
        outgoing[check.reference.relation.source.project_path].append(check)
        target = _resolved_target(check)
        if target is not None:
            incoming[target.project_path].append(check)
    return DocumentNavigation(
        index, resolution, checks,
        MappingProxyType({
            key: tuple(value) for key, value in outgoing.items()
        }),
        MappingProxyType({
            key: tuple(value) for key, value in incoming.items()
        }),
    )


def _usable(check: ReferenceConstraintCheck) -> bool:
    """Accept only resolved, non-self edges meeting applicable constraints."""
    return (
        _resolved_target(check) is not None
        and check.self_reference == "conform"
        and check.parent_category == (
            "conform" if check.reference.relation.kind == "parent"
            else "not-applicable"
        )
    )


def _canonical_paths(
    index: DocumentIndex, paths: Iterable[str],
) -> tuple[str, ...]:
    """Normalize an explicit collection of exact, observed logical paths."""
    if isinstance(paths, str):
        raise ValueError("Expected an iterable of exact document paths.")
    requested = tuple(paths)
    if any(not isinstance(path, str) or path not in index.by_path
           for path in requested):
        raise ValueError("Every path must be an exact observed document path.")
    return tuple(sorted(set(requested)))


def walk_documents(
    navigation: DocumentNavigation, seeds: Iterable[str], *,
    direction: NavigationDirection, max_depth: int | None,
) -> NavigationResult:
    """Explore one explicitly chosen direction from exact logical paths.

    Args:
        navigation: Existing immutable adjacency view.
        seeds: Exact observed logical source paths, not inferred IDs.
        direction: Ancestors, descendants, dependencies or dependents.
            Only the named role and direction are followed.
        max_depth: Maximum hop count; zero selects seeds only. None
            explicitly requests an unlimited walk.

    Returns:
        Unique original records with shortest hop distances, original
        traversed and blocked checks, and the complete navigation view.

    Raises:
        ValueError: Unknown direction, invalid depth or invalid seed path.

    Notes:
        Paths are visited at most once, even with dependency cycles.
        A resolved but incompatible parent or self-reference is visible
        as blocked evidence, never silently followed. Unresolved incoming
        declarations remain available through the original index by ID,
        but cannot establish a reverse link to a physical record.

    References:
        DN-02–07.
    """
    if direction not in (
        "ancestors", "descendants", "dependencies", "dependents",
    ):
        raise ValueError(f"Unknown navigation direction: {direction!r}")
    if max_depth is not None and (
        type(max_depth) is not int or max_depth < 0
    ):
        raise ValueError("max_depth must be a nonnegative integer or None.")
    seed_paths = _canonical_paths(navigation.index, seeds)

    # Traverse only one edge role and orientation per walk. In particular,
    # ascending and descending in one search would include sibling branches.
    kind = ("parent" if direction in ("ancestors", "descendants")
            else "dependsOn")
    reverse = direction in ("descendants", "dependents")
    adjacency = navigation.incoming if reverse else navigation.outgoing

    queue = deque(
        NavigationVisit(navigation.index.by_path[path], 0)
        for path in seed_paths
    )
    seen = set(seed_paths)
    visits: list[NavigationVisit] = []
    traversed: list[ReferenceConstraintCheck] = []
    blocked: list[ReferenceConstraintCheck] = []
    while queue:
        visit = queue.popleft()
        visits.append(visit)
        if max_depth is not None and visit.depth >= max_depth:
            continue
        for check in adjacency.get(visit.record.project_path, ()):
            relation = check.reference.relation
            if relation.kind != kind:
                continue
            if not _usable(check):
                blocked.append(check)
                continue
            target = relation.source if reverse else _resolved_target(check)
            # Usability above establishes the target for forward navigation.
            assert target is not None
            traversed.append(check)
            if target.project_path not in seen:
                seen.add(target.project_path)
                queue.append(NavigationVisit(target, visit.depth + 1))

    return NavigationResult(
        navigation, seed_paths, direction, max_depth,
        tuple(visits), tuple(traversed), tuple(blocked),
    )
