"""Metadata and identity validation contracts (DOC-04A3.1, DV-S01–04)."""
from __future__ import annotations

from dataclasses import FrozenInstanceError
from pathlib import Path
import unittest
from unittest.mock import patch

from ddta_documentation import (
    DocumentSchemaError, DocumentSchemaSnapshot, DocumentSourceFailure,
    StructureValidationResult, build_document_index, load_schema_document,
    load_schema_file, validate_document_structure,
)
from ddta_markdown import parse_text

GUIDE = Path(__file__).resolve().parents[1] / "docs" / "DDTA_DOCUMENTATION.md"
FR_PATH = "FR/FR-018.md"
FR_FIELDS = (
    "id: FR-018\ntitle: Confronto OCR\nstatus: approved\nparent: DEC-004-FUN\n"
)
MR_FIELDS = "id: MR-002\ntitle: Riconoscimento\nstatus: approved\n"


FR_BODY = "# Confronto OCR\n\n## Requirement\nObbligo.\n\n## Verification\n- **V01** — condizione.\n"
MR_BODY = "# Riconoscimento\n\n## Intent\nIntento.\n\n## Context\nContesto.\n\n## Scope\nPerimetro.\n"


def metadata(fields: str) -> str:
    """Create one ordinary document metadata fence."""
    return f"```yaml ddta-document\n{fields}```\n\n"


