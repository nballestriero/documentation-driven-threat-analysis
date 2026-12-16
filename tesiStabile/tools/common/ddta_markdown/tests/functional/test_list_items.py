"""Permanent functional tests of list acquisition (MD-F12)."""

from dataclasses import FrozenInstanceError
from pathlib import Path
import unittest

from ddta_markdown import ListItem, parse_file, parse_text


class ListTests(unittest.TestCase):
    """Verify list markers, hierarchy, source regions and selection."""

    def test_fixture_hierarchy(self) -> None:
        """Verification: MD-F12:V01."""
        doc = parse_file(Path(__file__).parents[1] / "fixtures" / "lists.md")
        self.assertEqual([i.depth for i in doc.list_items], [1, 2, 1, 1, 1])
        self.assertEqual([i.parent_index for i in doc.list_items],
                         [None, 0, None, None, None])
        self.assertEqual([i.number for i in doc.list_items],
                         [None, None, None, 3, 4])
        self.assertIsInstance(doc.list_items[0], ListItem)

    def test_written_and_sequence_numbers(self) -> None:
        """Verification: MD-F12:V01; preserve written and rendered numbers."""
        doc = parse_text("000. Zero\n009. Nine\n\n3) Other\n7) Next\n")
        self.assertEqual([i.marker for i in doc.list_items],
                         ["000.", "009.", "3)", "7)"])
        self.assertEqual([i.number for i in doc.list_items], [0, 9, 3, 7])
        self.assertEqual([i.ordinal for i in doc.list_items], [0, 1, 3, 4])

    def test_bullets_and_context(self) -> None:
        """Verification: MD-F12:V01; preserve bullet type and containers."""
        doc = parse_text("- A\n  > + B\n\n* C\n\n> - D\n")
        a, b, c, d = doc.list_items
        self.assertEqual([i.marker for i in doc.list_items], ["-", "+", "*", "-"])
        self.assertEqual(b.parent_index, 0)
        self.assertEqual(b.depth, 2)
        self.assertIsNone(d.parent_index)
        self.assertEqual(d.depth, 1)
        self.assertNotEqual(a.context, d.context)
        self.assertEqual(doc.find_list_items(context=c.context), (c,))

    def test_exact_source(self) -> None:
        """Verification: MD-F07:V01, MD-F08:V01, MD-LOC-06/07:V01."""
        doc = parse_text("🚗 Intro\r\n\r\n- é\r\n  continuation\r\n  - X\r\n- Y")
        a, b, c = doc.list_items
        self.assertEqual(doc.extract(a.span), "- é\r\n  continuation\r\n  - X\r\n")
        self.assertEqual(doc.extract(b.span), "  - X\r\n")
        self.assertEqual(doc.extract(c.span), "- Y")
        self.assertEqual(a.span.start, len("🚗 Intro\r\n\r\n"))

    def test_section_selection(self) -> None:
        """Verification: MD-F12:V01; filter without a second parse."""
        doc = parse_text("- Preamble\n\n## Verification\n\n- V01\n"
                         "  - Detail\n\n### Child\n\n1. V02\n\n## Other\n- X\n")
        section = doc.find_sections(title="Verification")[0]
        self.assertEqual(doc.find_list_items(section=section), doc.list_items[1:4])
        self.assertEqual(doc.find_list_items(section=section,
                         include_subsections=False, depth=1), (doc.list_items[1],))
        self.assertEqual(doc.find_list_items(section=section, ordered=True),
                         (doc.list_items[3],))
        with self.assertRaises(ValueError):
            doc.find_list_items(section=parse_text("## Verification").sections[0])

    def test_examples_and_empty_items(self) -> None:
        """Verification: MD-F12:V01, MD-F10:V02."""
        doc = parse_text("```markdown\n- Example\n```\n\n-\n\n    code\n")
        self.assertEqual(len(doc.list_items), 1)
        self.assertEqual(doc.list_items[0].marker, "-")
        self.assertEqual(parse_text("No list").list_items, ())

    def test_immutable_items(self) -> None:
        """Verification: MD-F11:V01."""
        doc = parse_text("- A\n")
        self.assertIsInstance(doc.list_items, tuple)
        with self.assertRaises(FrozenInstanceError):
            setattr(doc.list_items[0], "depth", 2)
        self.assertEqual(doc.extract(doc.list_items[0].span), "- A\n")


if __name__ == "__main__":
    unittest.main()
