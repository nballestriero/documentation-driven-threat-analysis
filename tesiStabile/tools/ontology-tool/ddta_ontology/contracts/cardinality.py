"""Read and compare declared cardinality bounds (interval inclusion)."""
from rdflib import Graph, Literal
from rdflib.namespace import XSD
from rdflib.term import Identifier

from .findings import FindingCollector
from .model import D, Comparison, Path, text_path
from .structure import ContractGraphs, objects


def bound(graph: Graph, element: Identifier, predicate: Identifier) -> int | None:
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
        raise ValueError("invalid cardinality: " + str(element))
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
    for graph, element in ((graphs.knowledge, reference), (graphs.project, concrete)):
        low, high = bound(graph, element, D.minOccurs), bound(graph, element, D.maxOccurs)
        if low is not None and high is not None and low > high:
            raise ValueError("inverted cardinality: " + str(element))
    for predicate, lower in ((D.minOccurs, True), (D.maxOccurs, False)):
        expected = bound(graphs.knowledge, reference, predicate)
        actual = bound(graphs.project, concrete, predicate)
        if expected is None or actual is None:
            findings.add(
                "CARDINALITY-UNKNOWN", concrete, context=entry,
                property=str(predicate), reference=expected, actual=actual, **paths,
            )
        elif (lower and actual < expected) or (not lower and actual > expected):
            findings.add(
                "CARDINALITY", concrete, context=entry,
                property=str(predicate), reference=expected, actual=actual, **paths,
            )
