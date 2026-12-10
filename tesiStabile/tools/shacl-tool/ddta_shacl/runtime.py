"""Run the same native SHACL profile for rule tests and project validation."""
from rdflib import Graph, Literal, RDF
from rdflib.term import Identifier

from .standard_validator import SH


def execute_native(project: Graph, vocabulary: Graph,
                   shapes: Graph) -> tuple[bool, Graph]:
    """Validate isolated graph copies with the existing SHACL execution profile.

    Args:
        project: Asserted project RDF.
        vocabulary: Explicit active OWL declarations.
        shapes: Previously verified composed shape graph.

    Returns:
        Native conformance and unmodified native RDF report.

    Raises:
        ValueError: No native validation report.
    Notes:
        No OWL inference, imports, advanced rules or JavaScript. No RDF source
        coordinates are created. The input graphs remain unchanged (SH-OUT).
    """
    from pyshacl import validate

    data = Graph()
    data += project
    data += vocabulary
    working_shapes = Graph()
    working_shapes += shapes
    conforms, report, _ = validate(data, shacl_graph=working_shapes,
                                    inference="none", advanced=False,
                                    do_owl_imports=False, js=False,
                                    abort_on_first=False)
    if not isinstance(report, Graph):
        raise ValueError(f"Unexpected report: {report}")
    native_results(report)
    return bool(conforms), report


def native_results(report: Graph) -> list[Identifier]:
    """Return primary report results; nested details stay in the native graph."""
    roots = list(report.subjects(RDF.type, SH.ValidationReport))
    if len(roots) != 1:
        raise ValueError("Expected one SHACL ValidationReport")
    values = list(report.objects(roots[0], SH.conforms))
    if len(values) != 1 or not isinstance(values[0], Literal) or not isinstance(values[0].toPython(), bool):
        raise ValueError("Expected a boolean sh:conforms")
    results = list(report.objects(roots[0], SH.result))
    if any((result, RDF.type, SH.ValidationResult) not in report for result in results):
        raise ValueError("Invalid primary result type")
    return results
