"""Generalization from actual generated DDTA OWL, not output-type guessing."""
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from rdflib import Graph, Namespace, OWL, RDF, RDFS, Literal
from rdflib.collection import Collection
from ddta_ontology.workflow import validate_sources, generate_turtle
from ddta_ontology.config import load_config_file
from ddta_ontology.errors import OntologySourceError
from ddta_shacl import Source, extract, inspect
from ddta_shacl.runtime import execute_native, native_results

ROOT = Path(__file__).resolve().parents[1]
STABLE = ROOT.parents[1]
D = Namespace('https://w3id.org/ddta/core#')
C = Namespace('https://w3id.org/ddta/cryptography#')
X = Namespace('https://example.org/ddta/crypto-experiment#')
Y = Namespace('https://example.org/independent#')
SH = Namespace('http://www.w3.org/ns/shacl#')

class FunctionTypeDerivationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.core = STABLE/'ontologies/core/DDTA_CORE.md'
        cls.crypto = STABLE/'ontologies/cryptography/DDTA_CRYPTOGRAPHY.md'
        cls.config = load_config_file(ROOT/'ontology-tool.yaml')
        v = validate_sources([cls.core, cls.crypto, cls.crypto.with_name('DDTA_CRYPTOGRAPHY_CONTRACTS.md')], cls.config)
        cls.generated = generate_turtle(v).turtle
        vocabulary = Graph().parse(data=cls.generated['core'], format='turtle')
        inspection = inspect(extract([Source('core', cls.core)]), vocabulary,
                             meta=bool(importlib.util.find_spec('pyshacl')))
        if inspection.issues:
            raise AssertionError(inspection.issues)
        cls.shapes = inspection.graph
        if cls.generated != generate_turtle(v).turtle:
            raise AssertionError('Nondeterministic export')

    def graphs(self):
        vocab = Graph()
        for ttl in self.generated.values():
            vocab.parse(data=ttl, format='turtle')
        source = Graph().parse(STABLE/'examples/cryptography/FUNCTION_TYPE_DERIVATION.ttl', format='turtle')
        return source, vocab

    def test_core_vocabulary_and_chains(self):
        g = Graph().parse(data=self.generated['core'],format='turtle')
        for cls, prop in ((D.FunctionType,D.hasFunctionType),(D.ContentType,D.hasContentType),(D.ResourceType,D.hasResourceType)):
            spec = D['specializes'+str(cls).split('#')[-1]]
            self.assertEqual(list(Collection(g,g.value(prop,OWL.propertyChainAxiom))),[prop,spec])
            self.assertEqual(set(g.objects(spec,RDFS.domain)),{cls})
            self.assertEqual(set(g.objects(spec,RDFS.range)),{cls})
            self.assertNotIn((spec,RDF.type,OWL.TransitiveProperty),g)
        for prop in (D.hasReferenceInputContract,D.hasReferenceOutputContract):
            self.assertEqual(set(g.objects(prop,RDFS.domain)),{D.FunctionType})
            self.assertEqual(set(g.objects(prop,RDFS.range)),{D.Contract})
        self.assertEqual(len(set(g.subjects(RDF.type,OWL.Class))-set(g.subjects(OWL.unionOf,None))),16)
        self.assertEqual(len(set(g.subjects(RDF.type,OWL.ObjectProperty))),32)
        self.assertEqual(len(set(g.subjects(RDF.type,OWL.DatatypeProperty))),2)

    def test_generic_pattern_works_without_reasoner(self):
        source,vocab=self.graphs()
        source.add((Y.F,D.hasFunctionType,C.SymmetricEncryption))
        rows=list((source+vocab).query('''PREFIX d: <https://w3id.org/ddta/core#>
            PREFIX c: <https://w3id.org/ddta/cryptography#>
            SELECT DISTINCT ?f WHERE { ?f d:hasFunctionType/d:specializesFunctionType* c:Encryption . }'''))
        self.assertEqual({row.f for row in rows},{X.F1,Y.F})

    @unittest.skipUnless(importlib.util.find_spec('owlrl'),'OWL RL required')
    def test_actual_exported_chains_and_no_reverse(self):
        from owlrl import DeductiveClosure, OWLRL_Semantics
        source,vocab=self.graphs()
        source.add((Y.F,RDF.type,D.Function));source.add((Y.F,D.hasFunctionType,C.SymmetricEncryption))
        source.add((Y.K,RDF.type,D.ContractElement));source.add((Y.K,D.hasContentType,C.SymmetricKey))
        source.add((Y.Parent,D.hasSubFunction,Y.F))
        source.add((Y.General,D.hasFunctionType,C.Encryption))
        source.add((Y.GeneralKey,D.hasContentType,C.CryptographicKey))
        source.add((Y.F,D.hasOutputContract,Y.Output));source.add((Y.Output,D.hasContractElement,Y.Element))
        vocab.add((C.Encryption,D.hasReferenceOutputContract,Y.Ref))
        vocab.add((Y.Ref,D.hasContractElement,Y.RefElem));vocab.add((Y.RefElem,D.hasContentType,C.Ciphertext))
        before=set(source),set(vocab)
        graph=source+vocab;DeductiveClosure(OWLRL_Semantics).expand(graph)
        for t in ((Y.F,D.hasFunctionType,C.Encryption),(Y.K,D.hasContentType,C.CryptographicKey)):
            self.assertIn(t,graph)
        for t in ((Y.General,D.hasFunctionType,C.SymmetricEncryption),(Y.GeneralKey,D.hasContentType,C.SymmetricKey),(Y.Parent,D.hasFunctionType,C.Encryption),(C.SymmetricEncryption,D.hasReferenceOutputContract,Y.Ref),(Y.Element,D.hasContentType,C.Ciphertext)):
            self.assertNotIn(t,graph)
        self.assertEqual((set(source),set(vocab)),before)

    @unittest.skipUnless(importlib.util.find_spec('owlrl'),'OWL RL required')
    def test_untyped_output_remains_untyped(self):
        from owlrl import DeductiveClosure, OWLRL_Semantics
        source,vocab=self.graphs();graph=source+vocab
        DeductiveClosure(OWLRL_Semantics).expand(graph)
        for item in (X.A1,X.B1,X.A2,X.A3,X.A1Part):
            self.assertFalse(list(graph.objects(item,D.hasContentType)))

    @unittest.skipUnless(importlib.util.find_spec('owlrl'),'OWL RL required')
    def test_multiple_parents_and_multilevel_other_domain(self):
        from owlrl import DeductiveClosure, OWLRL_Semantics
        _,g=self.graphs()
        for prop,spec in ((D.hasFunctionType,D.specializesFunctionType),(D.hasContentType,D.specializesContentType),(D.hasResourceType,D.specializesResourceType)):
            g.add((Y.F,prop,Y.Special));g.add((Y.Special,spec,Y.General1));g.add((Y.Special,spec,Y.General2));g.add((Y.General1,spec,Y.Top))
        DeductiveClosure(OWLRL_Semantics).expand(g)
        for prop in (D.hasFunctionType,D.hasContentType,D.hasResourceType):
            self.assertEqual(set(g.objects(Y.F,prop)),{Y.Special,Y.General1,Y.General2,Y.Top})

    @unittest.skipUnless(importlib.util.find_spec('owlrl'), 'OWL RL required')
    def test_resource_type_direction_and_scope(self):
        """RT-01/02: explicit categories generalize, not structural identity."""
        from owlrl import DeductiveClosure, OWLRL_Semantics

        _, vocabulary = self.graphs()
        source = Graph().parse(data=f"""
            @prefix d: <{D}> .
            @prefix x: <{Y}> .
            x:Link a d:CommunicationChannel ;
                d:hasResourceType x:Specific, x:Local ;
                d:hasSource x:Endpoint ; d:hasDestination x:Other .
            x:GeneralLink a d:Resource ; d:hasResourceType x:General .
            x:Endpoint a d:Resource .
            x:Other a d:Resource .
            x:Specific a d:ResourceType ;
                d:specializesResourceType x:General, x:Physical .
            x:General a d:ResourceType ; d:specializesResourceType x:Top .
            x:Physical a d:ResourceType .
            x:Top a d:ResourceType .
            x:Local a d:ResourceType .
        """, format='turtle')
        before = set(source)
        graph = source + vocabulary
        DeductiveClosure(OWLRL_Semantics).expand(graph)
        self.assertEqual(set(graph.objects(Y.Link, D.hasResourceType)),
                         {Y.Specific, Y.Local, Y.General, Y.Physical, Y.Top})
        self.assertEqual(set(graph.objects(Y.GeneralLink, D.hasResourceType)),
                         {Y.General, Y.Top})
        self.assertFalse(list(graph.objects(Y.Endpoint, D.hasResourceType)))
        self.assertFalse(list(graph.objects(Y.Other, D.hasResourceType)))
        self.assertNotIn((Y.Specific, D.specializesResourceType, Y.Top), graph)
        self.assertNotIn((Y.Link, OWL.sameAs, Y.GeneralLink), graph)
        self.assertEqual(before, set(source))

    @unittest.skipUnless(importlib.util.find_spec('pyshacl'), 'pySHACL required')
    def test_resource_type_optional_multiple_and_cycles(self):
        """RT-01/02: real native constraints recognize valid Resource subclasses."""
        vocabulary = Graph().parse(data=self.generated['core'], format='turtle')
        cases = [
            ('d:Store1 a d:Store .', True),
            ('d:Store1 a d:Store ; d:hasResourceType d:A,d:B . '
             'd:A a d:ResourceType . d:B a d:ResourceType .', True),
            ('d:F a d:Function ; d:hasResourceType d:A . '
             'd:A a d:ResourceType .', False),
            ('d:R a d:Resource ; d:hasResourceType d:A .', False),
            ('d:A a d:ResourceType ; d:specializesResourceType d:A .', False),
            ('d:A a d:ResourceType ; d:specializesResourceType d:B . '
             'd:B a d:ResourceType ; d:specializesResourceType d:A .', False),
        ]
        for triples, expected in cases:
            with self.subTest(triples=triples):
                source = Graph().parse(data=f'@prefix d: <{D}> .\n' + triples,
                                       format='turtle')
                _, report = execute_native(source, vocabulary, self.shapes)
                valid = not any(report.value(node, SH.resultSeverity) == SH.Violation
                                for node in native_results(report))
                self.assertEqual(valid, expected)

    def test_reference_shapes_structure(self):
        for prop in (D.hasInputContract,D.hasOutputContract,D.hasReferenceInputContract,D.hasReferenceOutputContract):
            shapes=list(self.shapes.subjects(SH.path,prop))
            self.assertTrue(any(self.shapes.value(s,SH.maxCount)==Literal(1) and self.shapes.value(s,SH.minCount) is None for s in shapes),prop)
        for name,prop in [('FunctionTypeSpecializationShape',D.specializesFunctionType),('ContentTypeSpecializationShape',D.specializesContentType),('ResourceTypeSpecializationShape',D.specializesResourceType)]:
            q=str(self.shapes.value(self.shapes.value(D[name],SH.sparql),SH.select))
            graph=Graph();graph.add((Y.A,prop,Y.B));graph.add((Y.B,prop,Y.C))
            self.assertFalse(list(graph.query(q,initBindings={'this':Y.A})))
            graph.add((Y.C,prop,Y.A))
            self.assertTrue(list(graph.query(q,initBindings={'this':Y.A})))

    @unittest.skipUnless(importlib.util.find_spec('pyshacl'),'pySHACL required')
    def test_real_shacl_optional_and_maximum_and_cycles(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'case.ttl'
            ont=Path(tmp)/'core.ttl';ont.write_text(self.generated['core'],encoding='utf-8')
            pre='@prefix d: <https://w3id.org/ddta/core#> .\n'
            cases=[('d:F a d:Function . d:T a d:FunctionType .',True),('d:A a d:FunctionType ; d:specializesFunctionType d:B,d:C . d:B a d:FunctionType . d:C a d:FunctionType .',True),('d:A a d:FunctionType ; d:specializesFunctionType d:B . d:B a d:FunctionType ; d:specializesFunctionType d:A .',False),('d:A a d:ContentType ; d:specializesContentType d:A .',False)]
            for cls,props in [('Function',['hasInputContract','hasOutputContract']),('FunctionType',['hasReferenceInputContract','hasReferenceOutputContract'])]:
                for prop in props:
                    cases.append((f'd:X a d:{cls} ; d:{prop} d:C1 . d:C1 a d:Contract .',True))
                    cases.append((f'd:X a d:{cls} ; d:{prop} d:C1,d:C2 . d:C1 a d:Contract . d:C2 a d:Contract .',False))
            for triples,expected in cases:
                with self.subTest(triples=triples):
                    path.write_text(pre+triples,encoding='utf-8')
                    _,report=execute_native(Graph().parse(path, format="turtle"),
                                            Graph().parse(ont, format="turtle"), self.shapes)
                    ok=not any(report.value(node, SH.resultSeverity) == SH.Violation for node in native_results(report))
                    self.assertEqual(ok,expected)

    def test_wrong_range_rejected_by_yaml_validator(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'crypto.md';p.write_text(self.crypto.read_text(encoding='utf-8').replace('target: crypto:CryptographicKey','target: crypto:Signing'),encoding='utf-8')
            with self.assertRaises(OntologySourceError):validate_sources([self.core,p,self.crypto.with_name('DDTA_CRYPTOGRAPHY_CONTRACTS.md')],self.config)

    def test_unresolved_assertion_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'crypto.md';p.write_text(self.crypto.read_text(encoding='utf-8').replace('target: crypto:CryptographicKey','target: crypto:Missing'),encoding='utf-8')
            with self.assertRaises(OntologySourceError):validate_sources([self.core,p,self.crypto.with_name('DDTA_CRYPTOGRAPHY_CONTRACTS.md')],self.config)
