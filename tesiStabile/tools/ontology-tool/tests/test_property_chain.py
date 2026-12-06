"""Generic OWL property-chain export: validation, order and round-trip."""
import tempfile
import unittest
from pathlib import Path
from rdflib import Graph, Namespace, OWL
from rdflib.collection import Collection
from ddta_ontology.workflow import validate_sources, generate_turtle
from ddta_ontology.errors import OntologySourceError

N = Namespace('https://example.org/ddta/network#')
SAMPLE = Path(__file__).parent / 'fixtures/NETWORK_SAMPLE.md'

class PropertyChainTests(unittest.TestCase):
    def run_case(self, value, kind='object-properties'):
        text = SAMPLE.read_text(encoding='utf-8')
        start = text.index('  - iri: network:connectsTo')
        prop = text[start:text.index('```', start)]
        text = text.replace(prop, prop.replace('    status:', f'    propertyChainAxiom: {value}\n    status:', 1) + prop.replace('network:connectsTo', 'network:forwardsTo'))
        if kind == 'datatype-properties':
            text = text.replace('record: object-properties', 'record: datatype-properties')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'source.md'
            path.write_text(text, encoding='utf-8')
            v = validate_sources([path])
            ttl = generate_turtle(v).turtle['network']
            self.assertEqual(ttl, generate_turtle(v).turtle['network'])
            return Graph().parse(data=ttl, format='turtle')

    def test_order_and_recursive_head(self):
        g = self.run_case('[network:connectsTo, network:forwardsTo, network:forwardsTo]')
        head = g.value(N.connectsTo, OWL.propertyChainAxiom)
        self.assertEqual(list(Collection(g, head)), [N.connectsTo, N.forwardsTo, N.forwardsTo])
        self.assertFalse(list(g.objects(N.forwardsTo, OWL.propertyChainAxiom)))

    def test_reverse_order(self):
        g = self.run_case('[network:forwardsTo, network:connectsTo]')
        self.assertEqual(list(Collection(g, g.value(N.connectsTo, OWL.propertyChainAxiom))), [N.forwardsTo, N.connectsTo])

    def test_invalid_chains(self):
        for value in ('[]', '[network:connectsTo]', 'network:connectsTo', 'true', 'null', '[network:connectsTo, network:Unknown]', '[network:connectsTo, network:Router]', '[network:connectsTo, other:x]', '[network:connectsTo, [network:forwardsTo]]'):
            with self.subTest(value=value), self.assertRaises(OntologySourceError):
                self.run_case(value)

    def test_datatype_head_rejected(self):
        with self.assertRaises(OntologySourceError):
            self.run_case('[network:connectsTo, network:forwardsTo]', 'datatype-properties')

    def test_cross_module_reference(self):
        base = SAMPLE.read_text(encoding='utf-8')
        extension = base.replace('network', 'transport')
        extension = extension.replace('    status: approved\n    domain:', '    propertyChainAxiom: [transport:connectsTo, network:connectsTo]\n    status: approved\n    domain:')
        T = Namespace('https://example.org/ddta/transport#')
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp)/'base.md', Path(tmp)/'extension.md'
            a.write_text(base, encoding='utf-8'); b.write_text(extension, encoding='utf-8')
            v = validate_sources([a, b])
            output = generate_turtle(v).turtle
            self.assertEqual(output, generate_turtle(validate_sources([b, a])).turtle)
            g = Graph().parse(data=output['transport'], format='turtle')
            self.assertEqual(list(Collection(g, g.value(T.connectsTo, OWL.propertyChainAxiom))), [T.connectsTo, N.connectsTo])
            with self.assertRaises(OntologySourceError):
                validate_sources([b])

    def test_datatype_member_rejected(self):
        base = SAMPLE.read_text(encoding='utf-8')
        start = base.index('```yaml ddta-ontology\nrecord: object-properties')
        datatype = base[start:].replace('object-properties', 'datatype-properties').replace('network:connectsTo', 'network:metric').replace('range: network:Router', 'range: xsd:string')
        text = base.replace('    status: approved\n    domain:', '    propertyChainAxiom: [network:connectsTo, network:metric]\n    status: approved\n    domain:') + '\n' + datatype
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'source.md'; p.write_text(text, encoding='utf-8')
            with self.assertRaisesRegex(OntologySourceError, 'unresolved or invalid reference'):
                validate_sources([p])

    def test_reasoner_on_exported_axiom(self):
        try:
            from owlrl import DeductiveClosure, OWLRL_Semantics
        except ImportError:
            self.skipTest('owlrl not installed')
        g = self.run_case('[network:connectsTo, network:forwardsTo]')
        g.add((N.a, N.connectsTo, N.b))
        g.add((N.b, N.forwardsTo, N.c))
        g.add((N.c, N.forwardsTo, N.d))
        self.assertNotIn((N.a, N.connectsTo, N.c), g)
        DeductiveClosure(OWLRL_Semantics).expand(g)
        self.assertIn((N.a, N.connectsTo, N.c), g)
        self.assertIn((N.a, N.connectsTo, N.d), g)
        self.assertNotIn((N.c, N.connectsTo, N.a), g)
