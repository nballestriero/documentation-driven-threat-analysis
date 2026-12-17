"""Global structure validation over immutable evidence (DV-S05/10–14)."""
from __future__ import annotations

from dataclasses import FrozenInstanceError
import unittest
from unittest.mock import patch

from ddta_documentation import (
    DocumentIndex, DocumentSchemaSnapshot, DocumentSourceFailure,
    ProjectStructureResult, StructureCheckResult, StructureScope,
    build_document_index, load_schema_document, load_schema_file,
    validate_document_structure, validate_project_structure,
)
from ddta_markdown import parse_text

from test_structure import FR_BODY, FR_FIELDS, FR_PATH, GUIDE, MR_BODY, MR_FIELDS
from test_structure import metadata

FR = metadata(FR_FIELDS) + FR_BODY
MR = metadata(MR_FIELDS) + MR_BODY
FRAMING = ("PROJECT_FRAMING.md", "# Plate Gate\n\nProject context.\n")
DEC_BODY = "# Choice\n\n## Context\na\n## Decision\nb\n## Rationale\nc\n"


def decision(identifier: str) -> tuple[str, str]:
    """Provide one fully structured Decision with the supplied identity."""
    return ("DEC/" + identifier + ".md", metadata(
        f"id: {identifier}\ntitle: Choice\nstatus: approved\nparent: MR-002\n",
    ) + DEC_BODY)


def make_index(
    schema: DocumentSchemaSnapshot, *sources: tuple[str, str],
    failures: tuple[DocumentSourceFailure, ...] = (),
) -> DocumentIndex:
    """Supply explicit logical sources without access to the filesystem."""
    return build_document_index(schema, [
        (path, parse_text(text, source_id=f"buffer:{path}"))
        for path, text in sources
    ], source_failures=failures)


