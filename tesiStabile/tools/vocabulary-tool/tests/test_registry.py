"""Independent vocabulary acceptance and regression tests."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from rdflib import BNode, Graph, URIRef
from rdflib.compare import isomorphic
from rdflib.namespace import OWL, RDFS
from ddta_vocabulary.api import OntologySource, load_vocabulary

ROOT = Path(__file__).resolve().parents[1]
CORE = 'urn:demo:core:'
EXT = 'urn:demo:extension:'


class VocabularyTests(unittest.TestCase):
    """Verify the public API without any editor or validation engine."""

    def sources(self):
        """Return independently parsed fixture graphs."""
        return [OntologySource(m, m + '.ttl', Graph().parse(
            ROOT / 'examples' / (m + '.ttl'), format='turtle'))
                for m in ('core', 'extension')]

    def test_extract(self):
        """VOC-REG-01: recognize named declarations, not references or prefixes."""
        r = load_vocabulary(self.sources())
        self.assertEqual(r.report()['availableCount'], 7)
        self.assertEqual(r.lookup(CORE + 'stores', active_only=False)[0].categories,
                         ('object-property',))
        self.assertEqual(r.lookup(EXT + 'Encryption', active_only=False)[0].categories,
                         ('individual',))
        self.assertFalse(r.lookup(str(OWL.Class), active_only=False))

    def test_selection(self):
        """VOC-REG-02: no implicit activation, including owl:imports."""
        r = load_vocabulary(self.sources())
        self.assertFalse(r.search())
        ext = r.select_modules(['extension'])
        self.assertEqual(ext.report()['activeCount'], 2)
        self.assertFalse(ext.lookup(CORE + 'Function'))
        self.assertTrue(ext.lookup(CORE + 'Function', active_only=False))
        self.assertFalse(r.search())
        with self.assertRaises(ValueError):
            r.select_modules(['missing'])

    def test_metadata(self):
        """VOC-REG-03: preserve bilingual annotations and RDF union structure."""
        r = load_vocabulary(self.sources()).select_modules(['core'])
        g = r.graph()
        head = g.value(g.value(URIRef(CORE + 'stores'), RDFS.range), OWL.unionOf)
        self.assertEqual(set(g.items(head)), {URIRef(CORE + 'Store'),
                                               URIRef(CORE + 'Content')})
        terms = r.report()['sources'][0]['terms']
        term = next(t for t in terms if t['iri'] == CORE + 'Function')
        self.assertEqual(term['labels'], ['"Function"@en', '"Funzione"@it'])
        self.assertEqual(term['comments'], [])
        self.assertEqual(list(g.objects(URIRef(CORE + "Function"), RDFS.comment)), [])

    def test_determinism(self):
        """VOC-REG-04: independent parses and reversed input yield identical reports."""
        a = load_vocabulary(self.sources()).select_modules(['core', 'extension'])
        b = load_vocabulary(reversed(self.sources())).select_modules(['extension', 'core'])
        self.assertEqual(a.report(), b.report())
        self.assertTrue(isomorphic(a.graph(), b.graph()))

    def test_isolation(self):
        """VOC-REG-04: input/output mutation cannot change the registry."""
        sources = self.sources()
        r = load_vocabulary(sources).select_modules(['core'])
        before = r.report()
        sources[0].graph.remove((None, None, None))
        r.graph().remove((None, None, None))
        self.assertEqual(before, r.report())
        with self.assertRaises(TypeError):
            r.documents['core'] = 'changed'

    def test_extension_and_identity(self):
        """VOC-REG-05: new vocabulary, same local names, multiple declarations."""
        sources = self.sources()
        graph = Graph().parse(data='''@prefix owl: <http://www.w3.org/2002/07/owl#> .
            <urn:new:Function> a owl:Class .
            <urn:demo:core:Function> a owl:Class, owl:NamedIndividual .''', format='turtle')
        r = load_vocabulary(sources + [OntologySource('new', 'new.ttl', graph)])
        r = r.select_modules(['new'])
        self.assertEqual(len(r.search('Function', category='class')), 2)
        self.assertEqual(len(r.lookup(CORE + 'Function', active_only=False)), 2)
        self.assertEqual(r.lookup(CORE + 'Function')[0].categories, ('class', 'individual'))

    def test_anonymous_scopes(self):
        """VOC-REG-03/04: identical blank labels in different modules stay separate."""
        graph = Graph()
        graph.add((URIRef(CORE + 'stores'), RDFS.range, BNode('same')))
        r = load_vocabulary([OntologySource('one', 'one.ttl', graph),
                             OntologySource('two', 'two.ttl', graph)])
        merged = r.select_modules(['one', 'two']).graph()
        self.assertEqual(len(set(merged.objects(URIRef(CORE + 'stores'), RDFS.range))), 2)
        self.assertEqual(len(graph), 1)

    def test_invalid_sources(self):
        """VOC-REG-02: refuse missing or ambiguous module identities."""
        with self.assertRaises(ValueError):
            load_vocabulary([])
        with self.assertRaises(ValueError):
            load_vocabulary(self.sources() * 2)

    def test_cli(self):
        """VOC-REG-06: CLI matches API counts, refuses overwrite and unknown modules."""
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'report.json'
            args = [sys.executable, '-m', 'ddta_vocabulary.cli', '--ontology',
                    'core=' + str(ROOT / 'examples/core.ttl'), '--active', 'core',
                    '--output', str(out)]
            result = subprocess.run(args, cwd=ROOT, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(out.read_text(encoding='utf-8'))['activeCount'], 5)
            old = out.read_bytes()
            self.assertEqual(subprocess.run(args, cwd=ROOT, capture_output=True).returncode, 2)
            self.assertEqual(out.read_bytes(), old)
            args[args.index('--active') + 1] = 'missing'
            self.assertEqual(subprocess.run(args, cwd=ROOT, capture_output=True).returncode, 2)
