"""Structural invocation composition, PROCESS §§9.1–9.2.

Calls are links between local paths and separate process analyses, not
inlined executions. Containment never implies invocation.
"""
from __future__ import annotations

from dataclasses import dataclass

from rdflib import Graph, RDF, URIRef

from .paths import D, PathAnalysis, enumerate_paths


@dataclass(frozen=True)
class CallLink:
    """A call site in one caller candidate or prefix."""

    caller: str
    path: str
    step: str
    callee: str
    recursive: bool


@dataclass(frozen=True)
class CompositionAnalysis:
    """Immutable collection of local analyses and invocation links."""

    root: str
    processes: tuple[PathAnalysis, ...]
    calls: tuple[CallLink, ...]
    issues: tuple[str, ...]
    complete: bool


def _reachable(edges: dict[str, set[str]], start: str, goal: str) -> bool:
    """Return whether a structural call chain can reach the goal."""
    pending = [start]
    seen: set[str] = set()
    while pending:
        node = pending.pop()
        if node == goal:
            return True
        if node not in seen:
            seen.add(node)
            pending.extend(edges.get(node, set()) - seen)
    return False


def enumerate_composition(graph: Graph, process: URIRef) -> CompositionAnalysis:
    """Analyze reachable invoked processes without flattening their steps.

    Args:
        graph: Asserted or materialized project RDF, read-only.
        process: Root process IRI.

    Returns:
        Local analyses, path-specific call links and structural limitations.
        Recursive calls are retained but never recursively unfolded. Complete
        means all reachable local topologies are supported and acyclic in
        the call graph; it does not imply completion of any invocation.

    Raises:
        TypeError: The root identifier is not an IRI.
    """
    if not isinstance(process, URIRef):
        raise TypeError('process must be an IRI')
    snapshot = Graph()
    for triple in graph:
        snapshot.add(triple)
    analyses: dict[str, PathAnalysis] = {}
    links: set[tuple[str, str, str, str]] = set()
    edges: dict[str, set[str]] = {}
    issues: set[str] = set()
    pending = [str(process)]
    while pending:
        caller = pending.pop()
        if caller in analyses:
            continue
        local = enumerate_paths(snapshot, URIRef(caller))
        analyses[caller] = local
        issues.update(f'{caller}:{issue}' for issue in local.issues)
        for path in local.paths:
            for call in path.invocations:
                if (URIRef(call.process), RDF.type, D.Process) not in snapshot:
                    continue
                links.add((caller, path.id, call.step, call.process))
                edges.setdefault(caller, set()).add(call.process)
                if call.process not in analyses:
                    pending.append(call.process)
    calls = []
    for caller, path, step, callee in sorted(links):
        recursive = _reachable(edges, callee, caller)
        calls.append(CallLink(caller, path, step, callee, recursive))
        if recursive:
            issues.add(f'recursive-invocation:{caller}:{step}:{callee}')
    return CompositionAnalysis(str(process), tuple(analyses[k] for k in sorted(analyses)),
                               tuple(calls), tuple(sorted(issues)),
                               not issues and all(a.complete for a in analyses.values()))
