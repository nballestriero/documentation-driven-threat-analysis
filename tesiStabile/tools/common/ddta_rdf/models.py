"""Immutable RDF source contributions (RDF-02 through RDF-05)."""
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from rdflib import Graph

from ddta_markdown import MarkdownDocument

from .parser import Occurrence, ParseIssue, Triple
from .regions import TurtleRegion


def materialize_graph(triples: Iterable[Triple]) -> Graph:
    """Return an independent RDF graph without inference or loading sources."""
    graph = Graph()
    for triple in triples:
        graph.add(triple)
    return graph


@dataclass(frozen=True)
class RegionContribution:
    """One exact original region and its independent RDF parse result.

    Editing triples are never part of the closed semantic contribution.
    A positional adapter failure does not invalidate successfully parsed RDF.
    """
    region: TurtleRegion
    triples: frozenset[Triple] = frozenset()
    occurrences: tuple[Occurrence, ...] = ()
    errors: tuple[str, ...] = ()
    location_error: str | None = None
    editing_triples: frozenset[Triple] = frozenset()
    parse_issue: ParseIssue | None = None
    # Effective, region-local bindings; presentation metadata (RDF-E03).
    namespace_bindings: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class RdfSource:
    """One original source revision, including per-region RDF provenance.

    The caller supplies the original absolute path; no file is opened here.
    Markdown is the exact acquired snapshot, not an independently parsed copy.
    """
    path: Path
    text: str
    markdown: MarkdownDocument | None
    contributions: tuple[RegionContribution, ...]
    extraction_error: str | None = None

    @property
    def error(self) -> str | None:
        """Return region errors in source order, or the extraction failure."""
        if self.extraction_error is not None:
            return self.extraction_error
        return '\n'.join(f'Turtle block {i}: {error}'
                         for i, item in enumerate(self.contributions, 1)
                         for error in item.errors) or None

    @property
    def complete(self) -> bool:
        """Indicate acquisition completeness, not semantic conformity."""
        return self.error is None

    @property
    def closed_triples(self) -> frozenset[Triple]:
        """Return valid closed-region triples, possibly a partial source."""
        return frozenset(t for item in self.contributions for t in item.triples)

    @property
    def editing_triples(self) -> frozenset[Triple]:
        """Return recovered editing-only triples, never for semantic analysis."""
        return frozenset(t for item in self.contributions
                         for t in item.editing_triples)

    def graph(self) -> Graph:
        """Materialize complete source RDF, rejecting incomplete sources."""
        if not self.complete:
            raise ValueError(f'Incomplete RDF source: {self.path}')
        return materialize_graph(self.closed_triples)

    def origins(self, triple: Triple) -> tuple[RegionContribution, ...]:
        """Find all contributing regions of a triple in a complete source.

        Regions without precise term locations still establish provenance.
        """
        if not self.complete:
            raise ValueError(f'Incomplete RDF source: {self.path}')
        return tuple(item for item in self.contributions if triple in item.triples)
