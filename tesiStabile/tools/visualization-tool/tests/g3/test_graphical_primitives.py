"""VIS-IR01/02: generic primitives, independent of ontology names."""
from __future__ import annotations

import unittest

from rdflib import Literal, Namespace

from ddta_viz.layout_plan import bind_edges
from ddta_viz.primitive_features import binary_parts, logical_shape, selected_marker

X = Namespace("urn:graphic-fixture:")


class PrimitiveTests(unittest.TestCase):
    """Check declared selection and occurrence binding in isolation."""

    def setUp(self) -> None:
        self.record = {
            "target": "x:Marker", "node": {"shape": "kind-dependent"},
            "projection": {"kindProperty": "x:mode", "splitMarker": {
                "background": "#FFFFFF", "byKind": {
                    "B": {"shape": "circle", "text": "B", "strokePattern": "solid"}}}},
            "style": {"stroke": "#123456"},
        }
        self.rules = {"selector": {
            "target": "x:Marker",
            "selector": {"datatypeProperty": "x:mode", "allowedValues": ["A"]},
            "node": {"shape": "ellipse"}, "style": {"fill": "#EEDDCC"},
            "label": {"textFrom": "x:mode"},
        }}
        self.composition = {"container": {"parts": {
            "left": {"relation": "x:left", "renderUsingClass": "x:Part"},
            "right": {"relation": "x:right", "renderUsingClass": "x:Part"},
            "operator": {"property": "x:op", "values": ["AND"],
                         "graphic": "diamond", "rdfIndividual": False,
                         "fill": "#FFFFFF"},
        }}}
        self.values = {"x:left": [X.left], "x:right": [X.right],
                       "x:op": [Literal("AND")]}

    def parts(self):
        """Invoke binary projection using only explicit fixture assertions."""
        return binary_parts(
            self.composition, X.subject, lambda _s, p: self.values[p],
            lambda _s, _c: True, {"x:op": "AND"}, {X.left, X.right},
        )

    def test_explicit_selector(self):
        marker = selected_marker(self.record, self.rules, {"x:mode": "A"})
        self.assertEqual((marker["shape"], marker["text"]), ("capsule", "A"))

    def test_split_marker(self):
        marker = selected_marker(self.record, self.rules, {"x:mode": "B"})
        self.assertEqual(marker["shape"], "circle")
        self.assertEqual(marker["style"]["stroke"], "#123456")
        self.assertNotIn("fill", self.record["style"])

    def test_unknown_marker_is_not_guessed(self):
        self.assertIsNone(selected_marker(self.record, self.rules, {"x:mode": "C"}))

    def test_missing_part_is_not_inferred(self):
        self.values["x:right"] = []
        self.assertIsNone(self.parts())

    def test_ambiguous_operator_is_not_selected(self):
        self.values["x:op"].append(Literal("OR"))
        self.assertIsNone(self.parts())

    def test_shared_rdf_part_retains_two_roles(self):
        self.values["x:right"] = [X.left]
        parts = self.parts()
        self.assertEqual([x["iri"] for x in parts["children"]], [str(X.left)] * 2)
        self.assertNotEqual(parts["children"][0]["relation"], parts["children"][1]["relation"])
        self.assertEqual(parts["operator"]["shape"], logical_shape("diamond"))

    def test_scope_and_explicit_endpoint(self):
        child = {"kind": "individual", "iri": str(X.child),
                 "occurrence": "selected", "children": []}
        owner = {"kind": "individual", "iri": str(X.owner),
                 "occurrence": "owner", "children": [child]}
        other = dict(child, occurrence="other")
        edge = {"kind": "derived-start-marker", "predicate": "x:entry",
                "source": str(X.owner), "target": str(X.child),
                "targetOccurrence": "selected"}
        self.assertEqual(bind_edges({"roots": [owner, other], "edges": [edge]}),
                         {"owner": [(edge, "owner", "selected")]})


if __name__ == "__main__":
    unittest.main()
