"""Versioned document extraction and incremental RDF indexing.

References: VS-DOC-01–04, VS-INDEX-01–06, VS-CTX-01–03.
"""
from collections import defaultdict
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Literal, Protocol

import re

import yaml
from rdflib import BNode, Graph, URIRef
from rdflib.term import Identifier

from ddta_rdf import (
    Occurrence, ParseIssue, RdfSource, Triple, TurtleRegion, acquire_source,
    materialize_graph,
)
from .document_regions import check_line_endings


@dataclass(frozen=True)
class DocumentationContextPolicy:
    """Explicit immutable configuration of the documentary default."""

    include_current: bool
    include_ancestors: bool
    include_siblings: bool
    descendants_depth: int | None

    @classmethod
    def load(cls, value: object) -> "DocumentationContextPolicy":
        """Validate all four fields of the current project policy contract."""
        flags = ("includeCurrent", "includeAncestors", "includeSiblings")
        if (not isinstance(value, dict)
                or set(value) != {*flags, "descendantsDepth"}
                or any(type(value[key]) is not bool for key in flags)):
            raise ValueError("Invalid documentation.context inclusion policy")
        depth = value["descendantsDepth"]
        if depth is not None and (type(depth) is not int or depth < 0):
            raise ValueError("Invalid documentation.context descendantsDepth")
        return cls(value["includeCurrent"], value["includeAncestors"],
                   value["includeSiblings"], depth)


