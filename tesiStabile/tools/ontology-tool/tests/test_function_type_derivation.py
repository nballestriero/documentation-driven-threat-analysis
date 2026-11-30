import sys, tempfile, unittest
from pathlib import Path
from rdflib import Graph, Namespace, RDF
from rdflib.compare import isomorphic
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from derive_content_types import derive, stable_ttl, D
from ddta_ontology.workflow import validate_sources, generate_turtle
from ddta_ontology.config import load_config_file
from ddta_ontology.errors import OntologySourceError
X=Namespace('https://example.org/ddta/crypto-experiment#')
C=Namespace('https://w3id.org/ddta/cryptography#')
Y=Namespace('https://example.org/independent#')
class FunctionTypeDerivationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        stable=ROOT.parents[1]
        cls.core=stable/'ontologies/core/DDTA_CORE.md'
        cls.crypto=stable/'ontologies/cryptography/DDTA_CRYPTOGRAPHY.md'
        cls.source=stable/'examples/cryptography/EXPERIMENT_FUNCTION_TYPES.ttl'
        cls.config=load_config_file(ROOT/'ontology-tool.yaml')
        validated=validate_sources([cls.core,cls.crypto],cls.config)
        cls.generated=generate_turtle(validated).turtle
    def graphs(self):
        v=Graph()
        for text in self.generated.values():v.parse(data=text,format='turtle')
        return Graph().parse(self.source,format='turtle'),v
    def test_generic_derivation_and_scope(self):
        s,v=self.graphs(); before=set(s); voc=set(v)
        enriched,facts,evidence=derive(s,v)
        self.assertEqual(set(facts),{(X.A1,D.hasContentType,C.Ciphertext),(X.B1,D.hasContentType,C.Ciphertext),(X.A2,D.hasContentType,C.HashDigest),(X.A3,D.hasContentType,C.DigitalSignature)})
        self.assertEqual(len(evidence),4);self.assertEqual(set(s),before);self.assertEqual(set(v),voc)
        self.assertFalse(list(enriched.objects(X.A1Part,D.hasContentType)))
        self.assertFalse(list(enriched.objects(X.PrepareMessage,D.hasFunctionType)))
        self.assertTrue(isomorphic(enriched,Graph().parse(data=stable_ttl(enriched),format='turtle')))
        self.assertEqual(stable_ttl(enriched),stable_ttl(derive(s,v)[0]))
    def test_extension_without_code_change(self):
        s,v=self.graphs();v.add((Y.Arbitrary,RDF.type,D.FunctionType));v.add((Y.Output,RDF.type,D.ContentType));v.add((Y.Arbitrary,D.producesContentType,Y.Output))
        s.add((X.F1,D.hasFunctionType,Y.Arbitrary))
        _,facts,_=derive(s,v);self.assertIn((X.A1,D.hasContentType,Y.Output),facts);self.assertIn((X.B1,D.hasContentType,Y.Output),facts)
    def test_declared_fact_not_counted_as_new(self):
        s,v=self.graphs();s.add((X.A1,D.hasContentType,C.Ciphertext));_,facts,evidence=derive(s,v)
        self.assertEqual(len(facts),3);self.assertTrue(any(e['alreadyDeclared'] for e in evidence))
    def test_no_mapping_no_inference(self):
        s,v=self.graphs();v.remove((C.Encryption,D.producesContentType,None));_,facts,_=derive(s,v)
        self.assertFalse(list(facts.objects(X.A1,D.hasContentType)))
    def test_wrong_range_rejected_by_yaml_validator(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'crypto.md';p.write_text(self.crypto.read_text(encoding='utf-8').replace('target: crypto:Ciphertext','target: crypto:Signing'),encoding='utf-8')
            with self.assertRaises(OntologySourceError):validate_sources([self.core,p],self.config)
    def test_unresolved_assertion_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'crypto.md';p.write_text(self.crypto.read_text(encoding='utf-8').replace('target: crypto:Ciphertext','target: crypto:Missing'),encoding='utf-8')
            with self.assertRaises(OntologySourceError):validate_sources([self.core,p],self.config)
    def test_no_vocabulary_name_assumption(self):
        s,v=self.graphs();s.remove((X.F1,D.hasFunctionType,None));s.add((X.Encryption,RDF.type,D.Function));s.add((X.Encryption,D.hasOutputContract,X.Output1))
        _,facts,_=derive(s,v);self.assertFalse(list(facts.objects(X.A1,D.hasContentType)))
