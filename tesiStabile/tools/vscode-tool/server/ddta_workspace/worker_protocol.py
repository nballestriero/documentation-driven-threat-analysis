"""Transfer captured project and knowledge identities across local processes.

References: VS-MOD-01–03, VS-RC-01, INT-API-03, KC-03/04.
"""
from collections.abc import Iterable
import json
from pathlib import Path
from types import MappingProxyType
from typing import TYPE_CHECKING

from rdflib import BNode, Literal, URIRef
from rdflib.term import Identifier

from ddta_engine.protocol import decode_json, validate
from .context import AnalysisContext
from .knowledge import KnowledgeContext
from .normative_artifact import NormativeArtifact
from .workspace import ExtractedDocument, Snapshot, Triple

if TYPE_CHECKING:
    from ddta_vocabulary.api import Registry


def _encode_term(term: Identifier) -> dict:
    """Use the common RDF evidence codec after framework configuration.

    The packaged server imports this module before its framework is selected.
    """
    from ddta_diagnostics.rdf import rdf_term

    return rdf_term(term)


def _decode_term(data: dict) -> Identifier:
    """Reconstruct a term without reparsing Turtle or normalizing literals."""
    kind = data["kind"]
    if kind == "iri":
        return URIRef(data["value"])
    if kind == "blank":
        return BNode(data["value"])
    if kind == "literal":
        return Literal(data["value"], lang=data["language"],
                       datatype=data["datatype"], normalize=False)
    raise ValueError(f"Unknown RDF term kind: {kind}")


def _encode_triples(triples: Iterable[Triple]) -> list[list[dict]]:
    """Use a deterministic order without renaming any captured RDF node."""
    return [[_encode_term(term) for term in triple]
            for triple in sorted(triples, key=lambda t: tuple(v.n3() for v in t))]


def _decode_triples(triples: list[list[dict]]) -> frozenset[Triple]:
    """Decode an already schema-validated sequence of triples."""
    return frozenset(tuple(_decode_term(term) for term in triple)
                     for triple in triples)


def _encode_registry(knowledge: KnowledgeContext) -> dict:
    """Serialize the existing vocabulary registry, not a second extraction."""
    registry = knowledge.vocabulary
    return {
        "revision": knowledge.revision,
        "activeModules": list(registry.active_modules),
        "sources": [
            {"module": module, "document": registry.documents[module],
             "triples": _encode_triples(triples),
             "terms": [{"iri": term.iri, "categories": list(term.categories)}
                       for term in registry.declarations if term.module == module]}
            for module, triples in sorted(registry.triples.items())
        ],
    }


def _decode_registry(data: dict) -> "Registry":
    """Restore the same captured vocabulary identities without OWL reloading.

    Raises:
        ValueError: Duplicate module/term declarations or unknown active module.

    Notes:
        This is a trusted local transport, not an ontology authoring API.
        The parent used the public Vocabulary Tool to acquire the registry.
    """
    from ddta_vocabulary.api import Registry, Term

    docs = {}
    triples = {}
    declarations = []
    for source in sorted(data["sources"], key=lambda item: item["module"]):
        module = source["module"]
        if module in docs:
            raise ValueError(f"Duplicate knowledge module: {module}")
        docs[module] = source["document"]
        triples[module] = tuple(sorted(_decode_triples(source["triples"]),
                                       key=lambda t: tuple(v.n3() for v in t)))
        seen = set()
        for entry in sorted(source["terms"], key=lambda item: item["iri"]):
            if entry["iri"] in seen:
                raise ValueError("Duplicate vocabulary declaration")
            seen.add(entry["iri"])
            declarations.append(Term(entry["iri"], module, source["document"],
                                     tuple(sorted(entry["categories"]))))
    registry = Registry(MappingProxyType(docs), tuple(declarations),
                        MappingProxyType(triples), ())
    return registry.select_modules(data["activeModules"])


def encode_request(module: str, context: AnalysisContext, options: dict) -> bytes:
    """Serialize one complete AnalysisContext for a registered local adapter.

    Args:
        module: Trusted adapter import path from the engine registry.
        context: Immutable selected project and normative knowledge.
        options: JSON-compatible analysis parameters.

    Returns:
        UTF-8 request preserving both revisions and all captured RDF identities.

    Raises:
        ValueError: Missing or stale knowledge, or invalid transport structure.
    """
    if context.knowledge is None or context.knowledge_error is not None:
        raise ValueError("Cannot transmit incomplete normative knowledge")
    documents = [{"path": str(d.path), "role": d.role, "text": d.text,
                  "version": d.version, "error": d.error,
                  "triples": _encode_triples(d.triples)}
                 for d in context.snapshot.documents]
    data = {"protocolVersion": 3,
            "module": module, "options": options,
            "revision": context.snapshot.revision, "documents": documents,
            "scope": context.scope, "fullModel": context.full_model,
            "knowledge": _encode_registry(context.knowledge)}
    data["knowledge"]["artifacts"] = [
        {"name": item.name, "triples": _encode_triples(item.triples),
         "metadata": item.metadata(), "error": item.error}
        for item in context.knowledge.artifacts]
    validate("request", data)
    return json.dumps(data, ensure_ascii=False, allow_nan=False).encode("utf-8")


def decode_request(payload: bytes) -> tuple[str, AnalysisContext, dict]:
    """Restore a validated request and verify its knowledge revision.

    Returns:
        Registered module, captured context and analysis options.

    Raises:
        ValueError: Invalid contract, ambiguous source identity or mismatched
            knowledge revision.
    """
    data = decode_json(payload)
    validate("request", data)
    documents = tuple(ExtractedDocument(
        Path(d["path"]), d["role"], d["text"], d["version"],
        _decode_triples(d["triples"]), d["error"]) for d in data["documents"])
    if len({d.path for d in documents}) != len(documents):
        raise ValueError("Duplicate source path in analysis context")
    snapshot = Snapshot(data["revision"], documents)
    artifacts = tuple(NormativeArtifact(
        item["name"], _decode_triples(item["triples"]),
        json.dumps(item["metadata"], ensure_ascii=False, sort_keys=True,
                   allow_nan=False, separators=(",", ":")), item["error"])
        for item in data["knowledge"]["artifacts"])
    knowledge = KnowledgeContext.capture(_decode_registry(data["knowledge"]),
                                         snapshot, artifacts)
    if knowledge.revision != data["knowledge"]["revision"]:
        raise ValueError("Knowledge revision does not match captured sources")
    context = AnalysisContext(snapshot, data["scope"],
                              tuple(sorted(d.path for d in documents
                                           if d.role == "model")),
                              data["fullModel"], knowledge)
    return data["module"], context, data["options"]
