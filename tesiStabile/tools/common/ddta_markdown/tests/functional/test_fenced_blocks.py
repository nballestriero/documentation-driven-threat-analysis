"""Permanent public API checks for fenced Markdown blocks."""

from dataclasses import FrozenInstanceError
import unittest

from ddta_markdown import parse_text


class FenceTests(unittest.TestCase):
    """Verify observable fence acquisition independently of parser tokens."""

    def test_selection(self) -> None:
        """Verification: MD-F05:V01, MD-F10:V02."""
        doc = parse_text(
            "```yaml example\na: 1\n```\n"
            "~~~turtle\nex:a ex:b ex:c .\n~~~\n"
            "```yaml other\nb: 2\n```\n"
            "```yaml example\na: 3\n```\n```\n```\n"
        )
        self.assertEqual(len(doc.fenced_blocks), 5)
        self.assertEqual(
            [b.content for b in doc.find_fenced_blocks(info="yaml example")],
            ["a: 1\n", "a: 3\n"],
        )
        self.assertEqual(len(doc.find_fenced_blocks(language="yaml")), 3)
        self.assertEqual(len(doc.find_fenced_blocks(language="")), 1)
        self.assertEqual(doc.find_fenced_blocks(language="YAML"), ())
        self.assertEqual(
            doc.find_fenced_blocks(info="turtle", language="yaml"), (),
        )
        self.assertEqual(parse_text("ordinary text").fenced_blocks, ())

    def test_illustrative_outer_fence(self) -> None:
        """Verification: MD-F05:V02, MD-F04:V02."""
        doc = parse_text("````markdown\n```yaml example\n# fake\n```\n````\n")
        self.assertEqual(len(doc.fenced_blocks), 1)
        block = doc.fenced_blocks[0]
        self.assertEqual(block.delimiter, "````")
        self.assertEqual(block.content, "```yaml example\n# fake\n```\n")
        self.assertTrue(block.closed)
        self.assertEqual(doc.headings, ())

    def test_original_intervals(self) -> None:
        """Verify exact original fence intervals.

        Verification: MD-LOC-04:V01, MD-LOC-06:V01, MD-LOC-07:V01, MD-F07:V01.
        """
        opening = "  ~~~yaml example\r\n"
        raw = "  name: è😀\r\n"
        closing = "  ~~~~~  \r\n"
        doc = parse_text("# H\r\n\r\n" + opening + raw + closing)
        block = doc.fenced_blocks[0]
        self.assertEqual(doc.extract(block.span), opening + raw + closing)
        self.assertEqual(doc.extract(block.opening_span), opening)
        self.assertEqual(doc.extract(block.content_span), raw)
        self.assertIsNotNone(block.closing_span)
        self.assertEqual(doc.extract(block.closing_span), closing)
        self.assertEqual(block.content, "name: è😀\n")
        self.assertEqual(block.delimiter, "~~~")
        self.assertTrue(block.top_level)

    def test_nested_contexts(self) -> None:
        """Verification: MD-F08:V01, MD-LOC-08:V01 (context)."""
        doc = parse_text(
            "> ```yaml\n> x: 1\n> ```\n\n"
            "- ```yaml\n  x: 2\n  ```\n\n"
            "```yaml\nx: 3\n```\n"
        )
        first, second, third = doc.fenced_blocks
        self.assertEqual(first.content, "x: 1\n")
        self.assertEqual(doc.extract(first.content_span), "> x: 1\n")
        self.assertEqual(second.content, "x: 2\n")
        self.assertEqual(doc.extract(second.content_span), "  x: 2\n")
        self.assertTrue(first.closed and second.closed and third.closed)
        self.assertFalse(first.top_level or second.top_level)
        self.assertNotEqual(first.context, second.context)
        self.assertEqual(doc.find_fenced_blocks(context=()), (third,))

    def test_unclosed_and_false_closers(self) -> None:
        """Verification: MD-F10:V01, MD-LOC-09:V01."""
        for source, content in (
            ("```", ""),
            ("````\n```\n", "```\n"),
            ("```\n    ```\n", "    ```\n"),
            ("```\n``` trailing\n", "``` trailing\n"),
            ("~~~\n```\n", "```\n"),
            ("```\r\n😀", "😀"),
        ):
            with self.subTest(source=source):
                doc = parse_text(source)
                block = doc.fenced_blocks[0]
                self.assertFalse(block.closed)
                self.assertIsNone(block.closing_span)
                self.assertEqual(block.content, content)
                self.assertEqual(block.span.end, len(source))

    def test_container_end_is_not_closure(self) -> None:
        """Verification: MD-F10:V01, MD-LOC-09:V01."""
        doc = parse_text("> ```x\n> abc\n```\n")
        inner, outer = doc.fenced_blocks
        self.assertFalse(inner.closed or outer.closed)
        self.assertEqual(doc.extract(inner.span), "> ```x\n> abc\n")
        self.assertEqual(doc.extract(outer.span), "```\n")

    def test_empty_closed_and_immutable(self) -> None:
        """Verification: MD-F11:V01, MD-LOC-04:V01."""
        doc = parse_text("```\n```")
        block = doc.fenced_blocks[0]
        self.assertTrue(block.closed)
        self.assertEqual(block.content, "")
        self.assertEqual(doc.extract(block.content_span), "")
        self.assertEqual(doc.extract(block.closing_span), "```")
        with self.assertRaises(FrozenInstanceError):
            block.info = "changed"
        with self.assertRaises(FrozenInstanceError):
            doc.fenced_blocks = ()
