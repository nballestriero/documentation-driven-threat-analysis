"""Immutable RDF composition and documentary provenance (TC-01–07)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Literal, Mapping

from rdflib import Graph

from ddta_rdf import Occurrence, RdfSource, RegionContribution, Triple, materialize_graph

from .document_models import DocumentRecord
from .index_models import DocumentSourceFailure
from .navigation_models import NavigationResult
from .perspective_models import DocumentPerspective, PerspectiveRole
from .relation_models import ReferenceScope
from .selection_models import DocumentSelection

ContextRole = Literal["selected", "project"] | PerspectiveRole
ContextStatus = Literal["ready", "incomplete", "unavailable"]


@dataclass(frozen=True, slots=True)
class ContextSource:
    """One selected source and its acquisition outcome, not a validity result."""

    project_path: str
    path: Path
    role: ContextRole
    record: DocumentRecord | None
    rdf: RdfSource | None
    failure: DocumentSourceFailure | None = None

    @property
    def status(self) -> ContextStatus:
        """Distinguish unavailable, incomplete and fully acquired sources."""
        if self.rdf is None:
            return "unavailable"
        return "ready" if self.rdf.complete else "incomplete"


@dataclass(frozen=True, slots=True)
class TripleOrigin:
    """A contributing source, its original region and the referenced triple.

    Region provenance remains available when term positions are unavailable.
    A repeated assertion within a region retains all its exact occurrences.
    """

    source: ContextSource
    contribution: RegionContribution
    triple: Triple

    @property
    def occurrences(self) -> tuple[Occurrence, ...]:
        """Return just the verified occurrences of this triple in the region."""
        return tuple(item for item in self.contribution.occurrences
                     if item.triple == self.triple)


@dataclass(frozen=True, slots=True)
class TurtleContext:
    """A selected RDF view, never a certificate of project conformity.

    The input selection (including excluded items, walks and their evidence)
    is retained by identity. The project-source mode has no document selection.
    Only complete RDF sources contribute to the available union. Unknown
    document coverage and RDF acquisition completeness are separate facts.
    """

    project_root: Path
    selection: DocumentSelection | DocumentPerspective | None
    scope: ReferenceScope
    sources: tuple[ContextSource, ...]
    source_failures: tuple[DocumentSourceFailure, ...]
    by_triple: Mapping[Triple, tuple[TripleOrigin, ...]]

    @property
    def rdf_complete(self) -> bool:
        """Whether every included source has a complete RDF acquisition."""
        return all(item.status == "ready" for item in self.sources)

    @property
    def unavailable(self) -> tuple[ContextSource, ...]:
        """Retain every missing or incompletely acquired selected source."""
        return tuple(item for item in self.sources if item.status != "ready")

    @property
    def walks(self) -> tuple[NavigationResult, ...]:
        """Return the original bounded selection and contextual walks."""
        if isinstance(self.selection, DocumentPerspective):
            return self.selection.selection.walks + self.selection.context_walks
        if self.selection is not None:
            return self.selection.walks
        return ()

    @property
    def available_triples(self) -> frozenset[Triple]:
        """Return the explicit available union, possibly a partial view."""
        return frozenset(self.by_triple)

    def available_graph(self) -> Graph:
        """Materialize the union of complete sources, explicitly allowing gaps."""
        return materialize_graph(self.by_triple)

    def graph(self) -> Graph:
        """Materialize the selected RDF graph; reject acquisition gaps.

        Raises:
            ValueError: At least one included source is unavailable or incomplete.
        Notes:
            Success does not establish project completeness, conformity or
            closure of the selection.
        """
        if not self.rdf_complete:
            raise ValueError("Selected RDF sources are incomplete")
        return self.available_graph()

    def origins(self, triple: Triple) -> tuple[TripleOrigin, ...]:
        """Return origins within the available union, not the entire project."""
        return self.by_triple.get(triple, ())
