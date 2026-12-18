"""Integration of confirmed draft creation, with an exclusive disk boundary."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ddta_workspace.document_creation import _matches_file, _write_new
from ddta_workspace.lsp_server import Server
from test_documentation_workspace import FRAMEWORK, MR
from test_documentation_diagnostics import document


class DocumentCreationTests(unittest.TestCase):
    """Use actual native generation and the single server coordinator."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        (self.root / "MR").mkdir()
        (self.root / MR).write_text(document("MR-001"), encoding="utf-8")
        self.config = {
            "project": "demo", "frameworkRoot": str(FRAMEWORK),
            "model": ["MR/*.md", "DEC/*.md", "PROJECT_FRAMING.md"],
            "knowledge": [], "documentation": {"scope": "complete"},
        }
        (self.root / "analysis-profile.yaml").write_text("engines: []\n", encoding="utf-8")
        self.guide = self.root / "guide.txt"
        self.guide.write_bytes((FRAMEWORK / "tools/documentation-tool/docs"
                                / "DDTA_DOCUMENTATION.md").read_bytes())
        self.server = self.open_server()

    def save_config(self) -> None:
        """Write the explicitly selected project configuration."""
        (self.root / "ddta-project.yaml").write_text(
            json.dumps(self.config), encoding="utf-8",
        )

    def open_server(self) -> Server:
        self.save_config()
        server = Server(self.root, self.root.parent / "ddta-create-output")
        server.documentation.guide = self.guide
        server.notify = lambda method, params: None
        self.addCleanup(server.pool.shutdown)
        return server

    def request(self, name, params=None):
        return json.loads(json.dumps(self.server.handle(
            "ddta/documentation" + name, params or {}, 1,
        )))

    def preview(self, identifier="MR-002", **extra):
        token = self.request("AuthoringContext")["token"]
        request = {
            "token": token, "kind": "ordinary", "category": "MR",
            "metadata": {"id": identifier, "title": "Targa 😀", "status": "underReview"},
        }
        request.update(extra)
        result = self.request("Draft", request)
        return {
            "request": request,
            "preview": {key: result[key] for key in ("projectPath", "markdown")},
            "confirmPartial": False,
        }

    def test_exact_creation_and_index(self) -> None:
        """VS-DOCS-16: confirmed native bytes appear and are indexed."""
        payload = self.preview()
        target = self.root / "MR/MR-002.md"
        self.assertFalse(target.exists())
        original = (self.root / MR).read_bytes()
        result = self.request("Create", payload)
        self.assertTrue(result["indexed"])
        self.assertEqual(result["uri"], target.as_uri())
        self.assertEqual(target.read_bytes(), payload["preview"]["markdown"].encode("utf-8"))
        self.assertEqual((self.root / MR).read_bytes(), original)
        self.assertIn(target, self.server.index.documents)
        self.assertEqual(list(target.parent.glob(".ddta-draft-*")), [])
        self.assertEqual(self.request("AuthoringChoices", {
            "token": self.request("AuthoringContext")["token"], "category": "MR",
        })["proposals"][0]["identifier"], "MR-003")

    def test_new_category_directory(self) -> None:
        """VS-DOCS-16: create declared selected directory only after confirmation."""
        payload = self.preview(category="DEC", metadata={
            "id": "DEC-001-FUN", "title": "Decisione", "status": "underReview",
            "parent": "MR-001",
        })
        self.assertFalse((self.root / "DEC").exists())
        self.assertTrue(self.request("Create", payload)["indexed"])
        self.assertTrue((self.root / "DEC/DEC-001-FUN.md").is_file())

    def test_project_document_creation(self) -> None:
        """VS-DOCS-16: fixed project path delegated to native generation."""
        request = {"token": self.request("AuthoringContext")["token"],
                   "kind": "project", "title": "Progetto"}
        draft = self.request("Draft", request)
        result = self.request("Create", {
            "request": request,
            "preview": {key: draft[key] for key in ("projectPath", "markdown")},
            "confirmPartial": False,
        })
        self.assertTrue(result["indexed"])
        self.assertEqual((self.root / "PROJECT_FRAMING.md").read_text(
            encoding="utf-8"), "# Progetto\n")

    def test_preview_tampered(self) -> None:
        """VS-DOCS-17: arbitrary payloads cannot write arbitrary source bytes."""
        for key, value in (("markdown", "# altered"), ("projectPath", "MR/MR-003.md")):
            payload = self.preview()
            payload["preview"][key] = value
            with self.assertRaisesRegex(ValueError, "preview"):
                self.request("Create", payload)
        self.assertFalse((self.root / "MR/MR-002.md").exists())
        self.assertFalse((self.root / "MR/MR-003.md").exists())

    def test_repeat_and_disk_change(self) -> None:
        """VS-DOCS-17: fresh capture detects disk changes even before watcher."""
        payload = self.preview()
        target = self.root / "MR/MR-002.md"
        target.write_text(document("MR-002"), encoding="utf-8")
        original = target.read_bytes()
        with self.assertRaisesRegex(ValueError, "context changed"):
            self.request("Create", payload)
        self.assertEqual(target.read_bytes(), original)
        payload = self.preview("MR-003")
        self.request("Create", payload)
        with self.assertRaises(ValueError):
            self.request("Create", payload)

    def test_unsaved_and_guide_changes(self) -> None:
        """VS-DOCS-17: current guide and buffers invalidate preview."""
        payload = self.preview()
        self.server.index.update_buffer(self.root / MR, document("MR-006"), 1)
        with self.assertRaisesRegex(ValueError, "context changed"):
            self.request("Create", payload)
        payload = self.preview()
        self.guide.write_text(self.guide.read_text(encoding="utf-8") + "\nExtra prose.\n",
                              encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "context changed"):
            self.request("Create", payload)
        self.assertFalse((self.root / "MR/MR-002.md").exists())

    def test_configuration_change(self) -> None:
        """VS-DOCS-17: changing saved project scope requires reopen."""
        payload = self.preview()
        self.config["documentation"]["scope"] = "partial"
        self.save_config()
        with self.assertRaisesRegex(ValueError, "configuration changed"):
            self.request("Create", payload)

    def test_not_selected(self) -> None:
        """VS-DOCS-18: no silent write outside the model selection."""
        self.config["model"] = [MR]
        self.server = self.open_server()
        payload = self.preview()
        with self.assertRaisesRegex(ValueError, "not selected"):
            self.request("Create", payload)
        self.assertFalse((self.root / "MR/MR-002.md").exists())

    def test_knowledge_overlap(self) -> None:
        """VS-DOCS-18: a nonexistent prospective path may match both roles."""
        self.config["knowledge"] = ["MR/MR-002.md"]
        self.server = self.open_server()
        with self.assertRaisesRegex(ValueError, "also selected as knowledge"):
            self.request("Create", self.preview())

    def test_partial_confirmation(self) -> None:
        """VS-DOCS-17: partial coverage must be explicitly acknowledged."""
        self.config["documentation"]["scope"] = "partial"
        self.server = self.open_server()
        payload = self.preview()
        with self.assertRaisesRegex(ValueError, "Partial scope"):
            self.request("Create", payload)
        payload["confirmPartial"] = True
        self.assertTrue(self.request("Create", payload)["indexed"])

    def test_alias_guard(self) -> None:
        """VS-DOCS-18: portability guard covers unindexed case aliases."""
        self.config["model"] = [MR, "MR/MR-002.md"]
        self.server = self.open_server()
        payload = self.preview()
        target = self.root / "MR/mr-002.md"
        target.write_bytes(b"# Original\n")
        # On Windows the newly discoverable alias invalidates the token;
        # on POSIX the path guard observes the casefold collision.
        with self.assertRaises(ValueError):
            self.request("Create", payload)
        self.assertEqual(target.read_bytes(), b"# Original\n")

    def test_exclusive_publication(self) -> None:
        """VS-DOCS-18: exclusive creation cannot replace even a racing writer."""
        target = self.root / "MR/MR-002.md"
        target.write_bytes(b"existing")
        with self.assertRaises(OSError):
            _write_new(target, "new")
        self.assertEqual(target.read_bytes(), b"existing")
        self.assertFalse(list(target.parent.glob(".ddta-draft-*")))

    def test_publication_failure_no_target(self) -> None:
        """VS-DOCS-18: failure before publication leaves no partial target."""
        target = self.root / "MR/MR-002.md"
        with patch("ddta_workspace.document_creation.os.link",
                   side_effect=OSError("unsupported filesystem")):
            with self.assertRaises(OSError):
                _write_new(target, "new")
        self.assertFalse(target.exists())
        self.assertFalse(list(target.parent.glob(".ddta-draft-*")))

    def test_glob_prospective_paths(self) -> None:
        """VS-DOCS-18: compare supported prospective patterns with Path.glob."""
        for relative in ("MR/MR-001.md", "sub/MR/file.md", "root.md", "sub/file.ttl"):
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists():
                path.write_bytes(b"")
        for pattern in ("**/*.md", "MR/*.md", "*.md", "sub/**/file.*",
                        "MR/MR-00?.md", "sub/*/*.md", "**/MR/*.md"):
            observed = {p.relative_to(self.root) for p in self.root.glob(pattern)
                        if p.is_file()}
            expected = {p.relative_to(self.root) for p in self.root.rglob("*")
                        if p.is_file() and _matches_file(p.relative_to(self.root), pattern)}
            self.assertEqual(expected, observed, pattern)
        self.assertFalse(_matches_file(Path("MR/MR-001.md"), "MR/**"))
