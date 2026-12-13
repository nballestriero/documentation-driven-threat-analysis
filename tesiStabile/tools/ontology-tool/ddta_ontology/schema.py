"""Valida il contratto YAML, gli IRI e le dipendenze fra moduli.

Le funzioni seguenti non generano RDF e non scrivono file. I riferimenti
incrociati devono risolversi nell’insieme delle schede selezionate.
"""

from collections import Counter
from typing import Any

from rdflib import Literal, URIRef
from rdflib.namespace import OWL, RDF, RDFS, XSD

from .config import OntologyConfig
from .errors import OntologySourceError, require
from .models import Record

def _nonblank(value: Any, where: str) -> str:
    """Restituisce un testo non vuoto, altrimenti segnala il campo errato."""
    require(isinstance(value, str) and bool(value.strip()), f"{where}: expected nonempty text")
    return value

def _fields(obj: dict[str, Any], keys: set[str], required: set[str], ctx: str) -> None:
    """Controlla campi ammessi e obbligatori di una mapping YAML."""
    require(isinstance(obj, dict), f"{ctx}: expected mapping")
    extra = set(obj) - keys
    absent = required - set(obj)
    require(not extra, f"{ctx}: unsupported fields: {sorted(extra)}")
    require(not absent, f"{ctx}: required fields missing: {sorted(absent)}")

def _texts(v: Any, context: str) -> dict[str, str]:
    """Valida label/definition bilingui (inglese e italiano)."""
    require(isinstance(v, dict) and set(v) == {"en", "it"},
             f"{context}: expected bilingual mapping with exactly en and it")
    return {lang: _nonblank(v[lang], f"{context}.{lang}") for lang in ("en", "it")}

def expand_iri(iri: Any, context: str, config: OntologyConfig) -> URIRef:
    """Espande un QName come ddta:System a un URIRef RDFLib."""
    value = _nonblank(iri, context)
    prefix, sep, local = value.partition(":")
    require(bool(sep) and bool(local) and prefix in config.prefixes,
             f"{context}: unknown or malformed QName {value!r}")
    require(not any(x.isspace() for x in local) and all(c not in local for c in '<>"{}|\\^`'),
             f"{context}: invalid QName {value!r}")
    return URIRef(config.prefixes[prefix] + local)

def _status(value: Any, ctx: str) -> None:
    """Accetta esclusivamente lo stato `approved` nei blocchi normativi."""
    require(value == "approved", f"{ctx}: status is {value!r}, expected approved")

def datatype_literal(assertion: dict[str, Any], ctx: str, config: OntologyConfig,
                     range_expression: Any) -> Literal:
    """Resolve a literal from its declared range; delegate lexical checks to RDFLib."""
    _fields(assertion, {"property", "value", "datatype"}, {"property", "value"}, ctx)
    ranges = range_expression["unionOf"] if isinstance(range_expression, dict) else [range_expression]
    allowed = {expand_iri(x, ctx, config) for x in ranges}
    if "datatype" in assertion:
        datatype = expand_iri(assertion["datatype"], ctx, config)
        require(datatype in allowed or allowed == {RDFS.Literal}, f"{ctx}: datatype assertion range mismatch")
    else:
        require(len(allowed) == 1 and RDFS.Literal not in allowed,
                f"{ctx}: ambiguous literal range; specify datatype explicitly")
        datatype = next(iter(allowed))
    value = assertion["value"]
    require(type(value) in (str, int, float, bool),
            f"{ctx}: expected scalar literal value; quote dates or exact lexical forms")
    # Always pass lexical text, not a Python object: RDFLib does not perform
    # the same lexical checks when its input is already a Python value.
    lexical = str(value).lower() if type(value) is bool else str(value)
    literal = Literal(lexical, datatype=datatype, normalize=False)
    validity = getattr(literal, "ill_typed", None)
    require(validity is not None, f"{ctx}: datatype not verifiable by RDFLib: {datatype}")
    require(validity is False, f"{ctx}: invalid literal value {lexical!r} for {datatype}")
    return Literal(lexical, datatype=datatype, normalize=True)

