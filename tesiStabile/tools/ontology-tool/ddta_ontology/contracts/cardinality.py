"""Read and compare declared cardinality bounds (interval inclusion)."""
from rdflib import Graph, Literal
from rdflib.namespace import XSD
from rdflib.term import Identifier

from ddta_diagnostics import GraphRole, SemanticEvidence

from .evidence import assertions, missing, triple
from .findings import FindingCollector
from .model import D, Comparison, Path, text_path
from .structure import ContractGraphs, objects


class CardinalityError(ValueError):
    """An invalid declared interval, retaining the assertions that establish it."""

    def __init__(self, message: str, semantic_evidence: list[SemanticEvidence]) -> None:
        """Retain the semantic evidence of a cardinality failure.

        Args:
            message: Explanation of the invalid bound.
            semantic_evidence: Evidence supplied by the cardinality check.
        Notes:
            RC-CARD-01 distinguishes invalid bounds from missing bounds.
        """
        super().__init__(message)
        self.semantic_evidence = semantic_evidence


def bound(graph: Graph, element: Identifier, predicate: Identifier, *,
          role: GraphRole = "project") -> int | None:
    """Return a non-negative integer bound, or None when undocumented.

    Raises:
        ValueError: A declared bound is not a single non-negative integer.

    References:
        RC-CARD-01, RC-CARD-02.
    """
    values = objects(graph, element, predicate)
    if not values:
        return None
    value = values[0]
    if (
        len(values) != 1 or not isinstance(value, Literal)
        or value.datatype not in (XSD.nonNegativeInteger, XSD.integer)
        or type(value.toPython()) is not int or value.toPython() < 0
    ):
        detail = f"{predicate}: expected one non-negative integer; found {len(values)} declared value(s)."
        raise CardinalityError("invalid cardinality: " + str(element),
                               assertions(graph, role, element, predicate, description=detail))
    return value.toPython()


def check_cardinality(
    graphs: ContractGraphs, reference_path: Path, concrete_path: Path,
    entry: Comparison, findings: FindingCollector,
) -> None:
    """Report undocumented bounds or concrete intervals outside the reference.

    Both intervals must be internally valid before findings are emitted.
    References: RC-CARD-01, RC-CARD-02, RC-CARD-03.
    """
    reference, concrete = reference_path[-1], concrete_path[-1]
    paths = dict(referencePath=text_path(reference_path), concretePath=text_path(concrete_path))
    intervals: tuple[tuple[Graph, Identifier, GraphRole], ...] = (
        (graphs.knowledge, reference, "knowledge"), (graphs.project, concrete, "project"),
    )
    for graph, element, role in intervals:
        low = bound(graph, element, D.minOccurs, role=role)
        high = bound(graph, element, D.maxOccurs, role=role)
        if low is not None and high is not None and low > high:
            detail = f"minOccurs ({low}) exceeds maxOccurs ({high})."
            raise CardinalityError("inverted cardinality: " + str(element),
                                   assertions(graph, role, element, D.minOccurs, description=detail)
                                   + assertions(graph, role, element, D.maxOccurs, description=detail))
    for predicate, lower in ((D.minOccurs, True), (D.maxOccurs, False)):
        expected = bound(graphs.knowledge, reference, predicate, role="knowledge")
        actual = bound(graphs.project, concrete, predicate, role="project")
        if expected is None or actual is None:
            findings.add(
                "CARDINALITY-UNKNOWN", concrete, context=entry,
                semantic_evidence=([missing("project", concrete, predicate)] if actual is None else [])
                + ([missing("knowledge", reference, predicate)] if expected is None else []),
                property=str(predicate), reference=expected, actual=actual, **paths,
            )
        elif (lower and actual < expected) or (not lower and actual > expected):
            findings.add(
                "CARDINALITY", concrete, context=entry,
                semantic_evidence=assertions(graphs.project, "project", concrete, predicate)
                + [triple("knowledge", reference, predicate, obj, role="context")
                   for obj in objects(graphs.knowledge, reference, predicate)],
                property=str(predicate), reference=expected, actual=actual, **paths,
            )
