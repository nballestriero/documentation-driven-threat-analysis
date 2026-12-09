"""Adapt the existing public comparator without duplicating its semantics."""
from rdflib import URIRef
from rdflib.namespace import RDF, RDFS

from .workspace import Snapshot

FUNCTION = URIRef("https://w3id.org/ddta/core#Function")


def analyze(snapshot: Snapshot, options: dict) -> dict:
    """Compare explicitly typed functions, including declared subclasses.

    Args:
        snapshot: Complete project and knowledge contributions.
        options: Comparator options (mode and limit).

    Returns:
        Original structured results, one per selected function.

    Notes:
        No inference beyond the explicit subclass hierarchy is performed in
        function discovery. The comparator retains all semantic decisions.

    References:
        VS-ARCH-03, VS-RC-01, VS-RC-03.
    """
    from ddta_ontology.reference_comparison import compare

    project = snapshot.graph("model")
    knowledge = snapshot.graph("knowledge")
    classes = {FUNCTION}
    pending = [FUNCTION]
    while pending:
        parent = pending.pop()
        for graph in (project, knowledge):
            for child in graph.subjects(RDFS.subClassOf, parent):
                if isinstance(child, URIRef) and child not in classes:
                    classes.add(child)
                    pending.append(child)
    functions = {s for cls in classes for s in project.subjects(RDF.type, cls)
                 if isinstance(s, URIRef)}
    results = [compare(project, knowledge, function, **options)
               for function in sorted(functions)]
    return {"functions": results}
