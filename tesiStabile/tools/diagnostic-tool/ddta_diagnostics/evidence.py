"""Engine-neutral RDF evidence records (DG-EVD-01 through DG-EVD-07)."""
from typing import Any, Literal, TypedDict, NotRequired

GraphRole = Literal["project", "knowledge"]
Focus = Literal["subject", "predicate", "object"]
EvidenceRole = Literal["primary", "context"]


class RdfTerm(TypedDict):
    """A serialized RDF term; blank identifiers are snapshot-local."""

    kind: Literal["iri", "blank", "literal"]
    value: str
    datatype: NotRequired[str | None]
    language: NotRequired[str | None]


class SemanticEvidence(TypedDict):
    """A semantic anchor, not a document coordinate or RDF assertion."""

    kind: Literal["resource", "triple", "missing"]
    graph: GraphRole
    subject: RdfTerm
    predicate: NotRequired[str]
    object: NotRequired[RdfTerm]
    focus: NotRequired[Focus]
    role: NotRequired[EvidenceRole]
    description: NotRequired[str]


def _term(data: Any) -> None:
    """Validate the JSON term envelope without depending on an RDF library."""
    if not isinstance(data, dict) or data.get("kind") not in (
        "iri", "blank", "literal"
    ) or not isinstance(data.get("value"), str):
        raise ValueError("Invalid RDF evidence term")
    if data["kind"] == "literal":
        if set(data) != {"kind", "value", "datatype", "language"}:
            raise ValueError("Literal evidence requires datatype and language")
        for key in ("datatype", "language"):
            if data[key] is not None and not isinstance(data[key], str):
                raise ValueError("Invalid literal metadata")
        if data["datatype"] is not None and data["language"] is not None:
            raise ValueError("Conflicting literal metadata")
    elif set(data) != {"kind", "value"} or not data["value"]:
        raise ValueError("Invalid IRI or blank identifier")


def validate_evidence(item: SemanticEvidence) -> SemanticEvidence:
    """Validate an evidence record without interpreting its domain meaning.

    Args:
        item: JSON-compatible semantic anchor from the recognizing engine.

    Returns:
        The same validated record, without classification or modification.

    Raises:
        ValueError: Unsupported structure, term, graph role or focus.

    Notes:
        A missing record identifies an expected relation or correspondence;
        it does not assert that every object of the predicate is absent.
        Context evidence is explanatory, not an independent finding.
    References:
        DG-EVD-01 through DG-EVD-05.
    """
    if not isinstance(item, dict) or item.get("kind") not in (
        "resource", "triple", "missing"
    ) or item.get("graph") not in ("project", "knowledge"):
        raise ValueError("Invalid evidence kind or graph")
    common = {"kind", "graph", "subject"}
    required = common | ({"predicate", "object", "focus"}
                         if item["kind"] == "triple" else
                         {"predicate"} if item["kind"] == "missing" else set())
    if not required <= set(item) or set(item) - required - {"role", "description"}:
        raise ValueError("Invalid evidence fields")
    if item.get("role", "primary") not in ("primary", "context"):
        raise ValueError("Invalid evidence role")
    if "description" in item and not isinstance(item["description"], str):
        raise ValueError("Invalid evidence description")
    _term(item["subject"])
    if "predicate" in item and (not isinstance(item["predicate"], str)
                                 or not item["predicate"]):
        raise ValueError("Invalid evidence predicate")
    if item["kind"] == "triple":
        _term(item["object"])
        if item["focus"] not in ("subject", "predicate", "object"):
            raise ValueError("Invalid evidence focus")
    return item
