"""Acquire and restore resolved pattern knowledge (PAT-INT-01/02)."""
from collections.abc import Callable
from hashlib import sha256
from pathlib import Path
from typing import TYPE_CHECKING

from rdflib import Graph, URIRef

from pattern_engine import (compile_query, discover, require, resolve, triples,
                            validate_vocabulary)

if TYPE_CHECKING:
    from ddta_vocabulary.api import Registry


def acquire(vocabulary: "Registry", sources: tuple[tuple[str, Path], ...], *,
            experimental: bool, on_definition: Callable[[Path], None],
            reserved: set[Path]) -> tuple[Graph, dict]:
    """Capture selected catalogs, resolve inheritance and validate vocabulary.

    Args:
        vocabulary: Explicit active ontology registry.
        sources: Owned Markdown catalogs of active modules only.
        experimental: Explicit permission to load proposed definitions.
        on_definition: Dependency registration, including missing files.
        reserved: Paths already assigned other source roles.

    Returns:
        Union of resolved triples with per-pattern membership and provenance.

    Raises:
        ValueError: Invalid ownership, dependency, definition or vocabulary.
    """
    active = set(vocabulary.active_modules)
    registry = {}
    provenance = {}
    identities = set()
    hashes = {}
    for module, catalog in sources:
        require(module in active, "Pattern catalog belongs to inactive module")
        require(catalog not in reserved, "Pattern catalog has another source role")
        hashes[catalog] = sha256(catalog.read_bytes()).hexdigest()

        def dependency(path: Path) -> None:
            """Track only local definitions, never model or OWL sources."""
            require(path.is_relative_to(catalog.parent) and path.suffix.lower() == '.ttl',
                    "Pattern definition must be local Turtle below its catalog")
            on_definition(path)
            require(path not in reserved, "Pattern definition has another source role")
            if path.is_file():
                hashes[path] = sha256(path.read_bytes()).hexdigest()

        for key, (card, path) in discover([catalog], on_definition=dependency).items():
            require(card['module'] == module, f"{key}: contradictory catalog ownership")
            require(key not in registry and card['iri'] not in identities,
                    f"{key}: duplicate pattern identity")
            registry[key] = (card, path)
            identities.add(card['iri'])
            provenance[key] = {"catalog": str(catalog), "definition": str(path)}
    require(registry, "No selected patterns")
    graph = Graph()
    resolved = {}
    skipped = []
    ontology = vocabulary.graph()
    for key in sorted(registry):
        if not experimental and registry[key][0]['status'] != 'approved':
            skipped.append(key)
            continue
        pattern = resolve(registry, key, experimental)
        validate_vocabulary(pattern, ontology, active)
        compile_query(pattern)
        graph += pattern['graph']
        resolved[key] = pattern
    ordered = {triple: i for i, triple in enumerate(triples(graph))}
    entries = []
    for key, pattern in resolved.items():
        entries.append({"id": key, "metadata": pattern['metadata'],
                        "namespaces": sorted(pattern['namespaces']),
                        "distinct": pattern['distinct'],
                        "modules": sorted(pattern['modules']),
                        "ancestors": pattern['ancestors'],
                        "roles": [str(role) for role in pattern['roles']],
                        "membership": sorted(ordered[t] for t in pattern['graph']),
                        "provenance": [provenance[k] for k in pattern['ancestors'] + [key]]})
    for path, digest in hashes.items():
        require(sha256(path.read_bytes()).hexdigest() == digest,
                f"Pattern source changed during acquisition: {path}")
    return graph, {"patterns": entries, "excludedProposed": skipped,
                   "experimental": experimental,
                   "sources": [{"path": str(path), "sha256": digest}
                               for path, digest in sorted(hashes.items())]}


def restore(graph: Graph, entry: dict) -> dict:
    """Restore one resolved graph from membership in the captured union.

    No file reads, Turtle parsing or re-resolution of inherited definitions.
    The common request preserves RDF terms and the artifact revision.
    """
    ordered = triples(graph)
    indices = entry['membership']
    require(indices == sorted(set(indices)) and all(type(i) is int and
            0 <= i < len(ordered) for i in indices), "Invalid pattern membership")
    result = Graph()
    for index in indices:
        result.add(ordered[index])
    return {"graph": result, "metadata": entry['metadata'],
            "namespaces": set(entry['namespaces']), "distinct": entry['distinct'],
            "modules": set(entry['modules']), "ancestors": entry['ancestors'],
            "roles": [URIRef(role) for role in entry['roles']]}
