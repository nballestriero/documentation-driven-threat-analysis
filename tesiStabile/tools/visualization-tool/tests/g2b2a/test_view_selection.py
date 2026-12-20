"""VIS-SEL01/02: qualify graphical filters and the actual common RDF boundary."""
from __future__ import annotations

import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from rdflib import BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, RDFS, XSD

from ddta_viz.graphic_catalog import Catalog, Rule
from ddta_viz.graphic_catalog import Origin, compile_catalog, GuideSource
from ddta_viz.view_selection import SelectionError, select_view

A = Namespace("urn:base:")
B = Namespace("urn:special:")
P = Namespace("urn:project:")

ONTOLOGY_A = """
@prefix a: <urn:base:> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
a:Function a owl:Class .
a:Process a owl:Class .
a:Tag a owl:Class .
a:connects a owl:ObjectProperty .
a:labels a owl:ObjectProperty .
a:note a owl:DatatypeProperty .
"""
ONTOLOGY_B = """
@prefix a: <urn:base:> .
@prefix b: <urn:special:> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
b:SpecialFunction a owl:Class ; rdfs:subClassOf a:Function .
b:SubSpecialFunction a owl:Class ; rdfs:subClassOf b:SpecialFunction .
b:SpecialProcess a owl:Class ; rdfs:subClassOf a:Process .
b:SpecialTag a owl:NamedIndividual, a:Tag .
b:specialLink a owl:ObjectProperty .
"""
PROJECT = """
@prefix a: <urn:base:> .
@prefix b: <urn:special:> .
@prefix p: <urn:project:> .
p:root a a:Function ;
    a:connects p:child, p:process, p:specialOnly ;
    b:specialLink p:specialOnly ;
    a:labels p:ordinaryTag, b:SpecialTag ;
    a:note "ciao"@it .
p:child a a:Function ; a:connects p:grandchild .
p:grandchild a a:Function .
p:process a a:Process .
p:specialOnly a b:SubSpecialFunction .
p:both a a:Function, b:SpecialFunction .
p:specialProcess a b:SpecialProcess .
p:ordinaryTag a a:Tag .
b:SpecialTag a a:Tag .
"""


def view(**overrides) -> dict:
    """Return one independent resolved view; null and [] are distinct."""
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


def class_filter(*, include=None, exclude=(), subclasses=False) -> dict:
    """Build explicit class bounds for a test."""
    return {"include": None if include is None else list(map(str, include)),
            "exclude": list(map(str, exclude)), "includeSubclasses": subclasses,
            "excludeSubclasses": subclasses}


def selection_filter(*, include=None, exclude=()) -> dict:
    """Build explicit ordinary filter; keep None distinct from []."""
    return {"include": None if include is None else list(map(str, include)),
            "exclude": list(map(str, exclude))}


def focus(root=P.root, depth=None, properties=None) -> dict:
    """Build an explicit bounded graph neighborhood."""
    return {"root": str(root), "depth": depth,
            "properties": None if properties is None else list(map(str, properties))}


def rule_catalog() -> Catalog:
    """Build a fixture of the already acquired rule snapshot, not another loader."""
    body = {"record": "relation-style", "module": "base", "target": str(A.labels),
            "representation": {"type": "inline-reference"}}
    rule = Rule("base/relation-style/" + str(A.labels), "base", "relation-style",
                str(A.labels), "base", Origin("fixture.md", 0, 1),
                json.dumps(body), ())
    return Catalog((rule,), (("base", ()), ("special", ("base",))),
                   ("base", "special"), (), "fixture")


