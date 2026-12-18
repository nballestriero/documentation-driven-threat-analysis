"""Assisted identifier suggestions from indexed evidence (DG-01–07)."""
from __future__ import annotations

from dataclasses import FrozenInstanceError
import unittest
from unittest.mock import patch

from ddta_documentation import (
    DocumentIndex, DocumentSchemaError, DocumentSchemaSnapshot,
    DocumentSourceFailure, build_document_index, load_schema_document,
    load_schema_file, suggest_identifiers,
)
from ddta_markdown import parse_text

from test_index_queries import meta, source
from test_schema import GUIDE, INFO, fence


class IdentifierSuggestionTests(unittest.TestCase):
    """Use actual normative records and captured document revisions."""

    @classmethod
    def setUpClass(cls) -> None:
        """Acquire the real contract once, including its finite domains."""
        cls.schema = load_schema_file(GUIDE)
        cls.text = cls.schema.document.source.replace("\r\n", "\n")
        cls.mr = next(
            block.content
            for block in cls.schema.document.find_fenced_blocks(info=INFO)
            if "category: MR\n" in block.content
        )

    def changed(self, old: str, new: str) -> DocumentSchemaSnapshot:
        """Acquire a modified contract without touching the actual guide."""
        self.assertIn(old, self.text)
        return load_schema_document(parse_text(
            self.text.replace(old, new, 1),
            source_id="suggestions:test",
        ))

    def build(
        self, *pairs: tuple[str, str],
        schema: DocumentSchemaSnapshot | None = None,
        failures: tuple[DocumentSourceFailure, ...] = (),
    ) -> DocumentIndex:
        """Index precisely the supplied in-memory sources and failures."""
        return build_document_index(
            schema or self.schema,
            (source(path, text) for path, text in pairs),
            source_failures=failures,
        )

    def test_empty_project(self) -> None:
        """DG-01/03: the first declared ordinal is available as a proposal."""
        index = self.build()
        result = suggest_identifiers(index, "MR", scope="complete")
        self.assertEqual(result.status, "suggested")
        self.assertIs(result.index, index)
        self.assertEqual(result.group.number, 1)
        self.assertEqual(result.proposals[0].identifier, "MR-001")
        self.assertEqual(result.proposals[0].project_path, "MR/MR-001.md")
        self.assertIsNone(result.highest_observed)

    def test_no_gap_reuse(self) -> None:
        """DG-03: advance beyond the maximum, not the smallest free slot."""
        index = self.build(
            ("MR/MR-002.md", meta("id: MR-002\n")),
            ("MR/MR-009.md", meta("id: MR-009\n")),
        )
        result = suggest_identifiers(index, "MR", scope="complete")
        self.assertEqual(result.highest_observed, 9)
        self.assertEqual(result.proposals[0].identifier, "MR-010")

    def test_category_isolation(self) -> None:
        """DG-03: other category progressions remain independent."""
        index = self.build(("FR/FR-999.md", meta("id: FR-999\n")))
        result = suggest_identifiers(index, "SR", scope="complete")
        self.assertEqual(result.proposals[0].identifier, "SR-001")
        self.assertEqual(result.occupancy, ())

    def test_dec_variants_share_progression(self) -> None:
        """DG-03/04: all declared variants advance the same ordinal."""
        index = self.build(
            ("DEC/DEC-003-FUN.md", meta("id: DEC-003-FUN\n")),
            ("DEC/DEC-007-SEC.md", meta("id: DEC-007-SEC\n")),
        )
        result = suggest_identifiers(index, "DEC", scope="complete")
        self.assertEqual(result.group.sequence_key, "DEC-008")
        self.assertEqual(
            tuple(item.identifier for item in result.proposals),
            ("DEC-008-FUN", "DEC-008-SEC"),
        )

    def test_variant_selection(self) -> None:
        """DG-04: constrain alternatives, not progression evidence."""
        index = self.build(("DEC/DEC-003-SEC.md", meta("id: DEC-003-SEC\n")))
        result = suggest_identifiers(index, "DEC", scope="complete",
                                     variant="FUN")
        self.assertEqual(result.proposals[0].identifier, "DEC-004-FUN")
        self.assertEqual(result.proposals[0].variant, "FUN")
        self.assertEqual(len(result.proposals), 1)
        self.assertEqual(len(result.group.identifiers), 2)

    def test_variant_unknown(self) -> None:
        """DG-04: unsupported variants are never silently defaulted."""
        for category, variant in (("DEC", "OTHER"), ("DEC", "fun"),
                                  ("MR", "FUN"), ("DEC", "")):
            with self.subTest(category=category, variant=variant):
                with self.assertRaises(ValueError):
                    suggest_identifiers(self.build(), category,
                                        scope="complete", variant=variant)

    def test_unknown_category(self) -> None:
        """DG-01: an undeclared ordinary category is an API input error."""
        with self.assertRaises(KeyError):
            suggest_identifiers(self.build(), "Unknown", scope="complete")

    def test_explicit_scope_required(self) -> None:
        """DG-05: do not infer coverage from the number of records."""
        with self.assertRaises(TypeError):
            suggest_identifiers(self.build(), "MR")
        with self.assertRaises(ValueError):
            suggest_identifiers(self.build(), "MR", scope="all")

    def test_partial_scope(self) -> None:
        """DG-05: observed maximum is not a claim about a larger project."""
        index = self.build(("MR/MR-003.md", meta("id: MR-003\n")))
        result = suggest_identifiers(index, "MR", scope="partial")
        self.assertEqual(result.status, "incomplete")
        self.assertEqual(result.highest_observed, 3)
        self.assertIsNone(result.group)
        self.assertEqual(result.proposals, ())

    def test_unreadable_source(self) -> None:
        """DG-05: acquisition failure blocks availability for any category."""
        failure = DocumentSourceFailure("FR/broken.md", "io", "offline")
        index = self.build(failures=(failure,))
        result = suggest_identifiers(index, "MR", scope="complete")
        self.assertEqual(result.status, "incomplete")
        self.assertEqual(result.index.source_failures, (failure,))
        self.assertFalse(result.proposals)

    def test_unreadable_metadata(self) -> None:
        """DG-05: an opaque metadata fence can hide an identity."""
        index = self.build(("FR/draft.md", meta("id: [broken\n")))
        result = suggest_identifiers(index, "MR", scope="complete")
        self.assertEqual(result.status, "incomplete")
        self.assertEqual(result.unreadable_metadata, index.documents)
        self.assertFalse(result.proposals)

    def test_unclosed_metadata(self) -> None:
        """DG-05: incomplete editing cannot establish full availability."""
        index = self.build(("other.md", "~~~yaml ddta-document\nid: MR-008"))
        result = suggest_identifiers(index, "MR", scope="complete")
        self.assertEqual(result.status, "incomplete")
        self.assertFalse(result.proposals)

    def test_unreadable_peer_with_known_id(self) -> None:
        """DG-02/05: preserve known evidence despite blocked suggestion."""
        index = self.build(("draft.md", meta("id: MR-012\n") +
                            meta("id: [invalid\n")))
        result = suggest_identifiers(index, "MR", scope="complete")
        self.assertEqual(result.status, "incomplete")
        self.assertEqual(result.highest_observed, 12)
        self.assertFalse(result.proposals)

    def test_competing_readable_metadata(self) -> None:
        """DG-02: non-effective competing ID occurrences still count."""
        index = self.build(("draft.md", meta("id: MR-003\n") +
                            meta("id: MR-011\n")))
        result = suggest_identifiers(index, "MR", scope="complete")
        self.assertEqual(result.proposals[0].identifier, "MR-012")
        for item in result.occupancy:
            self.assertFalse(item.occurrence.effective)
            self.assertIs(item.occurrence.record, index.documents[0])

    def test_duplicate_occurrences(self) -> None:
        """DG-02: retain every source without turning this into validation."""
        index = self.build(("one.md", meta("id: MR-005\n")),
                           ("two.md", meta("id: MR-005\n")))
        result = suggest_identifiers(index, "MR", scope="complete")
        self.assertEqual(result.proposals[0].identifier, "MR-006")
        self.assertEqual(len(result.occupancy), 2)
        self.assertIs(result.occupancy[0].occurrence,
                      index.find_identifier_occurrences("MR-005")[0])

    def test_misplaced_filename(self) -> None:
        """DG-02: file name evidence is distinct from written identity."""
        index = self.build(("FR/MR-014.md", meta("id: FR-003\n")))
        result = suggest_identifiers(index, "MR", scope="complete")
        self.assertEqual(result.proposals[0].identifier, "MR-015")
        self.assertEqual(result.occupancy[0].kind, "filename")
        self.assertIsNone(result.occupancy[0].occurrence)

    def test_filename_and_written_disagree(self) -> None:
        """DG-02: neither independent source of occupancy is discarded."""
        index = self.build(("MR/MR-003.md", meta("id: MR-009\n")))
        result = suggest_identifiers(index, "MR", scope="complete")
        self.assertEqual({item.number for item in result.occupancy}, {3, 9})
        self.assertEqual(result.proposals[0].identifier, "MR-010")

    def test_filename_without_metadata(self) -> None:
        """DG-02: an already named empty document occupies its name."""
        index = self.build(("MR/MR-023.md", ""))
        result = suggest_identifiers(index, "MR", scope="complete")
        self.assertEqual(result.proposals[0].identifier, "MR-024")

    def test_filename_case_alias(self) -> None:
        """DG-02: excluded case-aliased filenames are not overlooked."""
        index = self.build(("notes/mr-003.MD", "# Draft"))
        self.assertEqual(index.excluded_paths, ("notes/mr-003.MD",))
        result = suggest_identifiers(index, "MR", scope="complete")
        self.assertEqual(result.proposals[0].identifier, "MR-004")
        self.assertTrue(result.occupancy[0].case_alias)
        self.assertEqual(result.occupancy[0].identifier, "mr-003")

    def test_metadata_case_alias(self) -> None:
        """DG-02: avoid generating a portable alias of a written string."""
        index = self.build(("draft.md", meta("id: mr-006\n")))
        result = suggest_identifiers(index, "MR", scope="complete")
        self.assertEqual(result.proposals[0].identifier, "MR-007")
        self.assertTrue(result.occupancy[0].case_alias)
        self.assertIsNone(result.occupancy[0].occurrence.document_type)

    def test_alias_with_different_valid_key(self) -> None:
        """DG-02: preserve both normative and alias occupancy if they differ."""
        text = self.text.replace(
            "^MR-(?!000)[0-9]{3}$", "^[Xx][0-9]{2}-[0-9]{2}$", 1,
        )
        text = text.replace(
            "  directory: MR\n",
            "  directory: MR\n"
            "  sequenceKeyPattern: ^(?:X|x[0-9]{2}-)([0-9]{2})(?:-[0-9]{2})?$\n",
            1,
        )
        text = text.replace("MR-{number}", "X{number}-01", 1)
        text = text.replace("    last: 999", "    last: 3", 1)
        text = text.replace("    width: 3", "    width: 2", 1)
        schema = load_schema_document(parse_text(text))
        index = self.build(("MR/x02-01.md", meta("id: x02-01\n")),
                           schema=schema)
        result = suggest_identifiers(index, "MR", scope="complete")
        self.assertEqual(result.proposals[0].identifier, "X03-01")
        self.assertEqual(
            {(item.kind, item.number, item.case_alias)
             for item in result.occupancy},
            {("metadata", 1, False), ("metadata", 2, True),
             ("filename", 1, False), ("filename", 2, True)},
        )

    def test_invalid_nonalias(self) -> None:
        """DG-02: no ordinal derived by repairing an invalid written ID."""
        index = self.build(("MR/draft.md", meta("id: MR-99\n")))
        result = suggest_identifiers(index, "MR", scope="complete")
        self.assertEqual(result.occupancy, ())
        self.assertEqual(result.proposals[0].identifier, "MR-001")

    def test_framing_illegal_identity(self) -> None:
        """DG-02: even an illegally declared ID is observed and retained."""
        index = self.build(("PROJECT_FRAMING.md", meta("id: MR-004\n")))
        result = suggest_identifiers(index, "MR", scope="complete")
        self.assertEqual(result.proposals[0].identifier, "MR-005")
        self.assertTrue(
            result.occupancy[0].occurrence.record.project_document_name,
        )

    def test_nonstring_identity(self) -> None:
        """DG-02: a readable nonstring ID is not a string reservation."""
        index = self.build(("draft.md", meta("id: 42\n")))
        result = suggest_identifiers(index, "MR", scope="complete")
        self.assertEqual(result.proposals[0].identifier, "MR-001")

    def test_outside_domain_written(self) -> None:
        """DG-06: do not guess an ordinal from an unrepresented valid key."""
        schema = self.changed("    last: 999\n", "    last: 5\n")
        index = self.build(("draft.md", meta("id: MR-008\n")), schema=schema)
        result = suggest_identifiers(index, "MR", scope="complete")
        self.assertEqual(result.status, "outside-domain")
        self.assertEqual(result.outside_domain[0].sequence_key, "MR-008")
        self.assertFalse(result.proposals)

    def test_outside_domain_filename(self) -> None:
        """DG-06: an unrepresented valid filename also blocks guessing."""
        schema = self.changed("    last: 999\n", "    last: 5\n")
        index = self.build(("MR/MR-008.md", ""), schema=schema)
        result = suggest_identifiers(index, "MR", scope="complete")
        self.assertEqual(result.status, "outside-domain")
        self.assertEqual(result.outside_domain[0].kind, "filename")

    def test_outside_variant_with_known_key(self) -> None:
        """DG-06: the sequence key determines use, not variant membership."""
        schema = self.changed("    variants: [FUN, SEC]\n",
                              "    variants: [FUN]\n")
        index = self.build(("DEC/DEC-004-SEC.md", meta("id: DEC-004-SEC\n")),
                           schema=schema)
        result = suggest_identifiers(index, "DEC", scope="complete")
        self.assertEqual(result.proposals[0].identifier, "DEC-005-FUN")
        self.assertFalse(result.outside_domain)

    def test_exhaustion(self) -> None:
        """DG-06: no wrap, width expansion or gap reuse at the last ordinal."""
        index = self.build(("MR/MR-999.md", meta("id: MR-999\n")))
        result = suggest_identifiers(index, "MR", scope="complete")
        self.assertEqual(result.status, "exhausted")
        self.assertEqual(result.highest_observed, 999)
        self.assertFalse(result.proposals)

    def test_exhaustion_other_variant(self) -> None:
        """DG-03/06: exhaustion includes all alternatives of the last group."""
        index = self.build(("DEC/DEC-999-SEC.md", ""))
        result = suggest_identifiers(index, "DEC", scope="complete",
                                     variant="FUN")
        self.assertEqual(result.status, "exhausted")
        self.assertFalse(result.proposals)

    def test_nonzero_first(self) -> None:
        """DG-03: first ordinal need not be one."""
        schema = self.changed("    first: 1\n", "    first: 10\n")
        result = suggest_identifiers(self.build(schema=schema), "MR",
                                     scope="complete")
        self.assertEqual(result.proposals[0].identifier, "MR-010")

    def test_incomplete_retains_outside_domain(self) -> None:
        """DG-05/06: blocking evidence remains available simultaneously."""
        schema = self.changed("    last: 999\n", "    last: 5\n")
        index = self.build(("draft.md", meta("id: MR-008\n")), schema=schema)
        result = suggest_identifiers(index, "MR", scope="partial")
        self.assertEqual(result.status, "incomplete")
        self.assertEqual(result.outside_domain[0].sequence_key, "MR-008")
        self.assertFalse(result.proposals)

    def test_manual_only(self) -> None:
        """DG-06: a category without generation is not unsupported."""
        rule = ("  generation:\n    template: 'MR-{number}'\n"
                "    first: 1\n    last: 999\n    width: 3\n")
        index = self.build(schema=self.changed(rule, ""))
        result = suggest_identifiers(index, "MR", scope="complete")
        self.assertEqual(result.status, "manual-only")
        self.assertFalse(result.proposals)
        self.assertIsNotNone(index.schema.category_for_id("MR-001"))

    def test_incoherent_domain(self) -> None:
        """DG-01: a bad normative domain remains a normative error."""
        schema = self.changed("template: 'MR-{number}'",
                              "template: 'XX-{number}'")
        with self.assertRaises(DocumentSchemaError):
            suggest_identifiers(self.build(schema=schema), "MR",
                                scope="complete")

    def test_new_category_width_and_location(self) -> None:
        """DG-01/07: all construction and layout come from the guide."""
        extra = self.mr.replace("category: MR", "category: EX")
        extra = extra.replace("^MR-(?!000)[0-9]{3}$", "^EX-[0-9]{2}$")
        extra = extra.replace("directory: MR", "directory: new-documents")
        extra = extra.replace("MR-{number}", "EX-{number}")
        extra = extra.replace("first: 1", "first: 10")
        extra = extra.replace("last: 999", "last: 20")
        extra = extra.replace("width: 3", "width: 2")
        schema = load_schema_document(parse_text(
            self.text + "\n" + fence(extra)))
        index = self.build(("draft.md", meta("id: EX-12\n")), schema=schema)
        result = suggest_identifiers(index, "EX", scope="complete")
        self.assertEqual(result.proposals[0].identifier, "EX-13")
        self.assertEqual(result.proposals[0].project_path,
                         "new-documents/EX-13.md")

    def test_incoming_reference_evidence(self) -> None:
        """DG-07: surface existing references without treating them as IDs."""
        index = self.build(("FR/draft.md", meta(
            "id: FR-001\nparent: DEC-001-FUN\ndependsOn: [DEC-001-SEC]\n",
        )))
        result = suggest_identifiers(index, "DEC", scope="complete")
        self.assertEqual(result.proposals[0].identifier, "DEC-001-FUN")
        self.assertIs(result.proposals[0].incoming_references[0],
                      index.find_incoming("DEC-001-FUN")[0])
        self.assertIs(result.proposals[1].incoming_references[0],
                      index.find_incoming("DEC-001-SEC")[0])
        self.assertEqual(result.occupancy, ())

    def test_no_reservation_and_immutable_result(self) -> None:
        """DG-07: repeated queries are deterministic and do not allocate."""
        index = self.build(("MR/MR-001.md", meta("id: MR-001\n")))
        first = suggest_identifiers(index, "MR", scope="complete")
        second = suggest_identifiers(index, "MR", scope="complete")
        self.assertEqual(first, second)
        self.assertEqual(index.find_identifier_occurrences("MR-002"), ())
        with self.assertRaises(FrozenInstanceError):
            first.status = "exhausted"
        with self.assertRaises(FrozenInstanceError):
            first.occupancy[0].number = 123
        with self.assertRaises(FrozenInstanceError):
            first.proposals[0].project_path = "elsewhere.md"

    def test_no_file_access_or_reacquisition(self) -> None:
        """DG-01/07: one acquired index is sufficient for the operation."""
        index = self.build(("MR/MR-001.md", meta("id: MR-001\n")))
        with patch("pathlib.Path.open", side_effect=AssertionError("file")), \
             patch("ddta_documentation.index.acquire_document",
                   side_effect=AssertionError("reacquisition")):
            result = suggest_identifiers(index, "MR", scope="complete")
        self.assertEqual(result.proposals[0].identifier, "MR-002")
