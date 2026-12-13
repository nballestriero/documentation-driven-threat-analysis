"""Capture the same normative knowledge for editing and all local engines.

References: KC-01–06 in DDTA_VALIDATION_ARCHITECTURE.md.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import MappingProxyType
from typing import TYPE_CHECKING

from rdflib import Graph

from .workspace import ExtractedDocument, ProjectConfig, Snapshot, Triple
from .normative_artifact import NormativeArtifact

if TYPE_CHECKING:
    from ddta_vocabulary.api import Registry


def _graph(triples: frozenset[Triple]) -> Graph:
    """Materialize an independent graph from immutable RDF terms."""
    result = Graph()
    for triple in triples:
        result.add(triple)
    return result


def _reference_documents(snapshot: Snapshot) -> tuple[ExtractedDocument, ...]:
    """Select only the configured normative document contributions."""
    return tuple(doc for doc in snapshot.documents if doc.role == 'knowledge')


@dataclass(frozen=True)
class KnowledgeContext:
    """Read-only facade over the captured OWL vocabulary and references.

    Notes:
        Graph access always returns a copy. Reference identities are those
        extracted by ProjectIndex, so diagnostic source locations survive.
        Optional verified normative artifacts are isolated by name.
    """

    revision: str
    vocabulary: Registry
    reference_triples: frozenset[Triple]
    artifacts: tuple[NormativeArtifact, ...] = ()

    def artifact(self, name: str) -> NormativeArtifact | None:
        """Find an explicitly acquired knowledge component by its name."""
        return next((item for item in self.artifacts if item.name == name), None)

    def component_error(self, name: str) -> str | None:
        """Return a required component's unavailability without blocking peers."""
        item = self.artifact(name)
        return item.error if item is not None else f"Knowledge not configured: {name}"

    @property
    def active_modules(self) -> tuple[str, ...]:
        """Return the explicitly selected ontology modules."""
        return self.vocabulary.active_modules

    def ontology_graph(self) -> Graph:
        """Return the active OWL graph, never the mutable registry storage."""
        return self.vocabulary.graph()

    def reference_graph(self) -> Graph:
        """Return the independent graph of selected reference contributions."""
        return _graph(self.reference_triples)

    def comparison_graph(self) -> Graph:
        """Compose active OWL and references for the existing comparator."""
        result = self.ontology_graph()
        for triple in self.reference_triples:
            result.add(triple)
        return result

    @classmethod
    def capture(cls, vocabulary: Registry,
                snapshot: Snapshot,
                artifacts: tuple[NormativeArtifact, ...] = ()) -> KnowledgeContext:
        """Build an immutable version from a registry and indexed references.

        Args:
            vocabulary: Available registry with explicit active view.
            snapshot: Captured source contributions, including references.
            artifacts: Captured normative components and their status.

        Returns:
            Versioned knowledge whose RDF identities are preserved.

        Raises:
            ValueError: A selected normative document failed parsing.

        Notes:
            The revision describes the exact captured triples and provenance,
            not an equivalence class across arbitrary blank-node renamings.
        """
        docs = _reference_documents(snapshot)
        if any(doc.error is not None for doc in docs):
            raise ValueError('Incomplete normative reference document')
        references = frozenset(t for doc in docs for t in doc.triples)
        data = {
            'vocabulary': vocabulary.report(),
            'references': [
                {'path': str(doc.path), 'text': doc.text,
                 'triples': sorted(tuple(term.n3() for term in t)
                                   for t in doc.triples)}
                for doc in sorted(docs, key=lambda doc: str(doc.path))
            ],
        }
        if artifacts:
            if len({item.name for item in artifacts}) != len(artifacts):
                raise ValueError("Duplicate normative artifact")
            artifacts = tuple(sorted(artifacts, key=lambda item: item.name))
            data['artifacts'] = [item.revision_record() for item in artifacts]
        raw = json.dumps(data, ensure_ascii=False, sort_keys=True,
                         separators=(',', ':')).encode('utf-8')
        return cls(sha256(raw).hexdigest(), vocabulary, references, artifacts)


