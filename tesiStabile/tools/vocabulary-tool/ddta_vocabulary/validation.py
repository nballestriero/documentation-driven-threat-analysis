"""Recognize controlled vocabulary issues on asserted project triples.

References: VOC-VAL-01–04, INT-CTX-01, DG-EVD-01/02.
"""
from collections.abc import Iterable
import re

from rdflib import Graph, URIRef
from rdflib.namespace import RDF
from rdflib.term import Identifier

from ddta_diagnostics import SemanticEvidence, validate_evidence
from ddta_diagnostics.rdf import rdf_term
from .api import Registry

PROPERTY_CATEGORIES = frozenset({
    "property", "object-property", "datatype-property", "annotation-property",
})


def recognize(project: Graph, registry: Registry,
              namespaces: Iterable[str]) -> list[dict]:
    """Return unclassified findings for the explicitly controlled IRI scopes.

    Args:
        project: Asserted model graph, never augmented with normative triples.
        registry: Available and active declarations from the same snapshot.
        namespaces: Explicit nonempty IRI prefixes under vocabulary control.

    Returns:
        Deterministically ordered findings with original triple evidence.

    Raises:
        ValueError: Missing or ambiguous scope configuration.

    Notes:
        Does not check arbitrary individuals, domain, range or literal types.
        No inference, file access or text localization occurs here.
    """
    if isinstance(namespaces, (str, bytes)):
        raise ValueError("controlledNamespaces must be an array of IRI prefixes")
    try:
        scopes = tuple(namespaces)
    except TypeError as exc:
        raise ValueError("controlledNamespaces must be iterable") from exc
    if (not scopes or any(not isinstance(n, str)
                          or not re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", n)
                          or any(c.isspace() for c in n) for n in scopes)
            or len(set(scopes)) != len(scopes)):
        raise ValueError("Expected unique nonempty controlledNamespaces")
    findings = []
    cache = {}
    for subject, predicate, obj in sorted(
            project, key=lambda triple: tuple(t.n3() for t in triple)):
        candidates = [(predicate, "predicate", PROPERTY_CATEGORIES)]
        if predicate == RDF.type and isinstance(obj, URIRef):
            candidates.append((obj, "object", frozenset({"class"})))
        for term, focus, categories in candidates:
            if not isinstance(term, URIRef) or not str(term).startswith(scopes):
                continue
            key = (term, categories)
            if key not in cache:
                cache[key] = _recognize_term(term, categories, registry)
            code = cache[key]
            if code is None:
                continue
            evidence: SemanticEvidence = validate_evidence({
                "kind": "triple", "graph": "project",
                "subject": rdf_term(subject), "predicate": str(predicate),
                "object": rdf_term(obj), "focus": focus,
            })
            description = {
                "VOC-UNKNOWN-TERM": "No declaration in the available vocabulary",
                "VOC-INACTIVE-TERM": "Term declared only in inactive modules",
                "VOC-WRONG-CATEGORY": "Active declaration has incompatible category",
            }[code]
            findings.append({
                "code": code, "message": f"{description}: {term}",
                "term": str(term), "expectedCategories": sorted(categories),
                "semanticEvidence": [evidence],
            })
    return findings


def _recognize_term(term: Identifier, expected: frozenset[str],
                    registry: Registry) -> str | None:
    """Distinguish unknown, inactive and active incompatible declarations."""
    active = registry.lookup(str(term))
    if active:
        if any(expected.intersection(entry.categories) for entry in active):
            return None
        return "VOC-WRONG-CATEGORY"
    if registry.lookup(str(term), active_only=False):
        return "VOC-INACTIVE-TERM"
    return "VOC-UNKNOWN-TERM"
