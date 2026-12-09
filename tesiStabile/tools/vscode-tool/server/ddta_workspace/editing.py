"""Conservative ontology-based completion, independent of LSP and Contracts.

References: VS-EDIT-01–04. Suggestions are candidates, not validation results.
"""
from dataclasses import dataclass
import re
from pathlib import Path

from rdflib import Graph, URIRef
from rdflib.namespace import OWL, RDF, RDFS
from rdflib.term import Identifier

from .workspace import ProjectIndex

# A bounded lexical subset for incomplete, flat Turtle statements. Strings and
# IRIs are consumed as single tokens so their punctuation cannot change state.
_TOKEN = re.compile(
    r'\s+|#[^\n]*|<[^<>\n]*>|"""[\s\S]*?"""|\'\'\'[\s\S]*?\'\'\'|'
    r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|'
    r'@prefix\b|PREFIX\b|(?:[A-Za-z_][\w-]*)?:[\w-]*'
    r'(?:\.[\w-]+)*|[.;,\[\]()]|[^\s.;,\[\]()]+', re.IGNORECASE
)
_QNAME = re.compile(r'(?:[A-Za-z_][\w-]*)?:[\w-]*(?:\.[\w-]+)*\Z')


@dataclass(frozen=True)
class Suggestion:
    """One explicit candidate and the character interval to replace."""

    iri: str
    text: str
    kind: str
    start: int
    end: int
    detail: str


@dataclass(frozen=True)
class CursorContext:
    """Recognized position in a flat Turtle statement."""

    kind: str
    subject: URIRef | None
    predicate: URIRef | None
    types: tuple[URIRef, ...]
    fragment: str
    start: int
    end: int
    prefixes: dict[str, str]


def _resolve(token: str, prefixes: dict[str, str]) -> URIRef | None:
    """Resolve absolute IRIs or declared simple prefixed names only."""
    if token == 'a':
        return RDF.type
    if token.startswith('<') and token.endswith('>') and ':' in token:
        return URIRef(token[1:-1])
    if _QNAME.fullmatch(token):
        prefix, local = token.split(':', 1)
        if prefix in prefixes:
            return URIRef(prefixes[prefix] + local)
    return None


def _tokens(text: str) -> list[re.Match]:
    """Retain significant lexical tokens, omitting whitespace and comments."""
    return [m for m in _TOKEN.finditer(text)
            if not m.group().isspace() and not m.group().startswith('#')]


def _prefixes(text: str) -> dict[str, str]:
    """Read explicit prefix declarations without interpreting comments/strings."""
    tokens = [m.group() for m in _tokens(text)]
    result: dict[str, str] = {}
    for i, token in enumerate(tokens[:-2]):
        if token.lower() in {'@prefix', 'prefix'}:
            name, iri = tokens[i + 1:i + 3]
            if _QNAME.fullmatch(name) and name.endswith(':') and iri.startswith('<'):
                result[name[:-1]] = iri[1:-1]
    return result


