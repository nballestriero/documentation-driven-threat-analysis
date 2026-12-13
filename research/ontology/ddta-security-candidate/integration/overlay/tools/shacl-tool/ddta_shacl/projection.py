"""Translate native SHACL results into DDTA semantic evidence (SH-INT-04/05)."""
from rdflib import Graph, URIRef
from rdflib.term import Identifier

from ddta_diagnostics.evidence import SemanticEvidence, validate_evidence
from ddta_diagnostics.rdf import rdf_term

from .standard_validator import SH


def evidence_for(project: Graph, shapes: Graph, shape: URIRef,
                 focus: Identifier, path: Identifier | None,
                 value: Identifier | None, component: Identifier
                 ) -> list[SemanticEvidence]:
    """Find semantic anchors exclusively in the asserted project graph.

    Args:
        project: Captured model triples, not OWL declarations or inferred data.
        shapes: Captured verified SHACL graph.
        shape: Native sourceShape identity.
        focus: Native focusNode.
        path: Native resultPath, possibly absent or complex.
        value: Native value, possibly absent.
        component: Native sourceConstraintComponent.

    Returns:
        Exact triple evidence, missing expectation, or conservative resource
        evidence. If the focus is not observed in the project, no anchor.

    Notes:
        A node-targeted domain constraint may have no path in the report. Its
        actual targetSubjectsOf/targetObjectsOf assertions are then eligible
        semantic anchors, not inferred violations of individual triples.
        No parser, document path, range or coordinate is used here.
    """
    def triple_record(
        triple: tuple[Identifier, Identifier, Identifier], position: str,
    ) -> SemanticEvidence:
        """Encode an asserted triple as semantic evidence (SH-INT-04).

        Args:
            triple: Observed project subject, predicate and object.
            position: Semantic focus within that triple.
        Returns:
            Validated evidence preserving RDF term kinds and project role.
        Notes:
            Source coordinates are resolved later by the shared locator.
        """
        subject, predicate, obj = triple
        return validate_evidence({"kind": "triple", "graph": "project",
            "subject": rdf_term(subject), "predicate": str(predicate),
            "object": rdf_term(obj), "focus": position})

    observed = ((focus, None, None) in project or (None, None, focus) in project)
    if not observed:
        return []
    if (isinstance(path, URIRef) and value is not None
            and (focus, path, value) in project):
        return [triple_record((focus, path, value), "object")]
    if isinstance(path, URIRef) and component == SH.MinCountConstraintComponent:
        return [validate_evidence({"kind": "missing", "graph": "project",
            "subject": rdf_term(focus), "predicate": str(path),
            "description": "Required multiplicity not satisfied"})]
    # Use only targets actually satisfied by an original triple. For complex
    # paths or arbitrary SPARQL constraints, do not reconstruct a hidden path.
    if path is None:
        anchors = set()
        for predicate in shapes.objects(shape, SH.targetSubjectsOf):
            if isinstance(predicate, URIRef):
                anchors.update((t, "subject") for t in project.triples((focus, predicate, None)))
        for predicate in shapes.objects(shape, SH.targetObjectsOf):
            if isinstance(predicate, URIRef):
                anchors.update((t, "object") for t in project.triples((None, predicate, focus)))
        if value is not None and value != focus:
            matching = {t for t, pos in anchors if pos == "subject" and t[2] == value}
            if matching:
                return [triple_record(t, "object") for t in sorted(
                    matching, key=lambda t: tuple(v.n3() for v in t))]
            # A returned value that cannot be connected to an original
            # target assertion must not implicate unrelated assertions.
            anchors = set()
        if anchors:
            return [triple_record(t, pos) for t, pos in sorted(anchors,
                    key=lambda item: (tuple(v.n3() for v in item[0]), item[1]))]
    return [validate_evidence({"kind": "resource", "graph": "project",
                               "subject": rdf_term(focus)})]
