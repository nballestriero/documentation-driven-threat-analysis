"""Contract-based metadata completion through the production LSP dispatcher."""
import json
from pathlib import Path
import tempfile
import unittest

from ddta_workspace.lsp_server import Server
from ddta_workspace.positions import position, offset
from test_documentation_workspace import FRAMEWORK
from test_documentation_diagnostics import document


class DocumentationCompletionTests(unittest.TestCase):
    """Cover editable spans, shared contracts and conservative YAML contexts."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        for directory in ("MR", "DEC", "model"):
            (self.root / directory).mkdir()
        self.mr = self.root / "MR/MR-001.md"
        self.mr.write_text(document("MR-001"), encoding="utf-8")
        self.dec = self.root / "DEC/DEC-001-FUN.md"
        self.dec.write_text(document("DEC-001-FUN", "MR-001"), encoding="utf-8")
        self.config = {"project": "demo", "frameworkRoot": str(FRAMEWORK),
                       "model": ["**/*.md"], "knowledge": [],
                       "documentation": {"scope": "complete"}}
        self.guide = self.root / "guide.txt"
        self.guide.write_bytes((FRAMEWORK / "tools/documentation-tool/docs"
                                / "DDTA_DOCUMENTATION.md").read_bytes())
        (self.root / "analysis-profile.yaml").write_text("engines: []\n",
                                                        encoding="utf-8")
        self.server = self.open_server()

    def open_server(self):
        (self.root / "ddta-project.yaml").write_text(json.dumps(self.config),
                                                   encoding="utf-8")
        server = Server(self.root, self.root.parent / "ddta-completion-output")
        self.addCleanup(server.pool.shutdown)
        server.documentation.guide = self.guide
        return server

    def complete(self, marked, path=None):
        path = path or self.dec
        at = marked.index("|")
        source = marked.replace("|", "", 1)
        if path not in self.server.index.documents:
            path.write_text("# Initial\n", encoding="utf-8")
            self.server.index.refresh()
        current = self.server.index.documents[path].version or 0
        self.server.index.update_buffer(path, source, current + 1)
        items = self.server.handle("textDocument/completion", {
            "textDocument": {"uri": path.as_uri()}, "position": position(source, at),
        }, 1)
        return items, source

    @staticmethod
    def metadata(body):
        return "```yaml ddta-document\n" + body + "\n```\n# T\n"

    def labels(self, marked, path=None):
        items, _ = self.complete(marked, path)
        return [i["label"] for i in items]

    def test_missing_keys(self):
        """VS-DOCS-20: derive missing keys from the effective category."""
        self.assertEqual(self.labels(self.metadata("id: DEC-001-FUN\npa|")), ["parent"])
        self.assertEqual(self.labels(self.metadata("id: MR-001\npa|"), self.mr), [])
        self.assertEqual(self.labels(self.metadata("id: DEC-001-FUN\nparent: MR-001\npa|")), [])

    def test_value_range(self):
        """VS-DOCS-21: replace the complete token, not its surrounding syntax."""
        marked = self.metadata("id: DEC-001-FUN\ntitle: T 😀\nstatus: ap|xxx").replace("\n", "\r\n")
        items, source = self.complete(marked)
        self.assertEqual([i["label"] for i in items], ["approved"])
        edit = items[0]["textEdit"]
        start, end = (offset(source, edit["range"][key]) for key in ("start", "end"))
        self.assertEqual(source[start:end], "apxxx")
        self.assertIn("status: approved\r\n", source[:start]+edit["newText"]+source[end:])

    def test_reference_candidates(self):
        """VS-DOCS-20: parent choices exclude wrong categories and duplicates."""
        self.assertEqual(self.labels(self.metadata("id: DEC-001-FUN\nparent: |")), ["MR-001"])
        (self.root / "model/duplicate.md").write_text(document("MR-001"), encoding="utf-8")
        self.server.index.refresh()
        self.assertEqual(self.labels(self.metadata("id: DEC-001-FUN\nparent: |")), [])

    def test_list_items(self):
        """VS-DOCS-20: exclude self and already selected unique references."""
        self.assertEqual(self.labels(self.metadata("id: DEC-001-FUN\ndependsOn:\n  - |")), ["MR-001"])
        self.assertEqual(self.labels(self.metadata("id: DEC-001-FUN\ndependsOn:\n- MR-001\n- |")), [])

    def test_unclosed_fence(self):
        """VS-DOCS-21: assist while the document is being written."""
        self.assertEqual(self.labels("```yaml ddta-document\nid: DEC-001-FUN\nstatus: u|"),
                         ["underReview"])

    def test_non_documentary_contexts(self):
        """VS-DOCS-22: no interference with prose, examples or complex YAML."""
        for marked in (
            "# T\nstatus: |", "```yaml\nstatus: |\n```",
            "> ```yaml ddta-document\n> status: |\n> ```",
            self.metadata("id: DEC-001-FUN\ntitle: |\nstatus: approved"),
            self.metadata("id: DEC-001-FUN\ntitle: >\n  status: |"),
            self.metadata("id: DEC-001-FUN\nunknown:\n  status: |"),
            self.metadata("id: DEC-001-FUN\nstatus: 'ap|'"),
            self.metadata("id: DEC-001-FUN\ndependsOn: [MR-|]"),
            self.metadata("id: DEC-001-FUN\nstatus: approved\nstatus: |"),
            self.metadata("id: MR-001\nstatus: |"),
            self.metadata("id: DEC-001-FUN\nstatus: |") + self.metadata("id: DEC-001-FUN"),
        ):
            with self.subTest(marked=marked):
                self.assertEqual(self.labels(marked), [])

    def test_guide_changes_and_failure(self):
        """VS-DOCS-20/22: no independently maintained enumeration."""
        text = self.guide.read_text(encoding="utf-8")
        self.guide.write_text(text.replace("    - underReview\n", "    - underReview\n    - proposed\n"),
                              encoding="utf-8")
        self.assertIn("proposed", self.labels(self.metadata("id: DEC-001-FUN\nstatus: |")))
        self.guide.write_text("# Invalid\n", encoding="utf-8")
        self.assertEqual(self.labels(self.metadata("id: DEC-001-FUN\nstatus: |")), [])

    def test_synthetic_category(self):
        """VS-DOCS-20: new category uses the same completion path."""
        from ddta_markdown import parse_text

        text = self.guide.read_text(encoding="utf-8")
        card = next(block.content for block in parse_text(text).fenced_blocks
                    if block.info == "yaml ddta-document-schema"
                    and "category: MR" in block.content)
        card = card.replace("category: MR", "category: XX").replace("^MR-", "^XX-")
        card = card.replace("directory: MR", "directory: XX").replace("MR-{number}", "XX-{number}")
        self.guide.write_text(text + "\n\n```yaml ddta-document-schema\n"
                              + card + "```\n", encoding="utf-8")
        (self.root / "XX").mkdir()
        path = self.root / "XX/XX-001.md"
        self.assertEqual(self.labels(self.metadata("id: XX-001\nstatus: a|"), path),
                         ["approved"])
        self.assertEqual(self.labels(self.metadata("id: XX-001\npa|"), path), [])

    def test_special_document(self):
        """VS-DOCS-22: framing has no ordinary metadata assistance."""
        path = self.root / "PROJECT_FRAMING.md"
        self.assertEqual(self.labels(self.metadata("id: DEC-001-FUN\nstatus: |"), path), [])

    def test_disabled(self):
        """VS-DOCS-22: documentary completion is explicitly opt-in."""
        del self.config["documentation"]
        self.server = self.open_server()
        self.assertEqual(self.labels(self.metadata("id: DEC-001-FUN\nstatus: |")), [])

    def test_no_write(self):
        """VS-DOCS-21: completion does not edit the source or reserve an ID."""
        before = self.dec.read_bytes()
        self.labels(self.metadata("id: DEC-001-FUN\nstatus: |"))
        self.assertEqual(self.dec.read_bytes(), before)
