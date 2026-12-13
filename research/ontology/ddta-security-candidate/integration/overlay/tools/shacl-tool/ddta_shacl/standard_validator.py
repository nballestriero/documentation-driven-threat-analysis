"""Validate the DDTA SHACL authoring profile, not a project (SH-STD)."""
from dataclasses import dataclass, field
from typing import Any, Iterator

from rdflib import BNode, Graph, Literal, Namespace, RDF, RDFS, OWL, URIRef
from rdflib.plugins.sparql.parser import parseQuery
from rdflib.plugins.sparql.algebra import translateQuery
from rdflib.plugins.sparql.parserutils import CompValue
from pyparsing import ParseResults

from .extractor import Block

SH = Namespace("http://www.w3.org/ns/shacl#")
BASE = "https://invalid.ddta.example/relative/"
# This is a profile of SHACL Core, not a reimplementation of its semantics.
# Directly targeted, independently identifiable diagnostic shapes in this profile.
CONSTRAINTS = frozenset(SH[name] for name in (
    "class", "datatype", "nodeKind", "minCount", "maxCount",
    "minExclusive", "minInclusive", "maxExclusive", "maxInclusive",
    "minLength", "maxLength", "pattern", "languageIn", "uniqueLang",
    "equals", "disjoint", "lessThan", "lessThanOrEquals", "hasValue",
    "in", "node", "not", "and", "or", "xone", "closed",
    "qualifiedValueShape", "sparql",
))
TARGETS = (SH.targetClass, SH.targetNode, SH.targetSubjectsOf, SH.targetObjectsOf)


@dataclass(frozen=True)
class Issue:
    """A verification issue at the normative source, not a project finding."""

    code: str
    module: str
    document: str
    start_line: int
    end_line: int
    shape: str | None
    message: str


@dataclass(frozen=True)
class Rule:
    """A diagnostic shape with immutable ownership and block provenance."""

    iri: str
    block: Block
    constraint: str | None
    targets: tuple[tuple[str, str], ...]
    paths: tuple[str, ...]
    messages: tuple[tuple[str, str], ...]
    severity: tuple[str, ...]
    queries: tuple[str, ...]


@dataclass
class Inspection:
    """Static inspection result; the graph is a candidate, not an active snapshot."""

    graph: Graph = field(default_factory=Graph)
    rules: list[Rule] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)
    meta_status: str = "not-run"
    vocabulary_status: str = "not-run"

    @property
    def ok(self) -> bool:
        """Return true only if all required verification stages succeeded."""
        return not self.issues and self.meta_status == "passed" and (
            self.vocabulary_status == "passed"
        ) and bool(self.rules)


def _issue(report: Inspection, block: Block, code: str, message: str,
           shape: Any = None) -> None:
    """Attach an error to the actual block; do not fabricate a token position."""
    report.issues.append(Issue(code, block.module, block.document,
                               block.start_line, block.end_line,
                               str(shape) if shape is not None else None, message))


def _walk(value: Any) -> Iterator[CompValue]:
    """Walk RDFLib's parsed SPARQL tree for structural profile checks."""
    if isinstance(value, CompValue):
        yield value
        for child in value.values():
            yield from _walk(child)
    elif isinstance(value, (list, tuple, ParseResults)):
        for child in value:
            yield from _walk(child)


def _messages(report: Inspection, block: Block, graph: Graph, node: Any,
              shape: Any) -> None:
    """Require exactly one nonempty Italian and English message (SH-MSG)."""
    messages = list(graph.objects(node, SH.message))
    counts = {
        lang: sum(isinstance(m, Literal) and m.language == lang
                  and bool(str(m).strip()) for m in messages)
        for lang in ("it", "en")
    }
    if len(messages) != 2 or any(count != 1 for count in counts.values()):
        _issue(report, block, "SH-MSG-01",
               f"Expected one nonempty message per language; found {counts}, "
               f"total={len(messages)}", shape)