class StructureTests(unittest.TestCase):
    """Assert public outcomes and original evidence."""

    @classmethod
    def setUpClass(cls) -> None:
        """Acquire the real normative guide once for all cases."""
        cls.schema = load_schema_file(GUIDE)
        cls.guide_source = cls.schema.document.source

    def validate(
        self, text: str, path: str = FR_PATH, *,
        schema: DocumentSchemaSnapshot | None = None,
    ) -> StructureValidationResult:
        """Build a bounded index and validate only the requested revision."""
        index = build_document_index(
            schema if schema is not None else self.schema,
            [(path, parse_text(text, source_id=f"buffer:{path}"))],
        )
        return validate_document_structure(index, path)

    def codes(self, result: StructureValidationResult) -> list[str]:
        """Return metadata/identity code suffixes in canonical order."""
        return [finding.code.removeprefix("DDTA-DOC-")
                for finding in result.findings
                if finding.rule_id in ("DV-S02", "DV-S03", "DV-S04")]

    def test_valid_local_profile(self) -> None:
        """DV-S01–04: the limited profile does not require existing targets."""
        result = self.validate(metadata(FR_FIELDS) + FR_BODY)
        self.assertEqual(result.status, "conform")
        self.assertTrue(result.complete)
        self.assertEqual(result.profile, "local-structure")
        self.assertEqual([check.rule_id for check in result.checks],
                         ["DV-S02", "DV-S03", "DV-S04", "DV-S06", "DV-S07",
                          "DV-S08", "DV-S09"])
        self.assertEqual(result.findings, ())

    def test_valid_mr(self) -> None:
        """DV-S03: parent is not mandatory for the declared root category."""
        self.assertEqual(
            self.validate(metadata(MR_FIELDS) + MR_BODY, "MR/MR-002.md").status,
            "conform",
        )

    def test_no_reacquisition(self) -> None:
        """DV-S01, DV-S14: validation uses existing frozen evidence only."""
        index = build_document_index(self.schema, [
            (FR_PATH, parse_text(metadata(FR_FIELDS) + FR_BODY)),
        ])
        with patch("ddta_documentation.index.acquire_document",
                   side_effect=AssertionError("reacquisition")), patch(
            "ddta_documentation.document.load_yaml",
            side_effect=AssertionError("YAML reparse"),
        ), patch("builtins.open", side_effect=AssertionError("I/O")):
            result = validate_document_structure(index, FR_PATH)
        self.assertEqual(result.status, "conform")

    def test_no_global_uniqueness(self) -> None:
        """DV-S01: the local API does not check peers or global uniqueness."""
        index = build_document_index(self.schema, [
            (FR_PATH, parse_text(metadata(FR_FIELDS) + FR_BODY)),
            ("other.md", parse_text(metadata(FR_FIELDS))),
        ])
        self.assertEqual(
            validate_document_structure(index, FR_PATH).status, "conform",
        )

    def test_missing_metadata(self) -> None:
        """DV-S02, DV-S12: report absence without fabricated missing fields."""
        result = self.validate("# Confronto")
        self.assertEqual(self.codes(result), ["METADATA-MISSING"])
        self.assertEqual([check.status for check in result.checks],
                         ["nonconform"] + ["not-evaluable"] * 6)
        self.assertFalse(result.complete)
        self.assertEqual(result.status, "nonconform")

    def test_empty_document(self) -> None:
        """DV-S02, DV-S11: the empty source has an actual empty interval."""
        result = self.validate("")
        span = result.findings[0].evidence[0].span
        self.assertEqual((span.start, span.end), (0, 0))

    def test_duplicate_metadata(self) -> None:
        """DV-S02: all competing fence locations are preserved."""
        result = self.validate(metadata(FR_FIELDS) + metadata(MR_FIELDS))
        self.assertEqual(self.codes(result), ["METADATA-DUPLICATE"])
        self.assertEqual(len(result.findings[0].evidence), 2)
        self.assertFalse(result.complete)

    def test_nested_metadata(self) -> None:
        """DV-S02: a nested fence cannot substitute a root declaration."""
        text = "\n".join("> " + line for line in
                         metadata(FR_FIELDS).strip().splitlines()) + "\n"
        result = self.validate(text)
        self.assertEqual(self.codes(result), ["METADATA-NESTED"])
        self.assertFalse(result.complete)

    def test_unclosed_metadata(self) -> None:
        """DV-S02, DV-S12: incomplete editing yields the actual fence error."""
        result = self.validate("```yaml ddta-document\n" + FR_FIELDS)
        self.assertEqual(self.codes(result), ["METADATA-UNCLOSED"])
        self.assertFalse(result.complete)

    def test_malformed_yaml(self) -> None:
        """DV-S02: acquisition errors are reused without reparsing."""
        result = self.validate(metadata("id: [\n"))
        self.assertEqual(self.codes(result), ["METADATA-INVALID"])
        self.assertFalse(result.complete)

    def test_duplicate_yaml_key(self) -> None:
        """DV-S02: the shared YAML duplicate-key error is retained."""
        result = self.validate(metadata(FR_FIELDS + "id: FR-019\n"))
        self.assertEqual(self.codes(result), ["METADATA-INVALID"])

    def test_nonmapping_metadata(self) -> None:
        """DV-S02: sequences cannot become metadata mappings."""
        self.assertEqual(
            self.codes(self.validate(metadata("- FR-018\n"))),
            ["METADATA-INVALID"],
        )

    def test_metadata_position(self) -> None:
        """DV-S02: usable, misplaced metadata is independently diagnosed."""
        result = self.validate("# Confronto OCR\n\n" + metadata(FR_FIELDS)
                               + FR_BODY.split("\n\n", 1)[1])
        self.assertEqual(self.codes(result), ["METADATA-POSITION"])
        self.assertTrue(result.complete)

    def test_leading_whitespace(self) -> None:
        """DV-S02: leading blank lines are not document content."""
        self.assertEqual(
            self.validate("\n \n" + metadata(FR_FIELDS) + FR_BODY).status, "conform",
        )

    def test_example_does_not_count(self) -> None:
        """DV-S02: a literal Markdown example is not a metadata declaration."""
        text = "````markdown\n" + metadata(FR_FIELDS) + "````\n"
        self.assertEqual(self.codes(self.validate(text)), ["METADATA-MISSING"])

    def test_missing_mandatory_fields(self) -> None:
        """DV-S03: required fields follow the common and effective contract."""
        result = self.validate(metadata("id: FR-018\n"))
        self.assertEqual(
            {finding.field for finding in result.findings
             if finding.rule_id == "DV-S03"},
            {"title", "status", "parent"},
        )
        self.assertTrue(all(f.code.endswith("FIELD-MISSING")
                            for f in result.findings
                            if f.rule_id == "DV-S03"))

    def test_forbidden_parent(self) -> None:
        """DV-S03: an MR parent is forbidden, even if null."""
        result = self.validate(
            metadata(MR_FIELDS + "parent: null\n"), "MR/MR-002.md",
        )
        self.assertEqual(self.codes(result), ["METADATA-FORBIDDEN"])

    def test_unknown_field(self) -> None:
        """DV-S03: unknown metadata is not silently discarded."""
        result = self.validate(metadata(FR_FIELDS + "extra: true\n"))
        self.assertEqual(self.codes(result), ["METADATA-UNKNOWN"])
        self.assertEqual(result.findings[0].field, "extra")

    def test_wrong_scalar_types(self) -> None:
        """DV-S03: numeric, boolean and null values are not strings."""
        text = "id: FR-018\ntitle: 42\nstatus: true\nparent: null\n"
        result = self.validate(metadata(text))
        self.assertEqual(self.codes(result), ["METADATA-TYPE"] * 3)

    def test_invalid_status(self) -> None:
        """DV-S03: allowed values are exact declared strings."""
        result = self.validate(metadata(
            FR_FIELDS.replace("approved", "draft"),
        ))
        self.assertEqual(self.codes(result), ["METADATA-VALUE"])

    def test_blank_title(self) -> None:
        """DV-S03: a required document title cannot be whitespace alone."""
        result = self.validate(metadata(FR_FIELDS.replace(
            "Confronto OCR", "'  '",
        )))
        self.assertEqual(self.codes(result), ["METADATA-VALUE"])

    def test_reference_format(self) -> None:
        """DV-S03: declared ID patterns determine reference syntax."""
        result = self.validate(metadata(
            FR_FIELDS.replace("DEC-004-FUN", "DEC-4"),
        ))
        self.assertEqual(self.codes(result), ["REFERENCE-FORMAT"])

    def test_relations_not_validated(self) -> None:
        """DV-S14: do not check targets, parent category or loops."""
        result = self.validate(metadata(
            FR_FIELDS.replace("DEC-004-FUN", "SR-001")
            + "dependsOn: [FR-018, FR-019]\n",
        ) + FR_BODY)
        self.assertEqual(result.status, "conform")

    def test_scalar_reference_list(self) -> None:
        """DV-S03: a scalar reference must not become a list."""
        result = self.validate(metadata(FR_FIELDS + "dependsOn: FR-002\n"))
        self.assertEqual(self.codes(result), ["METADATA-TYPE"])

    def test_mixed_reference_list(self) -> None:
        """DV-S03: diagnose mixed entries and duplicate written strings."""
        text = metadata(
            FR_FIELDS + "dependsOn: [FR-002, false, junk, FR-002]\n",
        )
        result = self.validate(text)
        self.assertEqual(self.codes(result), [
            "METADATA-TYPE", "REFERENCE-FORMAT", "REFERENCE-DUPLICATE",
        ])
        self.assertTrue(all(f.field == "dependsOn" for f in result.findings
                            if f.rule_id == "DV-S03"))

    def test_empty_optional_list(self) -> None:
        """DV-S03: the optional reference list permits zero references."""
        self.assertEqual(self.validate(metadata(
            FR_FIELDS + "dependsOn: []\n",
        ) + FR_BODY).status, "conform")

    def test_unresolved_id_common_fields(self) -> None:
        """DV-S03–04, DV-S12: check common rules without guessing category."""
        result = self.validate(metadata("id: unknown\nstatus: bad\n"))
        self.assertEqual(self.codes(result), [
            "METADATA-FIELD-MISSING", "METADATA-VALUE", "ID-FORMAT",
        ])
        self.assertFalse(result.complete)
        self.assertNotIn("parent", [f.field for f in result.findings])

    def test_wrong_id_type(self) -> None:
        """DV-S03–04: a non-string ID is not coerced or repaired."""
        result = self.validate(metadata(FR_FIELDS.replace("FR-018", "18")))
        self.assertEqual(self.codes(result), ["METADATA-TYPE"])
        self.assertEqual(result.checks[2].status, "not-evaluable")

    def test_empty_id(self) -> None:
        """DV-S04: an empty written string violates all identity patterns."""
        result = self.validate(metadata(FR_FIELDS.replace("FR-018", "''")))
        self.assertEqual(self.codes(result), ["ID-FORMAT"])

    def test_wrong_filename(self) -> None:
        """DV-S04: use declared ID, not the differing filename's identity."""
        result = self.validate(metadata(FR_FIELDS), "FR/FR-019.md")
        self.assertEqual(self.codes(result), ["FILENAME"])

    def test_wrong_directory(self) -> None:
        """DV-S04: use the exact declared category directory."""
        result = self.validate(metadata(FR_FIELDS), "MR/FR-018.md")
        self.assertEqual(self.codes(result), ["DIRECTORY"])

    def test_nested_directory(self) -> None:
        """DV-S04: the declared layout is direct, not recursive."""
        result = self.validate(metadata(FR_FIELDS), "FR/sub/FR-018.md")
        self.assertEqual(self.codes(result), ["DIRECTORY"])

    def test_case_mismatch(self) -> None:
        """DV-S04: logical contract spelling is exact on every platform."""
        result = self.validate(metadata(FR_FIELDS), "fr/FR-018.MD")
        self.assertEqual(self.codes(result), ["FILENAME", "DIRECTORY"])

    def test_project_document_local(self) -> None:
        """DV-S02, DV-S04: fixed-name special document needs no metadata."""
        result = self.validate("# Framing", "PROJECT_FRAMING.md")
        self.assertEqual(result.status, "conform")
        self.assertEqual([check.rule_id for check in result.checks],
                         ["DV-S02", "DV-S04", "DV-S08"])

    def test_project_document_forbidden_metadata(self) -> None:
        """DV-S02: special-document name selects its own forbidden metadata."""
        result = self.validate(metadata(FR_FIELDS), "PROJECT_FRAMING.md")
        self.assertEqual(self.codes(result), ["METADATA-FORBIDDEN"])

    def test_project_document_placement(self) -> None:
        """DV-S04: misplaced special paths are not ordinary documents."""
        result = self.validate("# Framing", "FR/project_framing.md")
        self.assertEqual(self.codes(result), ["PROJECT-DOCUMENT-PLACEMENT"])
        self.assertIsNone(result.findings[0].evidence[0].span)

    def test_unknown_and_excluded_path(self) -> None:
        """DV-S01: an excluded or unknown path is caller misuse."""
        index = build_document_index(self.schema, [
            ("notes.md", parse_text("# Notes")),
        ])
        for path in ("notes.md", "unknown.md"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                validate_document_structure(index, path)

    def test_unreadable_source(self) -> None:
        """DV-S12: retain failures without inventing validation errors."""
        failure = DocumentSourceFailure(FR_PATH, "io", "File inaccessible")
        index = build_document_index(
            self.schema, [], source_failures=[failure],
        )
        result = validate_document_structure(index, FR_PATH)
        self.assertIs(result.source_failure, failure)
        self.assertEqual(result.status, "not-evaluable")
        self.assertFalse(result.complete)
        self.assertEqual(result.findings, ())

    def test_original_evidence_crlf(self) -> None:
        """DV-S11: preserve the entire source fence and normative origins."""
        text = ("\r\n" + metadata(FR_FIELDS + "extra: 'à😀'\n")
                .replace("\n", "\r\n"))
        document = parse_text(text, source_id="buffer:unicode")
        index = build_document_index(self.schema, [(FR_PATH, document)])
        result = validate_document_structure(index, FR_PATH)
        finding = result.findings[0]
        self.assertEqual(finding.evidence[0].source_id, "buffer:unicode")
        self.assertEqual(finding.evidence[0].span,
                         index.documents[0].metadata_blocks[0].fence.span)
        self.assertIn("extra: 'à😀'\r\n", document.extract(
            finding.evidence[0].span,
        ))
        self.assertEqual(finding.normative_origins, (
            self.schema.common.origin, self.schema.categories["FR"].origin,
        ))

    def test_unclassified_and_immutable(self) -> None:
        """DV-S11: no severity in the immutable recognition outcome."""
        result = self.validate(metadata(FR_FIELDS + "unknown: true\n"))
        self.assertFalse(hasattr(result.findings[0], "severity"))
        with self.assertRaises(FrozenInstanceError):
            result.findings[0].code = "replacement"
        with self.assertRaises(FrozenInstanceError):
            result.checks = ()

    def test_deterministic(self) -> None:
        """DV-S11: repeated validation returns identical findings and order."""
        text = metadata(FR_FIELDS + "z: true\na: true\n")
        a, b = self.validate(text), self.validate(text)
        self.assertEqual(a, b)
        self.assertEqual([f.field for f in a.findings if f.rule_id == "DV-S03"], ["a", "z"])

    def test_new_category(self) -> None:
        """DV-S13: use a new schema category without Python modifications."""
        mr = next(block.content for block in self.schema.document.fenced_blocks
                  if block.info == "yaml ddta-document-schema"
                  and "category: MR" in block.content)
        extra = mr.replace("category: MR", "category: XX").replace(
            "^MR-", "^XX-",
        ).replace("directory: MR", "directory: newdocs").replace(
            "    allowed: false",
            "    allowed: true\n    required: true\n    categories:\n    - FR",
        )
        guide = (self.guide_source + "\n```yaml ddta-document-schema\n"
                 + extra + "```\n")
        schema = load_schema_document(parse_text(guide))
        fields = MR_FIELDS.replace("MR-002", "XX-002")
        result = self.validate(metadata(fields), "newdocs/XX-002.md",
                               schema=schema)
        self.assertEqual(self.codes(result), ["METADATA-FIELD-MISSING"])
        self.assertEqual(result.findings[0].field, "parent")
        self.assertEqual(self.validate(metadata(
            fields + "parent: FR-003\n",
        ) + MR_BODY, "newdocs/XX-002.md", schema=schema).status, "conform")

    def test_changed_common_policy(self) -> None:
        """DV-S13: changed allowed values and uniqueness are authoritative."""
        guide = self.guide_source.replace("- approved", "- reviewed", 1)
        guide = guide.replace("uniqueItems: true", "uniqueItems: false", 1)
        schema = load_schema_document(parse_text(guide))
        text = metadata(FR_FIELDS + "dependsOn: [FR-002, FR-002]\n")
        self.assertEqual(self.codes(self.validate(text, schema=schema)),
                         ["METADATA-VALUE"])
        self.assertEqual(self.validate(
            text.replace("approved", "reviewed") + FR_BODY, schema=schema,
        ).status, "conform")

    def test_new_common_field(self) -> None:
        """DV-S13: generic common fields participate without Python changes."""
        guide = self.guide_source.replace(
            "additionalMetadata: false",
            "  reviewer:\n    type: string\n    required: true\n"
            "additionalMetadata: false", 1,
        )
        schema = load_schema_document(parse_text(guide))
        result = self.validate(metadata(FR_FIELDS), schema=schema)
        self.assertEqual(self.codes(result), ["METADATA-FIELD-MISSING"])
        self.assertEqual(result.findings[0].field, "reviewer")
        self.assertEqual(self.validate(metadata(
            FR_FIELDS + "reviewer: Person\n",
        ) + FR_BODY, schema=schema).status, "conform")

    def test_configured_project_document_name(self) -> None:
        """DV-S13: fixed-name location is a declared contract."""
        guide = self.guide_source.replace(
            "filename: PROJECT_FRAMING.md", "filename: OVERVIEW.md", 1,
        )
        schema = load_schema_document(parse_text(guide))
        result = self.validate("# Overview", "OVERVIEW.md", schema=schema)
        self.assertEqual(result.status, "conform")

    def test_peer_failure_does_not_invalidate_local_check(self) -> None:
        """DV-S12: a captured local document remains independently testable."""
        index = build_document_index(self.schema, [
            (FR_PATH, parse_text(metadata(FR_FIELDS) + FR_BODY)),
        ], source_failures=[
            DocumentSourceFailure("FR/FR-019.md", "decode", "invalid UTF-8"),
        ])
        result = validate_document_structure(index, FR_PATH)
        self.assertTrue(result.complete)
        self.assertEqual(result.status, "conform")

    def test_ambiguous_reference_is_normative_error(self) -> None:
        """DV-S03: overlapping reference patterns are not arbitrary matches."""
        mr = next(block.content for block in self.schema.document.fenced_blocks
                  if block.info == "yaml ddta-document-schema"
                  and "category: MR" in block.content)
        extra = mr.replace("category: MR", "category: XX").replace(
            "^MR-", "^(?:MR|XX)-",
        ).replace("directory: MR", "directory: XX")
        schema = load_schema_document(parse_text(
            self.guide_source + "\n```yaml ddta-document-schema\n"
            + extra + "```\n",
        ))
        with self.assertRaises(DocumentSchemaError):
            self.validate(metadata(FR_FIELDS + "dependsOn: [MR-002]\n"),
                          schema=schema)


if __name__ == "__main__":
    unittest.main()
