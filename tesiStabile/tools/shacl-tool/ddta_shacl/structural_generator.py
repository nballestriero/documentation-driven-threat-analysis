"""Deterministic, declarative OWL-to-SHACL compilation (GEN-01–12)."""

from collections import Counter
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
from typing import Any

import yaml
from rdflib import BNode, Graph, OWL, RDF, RDFS, URIRef
from rdflib.compare import to_canonical_graph
from rdflib.plugins.sparql.algebra import translateQuery
from rdflib.plugins.sparql.parser import parseQuery
from rdflib.plugins.sparql.sparql import Query
from rdflib.term import Identifier

from .extractor import Block
from .standard_validator import Inspection, SH, TARGETS, _walk, inspect

Triple = tuple[Identifier, Identifier, Identifier]
Binding = tuple[tuple[str, Identifier], ...]
Transformation = dict[str, str]


@dataclass(frozen=True)
class OntologySource:
    """Explicit module ownership of an asserted OWL graph."""

    module: str
    document: str
    graph: Graph


@dataclass
class Generation:
    """Generated graph, provenance, coverage and common profile inspection."""

    graph: Graph
    catalog: list[dict[str, Any]]
    coverage: list[dict[str, Any]]
    inspection: Inspection

    def turtle(self) -> str:
        """Return sorted, fully expanded Turtle statements (GEN-01)."""
        return stable(self.graph)

    def report(self) -> dict[str, Any]:
        """Return JSON-ready provenance and explicit verification status."""
        counts = Counter(item["status"] for item in self.coverage)
        status = "incomplete"
        if self.inspection.issues:
            status = "nonconformant"
        elif self.inspection.ok:
            status = "passed"
        return {
            "catalog": self.catalog,
            "coverage": self.coverage,
            "shapeCount": len(self.catalog),
            "coverageStatus": (
                "partial" if counts["not-translated"] else "inventory-covered"
            ),
            "profileVersion": 1,
            "coverageCounts": dict(sorted(counts.items())),
            "sha256": sha256(self.turtle().encode("utf-8")).hexdigest(),
            "issues": [asdict(issue) for issue in self.inspection.issues],
            "metaStatus": self.inspection.meta_status,
            "vocabularyStatus": self.inspection.vocabulary_status,
            "status": status,
        }


def stable(graph: Graph) -> str:
    """Serialize named RDF triples without namespace or insertion-order effects.

    Args:
        graph: Generated shape graph.
    Returns:
        Ordered Turtle statements, with absolute IRIs and RDF literal syntax.
    Raises:
        ValueError: The generated graph contains a blank node.
    """
    if any(isinstance(term, BNode) for triple in graph for term in triple):
        raise ValueError("Generated profile requires named RDF nodes")
    return "".join(sorted(
        " ".join(term.n3() for term in triple) + " .\n" for triple in graph
    ))


class UniqueLoader(yaml.SafeLoader):
    """Reject duplicate declaration keys rather than silently overwrite them."""


def _mapping(loader: UniqueLoader, node: yaml.MappingNode) -> dict[Any, Any]:
    """Construct an unambiguous YAML mapping (GEN-02)."""
    result = {}
    for key, value in node.value:
        name = loader.construct_object(key)
        if name in result:
            raise ValueError(f"Duplicate YAML key: {name}")
        result[name] = loader.construct_object(value)
    return result


UniqueLoader.add_constructor("tag:yaml.org,2002:map", _mapping)


def _query(text: str, kind: str) -> Query:
    """Compile local deterministic SPARQL for trusted normative sources.

    Notes:
        The parse-tree restrictions define a supported profile, not a sandbox.
        GEN-01 excludes volatile functions and unordered row slicing.
    """
    parsed = parseQuery(text)
    if parsed[1].name != kind:
        raise ValueError(f"Expected {kind}")
    forbidden = {
        "ServiceGraphPattern", "DatasetClause", "Builtin_RAND",
        "Builtin_UUID", "Builtin_STRUUID", "Builtin_NOW", "Builtin_BNODE",
        "Builtin_SAMPLE", "Builtin_GROUP_CONCAT", "Function",
        "LimitOffsetClauses",
    }
    if any(node.name in forbidden for node in _walk(parsed[1])):
        raise ValueError("External, nondeterministic or unsupported SPARQL operation")
    return translateQuery(parsed)


def _ordered_rules(rules: Any) -> list[Transformation]:
    """Validate declaration fields and return rules in identity order."""
    if not isinstance(rules, list):
        raise ValueError("Expected rules array")
    seen = set()
    for rule in rules:
        if not isinstance(rule, dict) or set(rule) != {"id", "match", "construct"}:
            raise ValueError("Rule requires id, match, construct")
        identity = rule["id"]
        if (not isinstance(identity, str)
                or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", identity)
                or identity in seen):
            raise ValueError("Invalid or duplicate transformation id")
        seen.add(identity)
        if not all(isinstance(rule[key], str) for key in ("match", "construct")):
            raise ValueError("Query must be text")
    return sorted(rules, key=lambda rule: rule["id"])


