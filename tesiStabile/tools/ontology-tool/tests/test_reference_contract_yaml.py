import importlib.util, unittest
from pathlib import Path
from rdflib import Graph, Namespace, RDF, OWL, RDFS
from rdflib.compare import isomorphic
from ddta_ontology.workflow import validate_sources, generate_turtle
from ddta_ontology.config import load_config_file
from ddta_shacl import Source, extract, inspect
from ddta_shacl.runtime import execute_native, native_results
from ddta_shacl.standard_validator import SH
D=Namespace('https://w3id.org/ddta/core#')
C=Namespace('https://w3id.org/ddta/cryptography#')
TOOL=Path(__file__).resolve().parents[1]
ROOT=TOOL.parents[1]
CORE=ROOT/'ontologies/core/DDTA_CORE.md'
CRYPTO=ROOT/'ontologies/cryptography/DDTA_CRYPTOGRAPHY.md'
REF=CRYPTO.with_name('DDTA_CRYPTOGRAPHY_CONTRACTS.md')
B1_TTL = r"""@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix crypto: <https://w3id.org/ddta/cryptography#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

crypto:Encryption
    ddta:hasReferenceInputContract crypto:EncryptionReferenceInput ;
    ddta:hasReferenceOutputContract crypto:EncryptionReferenceOutput .

crypto:EncryptionReferenceInput a ddta:Contract ;
    ddta:hasContractElement crypto:EncryptionReferenceSource, crypto:EncryptionReferenceKey .
crypto:EncryptionReferenceOutput a ddta:Contract ;
    ddta:hasContractElement crypto:EncryptionReferenceResult .

crypto:EncryptionReferenceSource a ddta:ContractElement ;
    ddta:hasContentType crypto:Plaintext ;
    ddta:minOccurs 1 ;
    ddta:maxOccurs 1 .

crypto:EncryptionReferenceKey a ddta:ContractElement ;
    ddta:hasContentType crypto:CryptographicKey ;
    ddta:minOccurs 1 ;
    ddta:maxOccurs 1 .

crypto:EncryptionReferenceResult a ddta:ContractElement ;
    ddta:hasContentType crypto:Ciphertext ;
    ddta:minOccurs 1 ;
    ddta:maxOccurs 1 .

crypto:SymmetricEncryption
    ddta:hasReferenceInputContract crypto:SymmetricEncryptionReferenceInput ;
    ddta:hasReferenceOutputContract crypto:SymmetricEncryptionReferenceOutput .

crypto:SymmetricEncryptionReferenceInput a ddta:Contract ;
    ddta:hasContractElement crypto:SymmetricEncryptionReferenceSource, crypto:SymmetricEncryptionReferenceKey .
crypto:SymmetricEncryptionReferenceOutput a ddta:Contract ;
    ddta:hasContractElement crypto:SymmetricEncryptionReferenceResult .

crypto:SymmetricEncryptionReferenceSource a ddta:ContractElement ;
    ddta:hasContentType crypto:Plaintext ;
    ddta:minOccurs 1 ;
    ddta:maxOccurs 1 .

crypto:SymmetricEncryptionReferenceKey a ddta:ContractElement ;
    ddta:hasContentType crypto:SymmetricKey ;
    ddta:minOccurs 1 ;
    ddta:maxOccurs 1 .

crypto:SymmetricEncryptionReferenceResult a ddta:ContractElement ;
    ddta:hasContentType crypto:Ciphertext ;
    ddta:minOccurs 1 ;
    ddta:maxOccurs 1 .

crypto:AsymmetricEncryption
    ddta:hasReferenceInputContract crypto:AsymmetricEncryptionReferenceInput ;
    ddta:hasReferenceOutputContract crypto:AsymmetricEncryptionReferenceOutput .

crypto:AsymmetricEncryptionReferenceInput a ddta:Contract ;
    ddta:hasContractElement crypto:AsymmetricEncryptionReferenceSource, crypto:AsymmetricEncryptionReferenceKey .
crypto:AsymmetricEncryptionReferenceOutput a ddta:Contract ;
    ddta:hasContractElement crypto:AsymmetricEncryptionReferenceResult .

crypto:AsymmetricEncryptionReferenceSource a ddta:ContractElement ;
    ddta:hasContentType crypto:Plaintext ;
    ddta:minOccurs 1 ;
    ddta:maxOccurs 1 .

crypto:AsymmetricEncryptionReferenceKey a ddta:ContractElement ;
    ddta:hasContentType crypto:PublicKey ;
    ddta:minOccurs 1 ;
    ddta:maxOccurs 1 .

crypto:AsymmetricEncryptionReferenceResult a ddta:ContractElement ;
    ddta:hasContentType crypto:Ciphertext ;
    ddta:minOccurs 1 ;
    ddta:maxOccurs 1 .

"""
class ReferenceYamlTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        config=load_config_file(TOOL/'ontology-tool.yaml')
        cls.validation=validate_sources([CORE,CRYPTO,REF],config)
        cls.generated=generate_turtle(cls.validation).turtle
        cls.vocab=Graph()
        for text in cls.generated.values(): cls.vocab.parse(data=text,format='turtle')
        cls.expected=Graph().parse(data=B1_TTL,format='turtle')
    def test_equivalence_b1(self):
        props={D.hasReferenceInputContract,D.hasReferenceOutputContract,D.hasContractElement,D.hasContentType,D.minOccurs,D.maxOccurs}
        subjects=set(self.expected.subjects())
        actual=Graph()
        for s,p,o in self.vocab:
            if s in subjects and (p in props or (p==RDF.type and o in {D.Contract,D.ContractElement})): actual.add((s,p,o))
        self.assertEqual(len(actual),57)
        self.assertTrue(isomorphic(actual,self.expected))
    def test_metadata_and_identity(self):
        subjects=set(self.expected.subjects(RDF.type,D.Contract))|set(self.expected.subjects(RDF.type,D.ContractElement))
        self.assertEqual(len(subjects),15)
        for s in subjects:
            self.assertIn((s,RDF.type,OWL.NamedIndividual),self.vocab)
            self.assertTrue(list(self.vocab.objects(s,RDFS.label)))
        self.assertFalse(list(self.vocab.subjects(RDF.type,D.Function)))
    def test_determinism(self):
        self.assertEqual(self.generated,generate_turtle(self.validation).turtle)
    @unittest.skipUnless(importlib.util.find_spec('pyshacl'),'pySHACL required')
    def test_native_shacl(self):
        inspection = inspect(extract([Source('core', CORE)]), self.vocab)
        self.assertTrue(inspection.ok, inspection.issues)
        _, report = execute_native(self.vocab, Graph(), inspection.graph)
        self.assertFalse(any(report.value(node, SH.resultSeverity) == SH.Violation
                             for node in native_results(report)), report)
if __name__=='__main__': unittest.main()
