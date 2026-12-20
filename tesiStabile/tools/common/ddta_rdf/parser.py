"""Positional RDFLib adapter and immutable occurrence records (VS-LOC-01/03)."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import re

from rdflib import BNode, Graph, Literal, URIRef
from rdflib.compare import to_canonical_graph
from rdflib.term import Identifier
from rdflib.plugins.parsers.notation3 import BadSyntax, RDFSink, SinkParser
from .regions import TurtleRegion

Span = tuple[int, int]
Triple = tuple[Identifier, Identifier, Identifier]


@dataclass(frozen=True)
class Occurrence:
    """One explicit triple and its three source intervals."""
    triple: Triple
    subject: Span
    predicate: Span
    object: Span


@dataclass(frozen=True)
class ParseIssue:
    """Verified parser position and reason in original document offsets."""

    span: Span
    reason: str


def parse_issue(error: Exception, region: TurtleRegion) -> ParseIssue | None:
    """Adapt RDFLib BadSyntax to a verified document interval (VS-DOC-03).

    Args:
        error: Exception from the strict RDFLib parse of this region.
        region: Exact contiguous text submitted to the parser.

    Returns:
        A parser-backed location, or None if the exception contract cannot
        be verified. No lexical search or inferred error position is used.

    Notes:
        RDFLib 7.5/7.6 BadSyntax retains the constructor arguments, including
        the original Unicode string and its Python character index. Its
        private byte string is NOT the coordinate system of that index.
        The compatibility boundary is here, not in the workspace or LSP.
        A single source character is highlighted; EOF and line endings
        retain a zero-width position rather than highlighting another token.
    """
    if not isinstance(error, BadSyntax) or len(error.args) != 5:
        return None
    _, line, source, index, reason = error.args
    if (not isinstance(source, str) or source != region.text
            or type(index) is not int or not 0 <= index <= len(source)
            or type(line) is not int or line != source.count('\n', 0, index)
            or not isinstance(reason, str) or not reason.strip()):
        return None
    # LSP cannot address the interior of a CRLF terminator. Do not invent
    # a coordinate if the reported offset lies between CR and LF.
    if 0 < index < len(source) and source[index - 1:index + 1] == '\r\n':
        return None
    end = index
    if index < len(source) and source[index] not in '\r\n':
        end += 1
    return ParseIssue((region.original(index), region.original(end)), reason)


class IncompleteRegion(ValueError):
    """Strict parse failure with independently verified editing-only triples."""

    def __init__(self, error: Exception, editing_triples: frozenset[Triple],
                 issue: ParseIssue | None = None) -> None:
        """Preserve valid editing-prefix triples after a parser error.

        Args:
            error: Original parsing exception.
            editing_triples: Frozen triples from the accepted editing prefix.
            issue: Verified parser location, if available.
        Notes:
            Partial editing data is not a complete analysis graph.
        """
        super().__init__(str(error))
        self.editing_triples = editing_triples
        self.issue = issue


class LocatedParser(SinkParser):
    """Observe RDFLib productions rather than implement Turtle grammar.

    Notes:
        Adapter to RDFLib internals. Complex anonymous property
        lists and collections are parsed normally but not localized precisely.
    """

    def __init__(self, graph: Graph, base: str) -> None:
        """Attach source-location tracking to the RDFLib Turtle parser.

        Args:
            graph: Graph populated by the RDF sink during parsing.
            base: Base URI for relative Turtle identifiers.
        Notes:
            VS-LOC-01/04: record spans while the actual parser consumes
            statements; do not reconstruct triples from textual labels.
        """
        super().__init__(RDFSink(graph), baseURI=base, turtle=True)
        self.occurrences: list[Occurrence] = []
        self.depth = 0
        self.complex = False
        self.active = False
        self.subject_span: Span | None = None
        self.predicate_span: Span | None = None
        self.objects: list[Span] = []
        self.reading_objects = False
        self.completed_prefix = 0

    def directiveOrStatement(self, text: str, i: int) -> int:
        """Remember a completed top-level Turtle statement boundary.

        Use RDFLib's grammar, not punctuation scanning. A failed production
        may already have emitted triples; those never enter the editing view.
        References: VS-EDIT-02/03, VS-DOC-03.
        """
        end = super().directiveOrStatement(text, i)
        if end > i and text[end - 1] == '.':
            self.completed_prefix = end
        return end

    def start(self, text: str, i: int) -> int:
        """Find token start without changing the parser's line counters."""
        lines, start = self.lines, self.startOfLine
        try:
            return self.skipSpace(text, i)
        finally:
            self.lines, self.startOfLine = lines, start

    def statement(self, text: str, i: int) -> int:
        """Track one statement; discard uncertain complex locations."""
        before = len(self.occurrences)
        self.complex = False
        self.subject_span = None
        self.active = True
        try:
            return super().statement(text, i)
        finally:
            self.active = False
            if self.complex:
                del self.occurrences[before:]

    def property_list(self, text: str, i: int, subj: Identifier) -> int:
        """Track nesting of property lists."""
        self.depth += 1
        if self.depth > 1:
            self.complex = True
        try:
            return super().property_list(text, i, subj)
        finally:
            self.depth -= 1

    def object(self, text: str, i: int, res: list) -> int:
        """Capture the exact interval consumed by a term production."""
        start = self.start(text, i)
        if self.active and start >= 0 and text[start] in '[(':
            self.complex = True
        end = super().object(text, i, res)
        if self.active and not self.complex and end >= 0:
            if self.depth == 0:
                self.subject_span = (start, end)
            elif self.depth == 1 and self.reading_objects:
                self.objects.append((start, end))
        return end

    def verb(self, text: str, i: int, res: list) -> int:
        """Capture the property token, including the RDF type abbreviation."""
        start = self.start(text, i)
        end = super().verb(text, i, res)
        if self.active and self.depth == 1 and end >= 0:
            self.predicate_span = (start, end)
        return end

    def objectList(self, text: str, i: int, res: list) -> int:
        """Capture each object separately for comma-separated statements."""
        self.objects = []
        self.reading_objects = True
        try:
            return super().objectList(text, i, res)
        finally:
            self.reading_objects = False

    def makeStatement(self, quadruple: tuple) -> None:
        """Record normalized RDF terms and retain ordinary graph emission."""
        super().makeStatement(quadruple)
        if not self.active or self.complex or self.depth != 1:
            return
        if self.subject_span is None or self.predicate_span is None or not self.objects:
            self.complex = True
            return
        f, p, s, o = quadruple
        triple = tuple(self._store.normalise(f, term) for term in (s, p, o))
        self.occurrences.append(Occurrence(triple, self.subject_span,
                                           self.predicate_span, self.objects.pop(0)))


