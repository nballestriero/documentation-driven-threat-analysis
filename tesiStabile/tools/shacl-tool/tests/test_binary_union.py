"""Verify binary union translation and generic anonymous identity (GEN-01/03/04/05/06/12)."""

from hashlib import sha256
import importlib.util
from pathlib import Path
import unittest

from rdflib import BNode, Graph, Namespace, OWL, RDF, RDFS

from ddta_shacl.standard_validator import SH
from ddta_shacl.structural_generator import OntologySource, generate, load_rules

ROOT = Path(__file__).resolve().parents[1]
EX = Namespace('urn:demo:union:')
SOURCE = ROOT / 'examples/structural/binary_union.ttl'
RULES = ROOT / 'standard/owl_to_shacl.yaml'


class BinaryUnionTests(unittest.TestCase):
    """Independent tests of declarative disjunction and provenance."""

    def setUp(self):
        self.vocab = Graph().parse(SOURCE)
        self.rules = load_rules(RULES)

    def compile(self, vocabulary=None, rules=None, *, meta=False):
        """Compile an explicitly selected source without changing it."""
        return generate([OntologySource('demo', 'binary_union.ttl',
                        self.vocab if vocabulary is None else vocabulary)],
                        self.rules if rules is None else rules, meta=meta)

    def test_binary_shapes_and_coverage(self):
        """GEN-04/05/09: both union axioms and inherited targets are recorded."""
        result = self.compile()
        self.assertEqual(result.inspection.issues, [])
        self.assertEqual(len(result.catalog), 6)
        union = [r for r in result.catalog if r['transformation'] in
                 {'TR-09-2', 'TR-10-2'}]
        self.assertEqual(len(union), 4)
        for record in union:
            from rdflib import URIRef
            shape = URIRef(record['iri'])
            head = result.graph.value(shape, SH['or'])
            self.assertEqual(len(list(result.graph.items(head))), 2)
            self.assertEqual({result.graph.value(n, SH['class'])
                              for n in result.graph.items(head)}, {EX.A, EX.B})
            self.assertEqual(record['axiom'][0], EX.p.n3())
            self.assertEqual(record['contextAxiom']['axiom'][1], OWL.unionOf.n3())
            self.assertIn(record['bindings']['property'], (EX.p.n3(), EX.q.n3()))
        self.assertFalse(any(isinstance(t, BNode) for tr in result.graph for t in tr))
        self.assertEqual(result.report()['coverageCounts'], {
            'hierarchy-context': 2, 'structural-component': 2, 'transformed': 4})

    def test_anonymous_determinism(self):
        """GEN-01: independent parses and changed source order preserve output."""
        before = set(self.vocab)
        a = self.compile()
        # A fresh parse creates different RDFLib blank-node labels.
        other = Graph().parse(SOURCE)
        self.assertNotEqual(set(other), before)
        b = self.compile(other, list(reversed(self.rules)))
        self.assertEqual(a.turtle(), b.turtle())
        self.assertEqual(a.report(), b.report())
        self.assertEqual(set(self.vocab), before)

    def test_anonymous_source_scopes(self):
        """GEN-05: coincident raw blank identifiers in separate graphs do not merge."""
        # Deliberately reuse raw blank node labels in independent source graphs.
        prefix = '@prefix owl:<http://www.w3.org/2002/07/owl#> . @prefix rdfs:<http://www.w3.org/2000/01/rdf-schema#> . '
        sources = []
        for module in ('alpha', 'beta'):
            graph = Graph().parse(data=prefix + f'@prefix e:<urn:{module}:> . e:A a owl:Class . e:B a owl:Class . e:p a owl:ObjectProperty ; rdfs:domain _:x . _:x owl:unionOf (e:A e:B) .', format='turtle')
            head = graph.value(Namespace(f'urn:{module}:').p, RDFS.domain)
            triples = list(graph)
            graph = Graph()
            for triple in triples:
                graph.add(tuple(BNode('same') if t == head else t for t in triple))
            sources.append(OntologySource(module, module + '.ttl', graph))
        a = generate(sources, self.rules, meta=False)
        b = generate(list(reversed(sources)), self.rules, meta=False)
        self.assertEqual(a.turtle(), b.turtle())
        self.assertEqual(a.report(), b.report())
        self.assertEqual(a.inspection.issues, [])
        rows = [r for r in a.catalog if r['transformation'] == 'TR-09-2']
        self.assertEqual({r['module'] for r in rows}, {'alpha', 'beta'})
        self.assertEqual(len({r['axiom'][2] for r in rows}), 2)

    def test_unsupported_and_malformed_lists(self):
        """GEN-06/07: no approximate translation of non-binary or ambiguous lists."""
        prefix = '@prefix e:<urn:demo:union:> . @prefix owl:<http://www.w3.org/2002/07/owl#> . @prefix rdfs:<http://www.w3.org/2000/01/rdf-schema#> . @prefix rdf:<http://www.w3.org/1999/02/22-rdf-syntax-ns#> . '
        variants = [
            '(e:A)', '(e:A e:B e:C)', '(e:A [ owl:unionOf (e:B e:C) ])',
            '[ rdf:first e:A, e:B ; rdf:rest [ rdf:first e:B ; rdf:rest rdf:nil ] ]',
            '[ rdf:first e:A ; rdf:rest [ rdf:first e:B ; rdf:rest rdf:nil, [ rdf:first e:C ; rdf:rest rdf:nil ] ] ]',
        ]
        for expression in variants:
            with self.subTest(expression=expression):
                graph = Graph()
                graph += self.vocab
                graph.parse(data=prefix + 'e:extra a owl:ObjectProperty ; rdfs:domain [ owl:unionOf ' + expression + ' ] .', format='turtle')
                result = self.compile(graph)
                self.assertEqual(result.inspection.issues, [])
                self.assertEqual(len(result.catalog), 7)
                self.assertTrue(any(r['status'] == 'not-translated' and r['axiom'][0] == EX.extra.n3() for r in result.coverage))

    def test_inference_context(self):
        """GEN-09: inferential axioms do not impose redundant explicit triples."""
        graph = Graph(); graph += self.vocab
        graph.parse(data='@prefix e:<urn:demo:union:> . @prefix owl:<http://www.w3.org/2002/07/owl#> . e:p a owl:SymmetricProperty ; owl:propertyChainAxiom (e:p e:q) .', format='turtle')
        result = self.compile(graph)
        self.assertEqual(len(result.catalog), 6)
        self.assertEqual(result.report()['coverageCounts']['inference-context'], 2)
        self.assertEqual(result.report()['coverageStatus'], 'inventory-covered')

    def ternary(self, *, meta=False):
        """Load a test-only declarative extension for a different list length."""
        graph = Graph(); graph += self.vocab
        graph.parse(data='@prefix e:<urn:demo:union:> . @prefix owl:<http://www.w3.org/2002/07/owl#> . @prefix rdfs:<http://www.w3.org/2000/01/rdf-schema#> . e:extra a owl:ObjectProperty ; rdfs:domain [ owl:unionOf (e:A e:B e:C) ] .', format='turtle')
        extension = load_rules(ROOT / 'tests/fixtures/ternary_union_extension.yaml')
        return graph, self.compile(graph, self.rules + extension, meta=meta)

    def test_ternary_extension(self):
        """GEN-03: add a length-three transformation solely in YAML."""
        hashes = lambda: {p.name: sha256(p.read_bytes()).hexdigest()
                          for p in (ROOT / 'ddta_shacl').glob('*.py')}
        before = hashes()
        graph, result = self.ternary()
        self.assertEqual(result.inspection.issues, [])
        self.assertEqual(len(result.catalog), len(self.compile(graph).catalog) + 1)
        self.assertEqual(before, hashes())
        self.assertEqual(result.report()['coverageStatus'], 'inventory-covered')

    @unittest.skipUnless(importlib.util.find_spec('pyshacl'), 'pySHACL unavailable')
    def test_binary_live(self):
        """GEN-12: either class or a subclass is valid; neither is a violation."""
        from pyshacl import validate
        from ddta_shacl.rule_tester import project_results
        result = self.compile(meta=True)
        self.assertTrue(result.inspection.ok, result.report())
        for prop in ('p', 'q'):
            for cls in ('A', 'B', 'SubA', 'A, e:B', 'C'):
                for invalid_end in ('subject', 'object'):
                    with self.subTest(prop=prop, cls=cls, end=invalid_end):
                        subject = cls if invalid_end == 'subject' else 'A'
                        obj = cls if invalid_end == 'object' else 'A'
                        text = f'@prefix e:<urn:demo:union:> . e:x a e:{subject} ; e:{prop} e:y . e:y a e:{obj} .'
                        data = Graph().parse(data=text, format='turtle'); data += self.vocab
                        shapes = Graph(); shapes += result.graph
                        conforms, report, _ = validate(data, shacl_graph=shapes, inference='none', advanced=False, do_owl_imports=False, js=False)
                        self.assertEqual(conforms, cls != 'C')
                        expected = [r for r in result.catalog if r['transformation'] == ('TR-09-2' if invalid_end == 'subject' else 'TR-10-2') and r['bindings']['property'] == EX[prop].n3()]
                        rule = expected[0]
                        rows = project_results(report, rule['iri'])
                        self.assertEqual(len(rows), int(cls == 'C'))
                        self.assertEqual(len(list(report.objects(None, SH.result))), int(cls == 'C'))
                        if rows:
                            row = rows[0]
                            self.assertEqual(row['focusNode'], EX.x.n3())
                            self.assertEqual(row['sourceConstraintComponent'], SH.OrConstraintComponent.n3())
                            self.assertEqual(row['resultSeverity'], SH.Violation.n3())
                            self.assertEqual(row['resultPath'], None if invalid_end == 'subject' else EX[prop].n3())
                            self.assertEqual(row['value'], EX.x.n3() if invalid_end == 'subject' else EX.y.n3())
                            self.assertEqual(set(row['messages']), {'it', 'en'})

    @unittest.skipUnless(importlib.util.find_spec('pyshacl'), 'pySHACL unavailable')
    def test_ternary_extension_live(self):
        """GEN-03/12: the extra YAML transform accepts each of three classes."""
        from pyshacl import validate
        graph, result = self.ternary(meta=True)
        self.assertTrue(result.inspection.ok, result.report())
        for cls, expected in [('A', True), ('B', True), ('C', True), ('Unknown', False)]:
            data = Graph().parse(data=f'@prefix e:<urn:demo:union:> . e:x a e:{cls} ; e:extra e:y .', format='turtle')
            data += graph
            shapes = Graph(); shapes += result.graph
            conforms, _, _ = validate(data, shacl_graph=shapes, inference='none', advanced=False, js=False, do_owl_imports=False)
            self.assertEqual(conforms, expected)