class ProjectTests(unittest.TestCase):
    """Cover scope, global uniqueness, framing and local independence."""

    @classmethod
    def setUpClass(cls) -> None:
        """Read the real guide once."""
        cls.schema = load_schema_file(GUIDE)

    def validate(
        self, *sources: tuple[str, str], scope: StructureScope = "complete",
        failures: tuple[DocumentSourceFailure, ...] = (),
        schema: DocumentSchemaSnapshot | None = None,
    ) -> ProjectStructureResult:
        """Check the supplied project scope using only indexed observations."""
        index = make_index(schema or self.schema, *sources, failures=failures)
        return validate_project_structure(index, scope=scope)

    def check(
        self, result: ProjectStructureResult, rule: str,
    ) -> StructureCheckResult:
        """Return the requested global check."""
        return next(check for check in result.checks if check.rule_id == rule)

    def codes(self, result: ProjectStructureResult, rule: str) -> list[str]:
        """Get recognized global codes, excluding independent local checks."""
        return [finding.code.removeprefix("DDTA-DOC-")
                for finding in self.check(result, rule).findings]

    def test_complete_project(self) -> None:
        """DV-S05/10: complete and conforming structure, not relationships."""
        result = self.validate(FRAMING, ("MR/MR-002.md", MR),
                               (FR_PATH, FR), decision("DEC-004-FUN"))
        self.assertEqual(result.status, "conform")
        self.assertTrue(result.complete)
        self.assertEqual(result.profile, "project-structure")
        self.assertEqual(result.scope, "complete")
        self.assertEqual(result.findings, ())
        self.assertEqual([c.rule_id for c in result.checks],
                         ["DV-S05", "DV-S10"])

    def test_scope_is_required(self) -> None:
        """DV-S12: the index cannot assert its own full-project coverage."""
        index = make_index(self.schema, FRAMING)
        with self.assertRaises(TypeError):
            validate_project_structure(index)

    def test_invalid_scope(self) -> None:
        """DV-S12: reject unsupported scope values rather than guessing."""
        index = make_index(self.schema, FRAMING)
        for scope in ("all", "", True, None):
            with self.subTest(scope=scope), self.assertRaises(ValueError):
                validate_project_structure(index, scope=scope)

    def test_partial_without_framing(self) -> None:
        """DV-S12: an omitted framing is not a proven absence in a selection."""
        result = self.validate((FR_PATH, FR), scope="partial")
        self.assertEqual(result.status, "not-evaluable")
        self.assertFalse(result.complete)
        self.assertEqual(result.findings, ())
        self.assertEqual(result.documents[0].status, "conform")
        self.assertEqual([c.status for c in result.checks],
                         ["not-evaluable", "not-evaluable"])

    def test_partial_with_framing(self) -> None:
        """DV-S12: even an observed framing does not prove global uniqueness."""
        result = self.validate(FRAMING, scope="partial")
        self.assertFalse(result.complete)
        self.assertEqual(result.status, "not-evaluable")

    def test_empty_complete_project(self) -> None:
        """DV-S10: the required root document cannot be silently omitted."""
        result = self.validate()
        self.assertEqual(result.status, "nonconform")
        self.assertTrue(result.complete)
        self.assertEqual(self.codes(result, "DV-S10"),
                         ["PROJECT-DOCUMENT-MISSING"])
        self.assertEqual(result.documents, ())
        evidence = result.findings[0].evidence[0]
        self.assertEqual(evidence.project_path, FRAMING[0])
        self.assertIsNone(evidence.source_id)
        self.assertIsNone(evidence.span)

    def test_empty_partial_project(self) -> None:
        """DV-S12: no false global absence for an empty selection."""
        result = self.validate(scope="partial")
        self.assertEqual(result.status, "not-evaluable")
        self.assertEqual(result.findings, ())

    def test_duplicate_identity_cross_document(self) -> None:
        """DV-S05/11: group all original fences of a repeated valid ID."""
        result = self.validate(FRAMING, (FR_PATH, FR), ("other.md", FR))
        self.assertEqual(self.codes(result, "DV-S05"), ["ID-DUPLICATE"])
        finding = self.check(result, "DV-S05").findings[0]
        self.assertEqual([e.project_path for e in finding.evidence],
                         [FR_PATH, "other.md"])
        for evidence in finding.evidence:
            self.assertIn("id: FR-018", FR[evidence.span.start:evidence.span.end])
            self.assertEqual(evidence.source_id, "buffer:" + evidence.project_path)
        self.assertEqual(finding.normative_origins,
                         (self.schema.categories["FR"].origin,))

    def test_duplicate_observation_preserved_partial(self) -> None:
        """DV-S12: incomplete coverage does not hide demonstrated conflicts."""
        result = self.validate((FR_PATH, FR), ("other.md", FR), scope="partial")
        self.assertEqual(result.status, "nonconform")
        self.assertFalse(result.complete)
        self.assertEqual(self.codes(result, "DV-S05"), ["ID-DUPLICATE"])
        self.assertFalse(self.check(result, "DV-S05").complete)

    def test_duplicate_same_file_only_local(self) -> None:
        """DV-S02/05: repeated fences inside one file are not two documents."""
        result = self.validate(FRAMING, (FR_PATH, FR + metadata(FR_FIELDS)))
        self.assertEqual(self.codes(result, "DV-S05"), [])
        self.assertFalse(self.check(result, "DV-S05").complete)
        self.assertIn("DDTA-DOC-METADATA-DUPLICATE",
                      [finding.code for finding in result.findings])

    def test_disputed_declaration_cross_document(self) -> None:
        """DV-S05/12: retain competing valid declarations, not just effective."""
        result = self.validate(FRAMING, (FR_PATH, FR + metadata(FR_FIELDS)),
                               ("other.md", FR))
        check = self.check(result, "DV-S05")
        self.assertEqual(self.codes(result, "DV-S05"), ["ID-DUPLICATE"])
        self.assertEqual(len(check.findings[0].evidence), 3)
        self.assertFalse(check.complete)

    def test_invalid_ids_not_global(self) -> None:
        """DV-S04/05: invalid strings are local format errors, not valid IDs."""
        text = FR.replace("FR-018", "nonsense")
        result = self.validate(FRAMING, (FR_PATH, text), ("other.md", text))
        self.assertEqual(self.codes(result, "DV-S05"), [])
        self.assertFalse(self.check(result, "DV-S05").complete)
        self.assertEqual(sum(f.code == "DDTA-DOC-ID-FORMAT"
                             for f in result.findings), 2)

    def test_unresolved_metadata(self) -> None:
        """DV-S12: readable Markdown need not provide an evaluable identity."""
        result = self.validate(FRAMING, (FR_PATH, "# No metadata"))
        self.assertFalse(self.check(result, "DV-S05").complete)
        self.assertTrue(self.check(result, "DV-S10").complete)
        self.assertFalse(result.complete)

    def test_nonstring_identity(self) -> None:
        """DV-S12: do not infer an identity from filename or directory."""
        result = self.validate(FRAMING, (FR_PATH, FR.replace("FR-018", "18")))
        self.assertFalse(self.check(result, "DV-S05").complete)

    def test_malformed_mapping(self) -> None:
        """DV-S12: failed YAML interpretation does not prove uniqueness."""
        result = self.validate(FRAMING, (FR_PATH, FR.replace(
            "status: approved", "status: [")))
        self.assertFalse(self.check(result, "DV-S05").complete)

    def test_sequence_conflict(self) -> None:
        """DV-S05: DEC variants share a declared progression namespace."""
        result = self.validate(FRAMING, decision("DEC-004-FUN"),
                               decision("DEC-004-SEC"))
        self.assertEqual(self.codes(result, "DV-S05"), ["SEQUENCE-DUPLICATE"])
        finding = self.check(result, "DV-S05").findings[0]
        self.assertIn("DEC-004", finding.message)
        self.assertEqual(len(finding.evidence), 2)
        self.assertEqual(finding.normative_origins,
                         (self.schema.categories["DEC"].origin,))

    def test_no_sequence_duplicate_for_same_id(self) -> None:
        """DV-S05: the same identity does not generate a redundant finding."""
        path, text = decision("DEC-004-FUN")
        result = self.validate(FRAMING, (path, text), ("other.md", text))
        self.assertEqual(self.codes(result, "DV-S05"), ["ID-DUPLICATE"])

    def test_both_conflict_types(self) -> None:
        """DV-S05: different sequence variants and duplicate IDs can coexist."""
        path, text = decision("DEC-004-FUN")
        result = self.validate(FRAMING, (path, text), ("other.md", text),
                               decision("DEC-004-SEC"))
        self.assertEqual(self.codes(result, "DV-S05"),
                         ["ID-DUPLICATE", "SEQUENCE-DUPLICATE"])
        self.assertEqual(len(self.check(result, "DV-S05").findings[1].evidence),
                         3)

    def test_sequence_distinct(self) -> None:
        """DV-S05: different progression keys are not conflicts."""
        result = self.validate(FRAMING, decision("DEC-004-FUN"),
                               decision("DEC-005-SEC"))
        self.assertEqual(result.status, "conform")

    def test_sequence_category_isolation(self) -> None:
        """DV-S05: progression namespaces belong to declared categories."""
        result = self.validate(FRAMING, ("MR/MR-002.md", MR),
                               decision("DEC-002-FUN"),
                               ("FR/FR-002.md", FR.replace("FR-018", "FR-002")))
        self.assertEqual(result.status, "conform")

    def test_new_category_sequence_contract(self) -> None:
        """DV-S13: progression keys are taken from the new normative record."""
        block = next(b for b in self.schema.document.fenced_blocks
                     if b.info == "yaml ddta-document-schema"
                     and "category: DEC\n" in b.content)
        extra = (block.content.replace("category: DEC", "category: XX")
                 .replace("^DEC-", "^XX-").replace("(DEC-", "(XX-")
                 .replace("directory: DEC", "directory: XX"))
        schema = load_schema_document(parse_text(
            self.schema.document.source + "\n```yaml ddta-document-schema\n"
            + extra + "```\n",
        ))
        sources = []
        for suffix in ("FUN", "SEC"):
            path, text = decision("DEC-004-" + suffix)
            sources.append((path.replace("DEC", "XX"), text.replace("DEC", "XX")))
        result = self.validate(FRAMING, *sources, schema=schema)
        self.assertEqual(self.codes(result, "DV-S05"), ["SEQUENCE-DUPLICATE"])

    def test_framing_duplicate(self) -> None:
        """DV-S10: detect duplicate special names, including misplaced ones."""
        result = self.validate(FRAMING, ("misc/PROJECT_FRAMING.md", "Text"))
        self.assertEqual(self.codes(result, "DV-S10"),
                         ["PROJECT-DOCUMENT-DUPLICATE"])
        finding = self.check(result, "DV-S10").findings[0]
        self.assertEqual(len(finding.evidence), 2)
        self.assertTrue(all(e.span is None for e in finding.evidence))
        self.assertIn("DDTA-DOC-PROJECT-DOCUMENT-PLACEMENT",
                      [finding.code for finding in result.findings])

    def test_framing_wrong_case(self) -> None:
        """DV-S04/10: exact root spelling, even with case-insensitive discovery."""
        result = self.validate(("project_framing.md", "Text"))
        self.assertEqual(self.codes(result, "DV-S10"),
                         ["PROJECT-DOCUMENT-MISSING"])
        self.assertEqual(result.documents[0].findings[0].code,
                         "DDTA-DOC-PROJECT-DOCUMENT-PLACEMENT")

    def test_framing_wrong_path(self) -> None:
        """DV-S10: a misplaced special document is not a root occurrence."""
        result = self.validate(("MR/PROJECT_FRAMING.md", "Text"))
        self.assertEqual(self.codes(result, "DV-S10"),
                         ["PROJECT-DOCUMENT-MISSING"])
        self.assertEqual(len(self.check(result, "DV-S10").findings[0].evidence),
                         2)

    def test_partial_framing_duplicate(self) -> None:
        """DV-S12: excess observed special-name documents remain violations."""
        result = self.validate(FRAMING, ("sub/PROJECT_FRAMING.md", "Text"),
                               scope="partial")
        self.assertEqual(self.codes(result, "DV-S10"),
                         ["PROJECT-DOCUMENT-DUPLICATE"])
        self.assertFalse(self.check(result, "DV-S10").complete)

    def test_framing_metadata_and_turtle_local(self) -> None:
        """DV-S10: compose local framing checks without recreating findings."""
        result = self.validate((FRAMING[0], metadata(FR_FIELDS) +
                                "```turtle\ntext\n```\n"), (FR_PATH, FR))
        self.assertEqual(set(f.code for f in result.findings),
                         {"DDTA-DOC-METADATA-FORBIDDEN",
                          "DDTA-DOC-TURTLE-FORBIDDEN"})
        self.assertEqual(self.codes(result, "DV-S05"), [])
        self.assertEqual(self.codes(result, "DV-S10"), [])

    def test_framing_declared_name_and_optional_min(self) -> None:
        """DV-S13: interpret the actual name and cardinality from the guide."""
        guide = self.schema.document.source.replace(
            "PROJECT_FRAMING.md", "OVERVIEW.md")
        guide = guide.replace("  min: 1", "  min: 0", 1)
        schema = load_schema_document(parse_text(guide))
        self.assertEqual(schema.project_document.min_count, 0)
        self.assertEqual(self.validate(schema=schema).status, "conform")
        self.assertEqual(self.validate(("OVERVIEW.md", "Text"),
                                       schema=schema).status, "conform")
        result = self.validate(("OVERVIEW.md", "Text"),
                               ("sub/OVERVIEW.md", "Text"), schema=schema)
        self.assertEqual(self.codes(result, "DV-S10"),
                         ["PROJECT-DOCUMENT-DUPLICATE"])

    def test_root_source_failure(self) -> None:
        """DV-S12: failed exact root acquisition must not become missing."""
        failure = DocumentSourceFailure(FRAMING[0], "io", "unreadable")
        result = self.validate((FR_PATH, FR), failures=(failure,))
        self.assertEqual(result.status, "not-evaluable")
        self.assertEqual(result.findings, ())
        self.assertEqual(result.source_failures, (failure,))
        self.assertFalse(self.check(result, "DV-S10").complete)

    def test_different_source_failure(self) -> None:
        """DV-S12: a known different path cannot conceal the required root."""
        failure = DocumentSourceFailure("FR/FR-019.md", "decode", "bad UTF-8")
        result = self.validate(failures=(failure,))
        self.assertEqual(self.codes(result, "DV-S10"),
                         ["PROJECT-DOCUMENT-MISSING"])
        self.assertFalse(result.complete)

    def test_peer_failure_does_not_invalidate_local(self) -> None:
        """DV-S12: the captured framing and ordinary source remain checkable."""
        failure = DocumentSourceFailure("FR/FR-019.md", "decode", "bad UTF-8")
        result = self.validate(FRAMING, (FR_PATH, FR), failures=(failure,))
        self.assertEqual(result.status, "not-evaluable")
        self.assertTrue(all(d.complete for d in result.documents))
        self.assertTrue(self.check(result, "DV-S10").complete)
        self.assertFalse(self.check(result, "DV-S05").complete)

    def test_failed_special_name_peer(self) -> None:
        """DV-S12: a failing special-name peer precludes count completeness."""
        failure = DocumentSourceFailure("sub/PROJECT_FRAMING.md", "io", "bad")
        result = self.validate(FRAMING, failures=(failure,))
        self.assertEqual(self.codes(result, "DV-S10"), [])
        self.assertFalse(self.check(result, "DV-S10").complete)

    def test_duplicate_with_failed_source(self) -> None:
        """DV-S12: preserve actual conflicts in physically incomplete input."""
        failure = DocumentSourceFailure("FR/FR-019.md", "io", "bad")
        result = self.validate(FRAMING, (FR_PATH, FR), ("other.md", FR),
                               failures=(failure,))
        self.assertEqual(self.codes(result, "DV-S05"), ["ID-DUPLICATE"])
        self.assertEqual(result.status, "nonconform")
        self.assertFalse(result.complete)

    def test_excluded_sources(self) -> None:
        """DV-S01: excluded unrelated Markdown does not become a candidate."""
        result = self.validate(FRAMING, ("README.md", "# Free prose"))
        self.assertEqual(result.status, "conform")
        self.assertEqual(len(result.documents), 1)

    def test_local_outcomes_match(self) -> None:
        """DV-S01/14: the global API reuses the established local facade."""
        index = make_index(self.schema, FRAMING, (FR_PATH, FR))
        result = validate_project_structure(index, scope="complete")
        self.assertEqual(result.documents, tuple(
            validate_document_structure(index, record.project_path)
            for record in index.documents))

    def test_determinism(self) -> None:
        """DV-S11: deterministic ordering independent of input order."""
        sources = (FRAMING, (FR_PATH, FR), ("other.md", FR),
                   decision("DEC-004-FUN"), decision("DEC-004-SEC"))
        self.assertEqual(self.validate(*sources),
                         self.validate(*reversed(sources)))

    def test_immutable_result(self) -> None:
        """DV-S11: results cannot be mutated by consumers."""
        result = self.validate(FRAMING)
        with self.assertRaises(FrozenInstanceError):
            result.scope = "partial"

    def test_no_io_or_reacquisition(self) -> None:
        """DV-S01/14: validators consume pre-acquired observations only."""
        index = make_index(self.schema, FRAMING, (FR_PATH, FR))
        with patch("ddta_documentation.index.acquire_document",
                   side_effect=AssertionError("reacquisition")), patch(
            "ddta_documentation.document.load_yaml",
            side_effect=AssertionError("YAML reparse"),
        ), patch("builtins.open", side_effect=AssertionError("I/O")):
            result = validate_project_structure(index, scope="complete")
        self.assertEqual(result.status, "conform")

    def test_relations_not_checked(self) -> None:
        """DV-S14: dangling references/loops stay with Relations Validator."""
        text = metadata(FR_FIELDS.replace("DEC-004-FUN", "SR-001")
                        + "dependsOn: [FR-018, FR-019]\n") + FR_BODY
        result = self.validate(FRAMING, (FR_PATH, text))
        self.assertEqual(result.status, "conform")


if __name__ == "__main__":
    unittest.main()
