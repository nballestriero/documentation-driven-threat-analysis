"""CORE provenance, inverse-type declarations and domain-independent example query."""
from pathlib import Path
import re
import sys
import tempfile
import unittest
from rdflib import Graph, Namespace, RDF, RDFS, OWL

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ddta_ontology.workflow import validate_sources, generate_turtle
from ddta_ontology.config import load_config_file
from ddta_ontology.errors import OntologySourceError
from derive_content_types import derive, D

C = Namespace('https://w3id.org/ddta/cryptography#')
X = Namespace('https://example.org/ddta/inverse-experiment#')
N = Namespace('https://example.org/ddta/network#')
Y = Namespace('https://example.org/independent#')


class ProvenanceInverseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        stable = ROOT.parents[1]
        cls.core = stable / 'ontologies/core/DDTA_CORE.md'
        cls.crypto = stable / 'ontologies/cryptography/DDTA_CRYPTOGRAPHY.md'
        cls.sample = stable / 'examples/cryptography/EXPERIMENT_INVERSE_FUNCTION_TYPES.ttl'
        cls.config = load_config_file(ROOT / 'ontology-tool.yaml')
        validated = validate_sources([cls.core, cls.crypto], cls.config)
        cls.generated = generate_turtle(validated).turtle
        cls.query = re.search(r'<!-- DDTA-QUERY-INVERSE-CANDIDATES -->\s*```sparql\s*\n(.*?)\n```',
                              cls.core.read_text(encoding='utf-8'), re.S).group(1)

    def graphs(self):
        vocabulary = Graph()
        for ttl in self.generated.values():
            vocabulary.parse(data=ttl, format='turtle')
        return Graph().parse(self.sample, format='turtle'), vocabulary

    def rows(self, source, vocabulary):
        before = set(source), set(vocabulary)
        rows = [tuple(row) for row in (source + vocabulary).query(self.query)]
        self.assertEqual((set(source), set(vocabulary)), before)
        return rows

    def test_core_axioms_and_scope(self):
        core = Graph().parse(data=self.generated['core'], format='turtle')
        for p, expected in ((D.isDerivedFrom, D.ContractElement),
                            (D.isInverseFunctionOf, D.FunctionType)):
            self.assertIn((p, RDF.type, OWL.ObjectProperty), core)
            self.assertEqual(set(core.objects(p, RDFS.domain)), {expected})
            self.assertEqual(set(core.objects(p, RDFS.range)), {expected})
            for char in (OWL.TransitiveProperty, OWL.FunctionalProperty, OWL.InverseFunctionalProperty):
                self.assertNotIn((p, RDF.type, char), core)
        self.assertIn((D.isInverseFunctionOf, RDF.type, OWL.SymmetricProperty), core)
        self.assertNotIn((D.isDerivedFrom, RDF.type, OWL.SymmetricProperty), core)
        self.assertFalse(list(core.objects(D.isInverseFunctionOf, OWL.inverseOf)))

    def test_vocab_decryption_no_fixed_output_type(self):
        _, vocab = self.graphs()
        self.assertIn((C.Decryption, RDF.type, D.FunctionType), vocab)
        self.assertIn((C.Decryption, D.isInverseFunctionOf, C.Encryption), vocab)
        self.assertFalse(list(vocab.objects(C.Decryption, D.producesContentType)))

    def test_candidate_query_uses_provenance_and_contract_identity(self):
        source, vocab = self.graphs()
        self.assertEqual(self.rows(source, vocab), [(X.EncryptA, X.DecryptA, X.MessageA,
                                                    X.MessageA1, X.MessageA2)])
        source.remove((X.DecryptInputA, D.hasContractElement, X.MessageA1))
        self.assertEqual(self.rows(source, vocab), [])

    def test_candidate_query_not_specific_to_crypto_and_both_directions(self):
        source, _ = self.graphs()
        substitutions = {C.Encryption: Y.Encode, C.Decryption: Y.Decode}
        generic = Graph()
        for triple in source:
            generic.add(tuple(substitutions.get(term, term) for term in triple))
        vocab = Graph()
        vocab.add((Y.Encode, RDF.type, D.FunctionType))
        vocab.add((Y.Decode, RDF.type, D.FunctionType))
        expected = [(X.EncryptA, X.DecryptA, X.MessageA, X.MessageA1, X.MessageA2)]
        for left, right in ((Y.Encode, Y.Decode), (Y.Decode, Y.Encode)):
            with self.subTest(left=left):
                vocab.add((left, D.isInverseFunctionOf, right))
                self.assertEqual(self.rows(generic, vocab), expected)
                vocab.remove((left, D.isInverseFunctionOf, right))
        self.assertEqual(self.rows(generic, vocab), [])

    def test_multiple_candidates_are_retained_not_resolved_by_guess(self):
        source, vocab = self.graphs()
        source.add((X.EncryptAlternative, RDF.type, D.Function))
        source.add((X.EncryptAlternative, D.hasFunctionType, C.Encryption))
        source.add((X.EncryptAlternative, D.hasInputContract, X.InputA))
        source.add((X.EncryptAlternative, D.hasOutputContract, X.OutputA))
        self.assertEqual({row[0] for row in self.rows(source, vocab)},
                         {X.EncryptA, X.EncryptAlternative})

    def test_existing_reasoner_keeps_source_and_does_not_restore_type(self):
        source, vocab = self.graphs()
        vocab.add((Y.PNG, RDF.type, D.ContentType))
        source.add((X.MessageA, D.hasContentType, Y.PNG))
        before = set(source)
        enriched, facts, evidence = derive(source, vocab)
        self.assertEqual(set(facts), {(X.MessageA1, D.hasContentType, C.Ciphertext),
                                     (X.MessageB1, D.hasContentType, C.Ciphertext)})
        self.assertEqual(len(evidence), 2)
        self.assertFalse(list(enriched.objects(X.MessageA2, D.hasContentType)))
        self.assertNotIn((X.MessageA1, D.hasContentType, Y.PNG), enriched)
        self.assertFalse(list(enriched.triples((X.DecryptA, D.isInverseFunctionOf, None))))
        self.assertEqual(set(source), before)

    def network_schema(self, value, *, datatype=False):
        sample = (ROOT / 'tests/fixtures/NETWORK_SAMPLE.md').read_text(encoding='utf-8')
        sample = sample.replace('    domain: network:Router', f'    symmetric: {value}\n    domain: network:Router', 1)
        if datatype:
            sample = sample.replace('record: object-properties', 'record: datatype-properties').replace('range: network:Router', 'range: xsd:string')
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'sample.md'
            p.write_text(sample, encoding='utf-8')
            result = validate_sources([p])
            generated = generate_turtle(result).turtle['network']
            self.assertEqual(generated, generate_turtle(result).turtle['network'])
            return Graph().parse(data=generated, format='turtle')

    def test_symmetric_yaml_is_generic_and_false_is_not_asymmetry(self):
        self.assertIn((N.connectsTo, RDF.type, OWL.SymmetricProperty), self.network_schema('true'))
        g = self.network_schema('false')
        self.assertNotIn((N.connectsTo, RDF.type, OWL.SymmetricProperty), g)
        self.assertNotIn((N.connectsTo, RDF.type, OWL.AsymmetricProperty), g)

    def test_bad_symmetric_yaml_rejected(self):
        for bad in ('"true"', '1', 'null', '[true]'):
            with self.subTest(bad=bad), self.assertRaises(OntologySourceError):
                self.network_schema(bad)
        with self.assertRaises(OntologySourceError):
            self.network_schema('true', datatype=True)


if __name__ == '__main__':
    unittest.main()
