"""Extract explicit ontology vocabulary without inference (VOC-REG-01–05)."""

from dataclasses import dataclass
from hashlib import sha256
from types import MappingProxyType
from typing import Iterable, Mapping
import re

from rdflib import BNode, Graph, URIRef
from rdflib.compare import to_canonical_graph
from rdflib.namespace import OWL, RDF, RDFS
from rdflib.term import Identifier


CATEGORIES = {
    OWL.Class: 'class', RDFS.Class: 'class',
    OWL.ObjectProperty: 'object-property',
    OWL.DatatypeProperty: 'datatype-property',
    OWL.AnnotationProperty: 'annotation-property',
    RDF.Property: 'property', OWL.NamedIndividual: 'individual',
    RDFS.Datatype: 'datatype',
}
FIELDS = {
    'types': RDF.type, 'domains': RDFS.domain, 'ranges': RDFS.range,
    'superclasses': RDFS.subClassOf, 'superproperties': RDFS.subPropertyOf,
    'labels': RDFS.label, 'comments': RDFS.comment,
}


@dataclass(frozen=True)
class OntologySource:
    """Explicit module identity, source locator and caller-owned RDF graph."""

    module: str
    document: str
    graph: Graph


def _scoped_graph(source: OntologySource) -> Graph:
    """Canonicalize anonymous nodes and isolate each source's identity.

    Args:
        source: One explicitly identified ontology graph.
    Returns:
        Independent graph with deterministic, module-scoped blank nodes.
    Notes:
        IDs are stable for identical graph content, not arbitrary revisions.
    """
    canonical = to_canonical_graph(source.graph)
    scope = sha256(source.module.encode('utf-8')).hexdigest()
    graph = Graph()
    for triple in canonical:
        graph.add(tuple(BNode(scope + '_' + str(t)) if isinstance(t, BNode)
                        else t for t in triple))
    return graph


@dataclass(frozen=True)
class Term:
    """Declared named term with categories and source module, not inferred type."""

    iri: str
    module: str
    document: str
    categories: tuple[str, ...]

    @property
    def local_name(self) -> str:
        """Return display name; never use it as identity."""
        return re.split(r'[#/:]', self.iri)[-1] or self.iri


@dataclass(frozen=True)
class Registry:
    """Immutable available vocabulary and explicit module view (VOC-REG-02)."""

    documents: Mapping[str, str]
    declarations: tuple[Term, ...]
    triples: Mapping[str, tuple[tuple[Identifier, Identifier, Identifier], ...]]
    active_modules: tuple[str, ...]

    def select_modules(self, modules: Iterable[str]) -> 'Registry':
        """Return a new view without changing available vocabulary.

        Args:
            modules: Explicit module identifiers, including desired dependencies.
        Returns:
            Registry view with selected modules.
        Raises:
            ValueError: Unknown module identifier.
        """
        selected = tuple(sorted(set(modules)))
        if set(selected) - self.documents.keys():
            raise ValueError('Unknown modules: ' + ', '.join(
                sorted(set(selected) - self.documents.keys())))
        return Registry(self.documents, self.declarations, self.triples, selected)

    def lookup(self, iri: str, *, active_only: bool = True) -> tuple[Term, ...]:
        """Return exact IRI declarations, optionally including inactive modules."""
        return tuple(t for t in self.declarations if t.iri == iri and
                     (not active_only or t.module in self.active_modules))

    def search(self, fragment: str = '', *, active_only: bool = True,
               category: str | None = None) -> tuple[Term, ...]:
        """Return stable local-name matches; category is an explicit declaration."""
        return tuple(t for t in self.declarations if
                     (not active_only or t.module in self.active_modules) and
                     fragment.casefold() in t.local_name.casefold() and
                     (category is None or category in t.categories))

    def graph(self, *, active_only: bool = True) -> Graph:
        """Return independent graph preserving full RDF expressions and imports."""
        result = Graph()
        for module, triples in self.triples.items():
            if not active_only or module in self.active_modules:
                for triple in triples:
                    result.add(triple)
        return result

    def report(self) -> dict:
        """Return JSON-ready catalog; RDF terms use N3, not lossy strings.

        Notes:
            Metadata includes active contributions only for the active view.
            Full source triples retain anonymous expression structure and provenance.
        """
        sources = []
        for module, triples in self.triples.items():
            graph = Graph()
            for triple in triples:
                graph.add(triple)
            terms = []
            for term in self.declarations:
                if term.module != module:
                    continue
                entry = {'iri': term.iri, 'localName': term.local_name,
                         'categories': list(term.categories)}
                for field, predicate in FIELDS.items():
                    entry[field] = sorted(o.n3() for o in graph.objects(
                        URIRef(term.iri), predicate))
                terms.append(entry)
            sources.append({'module': module, 'document': self.documents[module],
                            'active': module in self.active_modules,
                            'ontologies': sorted(str(s) for s in graph.subjects(
                                RDF.type, OWL.Ontology) if isinstance(s, URIRef)),
                            'imports': sorted({o.n3() for o in graph.objects(
                                None, OWL.imports)}), 'terms': terms,
                            'triples': sorted([t.n3() for t in triple]
                                              for triple in triples)})
        return {'schemaVersion': 1, 'activeModules': list(self.active_modules),
                'availableCount': len({t.iri for t in self.declarations}),
                'activeCount': len({t.iri for t in self.search()}),
                'sources': sources}


def load_vocabulary(sources: Iterable[OntologySource]) -> Registry:
    """Build available vocabulary from explicit declarations (VOC-REG-01).

    Args:
        sources: One graph per explicitly identified module.
    Returns:
        Immutable registry with no modules implicitly activated.
    Raises:
        ValueError: Empty input, invalid or duplicate module identity.
    Notes:
        No imports are fetched or automatically selected. No domain/range inference.
    """
    documents = {}
    triples = {}
    terms = []
    for source in sorted(sources, key=lambda s: s.module):
        if not re.fullmatch(r'[a-z][a-z0-9_-]*', source.module):
            raise ValueError('Invalid module: ' + source.module)
        if source.module in documents:
            raise ValueError('Duplicate module: ' + source.module)
        graph = _scoped_graph(source)
        documents[source.module] = source.document
        triples[source.module] = tuple(sorted(graph, key=lambda t: tuple(
            v.n3() for v in t)))
        declared = {}
        for subject, kind in graph.subject_objects(RDF.type):
            if isinstance(subject, URIRef) and kind in CATEGORIES:
                declared.setdefault(str(subject), set()).add(CATEGORIES[kind])
        terms.extend(Term(iri, source.module, source.document, tuple(sorted(kinds)))
                     for iri, kinds in sorted(declared.items()))
    if not documents:
        raise ValueError('No ontology sources')
    return Registry(MappingProxyType(documents), tuple(terms),
                    MappingProxyType(triples), ())