def _query(report: Inspection, block: Block, graph: Graph, node: Any,
           shape: Any) -> None:
    """Inspect an explicit SELECT query; never execute it in this stage."""
    queries = list(graph.objects(node, SH.select))
    if len(queries) != 1 or not isinstance(queries[0], Literal):
        _issue(report, block, "SH-SPARQL-01", "Expected one sh:select literal", shape)
        return
    if (node, SH.prefixes, None) in graph:
        _issue(report, block, "SH-SPARQL-02", "Use inline PREFIX declarations in this profile", shape)
    try:
        parsed = parseQuery(str(queries[0]))
        tree = parsed[1]
        if tree.name != "SelectQuery":
            raise ValueError("Expected SELECT")
        if any(c.name in {"ServiceGraphPattern", "MinusGraphPattern", "InlineData", "ValuesClause", "DatasetClause"}
               for c in _walk(tree)):
            raise ValueError("SERVICE, MINUS, VALUES and FROM are excluded")
        projection = tree.get("projection", [])
        if not any(str(v.get("var", "")) == "this" for v in projection):
            raise ValueError("Explicitly project $this")
        translateQuery(parsed)  # Resolve prefixes, without evaluating the query.
    except Exception as exc:
        _issue(report, block, "SH-SPARQL-01", f"Invalid query/profile: {exc}", shape)


