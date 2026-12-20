"""VIS-INT01: existing documentation composition and public visualization API."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import tempfile
import unittest
from time import perf_counter

from ddta_workspace.lsp_server import Server


FRAMEWORK = Path(__file__).resolve().parents[3]
PREFIX = (
    "@prefix ddta: <https://w3id.org/ddta/core#> .\n"
    "@prefix ex: <https://example.org/plate-probe#> .\n"
)
MR = "MR/MR-001.md"
DEC = "DEC/DEC-001-FUN.md"
PROCESS = "DEC/DEC-002-FUN.md"


def make_project(project: Path, framework: Path, owl: Path) -> None:
    """Create a small GUI/automation probe, not the authored PlateGate case."""
    for relative, identifier, parent, title, statements in (
        (MR, "MR-001", "", "Recognize a plate", "ex:RecognizePlate a ddta:Function ."),
        (DEC, "DEC-001-FUN", "MR-001", "Decompose recognition",
         "ex:RecognizePlate ddta:hasSubFunction ex:AcquireImage .\n"
         "ex:AcquireImage a ddta:Function ."),
        (PROCESS, "DEC-002-FUN", "MR-001", "Describe the workflow",
         "ex:Workflow a ddta:Process ."),
    ):
        target = project / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            "```yaml ddta-document\n"
            f"id: {identifier}\ntitle: {title}\nstatus: approved\n"
            + (f"parent: {parent}\n" if parent else "")
            + f"```\n# {title}\n\n"
            + ("## Intent\nVisualization probe.\n\n## Context\nPlate gate.\n\n"
               "## Scope\nThis probe only.\n\n" if not parent else
               "## Context\nPlate gate.\n\n## Decision\nVisualization probe.\n\n"
               "## Rationale\nExercise independent views.\n\n")
            + "```turtle\n" + PREFIX + statements + "\n```\n",
            encoding="utf-8",
        )
    modules = ("core", "process", "data")
    (project / "owl").mkdir()
    for module in modules:
        shutil.copyfile(owl / (module + ".ttl"), project / "owl" / (module + ".ttl"))
    (project / "ddta-project.yaml").write_text(json.dumps({
        "project": "context-visualization-probe", "frameworkRoot": str(framework.resolve()),
        "model": ["MR/*.md", "DEC/*.md"], "knowledge": [],
        "ontologyModules": {module: f"owl/{module}.ttl" for module in modules},
        "activeModules": list(modules),
        "documentation": {"scope": "complete", "context": {
            "includeCurrent": True, "includeAncestors": True,
            "includeSiblings": True, "descendantsDepth": 1,
        }},
    }), encoding="utf-8")
    (project / "analysis-profile.yaml").write_text("engines: []\n", encoding="utf-8")


class ContextVisualizationTests(unittest.TestCase):
    """Reuse the actual editor coordinator; no model reads by Visualization."""

    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.project = self.root / "project"
        # Standard suite does not require previously generated OWL.
        # Generate from the normative sources using the real ontology tool.
        from subprocess import run
        import sys

        owl = self.root / "owl"
        command = [sys.executable, "-B",
                   str(FRAMEWORK / "tools/ontology-tool/ontology_from_md.py")]
        for module in ("core", "process", "data"):
            command += ["--source", str(FRAMEWORK / "ontologies" / module /
                                        f"DDTA_{module.upper()}.md")]
        run([*command, "--generate", "--output-dir", str(owl)],
            check=True, stdout=-1, stderr=-1)
        make_project(self.project, FRAMEWORK, owl)
        self.server = Server(self.project, self.root / "reports")
        self.addCleanup(self.server.pool.shutdown)
        self.server.notify = lambda *args: None

    def request(self, method: str, params: dict) -> dict:
        return self.server.handle(method, params, 1)

    def compose(self, paths: list[str] | None = None) -> dict:
        context = self.request("ddta/documentationViewContext", {
            "contractVersion": 1, "anchorPath": DEC,
        })
        result = self.request("ddta/documentationComposition", {
            "contractVersion": 1, "token": context["token"], "mode": "documents",
            "query": None, "allowPartial": False,
            "selection": {"paths": paths if paths is not None else
                          context["defaultContext"]["paths"],
                          "branches": [], "walks": [], "categories": None,
                          "includeProjectDocument": False, "perspective": None},
        })
        self.assertTrue(result["rdfComplete"])
        return result

    def render(self, composed: dict, preset: str, request_id: str) -> dict:
        source = {
            "mediaType": "text/turtle", "content": composed["turtle"], "baseIri": None,
            "revision": composed["token"] + ":" + str(composed["revision"]),
        }
        result = self.request("ddta/visualize", {
            "contractVersion": 1, "source": source, "presetId": preset,
            "requestId": request_id,
        })
        self.assertEqual(result["status"], "success", result["diagnostics"])
        self.assertEqual(result["requestId"], request_id)
        self.assertEqual(result["revisions"]["sourceToken"], source["revision"])
        return result

    def test_composition_selection_preset_unsaved_and_reload(self) -> None:
        """Same Turtle, changing views; changing source, same rules."""
        adapter = self.server.visualization
        menu = self.request("ddta/visualizationPresets", {"contractVersion": 1})
        self.assertEqual(menu["defaultPreset"], "complete")
        self.assertEqual(len(menu["presets"]), 4)
        self.assertIsNone(adapter._knowledge)
        first = self.compose()
        start = perf_counter()
        all_result = self.render(first, "complete", "a")
        print(f"Cold render: {perf_counter() - start:.3f}s")
        graph = all_result["artifacts"][0]["content"]
        self.assertIn("RecognizePlate", graph)
        self.assertIn("AcquireImage", graph)
        self.assertIn("Workflow", graph)
        self.assertIs(adapter._registry, self.server.knowledge.current.vocabulary)
        cached = adapter._last_result
        again = self.render(first, "complete", "b")
        self.assertEqual(again["artifacts"], all_result["artifacts"])
        self.assertIs(adapter._last_result, cached)
        start = perf_counter()
        functions = self.render(first, "functional", "c")["artifacts"][0]["content"]
        print(f"Warm view change: {perf_counter() - start:.3f}s")
        self.assertIn("AcquireImage", functions)
        self.assertNotIn("Workflow", functions)
        selected = self.compose([MR, DEC])
        self.assertNotIn("Workflow", self.render(selected, "complete", "d")["artifacts"][0]["content"])
        path = self.project / DEC
        edited = path.read_text(encoding="utf-8").replace("AcquireImage", "CaptureImage")
        self.server.handle("textDocument/didOpen", {"textDocument": {
            "uri": path.as_uri(), "languageId": "markdown", "version": 1,
            "text": edited}}, None)
        unsaved = self.compose()
        self.assertIn("CaptureImage", self.render(unsaved, "complete", "e")["artifacts"][0]["content"])
        self.assertNotIn("CaptureImage", path.read_text(encoding="utf-8"))
        self.request("ddta/reloadKnowledge", {})
        self.assertIsNone(adapter._knowledge)
        self.assertIn("CaptureImage", self.render(unsaved, "complete", "f")["artifacts"][0]["content"])
        self.assertIs(adapter._registry, self.server.knowledge.current.vocabulary)

    def test_unknown_preset_and_no_document_parameters(self) -> None:
        """Reject caller-supplied selection paths or undeclared view ids."""
        source = {"mediaType": "text/turtle", "content": "", "baseIri": None,
                  "revision": "empty"}
        params = {"contractVersion": 1, "requestId": "r", "source": source,
                  "presetId": "not-declared"}
        with self.assertRaises(ValueError):
            self.request("ddta/visualize", params)
        with self.assertRaises(ValueError):
            self.request("ddta/visualize", {**params, "presetId": "complete", "paths": []})
        valid = self.request("ddta/visualize", {**params, "presetId": "complete"})
        self.assertEqual(valid["status"], "success", valid["diagnostics"])


if __name__ == "__main__":
    unittest.main()
