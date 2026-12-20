"""Adapt existing catalog and projection findings to the public wire contract."""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import asdict
from typing import Any

from rdflib import URIRef

from .graphic_catalog import Catalog, Check
from .revisions import canonical_json
from .view_selection import ViewSelection


def failure(code: str, phase: str, error: Exception | str) -> dict[str, Any]:
    """Report a boundary failure without inventing RDF evidence."""
    return {"code": code, "severity": "error", "phase": phase,
            "message": str(error) or type(error).__name__, "references": []}


def catalog_findings(catalog: Catalog, checks: Iterable[Check]) -> list[dict]:
    """Retain the check's exact rule IDs, original guide spans and fields."""
    identities = {rule.id: rule for rule in catalog.rules}
    result = []
    for check in checks:
        targets = {identities[identity].target for identity in check.rules
                   if identity in identities}
        result.append({
            "code": check.code, "severity": check.severity, "phase": "catalog",
            "message": check.message,
            "references": sorted(target for target in targets if target is not None),
            "details": {
                "rules": list(check.rules),
                "origins": [asdict(origin) for origin in check.origins],
                "changedFields": list(check.changed_fields),
            },
        })
    return result


# Legacy projector records already carry the following explicit RDF coordinates.
_REFERENCE_FIELDS = (
    "individual", "rdfSubject", "rdfPredicate", "rdfObject", "subject",
    "source", "target", "channel", "function", "parent", "individuals",
    "parents", "wrappers",
)


def projection_findings(
    records: Iterable[dict], selection: ViewSelection,
) -> list[dict]:
    """Publish graphics-only findings; reference only verified selected IRIs.

    Unresolved QName text and canonical blank-node labels remain descriptive
    details; neither is mislabeled as an RDF individual IRI.
    """
    iris = {str(term) for triple in selection.triples for term in triple
            if isinstance(term, URIRef)}
    result = []
    for record in records:
        references = set()
        for key in _REFERENCE_FIELDS:
            value = record.get(key)
            if isinstance(value, str) and value in iris:
                references.add(value)
            elif isinstance(value, (tuple, list, dict)):
                references.update(x for x in value if isinstance(x, str) and x in iris)
        result.append({
            "code": record["code"], "severity": record["severity"],
            "phase": "projection",
            "message": record.get("message") or record["code"].replace("_", " "),
            "references": sorted(references),
            "details": {key: value for key, value in record.items()
                        if key not in {"code", "severity", "message"}},
        })
    return result


def ordered(findings: Iterable[dict]) -> list[dict]:
    """Make finding order reproducible while retaining distinct evidence."""
    return sorted(findings, key=lambda item: (
        item["phase"], item["code"], canonical_json(item),
    ))
