"""Workspace integration of the explicitly selected document methodology."""
from dataclasses import FrozenInstanceError, replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rdflib import URIRef
from ddta_documentation import (
    build_document_navigation, compose_document_context, select_documents,
)
from ddta_workspace import ProjectConfig, ProjectIndex, Snapshot
from ddta_workspace.documentation_workspace import (
    DocumentationWorkspace, DocumentationWorkspaceError,
)
from ddta_workspace.lsp_server import Server


FRAMEWORK = Path(__file__).resolve().parents[3]
MR = "MR/MR-001.md"
TEXT = (
    "```yaml ddta-document\nid: MR-001\ntitle: T\nstatus: approved\n"
    "```\n# T\n\n## Intent\nDescrizione\n"
    "```turtle\n<urn:a> <urn:p> <urn:b> .\n```\n"
)


class DocumentationWorkspaceTests(unittest.TestCase):
    """Reuse real Workspace acquisition and canonical declarative contracts."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        for directory in ("MR", "knowledge", "model"):
            (self.root / directory).mkdir()
        self.path = self.root / MR
        self.path.write_text(TEXT, encoding="utf-8")
        (self.root / "PROJECT_FRAMING.md").write_text("# Project\n")
        (self.root / "model/notes.md").write_text("# Unrelated notes\n")
        (self.root / "model/extra.ttl").write_text("<urn:x> <urn:p> <urn:y> .")
        (self.root / "knowledge/ref.md").write_text(TEXT)
        (self.root / "analysis-profile.yaml").write_text("engines: []\n")
        self.config_data = {
            "project": "demo", "frameworkRoot": str(FRAMEWORK),
            "model": ["MR/*.md", "PROJECT_FRAMING.md", "model/*"],
            "knowledge": ["knowledge/*.md"],
            "documentation": {"scope": "complete"},
        }
        self.config = self.load()
        self.workspace = ProjectIndex(self.config)
        self.workspace.refresh()
        self.service = DocumentationWorkspace(self.config)
        # Work only on a temporary copy when mutating the guide.
        guide = self.root / "guide.md"
        guide.write_bytes(self.service.guide.read_bytes())
        self.service.guide = guide

    def load(self) -> ProjectConfig:
        """Load the real project configuration from a synthetic project."""
        (self.root / "ddta-project.yaml").write_text(
            json.dumps(self.config_data), encoding="utf-8"
        )
        return ProjectConfig.load(self.root)

    def test_explicit_activation(self) -> None:
        """VS-DOCS-01: no implicit activation from document metadata."""
        del self.config_data["documentation"]
        config = self.load()
        service = DocumentationWorkspace(config)
        with patch.object(service, "_schema_for_capture",
                          side_effect=AssertionError):
            self.assertIsNone(service.capture(self.workspace.snapshot()))
            self.assertEqual(service.status(self.workspace.snapshot())["status"],
                             "disabled")
        self.assertIsNone(config.documentation_scope)

    def test_strict_scope(self) -> None:
        """VS-DOCS-01: reject unknown and untyped configuration."""
        for bad in (None, False, {}, {"enabled": True}, {"scope": True},
                    {"scope": "all"}, {"scope": "complete", "extra": 1}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.config_data["documentation"] = bad
                self.load()

    def test_scope_retained(self) -> None:
        """VS-DOCS-01: scope is declared, not inferred from nonempty sources."""
        self.config_data["documentation"] = {"scope": "partial"}
        service = DocumentationWorkspace(self.load())
        result = service.capture(self.workspace.snapshot())
        self.assertEqual(result.scope, "partial")

    def test_snapshot_identity_and_roles(self) -> None:
        """VS-DOCS-02: no separate acquisition or knowledge contribution."""
        snapshot = self.workspace.snapshot()
        captured = self.service.capture(snapshot)
        self.assertIs(captured.workspace, snapshot)
        self.assertEqual(set(captured.index.by_path),
                         {MR, "PROJECT_FRAMING.md"})
        self.assertEqual(captured.index.excluded_paths, ("model/notes.md",))
        self.assertEqual(set(captured.rdf_sources),
                         {MR, "PROJECT_FRAMING.md", "model/notes.md",
                          "model/extra.ttl"})
        rdf = self.workspace.documents[self.path].rdf_source
        self.assertIs(captured.index.by_path[MR].document, rdf.markdown)
        self.assertIs(captured.rdf_sources[MR], rdf)

    def test_no_reparse_and_cache(self) -> None:
        """VS-DOCS-02/03: cache exact guide/source revisions, no source parse."""
        first = self.service.capture(self.workspace.snapshot())
        count = self.workspace.parse_count
        with patch("ddta_documentation.build_document_index",
                   side_effect=AssertionError), patch(
                       "ddta_markdown.parse_text", side_effect=AssertionError):
            self.assertIs(self.service.capture(self.workspace.snapshot()), first)
        self.assertEqual(self.workspace.parse_count, count)

    def test_new_buffer_and_old_snapshot(self) -> None:
        """VS-DOCS-03: use unsaved revisions and keep old evidence immutable."""
        first = self.service.capture(self.workspace.snapshot())
        changed = TEXT.replace("Descrizione", "Descrizione nuova 😀")
        self.workspace.update_buffer(self.path, changed, 1)
        second = self.service.capture(self.workspace.snapshot())
        self.assertIsNot(first, second)
        self.assertIs(first.index.schema, second.index.schema)
        self.assertEqual(second.index.by_path[MR].document.source, changed)
        self.assertEqual(first.index.by_path[MR].document.source, TEXT)
        self.assertEqual(self.path.read_text(), TEXT)
        with self.assertRaises(FrozenInstanceError):
            second.scope = "partial"
        with self.assertRaises(TypeError):
            second.rdf_sources[MR] = first.rdf_sources[MR]

    def test_different_objects_same_revision(self) -> None:
        """VS-DOCS-03: numeric revision alone cannot authorize cache reuse."""
        before = self.service.capture(self.workspace.snapshot())
        other = ProjectIndex(self.config)
        other.refresh()
        self.assertEqual(other.revision, before.workspace.revision)
        after = self.service.capture(other.snapshot())
        self.assertIsNot(before, after)
        self.assertIs(after.index.by_path[MR].document,
                      other.documents[self.path].rdf_source.markdown)

    def test_schema_change_without_source_change(self) -> None:
        """VS-DOCS-03: normative guide changes invalidate the index."""
        first = self.service.capture(self.workspace.snapshot())
        original = self.service.guide.read_bytes()
        self.service.guide.write_bytes(original.replace(
            b"filename: PROJECT_FRAMING.md", b"filename: INTRODUCTION.md"
        ))
        second = self.service.capture(self.workspace.snapshot())
        self.assertIsNot(first.index.schema, second.index.schema)
        self.assertNotIn("PROJECT_FRAMING.md", second.index.by_path)
        self.assertIs(first.index.by_path[MR].document,
                      second.index.by_path[MR].document)

    def test_bad_guide_no_stale_success(self) -> None:
        """VS-DOCS-04: no stale normative contract after a failed edit."""
        first = self.service.capture(self.workspace.snapshot())
        self.service.guide.write_text("# Invalid guide")
        status = self.service.status(self.workspace.snapshot())
        self.assertEqual(status["status"], "unavailable")
        self.assertNotIn("schemaVersion", status)
        self.service.guide.unlink()
        self.assertEqual(self.service.status(self.workspace.snapshot())["status"],
                         "unavailable")
        self.assertIsNotNone(first.index.schema)

    def test_turtle_error_retains_markdown(self) -> None:
        """VS-DOCS-04: document and semantic RDF completeness stay distinct."""
        self.workspace.update_buffer(self.path, TEXT.replace("<urn:p>", "bad:p"), 1)
        captured = self.service.capture(self.workspace.snapshot())
        self.assertIn(MR, captured.index.by_path)
        self.assertFalse(captured.rdf_sources[MR].complete)
        self.assertEqual(self.service.status(self.workspace.snapshot())[
            "incompleteRdfPaths"], [MR])
        with self.assertRaises(ValueError):
            self.workspace.snapshot().graph("model")

    def test_unavailable_markdown_refuses(self) -> None:
        """VS-DOCS-04: no invented document absence or second parser."""
        self.workspace.update_buffer(self.path, TEXT.replace("\n", "\r"), 1)
        with self.assertRaisesRegex(DocumentationWorkspaceError,
                                    "Shared Markdown snapshot unavailable"):
            self.service.capture(self.workspace.snapshot())

    def test_inconsistent_source_refuses(self) -> None:
        """VS-DOCS-04: mismatched RDF and buffer revisions are rejected."""
        snapshot = self.workspace.snapshot()
        documents = tuple(replace(d, text=d.text + "x") if d.path == self.path
                          else d for d in snapshot.documents)
        with self.assertRaisesRegex(DocumentationWorkspaceError, "Inconsistent"):
            self.service.capture(Snapshot(snapshot.revision, documents))

    def test_composition_reuses_shared_sources(self) -> None:
        """VS-DOCS-05: context builder sees exactly the same revision."""
        captured = self.service.capture(self.workspace.snapshot())
        navigation = build_document_navigation(captured.index, scope=captured.scope)
        selection = select_documents(navigation, paths=(MR,))
        with patch("ddta_documentation.turtle_context.acquire_source",
                   side_effect=AssertionError):
            context = compose_document_context(
                selection, project_root=self.root, sources=captured.rdf_sources,
            )
        self.assertIs(context.sources[0].rdf, captured.rdf_sources[MR])
        self.assertEqual(set(context.graph()),
                         {tuple(map(URIRef, ("urn:a", "urn:p", "urn:b")))})

    def test_server_status_and_no_semantic_changes(self) -> None:
        """VS-DOCS-05: coordinator status does not mutate other motor input."""
        server = Server(self.root, self.root.parent / "ddta-test-output")
        self.addCleanup(server.pool.shutdown)
        before = server.index.snapshot()
        requests = server.requests
        status = server.handle("ddta/documentationStatus", {}, 1)
        self.assertEqual(status["status"], "ready")
        self.assertEqual(status["documents"], 2)
        self.assertIs(server.requests, requests)
        self.assertEqual(server.index.snapshot(), before)
        self.assertEqual(set(server.index.snapshot().graph("model")),
                         set(before.graph("model")))

    def test_unavailable_standalone_rdf(self) -> None:
        """VS-DOCS-04: missing standalone contributions are explicit."""
        snapshot = self.workspace.snapshot()
        documents = tuple(
            replace(d, rdf_source=None) if d.path.suffix == ".ttl" else d
            for d in snapshot.documents
        )
        status = self.service.status(Snapshot(snapshot.revision, documents))
        self.assertEqual(status["status"], "ready")
        self.assertEqual(status["unavailableRdfPaths"], ["model/extra.ttl"])

    def test_disabled_server(self) -> None:
        """VS-DOCS-01/05: disabled project still opens with other services."""
        del self.config_data["documentation"]
        self.load()
        server = Server(self.root, self.root.parent / "ddta-test-output")
        self.addCleanup(server.pool.shutdown)
        with patch.object(server.documentation, "_schema_for_capture",
                          side_effect=AssertionError):
            status = server.handle("ddta/documentationStatus", {}, 1)
        self.assertEqual(status["status"], "disabled")
        self.assertEqual(len(server.index.snapshot().graph("model")), 2)
