"""Integration of document navigation and composition with the single LSP."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rdflib import Graph, URIRef
from ddta_workspace.lsp_server import Server
from test_documentation_workspace import FRAMEWORK
from test_documentation_diagnostics import document

MR = "MR/MR-001.md"
DEC = "DEC/DEC-001-SEC.md"
FR = "FR/FR-001.md"
EXTRA = "model/extra.ttl"
FRAME = "PROJECT_FRAMING.md"


class DocumentationViewsTests(unittest.TestCase):
    """Use real native services, guide, shared Workspace and JSON transport."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        for directory in ("MR", "DEC", "FR", "model", "knowledge"):
            (self.root / directory).mkdir()
        for path, identifier, parent, subject in (
            (MR, "MR-001", "", "mr"),
            (DEC, "DEC-001-SEC", "MR-001", "dec"),
            (FR, "FR-001", "DEC-001-SEC", "fr"),
        ):
            (self.root / path).write_text(
                document(identifier, parent).replace("urn:a", "urn:" + subject),
                encoding="utf-8",
            )
        (self.root / EXTRA).write_text("<urn:extra> <urn:p> <urn:b> .", encoding="utf-8")
        (self.root / FRAME).write_text("# Project\n", encoding="utf-8")
        (self.root / "model/notes.md").write_text("# Notes\n", encoding="utf-8")
        (self.root / "knowledge/known.ttl").write_text(
            "<urn:known> <urn:p> <urn:b> .", encoding="utf-8",
        )
        self.config = {"project": "demo", "frameworkRoot": str(FRAMEWORK),
                       "model": ["**/*.md", "model/*.ttl"],
                       "knowledge": ["knowledge/*.ttl"],
                       "documentation": {"scope": "complete"}}
        self.guide = self.root / "guide.txt"
        self.guide.write_bytes((FRAMEWORK / "tools/documentation-tool/docs"
                                / "DDTA_DOCUMENTATION.md").read_bytes())
        (self.root / "analysis-profile.yaml").write_text("engines: []\n",
                                                        encoding="utf-8")
        self.server = self.open_server()

    def open_server(self):
        (self.root / "ddta-project.yaml").write_text(json.dumps(self.config),
                                                   encoding="utf-8")
        server = Server(self.root, self.root.parent / "ddta-views-output")
        self.addCleanup(server.pool.shutdown)
        server.documentation.guide = self.guide
        return server

    def request(self, name, params):
        return json.loads(json.dumps(self.server.handle(
            "ddta/documentation" + name, params, 1)))

    def context(self, anchor=None):
        return self.request("ViewContext", {"contractVersion": 1,
                                            "anchorPath": anchor})

    @staticmethod
    def spec(**options):
        return {"paths": [], "branches": [], "walks": [], "categories": None,
                "includeProjectDocument": True, "perspective": None, **options}

    def selection(self, spec, token=None):
        return self.request("Selection", {
            "contractVersion": 1,
            "token": token or self.context()["token"], "selection": spec,
        })

    def compose(self, spec=None, *, mode="documents", token=None, **options):
        return self.request("Composition", {
            "contractVersion": 1,
            "token": token or self.context()["token"], "mode": mode,
            "selection": spec, "query": None, "allowPartial": False, **options,
        })

    @staticmethod
    def subjects(result):
        return {str(s) for s in Graph().parse(
            data=result["turtle"], format="turtle").subjects()}

    def test_catalogue(self):
        """VS-DOCS-23: exact paths, normative categories and perspective names."""
        result = self.context()
        self.assertEqual({d["projectPath"] for d in result["documents"]}, {MR, DEC, FR, FRAME})
        self.assertIn("model/notes.md", result["excludedPaths"])
        self.assertIn(EXTRA, result["modelSources"])
        self.assertNotIn("knowledge/known.ttl", result["modelSources"])
        self.assertTrue(result["coverageComplete"])
        schema = self.server.documentation.capture(self.server.index.snapshot()).index.schema
        self.assertEqual(result["perspectives"], list(schema.common.perspectives))
        self.assertEqual(result["categories"], list(schema.categories))

    def test_walk_and_filter(self):
        """VS-DOCS-24: exact traversal, boundary and post-walk category filter."""
        spec = self.spec(paths=[FRAME], walks=[
            {"seeds": [FR], "direction": "ancestors", "maxDepth": 1}
        ], categories=["DEC"], includeProjectDocument=False)
        result = self.selection(spec)
        self.assertEqual([r["projectPath"] for r in result["items"] if r["included"]], [DEC])
        self.assertEqual(result["walks"][0]["boundary"], [DEC])
        self.assertEqual(result["walks"][0]["traversed"][0]["target"], DEC)
        self.assertIn("range", result["walks"][0]["traversed"][0])
        self.assertEqual(len(result["items"]), 3)

    def test_perspective_roles(self):
        """VS-DOCS-24: security primary and contextual ancestor are distinct."""
        result = self.selection(self.spec(paths=[DEC], perspective="security"))
        rows = {r["projectPath"]: r for r in result["items"]}
        self.assertEqual(rows[DEC]["role"], "primary")
        self.assertEqual(rows[MR]["role"], "context")
        self.assertEqual(rows[MR]["contextFor"], [DEC])
        self.assertFalse(rows[MR]["explicit"])
        self.assertEqual(len(result["contextWalks"]), 1)

    def test_blocked_reference(self):
        """VS-DOCS-24: missing target is evidence, not an invented path."""
        self.server.index.update_buffer(self.root / FR,
                                        document("FR-001", "DEC-999-SEC"), 1)
        result = self.selection(self.spec(walks=[
            {"seeds": [FR], "direction": "ancestors", "maxDepth": None}
        ]))
        self.assertEqual(len(result["items"]), 1)
        blocked = result["walks"][0]["blocked"][0]
        self.assertEqual(blocked["targetId"], "DEC-999-SEC")
        self.assertIsNone(blocked["target"])

    def test_document_and_project_modes(self):
        """VS-DOCS-25: project source composition excludes knowledge."""
        doc = self.compose(self.spec(paths=[DEC], perspective="security"))
        self.assertEqual(self.subjects(doc), {"urn:mr", "urn:dec"})
        self.assertEqual({s["role"] for s in doc["sources"]}, {"primary", "context"})
        project = self.compose(mode="project")
        self.assertEqual(self.subjects(project), {"urn:mr", "urn:dec", "urn:fr", "urn:extra"})
        self.assertIsNone(project["selection"])
        self.assertTrue(project["rdfComplete"])
        self.assertEqual(project["tripleCount"], 4)

    def test_query_and_origin_counts(self):
        """VS-DOCS-26: local CONSTRUCT selects only assertions and sources."""
        result = self.compose(mode="project", query=(
            "CONSTRUCT { <urn:fr> ?p ?o } WHERE { <urn:fr> ?p ?o }"
        ))
        self.assertEqual(self.subjects(result), {"urn:fr"})
        self.assertEqual(len(result["origins"]), 1)
        self.assertEqual(result["origins"][0]["projectPath"], FR)
        self.assertEqual(result["origins"][0]["tripleCount"], 1)
        self.assertEqual(len(result["origins"][0]["regions"]), 1)
        self.assertEqual(result["origins"][0]["regions"][0]["start"]["character"], 0)
        self.assertEqual(result["availableTripleCount"], 4)
        for query in ("SELECT * WHERE {?s ?p ?o}",
                      "CONSTRUCT {<urn:new> ?p ?o} WHERE {?s ?p ?o}"):
            with self.assertRaises(ValueError):
                self.compose(mode="project", query=query)

    def test_partial_confirmation(self):
        """VS-DOCS-25: incomplete RDF is excluded until explicit opt-in."""
        path = self.root / EXTRA
        self.server.index.update_buffer(path, "<urn:bad> <urn:p>", 1)
        token = self.context()["token"]
        pending = self.compose(mode="project", token=token)
        self.assertFalse(pending["rdfComplete"])
        self.assertTrue(pending["requiresPartialConfirmation"])
        self.assertIsNone(pending["turtle"])
        self.assertIsNone(pending["tripleCount"])
        partial = self.compose(mode="project", token=token, allowPartial=True)
        self.assertFalse(partial["rdfComplete"])
        self.assertEqual(self.subjects(partial), {"urn:mr", "urn:dec", "urn:fr"})
        self.assertEqual(next(s for s in partial["sources"] if s["projectPath"] == EXTRA)["status"],
                         "incomplete")

    def test_scope_independent_of_rdf_completeness(self):
        """VS-DOCS-25: partial coverage is not an acquisition failure."""
        self.config["documentation"]["scope"] = "partial"
        self.server = self.open_server()
        result = self.compose(mode="project")
        self.assertFalse(result["coverageComplete"])
        self.assertEqual(result["scope"], "partial")
        self.assertTrue(result["rdfComplete"])
        self.assertFalse(result["requiresPartialConfirmation"])

    def test_stale_token(self):
        """VS-DOCS-27: buffers, guide changes and saved sources invalidate views."""
        token = self.context()["token"]
        self.server.index.update_buffer(self.root / FR, document("FR-001"), 1)
        with self.assertRaisesRegex(ValueError, "context changed"):
            self.selection(self.spec(paths=[FR]), token)
        token = self.context()["token"]
        self.guide.write_bytes(self.guide.read_bytes() + b"\n")
        with self.assertRaisesRegex(ValueError, "context changed"):
            self.compose(mode="project", token=token)
        token = self.context()["token"]
        (self.root / EXTRA).write_text("<urn:new> <urn:p> <urn:b> .", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "context changed"):
            self.compose(mode="project", token=token)

    def test_no_reparse_or_writes(self):
        """VS-DOCS-27: reuse captured sources and navigation without mutation."""
        token = self.context()["token"]
        count = self.server.index.parse_count
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        with (patch("ddta_documentation.build_document_navigation", side_effect=AssertionError),
              patch("ddta_documentation.build_document_tree", side_effect=AssertionError)):
            self.compose(self.spec(paths=[MR]), token=token)
        self.assertEqual(self.server.index.parse_count, count)
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()})

    def test_explicit_and_invalid_inputs(self):
        """VS-DOCS-23–27: reject foreign paths, unknown choices and wrong types."""
        self.assertEqual(self.compose(self.spec())["tripleCount"], 0)
        for spec in (self.spec(paths=["../outside.md"]), self.spec(categories=["BAD"]),
                     self.spec(perspective="BAD"), self.spec(paths="MR"),
                     self.spec(includeProjectDocument="true"),
                     self.spec(walks=[{"seeds":[FR], "direction":"descendants", "maxDepth": True}])):
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                self.selection(spec)
        with self.assertRaises(ValueError):
            self.compose(self.spec(paths=[MR]), mode="project")
        with self.assertRaises(ValueError):
            self.compose(mode="project", allowPartial="true")

    def test_disabled_and_invalid_guide(self):
        """VS-DOCS-27: no stale view when methodology or guide is unavailable."""
        token = self.context()["token"]
        self.guide.write_text("# Invalid guide", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.compose(mode="project", token=token)
        del self.config["documentation"]
        self.server = self.open_server()
        with self.assertRaisesRegex(ValueError, "not enabled"):
            self.context()

    def test_contextual_default_and_branch(self) -> None:
        """VS-DOCS-32/33: native forest, direct siblings and exact branch union."""
        sibling = "DEC/DEC-002-SEC.md"
        (self.root / sibling).write_text(
            document("DEC-002-SEC", "MR-001").replace("urn:a", "urn:sibling"),
            encoding="utf-8",
        )
        result = self.context(DEC)
        self.assertEqual(result["contractVersion"], 1)
        self.assertEqual(result["defaultContext"]["status"], "ready")
        self.assertEqual(set(result["defaultContext"]["paths"]), {MR, DEC, sibling, FR})
        nodes = {row["projectPath"]: row for row in result["documents"]}
        self.assertEqual(nodes[DEC]["parentPath"], MR)
        self.assertEqual(nodes[FR]["parentPath"], DEC)
        self.assertEqual(nodes[MR]["treeStatus"], "root")
        self.assertEqual(nodes[DEC]["treeStatus"], "attached")
        self.assertEqual(nodes[DEC]["parentChecks"][0]["target"], MR)
        self.assertEqual(set(self.context(MR)["defaultContext"]["paths"]),
                         {MR, DEC, sibling})
        self.assertEqual(self.context(FRAME)["defaultContext"]["status"],
                         "not-applicable")
        spec = self.spec(paths=[sibling], branches=[DEC])
        composed = self.compose(spec, token=result["token"])
        self.assertEqual(self.subjects(composed),
                         {"urn:sibling", "urn:dec", "urn:fr"})
        self.assertEqual(composed["tripleCount"], 3)
        filtered = self.selection(self.spec(branches=[DEC], categories=["FR"]))
        self.assertEqual([x["projectPath"] for x in filtered["items"]
                          if x["included"]], [FR])

    def test_context_policy_from_project(self) -> None:
        """VS-DOCS-38: configured selection reaches the same composition."""
        self.config["documentation"]["context"] = {
            "includeCurrent": False, "includeAncestors": False,
            "includeSiblings": False, "descendantsDepth": None,
        }
        self.server = self.open_server()
        result = self.context(MR)
        self.assertEqual(set(result["defaultContext"]["paths"]), {DEC, FR})
        composed = self.compose(self.spec(
            paths=result["defaultContext"]["paths"],
            includeProjectDocument=False), token=result["token"])
        self.assertEqual(self.subjects(composed), {"urn:dec", "urn:fr"})
        self.config["documentation"]["context"]["descendantsDepth"] = 0
        (self.root / "ddta-project.yaml").write_text(json.dumps(self.config),
                                                   encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "configuration changed"):
            self.context(MR)
        self.server = self.open_server()
        self.assertEqual(self.context(MR)["defaultContext"]["paths"], [])

    def test_invalid_context_configuration(self) -> None:
        """VS-DOCS-38: reject incomplete, unknown or incorrectly typed policy."""
        valid = {"includeCurrent": True, "includeAncestors": True,
                 "includeSiblings": True, "descendantsDepth": 1}
        for case in (None, {}, {**valid, "unknown": True},
                     {**valid, "includeCurrent": 1},
                     {**valid, "includeSiblings": "false"},
                     {**valid, "descendantsDepth": True},
                     {**valid, "descendantsDepth": -1},
                     {**valid, "descendantsDepth": 1.5}):
            with self.subTest(case=case), self.assertRaises(ValueError):
                self.config["documentation"]["context"] = case
                self.open_server()

    def test_unresolved_default(self) -> None:
        """VS-DOCS-32: malformed links detach, never infer a default."""
        self.server.index.update_buffer(
            self.root / DEC, document("DEC-001-SEC", "MR-999"), 1)
        result = self.context(FR)
        self.assertEqual(result["defaultContext"]["status"], "unresolved")
        self.assertEqual(result["defaultContext"]["unresolvedPath"], DEC)
        self.assertEqual(result["defaultContext"]["paths"], [])
        node = next(row for row in result["documents"] if row["projectPath"] == DEC)
        self.assertIsNone(node["parentPath"])
        self.assertEqual(node["treeStatus"], "parent-unresolved")
        self.assertEqual(node["bufferVersion"], 1)
        self.assertEqual(node["parentChecks"][0]["targetId"], "MR-999")

    def test_assertion_evidence_and_versions(self) -> None:
        """VS-DOCS-34: preserve distinct origin regions and exact buffer versions."""
        text = document("DEC-001-SEC", "MR-001").replace("urn:a", "urn:mr")
        self.server.index.update_buffer(self.root / DEC, text, 5)
        result = self.compose(self.spec(paths=[MR, DEC]))
        self.assertEqual(result["tripleCount"], 1)
        evidence, = result["assertionOrigins"]
        self.assertEqual(evidence["terms"], ["<urn:mr>", "<urn:p>", "<urn:b>"])
        origins = {row["projectPath"]: row for row in evidence["origins"]}
        self.assertEqual(set(origins), {MR, DEC})
        self.assertIsNone(origins[MR]["bufferVersion"])
        self.assertEqual(origins[DEC]["bufferVersion"], 5)
        self.assertEqual(len(origins[DEC]["occurrences"]), 1)
        self.assertEqual(origins[DEC]["occurrences"][0]["subject"]["start"]["character"], 0)
        self.assertEqual(len(result["origins"]), 2)
        self.assertEqual(self.subjects(result), {"urn:mr"})

    def test_versioned_contract(self) -> None:
        """VS-DOCS-32: reject missing, wrong and obsolete transport options."""
        for params in ({}, {"contractVersion": 2, "anchorPath": None},
                       {"contractVersion": True, "anchorPath": None},
                       {"contractVersion": 1, "anchorPath": "../outside.md"}):
            with self.subTest(params=params), self.assertRaises(ValueError):
                self.request("ViewContext", params)
        with self.assertRaises(ValueError):
            self.selection(self.spec(branches=["../outside.md"]))
        with self.assertRaises(ValueError):
            self.selection(self.spec(branches="DEC"))
        spec = self.spec()
        del spec["branches"]
        with self.assertRaises(ValueError):
            self.selection(spec)
