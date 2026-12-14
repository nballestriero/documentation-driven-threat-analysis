"""Run the same native SHACL profile for rule tests and project validation."""
from rdflib import Graph, Literal, RDF
from rdflib.term import Identifier

from .standard_validator import SH


def _execute_with_references(project: Graph, base: Graph, references: Graph,
                             shapes: Graph) -> tuple[bool, Graph]:
    """Evaluate native shapes with scoped primary focus nodes (WP02-BUG-01).

    Args:
        project: Asserted project graph; its subjects identify described nodes.
        base: Existing project plus active OWL execution graph, a fresh copy.
        references: Captured active reference assertions, not a model source.
        shapes: Independent copy of the verified shapes graph.

    Returns:
        Native conformance and native validation report.

    Raises:
        ValueError: Scoped execution backend version is not verified.

    Notes:
        Preserve every existing target from the base graph. Additional targets
        enabled by reference facts must be described in the project (subjects
        of asserted model triples). Explicit targetNode remains effective even
        for an absent node. Nested focus nodes are selected by native SHACL,
        not filtered by this policy. No target, constraint or report is edited.
        pySHACL 0.31.0's public focus_nodes filter accepts IRIs only and also
        affects nested validation. The lower-level, version-bound native APIs
        below allow per-shape RDF terms, including blank nodes and literals.
        They are isolated here; do not use them in specialist callers.
    """
    from pyshacl import __version__
    from pyshacl.monkey import apply_patches
    from pyshacl.validator import Validator, assign_baked_in

    if __version__ != "0.31.0":
        raise ValueError(
            "Scoped SHACL reference execution requires verified pySHACL "
            f"0.31.0; found {__version__}"
        )
    data = Graph()
    data += base
    data += references
    described = set(project.subjects())

    # Use the same native initialization as validate() for local graphs.
    apply_patches()
    assign_baked_in()
    validator = Validator(
        data, shacl_graph=shapes,
        options={"inference": "none", "advanced": False, "use_js": False,
                 "abort_on_first": False, "allow_infos": False,
                 "allow_warnings": False, "inplace": True},
    )
    executor = validator.make_executor()
    results = []
    conforms = True
    for shape in validator.shacl_graph.shapes:
        # Resolve all supported target kinds using pySHACL itself. Restrict
        # only new primary focus nodes, before validation, not report entries.
        focus = shape.focus_nodes(base)
        focus.update(shape.focus_nodes(data) & described)
        valid, native = shape.validate(
            executor, data, focus=sorted(focus, key=lambda node: node.n3())
        )
        conforms = conforms and valid
        results.extend(native)
    report, _ = validator.create_validation_report(
        validator.shacl_graph, conforms, results
    )
    return conforms, report


def execute_native(project: Graph, vocabulary: Graph, shapes: Graph, *,
                   references: Graph | None = None) -> tuple[bool, Graph]:
    """Validate isolated graph copies with the DDTA SHACL execution profile.

    Args:
        project: Asserted project RDF.
        vocabulary: Explicit active OWL declarations.
        shapes: Previously verified composed shape graph.
        references: Optional captured active reference assertions for project
            validation. The ordinary rule-test/CLI regime is unchanged when
            no reference assertions are supplied.

    Returns:
        Native conformance and unmodified native RDF report.

    Raises:
        ValueError: Unsupported scoped backend or no native validation report.

    Notes:
        No OWL inference, imports, advanced rules or JavaScript. No RDF source
        coordinates are created. The input graphs remain unchanged (SH-OUT).
        For WP02-BUG-01, active references are visible to constraints and
        SPARQL queries; only primary focus selection is scoped. This is not a
        per-triple provenance filter inside a query or a constraint.
    """
    from pyshacl import validate

    data = Graph()
    data += project
    data += vocabulary
    working_shapes = Graph()
    working_shapes += shapes
    if references:
        conforms, report = _execute_with_references(
            project, data, references, working_shapes
        )
    else:
        conforms, report, _ = validate(
            data, shacl_graph=working_shapes, inference="none", advanced=False,
            do_owl_imports=False, js=False, abort_on_first=False,
        )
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
