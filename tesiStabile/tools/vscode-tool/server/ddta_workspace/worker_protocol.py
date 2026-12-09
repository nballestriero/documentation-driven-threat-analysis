"""Encode immutable snapshots across a private JSON subprocess boundary.

References: VS-MOD-01–03, VS-RC-01, VS-DOC-03.
"""
import json
from pathlib import Path

from rdflib import BNode, Literal, URIRef
from rdflib.term import Identifier

from .workspace import ExtractedDocument, Snapshot


def _encode_term(term: Identifier) -> dict:
    """Preserve RDF term identity, including blank nodes and literal metadata."""
    if isinstance(term, URIRef):
        return {"kind": "iri", "value": str(term)}
    if isinstance(term, BNode):
        return {"kind": "blank", "value": str(term)}
    if isinstance(term, Literal):
        return {"kind": "literal", "value": str(term), "language": term.language,
                "datatype": str(term.datatype) if term.datatype is not None else None}
    raise ValueError(f"Unsupported RDF term: {type(term)}")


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


def encode_request(module: str, snapshot: Snapshot, options: dict) -> bytes:
    """Return a UTF-8 JSON request for the registered local adapter.

    Args:
        module: Trusted adapter import path from the engine registry.
        snapshot: Immutable documents and extracted triples.
        options: JSON-compatible analysis parameters.

    Returns:
        Serialized request, preserving source and RDF identities.
    """
    documents = [{"path": str(d.path), "role": d.role, "text": d.text,
                  "version": d.version, "error": d.error,
                  "triples": [[_encode_term(t) for t in triple] for triple in d.triples]}
                 for d in snapshot.documents]
    return json.dumps({"module": module, "options": options,
                       "revision": snapshot.revision, "documents": documents},
                      allow_nan=False).encode("utf-8")


def decode_request(payload: bytes) -> tuple[str, Snapshot, dict]:
    """Decode the parent request into the adapter's existing input types.

    Raises:
        ValueError: Invalid JSON or unsupported RDF term representation.
    """
    data = json.loads(payload)
    documents = tuple(ExtractedDocument(
        Path(d["path"]), d["role"], d["text"], d["version"],
        frozenset(tuple(_decode_term(t) for t in triple) for triple in d["triples"]),
        d["error"]) for d in data["documents"])
    return data["module"], Snapshot(data["revision"], documents), data["options"]
