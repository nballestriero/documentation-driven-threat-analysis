"""External classification and original relational evidence (DV-R07–11)."""
from __future__ import annotations

import json
from pathlib import Path
import unittest
from unittest.mock import patch

from ddta_diagnostics import classify, load_catalog, load_policy
from ddta_documentation import (
    ProjectRelationsResult, classify_relation_findings, load_schema_file,
    validate_project_relations,
)

from test_relation_cycles import document, recursive_schema
from test_structure import GUIDE
from test_structure_project import FRAMING, make_index

CONFIG = Path(__file__).resolve().parents[1] / "diagnostics"


class RelationDiagnosticTests(unittest.TestCase):
    """Classify real violations without a second logical validator."""

    @classmethod
    def setUpClass(cls) -> None:
        """Load the selected policy and current guide."""
        cls.schema = load_schema_file(GUIDE)
        cls.catalog = load_catalog(CONFIG / "relations-catalog.yaml")
        cls.policy = load_policy(CONFIG / "relations-default-policy.yaml",
                                 catalog=cls.catalog)

    def validate(self, *sources: tuple[str, str]) -> ProjectRelationsResult:
        """Generate actual confirmed findings using the normative snapshot."""
        return validate_project_relations(make_index(self.schema, *sources),
                                          scope="complete")

    def test_exact_default_policy(self) -> None:
        """DV-R11: classify every registered relational code explicitly."""
        self.assertEqual(set(self.policy["severity"]), self.catalog)
        self.assertEqual(set(self.policy["severity"].values()), {"error"})
        self.assertEqual(len(self.catalog), 6)

    def test_catalog_disjoint_from_structure(self) -> None:
        """DV-R10/11: do not duplicate structural diagnostic codes."""
        structural = load_catalog(CONFIG / "catalog.yaml")
        self.assertTrue(self.catalog.isdisjoint(structural))

    def test_catalog_matches_real_findings(self) -> None:
        """DV-R11: genuine evidence produces each registered code."""
        duplicate_path, duplicate = document("MR-001")
        scenarios = [
            (document("FR-001", "MR-001"),),
            (document("FR-001", "MR-001"), document("MR-001"),
             document("MR-001", path="other.md")),
            (document("FR-001", "MR-001"),
             (duplicate_path, duplicate + document("MR-002")[1])),
            (document("FR-001", "MR-001"), document("MR-001")),
            (document("MR-001", dependencies=("MR-001",)),),
            (document("FR-001", "FR-002"), document("FR-002", "FR-001")),
        ]
        observed = set()
        for sources in scenarios:
            result = self.validate(*sources)
            observed.update(f.code for f in result.findings)
            records = classify_relation_findings(result.findings, self.policy)
            self.assertTrue(all(r["classificationStatus"] == "classified"
                                for r in records))
        self.assertEqual(observed, self.catalog)

    def test_json_transport_and_span(self) -> None:
        """DV-R07/11: serialization keeps actual source and target evidence."""
        result = self.validate(document("FR-001", "MR-001"),
                               document("MR-001"))
        finding = result.findings[0]
        record = classify_relation_findings(result.findings, self.policy)[0]
        self.assertEqual(json.loads(json.dumps(record)), record)
        self.assertEqual(record["ruleId"], finding.rule_id)
        self.assertEqual(record["code"], finding.code)
        self.assertEqual(record["message"], finding.message)
        self.assertEqual(record["field"], finding.field)
        self.assertEqual(record["severity"], "error")
        self.assertEqual(record["policy"], self.policy["id"])
        for observed, serialized in zip(finding.evidence, record["evidence"]):
            self.assertEqual(serialized, {
                "role": observed.role,
                "projectPath": observed.project_path,
                "sourceId": observed.source_id,
                "span": {"start": observed.span.start,
                         "end": observed.span.end},
                "identifier": observed.identifier,
                "field": observed.field,
                "blockIndex": observed.block_index,
                "itemIndex": observed.item_index,
                "targetId": observed.target_id,
                "effective": observed.effective,
            })
        for original, serialized in zip(finding.normative_origins,
                                        record["normativeOrigins"]):
            self.assertEqual(serialized, {
                "sourceId": original.source_id,
                "span": {"start": original.span.start,
                         "end": original.span.end},
            })

    def test_ambiguity_transport(self) -> None:
        """DV-R07: no competing target declaration is lost."""
        result = self.validate(
            document("MR-001", dependencies=("MR-002",)),
            document("MR-002"), document("MR-002", path="other.md"),
        )
        record = classify_relation_findings(result.findings, self.policy)[0]
        self.assertEqual([e["role"] for e in record["evidence"]],
                         ["reference", "target", "target"])
        self.assertEqual([e["identifier"] for e in record["evidence"]],
                         ["MR-001", "MR-002", "MR-002"])
        self.assertEqual(record["evidence"][0]["itemIndex"], 0)

    def test_non_effective_transport(self) -> None:
        """DV-R07: distinguish observed unusable metadata from absent text."""
        path, text = document("MR-002")
        result = self.validate(document("MR-001", dependencies=("MR-002",)),
                               (path, text + document("MR-003")[1]))
        record = classify_relation_findings(result.findings, self.policy)[0]
        self.assertEqual(record["code"], "DDTA-DOC-REFERENCE-NON-EFFECTIVE")
        self.assertFalse(record["evidence"][1]["effective"])
        self.assertEqual(record["evidence"][1]["identifier"], "MR-002")

    def test_excluded_target_transport(self) -> None:
        """DV-R07: expose excluded framing declarations with explicit roles."""
        result = self.validate(
            document("MR-001", dependencies=("MR-002",)),
            document("MR-002", path=FRAMING[0]),
        )
        record = classify_relation_findings(result.findings, self.policy)[0]
        self.assertEqual(record["code"], "DDTA-DOC-REFERENCE-MISSING")
        self.assertEqual(record["evidence"][1]["role"], "excluded-target")

    def test_cycle_single_finding_all_members(self) -> None:
        """DV-R06/11: one cycle finding contains each written member edge."""
        schema = recursive_schema(self.schema)
        result = validate_project_relations(make_index(
            schema, document("XX-0001", "XX-0002"),
            document("XX-0002", "XX-0003"), document("XX-0003", "XX-0001"),
        ), scope="complete")
        records = classify_relation_findings(result.findings, self.policy)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["code"], "DDTA-DOC-PARENT-CYCLE")
        self.assertEqual([e["identifier"] for e in records[0]["evidence"]],
                         ["XX-0001", "XX-0002", "XX-0003"])
        self.assertEqual([e["targetId"] for e in records[0]["evidence"]],
                         ["XX-0002", "XX-0003", "XX-0001"])

    def test_policy_independent_of_logical_status(self) -> None:
        """DV-R11: policy changes severity, not recognition or coverage."""
        result = self.validate(document("MR-001", dependencies=("MR-002",)))
        alternate = load_policy({
            "record": "diagnostic-policy", "id": "EXPERIMENTAL", "version": 1,
            "severity": {result.findings[0].code: "warning"},
        }, catalog=self.catalog)
        record = classify_relation_findings(result.findings, alternate)[0]
        self.assertEqual(record["severity"], "warning")
        self.assertEqual(record["policy"], "EXPERIMENTAL")
        self.assertEqual(result.status, "nonconform")
        self.assertTrue(result.complete)
        self.assertFalse(hasattr(result.findings[0], "severity"))

    def test_missing_policy_classification(self) -> None:
        """DG-CLS-02: delegate missing classifications to the service."""
        result = self.validate(document("FR-001", "MR-001"))
        alternate = load_policy({
            "record": "diagnostic-policy", "id": "EMPTY", "version": 1,
            "severity": {},
        }, catalog=self.catalog)
        first = classify_relation_findings(result.findings, alternate)[0]
        second = classify_relation_findings(result.findings, self.policy)[0]
        self.assertEqual(first["classificationStatus"], "missing")
        self.assertEqual(first["configurationError"]["code"],
                         "DDTA-DIAG-MISSING-CLASSIFICATION")
        self.assertEqual(first["code"], second["code"])
        self.assertNotIn("configurationError", second)
        self.assertEqual(first["evidence"], second["evidence"])

    def test_transport_detached(self) -> None:
        """DV-R07/11: transport mutation cannot change frozen evidence."""
        result = self.validate(document("FR-001", "MR-001"))
        first = classify_relation_findings(result.findings, self.policy)[0]
        first["evidence"][0]["span"]["start"] = -1
        first["normativeOrigins"][0]["sourceId"] = "changed"
        second = classify_relation_findings(result.findings, self.policy)[0]
        self.assertNotEqual(first, second)
        self.assertEqual(second["evidence"][0]["span"]["start"],
                         result.findings[0].evidence[0].span.start)

    def test_incomplete_scope_no_invented_diagnostic(self) -> None:
        """DV-R08/11: incompleteness alone is not a classified violation."""
        result = validate_project_relations(make_index(
            self.schema, document("FR-001", "DEC-001-FUN"),
        ), scope="partial")
        self.assertEqual(result.status, "not-evaluable")
        self.assertEqual(classify_relation_findings(result.findings,
                                                    self.policy), ())

    def test_only_common_classification(self) -> None:
        """DG-CLS-01: delegate each finding and preserve canonical order."""
        result = self.validate(document("FR-001", "FR-002"),
                               document("FR-002", "FR-001"))
        with patch("ddta_documentation.relation_diagnostics.classify",
                   wraps=classify) as common, patch(
            "builtins.open", side_effect=AssertionError("policy I/O"),
        ):
            records = classify_relation_findings(iter(result.findings),
                                                self.policy)
        self.assertEqual(common.call_count, len(result.findings))
        self.assertEqual([r["code"] for r in records],
                         [f.code for f in result.findings])

    def test_unknown_policy_code_rejected(self) -> None:
        """DG-CFG-03: reject a code outside the selected catalog."""
        with self.assertRaises(ValueError):
            load_policy({
                "record": "diagnostic-policy", "id": "INVALID", "version": 1,
                "severity": {"DDTA-DOC-ID-FORMAT": "warning"},
            }, catalog=self.catalog)


if __name__ == "__main__":
    unittest.main()
