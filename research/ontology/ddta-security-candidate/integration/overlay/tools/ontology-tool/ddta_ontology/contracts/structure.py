"""Read RDF structures and explicit specialization relationships.

No reasoner is invoked and neither input graph is modified.
"""
from dataclasses import dataclass

from rdflib import Graph
from rdflib.term import Identifier

from .model import D, Path


def objects(graph: Graph, subject: Identifier, predicate: Identifier) -> list[Identifier]:
    """Read unique objects in stable lexical order (RC-API-03, RC-MATCH-01)."""
    return sorted(set(graph.objects(subject, predicate)), key=str)


def ancestors(
    knowledge: Graph, node: Identifier, predicate: Identifier,
) -> set[Identifier]:
    """Return reflexive transitive closure of a specialization relation.

    The visited set terminates even when the input contains cycles.
    References: RC-SEL-02, RC-MATCH-02.
    """
    seen = {node}
    pending = [node]
    while pending:
        for parent in knowledge.objects(pending.pop(), predicate):
            if parent not in seen:
                seen.add(parent)
                pending.append(parent)
    return seen


def content_types(graph: Graph, element: Identifier) -> set[Identifier]:
    """Read the documented content types of a contract element."""
    return set(graph.objects(element, D.hasContentType))


@dataclass(frozen=True)
class ContractGraphs:
    """Read-only references to the project and knowledge RDF graphs.

    The graph objects remain mutable for callers; this view performs no writes.
    """

    project: Graph
    knowledge: Graph

    def compatible(self, reference: Identifier, concrete: Identifier) -> bool:
        """Check whether concrete type closure covers all reference types.

        Untyped reference elements cannot confirm semantic matches.
        References: RC-MATCH-01, RC-MATCH-02, RC-MATCH-03.
        """
        required = content_types(self.knowledge, reference)
        declared = content_types(self.project, concrete)
        closure = set().union(*(
            ancestors(self.knowledge, node, D.specializesContentType)
            for node in declared
        ))
        return bool(required and required <= closure)


class ContractStructureError(ValueError):
    """A malformed path or path-limit condition, with optional observed edge."""

    def __init__(self, message: str,
                 edge: tuple[Identifier, Identifier, Identifier] | None = None) -> None:
        """Keep the structural error and its optional asserted edge.

        Args:
            message: Reason why the contract traversal cannot continue.
            edge: Specific subject, predicate and object when available.
        """
        super().__init__(message)
        self.edge = edge


def contract_paths(graph: Graph, contract: Identifier, limit: int) -> list[Path]:
    """Enumerate contract occurrence paths in depth-first parent-first order.

    Args:
        graph: RDF graph containing the contract.
        contract: Root contract identifier.
        limit: Maximum number of paths to enumerate.

    Returns:
        Ordered paths of contract element identifiers (excluding contract root).

    Raises:
        ValueError: A cycle is encountered or the path limit is exceeded.
        RecursionError: Python recursion limit reached.

    References:
        RC-STRUCT-01, RC-LIMIT-01.
    """
    rows: list[Path] = []

    def visit(parent: Identifier, path: Path, predicate: Identifier) -> None:
        """Collect parent-first contract occurrence paths (RC-STRUCT-01).

        Args:
            parent: Contract or element whose direct children are visited.
            path: Current ancestor sequence of element identities.
            predicate: Root membership or nested membership relation.
        Raises:
            ContractStructureError: A recursive path or structure limit.
        Notes:
            Append to the enclosing result. Reuse in another path is not a
            cycle; only repetition along the current path is prohibited.
        """
        for element in objects(graph, parent, predicate):
            if element in path:
                raise ContractStructureError("cyclic contract structure", (parent, predicate, element))
            if len(rows) >= limit:
                raise ContractStructureError("structure limit exceeded")
            new_path = path + (element,)
            rows.append(new_path)
            visit(element, new_path, D.hasSubContractElement)

    visit(contract, (), D.hasContractElement)
    return rows
