"""Finite structural cycle summaries; no runtime or iteration semantics."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, order=True)
class Transition:
    """Validated local control edge, with documented decision qualification."""

    source: str
    target: str
    outcome: str = 'ORDINARY'
    condition: str | None = None


@dataclass(frozen=True)
class CycleRegion:
    """Mutually reachable control nodes in the explored supported graph."""

    members: tuple[str, ...]
    entries: tuple[Transition, ...]
    exits: tuple[Transition, ...]
    internal: tuple[Transition, ...]
    contains_initial_step: bool
    witness_paths: tuple[str, ...]
    iteration_count: str = 'unknown'


def _reachable(start: str, edges: dict[str, set[str]]) -> set[str]:
    """Find reachable nodes without recursive expansion."""
    seen: set[str] = set()
    pending = [start]
    while pending:
        node = pending.pop()
        if node not in seen:
            seen.add(node)
            pending.extend(edges.get(node, set()) - seen)
    return seen


def summarize_cycles(transitions: set[Transition], initial: str,
                     witnesses: dict[str, str]) -> tuple[CycleRegion, ...]:
    """Summarize witnessed SCCs using only validated control transitions.

    Args:
        transitions: Edges explored by the supported path enumerator.
        initial: Declared local entry.
        witnesses: Incomplete path ID to its repeated control node.

    Returns:
        Deterministic cycle regions, with possible structural exits. An exit
        does not establish feasibility or eventual termination. Unsupported
        edges are not included; group participants are not control edges.
    """
    forward: dict[str, set[str]] = {}
    reverse: dict[str, set[str]] = {}
    for edge in transitions:
        forward.setdefault(edge.source, set()).add(edge.target)
        reverse.setdefault(edge.target, set()).add(edge.source)
    regions = []
    remaining = set(witnesses.values())
    while remaining:
        node = min(remaining)
        members = _reachable(node, forward) & _reachable(node, reverse)
        remaining -= members
        def selected(predicate):
            return tuple(sorted((e for e in transitions if predicate(e)),
                                key=lambda e: (e.source, e.target, e.outcome,
                                               e.condition or '')))
        regions.append(CycleRegion(
            tuple(sorted(members)),
            selected(lambda e: e.source not in members and e.target in members),
            selected(lambda e: e.source in members and e.target not in members),
            selected(lambda e: e.source in members and e.target in members),
            initial in members,
            tuple(sorted(p for p, n in witnesses.items() if n in members))))
    return tuple(sorted(regions, key=lambda r: r.members))
