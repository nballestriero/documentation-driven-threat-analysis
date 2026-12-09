"""Versioned document extraction and incremental RDF indexing.

References: VS-DOC-01–04, VS-INDEX-01–06, VS-CTX-01–03.
"""
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import yaml
from rdflib import BNode, Graph, URIRef
from rdflib.term import Identifier

Triple = tuple[Identifier, Identifier, Identifier]


@dataclass(frozen=True)
class ProjectConfig:
    """Explicit project and knowledge source selection."""

    root: Path
    framework_root: Path
    project: str
    model_patterns: tuple[str, ...]
    knowledge_patterns: tuple[str, ...]

    @classmethod
    def load(cls, root: Path) -> "ProjectConfig":
        """Read configuration relative to the project, not the current directory."""
        root = root.resolve()
        data = yaml.safe_load((root / "ddta-project.yaml").read_text(encoding="utf-8"))
        keys = {"project", "frameworkRoot", "model", "knowledge"}
        if not isinstance(data, dict) or set(data) != keys:
            raise ValueError("Expected project, frameworkRoot, model, knowledge")
        for key in ("project", "frameworkRoot"):
            if not isinstance(data[key], str) or not data[key].strip():
                raise ValueError(f"Invalid {key}")
        for key in ("model", "knowledge"):
            if not isinstance(data[key], list) or not data[key] or any(
                not isinstance(p, str) or not p or Path(p).is_absolute()
                or ".." in Path(p).parts for p in data[key]
            ):
                raise ValueError(f"Invalid project-relative patterns: {key}")
        return cls(root, (root / data["frameworkRoot"]).resolve(), data["project"],
                   tuple(data["model"]), tuple(data["knowledge"]))

    def sources(self) -> dict[Path, str]:
        """Discover explicitly selected files; reject ambiguous source roles."""
        result: dict[Path, str] = {}
        for role, patterns in (("model", self.model_patterns),
                               ("knowledge", self.knowledge_patterns)):
            for pattern in patterns:
                matches = sorted(self.root.glob(pattern))
                for path in matches:
                    if not path.is_file() or path.suffix.lower() != ".ttl":
                        continue
                    path = path.resolve()
                    if not path.is_relative_to(self.root):
                        raise ValueError(f"Source outside project: {path}")
                    if path in result and result[path] != role:
                        raise ValueError(f"Source has two roles: {path}")
                    result[path] = role
        return result


@dataclass(frozen=True)
class ExtractedDocument:
    """Immutable contribution of one document; no invented source positions."""

    path: Path
    role: str
    text: str
    version: int | None
    triples: frozenset[Triple]
    error: str | None = None


class Extractor(Protocol):
    """Boundary between document format and project knowledge."""

    def extract(self, path: Path, role: str, text: str,
                version: int | None) -> ExtractedDocument:
        """Return source contribution or explicit extraction failure."""
        ...


class TurtleExtractor:
    """Extract complete Turtle; invalid buffers contribute no stale triples."""

    def extract(self, path: Path, role: str, text: str,
                version: int | None) -> ExtractedDocument:
        """Parse one text snapshot with the document URI as base IRI.

        Notes:
            Blank nodes are scoped to this parse by RDFLib. Exact token ranges
            are not supplied by this extractor; the source URI is retained.
        """
        graph = Graph()
        try:
            graph.parse(data=text, format="turtle", publicID=path.as_uri())
        except Exception as exc:
            return ExtractedDocument(path, role, text, version, frozenset(), str(exc))
        return ExtractedDocument(path, role, text, version, frozenset(graph))


@dataclass(frozen=True)
class Snapshot:
    """Coherent immutable set of document contributions at a revision."""

    revision: int
    documents: tuple[ExtractedDocument, ...]

    @property
    def complete(self) -> bool:
        """Indicate parse completeness, not semantic validity."""
        return all(doc.error is None for doc in self.documents)

    def graph(self, role: str) -> Graph:
        """Materialize an independent graph for the requested source role."""
        if role not in {"model", "knowledge"}:
            raise ValueError(f"Unknown graph role: {role}")
        graph = Graph()
        for doc in self.documents:
            if doc.role == role:
                if doc.error is not None:
                    raise ValueError(f"Incomplete snapshot: {doc.path}")
                for triple in doc.triples:
                    graph.add(triple)
        return graph


