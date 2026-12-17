"""Find cycles of explicitly resolved parent relations (DV-R06–10)."""
from __future__ import annotations

from .relation_models import (
    HierarchyCycle, ReferenceResolution, ReferenceResolutionResult,
)


def find_hierarchy_cycles(
    resolution: ReferenceResolutionResult,
) -> tuple[HierarchyCycle, ...]:
    """Recognize observed multi-document cycles without recursive traversal.

    Args:
        resolution: Result of the reference resolution pass.

    Returns:
        One immutable cycle for each observed directed cycle of length at
        least two, ordered by canonical first project path.

    Notes:
        The graph is functional: one effective metadata mapping has at
        most one written parent. Nodes are logical paths of actual source
        records, never unresolved or ambiguously resolved IDs. A wrong
        parent category does not hide an independently observed cycle.
        Self references are the separate DV-R05 rule. Dependency edges
        are not part of this graph. No edges are inferred or published.
        A partial graph can prove an observed cycle, not its global absence.

    References:
        DV-R01–02, DV-R06–10.
    """
    edges: dict[str, tuple[str, ReferenceResolution]] = {}
    for reference in resolution.references:
        if (reference.relation.kind != "parent"
                or reference.status != "resolved"
                or reference.target is None):
            continue
        target = reference.target.document
        if target is None:
            continue
        source_path = reference.relation.source.project_path
        target_path = target.project_path
        if source_path != target_path:
            edges[source_path] = (target_path, reference)

    finished: set[str] = set()
    cycles: list[HierarchyCycle] = []
    # Each source enters one walk at most once. A repeated node within
    # the current walk identifies the cycle, excluding any incoming tail.
    for start in sorted(edges):
        if start in finished:
            continue
        positions: dict[str, int] = {}
        walk: list[str] = []
        current = start
        while (current in edges and current not in finished
               and current not in positions):
            positions[current] = len(walk)
            walk.append(current)
            current = edges[current][0]
        if current in positions:
            members = walk[positions[current]:]
            first = members.index(min(members))
            canonical = members[first:] + members[:first]
            cycles.append(HierarchyCycle(tuple(
                edges[path][1] for path in canonical
            )))
        finished.update(walk)

    return tuple(sorted(cycles, key=lambda item: item.project_paths[0]))
