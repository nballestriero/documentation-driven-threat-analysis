"""VIS-ARCH01/RULE01/SEL01: modular rules drive the existing CORE primitives."""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rdflib import Graph, Namespace
import yaml

from ddta_vocabulary.api import OntologySource, load_vocabulary
from ddta_viz.errors import RuleError
from ddta_viz.graphic_catalog import GuideSource, compile_catalog
from ddta_viz.projection_catalog import prepare_rules, project_selected
from ddta_viz.render_mermaid import MermaidPresentation, render_model

BASE = Namespace("urn:fixture:base:")
EXT = Namespace("urn:fixture:ext:")
PROJECT = Namespace("urn:fixture:project:")
PREFIXES = {"b": str(BASE), "x": str(EXT)}
DEPENDENCIES = {"base": [], "ext": ["base"]}


def graph(text: str) -> Graph:
    """Parse a disposable RDF project; prefixes deliberately not conventional."""
    return Graph().parse(data=f"""
        @prefix b: <{BASE}> .
        @prefix x: <{EXT}> .
        @prefix p: <{PROJECT}> .
        {text}
    """, format="turtle")


def view(**overrides) -> dict:
    """Construct a resolved view identical to the existing public contract."""
    return dict({
        "schema": "ddta-visualization-view-v2", "visibleModules": None,
        "classes": {"include": None, "exclude": [], "includeSubclasses": False,
                    "excludeSubclasses": True},
        "properties": {"include": None, "exclude": []},
        "individuals": {"include": None, "exclude": []},
        "characterizations": {"include": None, "exclude": []},
        "focus": None, "query": None, "variants": {},
        "specializationPolicy": "strict", "excludedElementPolicy": "omit",
        "validationPolicy": "report", "projectionMode": "association",
    }, **overrides)


def style(module: str, target: str, color: str = "#123456", **more) -> dict:
    """Use the ordinary declared graphical primitive instead of module code."""
    return dict({"record": "class-style", "module": module, "target": target,
                 "node": {"shape": "rectangle"},
                 "style": {"fill": color, "stroke": "#123456"}}, **more)


GLOBAL = {
    "record": "global-label-style", "module": "base",
    "mermaid": {"htmlLabels": True, "labelTemplate": "<span>{name}:{rdfType}</span>"},
}
GROUP = {
    "record": "grouped-relations-style", "module": "base", "subjectClass": "b:Parent",
    "groups": [{"id": "children", "label": "Children",
                "property": "b:hasChild", "targetClass": "b:Child",
                "style": {"fill": "#FFFFFF"}}],
}
SVG = '<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"/>'


