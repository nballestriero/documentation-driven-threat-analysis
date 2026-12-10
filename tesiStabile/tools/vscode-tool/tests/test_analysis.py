"""Verify context coverage, engine isolation and report consistency."""
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from rdflib import URIRef
from ddta_workspace import ProjectConfig, ProjectIndex
from ddta_workspace.analysis import EngineManager, EngineRequest, EngineSpec, load_profile
from ddta_workspace.context import ContextResolver
from ddta_workspace.reports import write_report
from ddta_ontology.reference_comparison import compare

EXAMPLE = Path(__file__).resolve().parents[1] / "examples/contract-project"


class AnalysisTests(unittest.TestCase):
    """Exercise the complete analysis path without VS Code."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "project"
        shutil.copytree(EXAMPLE, self.root)
        self.index = ProjectIndex(ProjectConfig.load(self.root))
        self.index.refresh()
        self.resolver = ContextResolver(self.index)

    def test_context(self) -> None:
        """VS-CTX-01/02: transitive references and explicit coverage."""
        path = self.root / "model/elements.ttl"
        local = self.resolver.resolve("local", path)
        self.assertFalse(local.full_model)
        self.assertEqual(len(local.documents), 1)
        connected = self.resolver.resolve("contextual", path)
        self.assertEqual(len(connected.documents), 3)
        self.assertTrue(connected.full_model)
        extra = self.root / "model/independent.ttl"
        extra.write_text('<urn:other> <urn:p> <urn:o> .', encoding="utf-8")
        self.index.refresh()
        self.assertFalse(self.resolver.resolve("contextual", path).full_model)
        self.assertEqual(EngineManager().run(local, EngineRequest("contracts"))["status"], "incomplete")

    def test_contracts_and_buffer(self) -> None:
        """VS-RC-01/03: compare actual worker output with public API."""
        requests = load_profile(self.root / "analysis-profile.yaml")
        manager = EngineManager()
        for version in (0, 1):
            snapshot = self.index.snapshot()
            expected = compare(snapshot.graph("model"), snapshot.graph("knowledge"), URIRef("urn:demo:Measure"))
            result = manager.analyze(self.resolver, requests)
            self.assertEqual(result["engines"][0]["status"], "completed")
            self.assertEqual(result["engines"][0]["result"]["functions"], [expected])
            self.assertEqual(result["revision"], snapshot.revision)
            if version == 0:
                path = self.root / "model/elements.ttl"
                self.index.update_buffer(path, path.read_text().replace("Pressure", "Temperature"), 1)
        self.assertIn("Pressure", path.read_text())

    def test_invalid(self) -> None:
        """VS-DOC-03: malformed content produces explicit incomplete status."""
        self.index.update_buffer(self.root / "model/elements.ttl", "invalid !", 1)
        result = EngineManager().analyze(self.resolver, (EngineRequest("contracts"),))
        self.assertFalse(result["parseComplete"])
        self.assertEqual(result["engines"][0]["status"], "incomplete")

    def test_isolation(self) -> None:
        """VS-MOD-01/02/03: disabled, absent, failing and healthy workers."""
        fixture_root = Path(__file__).resolve().parent
        registry = {name: EngineSpec("fixture_engine", import_roots=(fixture_root,))
                    for name in ("fail", "exit", "sleep", "ok")}
        registry["disabled"] = EngineSpec("nonexistent_module")
        registry["missing-root"] = EngineSpec(
            "fixture_engine", import_roots=(self.root / "not-installed",))
        manager = EngineManager(registry)
        requests = (EngineRequest("disabled", False), EngineRequest("missing"),
                    EngineRequest("missing-root"),
                    EngineRequest("fail", options={"action": "fail"}),
                    EngineRequest("exit", options={"action": "exit"}),
                    EngineRequest("sleep", timeout=0.2, options={"action": "sleep"}),
                    EngineRequest("ok"))
        result = manager.analyze(self.resolver, requests)
        self.assertEqual([e["status"] for e in result["engines"]],
                         ["disabled", "unavailable", "unavailable", "failed", "failed", "timeout", "completed"])
        self.assertIn("Missing engine import roots", result["engines"][2]["error"])
        self.assertEqual(result["engines"][-1]["result"], {"revision": self.index.revision})

    def test_report(self) -> None:
        """VS-RPT-02/04, VS-PROJ-02: preserve JSON and protect sources."""
        result = EngineManager().analyze(self.resolver, (EngineRequest("contracts"),))
        output = Path(self.temp.name) / "reports"
        json_path, md_path = write_report(result, output, (self.root,))
        self.assertEqual(json.loads(json_path.read_text(encoding="utf-8")), result)
        text = md_path.read_text(encoding="utf-8")
        self.assertIn("contracts — completed", text)
        self.assertIn("urn:demo:Measure", text)
        for finding in result["engines"][0]["result"]["functions"][0]["diagnostics"]:
            self.assertIn(finding["code"], text)
        with self.assertRaises(ValueError):
            write_report(result, self.root / "reports", (self.root,))
        self.assertFalse((self.root / "reports").exists())

    def test_profile(self) -> None:
        """VS-RPT-01: default profile and invalid duplicate entries."""
        path = self.root / "analysis-profile.yaml"
        self.assertEqual(load_profile(path)[0].id, "contracts")
        path.write_text("engines:\n  - id: contracts\n  - id: contracts\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            load_profile(path)
