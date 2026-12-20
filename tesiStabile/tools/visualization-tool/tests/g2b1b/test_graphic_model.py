"""VIS-IR01/02/03 and VIS-API01/02: independent model and result boundary."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

import yaml

from ddta_viz.catalog import Catalog
from ddta_viz.errors import RuleError, UnsupportedShapeError
from ddta_viz.graphic_model import GraphicModel
from ddta_viz.model_builder import build_graphic_model
from ddta_viz.render_mermaid import MermaidPresentation, render, render_model, shape
from ddta_viz.result import RenderedArtifact, make_result, validate_result

BASE = "https://example.invalid/"
CLASS = {"record": "class-style", "module": "fixture", "target": "ex:Thing",
         "node": {"shape": "rounded"},
         "style": {"fill": "#FFFFFF", "stroke": "#123456"},
         "container": {"renderer": "mermaid-subgraph"}}
RELATION = {"record": "relation-style", "module": "fixture", "target": "ex:links",
            "representation": {"type": "directed-edge", "stroke": "#123456"},
            "label": {"text": "links"}}
SYMBOL = {"record": "relation-style", "module": "fixture", "target": "ex:realizes",
          "representation": {"type": "semantic-relation-with-visual-symbol",
                             "symbolSource": "symbol.svg"},
          "label": {"text": "realizes"},
          "layout": {"graphicalOuterContainer": True, "subjectBelowObject": True}}
GLOBAL = {"record": "global-label-style", "module": "fixture",
          "mermaid": {"htmlLabels": True, "labelTemplate":
                      "<div><span>{name}</span><span>{rdfType}</span></div>"}}
INLINE = {"record": "relation-style", "module": "fixture", "target": "ex:reference",
          "representation": {"type": "inline-reference", "label": "ref",
                             "labelColor": "#123456", "fill": "#FFFFFF",
                             "stroke": "#123456", "color": "#123456",
                             "cornerRadius": 5, "order": "iri",
                             "display": "qname-or-iri", "drawEdge": False}}


def node(identifier: str, individual: str, children: list | None = None) -> dict:
    """Create one occurrence, intentionally distinct from the IRI."""
    return {"kind": "individual", "occurrence": identifier,
            "iri": BASE + individual, "name": individual, "rdfType": "ex:Thing",
            "types": ["ex:Thing"], "attributes": {}, "role": None,
            "children": children or []}


def fixture() -> dict:
    """Return a fresh existing projection with three graphical occurrences."""
    first = node("O_first", "a")
    second = node("O_second", "b")
    shared = node("O_shared", "a")
    parent = node("O_parent", "parent", [first, second])
    return {"schema": "ddta-graph-ir-v2", "roots": [parent, shared],
            "termIris": {key: BASE + key.split(":")[1]
                         for key in ("ex:Thing", "ex:links", "ex:realizes", "ex:reference")},
            "edges": [{"kind": "directed-edge", "predicate": "ex:links",
                       "rdfSubject": BASE + "a", "rdfObject": BASE + "b",
                       "source": BASE + "a", "target": BASE + "b", "rule": deepcopy(RELATION)}],
            "realizationPlacements": []}


class FixtureCase(unittest.TestCase):
    """Shared isolated catalog setup for the model and result tests."""

    def setUp(self) -> None:
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        directory = Path(self.folder.name)
        (directory / "symbol.svg").write_bytes(
            b'<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"/>'
        )
        self.path = directory / "rules.yaml"
        self.path.write_text(yaml.safe_dump({"records": [
            CLASS, RELATION, SYMBOL, GLOBAL, INLINE,
        ]}), encoding="utf-8")
        self.catalog = Catalog([self.path])
        self.options = MermaidPresentation.from_catalog(self.catalog)

    def model(self, source: dict | None = None) -> GraphicModel:
        """Build one fresh snapshot."""
        return build_graphic_model(source if source is not None else fixture(), self.catalog)

class ModelTests(FixtureCase):
    """Test a genuinely detached model, with the original Catalog API."""

    def test_shared_rdf_identity_and_scope(self) -> None:
        data = self.model().to_dict()
        self.assertEqual(data["elements"]["O_first"]["individualIri"], BASE + "a")
        self.assertEqual(data["elements"]["O_shared"]["individualIri"], BASE + "a")
        self.assertEqual(data["elements"]["O_first"]["typeIris"], [BASE + "Thing"])
        self.assertEqual(data["connections"][0]["scope"], "O_parent")
        self.assertEqual(data["connections"][0]["source"], "O_first")
        self.assertEqual(data["connections"][0]["rdfReference"]["predicate"], BASE + "links")
        self.assertTrue(data["iriReferencesResolved"])

    def test_immutable_snapshot_and_input(self) -> None:
        source = fixture()
        before = deepcopy(source)
        model = self.model(source)
        self.assertEqual(source, before)
        revision = model.revision
        source["roots"].clear()
        model.to_dict()["elements"].clear()
        self.assertEqual(model.revision, revision)
        self.assertTrue(model.to_dict()["elements"])

    def test_roundtrip_exact_and_no_backend_markup(self) -> None:
        source = fixture()
        model = self.model(source)
        restored = GraphicModel.from_dict(json.loads(json.dumps(model.to_dict())))
        self.assertEqual(model.revision, restored.revision)
        self.assertEqual(render_model(restored, self.options), render(source, self.catalog))
        public = json.dumps(restored.to_dict())
        for marker in ("mermaid-subgraph", "classDef", "labelTemplate", "<div>"):
            self.assertNotIn(marker, public)

    def test_empty_model(self) -> None:
        self.assertEqual(self.model(dict(fixture(), roots=[], edges=[])).to_dict()["roots"], [])

    def test_duplicate_occurrence_rejected(self) -> None:
        ir = fixture()
        ir["roots"].append(deepcopy(ir["roots"][0]["children"][0]))
        with self.assertRaises(RuleError):
            self.model(ir)

    def test_unsupported_declared_shape_preserves_domain_error(self) -> None:
        """A shape rejected before rendering still raises the graphical error."""
        self.catalog.classes["ex:Thing"]["node"]["shape"] = "new-shape-not-defined"
        with self.assertRaisesRegex(UnsupportedShapeError, "new-shape-not-defined"):
            self.model()
        # Exact pre-existing native regression expectation, not a weaker
        # assertion on the presence of the offending shape alone.
        with self.assertRaisesRegex(RuleError, "Forma Mermaid non supportata") as error:
            render(fixture(), self.catalog)
        self.assertEqual(
            str(error.exception),
            "Forma Mermaid non supportata dallo standard: new-shape-not-defined",
        )
        self.assertIsInstance(error.exception.__cause__, UnsupportedShapeError)

    def test_invalid_public_model_shape_raises_domain_error(self) -> None:
        """Invalid transported payloads obey the same graphical boundary."""
        data = self.model().to_dict()
        data["elements"]["O_first"]["shape"] = "new-shape-not-defined"
        with self.assertRaisesRegex(UnsupportedShapeError, "new-shape-not-defined") as error:
            GraphicModel.from_dict(data)
        self.assertEqual(error.exception.shape, "new-shape-not-defined")
        self.assertNotIn("Mermaid", str(error.exception))

    def test_backend_shape_error_matches_original_diagnostic(self) -> None:
        """A direct backend rejection and the migration facade agree."""
        with self.assertRaisesRegex(RuleError, "Forma Mermaid non supportata") as error:
            shape("new-shape-not-defined")
        self.assertEqual(
            str(error.exception),
            "Forma Mermaid non supportata dallo standard: new-shape-not-defined",
        )

    def test_wrong_version_rejected(self) -> None:
        data = self.model().to_dict()
        data["schema"] = "ddta-graphic-model-v99"
        with self.assertRaises(ValueError):
            GraphicModel.from_dict(data)

    def test_cycle_rejected(self) -> None:
        data = self.model().to_dict()
        data["elements"]["O_parent"]["children"].append("O_parent")
        with self.assertRaises(RuleError):
            GraphicModel.from_dict(data)

    def test_missing_endpoint_rejected_at_public_boundary(self) -> None:
        data = self.model().to_dict()
        data["connections"][0]["target"] = "O_missing"
        with self.assertRaises(RuleError):
            GraphicModel.from_dict(data)

    def test_unattached_element_rejected(self) -> None:
        data = self.model().to_dict()
        data["roots"].remove("O_shared")
        with self.assertRaises(RuleError):
            GraphicModel.from_dict(data)

    def test_invalid_visual_chain_rejected(self) -> None:
        data = self.model().to_dict()
        data["connections"][0]["segments"][0]["source"] = "O_shared"
        with self.assertRaises(RuleError):
            GraphicModel.from_dict(data)

    def test_layout_cannot_assert_relation(self) -> None:
        data = self.model().to_dict()
        data["connections"][0]["kind"] = "layout"
        with self.assertRaises(RuleError):
            GraphicModel.from_dict(data)

    def test_realization_symbol_and_detached_assets(self) -> None:
        process, function = node("O_process", "p"), node("O_function", "f")
        ir = dict(fixture(), roots=[{
            "kind": "realization-layout", "rule": deepcopy(SYMBOL), "key": "ex:realizes",
            "process": process, "function": function, "direction": "BT",
            "children": [process, function],
        }], edges=[], realizationPlacements=[[BASE + "p", BASE + "f", "ex:realizes"]])
        model = self.model(ir)
        data = model.to_dict()
        relations = [e for e in data["connections"] if e["kind"] == "relation"]
        self.assertEqual(len(relations), 1)
        self.assertEqual(relations[0]["rdfReference"]["subject"], BASE + "p")
        self.assertEqual(relations[0]["rdfReference"]["object"], BASE + "f")
        self.assertFalse(relations[0]["segments"])
        symbol = data["elements"][relations[0]["symbol"]]
        self.assertIsNone(symbol["individualIri"])
        self.assertTrue(all(c["rdfReference"] is None for c in data["connections"]
                            if c["kind"] == "layout"))
        original = render_model(model, self.options)
        self.folder.cleanup()
        self.assertEqual(render_model(GraphicModel.from_dict(data), self.options), original)
        self.assertIn("data:image/svg+xml;base64,", original)
        self.assertIn("~~~", original)
        asset = next(iter(data["assets"].values()))
        asset["content"] += " "
        with self.assertRaises(RuleError):
            GraphicModel.from_dict(data)

    def test_standalone_symbol_relation_is_one_logical_connection(self) -> None:
        ir = fixture()
        ir["edges"][0].update(kind="semantic-relation-with-visual-symbol",
                              predicate="ex:realizes", rule=deepcopy(SYMBOL))
        data = self.model(ir).to_dict()
        relation = data["connections"][0]
        self.assertEqual(len(relation["segments"]), 3)
        self.assertEqual(len(relation["decorations"]), 2)
        for identifier in relation["decorations"]:
            self.assertIsNone(data["elements"][identifier]["individualIri"])

    def test_inline_reference_no_invented_node(self) -> None:
        ir = fixture()
        ir["roots"][0]["children"][0]["inlineReferences"] = [
            {"predicate": "ex:reference", "iri": BASE + "other", "display": "ex:other"}
        ]
        data = self.model(ir).to_dict()
        ref = data["elements"]["O_first"]["label"]["references"][0]["values"][0]
        self.assertEqual(ref["rdfReference"]["predicate"], BASE + "reference")
        self.assertNotIn(BASE + "other", {e["individualIri"] for e in data["elements"].values()})

    def test_projected_edge_preserves_rdf_direction(self) -> None:
        ir = fixture()
        ir["edges"][0].update({
            "kind": "projection-edge", "source": BASE + "b", "target": BASE + "a",
            "renderRole": "inputEdge", "label": "INPUT",
            "projectionRule": "fixture-projection", "projectionModule": "fixture",
            "rule": {
                "inputEdge": {"label": "INPUT", "direction": "forward"},
                "labelStyle": {"representation": "rounded-inline-node", "shape": "rounded",
                               "fill": "#FFF", "stroke": "#333", "color": "#333",
                               "strokeWidth": 1, "cornerRadius": 4},
                "line": {"stroke": "#333"},
            },
        })
        relation = self.model(ir).to_dict()["connections"][0]
        self.assertEqual(relation["source"], "O_second")
        self.assertEqual(relation["rdfReference"]["subject"], BASE + "a")
        self.assertEqual(relation["rdfReference"]["kind"], "projection")
        self.assertEqual(relation["rdfReference"]["rule"]["key"], "fixture-projection")

    def test_unresolved_legacy_references_are_not_guessed(self) -> None:
        ir = fixture()
        ir.pop("termIris")
        data = self.model(ir).to_dict()
        self.assertFalse(data["iriReferencesResolved"])
        self.assertIsNone(data["connections"][0]["rdfReference"]["predicate"])
        self.assertEqual(data["elements"]["O_first"]["typeIris"], [])
        data["iriReferencesResolved"] = True
        with self.assertRaises(RuleError):
            GraphicModel.from_dict(data)


class ResultTests(FixtureCase):
    """Exercise the result envelope and its invariants."""

    def result(self, **overrides) -> dict:
        model = self.model()
        kwargs = dict(
            request_id="request", revisions={key: "fixture" for key in
                ("source", "sourceToken", "view", "knowledge", "renderer", "options")},
            model=model, artifact=RenderedArtifact("mermaid", "text/vnd.mermaid",
                                                   render_model(model, self.options)),
            diagnostics=[], statistics={"visualOccurrences": 4},
        )
        kwargs.update(overrides)
        return make_result(**kwargs)

    def test_success_and_artifact_hash(self) -> None:
        result = self.result()
        self.assertEqual(result["status"], "success")
        artifact = result["artifacts"][0]
        self.assertEqual(artifact["sha256"], sha256(artifact["content"].encode()).hexdigest())
        validate_result(result)

    def test_error_no_published_graph(self) -> None:
        result = self.result(model=None, artifact=None, diagnostics=[{
            "code": "VIZ-PARSE", "severity": "error", "phase": "acquisition",
            "message": "Invalid Turtle", "references": [],
        }])
        self.assertEqual(result["status"], "error")
        self.assertIsNone(result["graphicModel"])
        self.assertEqual(result["artifacts"], [])

    def test_error_must_have_diagnostic(self) -> None:
        with self.assertRaises(ValueError):
            self.result(model=None, artifact=None)

    def test_success_requires_both_model_and_artifact(self) -> None:
        with self.assertRaises(ValueError):
            self.result(artifact=None)

    def test_success_rejects_unresolved_iri(self) -> None:
        ir = fixture()
        ir.pop("termIris")
        with self.assertRaises(ValueError):
            self.result(model=self.model(ir))

    def test_artifact_tampering_rejected(self) -> None:
        result = self.result()
        result["artifacts"][0]["content"] += " "
        with self.assertRaises(ValueError):
            validate_result(result)

    def test_success_with_error_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.result(diagnostics=[{
                "code": "VIZ-CHECK", "severity": "error", "phase": "projection",
                "message": "Failure", "references": [],
            }])
