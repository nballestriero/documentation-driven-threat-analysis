"""Permanent functional tests of the public acquisition contract."""

from dataclasses import FrozenInstanceError
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from ddta_markdown import SourceSpan, parse_file, parse_text


class AcquisitionTests(unittest.TestCase):
    """Verify observable acquisition and source preservation."""

    def test_file_preserves_crlf_unicode(self) -> None:
        """Verification: MD-F01:V01, MD-LOC-06:V01, MD-LOC-07:V01."""
        source = "# Tàrga 🚗\r\n\r\nTesto\r\n"
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.md"
            path.write_bytes(source.encode("utf-8"))
            doc = parse_file(path)
            self.assertEqual(doc.source_id, str(path.resolve()))
            self.assertEqual(doc.source, source)
            self.assertEqual(doc.headings[0].span, SourceSpan(0, 11))
            self.assertEqual(
                doc.extract(doc.headings[0].span), "# Tàrga 🚗\r\n"
            )

    def test_buffer_no_file_access(self) -> None:
        """Verification: MD-F02:V01."""
        with patch.object(Path, "read_bytes", side_effect=AssertionError):
            doc = parse_text("# Unsaved", source_id="buffer:one")
        self.assertEqual(doc.source, "# Unsaved")
        self.assertEqual(doc.source_id, "buffer:one")
        self.assertEqual(doc.headings[0].title, "Unsaved")

    def test_equivalent_file_and_buffer(self) -> None:
        """Verification: MD-F03:V01."""
        source = "# One\n\n## Two\n"
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.md"
            path.write_bytes(source.encode("utf-8"))
            from_file = parse_file(path)
        from_text = parse_text(source)
        self.assertEqual(from_file.source, from_text.source)
        self.assertEqual(from_file.headings, from_text.headings)
        self.assertIsNone(from_text.source_id)

    def test_empty_and_plain(self) -> None:
        """Verification: MD-F10:V02."""
        for source in ("", "Plain text without headings."):
            with self.subTest(source=source):
                doc = parse_text(source)
                self.assertEqual(doc.source, source)
                self.assertEqual(doc.headings, ())

    def test_invalid_utf8(self) -> None:
        """Verification: MD-F01:V01; invalid UTF-8 is not silently repaired."""
        with TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.md"
            path.write_bytes(b"\xff")
            with self.assertRaises(UnicodeDecodeError):
                parse_file(path)

    def test_source_extraction(self) -> None:
        """Verification: MD-F07:V01, MD-LOC-01:V01."""
        doc = parse_text("A🚗é\r\nB")
        self.assertEqual(doc.extract(SourceSpan(1, 5)), "🚗é\r\n")
        self.assertEqual(doc.extract(SourceSpan(6, 6)), "")
        for start, end in ((-1, 2), (3, 2), (0, 7)):
            with self.subTest(start=start, end=end):
                with self.assertRaises(ValueError):
                    doc.extract(SourceSpan(start, end))
        with self.assertRaises(TypeError):
            SourceSpan(True, 2)

    def test_immutable_revision(self) -> None:
        """Verification: MD-F11:V01 (document, headings, intervals)."""
        doc = parse_text("# First")
        newer = parse_text("# Second")
        self.assertEqual(doc.headings[0].title, "First")
        self.assertEqual(newer.headings[0].title, "Second")
        self.assertIsInstance(doc.headings, tuple)
        for obj, attr in ((doc, "source"), (doc.headings[0], "title"),
                          (doc.headings[0].span, "start")):
            with self.assertRaises(FrozenInstanceError):
                setattr(obj, attr, "changed")


if __name__ == "__main__":
    unittest.main()