def parse_region(path: Path, region: TurtleRegion) -> tuple[Graph, tuple[Occurrence, ...], str | None]:
    """Parse one region and preserve positions from the very same RDF graph.

    Args:
        path: Original document, providing the base URI.
        region: Contiguous Turtle text and its source offsets.

    Returns:
        RDF graph, verified occurrences in document coordinates, and optional
        positional-adapter failure (without invalidating valid Turtle).

    Notes:
        Fallback uses the standard parser and deliberately has no positions.
        Invalid Turtle raises IncompleteRegion; its verified prefix is for
        editing alone, not the semantic graph or source positions.
        Anonymous complex statements are parsed normally but have no spans.
        References: VS-LOC-01 through VS-LOC-05, VS-LOC-08.
    """
    # DOC-05C: retain only the effective bindings of this region.
    graph = Graph(bind_namespaces="none")
    parser = None
    try:
        parser = LocatedParser(graph, graph.absolutize(path.as_uri()))
        parser.loadBuf(region.text)
        for prefix, namespace in parser._bindings.items():
            graph.bind(prefix, namespace)
        result = []
        for item in parser.occurrences:
            if item.triple not in graph:
                raise ValueError("Occurrence does not belong to parsed graph")
            def mapped(span: Span) -> Span:
                """Map exact relative offsets into the original document."""
                if not 0 <= span[0] < span[1] <= len(region.text):
                    raise ValueError("Invalid occurrence interval")
                return (region.original(span[0]), region.original(span[1]))
            result.append(Occurrence(item.triple, mapped(item.subject),
                                     mapped(item.predicate), mapped(item.object)))
        return graph, tuple(result), None
    except Exception as error:
        # Distinguish invalid Turtle from an incompatible positional adapter.
        # Use a new graph, never any partially emitted triples or positions.
        try:
            graph = Graph(bind_namespaces="none").parse(
                data=region.text, format="turtle", publicID=path.as_uri()
            )
        except Exception as syntax_error:
            # Reparse only a verified prefix of the CURRENT text. Never retain
            # the failed parser's graph, guess a terminator, or reuse old RDF.
            recovered: frozenset[Triple] = frozenset()
            boundary = parser.completed_prefix if parser is not None else 0
            if boundary:
                try:
                    prefix = Graph().parse(data=region.text[:boundary],
                                           format="turtle", publicID=path.as_uri())
                    recovered = frozenset(prefix)
                except Exception:
                    # No reliable prefix: fail closed for editing too.
                    pass
            raise IncompleteRegion(
                syntax_error, recovered, parse_issue(syntax_error, region)
            ) from syntax_error
        return graph, (), str(error)


