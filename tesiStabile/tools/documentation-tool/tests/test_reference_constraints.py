"""Contract-driven reference checks (DV-R04–05, DV-R07–10)."""
from __future__ import annotations

from dataclasses import FrozenInstanceError
import unittest
from unittest.mock import patch

from ddta_documentation import (
    DocumentIndex, DocumentSchemaSnapshot, DocumentSourceFailure,
    ReferenceConstraintCheck,
    ReferenceScope, check_reference_constraints, load_schema_document,
    load_schema_file, resolve_document_references,
)
from ddta_markdown import parse_text

from test_structure import (
    FR_BODY, FR_FIELDS, FR_PATH, GUIDE, MR_FIELDS, metadata,
)
from test_structure_project import FR, FRAMING, MR, decision, make_index


class ReferenceConstraintTests(unittest.TestCase):
    """Observe rule outcomes independently of resolution and structure."""

    @classmethod
    def setUpClass(cls) -> None:
        """Use the current normative guide, not a second production schema."""
        cls.schema = load_schema_file(GUIDE)

    def check(
        self, *sources: tuple[str, str], scope: ReferenceScope = "complete",
        failures: tuple[DocumentSourceFailure, ...] = (),
        schema: DocumentSchemaSnapshot | None = None,
    ) -> tuple[ReferenceConstraintCheck, ...]:
        """Resolve once and apply the separate constraint pass."""
        index = make_index(schema or self.schema, *sources, failures=failures)
        return check_reference_constraints(resolve_document_references(
            index, scope=scope,
        ))

    @staticmethod
    def for_source(
        checks: tuple[ReferenceConstraintCheck, ...], path: str,
    ) -> tuple[ReferenceConstraintCheck, ...]:
        """Select observations from one logical source path."""
        return tuple(item for item in checks
                     if item.reference.relation.source.project_path == path)

    def fr_parent(
        self, parent: str, *sources: tuple[str, str],
        scope: ReferenceScope = "complete",
        failures: tuple[DocumentSourceFailure, ...] = (),
        schema: DocumentSchemaSnapshot | None = None,
    ) -> ReferenceConstraintCheck:
        """Exercise one FR parent while retaining resolution evidence."""
        text = FR.replace("parent: DEC-004-FUN", f"parent: {parent}")
        checks = self.check((FR_PATH, text), *sources, scope=scope,
                            failures=failures, schema=schema)
        return self.for_source(checks, FR_PATH)[0]

    def test_allowed_hierarchy(self) -> None:
        """DV-R04: the declared chain MR–DEC–FR–SR is accepted."""
        sr = FR.replace("FR-018", "SR-018").replace("DEC-004-FUN", "FR-018")
        checks = self.check(FRAMING, ("MR/MR-002.md", MR),
                            decision("DEC-004-FUN"), (FR_PATH, FR),
                            ("SR/SR-018.md", sr))
        self.assertEqual(len(checks), 3)
        self.assertTrue(all(c.parent_category == "conform" and
                            c.self_reference == "conform" for c in checks))

    def test_security_decision_parent(self) -> None:
        """DV-R04: both DEC suffixes denote the same declared category."""
        item = self.fr_parent("DEC-004-SEC", decision("DEC-004-SEC"))
        self.assertEqual(item.parent_category, "conform")

    def test_incompatible_parent(self) -> None:
        """DV-R04: a resolved MR is not an allowed parent of an FR."""
        item = self.fr_parent("MR-002", ("MR/MR-002.md", MR))
        self.assertEqual(item.reference.status, "resolved")
        self.assertEqual(item.parent_category, "nonconform")
        self.assertEqual(item.self_reference, "conform")
        source = item.reference.relation.source
        self.assertEqual(source.declared_type.parent.categories, ("DEC",))
        self.assertEqual(item.reference.target.document.declared_type.category,
                         "MR")

    def test_wrong_parent_for_decision(self) -> None:
        """DV-R04: the check is applied to every eligible source category."""
        path, text = decision("DEC-004-FUN")
        checks = self.check((path, text.replace("parent: MR-002",
                                               "parent: FR-018")),
                            (FR_PATH, FR))
        item = self.for_source(checks, path)[0]
        self.assertEqual(item.parent_category, "nonconform")

    def test_no_guess_from_target_location(self) -> None:
        """DV-R04: use declared category, not directory or filename."""
        item = self.fr_parent("MR-002", ("DEC/DEC-004-FUN.md", MR))
        self.assertEqual(item.parent_category, "nonconform")
        self.assertEqual(item.reference.target.document.filename_type.category,
                         "DEC")

    def test_misplaced_valid_parent(self) -> None:
        """DV-R10: path violations do not block independently usable facts."""
        _, text = decision("DEC-004-FUN")
        item = self.fr_parent("DEC-004-FUN", ("MR/MR-002.md", text))
        self.assertEqual(item.parent_category, "conform")

    def test_wrong_source_location(self) -> None:
        """DV-R04: source constraints use declared rather than path type."""
        path = "MR/MR-001.md"
        checks = self.check((path, FR), decision("DEC-004-FUN"))
        self.assertEqual(self.for_source(checks, path)[0].parent_category,
                         "conform")

    def test_missing_incompatible_identifier(self) -> None:
        """DV-R04: do not infer a target category from an absent document."""
        item = self.fr_parent("MR-002")
        self.assertEqual(item.reference.status, "missing")
        self.assertEqual(item.parent_category, "not-evaluable")
        self.assertEqual(item.self_reference, "conform")

    def test_missing_in_partial_scope(self) -> None:
        """DV-R08: absence from a selection does not prove a violation."""
        item = self.fr_parent("MR-002", scope="partial")
        self.assertEqual(item.reference.status, "not-evaluable")
        self.assertEqual(item.parent_category, "not-evaluable")
        self.assertEqual(item.self_reference, "conform")

    def test_ambiguous_parent(self) -> None:
        """DV-R04: do not select even a known-pattern competing target."""
        item = self.fr_parent("MR-002", ("MR/MR-002.md", MR), ("other.md", MR))
        self.assertEqual(item.reference.status, "ambiguous")
        self.assertEqual(item.parent_category, "not-evaluable")
        self.assertEqual(len(item.reference.target.occurrences), 2)

    def test_non_effective_parent(self) -> None:
        """DV-R04: disputed metadata cannot establish a usable parent."""
        other = MR + metadata(MR_FIELDS.replace("MR-002", "MR-003"))
        item = self.fr_parent("MR-002", ("MR/MR-002.md", other))
        self.assertEqual(item.reference.status, "non-effective")
        self.assertEqual(item.parent_category, "not-evaluable")
        self.assertEqual(item.self_reference, "conform")

    def test_partial_wrong_parent_retained(self) -> None:
        """DV-R08: partial coverage does not erase a wrong parent."""
        item = self.fr_parent("MR-002", ("MR/MR-002.md", MR), scope="partial")
        self.assertEqual(item.reference.status, "resolved")
        self.assertEqual(item.parent_category, "nonconform")

    def test_failure_does_not_hide_wrong_parent(self) -> None:
        """DV-R08: unrelated source failures retain observed violations."""
        failure = DocumentSourceFailure("unreadable.md", "io", "failed")
        item = self.fr_parent("MR-002", ("MR/MR-002.md", MR),
                              failures=(failure,))
        self.assertEqual(item.parent_category, "nonconform")
        self.assertEqual(item.reference.target.source_failures, (failure,))

    def test_self_parent_two_independent_rules(self) -> None:
        """DV-R04/05: a resolved self-parent can violate both constraints."""
        item = self.fr_parent("FR-018")
        self.assertEqual(item.reference.status, "resolved")
        self.assertEqual(item.parent_category, "nonconform")
        self.assertEqual(item.self_reference, "nonconform")
        self.assertIs(item.reference.target.document,
                      item.reference.relation.source)

    def test_self_parent_partial(self) -> None:
        """DV-R05/08: an explicit self-parent is forbidden in a selection."""
        item = self.fr_parent("FR-018", scope="partial")
        self.assertEqual(item.self_reference, "nonconform")

    def test_self_parent_ambiguous_target(self) -> None:
        """DV-R05: written ID equality does not choose a competing record."""
        item = self.fr_parent("FR-018", ("duplicate.md", FR))
        self.assertEqual(item.reference.status, "ambiguous")
        self.assertEqual(item.parent_category, "not-evaluable")
        self.assertEqual(item.self_reference, "nonconform")
        self.assertIsNone(item.reference.target.document)

    def test_self_dependency(self) -> None:
        """DV-R05: dependsOn forbids references to the written source ID."""
        text = metadata(FR_FIELDS + "dependsOn: [FR-018]\n") + FR_BODY
        checks = self.check((FR_PATH, text))
        item = checks[1]
        self.assertEqual(item.reference.relation.kind, "dependsOn")
        self.assertEqual(item.reference.status, "resolved")
        self.assertEqual(item.parent_category, "not-applicable")
        self.assertEqual(item.self_reference, "nonconform")

    def test_self_dependency_with_duplicate_identity(self) -> None:
        """DV-R05: ambiguity cannot erase the written self dependency."""
        text = metadata(FR_FIELDS + "dependsOn: [FR-018]\n") + FR_BODY
        item = self.for_source(self.check((FR_PATH, text),
                                         ("duplicate.md", FR)), FR_PATH)[1]
        self.assertEqual(item.reference.status, "ambiguous")
        self.assertEqual(item.self_reference, "nonconform")

    def test_sequence_key_is_not_identity(self) -> None:
        """DV-R05: a shared sequence key is not a shared identity."""
        path, text = decision("DEC-004-FUN")
        text = text.replace("parent: MR-002",
                            "parent: MR-002\ndependsOn: [DEC-004-SEC]")
        checks = self.check((path, text), decision("DEC-004-SEC"))
        item = self.for_source(checks, path)[1]
        self.assertEqual(item.reference.status, "resolved")
        self.assertEqual(item.self_reference, "conform")

    def test_depends_on_any_ordinary_category(self) -> None:
        """DV-R04: a dependency does not inherit the parent restriction."""
        text = metadata(FR_FIELDS + "dependsOn: [MR-002, FR-019, SR-001]\n")
        sr = FR.replace("FR-018", "SR-001").replace("DEC-004-FUN", "FR-018")
        checks = self.check((FR_PATH, text), ("MR/MR-002.md", MR),
                            ("FR/FR-019.md", FR.replace("FR-018", "FR-019")),
                            ("SR/SR-001.md", sr))
        deps = self.for_source(checks, FR_PATH)[1:]
        self.assertEqual(len(deps), 3)
        self.assertTrue(all(c.reference.status == "resolved" and
                            c.parent_category == "not-applicable" and
                            c.self_reference == "conform" for c in deps))

    def test_depends_on_missing(self) -> None:
        """DV-R04: missing dependency is a resolution outcome, not category."""
        text = metadata(FR_FIELDS + "dependsOn: [MR-002]\n")
        item = self.check((FR_PATH, text))[1]
        self.assertEqual(item.reference.status, "missing")
        self.assertEqual(item.parent_category, "not-applicable")
        self.assertEqual(item.self_reference, "conform")

    def test_reciprocal_dependencies(self) -> None:
        """DV-R06: dependency cycles are not individual self references."""
        a = metadata(MR_FIELDS + "dependsOn: [MR-003]\n")
        b = metadata(MR_FIELDS.replace("MR-002", "MR-003")
                     + "dependsOn: [MR-002]\n")
        checks = self.check(("MR/MR-002.md", a), ("MR/MR-003.md", b))
        self.assertEqual(len(checks), 2)
        self.assertTrue(all(c.self_reference == "conform" and
                            c.parent_category == "not-applicable"
                            for c in checks))

    def test_forbidden_parent_not_rechecked(self) -> None:
        """DV-R02: structural inadmissibility is not a relation violation."""
        text = metadata(MR_FIELDS + "parent: MR-002\n")
        item = self.check(("MR/MR-002.md", text))[0]
        self.assertEqual(item.reference.status, "not-applicable")
        self.assertEqual(item.parent_category, "not-applicable")
        self.assertEqual(item.self_reference, "not-applicable")

    def test_invalid_target_not_rechecked(self) -> None:
        """DV-R02: format is a structural, not compatibility, constraint."""
        item = self.fr_parent("invalid")
        self.assertEqual(item.reference.status, "not-applicable")
        self.assertEqual(item.parent_category, "not-applicable")
        self.assertEqual(item.self_reference, "not-applicable")

    def test_invalid_dependency_not_rechecked(self) -> None:
        """DV-R02: invalid written dependency is not declared conforming."""
        item = self.check((FR_PATH, metadata(
            FR_FIELDS + "dependsOn: [invalid]\n",
        )))[1]
        self.assertEqual(item.self_reference, "not-applicable")

    def test_project_framing_source_not_rechecked(self) -> None:
        """DV-R02/04: illegal framing declarations are structurally owned."""
        item = self.check((FRAMING[0], FR))[0]
        self.assertEqual(item.parent_category, "not-applicable")
        self.assertEqual(item.self_reference, "not-applicable")

    def test_project_framing_target_not_selected(self) -> None:
        """DV-R04: a framing identity cannot establish compatibility."""
        _, text = decision("DEC-004-FUN")
        item = self.fr_parent("DEC-004-FUN", (FRAMING[0], text))
        self.assertEqual(item.reference.status, "missing")
        self.assertEqual(item.parent_category, "not-evaluable")
        self.assertEqual(len(item.reference.excluded_targets), 1)

    def test_competing_source_mappings(self) -> None:
        """DV-R02: never presume one source ID from multiple fences."""
        text = FR.replace("DEC-004-FUN", "FR-018")
        checks = self.check((FR_PATH, text + text))
        self.assertEqual(len(checks), 2)
        self.assertTrue(all(
            c.parent_category == "not-evaluable"
            and c.self_reference == "not-evaluable" for c in checks
        ))

    def test_source_without_declared_category(self) -> None:
        """DV-R02: a path or malformed ID cannot establish self-identity."""
        text = FR.replace("FR-018", "wrong").replace("DEC-004-FUN", "wrong")
        item = self.check((FR_PATH, text))[0]
        self.assertEqual(item.reference.status, "not-evaluable")
        self.assertEqual(item.parent_category, "not-evaluable")
        self.assertEqual(item.self_reference, "not-evaluable")

    def test_mixed_dependency_list(self) -> None:
        """DV-R02/05/07: observed strings keep their written indices."""
        text = metadata(
            FR_FIELDS + "dependsOn: [FR-018, false, junk, FR-018]\n",
        )
        deps = self.check((FR_PATH, text))[1:]
        self.assertEqual([c.reference.relation.item_index for c in deps],
                         [0, 2, 3])
        self.assertEqual([c.self_reference for c in deps],
                         ["nonconform", "not-applicable", "nonconform"])

    def test_changed_parent_contract(self) -> None:
        """DV-R09: a changed declaration changes outcomes without code."""
        text = self.schema.document.source.replace(
            "    categories:\r\n    - DEC\r\n",
            "    categories:\r\n    - MR\r\n",
        ).replace("    categories:\n    - DEC\n",
                  "    categories:\n    - MR\n")
        self.assertNotEqual(text, self.schema.document.source)
        schema = load_schema_document(parse_text(text))
        item = self.fr_parent("MR-002", ("MR/MR-002.md", MR), schema=schema)
        self.assertEqual(item.parent_category, "conform")
        item = self.fr_parent("DEC-004-FUN", decision("DEC-004-FUN"),
                              schema=schema)
        self.assertEqual(item.parent_category, "nonconform")

    def test_new_category_and_recursive_alternative(self) -> None:
        """DV-R09: synthetic categories and additional allowed parents work."""
        block = next(b for b in self.schema.document.fenced_blocks
                     if b.info == "yaml ddta-document-schema"
                     and "category: FR\n" in b.content)
        extra = (block.content.replace("category: FR", "category: XX")
                 .replace("^FR-", "^XX-")
                 .replace("directory: FR", "directory: XX")
                 .replace("    - DEC\n", "    - DEC\n    - XX\n"))
        schema = load_schema_document(parse_text(
            self.schema.document.source + "\n```yaml ddta-document-schema\n"
            + extra + "```\n",
        ))
        a = FR.replace("FR-018", "XX-018").replace("DEC-004-FUN", "XX-019")
        b = FR.replace("FR-018", "XX-019")
        checks = self.check(("XX/XX-018.md", a), ("XX/XX-019.md", b),
                            decision("DEC-004-FUN"), schema=schema)
        item = self.for_source(checks, "XX/XX-018.md")[0]
        self.assertEqual(item.parent_category, "conform")
        self.assertEqual(item.self_reference, "conform")
        self.assertEqual(item.reference.target.document.declared_type.category,
                         "XX")
        self_check = self.check(
            ("XX/XX-018.md", a.replace("XX-019", "XX-018")), schema=schema,
        )[0]
        self.assertEqual(self_check.parent_category, "conform")
        self.assertEqual(self_check.self_reference, "nonconform")

    def test_parent_cycle_detection_deferred(self) -> None:
        """DV-R06: these two rules do not perform graph traversal."""
        a = FR.replace("DEC-004-FUN", "FR-019")
        b = FR.replace("FR-018", "FR-019").replace("DEC-004-FUN", "FR-018")
        checks = self.check((FR_PATH, a), ("FR/FR-019.md", b))
        self.assertTrue(all(c.parent_category == "nonconform" and
                            c.self_reference == "conform" for c in checks))

    def test_original_object_and_normative_provenance(self) -> None:
        """DV-R07: source, target and guide evidence are not reconstructed."""
        index = make_index(self.schema,
                           (FR_PATH, FR.replace("DEC-004-FUN", "MR-002")),
                           ("MR/MR-002.md", MR))
        result = resolve_document_references(index, scope="complete")
        item = check_reference_constraints(result)[0]
        self.assertIs(item.reference, result.references[0])
        self.assertIs(item.reference.relation, index.relations[0])
        source_type = item.reference.relation.source.declared_type
        target_type = item.reference.target.document.declared_type
        self.assertIs(source_type, self.schema.categories["FR"])
        self.assertIs(target_type, self.schema.categories["MR"])
        origin = source_type.origin
        self.assertIn("category: FR", self.schema.document.source[
            origin.span.start:origin.span.end])

    def test_no_reacquisition_or_resolution(self) -> None:
        """DV-R01/10: use supplied evidence without a new parse or lookup."""
        index = make_index(self.schema, (FR_PATH, FR), decision("DEC-004-FUN"))
        result = resolve_document_references(index, scope="complete")
        with patch("builtins.open", side_effect=AssertionError("I/O")), patch(
            "ddta_documentation.relations.resolve_document_references",
            side_effect=AssertionError("second resolution"),
        ), patch.object(
            DocumentIndex, "resolve_identifier",
            side_effect=AssertionError("lookup"),
        ), patch.object(
            DocumentSchemaSnapshot, "category_for_id",
            side_effect=AssertionError("second category resolution"),
        ), patch("ddta_documentation.structure.validate_document_structure",
                 side_effect=AssertionError("structure validator")):
            checks = check_reference_constraints(result)
        self.assertEqual(len(checks), len(result.references))

    def test_empty_result(self) -> None:
        """DV-R04/05: an empty source set creates no relation checks."""
        self.assertEqual(self.check(), ())

    def test_preserve_order_and_immutability(self) -> None:
        """DV-R07: immutable checks retain exact occurrence order."""
        text = metadata(FR_FIELDS + "dependsOn: [MR-002, FR-018, MR-002]\n")
        index = make_index(self.schema, (FR_PATH, text), ("MR/MR-002.md", MR))
        result = resolve_document_references(index, scope="complete")
        checks = check_reference_constraints(result)
        self.assertIsInstance(checks, tuple)
        for check, reference in zip(checks, result.references):
            self.assertIs(check.reference, reference)
        with self.assertRaises(FrozenInstanceError):
            checks[0].parent_category = "nonconform"
        self.assertEqual(checks, check_reference_constraints(result))


if __name__ == "__main__":
    unittest.main()
