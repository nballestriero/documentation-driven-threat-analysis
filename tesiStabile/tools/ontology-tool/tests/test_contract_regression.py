"""Public API regression against frozen input graphs and complete JSON results."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
from rdflib import Graph, URIRef
from ddta_ontology.reference_comparison import compare
from ddta_diagnostics import validate_evidence
from ddta_ontology.contracts.evidence import rdf_term

TOOL = Path(__file__).resolve().parents[1]


def legacy_result(result: dict) -> dict:
    """Validate additive evidence while preserving every frozen legacy field."""
    result = json.loads(json.dumps(result))
    for finding in result["diagnostics"]:
        evidence = finding.pop("semanticEvidence")
        if not evidence:
            raise AssertionError(f"Empty semantic evidence: {finding['code']}")
        for item in evidence:
            validate_evidence(item)
    return result


class ContractRegressionTests(unittest.TestCase):
    def test_baseline_equivalence(self) -> None:
        """RC-API-06: compare all frozen graphs and full structured results."""
        corpus = json.loads((TOOL / "tests/fixtures/REFERENCE_COMPARISON_BASELINE.json").read_text(encoding="utf-8"))
        self.assertEqual(len(corpus["cases"]), 102)
        for number, case in enumerate(corpus["cases"], 1):
            with self.subTest(case=number):
                project = Graph().parse(data="\n".join(case["project"]), format="nt")
                knowledge = Graph().parse(data="\n".join(case["knowledge"]), format="nt")
                before = set(project), set(knowledge)
                result = compare(project, knowledge, URIRef(case["function"]), **case["options"])
                self.assertEqual(legacy_result(result), case["expected"])
                # Every observed triple must be present in the stated input graph.
                graphs = {"project": project, "knowledge": knowledge}
                for finding in result["diagnostics"]:
                    for item in finding["semanticEvidence"]:
                        if item["kind"] != "triple":
                            continue
                        self.assertTrue(any(
                            rdf_term(s) == item["subject"] and str(p) == item["predicate"]
                            and rdf_term(o) == item["object"]
                            for s, p, o in graphs[item["graph"]]
                        ), item)
                self.assertEqual(before, (set(project), set(knowledge)))

    def test_cli_examples(self) -> None:
        """RC-API-04, RC-ELIG-03: exercise the documented standalone CLI."""
        for filename, policy, output in [
            ("project.ttl", "diagnostic_default.yaml", "project.json"),
            ("project_corrected.ttl", "diagnostic_default.yaml", "project_corrected.json"),
            ("project.ttl", "diagnostic_review.yaml", "project_review.json"),
        ]:
            with self.subTest(output=output):
                examples = TOOL / "examples/contracts"
                raw = subprocess.check_output([
                    sys.executable, str(TOOL / "compare_reference_contracts.py"),
                    "--project", str(examples / filename), "--knowledge", str(examples / "knowledge.ttl"),
                    "--function", "urn:demo:Measure", "--policy", str(TOOL / "ddta_ontology" / policy),
                ], text=True)
                self.assertEqual(json.loads(raw),
                                 json.loads((examples / output).read_text(encoding="utf-8")))
