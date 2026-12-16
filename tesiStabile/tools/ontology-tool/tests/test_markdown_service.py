"""Regression of ontology acquisition through the shared Markdown service."""
import hashlib
from pathlib import Path
import tempfile
import unittest

from ddta_ontology import (discover_documents, discover_sources,
                           generate_turtle, validate_documents, validate_sources)


class MarkdownServiceTests(unittest.TestCase):
    def test_snapshot_reuse(self) -> None:
        """MD-08A: reuse acquisition and preserve generated Turtle."""
        sample = Path(__file__).parent / "fixtures" / "NETWORK_SAMPLE.md"
        expected = generate_turtle(validate_sources([sample]))
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "sample.md"
            path.write_bytes(sample.read_bytes())
            documents = discover_documents([path], [])
            path.unlink()
            actual = generate_turtle(validate_documents(documents))
        self.assertEqual(actual, expected)
        # Frozen against the pre-migration NETWORK_SAMPLE.md output.
        self.assertEqual(
            hashlib.sha256(actual.turtle["network"].encode("utf-8")).hexdigest(),
            "70513c74bfd3602a375891ed4bd02e782c3b74cd33c23474b0cf7910f1632076",
        )

    def test_exact_info_bom_and_lines(self) -> None:
        """MD-08A: preserve strict fence selection and BOM/CRLF handling."""
        sample = Path(__file__).parent / "fixtures" / "NETWORK_SAMPLE.md"
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            valid = root / "valid.md"
            invalid = root / "not_normative.md"
            text = sample.read_text(encoding="utf-8-sig")
            valid.write_bytes(("\ufeff" + text.replace("\n", "\r\n")).encode())
            invalid.write_text(
                text.replace("```yaml ddta-ontology", "``` yaml ddta-ontology"),
                encoding="utf-8",
            )
            self.assertEqual(discover_sources([], [root]), [valid.resolve()])
            old = validate_sources([sample])
            new = validate_documents(discover_documents([valid], []))
            self.assertEqual([r.line for r in old.records], [11, 24])
            self.assertEqual([r.line for r in new.records], [11, 24])
            self.assertEqual(generate_turtle(old), generate_turtle(new))
