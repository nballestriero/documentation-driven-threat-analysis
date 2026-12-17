"""Aggregate relational controls without coupling to structure (DV-R01–11)."""
from __future__ import annotations

from dataclasses import FrozenInstanceError
import unittest
from unittest.mock import patch

from ddta_documentation import (
    DocumentSourceFailure, ProjectRelationsResult, ReferenceScope,
    load_schema_file, validate_project_relations,
)
from ddta_documentation import relation_validation
from ddta_documentation.relation_validation import (
    check_reference_constraints, find_hierarchy_cycles,
    resolve_document_references,
)

from test_relation_cycles import document
from test_structure import FR_FIELDS, FR_PATH, GUIDE, metadata
from test_structure_project import FR, FRAMING, make_index


class RelationValidationTests(unittest.TestCase):
    """Check independent logical state, completeness and adverse evidence."""

    @classmethod
    def setUpClass(cls) -> None:
        """Load the real normative guide."""
        cls.schema = load_schema_file(GUIDE)

    def validate(
        self, *sources: tuple[str, str], scope: ReferenceScope = "complete",
        failures: tuple[DocumentSourceFailure, ...] = (),
    ) -> ProjectRelationsResult:
        """Validate only the caller's indexed source set."""
        return validate_project_relations(
            make_index(self.schema, *sources, failures=failures), scope=scope,
        )

    @staticmethod
    def codes(result: ProjectRelationsResult) -> list[str]:
        """Get stable finding suffixes in the canonical output order."""
        return [finding.code.removeprefix("DDTA-DOC-")
                for finding in result.findings]

    def test_valid_project(self) -> None:
        """DV-R01–06: a fully resolved acyclic hierarchy is conforming."""
        result = self.validate(
            FRAMING, document("MR-001"),
            document("DEC-001-FUN", "MR-001"),
            document("FR-001", "DEC-001-FUN", dependencies=("MR-001",)),
            document("SR-001", "FR-001"),
        )
        self.assertEqual(result.status, "conform")
        self.assertEqual(result.profile, "project-relations")
        self.assertTrue(result.complete)
        self.assertTrue(result.coverage_complete)
        self.assertTrue(result.cycle_complete)
        self.assertEqual(result.scope, "complete")
        self.assertEqual(result.findings, ())
        self.assertEqual(len(result.constraints), 4)

    def test_no_relations_empty_complete(self) -> None:
        """DV-R10: missing framing and structure are not relation findings."""
        result = self.validate()
        self.assertTrue(result.complete)
        self.assertEqual(result.status, "conform")
        self.assertEqual(result.findings, ())

    def test_partial_empty(self) -> None:
        """DV-R08: an empty view cannot certify project conformance."""
        result = self.validate(scope="partial")
        self.assertFalse(result.complete)
        self.assertFalse(result.coverage_complete)
        self.assertFalse(result.cycle_complete)
        self.assertEqual(result.status, "not-evaluable")

    def test_missing_parent(self) -> None:
        """DV-R03/04/06: resolved absence is one violation, not three."""
        result = self.validate(document("FR-001", "MR-001"))
        self.assertEqual(self.codes(result), ["REFERENCE-MISSING"])
        self.assertTrue(result.resolution.complete)
        self.assertTrue(result.coverage_complete)
        self.assertFalse(result.cycle_complete)
        self.assertFalse(result.complete)
        self.assertEqual(result.status, "nonconform")
        finding = result.findings[0]
        self.assertEqual(finding.field, "parent")
        self.assertEqual(len(finding.evidence), 1)
        self.assertEqual(finding.evidence[0].target_id, "MR-001")

    def test_missing_depends_on_complete(self) -> None:
        """DV-R03/08: known absence is a complete adverse dependency result."""
        result = self.validate(document("MR-001", dependencies=("FR-002",)))
        self.assertEqual(self.codes(result), ["REFERENCE-MISSING"])
        self.assertTrue(result.cycle_complete)
        self.assertTrue(result.complete)
        self.assertEqual(result.status, "nonconform")
        self.assertEqual(result.findings[0].evidence[0].item_index, 0)

    def test_ambiguous_parent(self) -> None:
        """DV-R03/04: preserve competing declarations, no category claim."""
        result = self.validate(
            document("FR-001", "MR-001"), document("MR-001"),
            document("MR-001", path="other.md"),
        )
        self.assertEqual(self.codes(result), ["REFERENCE-AMBIGUOUS"])
        self.assertFalse(result.complete)
        self.assertTrue(result.resolution.complete)
        finding = result.findings[0]
        self.assertEqual([e.role for e in finding.evidence],
                         ["reference", "target", "target"])
        self.assertEqual([e.project_path for e in finding.evidence],
                         ["FR/FR-001.md", "MR/MR-001.md", "other.md"])

    def test_ambiguous_dependency_complete(self) -> None:
        """DV-R03/08: ambiguity is established even without a unique target."""
        result = self.validate(
            document("MR-001", dependencies=("MR-002",)), document("MR-002"),
            document("MR-002", path="other.md"),
        )
        self.assertEqual(self.codes(result), ["REFERENCE-AMBIGUOUS"])
        self.assertTrue(result.complete)
        self.assertTrue(result.cycle_complete)

    def test_non_effective_target(self) -> None:
        """DV-R03/08: an unusable observed identity differs from absence."""
        path, text = document("MR-001")
        result = self.validate(
            document("FR-001", "MR-001"),
            (path, text + document("MR-002")[1]),
        )
        self.assertEqual(self.codes(result), ["REFERENCE-NON-EFFECTIVE"])
        self.assertFalse(result.complete)
        self.assertFalse(result.coverage_complete)
        self.assertEqual(result.status, "nonconform")
        target = result.findings[0].evidence[1]
        self.assertEqual(target.identifier, "MR-001")
        self.assertFalse(target.effective)

    def test_excluded_target_evidence(self) -> None:
        """DV-R03/07: framing identity is excluded, not silently discarded."""
        result = self.validate(
            document("FR-001", "DEC-001-FUN"),
            document("DEC-001-FUN", path=FRAMING[0]),
        )
        self.assertEqual(self.codes(result), ["REFERENCE-MISSING"])
        finding = result.findings[0]
        self.assertEqual([e.role for e in finding.evidence],
                         ["reference", "excluded-target"])
        self.assertIn(self.schema.project_document.origin,
                      finding.normative_origins)

    def test_wrong_parent_category(self) -> None:
        """DV-R04: category finding retains both source and target evidence."""
        result = self.validate(document("FR-001", "MR-001"),
                               document("MR-001"))
        self.assertEqual(self.codes(result), ["PARENT-CATEGORY"])
        self.assertTrue(result.complete)
        finding = result.findings[0]
        self.assertIn("DEC", finding.message)
        self.assertIn("MR", finding.message)
        self.assertIn(self.schema.categories["FR"].origin,
                      finding.normative_origins)
        self.assertIn(self.schema.categories["MR"].origin,
                      finding.normative_origins)
        self.assertEqual(finding.rule_id, "DV-R04")

    def test_self_parent_no_cycle_duplicate(self) -> None:
        """DV-R04/05/06: two independent violations, not a third cycle."""
        result = self.validate(document("FR-001", "FR-001"))
        self.assertEqual(self.codes(result), ["PARENT-CATEGORY",
                                              "SELF-REFERENCE"])
        self.assertEqual(result.cycles, ())
        self.assertTrue(result.complete)

    def test_self_dependency(self) -> None:
        """DV-R05: a direct dependency self-reference is prohibited."""
        result = self.validate(document("MR-001", dependencies=("MR-001",)))
        self.assertEqual(self.codes(result), ["SELF-REFERENCE"])
        self.assertTrue(result.complete)
        self.assertEqual(result.findings[0].rule_id, "DV-R05")
        self.assertEqual(result.findings[0].field, "dependsOn")

    def test_self_reference_with_ambiguity(self) -> None:
        """DV-R03/05: retain exact written self-reference and ambiguity."""
        result = self.validate(document("FR-001", "FR-001"),
                               document("FR-001", path="other.md"))
        self.assertEqual(self.codes(result), ["REFERENCE-AMBIGUOUS",
                                              "SELF-REFERENCE"])
        self.assertFalse(result.complete)

    def test_dependency_duplicates_are_structural(self) -> None:
        """DV-R02: do not duplicate list uniqueness controls."""
        result = self.validate(
            document("MR-001", dependencies=("MR-002", "MR-002")),
            document("MR-002"),
        )
        self.assertEqual(result.findings, ())
        self.assertEqual(len(result.constraints), 2)
        self.assertEqual(result.status, "conform")

    def test_repeated_bad_dependencies_retain_occurrences(self) -> None:
        """DV-R03/07: every written missing reference keeps its list index."""
        result = self.validate(
            document("MR-001", dependencies=("MR-002", "MR-002")),
        )
        self.assertEqual(self.codes(result), ["REFERENCE-MISSING"] * 2)
        self.assertEqual([f.evidence[0].item_index for f in result.findings],
                         [0, 1])

    def test_structural_errors_not_duplicated(self) -> None:
        """DV-R02/10: forbidden or malformed fields remain structural."""
        result = self.validate(
            document("MR-001", "MR-001", dependencies=("bad",)),
            document("FR-001", "nonsense"),
        )
        self.assertEqual(result.findings, ())
        self.assertTrue(result.complete)
        self.assertTrue(all(r.status == "not-applicable"
                            for r in result.resolution.references))

    def test_unusable_source_no_relation_finding(self) -> None:
        """DV-R02/08: do not guess an identity from competing source fences."""
        result = self.validate((FR_PATH, FR + FR))
        self.assertEqual(result.status, "not-evaluable")
        self.assertFalse(result.complete)
        self.assertEqual(result.findings, ())
        self.assertEqual(result.resolution.unresolved_identity_paths,
                         (FR_PATH,))

    def test_partial_missing_does_not_fabricate_finding(self) -> None:
        """DV-R08: incomplete scope cannot demonstrate an absent target."""
        result = self.validate(document("FR-001", "DEC-001-FUN"),
                               scope="partial")
        self.assertEqual(result.status, "not-evaluable")
        self.assertEqual(result.findings, ())
        self.assertFalse(result.cycle_complete)

    def test_failed_scope_missing_does_not_fabricate(self) -> None:
        """DV-R08: original physical acquisition failure remains accessible."""
        failure = DocumentSourceFailure("lost.md", "io", "failed")
        result = self.validate(document("FR-001", "DEC-001-FUN"),
                               failures=(failure,))
        self.assertEqual(result.status, "not-evaluable")
        self.assertEqual(result.source_failures, (failure,))
        self.assertEqual(result.findings, ())

    def test_unresolved_identity_prevents_absence(self) -> None:
        """DV-R08: readable incomplete peers may conceal target identities."""
        result = self.validate(document("FR-001", "DEC-001-FUN"),
                               ("DEC/DEC-001-FUN.md", "# incomplete"))
        self.assertEqual(result.findings, ())
        self.assertFalse(result.coverage_complete)

    def test_partial_observed_violation(self) -> None:
        """DV-R08: a confirmed incompatibility wins over incompleteness."""
        result = self.validate(document("FR-001", "MR-001"),
                               document("MR-001"), scope="partial")
        self.assertEqual(self.codes(result), ["PARENT-CATEGORY"])
        self.assertFalse(result.complete)
        self.assertEqual(result.status, "nonconform")

    def test_cycle_and_incomplete_other_branch(self) -> None:
        """DV-R06/08: report observed cycle despite unknown remaining graph."""
        result = self.validate(
            document("FR-001", "FR-002"), document("FR-002", "FR-001"),
            document("FR-003", "FR-004"), scope="partial",
        )
        self.assertEqual(self.codes(result), ["PARENT-CATEGORY"] * 2
                         + ["PARENT-CYCLE"])
        self.assertFalse(result.cycle_complete)
        self.assertFalse(result.complete)
        self.assertEqual(result.status, "nonconform")

    def test_complete_cycle_is_complete_violation(self) -> None:
        """DV-R06/08: graph evaluation can be complete and nonconforming."""
        result = self.validate(document("FR-001", "FR-002"),
                               document("FR-002", "FR-001"))
        self.assertEqual(self.codes(result), ["PARENT-CATEGORY"] * 2
                         + ["PARENT-CYCLE"])
        self.assertTrue(result.complete)
        self.assertTrue(result.cycle_complete)
        self.assertEqual(result.status, "nonconform")
        finding = result.findings[-1]
        self.assertEqual(finding.references, result.cycles[0].references)
        self.assertEqual([e.project_path for e in finding.evidence],
                         ["FR/FR-001.md", "FR/FR-002.md"])

    def test_cycle_excluded_target_provenance(self) -> None:
        """DV-R07: excluded framing evidence survives cycle aggregation."""
        result = self.validate(
            document("FR-001", "FR-002"), document("FR-002", "FR-001"),
            document("FR-002", path=FRAMING[0]),
        )
        finding = result.findings[-1]
        self.assertEqual(finding.rule_id, "DV-R06")
        self.assertEqual([e.role for e in finding.evidence],
                         ["reference", "reference", "excluded-target"])
        self.assertEqual(finding.evidence[-1].project_path, FRAMING[0])

    def test_reciprocal_dependencies_conform(self) -> None:
        """DV-R06: dependency cycles do not affect hierarchy validity."""
        result = self.validate(
            document("MR-001", dependencies=("MR-002",)),
            document("MR-002", dependencies=("MR-001",)),
        )
        self.assertTrue(result.complete)
        self.assertEqual(result.findings, ())

    def test_evidence_unicode_crlf(self) -> None:
        """DV-R07: original Unicode/CRLF metadata coordinates are retained."""
        text = metadata(FR_FIELDS + "dependsOn: [FR-018]\n")
        text = text.replace("Confronto OCR", "Città OCR").replace("\n", "\r\n")
        result = self.validate((FR_PATH, text))
        finding = next(f for f in result.findings if f.rule_id == "DV-R05")
        reference = finding.references[0]
        source_evidence = finding.evidence[0]
        self.assertEqual(source_evidence.span,
                         reference.relation.block.fence.span)
        span = source_evidence.span
        self.assertIn("Città OCR\r\n", text[span.start:span.end])
        self.assertEqual(source_evidence.source_id, "buffer:" + FR_PATH)

    def test_same_objects_and_order(self) -> None:
        """DV-R07: original reference instances are shared by all passes."""
        result = self.validate(
            document("FR-001", "FR-002", dependencies=("FR-001",)),
            document("FR-002", "FR-001"),
        )
        for reference, check in zip(result.resolution.references,
                                    result.constraints):
            self.assertIs(reference, check.reference)
        self.assertEqual(self.codes(result), ["PARENT-CATEGORY",
                                              "SELF-REFERENCE",
                                              "PARENT-CATEGORY",
                                              "PARENT-CYCLE"])
        for finding in result.findings:
            for ref in finding.references:
                self.assertTrue(any(
                    ref is original for original in result.resolution.references
                ))
        self.assertIs(result.findings[-1].references,
                      result.cycles[0].references)

    def test_immutable_result(self) -> None:
        """DV-R07: result, findings and evidence cannot be modified."""
        result = self.validate(document("FR-001", "MR-001"))
        with self.assertRaises(FrozenInstanceError):
            result.findings = ()
        with self.assertRaises(FrozenInstanceError):
            result.findings[0].code = "changed"
        with self.assertRaises(FrozenInstanceError):
            result.findings[0].evidence[0].project_path = "changed"

    def test_facade_runs_each_pass_once(self) -> None:
        """DV-R01/10: one resolution, one constraint and one cycle pass."""
        index = make_index(self.schema, document("FR-001", "MR-001"))
        with patch.object(
            relation_validation, "resolve_document_references",
            wraps=resolve_document_references,
        ) as resolve, patch.object(
            relation_validation, "check_reference_constraints",
            wraps=check_reference_constraints,
        ) as constraints, patch.object(
            relation_validation, "find_hierarchy_cycles",
            wraps=find_hierarchy_cycles,
        ) as cycles, patch(
            "ddta_documentation.structure_project.validate_project_structure",
            side_effect=AssertionError("structure validation"),
        ), patch("builtins.open", side_effect=AssertionError("I/O")):
            result = validate_project_relations(index, scope="complete")
        resolve.assert_called_once_with(index, scope="complete")
        constraints.assert_called_once_with(result.resolution)
        cycles.assert_called_once_with(result.resolution)

    def test_explicit_scope_required(self) -> None:
        """DV-R08: reject an omitted or unsupported coverage assertion."""
        index = make_index(self.schema)
        with self.assertRaises(TypeError):
            validate_project_relations(index)
        with self.assertRaises(ValueError):
            validate_project_relations(index, scope="all")


if __name__ == "__main__":
    unittest.main()
