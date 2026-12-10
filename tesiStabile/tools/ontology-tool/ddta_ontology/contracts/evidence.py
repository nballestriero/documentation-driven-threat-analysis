"""Convert observed RDF terms to common evidence, preserving graph role."""
from rdflib import Graph
from rdflib.term import Identifier
from ddta_diagnostics import (
    EvidenceRole, Focus, GraphRole, SemanticEvidence,
    validate_evidence,
)

from ddta_diagnostics.rdf import rdf_term

from .model import D, Path


def resource(graph: GraphRole, subject: Identifier, *,
             role: EvidenceRole = "primary") -> SemanticEvidence:
    """Identify a resource without assuming a particular assertion."""
    return validate_evidence({"kind": "resource", "graph": graph,
                              "subject": rdf_term(subject), "role": role})


def triple(graph: GraphRole, subject: Identifier, predicate: Identifier,
           obj: Identifier, *, focus: Focus = "object",
           role: EvidenceRole = "primary", description: str = "") -> SemanticEvidence:
    """Identify an observed assertion and its relevant term."""
    item: SemanticEvidence = {"kind": "triple", "graph": graph,
                             "subject": rdf_term(subject), "predicate": str(predicate),
                             "object": rdf_term(obj), "focus": focus, "role": role}
    if description:
        item["description"] = description
    return validate_evidence(item)


def missing(graph: GraphRole, subject: Identifier,
            predicate: Identifier, *, description: str = "") -> SemanticEvidence:
    """Anchor an expected correspondence at its declaring resource."""
    item: SemanticEvidence = {"kind": "missing", "graph": graph,
                             "subject": rdf_term(subject), "predicate": str(predicate)}
    if description:
        item["description"] = description
    return validate_evidence(item)


def assertions(graph: Graph, role: GraphRole, subject: Identifier,
               predicate: Identifier, *, description: str = "") -> list[SemanticEvidence]:
    """Retain actual RDF terms, including every value of a multi-valued property."""
    values = sorted(graph.objects(subject, predicate), key=lambda x: (str(x), x.n3()))
    return [triple(role, subject, predicate, obj, description=description) for obj in values]


def path_anchor(root: Identifier | None, path: Path) -> SemanticEvidence:
    """Anchor a concrete path at its final asserted containment edge."""
    if len(path) > 1:
        return triple("project", path[-2], D.hasSubContractElement, path[-1])
    if root is not None:
        return triple("project", root, D.hasContractElement, path[-1])
    return resource("project", path[-1])
