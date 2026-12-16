"""Permanent public API checks for normalized fence source positions."""

from dataclasses import FrozenInstanceError
import unittest

from ddta_markdown import SourceMap, SourceSpan, parse_text


class SourceMappingTests(unittest.TestCase):
    """Verify source correspondence without knowledge of parser tokens."""

    def test_exact_characters(self) -> None:
        """Verification: MD-F09:V01, MD-LOC-05:V01."""
        source = "# Heading\n\n```yaml\na: 1\nb: 2\n```\n"
        document = parse_text(source)
        block = document.fenced_blocks[0]
        mapping = block.source_map
        self.assertIsInstance(mapping, SourceMap)
        start = source.index("a: 1")
        self.assertEqual(block.content, "a: 1\nb: 2\n")
        for offset in range(len(block.content) + 1):
            self.assertEqual(mapping.to_source(offset), start + offset)
        self.assertEqual(
            mapping.to_source_span(SourceSpan(5, 9)),
            SourceSpan(start + 5, start + 9),
        )

    def test_unicode_and_crlf(self) -> None:
        """Verification: MD-LOC-06:V01, MD-LOC-07:V01."""
        source = "```x\r\nè😀\r\nβ\r\n```\r\n"
        document = parse_text(source)
        block = document.fenced_blocks[0]
        mapping = block.source_map
        self.assertEqual(block.content, "è😀\nβ\n")
        self.assertEqual(
            tuple(mapping.to_source(i) for i in range(6)),
            (6, 7, 8, 10, 11, 13),
        )
        self.assertEqual(mapping.to_source_span(SourceSpan(2, 3)),
                         SourceSpan(8, 10))
        self.assertEqual(document.source, source)

    def test_indentation_and_nested_containers(self) -> None:
        """Verification: MD-F09:V01, MD-LOC-08:V01."""
        for opening, first, second, closing in (
            ("  ```x\n", "  abc\n", "  def\n", "  ```\n"),
            ("> ```x\n", "> abc\n", "> def\n", "> ```\n"),
            ("- ```x\n", "  abc\n", "  def\n", "  ```\n"),
            ("> - ```x\n", ">   abc\n", ">   def\n", ">   ```\n"),
        ):
            with self.subTest(opening=opening):
                source = opening + first + second + closing
                block = parse_text(source).fenced_blocks[0]
                self.assertEqual(block.content, "abc\ndef\n")
                mapping = block.source_map
                a, d = source.index("abc"), source.index("def")
                self.assertEqual(mapping.to_source(0), a)
                self.assertEqual(mapping.to_source(4), d)
                # Across removed prefixes, the span is an enclosing interval.
                self.assertEqual(mapping.to_source_span(SourceSpan(2, 5)),
                                 SourceSpan(a + 2, d + 1))
                self.assertEqual(mapping.to_source_span(SourceSpan(4, 4)),
                                 SourceSpan(d, d))

    def test_partial_tab_is_synthetic(self) -> None:
        """Verification: MD-LOC-08:V01, MD-LOC-10:V01."""
        source = "  ```x\n\tfoo\n  ```\n"
        block = parse_text(source).fenced_blocks[0]
        mapping = block.source_map
        self.assertEqual(block.content, "  foo\n")
        self.assertIsNone(mapping.to_source(0))
        self.assertIsNone(mapping.to_source(1))
        self.assertIsNone(mapping.to_source_span(SourceSpan(1, 3)))
        self.assertIsNone(mapping.to_source_span(SourceSpan(0, 0)))
        self.assertEqual(mapping.to_source(2), source.index("foo"))
        start = source.index("foo")
        self.assertEqual(mapping.to_source_span(SourceSpan(2, 5)),
                         SourceSpan(start, start + 3))

    def test_empty_and_unclosed_end_positions(self) -> None:
        """Verification: MD-F10:V01, MD-LOC-09:V01, MD-LOC-05:V01."""
        for source in ("```", "```\n```", "```\nabc", "> ```\n> abc\n"):
            with self.subTest(source=source):
                block = parse_text(source).fenced_blocks[0]
                end = len(block.content)
                expected = (source.index("```", 3) if block.closed
                            else len(source))
                self.assertEqual(block.source_map.to_source(end), expected)
                self.assertEqual(
                    block.source_map.to_source_span(SourceSpan(end, end)),
                    SourceSpan(expected, expected),
                )

    def test_normalized_cr_and_null(self) -> None:
        """Verification: MD-F09:V01, MD-LOC-06:V01."""
        source = "```\rA\x00\r```"
        block = parse_text(source).fenced_blocks[0]
        self.assertEqual(block.content, "A\ufffd\n")
        self.assertEqual(block.source_map.to_source_span(SourceSpan(1, 2)),
                         SourceSpan(5, 6))
        self.assertEqual(block.source_map.to_source(2), 6)

    def test_invalid_domain_and_immutable_map(self) -> None:
        """Verification: MD-LOC-10:V01, MD-F11:V01."""
        mapping = parse_text("```\na\n```").fenced_blocks[0].source_map
        for offset in (-1, 3, True, 1.5):
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                mapping.to_source(offset)
        with self.assertRaises(ValueError):
            mapping.to_source_span(SourceSpan(0, 3))
        with self.assertRaises(FrozenInstanceError):
            mapping.end_offset = 100
        self.assertEqual(mapping.to_source(2), 6)