def load_rules(path: Path) -> list[Transformation]:
    """Load transformation declarations and compile their queries (GEN-02).

    Args:
        path: YAML file defining the versioned transformation profile.
    Returns:
        Rules sorted by stable transformation identity.
    Raises:
        ValueError: Invalid profile or query.
    """
    data = yaml.load(path.read_text(encoding="utf-8-sig"), Loader=UniqueLoader)
    if (not isinstance(data, dict) or set(data) != {"version", "rules"}
            or type(data["version"]) is not int or data["version"] != 1):
        raise ValueError("Expected version 1 and rules array")
    rules = _ordered_rules(data["rules"])
    for rule in rules:
        _query(rule["match"], "SelectQuery")
        _query(rule["construct"], "ConstructQuery")
    return rules


def _canonical_sources(sources: list[OntologySource]) -> list[OntologySource]:
    """Normalize anonymous source identities before matching (GEN-01/05).

    Args:
        sources: Explicitly selected, independently scoped RDF graphs.
    Returns:
        Sources with canonical, source-scoped blank node identities.
    Raises:
        ValueError: Duplicate anonymous source scope within a module.
    Notes:
        The scope uses the module and canonical graph digest, not a temporary
        filesystem path. It is stable for equivalent input graphs, not across
        arbitrary source edits. Named terms and original graphs are unchanged.
    """
    normalized = []
    scopes = set()
    for source in sources:
        if not any(isinstance(t, BNode) for triple in source.graph for t in triple):
            normalized.append(source)
            continue
        canonical = to_canonical_graph(source.graph)
        content = "".join(sorted(
            " ".join(t.n3() for t in triple) + " .\n" for triple in canonical
        ))
        scope = sha256((source.module + "\n" + content).encode("utf-8")).hexdigest()
        if scope in scopes:
            raise ValueError("Duplicate anonymous RDF source scope")
        scopes.add(scope)
        graph = Graph()
        for triple in canonical:
            graph.add(tuple(
                BNode(scope + "_" + str(t)) if isinstance(t, BNode) else t
                for t in triple
            ))
        normalized.append(OntologySource(source.module, source.document, graph))
    return normalized


def _compose(sources: list[OntologySource]) -> tuple[
    Graph, dict[Triple, set[tuple[str, str]]]
]:
    """Compose asserted vocabulary and retain each source-triple owner."""
    vocabulary = Graph()
    owners: dict[Triple, set[tuple[str, str]]] = {}
    seen = set()
    for source in sources:
        if not re.fullmatch(r"[a-z][a-z0-9_-]*", source.module):
            raise ValueError("Invalid module")
        owner = (source.module, source.document)
        if owner in seen:
            raise ValueError(f"Repeated ontology source: {owner}")
        seen.add(owner)
        for triple in source.graph:
            owners.setdefault(triple, set()).add(owner)
            vocabulary.add(triple)
    return vocabulary, owners


def _matches(vocabulary: Graph, query: Query) -> list[Binding]:
    """Return distinct complete bindings in RDF-term order (GEN-01, GEN-05)."""
    result = vocabulary.query(query)
    if not {"s", "p", "o"} <= {str(var) for var in result.vars}:
        raise ValueError("SELECT must project s,p,o")
    rows = {
        tuple(sorted((str(key), value) for key, value in row.asdict().items()))
        for row in result
    }
    return sorted(rows, key=lambda row: tuple((k, v.n3()) for k, v in row))


def _inventory(sources: list[OntologySource], covered: set[Triple],
               context: set[Triple]) -> list[dict]:
    """Inventory selected structural statements, retaining module and document.

    Use the same canonical source identities as the matched bindings.
    Coverage is an inventory of statements, not an OWL completeness proof.
    """
    inventory = []
    for source in sources:
        for s, p, o in source.graph:
            if not (
                str(p).startswith(str(OWL))
                or p in (RDFS.domain, RDFS.range, RDFS.subClassOf, RDFS.subPropertyOf)
                or (p == RDF.type and isinstance(o, URIRef)
                    and str(o).startswith(str(OWL))
                    and o not in (OWL.Class, OWL.Ontology, OWL.AnnotationProperty,
                                  OWL.NamedIndividual))
            ):
                continue
            triple = (s, p, o)
            if triple in covered:
                status = "transformed"
            elif p in (RDFS.subClassOf, RDFS.subPropertyOf) and all(
                isinstance(term, URIRef) for term in (s, o)
            ):
                status = "hierarchy-context"
            elif triple in context:
                status = "structural-component"
            elif p == OWL.propertyChainAxiom or (p == RDF.type and o == OWL.SymmetricProperty):
                status = "inference-context"
            elif p == OWL.imports:
                status = "explicit-dependency-selection"
            else:
                status = "not-translated"
            inventory.append({
                "module": source.module,
                "document": source.document,
                "axiom": [term.n3() for term in triple],
                "status": status,
            })
    return sorted(inventory, key=lambda r: (r["module"], r["document"], r["axiom"]))