def inspect(blocks: tuple[Block, ...], vocabulary: Graph | None = None,
            *, meta: bool = True) -> Inspection:
    """Inspect extracted blocks and their composed graph.

    Args:
        blocks: Source occurrences from the extractor.
        vocabulary: Explicit asserted vocabulary; no implicit imports or inference.
        meta: Request pySHACL Meta-SHACL verification.
    Returns:
        Candidate graph, rule catalog, issues and explicit verification status.
    Notes:
        The supported profile requires one constraint family per directly
        targeted diagnostic shape. Anonymous internal lists/auxiliary shapes
        remain legal. Static checks do not prove semantic correctness.
    """
    report = Inspection()
    seen: dict[str, Block] = {}
    for block in blocks:
        if block.info == "yaml ontology-validation":
            _issue(report, block, "SH-FORMAT-02", "Legacy YAML: migration required")
            continue
        if block.info != "turtle ddta-shacl" or not block.closed or not block.top_level:
            _issue(report, block, "SH-FORMAT-01", "Expected a closed top-level turtle ddta-shacl fence")
            continue
        try:
            part = Graph().parse(data=block.content, format="turtle", publicID=BASE)
        except Exception as exc:
            _issue(report, block, "SH-TTL-01", str(exc))
            continue
        if any(isinstance(term, URIRef) and str(term).startswith(BASE)
               for triple in part for term in triple):
            _issue(report, block, "SH-TTL-02", "Relative IRI is not allowed in normative blocks")
        # Direct targets determine which shapes generate primary diagnostics.
        targets = {s for p in TARGETS for s in part.subjects(p, None)}
        shape_nodes = set(part.subjects(RDF.type, SH.NodeShape)) | set(part.subjects(RDF.type, SH.PropertyShape))
        if not targets:
            _issue(report, block, "SH-TARGET-01", "No directly targeted diagnostic shape in block")
        # All executable SPARQL must belong to a directly targeted diagnostic.
        direct_queries = {q for shape in targets for q in part.objects(shape, SH.sparql)}
        for query in set(part.subjects(SH.select, None)) - direct_queries:
            _issue(report, block, "SH-PROFILE-01", "Unattributed SPARQL query", query)
        for pred in (SH.target, SH.rule, SH.js, SH.expression, SH.ask, SH.imports, OWL.imports):
            for subject in set(part.subjects(pred, None)):
                _issue(report, block, "SH-PROFILE-01", f"Unsupported construct: {pred}", subject)
        for shape in sorted(targets | shape_nodes, key=str):
            if isinstance(shape, URIRef):
                if str(shape) in seen:
                    _issue(report, block, "SH-ID-02", "Shape IRI already defined in another block", shape)
                else:
                    seen[str(shape)] = block
            if shape not in targets:
                continue  # Auxiliary shapes are not independent diagnostics.
            if not isinstance(shape, URIRef):
                _issue(report, block, "SH-ID-01", "Diagnostic shape requires a stable IRI", shape)
            types = {t for t in part.objects(shape, RDF.type) if t in (SH.NodeShape, SH.PropertyShape)}
            if len(types) != 1:
                _issue(report, block, "SH-TYPE-01", "Declare exactly one explicit shape type", shape)
            constraints = sorted(set(part.predicates(shape, None)) & CONSTRAINTS, key=str)
            if len(constraints) != 1 or (shape, SH.property, None) in part:
                _issue(report, block, "SH-ID-03", "Expected one directly attributable constraint family; split diagnostic property shapes", shape)
            for constraint in constraints:
                if len(list(part.objects(shape, constraint))) != 1:
                    _issue(report, block, "SH-ID-03", "One value for the diagnostic constraint parameter", shape)
            if len(list(part.objects(shape, SH.severity))) != 1 or part.value(shape, SH.severity) not in (SH.Violation, SH.Warning, SH.Info):
                _issue(report, block, "SH-SEV-01", "Explicit standard SHACL severity required", shape)
            if SH.PropertyShape in types and len(list(part.objects(shape, SH.path))) != 1:
                _issue(report, block, "SH-PATH-01", "PropertyShape requires exactly one path", shape)
            if SH.sparql in constraints:
                if (shape, SH.message, None) in part:
                    _issue(report, block, "SH-MSG-02", "Declare SPARQL messages on the constraint, not also on its shape", shape)
                queries = list(part.objects(shape, SH.sparql))
                if len(queries) != 1:
                    _issue(report, block, "SH-ID-03", "One SPARQL constraint per diagnostic shape", shape)
                for query in queries:
                    _messages(report, block, part, query, shape)
                    _query(report, block, part, query, shape)
            else:
                _messages(report, block, part, shape, shape)
            if isinstance(shape, URIRef):
                message_nodes = list(part.objects(shape, SH.sparql)) if SH.sparql in constraints else [shape]
                report.rules.append(Rule(
                    str(shape), block, str(constraints[0]) if len(constraints) == 1 else None,
                    tuple(sorted((str(p), v.n3()) for p in TARGETS for v in part.objects(shape, p))),
                    tuple(sorted(v.n3() for v in part.objects(shape, SH.path))),
                    tuple(sorted((v.language or "und", str(v)) for n in message_nodes
                                 for v in part.objects(n, SH.message) if isinstance(v, Literal))),
                    tuple(sorted(str(v) for v in part.objects(shape, SH.severity))),
                    tuple(sorted(str(v) for q in part.objects(shape, SH.sparql) for v in part.objects(q, SH.select))),
                ))
        # Include every parsed block even when it fails the profile; this is audit data.
        report.graph += part
        if vocabulary is not None:
            for predicate, expected in ((SH.targetClass, "class"), (SH["class"], "class"),
                                        (SH.targetSubjectsOf, "property"), (SH.targetObjectsOf, "property"),
                                        (SH.path, "property"), (SH.equals, "property"),
                                        (SH.disjoint, "property"), (SH.lessThan, "property"),
                                        (SH.lessThanOrEquals, "property")):
                for subject, term in part.subject_objects(predicate):
                    if not isinstance(term, URIRef):
                        continue  # Complex paths require additional semantic review.
                    accepted = (OWL.Class, RDFS.Class) if expected == "class" else (RDF.Property, OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty)
                    if not any((term, RDF.type, typ) in vocabulary for typ in accepted):
                        _issue(report, block, "SH-REF-01", f"Undeclared {expected}: {term}", subject)
    report.vocabulary_status = "passed" if vocabulary is not None and not any(i.code == "SH-REF-01" for i in report.issues) else "failed" if vocabulary is not None else "not-run"
    if meta and not report.issues and report.rules:
        try:
            from pyshacl import validate
        except ImportError:
            report.meta_status = "unavailable"
        else:
            try:
                # Public API; empty asserted graph. No inference, imports or JS.
                # Isolate library-side graph mutation from the normative candidate.
                # SH-META-01 / GEN-01: retain the exact parsed triples.
                working_shapes = Graph()
                working_shapes += report.graph
                for prefix, namespace in report.graph.namespaces():
                    working_shapes.bind(prefix, namespace)
                _, native_report, _ = validate(Graph(), shacl_graph=working_shapes, meta_shacl=True,
                         inference="none", advanced=False, do_owl_imports=False,
                         js=False, abort_on_first=False)
                if not isinstance(native_report, Graph):
                    raise ValueError(str(native_report))
                report.meta_status = "passed"
            except Exception as exc:
                report.meta_status = "failed"
                report.issues.append(Issue("SH-META-01", "", "(composition)", 0, 0, None, str(exc)))
    return report
