"""VIS-INT01: existing documentation composition and public visualization API."""
from __future__ import annotations

import json
from copy import deepcopy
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

    def views(self) -> dict:
        return self.request("ddta/visualizationViews", {"contractVersion": 2})

    def render(self, composed: dict, preset: str, request_id: str,
               edit=None) -> dict:
        source = {
            "mediaType": "text/turtle", "content": composed["turtle"], "baseIri": None,
            "revision": composed["token"] + ":" + str(composed["revision"]),
        }
        menu = self.views()
        base = next(item for item in menu["presets"] if item["id"] == preset)
        configuration = {key: deepcopy(base[key]) for key in ("view", "render")}
        if edit is not None:
            edit(configuration["view"])
        result = self.request("ddta/visualize", {
            "contractVersion": 2, "source": source, "configuration": configuration,
            "knowledgeRevision": menu["knowledgeRevision"], "requestId": request_id,
        })
        self.assertEqual(result["status"], "success", result["diagnostics"])
        self.assertEqual(result["requestId"], request_id)
        self.assertEqual(result["revisions"]["sourceToken"], source["revision"])
        self.assertEqual(result["revisions"]["knowledge"], menu["knowledgeRevision"])
        return result

    def test_composition_selection_preset_unsaved_and_reload(self) -> None:
        """Same Turtle, changing views; changing source, same rules."""
        adapter = self.server.visualization
        menu = self.views()
        self.assertEqual(menu["defaultPreset"], "complete")
        self.assertEqual(len(menu["presets"]), 4)
        self.assertIsNotNone(adapter._knowledge)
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

    def test_resource_type_inline_and_filter(self) -> None:
        """Render declared resource types and hide them through existing filters."""
        path = self.project / MR
        source = path.read_text(encoding="utf-8").replace(
            "ex:RecognizePlate a ddta:Function .",
            "ex:Link a ddta:CommunicationChannel ; ddta:hasResourceType "
            "ex:OpticalLink, ex:LocalLink .\n"
            "ex:OpticalLink a ddta:ResourceType .\n"
            "ex:LocalLink a ddta:ResourceType .")
        self.request("textDocument/didOpen", {"textDocument": {
            "uri": path.as_uri(), "languageId": "markdown",
            "version": 1, "text": source}})
        composed = self.compose([MR])
        artifact = self.render(composed, "complete", "rt-all")["artifacts"][0]["content"]
        for label in ("hasResourceType", "ex:OpticalLink", "ex:LocalLink"):
            self.assertIn(label, artifact)
        core = "https://w3id.org/ddta/core#"

        def without_type(view):
            view["classes"]["exclude"] = [core + "ResourceType"]

        def without_relation(view):
            view["properties"]["exclude"] = [core + "hasResourceType"]

        for configure in (without_type, without_relation):
            with self.subTest(configure=configure.__name__):
                filtered = self.render(composed, "complete", configure.__name__,
                                       configure)["artifacts"][0]["content"]
                self.assertNotIn("hasResourceType", filtered)
                self.assertIn("Link", filtered)
        self.assertEqual(artifact, self.render(
            composed, "complete", "rt-restored")["artifacts"][0]["content"])

    def test_explicit_views_and_no_document_parameters(self) -> None:
        """VIS-INT02: reject obsolete or uncorrelated transport and paths."""
        source = {"mediaType": "text/turtle", "content": "", "baseIri": None,
                  "revision": "empty"}
        menu = self.views()
        base = next(item for item in menu["presets"] if item["id"] == "complete")
        params = {"contractVersion": 2, "requestId": "r", "source": source,
                  "configuration": {key: base[key] for key in ("view", "render")},
                  "knowledgeRevision": menu["knowledgeRevision"]}
        with self.assertRaises(ValueError):
            self.request("ddta/visualizationViews", {"contractVersion": 1})
        with self.assertRaises(ValueError):
            self.request("ddta/visualize", {**params, "paths": []})
        with self.assertRaises(ValueError):
            self.request("ddta/visualize", {**params, "knowledgeRevision": "stale"})
        with self.assertRaises(ValueError):
            self.request("ddta/visualize", {**params, "contractVersion": 1})
        valid = self.request("ddta/visualize", params)
        self.assertEqual(valid["status"], "success", valid["diagnostics"])

    def test_independent_explicit_selection_and_cache(self) -> None:
        """Module ownership and class selection are independent (VIS-INT02)."""
        composed = self.compose()
        core = "https://w3id.org/ddta/core#"
        def core_only(view):
            view["visibleModules"] = ["core"]
        def no_process(view):
            core_only(view)
            view["classes"]["exclude"] = [core + "Process"]
        def no_relation(view):
            core_only(view)
            view["properties"]["exclude"] = [core + "hasSubFunction"]
        baseline = self.render(composed, "complete", "core", core_only)
        self.assertIn("Workflow", baseline["artifacts"][0]["content"])
        filtered = self.render(composed, "complete", "no-process", no_process)
        self.assertNotIn("Workflow", filtered["artifacts"][0]["content"])
        self.assertNotEqual(baseline["artifacts"], filtered["artifacts"])
        self.assertIn("Workflow", self.render(composed, "complete", "again", core_only)
                      ["artifacts"][0]["content"])
        relation = self.render(composed, "complete", "no-rel", no_relation)
        self.assertNotIn("hasSubFunction", relation["artifacts"][0]["content"])

    def test_vocabulary_includes_available_specialist_without_style(self) -> None:
        """A new ontology is exposed without a Python/TypeScript entry."""
        from rdflib import Graph, Namespace, RDF, RDFS, OWL
        from ddta_vocabulary.api import OntologySource, load_vocabulary
        registry = self.server.knowledge.current.vocabulary
        sources = []
        for module, triples in registry.triples.items():
            graph = Graph()
            for triple in triples:
                graph.add(triple)
            sources.append(OntologySource(module, registry.documents[module], graph))
        extra = Graph()
        ns = Namespace("urn:extra:")
        core = Namespace("https://w3id.org/ddta/core#")
        extra.add((ns.SpecialFunction, RDF.type, OWL.Class))
        extra.add((ns.SpecialFunction, RDFS.subClassOf, core.Function))
        extra.add((ns.specialRelation, RDF.type, OWL.ObjectProperty))
        sources.append(OntologySource("extra", "extra.ttl", extra))
        available = load_vocabulary(sources).select_modules(["core"])
        menu = self.server.visualization.views({"contractVersion": 2}, available)
        extra_module = next(module for module in menu["modules"] if module["id"] == "extra")
        self.assertFalse(extra_module["active"])
        self.assertFalse(extra_module["hasGuide"])
        self.assertEqual(extra_module["classes"][0]["iri"], str(ns.SpecialFunction))
        self.assertTrue(extra_module["properties"][0]["editable"])
        contracts = next(item for item in menu["presets"] if item["id"] == "contracts")
        self.assertIn(str(ns.SpecialFunction), contracts["classBounds"]["include"])


if __name__ == "__main__":
    unittest.main()
