"""Permanent CLI verification against the public Markdown contract."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from ddta_markdown import parse_file


class CliTests(unittest.TestCase):
    """Verify observable terminal behavior, not implementation details."""

    def setUp(self) -> None:
        """Create a source with repeated sections, Unicode and CRLF."""
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "example.md"
        self.source = (
            "# Titolo\r\n\r\n## Intent\r\n\r\nè😀\r\n\r\n"
            "### Detail\r\n\r\nTest\r\n\r\n## Intent\r\n\r\n"
            "  ```yaml example\r\n  name: è\r\n  ```\r\n\r\n"
            "```turtle\r\nex:a ex:b ex:c .\r\n```\r\n\r\n- Item\r\n"
        ).encode("utf-8")
        self.path.write_bytes(self.source)

    def run_cli(self, *args: str) -> subprocess.CompletedProcess[bytes]:
        """Run the documented module entry point in a separate process."""
        return subprocess.run(
            [sys.executable, "-B", "-m", "ddta_markdown", *args],
            capture_output=True, check=False,
        )

    def test_inspect(self) -> None:
        """Verification: MD-F13:V01; inspect all public collections."""
        doc = parse_file(self.path)
        result = self.run_cli("inspect", str(self.path))
        self.assertEqual(result.returncode, 0, result.stderr)
        for label, count in (("Headings", len(doc.headings)),
                             ("Sections", len(doc.sections)),
                             ("Fences", len(doc.fenced_blocks)),
                             ("List items", len(doc.list_items))):
            self.assertIn(f"{label}: {count}\n".encode(), result.stdout)
        self.assertEqual(self.path.read_bytes(), self.source)

    def test_fence_listing(self) -> None:
        """Verification: MD-F13:V01; exact filters and empty selection."""
        result = self.run_cli("fences", str(self.path), "--language", "yaml")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(b"yaml example", result.stdout)
        self.assertNotIn(b"turtle", result.stdout)
        result = self.run_cli("fences", str(self.path), "--info", "missing")
        self.assertEqual((result.returncode, result.stdout), (0, b""))

    def test_fence_extraction(self) -> None:
        """Verification: MD-F13:V01; original and interpreted UTF-8 bytes."""
        doc = parse_file(self.path)
        block = doc.find_fenced_blocks(info="yaml example")[0]
        for extra, expected in (
            ([], block.content),
            (["--original"], doc.extract(block.content_span)),
        ):
            result = self.run_cli("fences", str(self.path), "--info",
                                  "yaml example", "--extract", *extra)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(result.stdout, expected.encode("utf-8"))
        self.assertEqual(self.path.read_bytes(), self.source)

    def test_section_modes(self) -> None:
        """Verification: MD-F13:V01; all four section extraction modes."""
        doc = parse_file(self.path)
        section = doc.find_sections(title="Intent", level=2)[0]
        for heading in (True, False):
            for children in (True, False):
                flags = ([] if heading else ["--no-heading"])
                flags += ([] if children else ["--no-subsections"])
                result = self.run_cli("section", str(self.path), "--title",
                                      "Intent", "--level", "2", "--index",
                                      "0", *flags)
                expected = doc.extract_section(
                    section, include_heading=heading,
                    include_subsections=children,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout, expected.encode("utf-8"))

    def test_ambiguous_and_missing(self) -> None:
        """Verification: MD-F13:V01; no arbitrary selection or output."""
        for args in (
            ("section", str(self.path), "--title", "Intent"),
            ("section", str(self.path), "--title", "Missing"),
            ("fences", str(self.path), "--extract"),
            ("fences", str(self.path), "--extract", "--index", "-1"),
        ):
            result = self.run_cli(*args)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, b"")
            self.assertTrue(result.stderr)

    def test_input_errors_and_help(self) -> None:
        """Verification: MD-F13:V01; documented errors and help."""
        missing = self.path.with_name("missing.md")
        bad = self.path.with_name("invalid.md")
        bad.write_bytes(b"\xff")
        for path in (missing, bad):
            result = self.run_cli("inspect", str(path))
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stdout, b"")
        self.assertEqual(self.run_cli("--help").returncode, 0)
        self.assertEqual(self.run_cli("section", str(self.path)).returncode, 2)
        self.assertEqual(self.run_cli("fences", str(self.path),
                                      "--original").returncode, 2)

    def test_top_level(self) -> None:
        """Verification: MD-F13:V01; context filter preserves API selection."""
        self.path.write_bytes(b"> ```yaml\n> nested\n> ```\n\n```yaml\nroot\n```\n")
        result = self.run_cli("fences", str(self.path), "--language", "yaml",
                              "--top-level", "--extract")
        self.assertEqual((result.returncode, result.stdout), (0, b"root\n"))
