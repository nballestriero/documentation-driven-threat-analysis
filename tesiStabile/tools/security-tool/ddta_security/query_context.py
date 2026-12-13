"""Expose the captured RDF roles as local named graphs (SE-L06/13).

Materialization remains the responsibility of the existing Patterns service.
No RDF triples are changed or attributed to a different source role.
"""
from rdflib import Dataset, Graph

from .semantics import KNOWLEDGE_GRAPH, PROJECT_GRAPH


def query_dataset(project_view: Graph, knowledge: Graph) -> Dataset:
    """Build an independent local dataset for the selected SPARQL profile.

    Args:
        project_view: Materialized project graph, including project inferences.
        knowledge: Captured ontology and specialist reference graph.

    Returns:
        Dataset with the two fixed named graphs and an empty default graph.

    Notes:
        A knowledge declaration never appears in the project graph merely
        because both graphs are available to a query. Graph names are transport
        identifiers, not additions to the DDTA ontologies.
    """
    dataset = Dataset(default_union=False)
    for identifier, source in ((PROJECT_GRAPH, project_view),
                               (KNOWLEDGE_GRAPH, knowledge)):
        target = dataset.graph(identifier)
        for triple in source:
            target.add(triple)
    return dataset
