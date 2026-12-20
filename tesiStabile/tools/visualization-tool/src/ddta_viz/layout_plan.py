"""Backend-neutral occurrence traversal and relation placement (legacy IR v2).

The ID algorithm remains unchanged to preserve the established Mermaid output.
Container scoping uses stable IDs instead of Python object identity.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Iterator
from hashlib import sha256
import json
from typing import Any

from .errors import RuleError

Item = dict[str, Any]
EdgeBinding = tuple[dict[str, Any], str, str]
Scope = str | None


def id_for(value: Any) -> str:
    """Return the existing deterministic graphical fingerprint."""
    return "G_" + sha256(json.dumps(
        value, sort_keys=True, ensure_ascii=False
    ).encode("utf-8")).hexdigest()[:14]


def _group_child_identity(item: Item) -> Any:
    """Preserve the historical group fingerprint, including realization pairs."""
    kind = item.get("kind")
    if kind == "individual":
        return item["occurrence"]
    if kind == "group":
        return group_id(item)
    if kind == "realization-layout":
        return ["realization-layout", item["function"]["occurrence"],
                item["process"]["occurrence"]]
    return item.get("occurrence", item.get("key"))


def group_id(group: Item) -> str:
    """Identify a graphical group independently of the Python object instance."""
    return id_for(["group", group.get("key"), group.get("groupRuleClass"),
                   group.get("group"), [_group_child_identity(child)
                                        for child in group.get("children", [])]])


def container_id(item: Item) -> str:
    """Return a stable scope for the existing graphical containment tree.

    Args:
        item: Individual, group or compound layout from the current IR.
    Returns:
        The established occurrence or container ID; no RDF identity is added.
    Raises:
        RuleError: Unsupported existing IR item kind.
    """
    kind = item["kind"]
    if kind == "individual":
        return item["occurrence"]
    if kind == "group":
        return group_id(item)
    if kind == "realization-layout":
        return id_for(["realization-layout", item["process"]["iri"],
                       item["function"]["iri"], item["rule"].get("target")])
    raise RuleError(f"Unknown graphical item kind: {kind}")


def iter_items(items: Iterable[Item]) -> Iterator[Item]:
    """Visit the declared graphical tree in its original pre-order."""
    for item in items:
        yield item
        yield from iter_items(item.get("children", []))


def _common_scope(a: tuple[str, ...], b: tuple[str, ...]) -> tuple[Scope, int]:
    """Return deepest shared ancestor and its depth."""
    scope = None
    depth = 0
    for first, second in zip(a, b):
        if first != second:
            break
        scope = first
        depth += 1
    return scope, depth


def bind_edges(ir: dict[str, Any]) -> dict[Scope, list[EdgeBinding]]:
    """Bind relation endpoints to concrete existing graphical occurrences.

    Args:
        ir: Selected and projected legacy IR, in memory or decoded from JSON.

    Returns:
        Fresh edge buckets indexed by stable container ID (None means root).

    Notes:
        The previous deepest-common-ancestor and occurrence-ID tie-break
        are preserved. Edges whose endpoints are not present remain omitted.
        A realization already represented by a graphical pair is not emitted
        again, regardless of tuple/list representation of its triple.
        The input is not modified and no RDF relation is inferred.
    References:
        VIS-IR01/02, VIS-ARCH01. Backend-independent placement responsibility.
    """
    index: dict[str, list[tuple[str, tuple[str, ...]]]] = defaultdict(list)

    def visit(items: Iterable[Item], parents: tuple[str, ...] = ()) -> None:
        """Index all existing occurrences with stable ancestor paths."""
        for item in items:
            if item["kind"] == "individual":
                index[item["iri"]].append((item["occurrence"], parents))
            visit(item.get("children", []), parents + (container_id(item),))

    visit(ir.get("roots", []))
    represented = {tuple(triple) for triple in ir.get("realizationPlacements", [])}
    buckets: dict[Scope, list[EdgeBinding]] = defaultdict(list)
    for edge in sorted(ir.get("edges", []), key=lambda e: (
        e["kind"], e["predicate"], e["source"], e["target"]
    )):
        if (edge["kind"] == "semantic-relation-with-visual-symbol"
                and (edge["rdfSubject"], edge["rdfObject"], edge["predicate"])
                in represented):
            continue
        sources = index.get(edge["source"], [])
        targets = index.get(edge["target"], [])
        if edge.get("sourceOccurrence"):
            sources = [entry for entry in sources if entry[0] == edge["sourceOccurrence"]]
        if edge.get("targetOccurrence"):
            targets = [entry for entry in targets if entry[0] == edge["targetOccurrence"]]
        if not sources or not targets:
            continue
        # Same comparison as the previous sorted Cartesian product, without
        # materializing all combinations or relying on object identity.
        def candidates() -> Iterator[tuple[int, str, str, Scope]]:
            for sid, source_path in sources:
                for tid, target_path in targets:
                    scope, depth = _common_scope(source_path, target_path)
                    if (edge["kind"] == "derived-start-marker" or edge.get("scopeSource")) and sid in target_path:
                        # The derived marker belongs to the source container,
                        # not to the root or to the target's internal layout.
                        scope, depth = sid, target_path.index(sid) + 1
                    yield -depth, sid, tid, scope

        _, sid, tid, scope = min(candidates(), key=lambda row: row[:3])
        buckets[scope].append((edge, sid, tid))
    return dict(buckets)
