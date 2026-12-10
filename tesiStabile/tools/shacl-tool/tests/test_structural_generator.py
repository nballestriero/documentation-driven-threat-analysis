"""Structural generation requirements GEN-01–12."""
from hashlib import sha256
from pathlib import Path
import importlib.util
import tempfile
import unittest
import yaml
from rdflib import Graph, RDF, URIRef, Literal, Namespace
from ddta_shacl.structural_generator import OntologySource, generate, load_rules, stable
from ddta_shacl.standard_validator import SH

ROOT = Path(__file__).resolve().parents[1]
EX = Namespace('urn:demo:struct:')


class GeneratorTests(unittest.TestCase):
    """Verify compiler independently of the editor and project engine."""

    def setUp(self):
        self.vocab = Graph().parse(ROOT / 'examples/structural/vocabulary.ttl')
        self.rules = load_rules(ROOT / 'standard/owl_to_shacl.yaml')

    def generate(self, graph=None, rules=None, meta=False):
        """Compile an explicitly owned demo vocabulary."""
        return generate([OntologySource('demo', 'vocabulary.ttl', self.vocab if graph is None else graph)],
                        self.rules if rules is None else rules, meta=meta)

    def test_profile(self):
        """GEN-04/05: every generated diagnostic has a unique ID and provenance."""
        result = self.generate()
        self.assertEqual(len(result.catalog), 12)
        self.assertEqual(result.inspection.issues, [])
        self.assertEqual(len(result.inspection.rules), 12)
        self.assertTrue(all(c['sourceRange'] is None for c in result.catalog))
        self.assertEqual(result.report()['status'], 'incomplete')

    def test_determinism(self):
        """GEN-01: input order and transformation order do not affect bytes."""
        other = Graph()
        for triple in reversed(sorted(self.vocab, key=lambda t: tuple(x.n3() for x in t))):
            other.add(triple)
        a, b = self.generate(), self.generate(other, list(reversed(self.rules)))
        self.assertEqual(a.turtle(), b.turtle())
        self.assertEqual(a.catalog, b.catalog)
        self.assertEqual(a.coverage, b.coverage)

    def test_inheritance(self):
        """GEN-04: subproperty constraints are expanded without inference on data."""
        g = self.generate().graph
        self.assertTrue(any((s, SH.datatype, URIRef('http://www.w3.org/2001/XMLSchema#integer')) in g
                            for s in g.subjects(SH.path, EX['count'])))
        self.assertTrue(any((s, SH['class'], EX.Element) in g
                            for s in g.subjects(SH.targetSubjectsOf, EX['count'])))

    def test_coverage(self):
        """GEN-06/07/09: unsupported functional property does not stop generation."""
        r = self.generate()
        self.assertTrue(any(x['status'] == 'not-translated' and 'FunctionalProperty' in x['axiom'][2] for x in r.coverage))
        self.assertEqual(len(r.catalog), 12)

    def _extended_rules(self):
        """Return a profile with one additional test-only declarative rule."""
        rule = {'id': 'TEST-FUNCTIONAL', 'match': '''PREFIX owl: <http://www.w3.org/2002/07/owl#>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
SELECT ?s ?p ?o WHERE { ?s a owl:FunctionalProperty . BIND(rdf:type AS ?p) BIND(owl:FunctionalProperty AS ?o) }''', 'construct': '''PREFIX sh: <http://www.w3.org/ns/shacl#>
CONSTRUCT { ?shape a sh:PropertyShape ; sh:targetSubjectsOf ?s ; sh:path ?s ; sh:maxCount 1 ; sh:severity sh:Violation ; sh:message "Al massimo un valore."@it, "At most one value."@en . } WHERE {}'''}
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'rules.yaml'
            p.write_text(yaml.safe_dump({'version':1,'rules':self.rules+[rule]}), encoding='utf-8')
            return load_rules(p)

    def test_extension(self):
        """GEN-03: add a declarative transformation without changing Python."""
        hashes = lambda: {p.name: sha256(p.read_bytes()).hexdigest() for p in (ROOT / "ddta_shacl").glob("*.py")}
        before = hashes()
        result = self.generate(rules=self._extended_rules())
        self.assertEqual(len(result.catalog), 13)
        self.assertEqual(result.inspection.issues, [])
        self.assertTrue(any(result.graph.triples((None, SH.maxCount, Literal(1)))))
        self.assertEqual(before, hashes())

    def test_reject_nondeterminism(self):
        """GEN-01/02: reject random and external transformations."""
        for expression in ['RAND()', 'NOW()', 'UUID()']:
            rule = dict(self.rules[0]); rule['match'] += ' LIMIT 1' if expression == 'RAND()' else ''
            rule['match'] = 'SELECT ?s ?p ?o WHERE { ?s ?p ?o . BIND(' + expression + ' AS ?x) }'
            with tempfile.TemporaryDirectory() as d:
                p=Path(d)/'rules.yaml'; p.write_text(yaml.safe_dump({'version':1,'rules':[rule]}))
                with self.assertRaises(ValueError): load_rules(p)

    def test_other_ontology(self):
        """GEN-03: unknown vocabulary needs no Python changes."""
        v = Graph().parse(data='''@prefix e:<urn:other:> . @prefix owl:<http://www.w3.org/2002/07/owl#> . @prefix rdfs:<http://www.w3.org/2000/01/rdf-schema#> . @prefix xsd:<http://www.w3.org/2001/XMLSchema#> . e:A a owl:Class . e:p a owl:DatatypeProperty ; rdfs:domain e:A ; rdfs:range xsd:boolean .''',format='turtle')
        r=self.generate(v)
        self.assertEqual(len(r.catalog),3)
        self.assertEqual(r.inspection.issues,[])

    def test_complex_range_not_approximated(self):
        """GEN-06/07: larger unions remain unconverted, independent rules survive."""
        v = Graph()
        v += self.vocab
        v.parse(data='''@prefix e:<urn:demo:struct:> .
@prefix owl:<http://www.w3.org/2002/07/owl#> .
@prefix rdfs:<http://www.w3.org/2000/01/rdf-schema#> .
e:unionProperty a owl:ObjectProperty ; rdfs:range [ owl:unionOf (e:Element e:Store e:Content) ] .''',format='turtle')
        r=self.generate(v)
        self.assertEqual(len(r.catalog),13)
        self.assertTrue(any(x['status']=='not-translated' and x['axiom'][0]==EX.unionProperty.n3() for x in r.coverage))
        self.assertFalse(any((s, SH['class'], None) in r.graph for s in r.graph.subjects(SH.path, EX.unionProperty)))

    def test_multiple_domains(self):
        """GEN-04: multiple asserted domains are conjunctions, not alternatives."""
        from rdflib import RDFS
        v = Graph(); v += self.vocab
        v.add((EX.amount, RDFS.domain, EX.Store))
        result=self.generate(v)
        g=result.graph
        self.assertEqual({o for s in g.subjects(SH.targetSubjectsOf,EX.amount) for o in g.objects(s,SH['class'])}, {EX.Store,EX.Element})

    def test_combine_explicit(self):
        """GEN-08: explicit SHACL and generated blocks use the same verifier."""
        from ddta_shacl.extractor import Block
        from ddta_shacl.standard_validator import inspect
        result=self.generate()
        explicit = Block('demo','explicit.md',1,5,2,'turtle ddta-shacl',
            '''@prefix sh:<http://www.w3.org/ns/shacl#> . @prefix e:<urn:demo:struct:> .
e:Additional a sh:PropertyShape ; sh:targetSubjectsOf e:amount ; sh:path e:amount ; sh:minInclusive 0 ; sh:severity sh:Violation ; sh:message "Non negativo."@it, "Non-negative."@en .''', 'fixture',True,True)
        # The generated inspection provides one source block per primary shape.
        merged=inspect(tuple(r.block for r in result.inspection.rules)+(explicit,),self.vocab,meta=False)
        self.assertEqual(len(merged.rules),13)
        self.assertEqual(merged.issues,[])

    @unittest.skipUnless(importlib.util.find_spec('pyshacl'), 'pySHACL unavailable')
    def test_live(self):
        """GEN-12: live validation of all generated rules with positive/negative data."""
        r=self.generate(meta=True)
        self.assertTrue(r.inspection.ok,r.report())
        from pyshacl import validate
        from ddta_shacl.rule_tester import project_results
        good='''@prefix e:<urn:demo:struct:> . e:x a e:Special ; e:amount 1 ; e:count 2 ; e:content e:y ; e:flag true . e:y a e:Content .'''
        bad='''@prefix e:<urn:demo:struct:> . e:x a e:Store, e:Element ; e:amount e:Pressure ; e:count "1" ; e:content "wrong" ; e:flag 1 . e:z a e:Store ; e:amount 2 ; e:count 2 ; e:content e:z .'''
        def execute(text):
            data=Graph().parse(data=text,format='turtle'); data+=self.vocab
            return validate(data,shacl_graph=r.graph,inference='none',advanced=False,do_owl_imports=False,js=False)
        self.assertTrue(execute(good)[0])
        conforms, report,_=execute(bad)
        self.assertFalse(conforms)
        self.assertEqual({str(s) for s in report.objects(None,SH.sourceShape)}, {x['iri'] for x in r.catalog} - {x['iri'] for x in r.catalog if x['transformation']=='TR-02' and x['bindings']['s'] in (EX['count'].n3(),EX.flag.n3())})
        # Independently inspect exact standard fields of the Pressure violation.
        rule=next(x for x in r.catalog if x['transformation']=='TR-05' and x['bindings']['property']==EX.amount.n3())
        rows=project_results(report,rule['iri'])
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['focusNode'], EX.x.n3())
        self.assertEqual(rows[0]['resultPath'], EX.amount.n3())
        self.assertEqual(rows[0]['value'], EX.Pressure.n3())
        self.assertEqual(rows[0]['sourceConstraintComponent'], SH.DatatypeConstraintComponent.n3())
        self.assertEqual(rows[0]['resultSeverity'], SH.Violation.n3())
        self.assertEqual(set(rows[0]['messages']), {'it','en'})

    @unittest.skipUnless(importlib.util.find_spec('pyshacl'), 'pySHACL unavailable')
    def test_extension_live(self):
        """GEN-03/12: the extra YAML rule executes without Python rule dispatch."""
        from pyshacl import validate
        from ddta_shacl.rule_tester import project_results
        r = self.generate(rules=self._extended_rules(), meta=True)
        self.assertTrue(r.inspection.ok, r.report())
        rule = next(x for x in r.catalog if x['transformation'] == 'TEST-FUNCTIONAL')
        for text, expected in [('e:x e:flag true .', 0), ('e:x e:flag true, false .', 1)]:
            data = Graph().parse(data='@prefix e:<urn:demo:struct:> . ' + text, format='turtle')
            data += self.vocab
            _, report, _ = validate(data, shacl_graph=r.graph, inference='none', advanced=False,
                                    do_owl_imports=False, js=False)
            rows = project_results(report, rule['iri'])
            self.assertEqual(len(rows), expected)
            if expected:
                self.assertEqual(rows[0]['focusNode'], EX.x.n3())
                self.assertEqual(rows[0]['resultPath'], EX.flag.n3())
                self.assertEqual(rows[0]['sourceConstraintComponent'], SH.MaxCountConstraintComponent.n3())
                self.assertEqual(rows[0]['messages'], {'it':'Al massimo un valore.', 'en':'At most one value.'})

    def test_cli(self):
        """GEN-10: CLI preserves input, refuses overwrite and reports partial verification."""
        import subprocess
        import sys
        import json
        source = ROOT / 'examples/structural/vocabulary.ttl'
        before = sha256(source.read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'result'
            args = [sys.executable, '-B', '-m', 'ddta_shacl.generate_cli', '--ontology',
                    f'demo={source}', '--rules', str(ROOT/'standard/owl_to_shacl.yaml'),
                    '--static-only', '--output', str(out)]
            proc = subprocess.run(args,cwd=ROOT,capture_output=True,text=True)
            self.assertEqual(proc.returncode,2,proc.stderr)
            report = json.loads((out/'generation.json').read_text(encoding='utf-8'))
            self.assertEqual(report['shapeCount'],12)
            self.assertEqual(report['coverageStatus'],'partial')
            self.assertEqual(report['sha256'],sha256((out/'generated.ttl').read_bytes()).hexdigest())
            self.assertEqual(subprocess.run(args,cwd=ROOT,capture_output=True).returncode,1)
        self.assertEqual(before,sha256(source.read_bytes()).hexdigest())