def validate_records(records: list[Record], config: OntologyConfig) -> dict[str, int]:
    """Controlla tipi, duplicati, riferimenti e conta le dichiarazioni.

    Lavoro in due passaggi: registra tutte le definizioni e poi verifica le
    relazioni trasversali. Non genera file e non aggiunge stub mancanti.
    """
    # The QName namespace registry is resolved per execution, not globally.
    def resolve(iri: Any, context: str) -> URIRef:
        """Resolve an IRI using the selected ontology configuration.

        Args:
            iri: Qualified name in a source declaration.
            context: Source context used in validation errors.
        Returns:
            Expanded RDF URIRef.
        Raises:
            OntologySourceError: The IRI or prefix is invalid.
        """
        return expand_iri(iri, context, config)

    vocabulary: dict[str, str] = {}
    counts = Counter()
    individual_classes = {}
    property_specs = {}
    datatype_specs = {}
    class_parents = {}

    def register(iri: Any, kind: str, context: str) -> None:
        """Registra un IRI, rifiutando definizioni duplicate tra moduli."""
        term = str(resolve(iri, f"{context}.iri"))
        require(term not in vocabulary,
                 f"{context}: duplicate IRI {iri!r} (first seen as {vocabulary.get(term)})")
        vocabulary[term] = kind
        counts[kind] += 1

    for rec in records:
        b = rec.body
        kind, ctx = b["record"], rec.context
        if kind == "class":
            _fields(b, {"record", "module", "iri", "status", "subClassOf", "disjointWith", "label", "definition"},
                    {"record", "module", "iri", "status", "label", "definition"}, ctx)
            _status(b["status"], ctx)
            register(b["iri"], "class", ctx)
            if "subClassOf" in b:
                class_parents[resolve(b["iri"], ctx)] = resolve(b["subClassOf"], ctx)
            _texts(b["label"], f"{ctx}.label")
            _texts(b["definition"], f"{ctx}.definition")
            if "subClassOf" in b:
                resolve(b["subClassOf"], f"{ctx}.subClassOf")
            if "disjointWith" in b:
                target = resolve(b["disjointWith"], f"{ctx}.disjointWith")
                require(target != resolve(b["iri"], ctx), f"{ctx}: disjointWith cannot reference the class itself")
        elif kind in ("object-properties", "datatype-properties"):
            _fields(b, {"record", "module", "owner", "properties"},
                    {"record", "module", "owner", "properties"}, ctx)
            resolve(b["owner"], f"{ctx}.owner")
            props = b["properties"]
            require(isinstance(props, list) and bool(props), f"{ctx}: expected nonempty properties list")
            for i, p in enumerate(props, 1):
                pc = f"{ctx}.properties[{i}]"
                _fields(p, {"iri", "status", "subPropertyOf", "domain", "range", "label", "definition", "symmetric", "propertyChainAxiom"},
                        {"iri", "status", "domain", "range", "label", "definition"}, pc)
                _status(p["status"], pc)
                # Optional OWL characteristic, accepted for object properties only.
                # False or omission does not assert asymmetry.
                if "symmetric" in p:
                    require(kind == "object-properties" and isinstance(p["symmetric"], bool),
                            f"{pc}.symmetric: expected a boolean on an object property")
                if "propertyChainAxiom" in p:
                    chain = p["propertyChainAxiom"]
                    require(kind == "object-properties" and isinstance(chain, list) and len(chain) >= 2,
                            f"{pc}.propertyChainAxiom: expected an ordered list of at least two object properties")
                    for j, member in enumerate(chain, 1):
                        resolve(member, f"{pc}.propertyChainAxiom[{j}]")
                register(p["iri"], "object-property" if kind == "object-properties" else "datatype-property", pc)
                if kind == "object-properties":
                    property_specs[resolve(p["iri"], pc)] = p
                else:
                    datatype_specs[resolve(p["iri"], pc)] = p
                _texts(p["label"], f"{pc}.label")
                _texts(p["definition"], f"{pc}.definition")
                for field in ("domain", "range"):
                    _check_expression(p[field], f"{pc}.{field}", config)
                if "subPropertyOf" in p:
                    resolve(p["subPropertyOf"], f"{pc}.subPropertyOf")
        elif kind == "named-individuals":
            _fields(b, {"record", "module", "status", "class", "individuals"},
                    {"record", "module", "status", "class", "individuals"}, ctx)
            _status(b["status"], ctx)
            resolve(b["class"], f"{ctx}.class")
            items = b["individuals"]
            require(isinstance(items, list) and bool(items), f"{ctx}: expected nonempty individuals")
            for i, p in enumerate(items, 1):
                pc = f"{ctx}.individuals[{i}]"
                _fields(p, {"iri", "label", "objectAssertions", "datatypeAssertions"}, {"iri", "label"}, pc)
                register(p["iri"], "individual", pc)
                individual_classes[resolve(p["iri"], pc)] = resolve(b["class"], pc)
                assertions = p.get("objectAssertions", [])
                require(isinstance(assertions, list), f"{pc}: objectAssertions must be a list")
                seen = set()
                for a in assertions:
                    _fields(a, {"property", "target"}, {"property", "target"}, pc)
                    pair = (resolve(a["property"], pc), resolve(a["target"], pc))
                    require(pair not in seen, f"{pc}: duplicate object assertion")
                    seen.add(pair)
                assertions = p.get("datatypeAssertions", [])
                require(isinstance(assertions, list), f"{pc}: datatypeAssertions must be a list")
                for a in assertions:
                    _fields(a, {"property", "value", "datatype"}, {"property", "value"}, pc)
                    resolve(a["property"], pc)
                    if "datatype" in a:
                        resolve(a["datatype"], pc)
                _texts(p["label"], f"{pc}.label")

    # References must be either defined by one of the selected modules, or a
    # deliberately supported standard RDF/OWL/XSD term. Never create stubs.
    external_classes = {
        str(OWL.Thing), str(RDFS.Literal), str(RDF.Property),
    }

    def check_ref(value: str, expected: set[str], context: str) -> None:
        """Verifica che un QName esista e abbia una categoria corretta."""
        term = str(resolve(value, context))
        actual = vocabulary.get(term)
        require(actual in expected or ((term in external_classes or URIRef(term) in XSD) and "external" in expected),
                 f"{context}: unresolved or invalid reference {value!r} (type {actual!r})")

    def check_expr(value: Any, context: str) -> None:
        """Verifica il riferimento o ogni elemento di una unionOf."""
        if isinstance(value, dict):
            for i, item in enumerate(value["unionOf"], 1):
                check_ref(item, {"class", "external"}, f"{context}.unionOf[{i}]")
        else:
            check_ref(value, {"class", "external"}, context)

    def fits(individual: URIRef, expression: Any, ctx: str) -> bool:
        """Check an individual's declared class against an expression.

        Args:
            individual: Registered individual IRI.
            expression: Named class or declared unionOf expression.
            ctx: Source context used to resolve class names.
        Returns:
            Whether its class or a declared ancestor satisfies the expression.
        Notes:
            This source check follows the configured class-parent relation;
            it is not a general OWL reasoner. A visited set bounds cycles.
        """
        allowed = {
            resolve(x, ctx) for x in (
                expression["unionOf"] if isinstance(expression, dict)
                else [expression]
            )
        }
        current = individual_classes[individual]
        visited = set()
        while current is not None and current not in visited:
            if current in allowed or str(OWL.Thing) in map(str, allowed):
                return True
            visited.add(current)
            current = class_parents.get(current)
        return False

    for rec in records:
        b, ctx = rec.body, rec.context
        if b["record"] == "class":
            for field in ("subClassOf", "disjointWith"):
                if field in b:
                    check_ref(b[field], {"class"}, f"{ctx}.{field}")
        elif b["record"] in ("object-properties", "datatype-properties"):
            check_ref(b["owner"], {"class"}, f"{ctx}.owner")
            for i, p in enumerate(b["properties"], 1):
                pc = f"{ctx}.properties[{i}]"
                check_expr(p["domain"], f"{pc}.domain")
                if b["record"] == "datatype-properties":
                    ranges = p["range"]["unionOf"] if isinstance(p["range"], dict) else [p["range"]]
                    for entry in ranges:
                        iri = resolve(entry, f"{pc}.range")
                        require(iri in XSD or iri == RDFS.Literal or iri == RDF.langString,
                                f"{pc}.range: unknown or unsupported datatype declaration {entry!r}")
                else:
                    check_expr(p["range"], f"{pc}.range")
                for j, member in enumerate(p.get("propertyChainAxiom", []), 1):
                    check_ref(member, {"object-property"}, f"{pc}.propertyChainAxiom[{j}]")
                if "subPropertyOf" in p:
                    check_ref(p["subPropertyOf"],
                              {"object-property" if b["record"] == "object-properties" else "datatype-property"},
                              f"{pc}.subPropertyOf")
        elif b["record"] == "named-individuals":
            check_ref(b["class"], {"class"}, f"{ctx}.class")
            for item in b["individuals"]:
                for a in item.get("objectAssertions", []):
                    check_ref(a["property"], {"object-property"}, ctx)
                    check_ref(a["target"], {"individual"}, ctx)
                    spec = property_specs[resolve(a["property"], ctx)]
                    require(fits(resolve(item["iri"], ctx), spec["domain"], ctx), f"{ctx}: object assertion domain mismatch")
                    require(fits(resolve(a["target"], ctx), spec["range"], ctx), f"{ctx}: object assertion range mismatch")

                seen_literals = set()
                for a in item.get("datatypeAssertions", []):
                    check_ref(a["property"], {"datatype-property"}, ctx)
                    spec = datatype_specs[resolve(a["property"], ctx)]
                    require(fits(resolve(item["iri"], ctx), spec["domain"], ctx), f"{ctx}: datatype assertion domain mismatch")
                    literal = datatype_literal(a, ctx, config, spec["range"])
                    pair = (resolve(a["property"], ctx), literal)
                    require(pair not in seen_literals, f"{ctx}: duplicate datatype assertion")
                    seen_literals.add(pair)

    return dict(sorted(counts.items()))

def _check_expression(value: Any, ctx: str, config: OntologyConfig) -> None:
    """Valida un tipo semplice oppure una unionOf con almeno due classi."""
    def resolve(value: Any, ctx: str) -> URIRef:
        """Expand a source value in the datatype-validation context.

        Args:
            value: Qualified name to resolve.
            ctx: Source context used in validation errors.
        Returns:
            Expanded RDF URIRef.
        Raises:
            OntologySourceError: The IRI or prefix is invalid.
        """
        return expand_iri(value, ctx, config)
    if isinstance(value, str):
        resolve(value, ctx)
    elif isinstance(value, dict):
        require(set(value) == {"unionOf"}, f"{ctx}: only unionOf expressions are supported")
        values = value["unionOf"]
        require(isinstance(values, list) and len(values) >= 2,
                 f"{ctx}: unionOf requires at least two class names")
        require(len(values) == len(set(values)), f"{ctx}: unionOf has repeated operands")
        for i, item in enumerate(values, 1):
            resolve(item, f"{ctx}.unionOf[{i}]")
    else:
        raise OntologySourceError(f"{ctx}: unsupported class expression {value!r}")
