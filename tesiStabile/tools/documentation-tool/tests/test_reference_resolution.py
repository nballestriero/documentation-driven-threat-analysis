"""Reference resolution and scope contracts (DV-R01–03, DV-R07–10)."""
from __future__ import annotations

from dataclasses import FrozenInstanceError
import unittest
from unittest.mock import patch

from ddta_documentation import (
    DocumentSchemaError, DocumentSchemaSnapshot, DocumentSourceFailure,
    ReferenceResolutionResult, ReferenceScope,
    load_schema_document, load_schema_file, resolve_document_references,
)
from ddta_markdown import parse_text

from test_structure import FR_BODY, FR_FIELDS, FR_PATH, GUIDE, MR_FIELDS, metadata
from test_structure_project import FR, FRAMING, MR, decision, make_index


class ReferenceTests(unittest.TestCase):
    """Check observable references independently from structural validation."""

    @classmethod
    def setUpClass(cls) -> None:
        """Load the real current guide, not a second schema."""
        cls.schema = load_schema_file(GUIDE)

    def resolve(
        self, *sources: tuple[str, str], scope: ReferenceScope = "complete",
        failures: tuple[DocumentSourceFailure, ...] = (),
        schema: DocumentSchemaSnapshot | None = None,
    ) -> ReferenceResolutionResult:
        """Resolve the supplied index without access to the filesystem."""
        index = make_index(schema or self.schema, *sources, failures=failures)
        return resolve_document_references(index, scope=scope)

    def test_resolved_parent(self) -> None:
        """DV-R03: one effective ordinary target is selected from the index."""
        result = self.resolve(FRAMING, (FR_PATH, FR), decision("DEC-004-FUN"),
                              ("MR/MR-002.md", MR))
        self.assertEqual(len(result.references), 2)
        self.assertTrue(result.complete)
        item = next(r for r in result.references if r.relation.source.project_path
                    == FR_PATH)
        self.assertEqual(item.status, "resolved")
        self.assertEqual(item.target.document.project_path, "DEC/DEC-004-FUN.md")
        self.assertEqual(item.relation.kind, "parent")

    def test_resolved_dependency(self) -> None:
        """DV-R03: dependency target selection uses the same index resolver."""
        text = metadata(FR_FIELDS + "dependsOn: [MR-002]\n") + FR_BODY
        result = self.resolve((FR_PATH, text), ("MR/MR-002.md", MR))
        item = result.references[1]
        self.assertEqual(item.status, "resolved")
        self.assertEqual(item.relation.kind, "dependsOn")
        self.assertEqual(item.relation.item_index, 0)
        self.assertEqual(item.target.document.identifier, "MR-002")

    def test_missing_target_complete(self) -> None:
        """DV-R03: a complete usable identity scope supports absence."""
        result = self.resolve(FRAMING, (FR_PATH, FR))
        item = result.references[0]
        self.assertTrue(result.coverage_complete)
        self.assertTrue(result.complete)
        self.assertEqual(item.status, "missing")
        self.assertEqual(item.target.status, "not-observed")
        self.assertIsNone(item.target.document)

    def test_missing_target_partial(self) -> None:
        """DV-R08: absence from a selection does not prove nonexistence."""
        result = self.resolve((FR_PATH, FR), scope="partial")
        item = result.references[0]
        self.assertFalse(result.coverage_complete)
        self.assertFalse(result.complete)
        self.assertEqual(item.status, "not-evaluable")
        self.assertEqual(item.target.status, "not-observed")

    def test_observed_target_partial(self) -> None:
        """DV-R08: one observed target is still usable in a selected scope."""
        text = metadata(FR_FIELDS.replace("DEC-004-FUN", "MR-002")) + FR_BODY
        result = self.resolve((FR_PATH, text), ("MR/MR-002.md", MR),
                              scope="partial")
        self.assertEqual(result.references[0].status, "resolved")
        self.assertFalse(result.complete)

    def test_source_failure_prevents_absence(self) -> None:
        """DV-R08: inaccessible sources may hide a target declaration."""
        failure = DocumentSourceFailure("DEC/DEC-004-FUN.md", "io", "failed")
        result = self.resolve((FR_PATH, FR), failures=(failure,))
        self.assertEqual(result.references[0].status, "not-evaluable")
        self.assertEqual(result.source_failures, (failure,))
        self.assertEqual(result.references[0].target.source_failures, (failure,))
        self.assertFalse(result.coverage_complete)

    def test_unrelated_failure_prevents_absence(self) -> None:
        """DV-R08: identity is not inferred from the failing filename."""
        failure = DocumentSourceFailure("FR/FR-999.md", "decode", "bad UTF-8")
        result = self.resolve((FR_PATH, FR), failures=(failure,))
        self.assertEqual(result.references[0].status, "not-evaluable")

    def test_unresolved_candidate_prevents_absence(self) -> None:
        """DV-R08: readable source with missing metadata can hide an identity."""
        result = self.resolve((FR_PATH, FR), ("DEC/DEC-004-FUN.md", "# Incomplete"))
        self.assertEqual(result.references[0].status, "not-evaluable")
        self.assertEqual(result.unresolved_identity_paths,
                         ("DEC/DEC-004-FUN.md",))

    def test_invalid_identity_prevents_absence(self) -> None:
        """DV-R08: a malformed written identity is not a proven other ID."""
        result = self.resolve((FR_PATH, FR), ("MR/MR-002.md", MR.replace(
            "MR-002", "unknown")))
        self.assertEqual(result.references[0].status, "not-evaluable")
        self.assertEqual(result.unresolved_identity_paths, ("MR/MR-002.md",))

    def test_target_ambiguous(self) -> None:
        """DV-R03/07: all competing targets are retained, none selected."""
        path, text = decision("DEC-004-FUN")
        result = self.resolve((FR_PATH, FR), (path, text), ("other.md", text))
        item = next(r for r in result.references
                    if r.relation.source.project_path == FR_PATH)
        self.assertEqual(item.status, "ambiguous")
        self.assertEqual([o.record.project_path for o in item.target.occurrences],
                         [path, "other.md"])
        self.assertIsNone(item.target.document)
        self.assertTrue(result.coverage_complete)

    def test_ambiguity_partial_and_failed(self) -> None:
        """DV-R08: demonstrated ambiguity is retained despite missing coverage."""
        path, text = decision("DEC-004-FUN")
        failure = DocumentSourceFailure("unknown.md", "io", "failed")
        result = self.resolve((FR_PATH, FR), (path, text), ("other.md", text),
                              scope="partial", failures=(failure,))
        item = next(r for r in result.references
                    if r.relation.source.project_path == FR_PATH)
        self.assertEqual(item.status, "ambiguous")
        self.assertFalse(result.complete)

    def test_ambiguous_same_record(self) -> None:
        """DV-R03: multiple target declarations cannot be arbitrarily chosen."""
        path, text = decision("DEC-004-FUN")
        result = self.resolve((FR_PATH, FR), (path, text + text))
        item = next(r for r in result.references
                    if r.relation.source.project_path == FR_PATH)
        self.assertEqual(item.status, "ambiguous")
        self.assertEqual(len(item.target.occurrences), 2)
        self.assertIsNone(item.target.document)
        self.assertFalse(result.coverage_complete)

    def test_target_non_effective(self) -> None:
        """DV-R03: one written target ID within disputed metadata is unusable."""
        path, text = decision("DEC-004-FUN")
        result = self.resolve((FR_PATH, FR), (path, text + metadata(
            "id: DEC-009-FUN\ntitle: Other\nstatus: approved\nparent: MR-002\n")))
        item = next(r for r in result.references
                    if r.relation.source.project_path == FR_PATH)
        self.assertEqual(item.status, "non-effective")
        self.assertIsNone(item.target.document)
        self.assertEqual(len(item.target.occurrences), 1)
        self.assertFalse(result.complete)

    def test_source_non_effective(self) -> None:
        """DV-R02: do not choose outgoing relations from competing mappings."""
        result = self.resolve((FR_PATH, FR + FR))
        self.assertEqual(len(result.references), 2)
        self.assertTrue(all(r.status == "not-evaluable" and r.target is None
                            for r in result.references))

    def test_unresolved_source_category(self) -> None:
        """DV-R02: no implicit source category based on filename or directory."""
        result = self.resolve((FR_PATH, FR.replace("FR-018", "unknown")))
        self.assertEqual(result.references[0].status, "not-evaluable")
        self.assertIsNone(result.references[0].target)

    def test_source_forbidden_parent(self) -> None:
        """DV-R02: a forbidden field already belongs to structural checking."""
        text = metadata(MR_FIELDS + "parent: FR-018\n")
        result = self.resolve(("MR/MR-002.md", text), (FR_PATH, FR))
        item = next(r for r in result.references
                    if r.relation.source.identifier == "MR-002")
        self.assertEqual(item.status, "not-applicable")
        self.assertIsNone(item.target)

    def test_invalid_written_target(self) -> None:
        """DV-R02: malformed reference syntax is not a missing target."""
        result = self.resolve((FR_PATH, FR.replace("DEC-004-FUN", "wrong")))
        item = result.references[0]
        self.assertEqual(item.status, "not-applicable")
        self.assertIsNone(item.target)
        self.assertTrue(result.coverage_complete)

    def test_project_framing_source_excluded(self) -> None:
        """DV-R02: forbidden framing metadata never creates ordinary relations."""
        result = self.resolve((FRAMING[0], FR), decision("DEC-004-FUN"))
        item = next(r for r in result.references
                    if r.relation.source.project_document_name)
        self.assertEqual(item.status, "not-applicable")
        self.assertIsNone(item.target)

    def test_project_framing_only_target_excluded(self) -> None:
        """DV-R03: an ID written in framing cannot satisfy an ordinary target."""
        _, text = decision("DEC-004-FUN")
        result = self.resolve((FR_PATH, FR), (FRAMING[0], text))
        item = next(r for r in result.references
                    if r.relation.source.project_path == FR_PATH)
        self.assertEqual(item.status, "missing")
        self.assertEqual(item.target.occurrences, ())
        self.assertEqual(len(item.excluded_targets), 1)
        self.assertEqual(item.excluded_targets[0].record.project_path, FRAMING[0])

    def test_project_framing_does_not_shadow_valid_target(self) -> None:
        """DV-R03: retain ignored framing evidence without making it a target."""
        path, text = decision("DEC-004-FUN")
        result = self.resolve((FR_PATH, FR), (path, text), (FRAMING[0], text))
        item = next(r for r in result.references
                    if r.relation.source.project_path == FR_PATH)
        self.assertEqual(item.status, "resolved")
        self.assertEqual(item.target.document.project_path, path)
        self.assertEqual(len(item.excluded_targets), 1)

    def test_excluded_prose_not_candidate(self) -> None:
        """DV-R01: unrelated Markdown does not affect reference coverage."""
        result = self.resolve((FR_PATH, FR), ("README.md", "# Free prose"))
        self.assertTrue(result.coverage_complete)
        self.assertEqual(result.references[0].status, "missing")

    def test_no_guess_based_on_target_path(self) -> None:
        """DV-R03: do not resolve from the filename if the written ID differs."""
        path, text = decision("DEC-004-FUN")
        result = self.resolve((FR_PATH, FR), (path, text.replace(
            "DEC-004-FUN", "DEC-009-FUN")))
        item = next(r for r in result.references
                    if r.relation.source.project_path == FR_PATH)
        self.assertEqual(item.status, "missing")
        self.assertTrue(result.coverage_complete)

    def test_misplaced_effective_target_resolves(self) -> None:
        """DV-R03/10: layout violations do not erase a written identity."""
        _, text = decision("DEC-004-FUN")
        result = self.resolve((FR_PATH, FR), ("other.md", text))
        item = next(r for r in result.references
                    if r.relation.source.project_path == FR_PATH)
        self.assertEqual(item.status, "resolved")
        self.assertEqual(item.target.document.project_path, "other.md")

    def test_mixed_list_valid_entries(self) -> None:
        """DV-R02: independently observed strings keep their written indices."""
        text = metadata(FR_FIELDS +
                        "dependsOn: [MR-002, false, junk, MR-002]\n") + FR_BODY
        result = self.resolve((FR_PATH, text), ("MR/MR-002.md", MR))
        deps = [r for r in result.references if r.relation.kind == "dependsOn"]
        self.assertEqual([r.relation.item_index for r in deps], [0, 2, 3])
        self.assertEqual([r.status for r in deps],
                         ["resolved", "not-applicable", "resolved"])

    def test_repeated_references_preserved(self) -> None:
        """DV-R07: do not deduplicate explicit repeated occurrences."""
        text = metadata(FR_FIELDS + "dependsOn: [MR-002, MR-002]\n") + FR_BODY
        result = self.resolve((FR_PATH, text), ("MR/MR-002.md", MR))
        deps = [r for r in result.references if r.relation.kind == "dependsOn"]
        self.assertEqual(len(deps), 2)
        self.assertEqual([r.relation.item_index for r in deps], [0, 1])

    def test_original_evidence(self) -> None:
        """DV-R07: both declarations retain precise Unicode and CRLF spans."""
        path, text = decision("DEC-004-FUN")
        source = FR.replace("Confronto OCR", "Città OCR").replace("\n", "\r\n")
        target = text.replace("\n", "\r\n")
        result = self.resolve((FR_PATH, source), (path, target))
        item = next(r for r in result.references
                    if r.relation.source.project_path == FR_PATH)
        anchor = item.relation.block.fence.span
        self.assertIn("title: Città OCR\r\n", source[anchor.start:anchor.end])
        occurrence = item.target.occurrences[0]
        span = occurrence.block.fence.span
        self.assertIn("id: DEC-004-FUN\r\n", target[span.start:span.end])
        self.assertEqual(occurrence.record.document.source_id, "buffer:" + path)
        self.assertEqual(item.relation.source.document.source_id,
                         "buffer:" + FR_PATH)

    def test_exact_index_objects_reused(self) -> None:
        """DV-R01/07: retain index occurrences, not reconstructed references."""
        index = make_index(self.schema, (FR_PATH, FR), decision("DEC-004-FUN"))
        result = resolve_document_references(index, scope="complete")
        for item, relation in zip(result.references, index.relations):
            self.assertIs(item.relation, relation)
            if item.target and item.target.occurrences:
                for occurrence in item.target.occurrences:
                    self.assertIs(occurrence, index.by_identifier[
                        item.relation.target_id][0])

    def test_compatibility_deferred(self) -> None:
        """DV-R04: resolution does not judge an incompatible parent category."""
        text = FR.replace("DEC-004-FUN", "MR-002")
        result = self.resolve((FR_PATH, text), ("MR/MR-002.md", MR))
        self.assertEqual(result.references[0].status, "resolved")

    def test_self_reference_deferred(self) -> None:
        """DV-R05: retain a self relation for the separate compatibility pass."""
        text = FR.replace("DEC-004-FUN", "FR-018")
        result = self.resolve((FR_PATH, text))
        self.assertEqual(result.references[0].status, "resolved")
        self.assertIs(result.references[0].target.document,
                      result.references[0].relation.source)

    def test_cycles_deferred(self) -> None:
        """DV-R06: no traversal or cycle judgment in the resolution service."""
        a = FR.replace("DEC-004-FUN", "FR-019")
        b = FR.replace("FR-018", "FR-019").replace("DEC-004-FUN", "FR-018")
        result = self.resolve((FR_PATH, a), ("FR/FR-019.md", b))
        self.assertEqual([r.status for r in result.references],
                         ["resolved", "resolved"])

    def test_source_failure_preserves_resolved_reference(self) -> None:
        """DV-R08: an unrelated acquisition failure does not erase the target."""
        failure = DocumentSourceFailure("unknown.md", "io", "failed")
        result = self.resolve((FR_PATH, FR), decision("DEC-004-FUN"),
                              failures=(failure,))
        item = next(r for r in result.references
                    if r.relation.source.project_path == FR_PATH)
        self.assertEqual(item.status, "resolved")
        self.assertFalse(result.coverage_complete)

    def test_new_category(self) -> None:
        """DV-R09: use declared categories without Python category branches."""
        block = next(b for b in self.schema.document.fenced_blocks
                     if b.info == "yaml ddta-document-schema"
                     and "category: FR\n" in b.content)
        extra = (block.content.replace("category: FR", "category: XX")
                 .replace("^FR-", "^XX-").replace("directory: FR", "directory: XX"))
        schema = load_schema_document(parse_text(
            self.schema.document.source + "\n```yaml ddta-document-schema\n"
            + extra + "```\n",
        ))
        text = FR.replace("FR-018", "XX-018")
        result = self.resolve(("XX/XX-018.md", text), decision("DEC-004-FUN"),
                              schema=schema)
        item = next(r for r in result.references
                    if r.relation.source.identifier == "XX-018")
        self.assertEqual(item.status, "resolved")
        self.assertEqual(item.relation.source.declared_type.category, "XX")

    def test_ambiguous_normative_pattern_propagates(self) -> None:
        """DV-R09: ambiguity in the guide is not a project violation."""
        block = next(b for b in self.schema.document.fenced_blocks
                     if b.info == "yaml ddta-document-schema"
                     and "category: FR\n" in b.content)
        extra = (block.content.replace("category: FR", "category: XX")
                 .replace("^FR-", "^(FR|XX)-")
                 .replace("directory: FR", "directory: XX"))
        schema = load_schema_document(parse_text(
            self.schema.document.source + "\n```yaml ddta-document-schema\n"
            + extra + "```\n",
        ))
        path, _ = decision("DEC-004-FUN")
        text = metadata("id: DEC-004-FUN\ntitle: Choice\nstatus: approved\n"
                        "parent: FR-018\n")
        index = make_index(schema, (path, text))
        with self.assertRaises(DocumentSchemaError):
            resolve_document_references(index, scope="complete")

    def test_no_io_structure_or_reacquisition(self) -> None:
        """DV-R01/10: resolve only existing observations through index APIs."""
        index = make_index(self.schema, (FR_PATH, FR), decision("DEC-004-FUN"))
        with patch("builtins.open", side_effect=AssertionError("I/O")), patch(
            "ddta_documentation.index.acquire_document",
            side_effect=AssertionError("reacquisition"),
        ), patch("ddta_documentation.structure.validate_document_structure",
                 side_effect=AssertionError("structure validator")), patch(
            "ddta_documentation.structure_project.validate_project_structure",
            side_effect=AssertionError("structure validator"),
        ):
            result = resolve_document_references(index, scope="complete")
        self.assertEqual(len(result.references), 2)

    def test_scope_is_required(self) -> None:
        """DV-R08: never assume the selected source set is the whole project."""
        with self.assertRaises(TypeError):
            resolve_document_references(make_index(self.schema))

    def test_invalid_scope_rejected(self) -> None:
        """DV-R08: an unknown scope value is a caller error."""
        for scope in (True, None, "all"):
            with self.subTest(scope=scope), self.assertRaises(ValueError):
                resolve_document_references(make_index(self.schema), scope=scope)

    def test_empty_complete_scope(self) -> None:
        """DV-R03: no observed applicable references is a legitimate result."""
        result = self.resolve()
        self.assertTrue(result.complete)
        self.assertEqual(result.references, ())

    def test_empty_partial_scope(self) -> None:
        """DV-R08: an empty partial selection cannot establish completeness."""
        result = self.resolve(scope="partial")
        self.assertFalse(result.complete)
        self.assertEqual(result.references, ())

    def test_immutable_result(self) -> None:
        """DV-R07: neither evidence nor per-reference results are mutable."""
        result = self.resolve((FR_PATH, FR))
        with self.assertRaises(FrozenInstanceError):
            result.scope = "partial"
        with self.assertRaises(FrozenInstanceError):
            result.references[0].status = "resolved"

    def test_deterministic_order(self) -> None:
        """DV-R07: input ordering does not affect resolution ordering."""
        sources = (FRAMING, (FR_PATH, FR), decision("DEC-004-FUN"),
                   ("MR/MR-002.md", MR))
        self.assertEqual(self.resolve(*sources),
                         self.resolve(*reversed(sources)))


if __name__ == "__main__":
    unittest.main()
