"""Contextual selection of captured documents (DOC05-C01 to C03)."""
from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass
from types import MappingProxyType
from typing import Iterable, Literal, Mapping

from .document_models import DocumentRecord
from .navigation import _canonical_paths, _resolved_target, _usable
from .navigation_models import DocumentNavigation
from .relation_cycles import find_hierarchy_cycles
from .relation_models import HierarchyCycle, ReferenceConstraintCheck
from .selection import select_documents
from .selection_models import DocumentSelection

TreeStatus = Literal[
    "root", "attached", "project-document", "identity-unresolved",
    "parent-unresolved", "hierarchy-cycle",
]
ContextStatus = Literal["ready", "unresolved", "not-applicable"]


@dataclass(frozen=True, slots=True)
class DocumentTreeNode:
    """One indexed physical document and its display-parent observation.

    A detached node retains its written parent evidence. No synthetic source
    or relationship is inserted into the index or into the RDF model.
    """

    record: DocumentRecord
    status: TreeStatus
    parent_path: str | None
    parent_checks: tuple[ReferenceConstraintCheck, ...]


@dataclass(frozen=True, slots=True)
class DocumentTree:
    """A read-only forest over one captured navigation snapshot.

    Index failures and excluded paths remain available in navigation.index,
    separately from acquired documents. Observed cycles and all written
    checks are retained, even though cycle edges are cut in the projection.
    """

    navigation: DocumentNavigation
    nodes: tuple[DocumentTreeNode, ...]
    by_path: Mapping[str, DocumentTreeNode]
    children: Mapping[str, tuple[str, ...]]
    cycles: tuple[HierarchyCycle, ...]

    @property
    def roots(self) -> tuple[DocumentTreeNode, ...]:
        """Return both ordinary roots and detached nodes with their states."""
        return tuple(node for node in self.nodes if node.parent_path is None)


@dataclass(frozen=True, slots=True)
class ContextSelection:
    """One default selection with explicit status and observed evidence.

    An unresolved default is empty, not an implicitly partial composition.
    Coverage limitations remain available in tree.navigation.resolution.
    The existing DocumentSelection is the input to downstream composition.
    """

    tree: DocumentTree
    anchor_path: str
    status: ContextStatus
    selection: DocumentSelection
    unresolved_path: str | None = None


def _observe_node(
    navigation: DocumentNavigation, record: DocumentRecord,
    cyclic: frozenset[str],
) -> DocumentTreeNode:
    """Project the existing identity and parent evidence without guessing."""
    path = record.project_path
    checks = tuple(check for check in navigation.outgoing.get(path, ())
                   if check.reference.relation.kind == "parent")

    def detached(status: TreeStatus) -> DocumentTreeNode:
        return DocumentTreeNode(record, status, None, checks)

    if record.project_document_name:
        return detached("project-document")
    contract, identifier = record.declared_type, record.identifier
    if (contract is None or identifier is None
            or navigation.index.resolve_identifier(identifier).document
            is not record):
        return detached("identity-unresolved")
    if path in cyclic:
        return detached("hierarchy-cycle")
    if not checks:
        # A non-string parent is not represented as a reference by the
        # index. Its written metadata must not be mistaken for no parent.
        metadata = record.metadata
        if (metadata is None or "parent" in metadata
                or contract.parent.required):
            return detached("parent-unresolved")
        return detached("root")
    if len(checks) != 1 or not _usable(checks[0]):
        return detached("parent-unresolved")
    parent = _resolved_target(checks[0])
    assert parent is not None
    return DocumentTreeNode(record, "attached", parent.project_path, checks)


def build_document_tree(navigation: DocumentNavigation) -> DocumentTree:
    """Project the indexed documents onto an acyclic logical forest.

    Args:
        navigation: Existing immutable reference and adjacency snapshot.

    Returns:
        Every indexed record exactly once, in index order; original parent
        observations, detached states, projected child paths and cycles.

    Notes:
        Uses the existing relation resolver and cycle detector; dependency
        edges are not hierarchy edges. No I/O, parsing or validation.
        Source failures and excluded paths retain their original meaning.

    References:
        DOC05-F03, DOC05-C01, DN-01, DV-R06.
    """
    cycles = find_hierarchy_cycles(navigation.resolution)
    cyclic = frozenset(path for cycle in cycles
                       for path in cycle.project_paths)
    nodes = tuple(_observe_node(navigation, record, cyclic)
                  for record in navigation.index.documents)
    children: dict[str, list[str]] = defaultdict(list)
    for node in nodes:
        if node.parent_path is not None:
            children[node.parent_path].append(node.record.project_path)
    return DocumentTree(
        navigation, nodes,
        MappingProxyType({n.record.project_path: n for n in nodes}),
        MappingProxyType({path: tuple(items)
                          for path, items in children.items()}),
        cycles,
    )