@dataclass(frozen=True)
class ProjectConfig:
    """Explicit project and knowledge source selection."""

    root: Path
    framework_root: Path
    project: str
    model_patterns: tuple[str, ...]
    knowledge_patterns: tuple[str, ...]
    ontology_modules: tuple[tuple[str, Path], ...] = ()
    active_modules: tuple[str, ...] = ()
    shacl_enabled: bool = False
    generate_shapes: bool = False
    shape_sources: tuple[tuple[str, Path], ...] = ()
    shacl_mode: str = "candidate"
    shacl_cases: Path | None = None
    patterns_enabled: bool = False
    pattern_sources: tuple[tuple[str, Path], ...] = ()
    pattern_experimental: bool = False
    security_enabled: bool = False
    security_policy_sources: tuple[Path, ...] = ()
    security_semantics_manifest: Path | None = None
    documentation_scope: Literal["complete", "partial"] | None = None
    documentation_context: DocumentationContextPolicy | None = None

    @classmethod
    def load(cls, root: Path) -> "ProjectConfig":
        """Read configuration relative to the project, not the current directory."""
        root = root.resolve()
        data = yaml.safe_load((root / "ddta-project.yaml").read_text(encoding="utf-8"))
        keys = {"project", "frameworkRoot", "model", "knowledge"}
        optional = {"ontologyModules", "activeModules", "moduleKnowledge", "shacl", "patterns", "security", "documentation"}
        if (not isinstance(data, dict) or not keys <= set(data)
                or set(data) - keys - optional):
            raise ValueError("Expected project, frameworkRoot, model, knowledge")
        for key in ("project", "frameworkRoot"):
            if not isinstance(data[key], str) or not data[key].strip():
                raise ValueError(f"Invalid {key}")
        for key in ("model", "knowledge"):
            if not isinstance(data[key], list) or (key == "model" and not data[key]) or any(
                not isinstance(p, str) or not p or Path(p).is_absolute()
                or ".." in Path(p).parts for p in data[key]
            ):
                raise ValueError(f"Invalid project-relative patterns: {key}")
        modules = data.get("ontologyModules", {})
        active = data.get("activeModules", [])
        if (("ontologyModules" in data) != ("activeModules" in data)
                or not isinstance(modules, dict) or not isinstance(active, list)
                or ("ontologyModules" in data and not modules)
                or any(not isinstance(m, str) or not re.fullmatch(
                    r"[a-z][a-z0-9_-]*", m) for m in modules)
                or any(not isinstance(m, str) or m not in modules for m in active)
                or len(active) != len(set(active))):
            raise ValueError("Invalid explicit ontology module selection")
        module_paths = []
        for module, value in sorted(modules.items()):
            if (not isinstance(value, str) or not value
                    or Path(value).is_absolute() or ".." in Path(value).parts):
                raise ValueError(f"Invalid local ontology path: {module}")
            path = (root / value).resolve()
            if not path.is_relative_to(root) or path.suffix.lower() != ".ttl":
                raise ValueError(f"Expected project-relative OWL TTL: {module}")
            module_paths.append((module, path))
        if len({path for _, path in module_paths}) != len(module_paths):
            raise ValueError("Ontology source assigned to multiple modules")
        scoped = data.get("moduleKnowledge", {})
        if not isinstance(scoped, dict) or set(scoped) - modules.keys():
            raise ValueError("Unknown module in moduleKnowledge")
        patterns = list(data["knowledge"])
        for module, values in scoped.items():
            if not isinstance(values, list) or any(
                not isinstance(p, str) or not p or Path(p).is_absolute()
                or ".." in Path(p).parts for p in values
            ):
                raise ValueError(f"Invalid module knowledge patterns: {module}")
            if module in active:
                patterns.extend(values)
        shape_sources = []
        generate_shapes = False
        shacl_mode = "candidate"
        shacl_cases = None
        if "shacl" in data:
            shapes = data["shacl"]
            if (not modules or not isinstance(shapes, dict)
                    or not {"generate", "moduleSources", "mode"} <= set(shapes)
                    or set(shapes) - {"generate", "moduleSources", "mode", "cases"}
                    or shapes["mode"] not in ("candidate", "qualified")
                    or (shapes["mode"] == "qualified") != ("cases" in shapes)
                    or type(shapes["generate"]) is not bool
                    or not isinstance(shapes["moduleSources"], dict)
                    or set(shapes["moduleSources"]) - modules.keys()):
                raise ValueError("Invalid explicit SHACL selection")
            generate_shapes = shapes["generate"]
            shacl_mode = shapes["mode"]
            if "cases" in shapes:
                value = shapes["cases"]
                if (not isinstance(value, str) or not value
                        or Path(value).is_absolute() or ".." in Path(value).parts):
                    raise ValueError("Invalid project-relative SHACL cases path")
                shacl_cases = (root / value).resolve()
                if not shacl_cases.is_relative_to(root) or shacl_cases.suffix.lower() != ".json":
                    raise ValueError("SHACL cases must be local JSON")
            owners = {}
            for module, values in sorted(shapes["moduleSources"].items()):
                if not isinstance(values, list):
                    raise ValueError("SHACL moduleSources requires file lists")
                for value in values:
                    if (not isinstance(value, str) or not value
                            or Path(value).is_absolute() or ".." in Path(value).parts):
                        raise ValueError("Invalid project-relative SHACL path")
                    path = (root / value).resolve()
                    if not path.is_relative_to(root) or path.suffix.lower() != ".md":
                        raise ValueError("SHACL source must be local Markdown")
                    if path in owners:
                        raise ValueError("Duplicate SHACL source ownership")
                    owners[path] = module
                    if module in active:
                        shape_sources.append((module, path))
        pattern_sources = []
        pattern_experimental = False
        if "patterns" in data:
            selection = data["patterns"]
            if (not modules or not isinstance(selection, dict)
                    or set(selection) != {"moduleSources", "experimental"}
                    or type(selection["experimental"]) is not bool
                    or not isinstance(selection["moduleSources"], dict)
                    or set(selection["moduleSources"]) - modules.keys()):
                raise ValueError("Invalid explicit Patterns selection")
            pattern_experimental = selection["experimental"]
            owners = set()
            for module, values in sorted(selection["moduleSources"].items()):
                if not isinstance(values, list):
                    raise ValueError("Patterns moduleSources requires file lists")
                for value in values:
                    if (not isinstance(value, str) or not value
                            or Path(value).is_absolute() or ".." in Path(value).parts):
                        raise ValueError("Invalid project-relative pattern catalog")
                    path = (root / value).resolve()
                    if not path.is_relative_to(root) or path.suffix.lower() != ".md":
                        raise ValueError("Pattern catalog must be local Markdown")
                    if path in owners or path in {source for _, source in shape_sources}:
                        raise ValueError("Duplicate normative source ownership")
                    owners.add(path)
                    if module in active:
                        pattern_sources.append((module, path))
        # SEC-POL: explicit local policies; absence leaves existing projects unchanged.
        security_sources = []
        semantics_manifest = None
        if "security" in data:
            selection = data["security"]
            if ("security" not in active or not isinstance(selection, dict)
                    or "policySources" not in selection
                    or set(selection) - {"policySources", "semanticsManifest"}
                    or not isinstance(selection["policySources"], list)):
                raise ValueError("Invalid SECURITY selection")
            for value in selection["policySources"]:
                if (not isinstance(value, str) or not value
                        or Path(value).is_absolute() or ".." in Path(value).parts):
                    raise ValueError("Invalid project-relative security policy")
                path = (root / value).resolve()
                if (not path.is_relative_to(root)
                        or path.suffix.lower() not in {".yaml", ".yml"}
                        or path in security_sources):
                    raise ValueError("Expected unique local YAML security policies")
                security_sources.append(path)
            if "semanticsManifest" in selection:
                value = selection["semanticsManifest"]
                if (not isinstance(value, str) or not value
                        or Path(value).is_absolute() or ".." in Path(value).parts):
                    raise ValueError("Invalid project-relative security semantics manifest")
                semantics_manifest = (root / value).resolve()
                if (not semantics_manifest.is_relative_to(root)
                        or semantics_manifest.suffix.lower() not in {".yaml", ".yml"}
                        or semantics_manifest in security_sources):
                    raise ValueError("Expected a separate local YAML semantics manifest")
            if security_sources and "patterns" not in data:
                raise ValueError("Security policies require configured patterns")
        # Presence explicitly activates the documentary services; scope is
        # a project-author declaration, not something inferred from globs.
        documentation_scope = None
        documentation_context = None
        if "documentation" in data:
            selection = data["documentation"]
            if (not isinstance(selection, dict)
                    or "scope" not in selection
                    or set(selection) - {"scope", "context"}
                    or selection["scope"] not in ("complete", "partial")):
                raise ValueError("Invalid explicit documentation selection")
            documentation_scope = selection["scope"]
            if "context" in selection:
                documentation_context = DocumentationContextPolicy.load(
                    selection["context"])
        return cls(root, (root / data["frameworkRoot"]).resolve(), data["project"],
                   tuple(data["model"]), tuple(patterns),
                   tuple(module_paths), tuple(sorted(active)),
                   "shacl" in data, generate_shapes, tuple(shape_sources),
                   shacl_mode, shacl_cases, "patterns" in data,
                   tuple(pattern_sources), pattern_experimental,
                   "security" in data, tuple(security_sources), semantics_manifest,
                   documentation_scope, documentation_context)

    def sources(self) -> dict[Path, str]:
        """Discover explicitly selected files; reject ambiguous source roles."""
        result: dict[Path, str] = {}
        for role, patterns in (("model", self.model_patterns),
                               ("knowledge", self.knowledge_patterns)):
            for pattern in patterns:
                matches = sorted(self.root.glob(pattern))
                for path in matches:
                    if not path.is_file() or path.suffix.lower() not in {".ttl", ".md"}:
                        continue
                    path = path.resolve()
                    if not path.is_relative_to(self.root):
                        raise ValueError(f"Source outside project: {path}")
                    if path in {source for _, source in self.shape_sources}:
                        raise ValueError(f"SHACL source also indexed as document: {path}")
                    if path in {source for _, source in self.pattern_sources}:
                        raise ValueError(f"Pattern catalog also indexed as document: {path}")
                    if path in {source for _, source in self.ontology_modules}:
                        raise ValueError(f"OWL source also indexed as document: {path}")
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
    regions: tuple[TurtleRegion, ...] = ()
    occurrences: tuple[Occurrence, ...] = ()
    location_errors: tuple[str, ...] = ()
    # VS-EDIT-02/03: never indexed, localized, or transported to a worker.
    editing_triples: frozenset[Triple] = frozenset()
    # VS-DOC-03: location of the first reliably positioned parse failure.
    parse_issue: ParseIssue | None = None
    rdf_source: RdfSource | None = None