def cursor_context(text: str, offset: int) -> CursorContext | None:
    """Recognize class, predicate or object completion in a partial statement.

    Args:
        text: Current buffer, which need not parse as Turtle.
        offset: Zero-based Python character offset, not an LSP UTF-16 position.

    Returns:
        Context for the supported lexical subset, or None if uncertain.

    Notes:
        Nested blank nodes, collections, BASE, complex escapes and literal
        completions are deliberately not interpreted. No recovery triples are
        inserted into the semantic project graph.

    References:
        VS-EDIT-01–03.
    """
    if not 0 <= offset <= len(text):
        raise ValueError('Offset outside document')
    prefixes = _prefixes(text)
    matches = list(_TOKEN.finditer(text))
    fragment = ''
    start = end = offset
    for match in matches:
        token = match.group()
        if match.start() <= offset < match.end():
            if token.startswith(('#', '"', "'", '<')):
                return None
        if match.start() < offset <= match.end() and not token.isspace():
            if _QNAME.fullmatch(token) or re.fullmatch(r'[A-Za-z_][\w-]*', token):
                fragment = text[match.start():offset]
                start, end = match.start(), match.end()
            elif token.startswith(('#', '"', "'")):
                return None
    significant = [m.group() for m in _tokens(text[:start])]
    # Prefix directives with a terminal dot are naturally outside the current
    # statement. SPARQL-style PREFIX directives have no dot.
    while significant and significant[0].lower() in {'prefix', '@prefix'}:
        if len(significant) < 3:
            return None
        significant = significant[3:]
        if significant and significant[0] == '.':
            significant = significant[1:]
    boundary = max((i for i, t in enumerate(significant) if t == '.'), default=-1)
    tokens = significant[boundary + 1:]
    if not tokens or any(t in {'[', ']', '(', ')'} for t in tokens):
        return None
    subject = _resolve(tokens[0], prefixes)
    if subject is None:
        return None
    predicate = None
    types: set[URIRef] = set()
    state = 'predicate'
    for token in tokens[1:]:
        if state == 'predicate':
            predicate = _resolve(token, prefixes)
            if predicate is None:
                return None
            state = 'object'
        elif state == 'object':
            obj = _resolve(token, prefixes)
            if obj is None:
                return None
            if predicate == RDF.type:
                types.add(obj)
            state = 'separator'
        elif token == ';':
            state = 'predicate'
            predicate = None
        elif token == ',':
            state = 'object'
        else:
            return None
    if state == 'separator':
        return None
    kind = 'class' if state == 'object' and predicate == RDF.type else state
    return CursorContext(kind, subject, predicate, tuple(sorted(types)),
                         fragment, start, end, prefixes)


