"""Single-document acquisition tests (DI-01–06, DI-08–11)."""
from __future__ import annotations

from dataclasses import FrozenInstanceError
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ddta_documentation import (
    DocumentRecord, DocumentSchemaError, acquire_document,
    acquire_document_file,
    load_schema_document, load_schema_file,
)
from ddta_markdown import parse_text

GUIDE = Path(__file__).resolve().parents[1] / "docs" / "DDTA_DOCUMENTATION.md"
META = (
    "id: FR-018\n"
    "title: Confronto OCR\n"
    "status: approved\n"
    "parent: DEC-004-FUN\n"
    "dependsOn: [FR-019, FR-020]\n"
)
BODY = (
    "# Confronto OCR\n\n"
    "## Requirement\n\nTesto.\n\n"
    "## Verification\n\n- **V01** — Condizione.\n\n"
    "```turtle\nex:Probe a ddta:Function .\n```\n"
)


def metadata_fence(content: str = META) -> str:
    """Return one complete project metadata fence."""
    return f"```yaml ddta-document\n{content}```\n\n"


class DocumentTests(unittest.TestCase):
    """Exercise acquisition using the actual normative guide."""

    @classmethod
    def setUpClass(cls) -> None:
        """Load the real normative guide once."""
        cls.schema = load_schema_file(GUIDE)

    def acquire(
        self, text: str, path: str = "FR/FR-018.md",
    ) -> DocumentRecord:
        """Acquire a source revision using the common Markdown Service."""
        return acquire_document(
            self.schema, parse_text(text, source_id="buffer:test"),
            project_path=path,
        )

    def test_valid(self) -> None:
        """DI-02–04: expose the written facts and shared structural model."""
        record = self.acquire(metadata_fence() + BODY)
        self.assertEqual(record.identifier, "FR-018")
        self.assertEqual(record.metadata["title"], "Confronto OCR")
        self.assertEqual(record.metadata["parent"], "DEC-004-FUN")
        self.assertEqual(record.metadata["dependsOn"], ("FR-019", "FR-020"))
        self.assertIs(record.declared_type, self.schema.categories["FR"])
        self.assertIs(record.filename_type, record.declared_type)
        self.assertIs(record.directory_type, record.declared_type)
        self.assertFalse(record.project_document_name)
        self.assertEqual(len(record.turtle_blocks), 1)
        self.assertEqual(len(record.verification_items), 1)
        self.assertIn("V01", record.document.extract(
            record.verification_items[0].span,
        ))

    def test_existing_revision(self) -> None:
        """DI-01: no file acquisition for an already captured revision."""
        document = parse_text(metadata_fence() + BODY, source_id="buffer:fr")
        with patch("ddta_documentation.document.parse_file",
                   side_effect=AssertionError("unexpected file access")):
            record = acquire_document(
                self.schema, document, project_path="FR/FR-018.md",
            )
        self.assertIs(record.document, document)
        self.assertIs(record.metadata_blocks[0].fence,
                      document.fenced_blocks[0])

    def test_file_equivalence(self) -> None:
        """DI-01, DI-08: file and pre-acquired text retain CRLF and Unicode."""
        text = (metadata_fence() + BODY).replace("\n", "\r\n")
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "FR-018.md"
            path.write_bytes(text.encode("utf-8"))
            actual = acquire_document_file(
                self.schema, path, project_path="FR/FR-018.md",
            )
            expected = acquire_document(
                self.schema, parse_text(text, source_id=str(path.resolve())),
                project_path="FR/FR-018.md",
            )
            self.assertEqual(actual, expected)
            self.assertEqual(actual.document.source, text)
            block = actual.metadata_blocks[0].fence
            self.assertEqual(actual.document.extract(block.span),
                             metadata_fence().replace("\n", "\r\n").rstrip()
                             + "\r\n")

    def test_missing_metadata(self) -> None:
        """DI-05: do not invent declarations from filename or directory."""
        record = self.acquire(BODY)
        self.assertIsNone(record.metadata)
        self.assertIsNone(record.identifier)
        self.assertIsNone(record.declared_type)
        self.assertEqual(record.metadata_blocks, ())
        self.assertEqual(record.filename_type.category, "FR")
        self.assertEqual(record.directory_type.category, "FR")
        self.assertEqual(len(record.document.sections), 3)

    def test_empty_document(self) -> None:
        """DI-05: even an empty editor buffer is representable."""
        record = self.acquire("")
        self.assertEqual(record.document.source, "")
        self.assertEqual(record.metadata_blocks, ())
        self.assertEqual(record.turtle_blocks, ())

    def test_missing_section(self) -> None:
        """DI-05: absence of a section is not an acquisition failure."""
        record = self.acquire(metadata_fence() + "# Confronto OCR\n")
        self.assertEqual(record.identifier, "FR-018")
        self.assertEqual(record.verification_items, ())

    def test_conflicting_evidence(self) -> None:
        """DI-02, DI-05: do not hide conflicts among identity and path."""
        record = self.acquire(metadata_fence() + BODY, "MR/DEC-003-FUN.md")
        self.assertEqual(record.declared_type.category, "FR")
        self.assertEqual(record.filename_type.category, "DEC")
        self.assertEqual(record.directory_type.category, "MR")
        self.assertEqual(record.project_path, "MR/DEC-003-FUN.md")

    def test_invalid_identity(self) -> None:
        """DI-05: preserve invalid string identifiers without normalization."""
        for identifier in ("FR-000", " FR-018 ", ""):
            with self.subTest(identifier=identifier):
                record = self.acquire(metadata_fence(f'id: "{identifier}"\n'))
                self.assertEqual(record.identifier, identifier)
                self.assertIsNone(record.declared_type)

    def test_nonstring_identity(self) -> None:
        """DI-05: do not convert YAML integers into identities."""
        record = self.acquire(metadata_fence("id: 18\n"))
        self.assertEqual(record.metadata["id"], 18)
        self.assertIsNone(record.identifier)
        self.assertIsNone(record.declared_type)

    def test_missing_fields_and_unresolved_references(self) -> None:
        """DI-05: acquire evidence, leaving validity to later validators."""
        record = self.acquire(metadata_fence(
            "id: FR-018\nparent: DEC-999-FUN\n"
            "dependsOn: [FR-018, FR-018, missing]\n",
        ))
        self.assertNotIn("title", record.metadata)
        self.assertEqual(record.metadata["parent"], "DEC-999-FUN")
        self.assertEqual(record.metadata["dependsOn"],
                         ("FR-018", "FR-018", "missing"))

    def test_duplicate_fences(self) -> None:
        """DI-05–06: never let one metadata declaration overwrite another."""
        record = self.acquire(
            metadata_fence() + metadata_fence("id: FR-019\n"),
        )
        self.assertEqual([b.values["id"] for b in record.metadata_blocks],
                         ["FR-018", "FR-019"])
        self.assertIsNone(record.metadata)
        self.assertIsNone(record.identifier)
        self.assertIsNone(record.declared_type)

    def test_bad_yaml(self) -> None:
        """DI-03, DI-05: malformed YAML retains original fence evidence."""
        record = self.acquire(metadata_fence("id: [broken\n") + BODY)
        block = record.metadata_blocks[0]
        self.assertEqual(block.problem.kind, "yaml")
        self.assertIsNone(block.values)
        self.assertIn("id: [broken", record.document.extract(block.fence.span))
        self.assertEqual(len(record.turtle_blocks), 1)

    def test_bad_explicit_yaml_tags(self) -> None:
        """DI-03, DI-05: malformed safe tags cannot crash acquisition."""
        for value in (
            "!!int ''", "!!float ''", "!!timestamp ''", "!!bool 'foo'",
            "&a [*a]", "2024-02-31",
        ):
            with self.subTest(value=value):
                record = self.acquire(metadata_fence(f"id: {value}\n"))
                self.assertEqual(
                    record.metadata_blocks[0].problem.kind, "yaml",
                )
                self.assertIsNone(record.metadata)

    def test_duplicate_key(self) -> None:
        """DI-03: duplicate keys are never repaired."""
        for text in ("id: FR-018\nid: FR-019\n", "extra: {a: 1, a: 2}\n",
                     "extra: {1: value}\n"):
            with self.subTest(text=text):
                record = self.acquire(metadata_fence(text))
                self.assertIsNone(record.metadata)
                self.assertEqual(
                    record.metadata_blocks[0].problem.kind, "yaml",
                )

    def test_unsafe_tag(self) -> None:
        """DI-03: Python object tags stay unsupported."""
        record = self.acquire(
            metadata_fence("id: !!python/object:object {}\n"),
        )
        self.assertEqual(record.metadata_blocks[0].problem.kind, "yaml")
        self.assertIsNone(record.metadata)

    def test_nonmapping_metadata(self) -> None:
        """DI-03: reject nonmapping roots, keeping their source evidence."""
        for text in ("", "null\n", "[a, b]\n", "hello\n"):
            with self.subTest(text=text):
                record = self.acquire(metadata_fence(text))
                self.assertEqual(record.metadata_blocks[0].problem.kind,
                                 "root-type")
                self.assertIsNone(record.metadata)
        empty = self.acquire(metadata_fence("{}\n"))
        self.assertEqual(empty.metadata, {})
        self.assertIsNone(empty.metadata_blocks[0].problem)

    def test_nested_fence(self) -> None:
        """DI-04–05: nested metadata is not an effective declaration."""
        text = "\n".join("> " + line for line in metadata_fence().splitlines())
        record = self.acquire(text)
        block = record.metadata_blocks[0]
        self.assertFalse(block.fence.top_level)
        self.assertIsNone(block.values)
        self.assertIsNone(record.declared_type)

    def test_nested_additional_fence(self) -> None:
        """DI-05–06: a second nested declaration cannot select a winner."""
        nested = "\n".join(
            "> " + line for line in metadata_fence("id: FR-019\n").splitlines()
        )
        record = self.acquire(metadata_fence() + nested)
        self.assertEqual(len(record.metadata_blocks), 2)
        self.assertIsNone(record.metadata)
        self.assertIsNone(record.identifier)

    def test_unclosed_fence(self) -> None:
        """DI-04–05: incomplete editing is not silently interpreted."""
        record = self.acquire("```yaml ddta-document\n" + META)
        self.assertFalse(record.metadata_blocks[0].fence.closed)
        self.assertIsNone(record.metadata)

    def test_illustrative_outer_fence(self) -> None:
        """DI-04: Markdown syntax, not regex, distinguishes examples."""
        record = self.acquire("````markdown\n" + metadata_fence() + "````\n")
        self.assertEqual(record.metadata_blocks, ())
        self.assertEqual(record.turtle_blocks, ())

    def test_exact_metadata_info(self) -> None:
        """DI-03: only the normalized exact info string is acquired."""
        text = metadata_fence().replace("yaml ddta-document",
                                        "yaml ddta-document example")
        self.assertEqual(self.acquire(text).metadata_blocks, ())
        text = metadata_fence().replace("yaml ddta-document",
                                        "yaml ddta-document   ")
        self.assertEqual(self.acquire(text).identifier, "FR-018")

    def test_turtle_evidence(self) -> None:
        """DI-04, DI-08: do not parse RDF or discard incomplete fences."""
        text = metadata_fence() + "```turtle extra\nnot RDF\n```\n\n"
        text += "```turtle\nmore incomplete RDF"
        record = self.acquire(text)
        self.assertEqual(len(record.turtle_blocks), 2)
        self.assertEqual(record.turtle_blocks[0].info, "turtle extra")
        self.assertFalse(record.turtle_blocks[1].closed)

    def test_verification_evidence(self) -> None:
        """DI-04: preserve duplicate sections, malformed and nested entries."""
        text = metadata_fence() + "# Title\n\n## Verification\n\n"
        text += ("- bad item\n  - nested item\n\n"
                 "## Verification\n\n1. ordered\n")
        record = self.acquire(text)
        self.assertEqual(len(record.verification_items), 3)
        self.assertEqual(
            [i.depth for i in record.verification_items], [1, 2, 1],
        )
        self.assertTrue(record.verification_items[-1].ordered)

    def test_special_document(self) -> None:
        """DI-02, DI-05: special name is separate from location."""
        record = self.acquire("# Progetto\n", "PROJECT_FRAMING.md")
        self.assertTrue(record.project_document_name)
        self.assertIsNone(record.declared_type)
        misplaced = self.acquire(metadata_fence(), "FR/project_framing.md")
        self.assertTrue(misplaced.project_document_name)
        self.assertEqual(misplaced.declared_type.category, "FR")
        self.assertEqual(misplaced.project_path, "FR/project_framing.md")

    def test_directory_case_evidence(self) -> None:
        """DI-02: preserve actual spelling for the future location check."""
        record = self.acquire(metadata_fence(), "fr/FR-018.MD")
        self.assertEqual(record.directory_type.category, "FR")
        self.assertEqual(record.filename_type.category, "FR")
        self.assertEqual(record.project_path, "fr/FR-018.MD")

    def test_unrelated_markdown(self) -> None:
        """DI-05: do not assign a category to arbitrary Markdown."""
        record = self.acquire("# Notes\n", "notes/README.md")
        self.assertIsNone(record.filename_type)
        self.assertIsNone(record.directory_type)
        self.assertIsNone(record.declared_type)
        self.assertFalse(record.project_document_name)

    def test_bad_logical_path(self) -> None:
        """DI-08: reject ambiguous or escaping logical paths."""
        for path in ("", "/FR/a.md", "FR/../a.md", "FR//a.md",
                     "./a.md", "FR\\a.md", "C:/a.md", "FR/a.md/"):
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    self.acquire("", path)

    def test_file_errors(self) -> None:
        """DI-05, DI-10: keep physical input errors distinct."""
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "x.md"
            with self.assertRaises(FileNotFoundError):
                acquire_document_file(self.schema, path, project_path="x.md")
            path.write_bytes(b"\xff")
            with self.assertRaises(UnicodeDecodeError):
                acquire_document_file(self.schema, path, project_path="x.md")

    def test_immutable_metadata(self) -> None:
        """DI-09: nested unexpected values also remain immutable evidence."""
        record = self.acquire(metadata_fence(
            META + "extra: {items: [{x: true}]}\n"
            "set: !!set {a: null}\n",
        ))
        with self.assertRaises(FrozenInstanceError):
            record.project_path = "another.md"
        with self.assertRaises(TypeError):
            record.metadata["id"] = "FR-019"
        with self.assertRaises(TypeError):
            record.metadata["extra"]["items"][0]["x"] = False
        self.assertEqual(record.metadata["set"], frozenset({"a"}))

    def test_unexpected_values_preserved(self) -> None:
        """DI-05: incorrect field types remain available for validation."""
        record = self.acquire(metadata_fence(
            "id: FR-018\nstatus: true\nparent: {target: DEC-004-FUN}\n"
            "dependsOn: [null, 42]\n",
        ))
        self.assertIs(record.metadata["status"], True)
        self.assertEqual(
            dict(record.metadata["parent"]), {"target": "DEC-004-FUN"},
        )
        self.assertEqual(record.metadata["dependsOn"], (None, 42))

    def test_extension(self) -> None:
        """DI-11: a new category needs no acquisition code change."""
        guide = self.schema.document
        original = next(
            block.content for block in guide.find_fenced_blocks(
                info="yaml ddta-document-schema",
            ) if "category: FR\n" in block.content
        )
        new = original.replace("category: FR", "category: XR")
        new = new.replace("pattern: ^FR-", "pattern: ^XR-")
        new = new.replace("directory: FR", "directory: XR")
        new = new.replace("Verification", "Acceptance")
        schema = load_schema_document(parse_text(
            guide.source + "\n\n```yaml ddta-document-schema\n"
            + new + "```\n",
        ))
        document = parse_text(
            metadata_fence("id: XR-001\n")
            + "# Title\n\n## Acceptance\n\n- **V01** — test\n",
        )
        record = acquire_document(
            schema, document, project_path="XR/XR-001.md",
        )
        self.assertEqual(record.declared_type.category, "XR")
        self.assertEqual(record.filename_type.category, "XR")
        self.assertEqual(record.directory_type.category, "XR")
        self.assertEqual(len(record.verification_items), 1)

    def test_normative_ambiguity(self) -> None:
        """DI-02: concrete schema ambiguity remains a normative error."""
        guide = self.schema.document
        original = next(
            block.content for block in guide.find_fenced_blocks(
                info="yaml ddta-document-schema",
            ) if "category: FR\n" in block.content
        )
        new = original.replace("category: FR", "category: XR")
        new = new.replace("pattern: ^FR-", "pattern: ^(?:FR|XR)-")
        new = new.replace("directory: FR", "directory: XR")
        schema = load_schema_document(parse_text(
            guide.source + "\n\n```yaml ddta-document-schema\n"
            + new + "```\n",
        ))
        with self.assertRaises(DocumentSchemaError):
            acquire_document(
                schema, parse_text(metadata_fence()),
                project_path="FR/FR-018.md",
            )
