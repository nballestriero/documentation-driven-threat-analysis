"""Acquire validated SECURITY knowledge (SEC-EXT, SEC-POL, KC-07/08).

The common context already captures ontology/reference RDF and provenance.
Only validated requirement policies and evaluation semantics are added here.
"""
from hashlib import sha256
from pathlib import Path
from typing import Protocol

from rdflib import Graph

from .policies import parse_policies
from .specialist import validate_knowledge


class PatternArtifact(Protocol):
    """Minimal read-only dependency on captured pattern knowledge."""

    error: str | None

    def metadata(self) -> dict:
        """Return captured metadata."""
        ...


def acquire(knowledge: Graph, sources: tuple[Path, ...],
            patterns: PatternArtifact | None, *,
            semantics_manifest: Path | None = None) -> tuple[Graph, dict]:
    """Validate the active specialist declarations and snapshot policy sources.

    Args:
        knowledge: Captured ontology and reference triples, not model data.
        sources: Explicit local YAML policy files.
        patterns: Previously acquired, resolved pattern catalog artifact.
        semantics_manifest: Optional explicitly selected evaluation catalog.

    Returns:
        Empty RDF contribution and JSON-compatible validated policy metadata.

    Raises:
        ValueError: Invalid specialist knowledge, pattern dependency or policy.
        OSError: A configured source cannot be read.
    """
    issues = validate_knowledge(knowledge)
    if issues:
        raise ValueError("; ".join(f"{i['code']} {i['subject']}: {i['detail']}"
                                   for i in issues))
    roles = {}
    if sources:
        if patterns is None or patterns.error is not None:
            raise ValueError("Security policies require valid pattern knowledge")
        roles = {entry['id']: {'roles': entry['roles']}
                 for entry in patterns.metadata()['patterns']}
    policies, provenance, ids = [], [], set()
    for path in sources:
        raw = path.read_bytes()
        digest = sha256(raw).hexdigest()
        records = parse_policies(raw.decode('utf-8-sig'), roles, knowledge)
        for rule in records:
            if rule['id'] in ids:
                raise ValueError(f"Duplicate policy ID: {rule['id']}")
            ids.add(rule['id'])
        policies.extend(records)
        provenance.append({'path': str(path), 'sha256': digest,
                           'policyIds': [rule['id'] for rule in records]})
    for source in provenance:
        if sha256(Path(source['path']).read_bytes()).hexdigest() != source['sha256']:
            raise ValueError(f"Policy changed during acquisition: {source['path']}")
    metadata = {'policies': policies, 'sources': provenance,
                'specialistValidation': 'passed'}
    if semantics_manifest is not None:
        from .semantics import load_semantics

        captured = load_semantics(semantics_manifest).metadata()
        captured['manifestPath'] = str(semantics_manifest)
        metadata['evaluationSemantics'] = captured
    return Graph(), metadata