class Extractor(Protocol):
    """Boundary between document format and project knowledge."""

    def extract(self, path: Path, role: str, text: str,
                version: int | None) -> ExtractedDocument:
        """Return source contribution or explicit extraction failure."""
        ...


class TurtleExtractor:
    """Extract RDF from standalone and embedded Turtle without stale triples.

    Notes:
        Valid Markdown blocks remain available to editing even when another
        block is incomplete; Snapshot.graph rejects the incomplete document.
        References: VS-MD-01, VS-DOC-03.
    """

    def extract(self, path: Path, role: str, text: str,
                version: int | None) -> ExtractedDocument:
        """Parse one text snapshot with the document URI as base IRI.

        Notes:
            Blank nodes are scoped to this parse by RDFLib. Locations and
            triples are produced together from the same parse. No positions
            are invented if the positional adapter cannot provide them.
        """
        try:
            check_line_endings(path, text)
            source = acquire_source(path, text)
        except ValueError as exc:
            return ExtractedDocument(path, role, text, version, frozenset(), str(exc))
        # The existing Workspace contract suppresses all exact occurrences
        # of an incomplete document, and recovers editing triples for model
        # sources only. The common contribution retains the original facts.
        error = source.error
        contributions = source.contributions
        return ExtractedDocument(
            path, role, text, version, source.closed_triples, error,
            tuple(item.region for item in contributions),
            tuple(occ for item in contributions for occ in item.occurrences)
            if error is None else (),
            tuple(f'Turtle block {i}: {item.location_error}'
                  for i, item in enumerate(contributions, 1)
                  if item.location_error is not None),
            source.editing_triples if role == 'model' else frozenset(),
            next((item.parse_issue for item in contributions
                  if item.parse_issue is not None), None),
            source,
        )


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
        selected = tuple(doc for doc in self.documents if doc.role == role)
        for doc in selected:
            if doc.error is not None:
                raise ValueError(f"Incomplete snapshot: {doc.path}")
        return materialize_graph(t for doc in selected for t in doc.triples)


class ProjectIndex:
    """Maintain per-document triples and reverse indexes without reparsing peers.

    Notes:
        Single-writer component. A future server serializes updates; workers
        receive immutable snapshots rather than live mutable index objects.
        No filesystem output is produced.
    """

    def __init__(self, config: ProjectConfig,
                 extractor: Extractor | None = None) -> None:
        """Initialize the incremental source index (VS-INDEX-01/06).

        Args:
            config: Explicit project source and knowledge configuration.
            extractor: Injected parser adapter, or the default Turtle extractor.
        Notes:
            Start with no indexed documents. Separate subject and reference
            indexes support later context selection and revision updates.
        """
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
            new = replace(old, version=version)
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
