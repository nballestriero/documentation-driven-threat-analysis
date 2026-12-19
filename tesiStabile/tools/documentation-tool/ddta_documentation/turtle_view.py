"""Documentary projection of local RDF views and standalone export."""
from __future__ import annotations

from dataclasses import dataclass

from rdflib import Graph

from ddta_rdf import Triple, materialize_graph, select_triples, serialize_turtle

from .turtle_context_models import TripleOrigin, TurtleContext


@dataclass(frozen=True, slots=True)
class TurtleView:
    """Immutable subset of a captured context, carrying its original evidence."""

    context: TurtleContext
    triples: frozenset[Triple]
    query: str | None
    allow_partial: bool = False

    def __post_init__(self) -> None:
        """Reject acquisition gaps without express opt-in and foreign assertions."""
        if not self.allow_partial and not self.context.rdf_complete:
            raise ValueError("Selected RDF sources are incomplete")
        if not isinstance(self.triples, frozenset):
            raise TypeError("Expected immutable RDF triples")
        if not self.triples <= self.context.available_triples:
            raise ValueError("View contains triples outside the original context")

    def graph(self) -> Graph:
        """Return a fresh mutable graph of just this immutable view."""
        return materialize_graph(self.triples)

    def origins(self, triple: Triple) -> tuple[TripleOrigin, ...]:
        """Return original assertion origins only for a retained triple."""
        return self.context.origins(triple) if triple in self.triples else ()


def select_turtle_view(
    context: TurtleContext, query: str | None = None, *,
    allow_partial: bool = False,
) -> TurtleView:
    """Project all or a query-selected subset of a captured RDF context.

    Args:
        context: Immutable composition from the same document revisions.
        query: Optional explicit local CONSTRUCT; None selects the whole union.
        allow_partial: Explicitly accept the available union despite incomplete
            included sources; coverage evidence remains in the context.
    Returns:
        A view retaining the original context, query and assertion provenance.
    Raises:
        ValueError: Incomplete context without opt-in or invalid query.
    Notes:
        No document selection, parsing of source files or validation is repeated.
        Query provenance is assertion provenance, not a proof of query matches.
    """
    if not allow_partial and not context.rdf_complete:
        raise ValueError("Selected RDF sources are incomplete")
    triples = context.available_triples
    if query is not None:
        triples = select_triples(triples, query)
    return TurtleView(context, triples, query, allow_partial)


def export_turtle_view(view: TurtleView) -> str:
    """Serialize exactly the captured view, not its surrounding context.

    The caller owns any destination file and the presentation of coverage
    and provenance. The TTL contains only the view's RDF statements.
    """
    bindings = {
        binding
        for triple in view.triples
        for origin in view.origins(triple)
        for binding in origin.contribution.namespace_bindings
    }
    return serialize_turtle(view.triples, namespace_bindings=bindings)
