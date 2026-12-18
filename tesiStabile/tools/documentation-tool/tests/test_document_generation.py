"""Generate exact, declarative in-memory Markdown drafts (DG-08–15)."""
from __future__ import annotations

from dataclasses import FrozenInstanceError
import unittest
from unittest.mock import patch

from ddta_documentation import (
    DocumentDraft, DocumentGenerationError, DocumentSchemaError,
    DocumentSchemaSnapshot, StructureValidationResult, build_document_index,
    generate_document,
    generate_project_document, load_schema_document, load_schema_file,
    suggest_identifiers, validate_document_structure,
)
from ddta_markdown import parse_text

from test_index_queries import meta, source
from test_schema import GUIDE, INFO, fence


class DocumentGenerationTests(unittest.TestCase):
    """Use the actual guide and explicit changes to supported contracts."""

    @classmethod
    def setUpClass(cls) -> None:
        """Acquire the real normative guide for the entire test suite."""
        cls.schema = load_schema_file(GUIDE)
        cls.text = cls.schema.document.source.replace("\r\n", "\n")
        cls.mr = next(
            block.content
            for block in cls.schema.document.find_fenced_blocks(info=INFO)
            if "category: MR\n" in block.content
        )

    def changed(self, old: str, new: str) -> DocumentSchemaSnapshot:
        """Load a hypothetical source revision without changing real files."""
        self.assertIn(old, self.text)
        return load_schema_document(parse_text(
            self.text.replace(old, new, 1),
            source_id="document-generation:test",
        ))

    @staticmethod
    def metadata(
        identifier: str = "MR-001", **extra: object,
    ) -> dict[str, object]:
        """Supply authored metadata explicitly; no generator defaults."""
        return {"id": identifier, "title": "Funzione principale",
                "status": "underReview", **extra}

    def headings(self, draft: DocumentDraft) -> tuple[tuple[int, str], ...]:
        """Observe the generated source through its acquired snapshot."""
        return tuple((item.level, item.title)
                     for item in draft.record.document.headings)

    def structure(self, draft: DocumentDraft) -> StructureValidationResult:
        """Apply the independent validator to the generated snapshot."""
        index = build_document_index(draft.schema, (
            (draft.project_path, draft.record.document),
        ))
        return validate_document_structure(index, draft.project_path)

    def test_exact_mr(self) -> None:
        """DG-08/09/11: generate the current MR skeleton without fake prose."""
        draft = generate_document(
            self.schema, "MR", metadata=self.metadata(),
        )
        self.assertEqual(draft.markdown,
                         "```yaml ddta-document\nid: MR-001\n"
                         "title: Funzione principale\nstatus: underReview\n"
                         "```\n\n# Funzione principale\n\n## Intent\n\n"
                         "## Context\n\n## Scope\n")
        self.assertEqual(draft.project_path, "MR/MR-001.md")
        self.assertEqual(draft.category, "MR")
        self.assertEqual(draft.identifier, "MR-001")
        self.assertEqual(draft.metadata, self.metadata())
        self.assertIs(draft.schema, self.schema)
        self.assertIsNone(draft.record.document.source_id)
        self.assertEqual(self.structure(draft).status, "conform")

    def test_current_categories(self) -> None:
        """DG-09/11: all approved categories use their own declared order."""
        cases = (
            ("MR", "MR-001", None),
            ("DEC", "DEC-001-SEC", "MR-001"),
            ("FR", "FR-001", "DEC-001-SEC"),
            ("SR", "SR-001", "FR-001"),
        )
        for category, identifier, parent in cases:
            with self.subTest(category=category):
                values = self.metadata(identifier)
                if parent is not None:
                    values["parent"] = parent
                draft = generate_document(self.schema, category,
                                          metadata=values)
                contract = self.schema.categories[category]
                self.assertEqual(
                    self.headings(draft)[1:],
                    tuple((2, name) for name in contract.sections.required),
                )
                self.assertEqual(draft.record.declared_type, contract)
                expected = (("DDTA-DOC-VERIFICATION-MIN",)
                            if contract.verification else ())
                self.assertEqual(
                    tuple(item.code
                          for item in self.structure(draft).findings),
                    expected,
                )

    def test_verification_empty(self) -> None:
        """DG-11: an empty Verification is genuine unfinished author work."""
        draft = generate_document(
            self.schema, "FR", metadata=self.metadata(
                "FR-008", parent="DEC-001-FUN"),
        )
        self.assertIn("## Verification\n", draft.markdown)
        self.assertEqual(draft.record.verification_items, ())
        self.assertNotIn("V01", draft.markdown)
        self.assertEqual(
            [f.code for f in self.structure(draft).findings],
            ["DDTA-DOC-VERIFICATION-MIN"],
        )

    def test_metadata_explicit(self) -> None:
        """DG-08: never invent a title, status or identity."""
        for missing in ("id", "title", "status"):
            with self.subTest(missing=missing):
                values = self.metadata()
                del values[missing]
                with self.assertRaises(DocumentGenerationError) as caught:
                    generate_document(self.schema, "MR", metadata=values)
                self.assertEqual(caught.exception.field, missing)
                self.assertEqual(caught.exception.violations[0].code,
                                 "METADATA-FIELD-MISSING")

    def test_parent_required_and_forbidden(self) -> None:
        """DG-08: effective parent membership comes from the contract."""
        for category, values, code in (
            ("DEC", self.metadata("DEC-001-FUN"), "METADATA-FIELD-MISSING"),
            ("MR", self.metadata(parent="FR-001"), "METADATA-FORBIDDEN"),
        ):
            with self.subTest(category=category):
                with self.assertRaises(DocumentGenerationError) as caught:
                    generate_document(self.schema, category, metadata=values)
                self.assertEqual(caught.exception.field, "parent")
                self.assertEqual(caught.exception.violations[0].code, code)

    def test_undefined_metadata(self) -> None:
        """DG-08: unknown fields are not added to the draft."""
        with self.assertRaises(DocumentGenerationError) as caught:
            generate_document(self.schema, "MR",
                              metadata=self.metadata(nature="common"))
        self.assertEqual(caught.exception.violations[0].code,
                         "METADATA-UNKNOWN")

    def test_invalid_metadata_container(self) -> None:
        """DG-08: reject nonmapping requests or nonstring keys."""
        for values in (["id", "MR-001"], {True: "MR-001"}):
            with self.subTest(values=values):
                with self.assertRaises(DocumentGenerationError) as caught:
                    generate_document(self.schema, "MR", metadata=values)
                self.assertEqual(caught.exception.code, "METADATA")

    def test_metadata_type_domain_and_reference(self) -> None:
        """DG-08: reject wrong types, illegal status and reference format."""
        for values, expected in (
            (self.metadata(title=True), "METADATA-TYPE"),
            (self.metadata(status="proposed"), "METADATA-VALUE"),
            (self.metadata(dependsOn="FR-001"), "METADATA-TYPE"),
            (self.metadata(dependsOn=["FR-001", 7]), "METADATA-TYPE"),
            (self.metadata(dependsOn=["FR-001", "bad"]), "REFERENCE-FORMAT"),
            (self.metadata(dependsOn=["FR-001", "FR-001"]),
             "REFERENCE-DUPLICATE"),
        ):
            with self.subTest(expected=expected):
                with self.assertRaises(DocumentGenerationError) as caught:
                    generate_document(self.schema, "MR", metadata=values)
                self.assertEqual(caught.exception.violations[0].code, expected)

    def test_same_metadata_findings(self) -> None:
        """DG-08: generator and Structure Validator share one rule set."""
        values = self.metadata(status="proposed", dependsOn=["bad", "bad"],
                               parent="MR-999", other="value")
        with self.assertRaises(DocumentGenerationError) as caught:
            generate_document(self.schema, "MR", metadata=values)
        index = build_document_index(self.schema, (source(
            "MR/MR-001.md",
            meta("id: MR-001\ntitle: Funzione principale\n"
                 "status: proposed\ndependsOn: [bad, bad]\n"
                 "parent: MR-999\nother: value\n")
            + "# Funzione principale\n\n## Intent\n\n"
              "## Context\n\n## Scope\n",
        ),))
        findings = validate_document_structure(index, "MR/MR-001.md").findings
        self.assertEqual(
            tuple(("DDTA-DOC-" + v.code, v.field, v.message)
                  for v in caught.exception.violations),
            tuple((v.code, v.field, v.message)
                  for v in findings if v.rule_id == "DV-S03"),
        )

    def test_reference_list_roundtrip(self) -> None:
        """DG-08/14: explicit choices round-trip in original list order."""
        values = self.metadata(dependsOn=["SR-001", "FR-002"])
        draft = generate_document(self.schema, "MR", metadata=values)
        self.assertEqual(draft.metadata["dependsOn"], ("SR-001", "FR-002"))
        values["dependsOn"].append("MR-004")
        self.assertEqual(draft.metadata["dependsOn"], ("SR-001", "FR-002"))

    def test_empty_reference_list_preserved(self) -> None:
        """DG-08: explicit empty values are not silently omitted."""
        draft = generate_document(self.schema, "MR",
                                  metadata=self.metadata(dependsOn=[]))
        self.assertEqual(draft.metadata["dependsOn"], ())
        self.assertIn("dependsOn: []", draft.markdown)

    def test_new_required_metadata(self) -> None:
        """DG-08: new supported fields propagate without category code."""
        schema = self.changed("additionalMetadata: false\n",
                              "  owner:\n    type: string\n"
                              "    required: true\n"
                              "additionalMetadata: false\n")
        with self.assertRaises(DocumentGenerationError) as caught:
            generate_document(schema, "MR", metadata=self.metadata())
        self.assertEqual(caught.exception.field, "owner")
        draft = generate_document(schema, "MR",
                                  metadata=self.metadata(owner="Team A"))
        self.assertEqual(draft.metadata["owner"], "Team A")
        self.assertEqual(self.structure(draft).status, "conform")

    def test_changed_status_domain(self) -> None:
        """DG-08: declared status values, not hardcoded choices, prevail."""
        schema = self.changed("    - underReview\n", "    - proposed\n")
        with self.assertRaises(DocumentGenerationError):
            generate_document(schema, "MR", metadata=self.metadata())
        draft = generate_document(
            schema, "MR", metadata=self.metadata(status="proposed"),
        )
        self.assertEqual(draft.metadata["status"], "proposed")

    def test_changed_parent_option(self) -> None:
        """DG-08: optional parent may be omitted when the guide permits it."""
        old = ("    allowed: true\n    required: true\n"
               "    categories:\n    - MR")
        schema = self.changed(old, old.replace("required: true",
                                                "required: false"))
        draft = generate_document(
            schema, "DEC", metadata=self.metadata("DEC-001-FUN"),
        )
        self.assertNotIn("parent", draft.metadata)

    def test_relationship_judgment_stays_separate(self) -> None:
        """DG-08/15: metadata checks do not prove relation compatibility."""
        draft = generate_document(
            self.schema, "FR", metadata=self.metadata(
                "FR-001", parent="MR-999", dependsOn=["FR-001"]),
        )
        self.assertEqual(draft.metadata["parent"], "MR-999")
        self.assertEqual(draft.metadata["dependsOn"], ("FR-001",))

    def test_wrong_category(self) -> None:
        """DG-09: filename and category are not inferred from a bad request."""
        for identifier in ("FR-001", "MR-000", "unknown"):
            with self.subTest(identifier=identifier):
                with self.assertRaises(DocumentGenerationError) as caught:
                    generate_document(self.schema, "MR",
                                      metadata=self.metadata(identifier))
                self.assertEqual(caught.exception.code, "IDENTITY")

    def test_unknown_category(self) -> None:
        """DG-09: reject a missing category rather than pick a default."""
        with self.assertRaises(KeyError):
            generate_document(self.schema, "Unknown",
                              metadata=self.metadata())

    def test_direct_manual_id_outside_generation_domain(self) -> None:
        """DG-09: generation range does not replace the identity pattern."""
        schema = self.changed("    last: 999\n", "    last: 5\n")
        draft = generate_document(schema, "MR",
                                  metadata=self.metadata("MR-006"))
        self.assertEqual(draft.identifier, "MR-006")

    def test_manual_only_category(self) -> None:
        """DG-09: fixed explicit metadata needs no generation declaration."""
        rule = ("  generation:\n    template: 'MR-{number}'\n"
                "    first: 1\n    last: 999\n    width: 3\n")
        schema = self.changed(rule, "")
        draft = generate_document(schema, "MR", metadata=self.metadata())
        self.assertEqual(draft.identifier, "MR-001")

    def test_assisted_id_explicit_choice(self) -> None:
        """DG-09/15: a chosen suggestion is used without allocation."""
        index = build_document_index(self.schema, (source(
            "DEC/DEC-003-FUN.md", meta("id: DEC-003-FUN\n"),
        ),))
        suggested = suggest_identifiers(index, "DEC", scope="complete",
                                        variant="SEC")
        choice = suggested.proposals[0]
        draft = generate_document(
            index.schema, "DEC", metadata=self.metadata(
                choice.identifier, parent="MR-001"),
        )
        self.assertEqual(draft.project_path, choice.project_path)
        self.assertFalse(index.find_identifier_occurrences(choice.identifier))

    def test_path_escape_and_reserved_manual_id(self) -> None:
        """DG-09: an admitted regex ID must still yield a portable filename."""
        schema = self.changed("^MR-(?!000)[0-9]{3}$", "^X.*$")
        for identifier in ("X/../file", "X\\file", "X:stream", "X" * 256):
            with self.subTest(identifier=identifier):
                with self.assertRaises(DocumentGenerationError) as caught:
                    generate_document(schema, "MR",
                                      metadata=self.metadata(identifier))
                self.assertEqual(caught.exception.code, "PATH")
        reserved = self.changed("^MR-(?!000)[0-9]{3}$", "^COM1$")
        with self.assertRaises(DocumentGenerationError) as caught:
            generate_document(reserved, "MR", metadata=self.metadata("COM1"))
        self.assertEqual(caught.exception.code, "PATH")

    def test_unicode_filename_byte_bound(self) -> None:
        """DG-09: portable component bound includes UTF-8 bytes."""
        schema = self.changed("^MR-(?!000)[0-9]{3}$", "^X.*$")
        with self.assertRaises(DocumentGenerationError) as caught:
            generate_document(schema, "MR",
                              metadata=self.metadata("X" + "é" * 130))
        self.assertEqual(caught.exception.code, "PATH")

    def test_long_normative_directory(self) -> None:
        """DG-09: impossible literal directories fail acquisition."""
        with self.assertRaises(DocumentSchemaError) as caught:
            self.changed("  directory: MR", "  directory: " + "X" * 256)
        self.assertEqual(caught.exception.field, "identity.directory")

    def test_special_name_conflict_manual(self) -> None:
        """DG-09: manual ID must not impersonate the special document."""
        schema = self.changed("filename: PROJECT_FRAMING.md",
                              "filename: mr-001.md")
        with self.assertRaises(DocumentGenerationError) as caught:
            generate_document(schema, "MR", metadata=self.metadata())
        self.assertEqual(caught.exception.code, "PATH")

    def test_normative_key_failure(self) -> None:
        """DG-09: generation does not repair a broken sequence key contract."""
        schema = self.changed("^(DEC-[0-9]{3})-(?:FUN|SEC)$", "^(OTHER)$")
        with self.assertRaises(DocumentSchemaError):
            generate_document(schema, "DEC", metadata=self.metadata(
                "DEC-001-FUN", parent="MR-001"),
            )

    def test_optional_sections_in_declared_order(self) -> None:
        """DG-11: selection order cannot override the normative order."""
        draft = generate_document(
            self.schema, "MR", metadata=self.metadata(),
            optional_sections=["Constraints", "Stakeholders"],
        )
        self.assertEqual(self.headings(draft)[-2:],
                         ((2, "Stakeholders"), (2, "Constraints")))
        self.assertNotIn("## Assumptions", draft.markdown)

    def test_bad_optional_selection(self) -> None:
        """DG-11: reject unknown, required, duplicate or untyped selections."""
        for choices in (["Intent"], ["Unknown"], ["Constraints"] * 2,
                        "Constraints", {"Constraints"}, [123]):
            with self.subTest(choices=choices):
                with self.assertRaises(DocumentGenerationError) as caught:
                    generate_document(
                        self.schema, "MR", metadata=self.metadata(),
                        optional_sections=choices,
                    )
                self.assertEqual(caught.exception.field, "optional_sections")

    def test_additional_sections_forbidden(self) -> None:
        """DG-11: ordinary free H2 sections require a declared permission."""
        with self.assertRaises(DocumentGenerationError) as caught:
            generate_document(
                self.schema, "MR", metadata=self.metadata(),
                additional_sections=["Notes"],
            )
        self.assertEqual(caught.exception.field, "additional_sections")

    def test_additional_sections_allowed_and_ordered(self) -> None:
        """DG-11: explicit free sections preserve caller order."""
        schema = self.changed("  additionalSections: false\n",
                              "  additionalSections: true\n")
        draft = generate_document(
            schema, "MR", metadata=self.metadata(),
            optional_sections=["Constraints"],
            additional_sections=["Notes B", "Notes A"],
        )
        self.assertEqual(self.headings(draft)[-3:], (
            (2, "Constraints"), (2, "Notes B"), (2, "Notes A"),
        ))
        for choices in (["Intent"], ["Constraints"], ["Notes", "Notes"]):
            with self.subTest(choices=choices):
                with self.assertRaises(DocumentGenerationError):
                    generate_document(schema, "MR", metadata=self.metadata(),
                                      additional_sections=choices)

    def test_changed_required_sections(self) -> None:
        """DG-11: category section changes are reflected automatically."""
        schema = self.changed("  - Intent\n  - Context\n  - Scope\n",
                              "  - Purpose\n  - Scope\n  - Context\n")
        draft = generate_document(schema, "MR", metadata=self.metadata())
        self.assertEqual(self.headings(draft)[1:],
                         ((2, "Purpose"), (2, "Scope"), (2, "Context")))
        self.assertEqual(self.structure(draft).status, "conform")

    def test_changed_verification_section(self) -> None:
        """DG-11: a renamed verification section needs no generator change."""
        text = self.text.replace("  - Verification\n", "  - Evidence\n", 1)
        text = text.replace("  section: Verification\n",
                            "  section: Evidence\n", 1)
        schema = load_schema_document(parse_text(text))
        draft = generate_document(
            schema, "FR", metadata=self.metadata(
                "FR-001", parent="DEC-001-FUN"),
        )
        self.assertIn("## Evidence\n", draft.markdown)
        self.assertNotIn("## Verification", draft.markdown)
        self.assertEqual(draft.record.verification_items, ())
        self.assertEqual(
            [f.code for f in self.structure(draft).findings],
            ["DDTA-DOC-VERIFICATION-MIN"],
        )

    def test_title_exact_markdown(self) -> None:
        """DG-10/14: preserve authored heading content, not rendered HTML."""
        for title in ("Caffè e 日本語", "C#", "Final #", "#",
                      "Titolo **importante**", "A: B", "true", "2026-01-01",
                      "A `literal` and \\#"):
            with self.subTest(title=title):
                draft = generate_document(self.schema, "MR",
                                          metadata=self.metadata(title=title))
                self.assertEqual(self.headings(draft)[0], (1, title))
                self.assertEqual(draft.metadata["title"], title)
                self.assertEqual(self.structure(draft).status, "conform")

    def test_invalid_heading(self) -> None:
        """DG-10: reject unrepresentable headings instead of trimming."""
        for title in (" leading", "trailing ", "A\n## Inserted",
                      "A\rB", "A\x00B", "A\u2028B"):
            with self.subTest(title=title):
                with self.assertRaises(DocumentGenerationError) as caught:
                    generate_document(self.schema, "MR",
                                      metadata=self.metadata(title=title))
                self.assertEqual(caught.exception.field, "title")

    def test_normative_heading_control(self) -> None:
        """DG-11: a declared name not representable as H2 is normative."""
        schema = self.changed("  - Intent\n", '  - "Intent\\u2028Scope"\n')
        with self.assertRaises(DocumentSchemaError) as caught:
            generate_document(schema, "MR", metadata=self.metadata())
        self.assertEqual(caught.exception.field, "sections")
        self.assertEqual(caught.exception.origin.source_id,
                         "document-generation:test")

    def test_turtle_optional(self) -> None:
        """DG-12: optional Turtle requires explicit selection."""
        default = generate_document(
            self.schema, "MR", metadata=self.metadata(),
        )
        self.assertEqual(default.record.turtle_blocks, ())
        chosen = generate_document(self.schema, "MR", metadata=self.metadata(),
                                   include_turtle=True)
        block = chosen.record.turtle_blocks[0]
        self.assertTrue(block.closed and block.top_level)
        self.assertEqual(block.info, "turtle")
        self.assertEqual(block.content, "")
        self.assertLess(block.span.start,
                        chosen.record.document.headings[1].span.start)
        self.assertEqual(self.structure(chosen).status, "conform")

    def test_turtle_required(self) -> None:
        """DG-12: required Turtle is always structurally present."""
        schema = self.changed("  allowed: true\n  required: false\n```",
                              "  allowed: true\n  required: true\n```")
        draft = generate_document(schema, "MR", metadata=self.metadata())
        self.assertEqual(len(draft.record.turtle_blocks), 1)
        self.assertEqual(self.structure(draft).status, "conform")
        with self.assertRaises(DocumentGenerationError):
            generate_document(schema, "MR", metadata=self.metadata(),
                              include_turtle=False)

    def test_turtle_forbidden(self) -> None:
        """DG-12: do not generate Turtle against the declared policy."""
        schema = self.changed("  allowed: true\n  required: false\n```",
                              "  allowed: false\n```")
        draft = generate_document(schema, "MR", metadata=self.metadata())
        self.assertFalse(draft.record.turtle_blocks)
        with self.assertRaises(DocumentGenerationError) as caught:
            generate_document(schema, "MR", metadata=self.metadata(),
                              include_turtle=True)
        self.assertEqual(caught.exception.code, "TURTLE")

    def test_invalid_turtle_flag(self) -> None:
        """DG-12: strings and integers are not explicit boolean decisions."""
        for value in ("true", 1, 0):
            with self.subTest(value=value):
                with self.assertRaises(DocumentGenerationError):
                    generate_document(self.schema, "MR",
                                      metadata=self.metadata(),
                                      include_turtle=value)

    def test_project_framing_distinct(self) -> None:
        """DG-13: special document has no ordinary category or metadata."""
        draft = generate_project_document(
            self.schema, title="Project framing",
            sections=["Context", "Scope"],
        )
        self.assertEqual(draft.project_path, "PROJECT_FRAMING.md")
        self.assertEqual(draft.markdown,
                         "# Project framing\n\n## Context\n\n## Scope\n")
        self.assertIsNone(draft.category)
        self.assertIsNone(draft.metadata)
        self.assertIsNone(draft.identifier)
        self.assertEqual(draft.record.turtle_blocks, ())
        self.assertTrue(draft.record.project_document_name)
        self.assertEqual(self.structure(draft).status, "conform")

    def test_changed_project_filename(self) -> None:
        """DG-13: use the actual special contract, not the historic name."""
        schema = self.changed("filename: PROJECT_FRAMING.md",
                              "filename: PROJECT_CONTEXT.md")
        draft = generate_project_document(schema, title="New project")
        self.assertEqual(draft.project_path, "PROJECT_CONTEXT.md")

    def test_project_duplicate_or_bad_sections(self) -> None:
        """DG-13: free headings remain explicit and representable."""
        for names in (["A", "A"], ["A\n## B"], [" "], "A"):
            with self.subTest(names=names):
                with self.assertRaises(DocumentGenerationError):
                    generate_project_document(
                        self.schema, title="Project", sections=names,
                    )

    def test_arbitrary_yaml_scalar_roundtrip(self) -> None:
        """DG-14: protect delimiter and quoting without inventing escaping."""
        schema = self.changed("additionalMetadata: false\n",
                              "  note:\n    type: string\n"
                              "    required: false\n"
                              "additionalMetadata: false\n")
        value = "true: # comment\n```````\nother: 'yes'\n日本語"
        draft = generate_document(
            schema, "MR", metadata=self.metadata(note=value),
        )
        self.assertEqual(draft.metadata["note"], value)
        self.assertEqual(len(draft.record.metadata_blocks), 1)
        self.assertEqual(len(draft.record.document.fenced_blocks), 1)
        self.assertEqual(self.structure(draft).status, "conform")

    def test_new_category_layout(self) -> None:
        """DG-09/11: a new supported category needs no generator template."""
        extra = self.mr.replace("category: MR", "category: XX")
        extra = extra.replace("^MR-", "^XX-").replace("MR-{number}",
                                                       "XX-{number}")
        extra = extra.replace("directory: MR", "directory: new-documents")
        extra = extra.replace("  - Intent\n", "  - Objective\n")
        schema = load_schema_document(parse_text(
            self.text + "\n" + fence(extra),
        ))
        draft = generate_document(schema, "XX",
                                  metadata=self.metadata("XX-001"))
        self.assertEqual(draft.project_path, "new-documents/XX-001.md")
        self.assertIn("## Objective\n", draft.markdown)
        self.assertEqual(self.structure(draft).status, "conform")

    def test_deterministic_metadata_order(self) -> None:
        """DG-14: request mapping order does not change generated source."""
        values = self.metadata(status="approved")
        reverse = dict(reversed(list(values.items())))
        first = generate_document(self.schema, "MR", metadata=values)
        second = generate_document(self.schema, "MR", metadata=reverse)
        self.assertEqual(first.markdown, second.markdown)
        self.assertEqual(tuple(first.metadata), ("id", "title", "status"))

    def test_immutable_result(self) -> None:
        """DG-15: generated evidence is immutable and independent of caller."""
        values = self.metadata()
        draft = generate_document(self.schema, "MR", metadata=values)
        values["id"] = "MR-999"
        self.assertEqual(draft.identifier, "MR-001")
        with self.assertRaises(FrozenInstanceError):
            draft.record = None
        with self.assertRaises(TypeError):
            draft.metadata["title"] = "changed"

    def test_no_io_or_validation_dependency(self) -> None:
        """DG-15: construction reads no files and invokes no validators."""
        with patch("pathlib.Path.open", side_effect=AssertionError("file")), \
             patch("ddta_documentation.structure.validate_document_structure",
                   side_effect=AssertionError("validation")):
            draft = generate_document(self.schema, "MR",
                                      metadata=self.metadata())
        self.assertEqual(draft.project_path, "MR/MR-001.md")

    def test_only_one_markdown_acquisition(self) -> None:
        """DG-14/15: newly rendered source is acquired once."""
        with patch("ddta_documentation.generation.parse_text",
                   wraps=parse_text) as parse:
            draft = generate_document(self.schema, "MR",
                                      metadata=self.metadata())
        self.assertEqual(parse.call_count, 1)
        self.assertEqual(parse.call_args.args[0], draft.markdown)
