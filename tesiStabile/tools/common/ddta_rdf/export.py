"""Standalone Turtle serialization of captured RDF (RDF-E01–03)."""
from collections.abc import Iterable

from rdflib import BNode, Graph
from rdflib.compare import isomorphic, to_canonical_graph

from .models import materialize_graph
from .parser import Triple


class RdfExportError(ValueError):
    """Turtle serialization could not preserve the input RDF assertions."""


def _bind_namespaces(graph: Graph, bindings: Iterable[tuple[str, str]]) -> None:
    """Assign effective source aliases without depending on source order.

    Args:
        graph: Detached graph with no preinstalled namespace bindings.
        bindings: Effective prefixes and expanded namespace IRIs.

    Notes:
        RDF-E03: the lexically first (prefix, namespace) pair wins.
        Keep one alias per namespace. Reserve all explicitly offered aliases
        before allocating suffixes so a collision cannot steal another alias.
        The empty prefix is supported; its collision suffix starts at ns_2.
    """
    pairs = sorted(set(bindings))
    reserved = {prefix for prefix, _ in pairs}
    used: set[str] = set()
    namespaces: set[str] = set()
    for prefix, namespace in pairs:
        if namespace in namespaces:
            continue
        alias = prefix
        serial = 2
        while alias in used or (alias != prefix and alias in reserved):
            alias = f"{prefix or 'ns'}_{serial}"
            serial += 1
        graph.bind(alias, namespace, override=False)
        used.add(alias)
        namespaces.add(namespace)


def serialize_turtle(
    triples: Iterable[Triple], *,
    namespace_bindings: Iterable[tuple[str, str]] = (),
) -> str:
    """Serialize a detached RDF graph to verified Turtle text without writing.

    Args:
        triples: RDF assertions with resolved IRIs and scoped blank nodes.
        namespace_bindings: Optional effective bindings from acquired regions.
            They affect presentation only, never interpretation of the terms.

    Returns:
        Standalone Turtle text grouped by RDFLib, with deterministic aliases.

    Raises:
        RdfExportError: Serialization fails or the generated text does not
            round-trip to an isomorphic graph using the current RDFLib parser.

    Notes:
        RDF-E01–03: canonicalize blank nodes only in the detached export
        graph, not in the original terms or occurrence records. Stable text
        is qualified for the installed RDFLib version, not a byte-level
        interchange contract. Round-trip verification reads only the
        generated text; no original document or external source is loaded.
    """
    try:
        original = materialize_graph(triples)
        canonical = (
            to_canonical_graph(original)
            if any(isinstance(term, BNode) for triple in original
                   for term in triple)
            else original
        )
        graph = Graph(bind_namespaces="none")
        _bind_namespaces(graph, namespace_bindings)
        for triple in sorted(canonical, key=lambda t: tuple(x.n3() for x in t)):
            graph.add(triple)
        text = graph.serialize(format="turtle")
        restored = Graph().parse(data=text, format="turtle",
                                 publicID="https://ddta.invalid/export.ttl")
        equivalent = isomorphic(restored, original)
    except Exception as exc:
        raise RdfExportError(f"Turtle export failed: {exc}") from exc
    if not equivalent:
        raise RdfExportError("Turtle export would change the RDF graph")
    return text
