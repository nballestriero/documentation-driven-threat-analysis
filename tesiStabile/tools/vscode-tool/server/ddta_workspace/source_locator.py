"""Resolve common semantic evidence against versioned source contributions."""
from dataclasses import dataclass
from pathlib import Path
from rdflib import URIRef

from .positions import position
from .worker_protocol import _decode_term
from .workspace import ProjectIndex


@dataclass(frozen=True)
class LocatedEvidence:
    """One verified original source range and its semantic presentation role."""

    path: Path
    span: tuple[int, int]
    role: str
    description: str
    precision: str = "term"
    revision: int | None = None

    def range(self, index: ProjectIndex) -> dict:
        """Convert the stored interval to LSP coordinates for its revision.

        Raises:
            ValueError: The source index has changed since localization.
        """
        if self.revision is not None and self.revision != index.revision:
            raise ValueError("Cannot render a stale source location")
        text = index.documents[self.path].text
        return {"start": position(text, self.span[0]), "end": position(text, self.span[1])}


def locate(index: ProjectIndex, evidence: list[dict], *,
           revision: int | None = None) -> list[LocatedEvidence]:
    """Locate observed triples and anchor resource or missing expectations.

    Args:
        index: Current project index, coherent with the analysis revision.
        evidence: Common engine-produced semantic evidence records.
        revision: Expected document revision, if supplied by the caller.

    Returns:
        Distinct positions; unresolved evidence is not guessed. A known
        contributing document can provide an explicit document-level anchor.

    Raises:
        ValueError: The supplied revision is not the current index revision.

    Notes:
        References are matched using RDF terms, never text or local names.
        For a resource, use subject occurrences; if no subject occurrence is
        available, an exact object occurrence can identify the resource.
        Knowledge and project occurrences are never interchanged.
    References:
        VS-LOC-01 through VS-LOC-08.
    """
    if revision is not None and revision != index.revision:
        raise ValueError("Cannot locate evidence against a stale source revision")
    result: list[LocatedEvidence] = []
    for item in evidence:
        try:
            doc_role = {"project": "model", "knowledge": "knowledge"}[item["graph"]]
            subject = _decode_term(item["subject"])
            kind = item["kind"]
            role = item.get("role", "primary")
            if role not in ("primary", "context") or kind not in ("triple", "missing", "resource"):
                continue
            triple = (subject, URIRef(item["predicate"]), _decode_term(item["object"])) if kind == "triple" else None
            focus = item["focus"] if triple is not None else "subject"
            if focus not in ("subject", "predicate", "object"):
                continue
        except (KeyError, TypeError, ValueError):
            continue
        description = item.get("description", "")
        if not isinstance(description, str):
            description = ""
        # Index subjects narrows the search to actual contributing files.
        paths = set(index.locations(subject))
        if triple is None:
            paths.update(index.referenced_by(subject))
        exact = []
        references = []
        fallback = []
        for path in sorted(paths):
            doc = index.documents[path]
            if doc.role != doc_role or doc.error is not None:
                continue
            contributes = (triple in doc.triples if triple is not None else
                           any(t[0] == subject or t[2] == subject for t in doc.triples))
            if not contributes:
                continue
            local = []
            local_references = []
            for occurrence in doc.occurrences:
                if triple is not None:
                    if occurrence.triple == triple:
                        local.append(LocatedEvidence(
                            path, getattr(occurrence, focus), role, description,
                            revision=index.revision))
                elif occurrence.triple[0] == subject:
                    local.append(LocatedEvidence(
                        path, occurrence.subject, role, description,
                        revision=index.revision))
                elif occurrence.triple[2] == subject:
                    local_references.append(LocatedEvidence(
                        path, occurrence.object, role, description,
                        revision=index.revision))
            exact.extend(local)
            references.extend(local_references)
            if not local and not local_references:
                fallback.append(LocatedEvidence(
                    path, (0, 0), role, description, "document",
                    index.revision))
        # A resource is best identified by its declaration, not every use.
        # Exact triple evidence retains every actual occurrence, including
        # duplicates in other documents and unlocated document contributions.
        if triple is not None:
            result.extend(exact + fallback)
        else:
            result.extend(exact or references or fallback)
    return list(dict.fromkeys(result))