def _subtree_paths(
    tree: DocumentTree, seeds: Iterable[str], max_depth: int | None,
) -> set[str]:
    """Visit projected subtrees with inclusive seeds and an optional bound."""
    visited: set[str] = set()
    queue = deque((path, 0) for path in seeds)
    while queue:
        path, depth = queue.popleft()
        if path in visited:
            continue
        visited.add(path)
        if max_depth is None or depth < max_depth:
            queue.extend((child, depth + 1)
                         for child in tree.children.get(path, ()))
    return visited


def select_default_context(
    tree: DocumentTree, anchor_path: str, *, include_current: bool = True,
    include_ancestors: bool = True, include_siblings: bool = True,
    descendants_depth: int | None = 1,
) -> ContextSelection:
    """Apply the contextual policy to the existing logical forest.

    Args:
        tree: An existing projection of the navigation snapshot.
        anchor_path: Exact indexed logical path of the current source.
        include_current: Include the anchor itself.
        include_ancestors: Include all resolved ancestors.
        include_siblings: Include direct siblings with the same resolved parent.
        descendants_depth: Maximum depth below the anchor, zero for none,
            or None for all projected descendants.

    Returns:
        A normal DocumentSelection and its status. Roots have no siblings.
        An unresolved chain returns an empty unresolved default with the
        failing node path.
        Project Framing has an empty not-applicable default.

    Raises:
        ValueError: Unobserved logical anchor path or invalid policy.

    References:
        DOC05-F02, DOC05-C02, DL-01.
    """
    if any(type(flag) is not bool for flag in (
        include_current, include_ancestors, include_siblings,
    )):
        raise ValueError("Context inclusion flags must be booleans.")
    if descendants_depth is not None and (
        type(descendants_depth) is not int or descendants_depth < 0
    ):
        raise ValueError("Context descendants depth must be nonnegative or None.")
    _canonical_paths(tree.navigation.index, (anchor_path,))
    anchor = tree.by_path[anchor_path]
    current = anchor
    ancestors: list[str] = []
    # Walk the *projection*, not a second interpretation of RDF or YAML.
    # Unlike a general navigation walk, no detached parent edge is followed.
    while current.parent_path is not None:
        ancestors.append(current.parent_path)
        current = tree.by_path[current.parent_path]

    status: ContextStatus = "ready"
    unresolved = None
    selected: set[str] = set()
    if anchor.status == "project-document":
        status = "not-applicable"
    elif current.status != "root":
        status = "unresolved"
        unresolved = current.record.project_path
    else:
        if include_ancestors:
            selected.update(ancestors)
        if include_siblings and anchor.parent_path is not None:
            selected.update(tree.children.get(anchor.parent_path, ()))
        selected.update(_subtree_paths(tree, (anchor_path,), descendants_depth))
        if not include_current:
            selected.discard(anchor_path)
    return ContextSelection(
        tree, anchor_path, status,
        select_documents(tree.navigation, paths=selected,
                         include_project_document=False),
        unresolved,
    )


def select_tree_documents(
    tree: DocumentTree, *, paths: Iterable[str] = (),
    branches: Iterable[str] = (),
) -> DocumentSelection:
    """Select explicit nodes and/or full projected subtrees.

    Args:
        tree: Existing logical forest snapshot.
        paths: Exact paths to include individually, without expansion.
        branches: Exact paths to include with their projected descendants.

    Returns:
        Existing DocumentSelection with the exact union, preserving
        snapshot identity and deterministic path order.

    Raises:
        ValueError: Unknown path or invalid collection.

    Notes:
        Explicitly selected malformed documents remain consultable.
        Detached relationships are not followed. No implicit ancestors,
        siblings, dependencies, perspective or Project Framing inclusion.

    References:
        DOC05-F04, DOC05-C03, DL-01.
    """
    selected = set(_canonical_paths(tree.navigation.index, paths))
    branch_paths = _canonical_paths(tree.navigation.index, branches)
    selected.update(_subtree_paths(tree, branch_paths, None))
    return select_documents(tree.navigation, paths=selected)
