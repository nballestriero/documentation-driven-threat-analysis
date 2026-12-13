"""Resolve documented function use from call sites (PROCESS §9.3)."""
from __future__ import annotations

from dataclasses import dataclass

from rdflib import Graph, RDF, URIRef

from .paths import D, Path


@dataclass(frozen=True)
class FunctionUse:
    """One call site and its declared functional interfaces, not an execution."""

    step: str
    process: str
    functions: tuple[str, ...]
    status: str


def resolve_function_uses(graph: Graph, path: Path) -> tuple[FunctionUse, ...]:
    """Resolve each direct invocation in its local path order.

    Args:
        graph: The same asserted or materialized graph used to enumerate path.
        path: Candidate or incomplete prefix from the PROCESS service.

    Returns:
        Immutable call-site records. Multiple declared functions are retained
        without inventing their internal order. No completion is inferred.
    """
    result = []
    for call in path.invocations:
        targets = set(graph.objects(URIRef(call.process), D.realizesFunction))
        valid = all(isinstance(node, URIRef) and
                    (node, RDF.type, D.Function) in graph for node in targets)
        status = ('invalid-target' if not valid else 'undeclared' if not targets
                  else 'multiple' if len(targets) > 1 else 'single')
        iris = tuple(sorted(str(node) for node in targets
                            if isinstance(node, URIRef)))
        result.append(FunctionUse(call.step, call.process, iris, status))
    return tuple(result)