class KnowledgeService:
    """Acquire OWL once, refresh selected references, and swap atomically.

    Args:
        config: Project configuration with explicit available/active modules.

    Notes:
        The configured local framework supplies the Vocabulary Tool. The
        registry is not inferred from prefixes or project assertions. No
        network imports are followed. Reference edits reuse indexed triples.
    """

    def __init__(self, config: ProjectConfig) -> None:
        """Initialize the project-scoped normative knowledge service.

        Args:
            config: Explicit project configuration and framework root.
        Notes:
            KC-01/05: start with no acquired revision and pending reload.
            Register available framework import roots for the existing
            integration services. This constructor does not acquire RDF.
        """
        self.config = config
        self.current: KnowledgeContext | None = None
        self.error: str | None = None
        self._registry: Registry | None = None
        self._references: tuple[ExtractedDocument, ...] | None = None
        self._reload_pending = True
        self._ontology_error: str | None = None
        self.registry_loads = 0
        self.artifact_loads = 0
        self._artifacts: tuple[NormativeArtifact, ...] = ()
        self.last_verified_artifacts: tuple[NormativeArtifact, ...] = ()
        self._pattern_dependencies: set[Path] = set()
        self.pattern_loads = 0
        # The extension distribution contains the server and common library;
        # the configured framework supplies the shared vocabulary and RDF codec.
        for name in ('vocabulary-tool', 'diagnostic-tool', 'shacl-tool', 'pattern-tool',
                     'security-tool'):
            root = config.framework_root / 'tools' / name
            if root.is_dir() and str(root) not in sys.path:
                sys.path.insert(0, str(root))

    def _load_registry(self) -> Registry:
        """Read explicitly configured generated Turtle; do not generate OWL."""
        from ddta_vocabulary.api import OntologySource, Registry, load_vocabulary

        sources = self.config.ontology_modules
        active = self.config.active_modules
        self.registry_loads += 1
        if not sources:
            # Projects without selected OWL sources have an empty vocabulary.
            empty = MappingProxyType({})
            return Registry(empty, (), empty, ())
        registry = load_vocabulary(
            OntologySource(module, str(path), Graph().parse(path, format='turtle'))
            for module, path in sources)
        return registry.select_modules(active)

    def ontology_paths(self, *, active_only: bool = True) -> frozenset[Path]:
        """Return known source paths for targeted filesystem refresh events."""
        return frozenset(path for module, path in self.config.ontology_modules
                         if not active_only or module in self.config.active_modules)

    def shape_paths(self) -> frozenset[Path]:
        """Return explicit active shape sources and the selected generator rules."""
        paths = {path for _, path in self.config.shape_sources}
        if self.config.generate_shapes:
            paths.add(self.config.framework_root / 'tools/shacl-tool/standard/owl_to_shacl.yaml')
        if self.config.shacl_cases is not None:
            paths.add(self.config.shacl_cases)
        return frozenset(paths)

    def _load_artifacts(self) -> tuple[NormativeArtifact, ...]:
        """Acquire selected shapes through the specialist's public services.

        SHACL failures are isolated: no stale shape is sent as valid, and
        Contracts/Vocabulary retain their independent knowledge requirements.
        """
        if not self.config.shacl_enabled:
            return ()
        self.artifact_loads += 1
        try:
            from ddta_shacl.knowledge import acquire

            graph, metadata = acquire(self._registry, self.config.shape_sources,
                self.config.framework_root / 'tools/shacl-tool/standard/owl_to_shacl.yaml'
                if self.config.generate_shapes else None,
                mode=self.config.shacl_mode, cases=self.config.shacl_cases)
            result = (NormativeArtifact.capture('shacl', graph, metadata),)
            # Keep the last valid capture for audit only, never transmit stale
            # shapes as a valid replacement for failed active knowledge.
            self.last_verified_artifacts = result
            return result
        except Exception as exc:
            return (NormativeArtifact('shacl', error=str(exc) or type(exc).__name__),)

    def pattern_paths(self) -> frozenset[Path]:
        """Watch selected catalogs and their observed definition dependencies."""
        return frozenset(path for _, path in self.config.pattern_sources) | frozenset(
            self._pattern_dependencies)

    def _load_patterns(self, snapshot: Snapshot) -> tuple[NormativeArtifact, ...]:
        """Acquire the Pattern artifact without poisoning independent engines."""
        if not self.config.patterns_enabled:
            return ()
        self.pattern_loads += 1
        self._pattern_dependencies.clear()
        try:
            from pattern_knowledge import acquire

            reserved = {doc.path for doc in snapshot.documents} | self.ontology_paths(
                active_only=False) | self.shape_paths()
            graph, metadata = acquire(self._registry, self.config.pattern_sources,
                experimental=self.config.pattern_experimental,
                on_definition=self._pattern_dependencies.add, reserved=reserved)
            return (NormativeArtifact.capture('patterns', graph, metadata),)
        except Exception as exc:
            return (NormativeArtifact('patterns', error=str(exc) or type(exc).__name__),)

    def security_sources_changed(self, paths: set[Path]) -> bool:
        """Detect saved sources, including invalid or newly referenced files.

        Watching the selected catalog subtree is only a reload trigger. The
        loader still acquires exclusively manifest-listed sources (SE-02).
        """
        if paths.intersection(self.config.security_policy_sources):
            return True
        manifest = self.config.security_semantics_manifest
        return manifest is not None and any(
            path.is_relative_to(manifest.parent)
            and path.suffix.lower() in {'.yaml', '.yml', '.rq'}
            for path in paths)

    def _load_security(self, snapshot: Snapshot) -> tuple[NormativeArtifact, ...]:
        """Capture SEC-EXT/SEC-POL knowledge, isolating component failures (KC-08)."""
        if not self.config.security_enabled:
            return ()
        try:
            from ddta_security.knowledge import acquire

            patterns = next((item for item in self._artifacts
                             if item.name == "patterns"), None)
            knowledge = self._registry.graph()
            for doc in _reference_documents(snapshot):
                if doc.error is not None:
                    raise ValueError("Incomplete normative reference document")
                for triple in doc.triples:
                    knowledge.add(triple)
            graph, metadata = acquire(
                knowledge, self.config.security_policy_sources, patterns,
                semantics_manifest=self.config.security_semantics_manifest)
            return (NormativeArtifact.capture("security", graph, metadata),)
        except Exception as exc:
            return (NormativeArtifact("security", error=str(exc) or type(exc).__name__),)

    def refresh(self, snapshot: Snapshot, *, reload_ontology: bool = False,
                reload_shapes: bool = False, reload_patterns: bool = False,
                reload_security: bool = False) -> KnowledgeContext | None:
        """Return the current context or retain the last valid one on failure.

        Args:
            snapshot: Current indexed document contributions.
            reload_ontology: Explicit or active-source reload request.
            reload_shapes: Saved active SHACL source changed.
            reload_patterns: Saved pattern catalog or definition changed.
            reload_security: Saved security requirement or evaluation source changed.

        Returns:
            Last successfully captured knowledge, or None before first success.

        Notes:
            A failed OWL or reference reload blocks new analysis through error.
            A failed SHACL or Patterns reload marks only its component unavailable.
            Ordinary model edits never retry an ontology load or rebuild the
            vocabulary. A subsequent explicit reload retries the source.
        """
        references = _reference_documents(snapshot)
        overlap = self._pattern_dependencies & {doc.path for doc in snapshot.documents}
        if overlap and any(item.name == "patterns" and item.error is None
                           for item in self._artifacts):
            reload_patterns = True
        if reload_ontology:
            self._reload_pending = True
        if (not self._reload_pending and not reload_shapes and not reload_patterns
                and not reload_security and references == self._references):
            return self.current
        self._references = references
        if self._reload_pending:
            self._reload_pending = False
            try:
                self._registry = self._load_registry()
                self._ontology_error = None
                reload_shapes = True
                reload_patterns = True
            except Exception as exc:
                # Preserve the last complete context; a model/reference edit
                # must never conceal an unsuccessful normative reload.
                self._ontology_error = str(exc) or type(exc).__name__
        if self._ontology_error is not None:
            self.error = self._ontology_error
            return self.current
        try:
            if self._registry is None:
                raise ValueError('No valid ontology registry; reload required')
            if reload_shapes:
                self._artifacts = tuple(item for item in self._artifacts
                                        if item.name != "shacl") + self._load_artifacts()
            if reload_patterns:
                self._artifacts = tuple(item for item in self._artifacts
                                        if item.name != "patterns") + self._load_patterns(snapshot)
            self._artifacts = tuple(item for item in self._artifacts
                                    if item.name != "security") + self._load_security(snapshot)
            candidate = KnowledgeContext.capture(self._registry, snapshot,
                                                 self._artifacts)
        except Exception as exc:
            self.error = str(exc) or type(exc).__name__
            return self.current
        self.current = candidate
        self.error = None
        return candidate