class RdfParseError(ValueError):
    """The standalone Turtle text has no complete RDF graph."""


def parse_turtle_text(text: str, *, base_iri: str | None = None) -> Graph:
    """Parse standalone Turtle in memory, without a document path or I/O.

    Args:
        text: Exact Turtle snapshot.
        base_iri: Explicit document base, or None when none is supplied.
            An absolute @base/BASE inside the text is still supported.

    Returns:
        Complete detached RDF graph, with effective namespace bindings.
        Blank-node names are canonicalized in this new source graph for
        reproducible anonymous-node diagnostics; no IRI/triple is invented.

    Raises:
        RdfParseError: Incomplete/invalid Turtle or a relative IRI without
            a declared base. No recovered editing prefix is returned.

    Notes:
        RDFLib normally uses cwd when no base is supplied. Use a reserved,
        non-hierarchical guard IRI only at its parser boundary. RDFLib
        rejects ordinary relative paths against it; reject any residual
        guard-derived term, datatype or binding before publishing RDF.
        Absolute in-text BASE directives work using the same RDFLib parser.
        The source-path positional acquisition above remains unchanged.
        References: RDF-01, VIS-F01/F05, VIS-API02.
    """
    if not isinstance(text, str):
        raise RdfParseError("Expected Turtle text")
    if base_iri is not None and (
        not isinstance(base_iri, str)
        or re.fullmatch(r"[A-Za-z][A-Za-z0-9+.-]*:[^\s<>]+", base_iri) is None
    ):
        raise RdfParseError("Expected an absolute base IRI")
    try:
        encoded = text.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise RdfParseError("Invalid Unicode in Turtle text") from exc
    guard = "urn:ddta:unbased:" + sha256(encoded).hexdigest()
    effective = base_iri if base_iri is not None else guard
    try:
        graph = Graph(bind_namespaces="none").parse(
            data=text, format="turtle", publicID=effective,
        )
        bindings = tuple(sorted((str(prefix or ""), str(namespace))
                                for prefix, namespace in graph.namespaces()))
        if base_iri is None:
            def is_guard(iri: object) -> bool:
                """Recognize only this parse's reserved guard identity."""
                return str(iri) == guard or str(iri).startswith(guard + "#")

            if any(is_guard(namespace) for _, namespace in bindings) or any(
                (isinstance(term, URIRef) and is_guard(term))
                or (isinstance(term, Literal) and term.datatype is not None
                    and is_guard(term.datatype))
                for triple in graph for term in triple
            ):
                raise RdfParseError("Relative IRI requires an explicit base")
        if any(isinstance(term, BNode) for triple in graph for term in triple):
            canonical = to_canonical_graph(graph)
            detached = Graph(bind_namespaces="none")
            for prefix, namespace in bindings:
                detached.bind(prefix, namespace)
            for triple in sorted(canonical, key=lambda row: tuple(t.n3() for t in row)):
                detached.add(triple)
            return detached
        return graph
    except RdfParseError:
        raise
    except Exception as exc:
        message = str(exc)
        if base_iri is None and guard in message:
            raise RdfParseError("Relative IRI requires an explicit base") from exc
        raise RdfParseError(f"Invalid Turtle: {message}") from exc
