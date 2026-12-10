"""Traceable tests of extraction, profile inspection and native result comparison."""
from copy import deepcopy
from dataclasses import replace
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from rdflib import BNode, Graph, Literal, RDF, URIRef

from ddta_shacl import Source, extract, inspect, load_cases, project_results, run_cases
from ddta_shacl.cli import main
from ddta_shacl.result_messages import result_messages
from ddta_shacl.standard_validator import SH

DEMO = Path(__file__).resolve().parents[1] / "examples" / "demo"


class VerificationTests(unittest.TestCase):
    """Use isolated input files; no normative source is modified."""

    def setUp(self):
        """Load synthetic vocabulary and fixtures."""
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)
        self.demo = (DEMO / "DEMO.md").read_text(encoding="utf-8")
        self.vocab = Graph().parse(DEMO / "vocabulary.ttl", format="turtle")

    def write(self, name, content):
        """Create a temporary Markdown source."""
        p = self.path / name
        p.write_text(content, encoding="utf-8")
        return p

    def test_meta_graph_isolation(self):
        """SH-META-01/GEN-01: library mutation cannot alter candidate triples."""
        import sys
        from types import SimpleNamespace
        from unittest.mock import patch
        from rdflib.compare import isomorphic

        blocks = extract([Source("demo", self.write("demo.md", self.demo))])
        original = inspect(blocks, self.vocab, meta=False)
        mutation = (URIRef("urn:test:mutation"), RDF.type, SH.NodeShape)
        calls = []

        def mutate(data_graph, *, shacl_graph, **kwargs):
            """Simulate a validator that augments its input graph in place."""
            calls.append(kwargs)
            self.assertTrue(isomorphic(shacl_graph, original.graph))
            shacl_graph.add(mutation)
            return True, Graph(), "simulated report"

        with patch.dict(sys.modules, {"pyshacl": SimpleNamespace(validate=mutate)}):
            result = inspect(blocks, self.vocab, meta=True)
        self.assertEqual(len(calls), 1)
        self.assertTrue(calls[0]["meta_shacl"])
        self.assertTrue(result.ok, result.issues)
        self.assertNotIn(mutation, result.graph)
        self.assertTrue(isomorphic(result.graph, original.graph))

    def test_rdf_export_requires_full_verification(self):
        """SH-META-01: an incomplete profile never exports an executable graph."""
        args = ["export", "--source", f"demo={DEMO / 'DEMO.md'}",
                "--vocabulary", str(DEMO / "vocabulary.ttl"), "--output", str(self.path / "shapes.ttl")]
        self.assertEqual(main(args + ["--static-only"]), 2)
        self.assertFalse((self.path / "shapes.ttl").exists())

    @unittest.skipUnless(importlib.util.find_spec("pyshacl"), "pySHACL required")
    def test_native_rdf_cli(self):
        """SH-OUT: canonical export and native report, no independent runtime."""
        from rdflib.compare import isomorphic
        from ddta_shacl.runtime import execute_native

        selection = ["--source", f"demo={DEMO / 'DEMO.md'}",
                     "--vocabulary", str(DEMO / "vocabulary.ttl")]
        shapes = self.path / "shapes.ttl"
        other = self.path / "shapes2.ttl"
        for target in (shapes, other):
            self.assertEqual(main(["export", *selection, "--output", str(target)]), 0)
        self.assertEqual(shapes.read_bytes(), other.read_bytes())
        self.assertEqual(main(["export", *selection, "--output", str(shapes)]), 2)
        inspected = inspect(extract([Source("demo", DEMO / "DEMO.md")]), self.vocab)
        self.assertTrue(isomorphic(Graph().parse(shapes, format="turtle"), inspected.graph))
        for value, expected in (("1", 0), ("<urn:demo:Wrong>", 1)):
            data = self.write(f"data-{expected}.ttl", f"<urn:demo:One> a <urn:demo:Measurement> ; <urn:demo:amount> {value} .")
            output = self.path / f"report-{expected}.ttl"
            self.assertEqual(main(["validate", *selection, "--data", str(data), "--output", str(output)]), expected)
            _, native = execute_native(Graph().parse(data, format="turtle"), self.vocab, inspected.graph)
            self.assertTrue(isomorphic(native, Graph().parse(output, format="turtle")))

    def test_extract(self):
        """SH-EXT-01/02: exact fences, source intervals, stable digest and ownership."""
        p = self.write("unrelated.md", self.demo)
        blocks = extract([Source("new_domain", p), Source("new_domain", p)])
        self.assertEqual(len(blocks), 2)
        lines = self.demo.splitlines()
        for b in blocks:
            self.assertEqual(b.module, "new_domain")
            self.assertEqual(lines[b.start_line - 1], "```turtle ddta-shacl")
            self.assertEqual(lines[b.end_line - 1], "```")
            self.assertEqual(b.content_start_line, b.start_line + 1)
            self.assertEqual(len(b.digest), 64)
        self.assertEqual(blocks, extract([Source("new_domain", p)]))

    def test_nested_example(self):
        """SH-EXT-01: an illustrative outer fence is not a normative declaration."""
        p = self.write("example.md", "````markdown\n```turtle ddta-shacl\ninvalid\n```\n````\n")
        self.assertEqual(extract([Source("core", p)]), ())

    def test_ownership(self):
        """SH-EXT-03: reject contradictory module associations."""
        p = self.write("source.md", self.demo)
        with self.assertRaises(ValueError):
            extract([Source("core", p), Source("other", p)])

    def test_selection(self):
        """SH-EXT-03: no folder/target-based activation; explicit selections only."""
        a = self.write("a.md", self.demo)
        b = self.write("b.md", self.demo.replace("urn:demo:", "urn:other:"))
        selected = extract([Source("core", a)])
        both = extract([Source("other", b), Source("core", a)])
        self.assertEqual({x.module for x in selected}, {"core"})
        self.assertEqual({x.module for x in both}, {"core", "other"})
        self.assertEqual(len(both), 4)

    def test_legacy_and_invalid(self):
        """SH-FORMAT/TTL: preserve legacy, malformed and unclosed source blocks."""
        p = self.write("broken.md", "```yaml ontology-validation\nold: yes\n```\n\n```turtle ddta-shacl\nnot turtle\n```\n\n```turtle ddta-shacl\n<urn:a> <urn:b> <urn:c> .\n")
        blocks = extract([Source("process", p)])
        self.assertEqual(len(blocks), 3)
        self.assertFalse(blocks[-1].closed)
        report = inspect(blocks, meta=False)
        self.assertEqual({i.code for i in report.issues}, {"SH-FORMAT-02", "SH-FORMAT-01", "SH-TTL-01"})
        self.assertFalse(report.ok)

    def test_demo_static(self):
        """SH-ID/MSG/REF/SPARQL: both profile forms are accepted statically."""
        blocks = extract([Source("demo", DEMO / "DEMO.md")])
        report = inspect(blocks, self.vocab, meta=False)
        self.assertEqual(report.issues, [])
        self.assertEqual(len(report.rules), 2)
        self.assertEqual(report.vocabulary_status, "passed")
        self.assertFalse(report.ok)  # Partial audit is not certification.
        self.assertTrue(report.rules[1].queries)
        self.assertEqual({lang for lang, _ in report.rules[1].messages}, {"it", "en"})

    def test_bad_profile(self):
        """SH-ID/MSG/SEV: reject unnamed, mixed-constraint and untranslated diagnostics."""
        source = self.demo.replace("demo:IntegerDatatype a", "[] a").replace("sh:datatype xsd:integer ;", "sh:datatype xsd:integer ; sh:maxCount 1 ;").replace('sh:message "La misura deve essere un intero."@it ;', '').replace("sh:severity sh:Violation ;", "")
        report = inspect(extract([Source("demo", self.write("bad.md", source))]), self.vocab, meta=False)
        self.assertTrue({"SH-ID-01", "SH-ID-03", "SH-MSG-01", "SH-SEV-01"} <= {i.code for i in report.issues})

    def test_duplicate_identity(self):
        """SH-ID-02: composition detects collisions before graph merging."""
        a = self.write("a.md", self.demo)
        b = self.write("b.md", self.demo)
        report = inspect(extract([Source("core", a), Source("process", b)]), meta=False)
        self.assertEqual(sum(i.code == "SH-ID-02" for i in report.issues), 2)

    def test_unknown_reference(self):
        """SH-REF-01: target or simple path is checked against supplied vocabulary."""
        source = self.demo.replace("sh:path demo:amount", "sh:path demo:unknown")
        report = inspect(extract([Source("demo", self.write("bad.md", source))]), self.vocab, meta=False)
        self.assertEqual(report.vocabulary_status, "failed")
        self.assertIn("SH-REF-01", {i.code for i in report.issues})

    def test_query_syntax_and_projection(self):
        """SH-SPARQL-01: require a parseable SELECT with explicit $this."""
        for replacement in ("SELECT ?value", "SELECT $this ???", "ASK"):
            with self.subTest(replacement=replacement):
                source = self.demo.replace("SELECT $this ?path ?value", replacement)
                report = inspect(extract([Source("demo", self.write("bad.md", source))]), meta=False)
                self.assertIn("SH-SPARQL-01", {i.code for i in report.issues})

    def test_external_query_rejected(self):
        """SH-SPARQL-01: prohibit external SERVICE and dataset loading."""
        for query in ("SELECT $this WHERE { SERVICE <https://example.invalid/> { $this ?p ?o } }", "SELECT $this FROM <https://example.invalid/> WHERE { $this ?p ?o }"):
            source = self.demo[:self.demo.index("            PREFIX demo:")] + "            " + query + '\n        """\n    ] .\n```\n'
            report = inspect(extract([Source("demo", self.write("bad.md", source))]), meta=False)
            self.assertIn("SH-SPARQL-01", {i.code for i in report.issues})

    def test_native_projection(self):
        """SH-OUT/TEST: terms, both languages, missing paths and rule identity survive."""
        rule = "urn:demo:IntegerDatatype"
        report = Graph()
        result = BNode()
        root = BNode()
        report.add((root, RDF.type, SH.ValidationReport))
        report.add((root, SH.conforms, Literal(False)))
        report.add((root, SH.result, result))
        for pred, value in ((RDF.type, SH.ValidationResult), (SH.sourceShape, URIRef(rule)), (SH.focusNode, URIRef("urn:demo:One")), (SH.resultMessage, Literal("Errore", lang="it")), (SH.resultMessage, Literal("Error", lang="en"))):
            report.add((result, pred, value))
        rows = project_results(report, rule)
        self.assertEqual(rows[0]["focusNode"], "<urn:demo:One>")
        self.assertIsNone(rows[0]["resultPath"])
        self.assertEqual(rows[0]["messages"], {"it": "Errore", "en": "Error"})
        self.assertEqual(project_results(report, "urn:other:Rule"), [])

    def _recorded_sparql_result(self):
        """Return the actual Windows R1 report and its verified source entry."""
        path = Path(__file__).parent / "fixtures" / "pyshacl_031_sparql_report.ttl"
        report = Graph().parse(path, format="turtle")
        inspection = inspect(extract([Source("demo", DEMO / "DEMO.md")]),
                             self.vocab, meta=False)
        rule = next(r for r in inspection.rules if r.iri == "urn:demo:NonNegative")
        result = next(report.subjects(RDF.type, SH.ValidationResult))
        return report, result, rule

    def test_recorded_sparql_message_recovery(self):
        """SH-MSG-03: recover exact languages from the real Windows report."""
        report, result, rule = self._recorded_sparql_result()
        original = set(report)
        raw = project_results(report, rule.iri)
        self.assertEqual(set(raw[0]["messages"]), {"und"})
        messages, mode = result_messages(report, result, rule)
        self.assertEqual(mode, "recovered-from-rule")
        actual = project_results(report, rule.iri,
                                 verified_messages={result: messages})
        expected = load_cases(DEMO / "cases.json")[-1]["expected"]
        self.assertEqual(actual, expected)
        self.assertEqual(set(report), original)

    def test_message_recovery_rejects_bad_outputs(self):
        """SH-MSG-03: missing, wrong, mixed, ambiguous or misattributed text fails."""
        report, result, rule = self._recorded_sparql_result()
        original = set(report)
        for variant in ([], [Literal("wrong"), Literal("other")],
                        [Literal("La misura non può essere negativa.", lang="it"),
                         Literal("The measurement cannot be negative.")],
                        [Literal("same")]):
            with self.subTest(variant=variant):
                report.remove((result, SH.resultMessage, None))
                for message in variant:
                    report.add((result, SH.resultMessage, message))
                with self.assertRaises(ValueError):
                    result_messages(report, result, rule)
        report = Graph()
        for triple in original:
            report.add(triple)
        for wrong_rule in (replace(rule, iri="urn:wrong:Rule"),
                           replace(rule, constraint=str(SH.datatype)),
                           replace(rule, messages=(("it", "same"), ("en", "same")))):
            with self.assertRaises(ValueError):
                result_messages(report, result, wrong_rule)

    def test_message_recovery_dynamic_report_fields(self):
        """SH-MSG-03: recover rendered this/path/value, never guess hidden bindings."""
        report, result, rule = self._recorded_sparql_result()
        templates = (("it", "Valore {?value} di {$this}, proprietà {?path}."),
                     ("en", "Value {$value} of {?this}, property {$path}."))
        rule = replace(rule, messages=templates)
        expected = {"it": "Valore -1 di urn:demo:One, proprietà urn:demo:amount.",
                    "en": "Value -1 of urn:demo:One, property urn:demo:amount."}
        report.remove((result, SH.resultMessage, None))
        for message in expected.values():
            report.add((result, SH.resultMessage, Literal(message)))
        self.assertEqual(result_messages(report, result, rule),
                         (expected, "recovered-from-rule"))
        with self.assertRaises(ValueError):
            result_messages(report, result, replace(rule, messages=(
                ("it", "Valore {?other}"), ("en", "Value {?other}"))))
        report.remove((result, SH.value, None))
        with self.assertRaises(ValueError):
            result_messages(report, result, rule)

    def test_native_bilingual_messages(self):
        """SH-MSG-03: already tagged native messages remain unchanged."""
        report, result, rule = self._recorded_sparql_result()
        report.remove((result, SH.resultMessage, None))
        for lang, message in rule.messages:
            report.add((result, SH.resultMessage, Literal(message, lang=lang)))
        self.assertEqual(result_messages(report, result, rule),
                         (dict(rule.messages), "native"))

    def test_declarative_suite(self):
        """SH-TEST-01: full projections and stable unique case IDs are required."""
        cases = load_cases(DEMO / "cases.json")
        self.assertEqual(len(cases), 4)
        self.assertEqual({len(c["expected"]) for c in cases}, {0, 1})
        p = self.path / "cases.json"
        p.write_text(json.dumps({"cases": cases + [cases[0]]}), encoding="utf-8")
        with self.assertRaises(ValueError):
            load_cases(p)

    def test_cli_partial_and_readonly(self):
        """SH-EXT/OUT: report writes are explicit and incomplete checks never pass."""
        source = self.write("source.md", self.demo)
        out = self.path / "report.json"
        self.assertEqual(main(["check", "--source", f"demo={source}", "--static-only", "--output", str(out)]), 1)
        self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["status"], "incomplete")
        self.assertEqual(source.read_text(encoding="utf-8"), self.demo)
        self.assertEqual(main(["extract", "--source", f"demo={source}", "--output", str(source)]), 2)

    @unittest.skipUnless(importlib.util.find_spec("pyshacl"), "Actual pySHACL required")
    def test_real_engine(self):
        """SH-META/TEST: execute actual Core and SPARQL cases and assert exact outputs."""
        report = inspect(extract([Source("demo", DEMO / "DEMO.md")]), self.vocab)
        self.assertTrue(report.ok, report.issues)
        cases = load_cases(DEMO / "cases.json")
        result = run_cases(report, self.vocab, cases)
        self.assertEqual(result["status"], "passed", result)
        self.assertEqual(len(result["cases"]), 4)
        broken = deepcopy(cases)
        broken[1]["expected"][0]["value"] = "<urn:demo:NotTheActualValue>"
        self.assertEqual(run_cases(report, self.vocab, broken)["status"], "failed")
        self.assertEqual(run_cases(report, self.vocab, cases[:2])["status"], "failed")

    @unittest.skipUnless(importlib.util.find_spec("pyshacl"), "Actual pySHACL required")
    def test_real_dynamic_messages(self):
        """SH-MSG-03: exercise actual SPARQL substitution and language recovery."""
        source = self.demo.replace("La misura non può essere negativa.",
                                   "Valore {?value} di {$this} non valido.").replace(
            "The measurement cannot be negative.", "Invalid value {$value} of {?this}.")
        inspection = inspect(extract([Source("demo", self.write("dynamic.md", source))]),
                             self.vocab)
        self.assertTrue(inspection.ok, inspection.issues)
        cases = load_cases(DEMO / "cases.json")
        cases[-1]["expected"][0]["messages"] = {
            "it": "Valore -1 di urn:demo:One non valido.",
            "en": "Invalid value -1 of urn:demo:One.",
        }
        result = run_cases(inspection, self.vocab, cases)
        self.assertEqual(result["status"], "passed", result)
        self.assertEqual(sum(result["cases"][-1]["messageModes"].values()), 1)

    @unittest.skipUnless(importlib.util.find_spec("pyshacl"), "Actual pySHACL required")
    def test_real_meta_rejection(self):
        """SH-META-01: invalid W3C parameter type is rejected by Meta-SHACL."""
        source = self.demo.replace("sh:datatype xsd:integer", 'sh:datatype "not-an-IRI"')
        report = inspect(extract([Source("demo", self.write("bad.md", source))]), self.vocab)
        self.assertEqual(report.meta_status, "failed")
        self.assertFalse(report.ok)
