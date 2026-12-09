"""Standalone verification of diagnostic classification, independent of ontology code."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from ddta_diagnostics import load_catalog, load_policy, classify


def configuration(severity: dict[str, str]) -> dict:
    """Return a caller-owned policy fixture."""
    return {"record": "diagnostic-policy", "id": "EXAMPLE", "version": 1, "severity": severity}


class DiagnosticToolTests(unittest.TestCase):
    def test_catalog_validation(self) -> None:
        """DG-CFG-01: valid code set; reject invalid shape, empty and duplicate codes."""
        self.assertEqual(load_catalog({"codes": ["A", "B"]}), frozenset({"A", "B"}))
        for invalid in ({}, {"codes": ["A", "A"]}, {"codes": [""]}, {"codes": [1]}, {"codes": "A"}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                load_catalog(invalid)

    def test_policy_validation(self) -> None:
        """DG-CFG-02: reject unknown codes, invalid severity and invalid metadata."""
        for invalid in (configuration({"B": "hint"}), configuration({"A": "bad"}),
                        {**configuration({}), "version": True}, {**configuration({}), "id": ""}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                load_policy(invalid, catalog={"A"})
        self.assertEqual(load_policy(configuration({}), catalog={"A"})["severity"], {})

    def test_file_and_duplicate_keys(self) -> None:
        """DG-CFG-03: validate actual file loading and duplicate rejection."""
        with TemporaryDirectory() as directory:
            path = Path(directory) / "catalog.yaml"
            with self.assertRaises(FileNotFoundError):
                load_catalog(path)
            path.write_text("codes: [A]\ncodes: [B]\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_catalog(path)
            path.write_text("codes: [A]\n", encoding="utf-8")
            self.assertEqual(load_catalog(path), frozenset({"A"}))

    def test_policy_switch(self) -> None:
        """DG-CLS-01, DG-CLS-03: severity changes independently of evidence."""
        finding = {"code": "A", "evidence": {"x": [1, 2]}, "subject": "urn:test:A"}
        evidence = deepcopy(finding)
        for level in ("hint", "information", "warning", "error"):
            policy = load_policy(configuration({"A": level}), catalog={"A"})
            result = classify(finding, policy)
            self.assertIs(result, finding)
            self.assertEqual(result["severity"], level)
            self.assertEqual({key: result[key] for key in evidence}, evidence)
            self.assertEqual(result["classificationStatus"], "classified")

    def test_missing_and_repair(self) -> None:
        """DG-CLS-02, DG-CLS-03: missing classification, explicit repair, unchanged evidence."""
        finding = {"code": "A", "evidence": {"count": 1}}
        evidence = finding["evidence"]
        result = classify(finding, load_policy(configuration({}), catalog={"A"}))
        self.assertEqual(result["severity"], "error")
        self.assertEqual(result["classificationStatus"], "missing")
        self.assertEqual(result["configurationError"]["code"], "DDTA-DIAG-MISSING-CLASSIFICATION")
        self.assertIn("A", result["configurationError"]["message"])
        classify(finding, load_policy(configuration({"A": "warning"}), catalog={"A"}))
        self.assertEqual(finding["severity"], "warning")
        self.assertNotIn("configurationError", finding)
        self.assertIs(finding["evidence"], evidence)

    def test_new_catalog(self) -> None:
        """DG-CFG-01, DG-CFG-02, DG-CLS-01: arbitrary independent engine vocabulary."""
        catalog = load_catalog({"codes": ["EXTERNAL-ENGINE-01"]})
        policy = load_policy(configuration({"EXTERNAL-ENGINE-01": "information"}), catalog=catalog)
        self.assertEqual(classify({"code": "EXTERNAL-ENGINE-01"}, policy)["severity"], "information")
