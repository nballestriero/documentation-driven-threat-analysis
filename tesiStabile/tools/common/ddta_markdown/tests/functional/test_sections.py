"""Permanent functional tests of the section acquisition contract."""

from dataclasses import FrozenInstanceError
from pathlib import Path
import unittest

from ddta_markdown import Section, SourceSpan, parse_file, parse_text


class SectionTests(unittest.TestCase):
    """Verify hierarchy, selection, extraction and source intervals."""

    def test_four_extraction_modes(self) -> None:
        """Verification: MD-F06:V01, MD-LOC-03:V01."""
        path = Path(__file__).parents[1] / "fixtures" / "nested_sections.md"
        doc = parse_file(path)
        section = doc.find_sections(title="A", level=2)[0]
        # Fixture line endings may be converted by Git on Windows.
        for heading, children, expected in (
            (True, True, "## A\n\nDiretto.\n\n### A1\n\nFiglio.\n\n"),
            (True, False, "## A\n\nDiretto.\n\n"),
            (False, True, "\nDiretto.\n\n### A1\n\nFiglio.\n\n"),
            (False, False, "\nDiretto.\n\n"),
        ):
            with self.subTest(heading=heading, children=children):
                actual = doc.extract_section(
                    section, include_heading=heading,
                    include_subsections=children,
                )
                self.assertEqual(actual.replace("\r\n", "\n"), expected)

    def test_hierarchy_and_repeated_titles(self) -> None:
        """Verification: MD-F04:V01."""
        doc = parse_text("# Root\n\n### Same\n\n##### Deep\n\n"
                         "### Same\n\n## Other\n\n# End")
        self.assertEqual([s.parent_index for s in doc.sections],
                         [None, 0, 1, 0, 0, None])
        self.assertEqual([s.title for s in doc.find_sections(level=3)],
                         ["Same", "Same"])
        self.assertEqual(len(doc.find_sections(title="Same")), 2)
        self.assertEqual(doc.find_sections(title="Missing"), ())
        self.assertIsInstance(doc.sections[0], Section)

    def test_original_intervals_crlf_unicode(self) -> None:
        """Verification: MD-F07:V01, MD-F08:V01, MD-LOC-03:V01, MD-LOC-06:V01, MD-LOC-07:V01."""
        doc = parse_text("Intro 🚗\r\n\r\n## A\r\né\r\n### B\r\nX\r\n## C")
        a, b, c = doc.sections
        self.assertEqual(a.span, SourceSpan(11, 30))
        self.assertEqual(doc.extract(a.span), "## A\r\né\r\n### B\r\nX\r\n")
        self.assertEqual(doc.extract(a.content_span), "é\r\n### B\r\nX\r\n")
        self.assertEqual(doc.extract(a.direct_content_span), "é\r\n")
        self.assertEqual(doc.extract_section(b), "### B\r\nX\r\n")
        self.assertEqual(doc.extract_section(c, include_heading=False), "")

    def test_structural_context_boundaries(self) -> None:
        """Verification: MD-F04:V01, MD-LOC-03:V01."""
        doc = parse_text("# Root\n\n> ## Q\n> body\n> ### Child\n> child\n"
                         "\nOutside\n\n## Next\n")
        root, quote, child, following = doc.sections
        self.assertEqual([s.parent_index for s in doc.sections],
                         [None, None, 1, 0])
        self.assertEqual(doc.find_sections(context=()), (root, following))
        self.assertEqual(doc.extract_section(quote),
                         "> ## Q\n> body\n> ### Child\n> child\n")
        self.assertEqual(doc.extract_section(child), "> ### Child\n> child\n")
        self.assertEqual(doc.extract(root.direct_content_span),
                         "\n> ## Q\n> body\n> ### Child\n> child\n\nOutside\n\n")

    def test_list_item_contexts(self) -> None:
        """Verification: MD-F04:V01, MD-LOC-03:V01."""
        doc = parse_text("- ## A\n  Body\n- ## B\n  Other\n\nAfter\n")
        a, b = doc.sections
        self.assertNotEqual(a.context, b.context)
        self.assertIsNone(a.parent_index)
        self.assertIsNone(b.parent_index)
        self.assertEqual(doc.extract_section(a), "- ## A\n  Body\n")
        self.assertEqual(doc.extract_section(b), "- ## B\n  Other\n\n")

    def test_setext_fence_and_preamble(self) -> None:
        """Verification: MD-F04:V02, MD-F06:V01."""
        doc = parse_text("Intro\n\nTitle\n=====\n\n```markdown\n## Fake\n```\n"
                         "\n## Actual")
        self.assertEqual([s.title for s in doc.sections], ["Title", "Actual"])
        self.assertEqual(doc.extract_section(doc.sections[0],
                         include_heading=False, include_subsections=False),
                         "\n```markdown\n## Fake\n```\n\n")
        self.assertEqual(parse_text("No headings").sections, ())

    def test_immutable_and_foreign_section(self) -> None:
        """Verification: MD-F11:V01, MD-LOC-03:V01."""
        doc = parse_text("## A\nBody")
        self.assertIsInstance(doc.sections, tuple)
        with self.assertRaises(FrozenInstanceError):
            setattr(doc.sections[0], "parent_index", 0)
        foreign = parse_text("## A\nBody").sections[0]
        with self.assertRaises(ValueError):
            doc.extract_section(foreign)


if __name__ == "__main__":
    unittest.main()
