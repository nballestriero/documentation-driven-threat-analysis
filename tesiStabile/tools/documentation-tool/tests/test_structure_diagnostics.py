"""Diagnostic catalog, policy and evidence adaptation (DV-S11/12)."""
from __future__ import annotations

import json
from pathlib import Path
import unittest
from unittest.mock import patch

from ddta_diagnostics import classify, load_catalog, load_policy
from ddta_documentation import (
    classify_structure_findings, load_schema_document, load_schema_file,
    validate_project_structure,
)
from ddta_markdown import parse_text

from test_structure import FR_BODY, FR_FIELDS, FR_PATH, GUIDE, MR_FIELDS, metadata
from test_structure_project import FR, FRAMING, decision, make_index

CONFIG = Path(__file__).resolve().parents[1] / "diagnostics"


class DiagnosticTests(unittest.TestCase):
    """Classify actual structural findings without altering logical outcomes."""

    @classmethod
    def setUpClass(cls) -> None:
        """Load the selected external policy and a real normative snapshot."""
        cls.schema = load_schema_file(GUIDE)
        cls.catalog = load_catalog(CONFIG / "catalog.yaml")
        cls.policy = load_policy(CONFIG / "default-policy.yaml",
                                 catalog=cls.catalog)

    def test_default_policy_complete(self) -> None:
        """DV-S11: the supplied policy covers precisely the catalog."""
        self.assertEqual(set(self.policy["severity"]), self.catalog)
        self.assertEqual(set(self.policy["severity"].values()), {"error"})

    def test_classification_json_ready(self) -> None:
        """DV-S11: retain the original evidence and normative provenance."""
        index = make_index(self.schema, FRAMING, (FR_PATH, FR), ("other.md", FR))
        result = validate_project_structure(index, scope="complete")
        finding = next(f for f in result.findings if f.rule_id == "DV-S05")
        diagnostics = classify_structure_findings((finding,), self.policy)
        self.assertEqual(json.loads(json.dumps(diagnostics[0])), diagnostics[0])
        diagnostic = diagnostics[0]
        self.assertEqual(diagnostic["code"], finding.code)
        self.assertEqual(diagnostic["ruleId"], finding.rule_id)
        self.assertEqual(diagnostic["field"], finding.field)
        self.assertEqual(diagnostic["message"], finding.message)
        self.assertEqual(diagnostic["severity"], "error")
        self.assertEqual(diagnostic["classificationStatus"], "classified")
        self.assertEqual(diagnostic["policy"], self.policy["id"])
        for original, serialized in zip(finding.evidence, diagnostic["evidence"]):
            self.assertEqual(serialized, {
                "projectPath": original.project_path,
                "sourceId": original.source_id,
                "span": {"start": original.span.start, "end": original.span.end},
            })
        for original, serialized in zip(finding.normative_origins,
                                        diagnostic["normativeOrigins"]):
            self.assertEqual(serialized, {
                "sourceId": original.source_id,
                "span": {"start": original.span.start, "end": original.span.end},
            })

    def test_select_different_policy(self) -> None:
        """DV-S11: modify severity independently from recognition."""
        result = validate_project_structure(make_index(self.schema),
                                            scope="complete")
        policy = load_policy({
            "record": "diagnostic-policy", "id": "EXPERIMENTAL", "version": 1,
            "severity": {result.findings[0].code: "warning"},
        }, catalog=self.catalog)
        records = classify_structure_findings(result.findings, policy)
        self.assertEqual(records[0]["severity"], "warning")
        self.assertEqual(records[0]["policy"], "EXPERIMENTAL")
        self.assertEqual(result.status, "nonconform")
        self.assertFalse(hasattr(result.findings[0], "severity"))

    def test_missing_classification(self) -> None:
        """DG-CLS-02: delegate missing classifications to the common service."""
        result = validate_project_structure(make_index(self.schema),
                                            scope="complete")
        policy = load_policy({
            "record": "diagnostic-policy", "id": "EMPTY", "version": 1,
            "severity": {},
        }, catalog=self.catalog)
        record = classify_structure_findings(result.findings, policy)[0]
        self.assertEqual(record["severity"], "error")
        self.assertEqual(record["classificationStatus"], "missing")
        self.assertEqual(record["configurationError"]["code"],
                         "DDTA-DIAG-MISSING-CLASSIFICATION")
        self.assertIn(result.findings[0].code,
                      record["configurationError"]["message"])
        self.assertEqual(record["code"], result.findings[0].code)

    def test_reclassify_fresh_records(self) -> None:
        """DV-S11: an independent policy selection leaves no stale metadata."""
        result = validate_project_structure(make_index(self.schema),
                                            scope="complete")
        missing = load_policy({
            "record": "diagnostic-policy", "id": "EMPTY", "version": 1,
            "severity": {},
        }, catalog=self.catalog)
        first = classify_structure_findings(result.findings, missing)[0]
        second = classify_structure_findings(result.findings, self.policy)[0]
        self.assertIn("configurationError", first)
        self.assertNotIn("configurationError", second)
        self.assertEqual(first["evidence"], second["evidence"])

    def test_path_only_evidence(self) -> None:
        """DV-S11: absence has a logical path but no fabricated coordinates."""
        result = validate_project_structure(make_index(self.schema),
                                            scope="complete")
        record = classify_structure_findings(result.findings, self.policy)[0]
        self.assertEqual(record["evidence"], [
            {"projectPath": FRAMING[0], "sourceId": None, "span": None},
        ])

    def test_detached_output(self) -> None:
        """DV-S11: mutating transport records cannot mutate the snapshot."""
        index = make_index(self.schema, FRAMING, (FR_PATH, FR), ("other.md", FR))
        result = validate_project_structure(index, scope="complete")
        records = classify_structure_findings(result.findings, self.policy)
        records[0]["evidence"][0]["projectPath"] = "changed"
        records[0]["normativeOrigins"][0]["span"]["start"] = -1
        new_records = classify_structure_findings(result.findings, self.policy)
        self.assertNotEqual(records, new_records)
        self.assertEqual(new_records[0]["evidence"][0]["projectPath"],
                         result.findings[0].evidence[0].project_path)
        self.assertEqual(result, validate_project_structure(index,
                                                            scope="complete"))

    def test_no_diagnostic_for_incomplete_check(self) -> None:
        """DV-S12: incompleteness does not fabricate a semantic finding."""
        result = validate_project_structure(make_index(self.schema, (FR_PATH, FR)),
                                            scope="partial")
        self.assertFalse(result.complete)
        self.assertEqual(classify_structure_findings(result.findings,
                                                     self.policy), ())

    def test_classification_uses_common_service(self) -> None:
        """DG-CLS-01: delegate rather than implement a second classifier."""
        result = validate_project_structure(make_index(self.schema),
                                            scope="complete")
        with patch("ddta_documentation.structure_diagnostics.classify",
                   wraps=classify) as common, patch(
            "builtins.open", side_effect=AssertionError("policy I/O"),
        ):
            classify_structure_findings(result.findings, self.policy)
        self.assertEqual(common.call_count, len(result.findings))

    def test_output_order(self) -> None:
        """DV-S11: output order matches local and global finding order."""
        result = validate_project_structure(make_index(
            self.schema, (FR_PATH, FR), ("other.md", FR),
        ), scope="complete")
        records = classify_structure_findings(iter(result.findings), self.policy)
        self.assertEqual([r["code"] for r in records],
                         [f.code for f in result.findings])

    def test_unknown_policy_code_rejected(self) -> None:
        """DG-CFG-03: use the common catalog validation path."""
        with self.assertRaises(ValueError):
            load_policy({
                "record": "diagnostic-policy", "id": "INVALID", "version": 1,
                "severity": {"UNREGISTERED": "warning"},
            }, catalog=self.catalog)

    def test_catalog_matches_observed_codes(self) -> None:
        """DV-S11: exercise every registered code via actual source fixtures."""
        scenarios = [
            (FRAMING, (FR_PATH, FR), ("other.md", FR)),
            (FRAMING, (FR_PATH, FR.replace("FR-018", "nonsense"))),
            (FRAMING, (FR_PATH, FR + metadata(FR_FIELDS))),
            (FRAMING, (FR_PATH, metadata("id: FR-018\n") + FR_BODY)),
            (FRAMING, ("MR/MR-002.md", metadata(MR_FIELDS +
                                               "parent: FR-018\n"))),
            (FRAMING, (FR_PATH, FR.replace("status: approved", "status: ["))),
            (FRAMING, (FR_PATH, FR_BODY)),
            (FRAMING, (FR_PATH, "> ```yaml ddta-document\n> id: FR-018\n> ```\n")),
            (FRAMING, (FR_PATH, "# Before\n\n" + FR)),
            (FRAMING, (FR_PATH, metadata(FR_FIELDS.replace("approved", "18")))),
            (FRAMING, (FR_PATH, "```yaml ddta-document\nid: FR-018\n")),
            (FRAMING, (FR_PATH, metadata(FR_FIELDS + "extra: true\n"))),
            (FRAMING, (FR_PATH, metadata(FR_FIELDS.replace("approved", "bad")))),
            (FRAMING, ("sub/PROJECT_FRAMING.md", "Text")),
            (),
            (("sub/PROJECT_FRAMING.md", "Text"),),
            (FRAMING, (FR_PATH, metadata(FR_FIELDS +
                                         "dependsOn: [FR-019, FR-019, bad]\n"))),
            (FRAMING, (FR_PATH, FR + "\n## Requirement\n")),
            (FRAMING, (FR_PATH, FR.replace("## Requirement", "## Unknown"))),
            (FRAMING, decision("DEC-004-FUN"), decision("DEC-004-SEC")),
            (FRAMING, (FR_PATH, FR + "\n# Another\n")),
            (FRAMING, (FR_PATH, FR.replace("# Confronto OCR", "# Other"))),
            (FRAMING, (FR_PATH, FR.replace("# Confronto OCR\n", ""))),
            (FRAMING, (FR_PATH, metadata(FR_FIELDS) + "Text.\n\n" + FR_BODY)),
            ((FRAMING[0], "```turtle\ntext\n```\n"),),
            (FRAMING, (FR_PATH, FR + "\n```turtle other\ntext\n```\n")),
            (FRAMING, (FR_PATH, FR + "\n> ```turtle\n> text\n> ```\n")),
            (FRAMING, (FR_PATH, FR + "\n```turtle\ntext\n")),
            (FRAMING, (FR_PATH, FR + "- V01: Repeated.\n")),
            (FRAMING, (FR_PATH, FR.replace("V01", "V00"))),
            (FRAMING, (FR_PATH, FR.replace("condizione.", ""))),
        ]
        observed = set()
        for sources in scenarios:
            result = validate_project_structure(
                make_index(self.schema, *sources), scope="complete",
            )
            observed.update(f.code for f in result.findings)
            classified = classify_structure_findings(result.findings, self.policy)
            self.assertTrue(all(r["classificationStatus"] == "classified"
                                for r in classified))
        block = next(b for b in self.schema.document.fenced_blocks
                     if b.info == "yaml ddta-document-schema"
                     and "category: FR\n" in b.content)
        text = self.schema.document.source.replace("\r\n", "\n")
        edited = block.content.replace("ontology:\n  allowed: true\n  required: false",
                                       "ontology:\n  allowed: true\n  required: true")
        schema = load_schema_document(parse_text(
            text.replace(block.content, edited, 1),
        ))
        required = validate_project_structure(
            make_index(schema, FRAMING, (FR_PATH, FR)), scope="complete",
        )
        observed.update(f.code for f in required.findings)
        self.assertEqual(observed, self.catalog)


if __name__ == "__main__":
    unittest.main()
