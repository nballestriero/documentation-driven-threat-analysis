"""Verify the common evidence envelope independently of any engine."""
from copy import deepcopy
import unittest
from ddta_diagnostics import validate_evidence, classify, load_policy


class EvidenceTests(unittest.TestCase):
    def test_valid(self) -> None:
        """DG-EVD-01/02/03/04/05: preserve term types, graph and roles."""
        subject = {"kind": "iri", "value": "urn:example:s"}
        literal = {"kind": "literal", "value": "01", "datatype": "urn:datatype:integer", "language": None}
        items = [
            {"kind": "resource", "graph": "project", "subject": subject},
            {"kind": "triple", "graph": "knowledge", "subject": subject,
             "predicate": "urn:example:p", "object": literal, "focus": "object", "role": "context"},
            {"kind": "missing", "graph": "project", "subject": subject,
             "predicate": "urn:example:p"},
        ]
        before = deepcopy(items)
        for item in items:
            self.assertIs(validate_evidence(item), item)
        self.assertEqual(items, before)

    def test_invalid(self) -> None:
        """DG-EVD-01/02: reject missing terms and fabricated source positions."""
        subject = {"kind": "iri", "value": "urn:example:s"}
        base = {"kind": "triple", "graph": "project", "subject": subject,
                "predicate": "urn:example:p", "object": {"kind": "iri", "value": "urn:example:o"},
                "focus": "object"}
        for item in [dict(base, graph="other"), dict(base, focus="line"),
                     dict(base, object={"kind": "literal", "value": "1"}),
                     dict(base, line=4), dict(base, role="other")]:
            with self.subTest(item=item), self.assertRaises(ValueError):
                validate_evidence(item)

    def test_classification(self) -> None:
        """DG-EVD-06/07: policies leave legacy and semantic evidence intact."""
        evidence = [{"kind": "resource", "graph": "project",
                     "subject": {"kind": "iri", "value": "urn:example:s"}}]
        finding = {"code": "GENERIC", "evidence": {"legacy": "value"}, "semanticEvidence": evidence}
        before = deepcopy(finding)
        for level in ("warning", "error"):
            policy = load_policy({"record": "diagnostic-policy", "id": "TEST", "version": 1,
                                  "severity": {"GENERIC": level}}, catalog={"GENERIC"})
            classify(finding, policy)
            self.assertEqual(finding["severity"], level)
            self.assertEqual(finding["evidence"], before["evidence"])
            self.assertIs(finding["semanticEvidence"], evidence)
            self.assertEqual(evidence, before["semanticEvidence"])