def generate(
    sources: list[OntologySource], rules: list[Transformation], *, meta: bool = True
) -> Generation:
    """Compile asserted axioms using external SELECT/CONSTRUCT declarations.

    Args:
        sources: Explicitly selected module graphs, including dependencies.
        rules: Transformation declarations from load_rules.
        meta: Request common Meta-SHACL verification.
    Returns:
        Deterministic shapes, source axioms and inventory of uncovered axioms.
    Raises:
        ValueError: Ambiguous ownership, invalid result or transformation failure.
    Notes:
        SELECT returns source triples as s,p,o, plus optional RDF bindings.
        Optional context_s/context_p/context_o identify one auxiliary source
        triple consumed by the transformation. Anonymous terms are canonical.
        CONSTRUCT receives those bindings and a reserved deterministic shape IRI.
        The generator never materializes inferred domain/range types.
        GEN-04/08 use the same common profile validator as explicit shapes.
    """
    sources = _canonical_sources(sources)
    vocabulary, owners = _compose(sources)
    source_nodes = {t for triple in vocabulary for t in triple if isinstance(t, BNode)}
    output = Graph()
    catalog = []
    blocks = []
    covered = set()
    context = set()
    defined_nodes = set()
    for rule in _ordered_rules(rules):
        match = _query(rule["match"], "SelectQuery")
        construct = _query(rule["construct"], "ConstructQuery")
        digest = sha256(json.dumps(
            rule, sort_keys=True, ensure_ascii=False
        ).encode("utf-8")).hexdigest()
        for bindings in _matches(vocabulary, match):
            bound = dict(bindings)
            if ("shape" in bound or not {"s", "p", "o"} <= bound.keys()
                    or any(isinstance(v, BNode) and v not in source_nodes
                           for v in bound.values())):
                raise ValueError("Invalid bindings: source RDF terms required")
            triple = (bound["s"], bound["p"], bound["o"])
            origin = owners.get(triple)
            if not origin or len(origin) != 1:
                raise ValueError("Source axiom missing or ambiguously owned")
            module, document = next(iter(origin))
            auxiliary_keys = {"context_s", "context_p", "context_o"}
            context_record = None
            if auxiliary_keys & bound.keys():
                if not auxiliary_keys <= bound.keys():
                    raise ValueError("Incomplete auxiliary source triple")
                auxiliary = tuple(bound[k] for k in ("context_s", "context_p", "context_o"))
                auxiliary_owner = owners.get(auxiliary)
                if not auxiliary_owner or len(auxiliary_owner) != 1:
                    raise ValueError("Auxiliary source triple missing or ambiguously owned")
                aux_module, aux_document = next(iter(auxiliary_owner))
                context.add(auxiliary)
                context_record = {
                    "axiom": [term.n3() for term in auxiliary],
                    "module": aux_module, "document": aux_document,
                }
            key = json.dumps([
                module, rule["id"], [(k, v.n3()) for k, v in bindings]
            ], ensure_ascii=False)
            identity = sha256(key.encode("utf-8")).hexdigest()
            shape = URIRef(f"urn:ddta:generated:{rule['id']}:{identity}")
            part = vocabulary.query(construct, initBindings={
                **bound, "shape": shape
            }).graph
            if part is None or not any(part.triples((shape, RDF.type, None))):
                raise ValueError(f"{rule['id']}: missing generated shape")
            targets = {s for p in TARGETS for s in part.subjects(p, None)}
            if targets != {shape}:
                raise ValueError("Exactly one diagnostic shape per match required")
            # Detect collisions before merging, including named auxiliary nodes.
            nodes = set(part.subjects())
            if defined_nodes & nodes:
                raise ValueError("Generated definition IRI collision")
            defined_nodes.update(nodes)
            text = stable(part)
            blocks.append(Block(
                module, document, 0, 0, 0, "turtle ddta-shacl", text,
                sha256(text.encode("utf-8")).hexdigest(), True, True,
            ))
            output += part
            covered.add(triple)
            record = {
                "iri": str(shape), "module": module, "document": document,
                "origin": "generated", "transformation": rule["id"],
                "transformationDigest": digest,
                "axiom": [term.n3() for term in triple],
                "bindings": {k: v.n3() for k, v in bindings},
                "sourceRange": None,
            }
            if context_record is not None:
                record["contextAxiom"] = context_record
            catalog.append(record)
    inspection = inspect(tuple(blocks), vocabulary, meta=meta)
    # The common validator parses the serialized candidate. Do not validate a
    # graph different from the one returned to the caller.
    if not inspection.issues and stable(inspection.graph) != stable(output):
        raise ValueError("Generated graph differs from verified serialization")
    return Generation(
        output, sorted(catalog, key=lambda r: r["iri"]),
        _inventory(sources, covered, context), inspection,
    )
