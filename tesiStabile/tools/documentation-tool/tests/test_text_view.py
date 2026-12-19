"""DOC05-F09: native text projection without RDF or a second Markdown parser."""
from pathlib import Path
import unittest

from ddta_markdown import MarkdownDocument, parse_text
from ddta_documentation import (
    build_document_index, build_document_navigation, build_document_tree,
    DocumentTree, compose_document_text, load_schema_file, select_documents,
)

GUIDE = Path(__file__).resolve().parents[1] / "docs/DDTA_DOCUMENTATION.md"
MR = "MR/MR-001.md"
DEC = "DEC/DEC-001-FUN.md"
FR = "FR/FR-001.md"


def source(identifier: str, parent: str | None, body: str) -> MarkdownDocument:
    """Build Markdown with observed metadata and original narrative."""
    metadata = f"id: {identifier}\ntitle: {identifier}\nstatus: approved\n"
    if parent:
        metadata += f"parent: {parent}\n"
    return parse_text(f"```yaml ddta-document\n{metadata}```\n\n"
                      f"# {identifier}\n\n{body}")


class TextViewTests(unittest.TestCase):
    """Exercise exact selection and original parsed regions."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.schema = load_schema_file(GUIDE)

    def forest(self) -> DocumentTree:
        """Construct one captured forest out of physical source order."""
        sources = [
            (FR, source("FR-001", "DEC-001-FUN", "## Requirement\nFR text.\n")),
            (MR, source("MR-001", None, "Intro.\n## Intent\nMR text.\n")),
            (DEC, source("DEC-001-FUN", "MR-001",
                         "## Decision\nDEC text.\n### Detail\n- child\n"
                         "```turtle\nbad:value\n```\n"
                         "```python\n# example\n```\n## Decision\nSecond.\n")),
        ]
        return build_document_tree(build_document_navigation(
            build_document_index(self.schema, sources), scope="complete"))

    def test_exact_preorder(self) -> None:
        """Selected descendants appear without implicitly adding their parent."""
        tree = self.forest()
        for paths in ((FR, MR), (MR, FR)):
            result = compose_document_text(
                select_documents(tree.navigation, paths=paths), tree)
            self.assertEqual([item.record.project_path for item in result], [MR, FR])
        self.assertEqual(compose_document_text(
            select_documents(tree.navigation, paths=[]), tree), ())

    def test_sections_and_fences(self) -> None:
        """Preserve duplicate headings and child content; omit only technical fences."""
        tree = self.forest()
        result = compose_document_text(
            select_documents(tree.navigation, paths=[DEC]), tree)[0]
        self.assertEqual([s.title for s in result.sections], ["Decision", "Decision"])
        self.assertIn("### Detail\n- child", result.sections[0].text)
        self.assertIn("```python\n# example\n```", result.sections[0].text)
        self.assertNotIn("bad:value", result.sections[0].text)
        self.assertNotIn("ddta-document", result.sections[0].text)
        self.assertIn("Second.", result.sections[1].text)

    def test_intro_and_source_span(self) -> None:
        """Preserve introductory prose and its original region."""
        tree = self.forest()
        result = compose_document_text(
            select_documents(tree.navigation, paths=[MR]), tree)[0]
        self.assertEqual([s.title for s in result.sections], [None, "Intent"])
        for section in result.sections:
            self.assertEqual(result.record.document.extract(section.span), section.text)

    def test_foreign_snapshot_rejected(self) -> None:
        """A projection cannot accidentally combine separate revisions."""
        tree = self.forest()
        with self.assertRaisesRegex(ValueError, "must share one navigation snapshot"):
            compose_document_text(select_documents(tree.navigation, paths=[MR]),
                                  self.forest())

    def test_unclosed_other_code_fence_preserves_original(self) -> None:
        """Expose a repair marker for the presentation without modifying the source slice."""
        document = source("MR-001", None, "## Context\n```python\nprint('example')\n")
        tree = build_document_tree(build_document_navigation(
            build_document_index(self.schema, [(MR, document)]), scope="complete"))
        section = compose_document_text(
            select_documents(tree.navigation, paths=[MR]), tree)[0].sections[0]
        self.assertEqual(section.closing_fence, "```")
        self.assertEqual(section.text, document.extract(section.span))
