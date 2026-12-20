"""VIS-API01/02, VIS-SEL01/02, VIS-F01/04/05: end-to-end service tests."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rdflib import Graph, Namespace
from yaml import safe_dump

from ddta_rdf import parse_turtle_text
from ddta_vocabulary.api import OntologySource, load_vocabulary
from ddta_viz.backend import MermaidBackend
from ddta_viz.graphic_catalog import compile_catalog, GuideSource
from ddta_viz.knowledge import VisualizationKnowledge
from ddta_viz.presets import Preset, load_presets
from ddta_viz.result import validate_result
from ddta_viz.service import VisualizationService

BASE = Namespace("urn:fixture:base:")
EXT = Namespace("urn:fixture:ext:")
PROJECT = Namespace("urn:fixture:project:")
PREFIXES = {"b": str(BASE), "alias": str(BASE), "x": str(EXT)}
PROJECT_TEXT = f"@prefix p: <{PROJECT}> . @prefix b: <{BASE}> . p:n a b:Node ."
PRESETS = Path(__file__).resolve().parents[2] / "config/presets"


def request(text: str = PROJECT_TEXT, *, source_token="editor-r1", base=None,
            request_id="request", format="mermaid", options=None) -> dict:
    """Load an actual external preset and supply a complete source snapshot."""
    preset = next(item for item in load_presets(PRESETS) if item.id == "complete")
    return {
        "schema": "ddta-visualization-request-v2", "requestId": request_id,
        "source": {"mediaType": "text/turtle", "content": text,
                   "revision": source_token, "baseIri": base},
        "view": preset.to_dict()["view"],
        "render": {"format": format, "options": {} if options is None else options},
        "highlights": [],
    }


def style(module: str, target: str, color: str, **extra) -> dict:
    """Simple supported graphical primitive, no domain-dependent code."""
    return dict({"record": "class-style", "module": module, "target": target,
                 "node": {"shape": "rectangle"},
                 "style": {"fill": color, "stroke": color}}, **extra)


class ProbeBackend:
    """Test-only independent textual backend; not an SVG implementation."""

    format = "probe"
    media_type = "text/plain"
    revision = "test-probe-v1"

    def validate_options(self, options) -> None:
        if set(options) - {"prefix"}:
            raise ValueError("Unsupported probe option")

    def render(self, model, settings, options) -> str:
        data = model.to_dict()
        return options.get("prefix", "") + settings["label"] + str(len(data["roots"]))


class BrokenBackend(ProbeBackend):
    """Simulate a declared backend whose serializer fails."""

    def render(self, model, settings, options) -> str:
        raise RuntimeError("Renderer fixture failure")


class ServiceCase(unittest.TestCase):
    """Real Registry and captured graphics state; production service facade."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.base_text = f"""
            @prefix b: <{BASE}> .
            @prefix owl: <http://www.w3.org/2002/07/owl#> .
            @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
            b:Node a owl:Class . b:Tag a owl:Class . b:NoStyle a owl:Class .
            b:links a owl:ObjectProperty . b:labels a owl:ObjectProperty .
        """
        self.ext_text = f"""
            @prefix x: <{EXT}> .
            @prefix owl: <http://www.w3.org/2002/07/owl#> .
            x:Special a owl:Class .
        """
        self.registry = self.make_registry()
        self.base_rules = [
            {"record": "global-label-style", "module": "base",
             "mermaid": {"htmlLabels": True,
                         "labelTemplate": "<span>{name}:{rdfType}</span>"},
             "probe": {"label": "roots="}},
            style("base", "b:Node", "#123456", icon={"source": "icon.svg"}),
            style("base", "b:Tag", "#ABCDEF"),
            {"record": "relation-style", "module": "base", "target": "b:labels",
             "representation": {"type": "directed-edge", "stroke": "#123456"},
             "label": {"text": "labels"}},
        ]
        self.ext_rules = [
            style("ext", "x:Special", "#123ABC"),
            style("ext", "alias:Node", "#FF0000"),
            {"record": "relation-style", "module": "ext", "target": "b:labels",
             "representation": {
                 "type": "inline-reference", "label": "tag", "labelColor": "#123456",
                 "fill": "#FFFFFF", "stroke": "#123456", "color": "#123456",
                 "cornerRadius": 5, "order": "iri", "display": "qname-or-iri",
                 "drawEdge": False,
             }},
        ]
        (self.root / "icon.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"/>',
            encoding="utf-8")
        self.catalog = self.compile()
        self.knowledge = VisualizationKnowledge(self.registry, self.catalog,
                                                 ("base", "ext"))
        self.service = VisualizationService()

    def make_registry(self, *, extra="", document_prefix="") -> object:
        """Create explicit vocabulary from caller-acquired RDF graphs."""
        return load_vocabulary([
            OntologySource("base", document_prefix + "base.ttl",
                           parse_turtle_text(self.base_text + extra)),
            OntologySource("ext", document_prefix + "ext.ttl",
                           parse_turtle_text(self.ext_text)),
        ])

    def compile(self):
        """Compile real Markdown using the shared parser and graphic catalog."""
        guides = []
        for module, rules in (("base", self.base_rules), ("ext", self.ext_rules)):
            path = self.root / f"{module}.md"
            path.write_text("".join(
                "```yaml ddta-visualization\n" + safe_dump(rule) + "```\n\n"
                for rule in rules
            ), encoding="utf-8")
            guides.append(GuideSource(path.name, module, path))
        return compile_catalog(self.registry, guides, prefixes=PREFIXES,
                               dependencies={"base": [], "ext": ["base"]})

    def assert_success(self, outcome: dict) -> None:
        """Verify public schema and success contract."""
        self.assertEqual(outcome["schema"], "ddta-visualization-result-v3")
        self.assertEqual(outcome["status"], "success", outcome["diagnostics"])
        validate_result(outcome)
        self.assertIsNotNone(outcome["graphicModel"])
        self.assertEqual(len(outcome["artifacts"]), 1)

    def assert_error(self, outcome: dict, phase: str, code: str) -> None:
        """Never publish a new diagram for a boundary failure."""
        validate_result(outcome)
        self.assertEqual(outcome["status"], "error", outcome)
        self.assertIsNone(outcome["graphicModel"])
        self.assertFalse(outcome["artifacts"])
        self.assertIn((phase, code, "error"),
                      {(d["phase"], d["code"], d["severity"])
                       for d in outcome["diagnostics"]})

    @staticmethod
    def individuals(outcome: dict) -> set[str]:
        """Actual RDF identities, excluding layout-only primitives."""
        return {e["individualIri"] for e in outcome["graphicModel"]["elements"].values()
                if e["individualIri"] is not None}

    def run_service(self, data=None, knowledge=None, service=None) -> dict:
        """Exercise the same public boundary as actual callers."""
        return (service or self.service).visualize(
            request() if data is None else data,
            knowledge or self.knowledge,
        )

    def test_complete_contract_with_hash_and_provenance(self) -> None:
        outcome = self.run_service()
        self.assert_success(outcome)
        self.assertEqual(self.individuals(outcome), {str(PROJECT.n)})
        artifact = outcome["artifacts"][0]
        self.assertEqual(artifact["format"], "mermaid")
        self.assertEqual(artifact["sha256"],
                         sha256(artifact["content"].encode("utf-8")).hexdigest())
        overlaps = [d for d in outcome["diagnostics"] if d["code"] == "VIZ-STYLE-OVERLAP"]
        self.assertTrue(overlaps and overlaps[0]["details"]["origins"])

    def test_service_no_guide_or_svg_reads(self) -> None:
        data = request()
        for path in self.root.iterdir():
            path.unlink()
        with patch("ddta_viz.catalog.load_yaml", side_effect=AssertionError), patch(
                "ddta_viz.catalog.Catalog.icon_path", side_effect=AssertionError):
            self.assert_success(self.run_service(data))

    def test_request_and_knowledge_unchanged(self) -> None:
        data = request()
        old = deepcopy(data)
        catalog_report = self.catalog.report()
        self.run_service(data)
        self.assertEqual(data, old)
        self.assertEqual(self.catalog.report(), catalog_report)

    def test_correlation_not_content_identity(self) -> None:
        first = self.run_service(request(request_id="first", source_token="r1"))
        second = self.run_service(request(request_id="second", source_token="r2"))
        self.assert_success(first)
        self.assert_success(second)
        self.assertEqual(first["revisions"]["sourceToken"], "r1")
        self.assertEqual(second["revisions"]["sourceToken"], "r2")
        for key in ("source", "view", "knowledge", "renderer", "options"):
            self.assertEqual(first["revisions"][key], second["revisions"][key])
        self.assertEqual(first["artifacts"], second["artifacts"])
        self.assertEqual(first["graphicModel"], second["graphicModel"])

    def test_base_changes_identity_no_implicit_cwd(self) -> None:
        text = f"<item> a <{BASE.Node}> ."
        first = self.run_service(request(text, base="https://example.invalid/a/"))
        second = self.run_service(request(text, base="https://example.invalid/b/"))
        self.assert_success(first)
        self.assert_success(second)
        self.assertNotEqual(first["revisions"]["source"], second["revisions"]["source"])
        self.assertEqual(self.individuals(first), {"https://example.invalid/a/item"})
        self.assert_error(self.run_service(request(text)), "acquisition", "VIZ-PARSE")

    def test_blank_nodes_have_deterministic_findings(self) -> None:
        text = f"@prefix b: <{BASE}> . [] a b:Node . <urn:visible> a b:Node ."
        first = self.run_service(request(text))
        second = self.run_service(request(text))
        self.assert_success(first)
        self.assertEqual(first, second)
        self.assertIn("UNSUPPORTED_BNODE", {d["code"] for d in first["diagnostics"]})

    def test_parse_error_not_editing_prefix(self) -> None:
        self.assert_error(self.run_service(request(PROJECT_TEXT + " <urn:bad> a")),
                          "acquisition", "VIZ-PARSE")

    def test_empty_source_is_valid(self) -> None:
        outcome = self.run_service(request(""))
        self.assert_success(outcome)
        self.assertEqual(self.individuals(outcome), set())
        self.assertEqual(outcome["statistics"]["inputTriples"], 0)

    def test_empty_view_and_revisions(self) -> None:
        data = request()
        complete = self.run_service(data)
        data["view"]["visibleModules"] = []
        empty = self.run_service(data)
        self.assert_success(empty)
        self.assertFalse(empty["graphicModel"]["elements"])
        self.assertNotEqual(complete["revisions"]["view"], empty["revisions"]["view"])
        self.assertEqual(empty["statistics"]["selectedTriples"], 0)

    def test_partial_local_warnings(self) -> None:
        text = PROJECT_TEXT + f" <urn:unknown> a <{BASE.NoStyle}> ."
        outcome = self.run_service(request(text))
        self.assert_success(outcome)
        self.assertEqual(self.individuals(outcome), {str(PROJECT.n)})
        notes = [d for d in outcome["diagnostics"] if d["code"] == "NO_CLASS_STYLE"]
        self.assertEqual(notes[0]["references"], ["urn:unknown"])

    def test_unknown_module_is_configuration_error(self) -> None:
        data = request()
        data["view"]["visibleModules"] = ["missing"]
        self.assert_error(self.run_service(data), "selection", "VIZ-SELECTION")

    def test_construct_reuses_shared_service(self) -> None:
        data = request(PROJECT_TEXT + f" <urn:other> a <{BASE.Node}> .")
        data["view"]["query"] = f"CONSTRUCT {{ <{PROJECT.n}> ?p ?o }} WHERE {{ <{PROJECT.n}> ?p ?o }}"
        outcome = self.run_service(data)
        self.assert_success(outcome)
        self.assertEqual(self.individuals(outcome), {str(PROJECT.n)})
        data["view"]["query"] = "SELECT ?s ?p ?o WHERE { ?s ?p ?o }"
        self.assert_error(self.run_service(data), "selection", "VIZ-SELECTION")

    def test_unregistered_backend_no_fallback(self) -> None:
        self.assert_error(self.run_service(request(format="svg")), "request", "VIZ-REQUEST")

    def test_mermaid_options_validated_by_backend(self) -> None:
        self.assert_error(self.run_service(request(options={"invented": 1})),
                          "request", "VIZ-REQUEST")

    def test_independent_backend_and_options(self) -> None:
        service = VisualizationService([MermaidBackend(), ProbeBackend()])
        self.assertEqual(service.formats, ("mermaid", "probe"))
        first = self.run_service(request(format="probe"), service=service)
        second = self.run_service(request(format="probe", options={"prefix": "X "}),
                                  service=service)
        self.assert_success(first)
        self.assert_success(second)
        self.assertEqual(second["artifacts"][0]["content"], "X roots=1")
        self.assertEqual(second["artifacts"][0]["format"], "probe")
        self.assertEqual(first["graphicModel"], second["graphicModel"])
        self.assertNotEqual(first["revisions"]["options"], second["revisions"]["options"])
        mermaid = self.run_service()
        self.assertEqual(mermaid["graphicModel"], first["graphicModel"])
        self.assertNotEqual(mermaid["revisions"]["renderer"], first["revisions"]["renderer"])

    def test_backend_failure_no_other_artifact(self) -> None:
        service = VisualizationService([MermaidBackend(), BrokenBackend()])
        outcome = self.run_service(request(format="probe"), service=service)
        self.assert_error(outcome, "rendering", "VIZ-RENDERING")

    def test_duplicate_renderer_rejected(self) -> None:
        with self.assertRaises(ValueError):
            VisualizationService([MermaidBackend(), MermaidBackend()])

    def test_knowledge_identity_full_vocabulary_not_document_path(self) -> None:
        changed = self.make_registry(extra=f" <urn:new> <urn:prop> <urn:value> .")
        different = VisualizationKnowledge(changed, self.catalog, ("ext", "base"))
        same = VisualizationKnowledge(self.make_registry(document_prefix="other/"),
                                      self.catalog, ("ext", "base"))
        inactive = VisualizationKnowledge(self.registry.select_modules(["base"]),
                                          self.catalog, ("base", "ext"))
        self.assertNotEqual(different.revision, self.knowledge.revision)
        self.assertEqual(same.revision, self.knowledge.revision)
        self.assertEqual(inactive.revision, self.knowledge.revision)

    def test_explicit_foreign_style_warns_not_implicit_overwrite(self) -> None:
        data = request()
        normal = self.run_service(data)
        data["view"]["visibleModules"] = ["base"]
        data["view"]["variants"] = {f"class-style/{BASE.Node}": f"ext/class-style/{BASE.Node}"}
        chosen = self.run_service(data)
        self.assert_success(chosen)
        self.assertIn("#FF0000", chosen["artifacts"][0]["content"])
        self.assertNotIn("#FF0000", normal["artifacts"][0]["content"])
        self.assertIn("VIZ-NON-OWNER-STYLE-SELECTED",
                      {d["code"] for d in chosen["diagnostics"]})
        self.assertEqual(self.individuals(chosen), {str(PROJECT.n)})

    def test_explicit_inline_variant_affects_selection_and_projection(self) -> None:
        data = request(PROJECT_TEXT + f" <{PROJECT.n}> <{BASE.labels}> <urn:tag> . "
                       f"<urn:tag> a <{BASE.Tag}> .")
        data["view"]["classes"]["include"] = [str(BASE.Node)]
        before = self.run_service(data)
        data["view"]["variants"] = {
            f"relation-style/{BASE.labels}": f"ext/relation-style/{BASE.labels}"}
        after = self.run_service(data)
        self.assert_success(before)
        self.assert_success(after)
        self.assertEqual(before["statistics"]["selectedTriples"], 1)
        self.assertEqual(after["statistics"]["selectedTriples"], 3)
        self.assertEqual(self.individuals(after), {str(PROJECT.n)})
        self.assertIn("tag", after["artifacts"][0]["content"])

    def test_variant_outside_scope_is_rejected(self) -> None:
        data = request()
        data["view"]["variants"] = {f"class-style/{BASE.Node}": f"ext/class-style/{BASE.Node}"}
        base_only = VisualizationKnowledge(self.registry, self.catalog, ("base",))
        self.assert_error(self.run_service(data, knowledge=base_only), "selection", "VIZ-SELECTION")

    def test_invalid_variant_slot_is_rejected(self) -> None:
        data = request()
        data["view"]["variants"] = {f"class-style/{BASE.Tag}": f"ext/class-style/{BASE.Node}"}
        self.assert_error(self.run_service(data), "selection", "VIZ-SELECTION")

    def test_invalid_catalog_not_rendered(self) -> None:
        self.base_rules.append(self.base_rules[1])
        invalid = VisualizationKnowledge(self.registry, self.compile(), ("base", "ext"))
        outcome = self.run_service(knowledge=invalid)
        self.assert_error(outcome, "catalog", "VIZ-CATALOG")
        self.assertIn("VIZ-DUPLICATE-RULE", {d["code"] for d in outcome["diagnostics"]})

    def test_wrong_version_and_invalid_projection_mode(self) -> None:
        data = request()
        data["schema"] = "ddta-visualization-request-v1"
        self.assert_error(self.run_service(data), "request", "VIZ-REQUEST")
        data = request()
        data["view"]["projectionMode"] = "unknown"
        self.assert_error(self.run_service(data), "request", "VIZ-REQUEST")

    def test_missing_correlation_rejected_without_fictitious_id(self) -> None:
        data = request()
        del data["requestId"]
        with self.assertRaises(ValueError):
            self.run_service(data)


class PresetTests(unittest.TestCase):
    """External declarative configuration, no name-driven Python behavior."""

    def test_shipped_presets_and_copy_are_independent(self) -> None:
        presets = load_presets(PRESETS)
        self.assertEqual([p.id for p in presets],
                         ["communication-flow", "complete", "contracts", "functional"])
        first = presets[0].to_dict()
        first["view"]["projectionMode"] = "association"
        self.assertEqual(presets[0].to_dict()["view"]["projectionMode"], "functional-flow")

    def test_arbitrary_filename_and_id_discovered(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            data = load_presets(PRESETS)[0].to_dict()
            data["id"] = "custom-study"
            (root / "arbitrary.yml").write_text(safe_dump(data), encoding="utf-8")
            self.assertEqual(load_presets(root)[0].id, "custom-study")
            (root / "second.yaml").write_text(safe_dump(data), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Duplicate preset"):
                load_presets(root)

    def test_yaml_duplicate_key_and_non_string_are_rejected(self) -> None:
        for text in ("id: first\nid: second\n", "true: value\n"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                Preset.from_text(text)

    def test_unknown_field_or_strict_view_rejected(self) -> None:
        data = load_presets(PRESETS)[0].to_dict()
        data["view"]["validationPolicy"] = "strict"
        with self.assertRaises(ValueError):
            Preset.from_text(safe_dump(data))
        data = load_presets(PRESETS)[0].to_dict()
        data["unexpected"] = True
        with self.assertRaises(ValueError):
            Preset.from_text(safe_dump(data))


if __name__ == "__main__":
    unittest.main()