class EditingService:
    """Reuse a schema and a revision-keyed view of explicit project assertions.

    Args:
        index: Shared project index, maintained by the caller.
        schema: Explicitly selected OWL vocabulary graph; copied on construction.

    Notes:
        The view refreshes lazily once per index revision. It does not parse
        files or invoke engines. Missing/unsupported type evidence yields no
        contextual suggestions. Named classes and simple union expressions are
        supported; OWL reasoning and SHACL validation remain separate services.
    """

    def __init__(self, index: ProjectIndex, schema: Graph):
        self.index = index
        self.schema = Graph()
        for triple in schema:
            self.schema.add(triple)
        self._revision = -1
        self._graph = Graph()
        self._entities: set[URIRef] = set()
        self._view_builds = 0

    @property
    def view_builds(self) -> int:
        """Number of materialized editing views (for reproducible tests)."""
        return self._view_builds

    def _refresh(self) -> None:
        """Build a view once per revision, using valid contributions only."""
        if self._revision == self.index.revision:
            return
        self._graph = Graph()
        self._entities = set()
        for triple in self.schema:
            self._graph.add(triple)
        for doc in self.index.documents.values():
            for triple in doc.triples:
                self._graph.add(triple)
                if isinstance(triple[0], URIRef):
                    self._entities.add(triple[0])
        self._revision = self.index.revision
        self._view_builds += 1

    def _ancestors(self, cls: URIRef) -> set[URIRef]:
        """Compute cycle-safe named superclass closure."""
        seen = {cls}
        pending = [cls]
        while pending:
            for parent in self._graph.objects(pending.pop(), RDFS.subClassOf):
                if isinstance(parent, URIRef) and parent not in seen:
                    seen.add(parent)
                    pending.append(parent)
        return seen

    def _matches(self, types: set[URIRef], constraint: Identifier) -> bool:
        """Match a named class or a well-formed explicit union of named classes."""
        if isinstance(constraint, URIRef):
            return constraint in types
        heads = list(self._graph.objects(constraint, OWL.unionOf))
        if len(heads) != 1:
            return False
        node = heads[0]
        seen = set()
        members = []
        while node != RDF.nil:
            if node in seen:
                return False
            seen.add(node)
            first = list(self._graph.objects(node, RDF.first))
            rest = list(self._graph.objects(node, RDF.rest))
            if len(first) != 1 or len(rest) != 1 or not isinstance(first[0], URIRef):
                return False
            members.append(first[0])
            node = rest[0]
        return any(member in types for member in members)

    def _types(self, entity: URIRef) -> set[URIRef]:
        """Return explicitly asserted types and their named ancestors."""
        return {parent for cls in self._graph.objects(entity, RDF.type)
                if isinstance(cls, URIRef) for parent in self._ancestors(cls)}

    def _description(self, iri: URIRef) -> str:
        """Prefer Italian comments, then English, then other labels or IRI."""
        for predicate in (RDFS.comment, RDFS.label):
            values = list(self._graph.objects(iri, predicate))
            if values:
                return str(sorted(values, key=lambda x: (
                    {'it': 0, 'en': 1}.get(getattr(x, 'language', None), 2), str(x)
                ))[0])
        return str(iri)

    @staticmethod
    def _render(iri: URIRef, prefixes: dict[str, str]) -> str:
        """Use only declared prefixes, otherwise an absolute IRI."""
        for prefix, namespace in sorted(prefixes.items(), key=lambda p: (-len(p[1]), p[0])):
            if str(iri).startswith(namespace):
                candidate = prefix + ':' + str(iri)[len(namespace):]
                if _QNAME.fullmatch(candidate):
                    return candidate
        return '<' + str(iri) + '>'

    def complete(self, path: Path, text: str, offset: int) -> list[Suggestion]:
        """Return compatible candidates for the current text and cursor.

        Args:
            path: Document path, used to prioritize local identities.
            text: Current buffer (possibly syntactically incomplete).
            offset: Python character offset.

        Returns:
            Ordered candidates with replacement ranges. No source modification.

        References:
            VS-EDIT-01–04.
        """
        context = cursor_context(text, offset)
        if context is None:
            return []
        self._refresh()
        if context.kind == 'class':
            candidates = {c for kind in (OWL.Class, RDFS.Class)
                          for c in self._graph.subjects(RDF.type, kind)
                          if isinstance(c, URIRef)}
        elif context.kind == 'predicate':
            types = self._types(context.subject) | {
                parent for cls in context.types for parent in self._ancestors(cls)}
            candidates = set()
            for kind in (OWL.ObjectProperty, OWL.DatatypeProperty, RDF.Property):
                for prop in self._graph.subjects(RDF.type, kind):
                    domains = list(self._graph.objects(prop, RDFS.domain))
                    # Multiple domain assertions mean intersection, not union.
                    if isinstance(prop, URIRef) and domains and all(
                        self._matches(types, domain) for domain in domains
                    ):
                        candidates.add(prop)
        else:
            if (context.predicate, RDF.type, OWL.DatatypeProperty) in self._graph:
                return []
            ranges = list(self._graph.objects(context.predicate, RDFS.range))
            candidates = {iri for iri in self._entities if ranges and all(
                self._matches(self._types(iri), constraint) for constraint in ranges)}
        result = []
        for iri in candidates:
            rendered = self._render(iri, context.prefixes)
            if context.fragment and not rendered.startswith(context.fragment):
                # A nonpreferred alias may nevertheless be the one being typed.
                prefix = context.fragment.split(':', 1)[0]
                namespace = context.prefixes.get(prefix)
                if namespace and str(iri).startswith(namespace):
                    rendered = prefix + ':' + str(iri)[len(namespace):]
                if not rendered.startswith(context.fragment) or not _QNAME.fullmatch(rendered):
                    continue
            result.append(Suggestion(str(iri), rendered, context.kind,
                                     context.start, context.end, self._description(iri)))
        path = path.resolve()
        return sorted(result, key=lambda item: (
            path not in self.index.locations(URIRef(item.iri)), item.text, item.iri))

    def hover(self, text: str, offset: int) -> str | None:
        """Return an explicit vocabulary description for a token under the cursor."""
        if not 0 <= offset <= len(text):
            raise ValueError('Offset outside document')
        self._refresh()
        for match in _tokens(text):
            if match.start() <= offset < match.end():
                iri = _resolve(match.group(), _prefixes(text))
                if iri is not None and any(self._graph.triples((iri, None, None))):
                    return self._description(iri)
        return None
