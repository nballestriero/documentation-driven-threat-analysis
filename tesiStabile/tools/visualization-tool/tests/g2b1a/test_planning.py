"""VIS-IR01/02: test extracted planning without RDF or Mermaid dependencies."""
from __future__ import annotations

import copy
import json
from types import SimpleNamespace
import unittest

from ddta_viz.appearance import plan_appearance, group_style, individual_style
from ddta_viz.errors import RuleError
from ddta_viz.layout_plan import bind_edges, container_id, group_id


def individual(iri: str, occurrence: str, children: list | None = None) -> dict:
    """One existing RDF occurrence in a graphical tree."""
    return {"kind": "individual", "iri": iri, "occurrence": occurrence,
            "rdfType": "fixture:Node", "attributes": {}, "children": children or []}


def group(key: str, children: list) -> dict:
    """A presentation group, not a new RDF individual."""
    return {"kind": "group", "key": key, "group": key,
            "groupRuleClass": "fixture:Node", "children": children}


def edge(source: str, target: str) -> dict:
    """One already declared edge."""
    return {"kind": "directed-edge", "predicate": "fixture:next",
            "source": source, "target": target}


def rules():
    """Minimal appearance contract fixture; no graph processing."""
    grouped = {"layout": {"groupOrder": ["contracts"], "contractsSideBySide": True},
               "styles": {"alias": {"inheritsFrom": "base", "stroke": "red"}}}
    record = {"node": {"style": "base"}, "style": {"fill": "white"},
              "container": {"cornerRadius": 4},
              "conditionalStyles": [{"when": {"property": "fixture:n",
                                              "operator": "greater-than", "value": 1},
                                     "fill": "blue"}]}
    return SimpleNamespace(classes={"fixture:Node": record},
                           groups={"fixture:Node": grouped},
                           group_rule=lambda cls: grouped)


class PlacementTests(unittest.TestCase):
    """Preserve grouping and stable occurrence scope."""

    def test_select_deepest_common_scope(self):
        outer = individual("urn:a", "a0")
        nested = group("inner", [individual("urn:a", "a1"),
                                 individual("urn:b", "b1")])
        ir = {"roots": [outer, nested], "edges": [edge("urn:a", "urn:b")]}
        binding, = bind_edges(ir)[group_id(nested)]
        self.assertEqual(binding[1:], ("a1", "b1"))

    def test_tie_break_and_root_scope(self):
        ir = {"roots": [individual("urn:a", "a2"), individual("urn:a", "a1"),
                        individual("urn:b", "b")], "edges": [edge("urn:a", "urn:b")]}
        self.assertEqual(bind_edges(ir)[None][0][1:], ("a1", "b"))

    def test_missing_endpoint_preserves_previous_omission(self):
        self.assertEqual(bind_edges({"roots": [individual("urn:a", "a")],
                                     "edges": [edge("urn:a", "urn:b")]}), {})

    def test_distinct_group_identity(self):
        first = group("same", [individual("urn:a", "a1")])
        other = group("same", [individual("urn:a", "a2")])
        self.assertNotEqual(group_id(first), group_id(other))

    def test_json_roundtrip_preserves_scope(self):
        root = group("outer", [individual("urn:a", "a"), individual("urn:b", "b")])
        ir = {"roots": [root], "edges": [edge("urn:a", "urn:b")]}
        self.assertEqual(bind_edges(ir), bind_edges(json.loads(json.dumps(ir))))

    def test_realization_already_represented_including_json_list(self):
        e = {"kind": "semantic-relation-with-visual-symbol",
             "predicate": "fixture:realizes", "source": "urn:a", "target": "urn:b",
             "rdfSubject": "urn:a", "rdfObject": "urn:b"}
        ir = {"roots": [individual("urn:a", "a"), individual("urn:b", "b")],
              "edges": [e], "realizationPlacements": [("urn:a", "urn:b", "fixture:realizes")]}
        self.assertEqual(bind_edges(ir), {})
        self.assertEqual(bind_edges(json.loads(json.dumps(ir))), {})

    def test_named_realization_copies_have_same_scope(self):
        a, b = individual("urn:a", "a"), individual("urn:b", "b")
        item = {"kind": "realization-layout", "rule": {"target": "fixture:realizes"},
                "process": a, "function": b, "children": [a, b]}
        ir = {"roots": [item], "edges": [edge("urn:a", "urn:b")]}
        decoded = json.loads(json.dumps(ir))
        self.assertEqual(container_id(item), container_id(decoded["roots"][0]))
        self.assertEqual(bind_edges(ir), bind_edges(decoded))

    def test_input_immutable(self):
        root = group("g", [individual("urn:a", "a"), individual("urn:b", "b")])
        ir = {"roots": [root], "edges": [edge("urn:a", "urn:b")]}
        before = copy.deepcopy(ir)
        bind_edges(ir)
        self.assertEqual(ir, before)


class AppearanceTests(unittest.TestCase):
    """Check declared style resolution independent of backend output."""

    def test_conditional_style_and_container(self):
        node = individual("urn:a", "a", [individual("urn:b", "b")])
        node["attributes"]["fixture:n"] = 2
        self.assertEqual(individual_style(node, rules()),
                         {"fill": "blue", "cornerRadius": 4})

    def test_group_inherits_style_and_direction(self):
        g = group("contracts", [individual("urn:a", "a")])
        g["styleRef"] = "alias"
        plan = plan_appearance({"roots": [g]}, rules())
        self.assertEqual(plan[group_id(g)].style, {"fill": "white", "stroke": "red"})
        self.assertEqual(plan[group_id(g)].direction, "LR")
        self.assertIn("a", plan)

    def test_missing_alias_fails(self):
        g = group("g", [])
        g["styleRef"] = "missing"
        with self.assertRaises(RuleError):
            group_style(g, rules())

    def test_appearance_does_not_mutate_catalog_or_ir(self):
        r = rules()
        ir = {"roots": [individual("urn:a", "a")]}
        before = copy.deepcopy((r.classes, r.groups, ir))
        plan = plan_appearance(ir, r)
        plan["a"].style["fill"] = "changed"
        self.assertEqual((r.classes, r.groups, ir), before)


if __name__ == "__main__":
    unittest.main()
