"""Local content contracts and provenance (DV-S06–09, DV-S11–14)."""
from __future__ import annotations

import unittest

from ddta_documentation import (
    DocumentSchemaSnapshot, StructureCheckResult, StructureValidationResult,
    build_document_index,
    load_schema_document, load_schema_file, validate_document_structure,
)
from ddta_markdown import parse_text

from test_structure import FR_BODY, FR_FIELDS, FR_PATH, GUIDE, MR_BODY, MR_FIELDS
from test_structure import metadata


class ContentTests(unittest.TestCase):
    """Test declared controls on actual Markdown snapshots, not regex mocks."""

    @classmethod
    def setUpClass(cls) -> None:
        """Load the actual normative guide."""
        cls.schema = load_schema_file(GUIDE)

    def validate(
        self, body: str = FR_BODY, *, fields: str = FR_FIELDS,
        path: str = FR_PATH, schema: DocumentSchemaSnapshot | None = None,
    ) -> StructureValidationResult:
        """Validate one original revision, with no global relationship checks."""
        text = metadata(fields) + body if fields else body
        index = build_document_index(
            schema or self.schema, [(path, parse_text(text, source_id="buffer"))],
        )
        return validate_document_structure(index, path)

    def check(self, result: StructureValidationResult,
              rule: str) -> StructureCheckResult:
        """Select one applicable control by its stable requirement ID."""
        return next(check for check in result.checks if check.rule_id == rule)

    def codes(self, result: StructureValidationResult, rule: str) -> list[str]:
        """Get observed violations of one control, without classification."""
        return [f.code.removeprefix("DDTA-DOC-")
                for f in self.check(result, rule).findings]

    def modified(self, old: str, new: str) -> DocumentSchemaSnapshot:
        """Change only the FR contract, not its illustrative examples."""
        block = next(b for b in self.schema.document.fenced_blocks
                     if b.info == "yaml ddta-document-schema"
                     and "category: FR\n" in b.content)
        self.assertIn(old, block.content)
        current = self.schema.document.source.replace("\r\n", "\n")
        return load_schema_document(parse_text(
            current.replace(block.content, block.content.replace(old, new, 1),
                            1),
        ))

    def test_valid_fr(self) -> None:
        """DV-S06–09: complete ordinary local profile."""
        result = self.validate()
        self.assertTrue(result.complete)
        self.assertEqual(result.status, "conform")

    def test_valid_mr(self) -> None:
        """DV-S09: no verification contract means no check."""
        result = self.validate(MR_BODY, fields=MR_FIELDS, path="MR/MR-002.md")
        self.assertEqual(result.status, "conform")
        self.assertNotIn("DV-S09", [c.rule_id for c in result.checks])

    def test_valid_dec(self) -> None:
        """DV-S06–09: category-specific sections follow the guide."""
        result = self.validate(
            "# Choice\n\n## Context\na\n## Decision\nb\n## Rationale\nc\n",
            fields="id: DEC-004-FUN\ntitle: Choice\nstatus: approved\nparent: MR-002\n",
            path="DEC/DEC-004-FUN.md",
        )
        self.assertEqual(result.status, "conform")

    def test_valid_sr(self) -> None:
        """DV-S06–09: specialist requirements reuse the declared controls."""
        result = self.validate(
            FR_BODY, fields=FR_FIELDS.replace("FR-018", "SR-018").replace(
                "DEC-004-FUN", "FR-018"),
            path="SR/SR-018.md",
        )
        self.assertEqual(result.status, "conform")

    def test_crlf_unicode_evidence(self) -> None:
        """DV-S11: original Unicode and CRLF offsets remain exact."""
        content = metadata(FR_FIELDS) + FR_BODY.replace("V01", "V00")
        content = content.replace("condizione.", "Città ✓.").replace("\n", "\r\n")
        index = build_document_index(self.schema, [
            (FR_PATH, parse_text(content, source_id="buffer")),
        ])
        result = validate_document_structure(index, FR_PATH)
        finding = self.check(result, "DV-S09").findings[0]
        span = finding.evidence[0].span
        self.assertEqual(content[span.start:span.end],
                         "- **V00** — Città ✓.\r\n")

    def test_unresolved_category(self) -> None:
        """DV-S12: the common title remains checkable without a category."""
        result = self.validate(fields=FR_FIELDS.replace("FR-018", "XX-018"))
        self.assertEqual(self.check(result, "DV-S06").status, "conform")
        for rule in ("DV-S07", "DV-S08", "DV-S09"):
            self.assertEqual(self.check(result, rule).status, "not-evaluable")

    def test_new_category_content(self) -> None:
        """DV-S13: new categories reuse content rules and verification syntax."""
        block = next(b for b in self.schema.document.fenced_blocks
                     if b.info == "yaml ddta-document-schema"
                     and "category: FR\n" in b.content)
        extra = block.content.replace("category: FR", "category: XX").replace(
            "^FR-", "^XX-").replace("directory: FR", "directory: XX").replace(
            "identifierPattern: ^V(?!00)[0-9]{2}$", "identifierPattern: ^T[0-9]{2}$")
        schema = load_schema_document(parse_text(
            self.schema.document.source + "\n```yaml ddta-document-schema\n"
            + extra + "```\n",
        ))
        fields = FR_FIELDS.replace("FR-018", "XX-018")
        self.assertEqual(self.validate(FR_BODY.replace("V01", "T01"),
                                       fields=fields, path="XX/XX-018.md",
                                       schema=schema).status, "conform")
        self.assertEqual(self.codes(self.validate(FR_BODY, fields=fields,
                         path="XX/XX-018.md", schema=schema), "DV-S09"),
                         ["VERIFICATION-FORMAT", "VERIFICATION-MIN"])

    def test_missing_title(self) -> None:
        """DV-S06–09: Reject absence of a root H1."""
        self.assertEqual(self.codes(self.validate(FR_BODY.split("\n\n", 1)[1]), "DV-S06"),
                         ["TITLE-MISSING"])

    def test_duplicate_title(self) -> None:
        """DV-S06–09: Keep evidence of competing H1 headings."""
        result = self.validate(FR_BODY + "\n# Another\n")
        check = self.check(result, "DV-S06")
        self.assertEqual(self.codes(result, "DV-S06"), ["TITLE-DUPLICATE"])
        self.assertEqual(len(check.findings[0].evidence), 2)
        self.assertFalse(check.complete)

    def test_title_mismatch_provenance(self) -> None:
        """DV-S06–09: Localize both sides of an exact title mismatch."""
        result = self.validate(FR_BODY.replace("Confronto OCR", "Other"))
        finding = self.check(result, "DV-S06").findings[0]
        self.assertEqual(finding.code, "DDTA-DOC-TITLE-MISMATCH")
        text = metadata(FR_FIELDS) + FR_BODY.replace("Confronto OCR", "Other")
        heading, block = finding.evidence
        self.assertEqual(text[heading.span.start:heading.span.end].strip(),
                         "# Other")
        self.assertIn("title: Confronto OCR",
                      text[block.span.start:block.span.end])
        self.assertEqual(heading.source_id, "buffer")
        self.assertEqual(finding.normative_origins, (self.schema.common.origin,))

    def test_title_exact_written(self) -> None:
        """DV-S06: compare Unicode and written inline markup, not rendering."""
        title = "Città **OCR**"
        result = self.validate(FR_BODY.replace("Confronto OCR", title),
                               fields=FR_FIELDS.replace("Confronto OCR", title))
        self.assertEqual(result.status, "conform")

    def test_setext_title(self) -> None:
        """DV-S06–09: Use the common service for Setext headings."""
        result = self.validate(FR_BODY.replace("# Confronto OCR",
                                               "Confronto OCR\n============"))
        self.assertEqual(result.status, "conform")

    def test_nested_headings(self) -> None:
        """DV-S06–09: Do not count container headings as document headings."""
        result = self.validate(FR_BODY + "\n> # Example\n> ## Fake\n")
        self.assertEqual(result.status, "conform")

    def test_title_position(self) -> None:
        """DV-S06–09: Detect intervening prose between metadata and title."""
        result = self.validate("A paragraph.\n\n" + FR_BODY)
        self.assertEqual(self.codes(result, "DV-S06"), ["TITLE-POSITION"])

    def test_invalid_title_field(self) -> None:
        """DV-S06–09: Avoid comparing a non-string metadata title."""
        result = self.validate(fields=FR_FIELDS.replace("Confronto OCR", "8"))
        self.assertEqual(self.codes(result, "DV-S06"), [])
        self.assertFalse(self.check(result, "DV-S06").complete)

    def test_required_section_missing(self) -> None:
        """DV-S06–09: Identify a missing declared mandatory H2."""
        result = self.validate(FR_BODY.replace("## Requirement\nObbligo.\n", ""))
        self.assertEqual(self.codes(result, "DV-S07"), ["SECTION-MISSING"])

    def test_duplicate_section(self) -> None:
        """DV-S06–09: Retain all locations of a repeated section."""
        result = self.validate(FR_BODY + "\n## Requirement\nOther.\n")
        check = self.check(result, "DV-S07")
        self.assertEqual(self.codes(result, "DV-S07"), ["SECTION-DUPLICATE"])
        self.assertEqual(len(check.findings[0].evidence), 2)

    def test_exact_section_names(self) -> None:
        """DV-S06–09: Do not normalize case when matching section names."""
        result = self.validate(FR_BODY.replace("## Requirement", "## requirement"))
        self.assertEqual(self.codes(result, "DV-S07"),
                         ["SECTION-MISSING", "SECTION-UNKNOWN"])

    def test_optional_and_subsections(self) -> None:
        """DV-S06–09: Allow declared optional sections and deeper headings."""
        result = self.validate(FR_BODY + "\n## Context\n### Detail\nText.\n")
        self.assertEqual(result.status, "conform")

    def test_literal_example(self) -> None:
        """DV-S06–09: Ignore headings and Turtle written inside literal examples."""
        result = self.validate(FR_BODY + "\n````markdown\n## Fake\n"
                               "```turtle\nex:Fake a ex:Example .\n```\n````\n")
        self.assertEqual(result.status, "conform")

    def test_changed_sections(self) -> None:
        """DV-S06–09: Use the changed normative required section."""
        schema = self.modified("- Requirement", "- Obligation")
        self.assertEqual(self.codes(self.validate(schema=schema), "DV-S07"),
                         ["SECTION-MISSING", "SECTION-UNKNOWN"])
        self.assertEqual(self.validate(
            FR_BODY.replace("## Requirement", "## Obligation"), schema=schema,
        ).status, "conform")

    def test_additional_sections(self) -> None:
        """DV-S06–09: Honor an explicit allowance for new root sections."""
        schema = self.modified("additionalSections: false",
                               "additionalSections: true")
        self.assertEqual(self.validate(FR_BODY + "\n## Notes\n",
                                       schema=schema).status, "conform")

    def test_turtle_not_parsed(self) -> None:
        """DV-S06–09: Leave RDF syntax and semantic analysis to specialist services."""
        result = self.validate(FR_BODY + "\n```turtle\nnot RDF!\n```\n")
        self.assertEqual(result.status, "conform")

    def test_turtle_extra_info(self) -> None:
        """DV-S06–09: Reject noncanonical semantic Turtle info strings."""
        result = self.validate(FR_BODY + "\n```turtle other\ntext\n```\n")
        self.assertEqual(self.codes(result, "DV-S08"), ["TURTLE-INFO"])

    def test_nested_turtle(self) -> None:
        """DV-S06–09: Reject semantic Turtle nested in containers."""
        result = self.validate(FR_BODY + "\n> ```turtle\n> text\n> ```\n")
        self.assertEqual(self.codes(result, "DV-S08"), ["TURTLE-POSITION"])

    def test_indented_turtle(self) -> None:
        """DV-S06–09: Enforce the existing column-zero semantic fence contract."""
        result = self.validate(FR_BODY + "\n  ```turtle\n  text\n  ```\n")
        self.assertEqual(self.codes(result, "DV-S08"), ["TURTLE-POSITION"])

    def test_unclosed_turtle(self) -> None:
        """DV-S06–09: Recognize unclosed Turtle without claiming completeness."""
        result = self.validate(FR_BODY + "\n```turtle\ntext\n")
        self.assertEqual(self.codes(result, "DV-S08"), ["TURTLE-UNCLOSED"])
        self.assertFalse(result.complete)

    def test_required_turtle(self) -> None:
        """DV-S06–09: Interpret a changed Turtle presence requirement."""
        schema = self.modified("ontology:\n  allowed: true\n  required: false",
                               "ontology:\n  allowed: true\n  required: true")
        self.assertEqual(self.codes(self.validate(schema=schema), "DV-S08"),
                         ["TURTLE-MISSING"])
        self.assertEqual(self.validate(FR_BODY + "\n```turtle\ntext\n```\n",
                                       schema=schema).status, "conform")

    def test_project_framing(self) -> None:
        """DV-S06–09: Apply only the separate project document contract."""
        result = self.validate("Free text.\n", fields="", path="PROJECT_FRAMING.md")
        self.assertEqual(result.status, "conform")
        self.assertEqual([c.rule_id for c in result.checks],
                         ["DV-S02", "DV-S04", "DV-S08"])

    def test_project_turtle_forbidden(self) -> None:
        """DV-S06–09: Enforce the project contract prohibition."""
        result = self.validate("```turtle\ntext\n```\n", fields="",
                               path="PROJECT_FRAMING.md")
        self.assertEqual(self.codes(result, "DV-S08"), ["TURTLE-FORBIDDEN"])

    def test_verification_formats(self) -> None:
        """DV-S06–09: Admit list markers and explicit separator variants."""
        result = self.validate(FR_BODY.replace("- **V01** — condizione.",
            "1. V01: First.\n2. __V04__ – Second.\n3. V09 - Third."))
        self.assertEqual(result.status, "conform")

    def test_verification_nonconsecutive(self) -> None:
        """DV-S06–09: Do not require renumbering of existing conditions."""
        result = self.validate(FR_BODY.replace("V01", "V42"))
        self.assertEqual(result.status, "conform")

    def test_verification_duplicate(self) -> None:
        """DV-S06–09: Report every occurrence of a repeated label."""
        result = self.validate(FR_BODY + "- V01: Another.\n")
        check = self.check(result, "DV-S09")
        self.assertEqual(self.codes(result, "DV-S09"), ["VERIFICATION-DUPLICATE"])
        self.assertEqual(len(check.findings[0].evidence), 2)

    def test_verification_invalid_id(self) -> None:
        """DV-S06–09: Reject labels outside the declared pattern."""
        for identifier in ("V00", "V1", "v01"):
            with self.subTest(identifier=identifier):
                result = self.validate(FR_BODY.replace("V01", identifier))
                self.assertEqual(self.codes(result, "DV-S09"),
                                 ["VERIFICATION-FORMAT", "VERIFICATION-MIN"])

    def test_verification_missing_separator(self) -> None:
        """DV-S06–09: Reject ambiguous identifier/body boundaries."""
        result = self.validate(FR_BODY.replace(" — ", " "))
        self.assertEqual(self.codes(result, "DV-S09"),
                         ["VERIFICATION-FORMAT", "VERIFICATION-MIN"])

    def test_verification_empty_text(self) -> None:
        """DV-S06–09: Require nonempty initial condition text."""
        result = self.validate(FR_BODY.replace("condizione.", ""))
        self.assertEqual(self.codes(result, "DV-S09"),
                         ["VERIFICATION-TEXT", "VERIFICATION-MIN"])

    def test_verification_continuation(self) -> None:
        """DV-S06–09: Allow additional text after the initial condition."""
        result = self.validate(FR_BODY + "  Continua nella stessa voce.\n")
        self.assertEqual(result.status, "conform")

    def test_verification_not_plain_prose(self) -> None:
        """DV-S06–09: Count only actual Markdown list items."""
        result = self.validate(FR_BODY.replace("- **V01**", "**V01**"))
        self.assertEqual(self.codes(result, "DV-S09"), ["VERIFICATION-MIN"])

    def test_verification_nested_not_counted(self) -> None:
        """DV-S06–09: Do not mistake explanatory nested items for conditions."""
        result = self.validate(FR_BODY + "  - V01: Nested.\n\n> - V01: Quoted.\n")
        self.assertEqual(result.status, "conform")

    def test_missing_verification_section(self) -> None:
        """DV-S06–09: Do not issue a redundant minimum finding for absent H2."""
        result = self.validate(FR_BODY.split("## Verification")[0])
        self.assertEqual(self.codes(result, "DV-S07"), ["SECTION-MISSING"])
        self.assertEqual(self.check(result, "DV-S09").status, "not-evaluable")

    def test_duplicate_verification_section(self) -> None:
        """DV-S06–09: Do not choose arbitrarily among competing H2 sections."""
        result = self.validate(FR_BODY + "\n## Verification\n- V04: Other.\n")
        self.assertEqual(self.codes(result, "DV-S07"), ["SECTION-DUPLICATE"])
        self.assertEqual(self.check(result, "DV-S09").status, "not-evaluable")

    def test_changed_verification_minimum(self) -> None:
        """DV-S06–09: Read minimum cardinality from the current contract."""
        schema = self.modified("minItems: 1", "minItems: 2")
        self.assertEqual(self.codes(self.validate(schema=schema), "DV-S09"),
                         ["VERIFICATION-MIN"])

    def test_changed_verification_uniqueness(self) -> None:
        """DV-S06–09: Read uniqueness from the current contract."""
        schema = self.modified("uniqueIdentifiers: true",
                               "uniqueIdentifiers: false")
        self.assertEqual(self.validate(FR_BODY + "- V01: Another.\n",
                                       schema=schema).status, "conform")

    def test_changed_verification_pattern(self) -> None:
        """DV-S06–09: Read the identifier pattern from the guide."""
        schema = self.modified("identifierPattern: ^V(?!00)[0-9]{2}$",
                               "identifierPattern: ^T[0-9]{2}$")
        self.assertEqual(self.validate(FR_BODY.replace("V01", "T01"),
                                       schema=schema).status, "conform")

    def test_changed_verification_section(self) -> None:
        """DV-S06–09: Read the section reference from the guide."""
        block = next(b for b in self.schema.document.fenced_blocks
                     if b.info == "yaml ddta-document-schema"
                     and "category: FR\n" in b.content)
        edited = block.content.replace("- Verification", "- Checks").replace(
            "section: Verification", "section: Checks",
        )
        schema = load_schema_document(parse_text(
            self.schema.document.source.replace("\r\n", "\n").replace(
                block.content, edited, 1),
        ))
        self.assertEqual(self.validate(FR_BODY.replace("## Verification",
                                                      "## Checks"),
                                       schema=schema).status, "conform")

    def test_unclosed_root_does_not_invent_missing(self) -> None:
        """DV-S06–09: Suppress absence claims when content may be concealed."""
        result = self.validate("# Confronto OCR\n\n```markdown\n## Requirement\n")
        self.assertEqual(self.codes(result, "DV-S07"), [])
        self.assertFalse(self.check(result, "DV-S07").complete)

    def test_unclosed_root_inside_verification(self) -> None:
        """DV-S06–09: Treat the minimum as incomplete when the section is unfinished."""
        result = self.validate(FR_BODY.replace("- **V01** — condizione.",
                                               "```markdown\n- V01: hidden."))
        self.assertEqual(self.codes(result, "DV-S09"), [])
        self.assertFalse(self.check(result, "DV-S09").complete)

    def test_existing_violation_with_unclosed_root(self) -> None:
        """DV-S06–09: Keep confirmed findings alongside incompleteness."""
        result = self.validate(FR_BODY + "\n## Unknown\n```markdown\n")
        self.assertEqual(self.codes(result, "DV-S07"), ["SECTION-UNKNOWN"])
        self.assertFalse(result.complete)


if __name__ == "__main__":
    unittest.main()