class ProjectionCatalogTests(unittest.TestCase):
    """Actual Registry, compiler, selection, model and detached renderer."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        base = Graph().parse(data=f"""
            @prefix b: <{BASE}> .
            @prefix owl: <http://www.w3.org/2002/07/owl#> .
            @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
            b:Node a owl:Class . b:Parent a owl:Class .
            b:Child a owl:Class ; rdfs:subClassOf b:Node .
            b:NoStyle a owl:Class . b:Other a owl:Class .
            b:hasChild a owl:ObjectProperty .
        """, format="turtle")
        ext = Graph().parse(data=f"""
            @prefix x: <{EXT}> .
            @prefix owl: <http://www.w3.org/2002/07/owl#> .
            x:Special a owl:Class .
        """, format="turtle")
        self.registry = load_vocabulary([
            OntologySource("base", "base.ttl", base),
            OntologySource("ext", "ext.ttl", ext),
        ])
        self.base_records = [
            GLOBAL, style("base", "b:Node", icon={"source": "icon.svg"}),
            style("base", "b:Parent"), style("base", "b:Child",
                                            specializesVisualClass="b:Node"),
            style("base", "b:Other"), GROUP,
        ]
        self.ext_records = [
            style("ext", str(EXT.Special), "#ABCD12"),
            style("ext", "b:Node", "#FF0000"),
        ]
        (self.root / "icon.svg").write_text(SVG, encoding="utf-8")
        self.catalog = self.compile()

    def compile(self, *, reverse=False, prefixes=PREFIXES):
        """Compile real Markdown rule declarations with explicit module scope."""
        guides = []
        for module, records in (("base", self.base_records),
                                ("ext", self.ext_records)):
            path = self.root / (module + ".md")
            path.write_text("".join(
                "```yaml ddta-visualization\n" + yaml.safe_dump(record)
                + "```\n\n" for record in records
            ), encoding="utf-8")
            guides.append(GuideSource(path.name, module, path))
        return compile_catalog(
            self.registry, reversed(guides) if reverse else guides,
            prefixes=prefixes, dependencies=DEPENDENCIES,
        )

    def project(self, source: Graph, config=None, modules=("base", "ext")):
        """Run the same integrated projection as the native bridge."""
        return project_selected(
            source, self.registry, self.catalog,
            view() if config is None else config, projection_modules=modules,
        )

    @staticmethod
    def individuals(result) -> set[str]:
        """Return RDF identities actually present in the Graphic Model."""
        return {e["individualIri"] for e in result.model.to_dict()["elements"].values()
                if e["individualIri"] is not None}

    @staticmethod
    def render(result) -> str:
        """Render only detached primitives plus separate presentation."""
        return render_model(result.model,
                            MermaidPresentation.from_catalog(result.rules.index))

    def test_owner_preserved_and_overlap_reported(self) -> None:
        result = self.project(graph("p:n a b:Node ."))
        self.assertIn("VIZ-STYLE-OVERLAP", {c.code for c in result.rules.checks})
        rendered = self.render(result)
        self.assertIn("#123456", rendered)
        self.assertNotIn("#FF0000", rendered)

    def test_no_second_acquisition_and_asset_is_detached(self) -> None:
        for path in self.root.iterdir():
            path.unlink()
        with patch("ddta_viz.catalog.load_yaml", side_effect=AssertionError), patch(
                "ddta_viz.catalog.Catalog.icon_path", side_effect=AssertionError):
            result = self.project(graph("p:n a b:Node ."))
            model = result.model.to_dict()
            assets = list(model["assets"].values())
            self.assertEqual(len(assets), 1)
            self.assertEqual(assets[0]["content"], SVG)
            self.assertEqual(assets[0]["origins"], [
                {"module": "base", "source": "icon.svg"}])
            self.assertIn("flowchart", self.render(result))

    def test_extension_only_no_base_individuals(self) -> None:
        source = graph("p:n a b:Node . p:s a x:Special .")
        result = self.project(source, view(visibleModules=["ext"]))
        self.assertEqual(self.individuals(result), {str(PROJECT.s)})
        self.assertIn("#ABCD12", self.render(result))

    def test_excluded_module_does_not_remove_base_classes(self) -> None:
        source = graph("p:n a b:Node . p:s a x:Special .")
        result = self.project(source, view(visibleModules=["base"]))
        self.assertEqual(self.individuals(result), {str(PROJECT.n)})

    def test_missing_specialist_backend_no_invented_representation(self) -> None:
        source = graph("p:n a b:Node . p:s a x:Special .")
        result = self.project(source, modules=("base",))
        self.assertEqual(self.individuals(result), {str(PROJECT.n)})
        self.assertIn("NO_CLASS_STYLE", {d["code"] for d in result.diagnostics})
        self.assertIn("flowchart", self.render(result))

    def test_empty_selection_renderable(self) -> None:
        result = self.project(graph("p:n a b:Node ."), view(visibleModules=[]))
        self.assertEqual(self.individuals(result), set())
        self.assertIn("flowchart", self.render(result))

    def test_composed_target_role_missing_is_local_warning(self) -> None:
        source = graph("p:a a b:Parent ; b:hasChild p:c . "
                       "p:c a b:Node, b:Child . p:other a b:Node .")
        config = view(classes={"include": None, "exclude": [str(BASE.Child)],
                               "includeSubclasses": False, "excludeSubclasses": True})
        result = self.project(source, config)
        self.assertEqual(self.individuals(result), {str(PROJECT.a), str(PROJECT.c),
                                                   str(PROJECT.other)})
        self.assertIn("VIZ-COMPOSED-TARGET-NOT-REPRESENTABLE",
                      {d["code"] for d in result.diagnostics})
        self.assertNotIn("Children", self.render(result))
        self.assertIn("flowchart", self.render(result))

    def test_voluntarily_excluded_target_not_reintroduced(self) -> None:
        source = graph("p:a a b:Parent ; b:hasChild p:c . p:c a b:Child .")
        result = self.project(source, view(individuals={
            "include": None, "exclude": [str(PROJECT.c)]}))
        self.assertEqual(self.individuals(result), {str(PROJECT.a)})
        self.assertFalse(result.diagnostics)
        self.assertNotIn("Children", self.render(result))

    def test_ambiguity_omits_individual_not_other_nodes(self) -> None:
        source = graph("p:n a b:Node, b:Other . p:o a b:Node .")
        result = self.project(source)
        self.assertEqual(self.individuals(result), {str(PROJECT.o)})
        self.assertIn("AMBIGUOUS_CLASS_STYLE",
                      {d["code"] for d in result.diagnostics})

    def test_undefined_style_does_not_prevent_other_nodes(self) -> None:
        result = self.project(graph("p:n a b:Node . p:z a b:NoStyle ."))
        self.assertEqual(self.individuals(result), {str(PROJECT.n)})
        self.assertIn("NO_CLASS_STYLE", {d["code"] for d in result.diagnostics})

    def test_prefix_conflict_preserves_iris_and_input(self) -> None:
        source = Graph().parse(data=f"""
            @prefix b: <urn:wrong:> . @prefix alt: <{BASE}> .
            @prefix p: <{PROJECT}> .
            p:n a alt:Node . p:wrong a b:Node .
        """, format="turtle")
        triples, bindings = frozenset(source), tuple(source.namespaces())
        result = self.project(source)
        self.assertEqual(self.individuals(result), {str(PROJECT.n)})
        self.assertEqual(frozenset(source), triples)
        self.assertEqual(tuple(source.namespaces()), bindings)

    def test_repeat_and_rule_order_deterministic(self) -> None:
        source = graph("p:n a b:Node . p:s a x:Special .")
        before = self.catalog.report()
        one = self.project(source)
        self.catalog = self.compile(reverse=True)
        two = self.project(source)
        self.assertEqual(self.catalog.report(), before)
        self.assertEqual(one.model.revision, two.model.revision)
        self.assertEqual(one.diagnostics, two.diagnostics)
        self.assertEqual(self.render(one), self.render(two))

    def test_captured_prefixes_are_part_of_catalog_revision(self) -> None:
        report = self.catalog.report()
        self.assertEqual(report["schema"], "ddta-graphic-catalog-v2")
        self.assertEqual(report["prefixes"], PREFIXES)
        extended = self.compile(prefixes={**PREFIXES, "unused": "urn:unused:"})
        self.assertNotEqual(extended.revision, self.catalog.revision)

    def test_missing_dependency_is_not_semantic_filter(self) -> None:
        with self.assertRaisesRegex(RuleError, "prerequisites"):
            prepare_rules(self.catalog, projection_modules=["ext"])

    def test_strict_interactive_policy_is_explicitly_unavailable(self) -> None:
        with self.assertRaisesRegex(RuleError, "Invalid visualization view"):
            self.project(graph("p:n a b:Node ."), view(validationPolicy="strict"))

    def test_selected_configuration_and_catalog_not_mutated(self) -> None:
        source = graph("p:n a b:Node . p:s a x:Special .")
        config = view(visibleModules=["ext"])
        old = deepcopy(config)
        report = self.catalog.report()
        self.project(source, config)
        self.assertEqual(config, old)
        self.assertEqual(self.catalog.report(), report)


if __name__ == "__main__":
    unittest.main()
