"""Immutable captured knowledge contribution (KC-07/08, INT-API-04)."""
from dataclasses import dataclass
import json

from rdflib import Graph

from .workspace import Triple


@dataclass(frozen=True)
class NormativeArtifact:
    """Versioned RDF knowledge with JSON metadata and an isolated error.

    Notes:
        No specialist import is required to transport the artifact. Only its
        acquiring service can certify it; a failed artifact has no usable graph.
        JSON metadata is stored as immutable text, never a shared mutable dict.
    """

    name: str
    triples: frozenset[Triple] = frozenset()
    metadata_json: str = "{}"
    error: str | None = None

    @classmethod
    def capture(cls, name: str, graph: Graph, metadata: dict) -> "NormativeArtifact":
        """Freeze a verified RDF graph and JSON-compatible provenance."""
        return cls(name, frozenset(graph), json.dumps(
            metadata, ensure_ascii=False, sort_keys=True, allow_nan=False,
            separators=(",", ":")))

    def graph(self) -> Graph:
        """Return a fresh graph; reject an unavailable artifact."""
        if self.error is not None:
            raise ValueError(self.error)
        result = Graph()
        for triple in self.triples:
            result.add(triple)
        return result

    def metadata(self) -> dict:
        """Return an independent copy of the captured metadata."""
        return json.loads(self.metadata_json)

    def revision_record(self) -> dict:
        """Return captured content and identities for the context hash."""
        return {"name": self.name, "error": self.error,
                "metadata": self.metadata(),
                "triples": sorted(tuple(term.n3() for term in t)
                                  for t in self.triples)}