def fixture_registry(ontologies: tuple[Graph, ...]):
    """Deterministic lookup double for filter unit tests only.

    NativeRegistryTests independently exercise the actual Registry/loader.
    """
    categories = {}
    for symbol in (A.Function, A.Process, A.Tag):
        categories[str(symbol)] = ("base", "class")
    for term, category in ((A.connects, "object-property"), (A.labels, "object-property"),
                           (A.note, "datatype-property")):
        categories[str(term)] = ("base", category)
    for symbol in (B.SpecialFunction, B.SubSpecialFunction, B.SpecialProcess):
        categories[str(symbol)] = ("special", "class")
    categories[str(B.SpecialTag)] = ("special", "individual")
    categories[str(B.specialLink)] = ("special", "object-property")

    def lookup(iri, active_only=False):
        result = categories.get(iri)
        return () if result is None else (
            SimpleNamespace(module=result[0], categories={result[1]}),
        )

    from ddta_rdf import materialize_graph

    hierarchy = materialize_graph(
        triple for graph in ontologies for triple in graph
    )
    return SimpleNamespace(documents={"base": "fixtureA", "special": "fixtureB"},
                           lookup=lookup, graph=Mock(return_value=hierarchy))


class FilterTests(unittest.TestCase):
    """Actual RDFLib terms and graph plus isolated Registry lookup fixture."""

    def setUp(self) -> None:
        self.graph = Graph().parse(data=PROJECT, format="turtle")
        self.ontologies = (Graph().parse(data=ONTOLOGY_A, format="turtle"),
                           Graph().parse(data=ONTOLOGY_B, format="turtle"))
        self.registry = fixture_registry(self.ontologies)
        self.catalog = rule_catalog()

    def select(self, config: dict):
        """Invoke the same selector as production."""
        return select_view(self.graph, self.registry, self.catalog, config)

    def test_default_preserves_all_assertions_and_namespaces(self) -> None:
        before = frozenset(self.graph)
        result = self.select(view())
        self.assertEqual(result.triples, before)
        self.assertEqual(dict(result.graph().namespaces()).get("a"), URIRef(A))
        self.assertEqual(result.statistics["excludedByView"], 0)
        result.graph().remove((None, None, None))
        self.assertEqual(frozenset(self.graph), before)
        self.assertEqual(result.triples, before)

    def test_empty_modules_is_empty_not_all(self) -> None:
        self.assertEqual(self.select(view(visibleModules=[])).triples, frozenset())

    def test_module_filter_does_not_promote_specialization(self) -> None:
        selected = self.select(view(visibleModules=["base"])).graph()
        self.assertIn((P.both, RDF.type, A.Function), selected)
        self.assertNotIn((P.both, RDF.type, B.SpecialFunction), selected)
        self.assertNotIn((P.specialOnly, None, None), selected)
        self.assertNotIn((P.root, B.specialLink, None), selected)
        self.assertIn((P.process, RDF.type, A.Process), selected)
        self.assertNotIn((P.root, A.labels, B.SpecialTag), selected)
        self.assertIn((P.root, A.labels, P.ordinaryTag), selected)

    def test_visibility_uses_iri_ownership_not_prefix_or_dependency(self) -> None:
        self.graph.bind("misleading", B)
        selected = self.select(view(visibleModules=["special"])).graph()
        self.assertIn((P.specialOnly, RDF.type, B.SubSpecialFunction), selected)
        self.assertIn((P.both, RDF.type, B.SpecialFunction), selected)
        self.assertNotIn((P.both, RDF.type, A.Function), selected)
        self.assertNotIn((P.root, None, None), selected)

    def test_class_include_and_inline_characterization_independent(self) -> None:
        result = self.select(view(classes=class_filter(include=[A.Function]))).graph()
        self.assertIn((P.root, RDF.type, A.Function), result)
        self.assertNotIn((P.process, None, None), result)
        self.assertNotIn((P.specialOnly, None, None), result)
        self.assertIn((P.root, A.labels, B.SpecialTag), result)
        self.assertIn((B.SpecialTag, RDF.type, A.Tag), result)

    def test_subclasses_explicit_transitive_and_no_inference(self) -> None:
        result = self.select(view(classes=class_filter(include=[A.Function],
                                                       subclasses=True))).graph()
        self.assertIn((P.specialOnly, RDF.type, B.SubSpecialFunction), result)
        self.assertNotIn((P.specialOnly, RDF.type, A.Function), result)
        self.assertNotIn((P.process, None, None), result)

    def test_exclusion_precedes_inclusion_and_expands(self) -> None:
        result = self.select(view(classes=class_filter(
            include=[A.Function, A.Process], exclude=[A.Process], subclasses=True
        ))).graph()
        self.assertNotIn((P.process, None, None), result)
        self.assertNotIn((P.specialProcess, None, None), result)
        self.assertIn((P.specialOnly, RDF.type, B.SubSpecialFunction), result)

    def test_empty_classes_is_empty(self) -> None:
        self.assertFalse(self.select(view(classes=class_filter(include=[]))).triples)

    def test_property_selection_preserves_type_identity(self) -> None:
        graph = self.select(view(properties=selection_filter(include=[A.connects]))).graph()
        self.assertIn((P.root, RDF.type, A.Function), graph)
        self.assertIn((P.root, A.connects, P.child), graph)
        self.assertNotIn((P.root, A.labels, None), graph)
        self.assertNotIn((P.ordinaryTag, None, None), graph)
        self.assertNotIn((P.root, A.note, None), graph)

    def test_empty_property_list_keeps_types_not_relations(self) -> None:
        result = self.select(view(properties=selection_filter(include=[])))
        self.assertTrue(result.triples)
        self.assertTrue(all(predicate == RDF.type for _, predicate, _ in result.triples))
        self.assertNotIn((P.ordinaryTag, RDF.type, A.Tag), result.triples)

    def test_individual_selection_keeps_only_induced_links(self) -> None:
        result = self.select(view(individuals=selection_filter(include=[P.root, P.child]))).graph()
        self.assertIn((P.root, A.connects, P.child), result)
        self.assertNotIn((P.child, A.connects, P.grandchild), result)
        self.assertIn((P.root, A.labels, P.ordinaryTag), result)
        self.assertNotIn((P.grandchild, None, None), result)

    def test_individual_exclusion_applies_to_characterization(self) -> None:
        result = self.select(view(individuals=selection_filter(exclude=[B.SpecialTag]))).graph()
        self.assertNotIn((P.root, A.labels, B.SpecialTag), result)
        self.assertNotIn((B.SpecialTag, None, None), result)
        self.assertIn((P.root, RDF.type, A.Function), result)

    def test_empty_individual_inclusion_is_empty(self) -> None:
        self.assertFalse(self.select(view(individuals=selection_filter(include=[]))).triples)

    def test_characterizations_are_not_standalone_when_hidden(self) -> None:
        result = self.select(view(characterizations=selection_filter(include=[]))).graph()
        self.assertNotIn((P.ordinaryTag, None, None), result)
        self.assertNotIn((B.SpecialTag, None, None), result)
        self.assertIn((P.root, RDF.type, A.Function), result)

    def test_characterization_include_and_exclude(self) -> None:
        result = self.select(view(characterizations=selection_filter(
            include=[P.ordinaryTag, B.SpecialTag], exclude=[P.ordinaryTag]
        ))).graph()
        self.assertIn((P.root, A.labels, B.SpecialTag), result)
        self.assertNotIn((P.root, A.labels, P.ordinaryTag), result)

    def test_focus_depth_zero_preserves_metadata_not_neighbors(self) -> None:
        result = self.select(view(focus=focus(depth=0))).graph()
        self.assertIn((P.root, RDF.type, A.Function), result)
        self.assertNotIn((P.child, None, None), result)
        self.assertIn((P.root, A.labels, P.ordinaryTag), result)
        self.assertIn((P.root, A.note, Literal("ciao", lang="it")), result)

    def test_focus_depth_and_inverse_navigation(self) -> None:
        result = self.select(view(focus=focus(P.child, 1, [A.connects]))).graph()
        self.assertIn((P.child, A.connects, P.grandchild), result)
        self.assertIn((P.root, A.connects, P.child), result)
        self.assertNotIn((P.process, None, None), result)

    def test_focus_does_not_cross_hidden_properties_or_characterizations(self) -> None:
        result = self.select(view(focus=focus(depth=None),
                                  properties=selection_filter(exclude=[A.connects, B.specialLink]))).graph()
        self.assertNotIn((P.child, None, None), result)
        self.assertIn((P.root, A.labels, B.SpecialTag), result)

    def test_excluded_focus_empty_not_fallback_to_all(self) -> None:
        result = self.select(view(focus=focus(),
                                  individuals=selection_filter(exclude=[P.root])))
        self.assertFalse(result.triples)

    def test_query_is_delegated_and_type_assertions_not_reintroduced(self) -> None:
        subset = frozenset({(P.root, A.connects, P.child)})
        with patch("ddta_viz.view_selection.select_triples", return_value=subset) as query:
            result = self.select(view(query="CONSTRUCT WHERE {?s <urn:base:connects> ?o}"))
            query.assert_called_once_with(frozenset(self.graph),
                                          "CONSTRUCT WHERE {?s <urn:base:connects> ?o}")
        self.assertEqual(result.triples, subset)
        self.assertEqual(result.statistics["excludedByQuery"], len(self.graph) - 1)

    def test_literals_and_blank_nodes_not_reconstructed(self) -> None:
        b = BNode()
        self.graph.add((b, A.note, Literal("01", datatype=XSD.integer, normalize=False)))
        result = self.select(view(properties=selection_filter(include=[A.note])))
        self.assertIn((b, A.note, Literal("01", datatype=XSD.integer, normalize=False)),
                      result.triples)
        self.assertIn((P.root, A.note, Literal("ciao", lang="it")), result.triples)

    def test_unknown_configuration_fails(self) -> None:
        cases = [
            view(visibleModules=["missing"]),
            view(classes=class_filter(include=[URIRef("urn:missing")])),
            view(properties=selection_filter(exclude=[URIRef("urn:missing")])),
            view(individuals=selection_filter(include=[URIRef("urn:missing")])),
            view(characterizations=selection_filter(include=[URIRef("urn:missing")])),
            view(characterizations=selection_filter(include=[A.Function])),
            view(properties=selection_filter(include=[RDF.type])),
            view(focus=focus(properties=[RDF.type])),
            view(focus=focus(URIRef("urn:missing"))),
            view(focus=focus(properties=[URIRef("urn:missing")])),
            view(variants={"relation-style/urn:base:labels": "example"}),
        ]
        for config in cases:
            with self.subTest(config=config), self.assertRaises(SelectionError):
                self.select(config)

    def test_hierarchy_is_obtained_from_registry_only_when_requested(self) -> None:
        self.select(view())
        self.registry.graph.assert_not_called()
        result = self.select(view(classes=class_filter(
            include=[A.Function], subclasses=True
        ))).graph()
        self.registry.graph.assert_called_once_with(active_only=False)
        self.assertIn((P.specialOnly, RDF.type, B.SubSpecialFunction), result)

    def test_filter_input_order_independent(self) -> None:
        first = view(classes=class_filter(include=[A.Function, B.SpecialFunction]),
                     visibleModules=["base", "special"])
        second = view(classes=class_filter(include=[B.SpecialFunction, A.Function]),
                      visibleModules=["special", "base"])
        self.assertEqual(self.select(first).triples, self.select(second).triples)

    def test_explicit_multitype_class_exclusion_retains_compatible_type(self) -> None:
        result = self.select(view(classes=class_filter(exclude=[B.SpecialFunction]))).graph()
        self.assertIn((P.both, RDF.type, A.Function), result)
        self.assertNotIn((P.both, RDF.type, B.SpecialFunction), result)

    def test_project_declared_subclass_not_used_as_vocabulary(self) -> None:
        self.graph.add((B.SpecialProcess, RDFS.subClassOf, A.Function))
        result = self.select(view(classes=class_filter(include=[A.Function],
                                                       subclasses=True))).graph()
        self.assertNotIn((P.specialProcess, None, None), result)


