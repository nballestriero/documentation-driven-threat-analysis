"""Permanent tests of recognized headings, independent of parser tokens."""

import unittest

from ddta_markdown import parse_text


class HeadingTests(unittest.TestCase):
    """Verify heading recognition, ordering, context and source ranges."""

    def test_levels_duplicates_and_setext(self) -> None:
        """Verification: MD-F04:V01 (headings), MD-LOC-02:V01."""
        source = "# Title\n\n## Same\n\nSame\n----\n\n### Last"
        doc = parse_text(source)
        self.assertEqual(
            [(h.level, h.title) for h in doc.headings],
            [(1, "Title"), (2, "Same"), (2, "Same"), (3, "Last")],
        )
        self.assertEqual(len(doc.find_headings(title="Same", level=2)), 2)
        self.assertEqual(doc.extract(doc.headings[2].span), "Same\n----\n")
        self.assertEqual(doc.extract(doc.headings[-1].span), "### Last")

    def test_fenced_examples_not_headings(self) -> None:
        """Verification: MD-F04:V02."""
        source = "# Real\n\n```markdown\n## Example\n```\n\n~~~\n# Hidden"
        self.assertEqual(
            [h.title for h in parse_text(source).headings], ["Real"]
        )

    def test_nested_context_and_lone_cr(self) -> None:
        """Verification: MD-LOC-02:V01, MD-F04:V01 (heading context)."""
        source = "# Root\r\r> ## Quoted\r\r- ### List\r\r## End"
        doc = parse_text(source)
        self.assertEqual([h.title for h in doc.headings],
                         ["Root", "Quoted", "List", "End"])
        self.assertEqual(doc.headings[0].context, ())
        self.assertEqual(len(doc.headings[1].context), 1)
        self.assertEqual(len(doc.headings[2].context), 2)
        self.assertEqual(doc.headings[3].context, ())
        self.assertEqual(doc.extract(doc.headings[1].span), "> ## Quoted\r")

    def test_inline_title_not_rendered(self) -> None:
        """Verification: MD-F04:V01 (title content)."""
        doc = parse_text("## **Bold** and `code` ##")
        self.assertEqual(doc.headings[0].title, "**Bold** and `code`")


if __name__ == "__main__":
    unittest.main()
