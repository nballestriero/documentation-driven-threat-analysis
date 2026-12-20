"""VIS-SEL02/RDF-Q01–03: CLI migration uses the actual shared RDF service."""
from __future__ import annotations

from pathlib import Path
import os
import runpy
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from rdflib import Graph, Namespace, URIRef
from rdflib.compare import isomorphic
from rdflib.namespace import RDF

from ddta_rdf import RdfQueryError, select_triples
from ddta_viz.select_graph import select_subgraph


TOOL = Path(__file__).resolve().parents[2]
STABLE = TOOL.parents[1]
EX = Namespace("urn:ddta:selection:")
CORE = Namespace("https://w3id.org/ddta/core#")
TTL = f"""
@prefix ex: <{EX}> .
@prefix ddta: <{CORE}> .
ex:root a ddta:Function ;
    ddta:hasSubFunction ex:child ;
    ex:detail [ ex:note "ciao"@it ] .
ex:child a ddta:Function .
"""


class ConstructAdapterTests(unittest.TestCase):
    """Check I/O and delegation, not a second query implementation."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "source.ttl"
        self.source.write_text(TTL, encoding="utf-8")
        self.output = self.root / "selected.ttl"
        self.query = self.root / "view.rq"

    def run_query(self, query: str) -> Graph:
        """Invoke the CLI adapter with the real shared query service."""
        self.query.write_text(query, encoding="utf-8")
        return select_subgraph([self.source], self.query, self.output)

    def test_no_query_preserves_input_and_does_not_evaluate_sparql(self) -> None:
        original = Graph().parse(self.source, format="turtle")
        with patch("ddta_viz.select_graph.select_triples") as evaluate:
            selected = select_subgraph([self.source], None, self.output)
        evaluate.assert_not_called()
        self.assertTrue(isomorphic(original, selected))
        self.assertTrue(isomorphic(
            Graph().parse(self.output, format="turtle"), selected
        ))

    def test_actual_construct_is_delegated_and_keeps_namespace_bindings(self) -> None:
        with patch("ddta_viz.select_graph.select_triples",
                   wraps=select_triples) as evaluate:
            graph = self.run_query(
                f"CONSTRUCT WHERE {{ ?s a <{CORE.Function}> }}"
            )
        evaluate.assert_called_once()
        self.assertEqual(set(graph), {
            (EX.root, RDF.type, CORE.Function),
            (EX.child, RDF.type, CORE.Function),
        })
        self.assertEqual(dict(graph.namespaces())["ddta"], URIRef(CORE))
        self.assertEqual(dict(graph.namespaces())["ex"], URIRef(EX))
        self.assertTrue(isomorphic(
            Graph().parse(self.output, format="turtle"), graph
        ))

    def test_blank_nodes_and_language_literals_roundtrip(self) -> None:
        expected = Graph().parse(self.source, format="turtle")
        actual = self.run_query("CONSTRUCT WHERE { ?s ?p ?o }")
        self.assertTrue(isomorphic(expected, actual))
        self.assertTrue(isomorphic(
            expected, Graph().parse(self.output, format="turtle")
        ))

    def test_empty_result_does_not_fall_back_to_whole_graph(self) -> None:
        actual = self.run_query(
            "CONSTRUCT WHERE { ?s <urn:missing> ?o }"
        )
        self.assertEqual(len(actual), 0)
        self.assertEqual(len(Graph().parse(self.output, format="turtle")), 0)

    def test_legacy_select_is_rejected_without_writing_output(self) -> None:
        with self.assertRaises(RdfQueryError):
            self.run_query("SELECT ?s ?p ?o WHERE { ?s ?p ?o }")
        self.assertFalse(self.output.exists())

    def test_non_subset_query_rejected_preserving_previous_output(self) -> None:
        self.output.write_bytes(b"previous output")
        with self.assertRaises(RdfQueryError):
            self.run_query("CONSTRUCT { ?s <urn:new> ?o } WHERE { ?s ?p ?o }")
        self.assertEqual(self.output.read_bytes(), b"previous output")

    def test_invalid_query_does_not_publish_partial_graph(self) -> None:
        with self.assertRaises(RdfQueryError):
            self.run_query("CONSTRUCT WHERE { invalid")
        self.assertFalse(self.output.exists())

    def test_cli_uses_distribution_services_without_ddta_pythonpath(self) -> None:
        # Keep only non-DDTA dependency paths for a local test runtime.
        env = os.environ.copy()
        env["PYTHONPATH"] = os.pathsep.join(
            path for path in env.get("PYTHONPATH", "").split(os.pathsep)
            if path and not Path(path).resolve().is_relative_to(STABLE)
        )
        self.query.write_text("CONSTRUCT WHERE { ?s ?p ?o }", encoding="utf-8")
        selector = subprocess.run(
            [sys.executable, "-B", str(TOOL / "scripts/select_graph.py"),
             "--ttl", str(self.source), "--query", str(self.query),
             "--out", str(self.output)],
            cwd=self.root, env=env, capture_output=True, text=True, check=False,
        )
        self.assertEqual(selector.returncode, 0, selector.stderr)
        self.assertTrue(isomorphic(
            Graph().parse(self.source, format="turtle"),
            Graph().parse(self.output, format="turtle"),
        ))
        out = self.root / "pipeline"
        pipeline = subprocess.run(
            [sys.executable, "-B", str(TOOL / "scripts/pipeline.py"),
             "--guides-md",
             str(STABLE / "ontologies/core/DDTA_CORE_VISUALIZATION.md"),
             "--ttl", str(TOOL / "tests/fixtures/credential_exchange.ttl"),
             "--query", str(TOOL / "examples/query/contracts_only.rq"),
             "--out-dir", str(out)],
            cwd=self.root, env=env, capture_output=True, text=True, check=False,
        )
        self.assertEqual(pipeline.returncode, 0, pipeline.stderr)
        self.assertEqual(len(Graph().parse(
            out / "03_selected.ttl", format="turtle"
        )), 18)
        self.assertTrue((out / "05_graph.mmd").is_file())


class ProgressiveQueryTests(unittest.TestCase):
    """Verify all current documented views with the common query service."""

    def test_six_plate_gate_queries_keep_original_subset_sizes(self) -> None:
        block = runpy.run_path(
            str(TOOL / "scripts/verify_stored_content.py")
        )["block"]
        doc = (STABLE / "examples/plate-gate"
               / "DDTA_TARGA_COSTRUZIONE_PROGRESSIVA.md").read_text(
            encoding="utf-8"
        )
        cases = (
            (10, "### 10.3 Query SPARQL", 18),
            (11, "### 11.3 Vista SPARQL", 38),
            (12, "### 12.3 Query SPARQL", 65),
            (13, "### 13.3 Query SPARQL", 68),
            (13, "### 13.5 Query SPARQL", 30),
            (14, "### 14.4 Query SPARQL", 102),
        )
        for step, anchor, count in cases:
            with self.subTest(anchor=anchor):
                # The cumulative Turtle and the query have independent
                # headings; use the existing example verifier's parser.
                subheading = "3" if step == 14 else "2"
                turtle = block(
                    doc, f"### {step}.{subheading} Turtle cumulativo", "turtle"
                )
                original = Graph().parse(data=turtle, format="turtle")
                query = block(doc, anchor, "sparql")
                result = select_triples(original, query)
                self.assertEqual(len(result), count)
                self.assertTrue(result <= frozenset(original))

    def test_stored_content_verifier_consumes_construct(self) -> None:
        verifier = runpy.run_path(
            str(TOOL / "scripts/verify_stored_content.py")
        )
        specs = verifier["inputs"]()
        selected = Graph().parse(
            data=specs["step14_selected"][0], format="turtle"
        )
        self.assertEqual(len(selected), 102)


if __name__ == "__main__":
    unittest.main()