class NativeRegistryTests(unittest.TestCase):
    """Use actual common Registry and local query service on the native PC."""

    def setUp(self) -> None:
        from ddta_vocabulary.api import OntologySource, load_vocabulary
        self.ontologies = (Graph().parse(data=ONTOLOGY_A, format="turtle"),
                           Graph().parse(data=ONTOLOGY_B, format="turtle"))
        self.registry = load_vocabulary([
            OntologySource("base", "base.ttl", self.ontologies[0]),
            OntologySource("special", "special.ttl", self.ontologies[1]),
        ])
        self.graph = Graph().parse(data=PROJECT, format="turtle")
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        guide = Path(self.temp.name) / "base.md"
        guide.write_text(
            "```yaml ddta-visualization\nrecord: relation-style\nmodule: base\n"
            'target: "urn:base:labels"\nrepresentation:\n  type: inline-reference\n'
            "```\n", encoding="utf-8"
        )
        empty = Path(self.temp.name) / "special.md"
        empty.write_text("# Specialized module (no primary graphical rules)\n",
                         encoding="utf-8")
        self.catalog = compile_catalog(
            self.registry, [GuideSource("base.md", "base", guide),
                            GuideSource("special.md", "special", empty)],
            prefixes={}, dependencies={"base": [], "special": ["base"]},
        )

    def select(self, config: dict):
        return select_view(self.graph, self.registry, self.catalog, config)

    def test_actual_registry_module_ownership_and_multitype(self) -> None:
        graph = self.select(view(visibleModules=["base"])).graph()
        self.assertIn((P.both, RDF.type, A.Function), graph)
        self.assertNotIn((P.both, RDF.type, B.SpecialFunction), graph)
        self.assertNotIn((P.specialOnly, None, None), graph)
        self.assertNotIn((P.root, B.specialLink, None), graph)

    def test_actual_registry_specialized_characterization(self) -> None:
        graph = self.select(view(visibleModules=["base"])).graph()
        self.assertIn((P.root, A.labels, P.ordinaryTag), graph)
        self.assertNotIn((P.root, A.labels, B.SpecialTag), graph)

    def test_actual_subclass_expansion(self) -> None:
        result = self.select(view(classes=class_filter(include=[A.Function],
                                                       subclasses=True))).graph()
        self.assertIn((P.specialOnly, RDF.type, B.SubSpecialFunction), result)
        self.assertNotIn((P.specialOnly, RDF.type, A.Function), result)
        self.assertNotIn((P.process, None, None), result)

    def test_real_construct_subset(self) -> None:
        result = self.select(view(query="CONSTRUCT WHERE {?s <urn:base:connects> ?o}"))
        self.assertEqual(result.triples,
                         frozenset(self.graph.triples((None, A.connects, None))))

    def test_real_construct_and_class_selection_never_add_type(self) -> None:
        result = self.select(view(query="CONSTRUCT WHERE {?s <urn:base:connects> ?o}",
                                  classes=class_filter(include=[A.Function])))
        self.assertFalse(result.triples)

    def test_shared_query_rejects_non_construct_and_new_triples(self) -> None:
        from ddta_rdf import RdfQueryError
        for query in ("SELECT * WHERE {?s ?p ?o}",
                      "CONSTRUCT {?s <urn:new> ?o} WHERE {?s <urn:base:connects> ?o}",
                      "CONSTRUCT {?s ?p ?o} WHERE { SERVICE <https://invalid.invalid/> {?s ?p ?o} }"):
            with self.subTest(query=query), self.assertRaises(RdfQueryError):
                self.select(view(query=query))


if __name__ == "__main__":
    unittest.main()
