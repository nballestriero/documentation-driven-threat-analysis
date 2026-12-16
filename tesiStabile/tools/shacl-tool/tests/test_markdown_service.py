"""Verify SHACL extraction through the shared Markdown API (MD-08B)."""

from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ddta_markdown import parse_text
from ddta_shacl import Source, extract, inspect


class MarkdownServiceTests(unittest.TestCase):
    """Preserve SHACL ownership, payload, location and format diagnostics."""

    def setUp(self) -> None:
        """Create an isolated source directory."""
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / "source.md"

    def test_shared_acquisition_and_digest(self) -> None:
        """SH-EXT-01/02: one acquisition, exact content and line coordinates."""
        self.path.write_bytes(
            "\ufeff# Titolo è\r\n\r\n``` turtle ddta-shacl \r\n"
            "<urn:a> <urn:b> <urn:c> .\r\n```\r\n".encode("utf-8")
        )
        source = Source("demo", self.path)
        with patch("ddta_shacl.extractor.parse_text", wraps=parse_text) as call:
            blocks = extract([source, source])
        self.assertEqual(call.call_count, 1)
        self.assertEqual(len(blocks), 1)
        block = blocks[0]
        expected = "<urn:a> <urn:b> <urn:c> .\n"
        self.assertEqual(block.content, expected)
        self.assertEqual(block.digest, sha256(expected.encode()).hexdigest())
        self.assertEqual(block.info, "turtle ddta-shacl")
        self.assertEqual((block.start_line, block.end_line, block.content_start_line),
                         (3, 5, 4))
        self.assertTrue(block.closed and block.top_level)

    def test_nested_and_unclosed_formats(self) -> None:
        """SH-FORMAT-01: actual closure never authorizes a nested declaration."""
        self.path.write_bytes(
            b"> ```turtle ddta-shacl\n> invalid\n> ```\n\n"
            b"```turtle ddta-shacl\ninvalid"
        )
        nested, unclosed = extract([Source("demo", self.path)])
        self.assertTrue(nested.closed)
        self.assertFalse(nested.top_level)
        self.assertFalse(unclosed.closed)
        self.assertTrue(unclosed.top_level)
        self.assertEqual((unclosed.start_line, unclosed.end_line), (5, 6))
        self.assertEqual([issue.code for issue in inspect(
            (nested, unclosed), meta=False).issues],
            ["SH-FORMAT-01", "SH-FORMAT-01"])


if __name__ == "__main__":
    unittest.main()