class ProjectIndex:
    """Maintain per-document triples and reverse indexes without reparsing peers.

    Notes:
        Single-writer component. A future server serializes updates; workers
        receive immutable snapshots rather than live mutable index objects.
        No filesystem output is produced.
    """

    def __init__(self, config: ProjectConfig, extractor: Extractor | None = None):
        self.config = config
        self.extractor = extractor or TurtleExtractor()
        self.documents: dict[Path, ExtractedDocument] = {}
        self.subjects: dict[Identifier, set[Path]] = defaultdict(set)
        self.references: dict[Identifier, set[Path]] = defaultdict(set)
        self.revision = 0
        self.parse_count = 0

    def refresh(self) -> set[Path]:
        """Reconcile discovery and disk contents, preserving open buffers.

        Returns:
            Paths whose contributions changed. Discovery scans selected files;
            unchanged content is not parsed again.
        """
        sources = self.config.sources()
        changed: set[Path] = set()
        for path in set(self.documents) - set(sources):
            if self.documents[path].version is None:
                self._replace(path, None)
                changed.add(path)
        for path, role in sources.items():
            old = self.documents.get(path)
            if old is not None and old.version is not None:
                continue
            if self._update(path, role, path.read_text(encoding="utf-8-sig"), None):
                changed.add(path)
        return changed

    def update_buffer(self, path: Path, text: str, version: int) -> bool:
        """Index a selected unsaved buffer; reject stale buffer versions."""
        path = path.resolve()
        old = self.documents.get(path)
        if old is None:
            raise ValueError(f"Document not indexed: {path}")
        if old.version is not None and version <= old.version:
            return False
        return self._update(path, old.role, text, version)

    def close_buffer(self, path: Path) -> bool:
        """Revert to saved content, or remove a deleted document."""
        path = path.resolve()
        old = self.documents.get(path)
        if old is None or old.version is None:
            return False
        if path not in self.config.sources():
            self._replace(path, None)
            return True
        return self._update(path, old.role, path.read_text(encoding="utf-8-sig"), None)

    def _update(self, path: Path, role: str, text: str, version: int | None) -> bool:
        """Reuse a parse for identical text, but record its new version."""
        old = self.documents.get(path)
        if old is not None and old.text == text and old.role == role:
            if old.version == version:
                return False
            new = ExtractedDocument(path, role, text, version, old.triples, old.error)
        else:
            new = self.extractor.extract(path, role, text, version)
            self.parse_count += 1
        self._replace(path, new)
        return True

    def _replace(self, path: Path, new: ExtractedDocument | None) -> None:
        """Replace only one contribution and its reverse-index entries."""
        old = self.documents.pop(path, None)
        for doc, add in ((old, False), (new, True)):
            if doc is None:
                continue
            for index, terms in ((self.subjects, {s for s, _, _ in doc.triples}),
                                 (self.references, {o for _, _, o in doc.triples
                                                   if isinstance(o, (URIRef, BNode))})):
                for term in terms:
                    if add:
                        index[term].add(path)
                    else:
                        index[term].discard(path)
                        if not index[term]:
                            del index[term]
        if new is not None:
            self.documents[path] = new
        self.revision += 1

    def locations(self, entity: Identifier) -> tuple[Path, ...]:
        """Return all documents with assertions about an RDF identity."""
        return tuple(sorted(self.subjects.get(entity, ())))

    def referenced_by(self, entity: Identifier) -> tuple[Path, ...]:
        """Return documents using the identity as an RDF object."""
        return tuple(sorted(self.references.get(entity, ())))

    def related_documents(self, path: Path) -> tuple[Path, ...]:
        """Find one-hop project dependencies, not a complete analysis context.

        Vocabulary IRIs not asserted as subjects in model files do not connect
        all documents using the same ontology. No inference is performed.
        """
        path = path.resolve()
        doc = self.documents[path]
        related = {path}
        for subject, _, obj in doc.triples:
            for term in (subject, obj):
                owners = {p for p in self.subjects.get(term, ())
                          if self.documents[p].role == "model"}
                if owners:
                    related.update(owners)
                    related.update(p for p in self.references.get(term, ())
                                   if self.documents[p].role == "model")
        return tuple(sorted(related))

    def snapshot(self) -> Snapshot:
        """Capture the current revision without reparsing or copying triples."""
        return Snapshot(self.revision, tuple(self.documents[p] for p in sorted(self.documents)))
