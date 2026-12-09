import json, unittest
from rdflib import Graph, Namespace, Literal, URIRef
from ddta_ontology.reference_comparison import compare, D
E=Namespace('urn:example:')
class ComparisonTests(unittest.TestCase):
    def setUp(self):
        self.k=Graph(); self.p=Graph()
        for t in [(E.Child,D.specializesFunctionType,E.Parent),(E.Special,D.specializesContentType,E.General),(E.Parent,D.hasReferenceOutputContract,E.R),(E.R,D.hasContractElement,E.A),(E.R,D.hasContractElement,E.B),(E.A,D.hasContentType,E.General),(E.B,D.hasContentType,E.Other)]: self.k.add(t)
        for t in [(E.F,D.hasFunctionType,E.Child),(E.F,D.hasOutputContract,E.C),(E.C,D.hasContractElement,E.X),(E.C,D.hasContractElement,E.Y),(E.X,D.hasContentType,E.Special),(E.Y,D.hasContentType,E.Other)]: self.p.add(t)
        for g,els in [(self.k,[E.A,E.B]),(self.p,[E.X,E.Y])]:
            for e in els:
                for prop in [D.minOccurs,D.maxOccurs]: g.add((e,prop,Literal(1)))
    def run_compare(self,mode='explicit',**kwargs): return compare(self.p,self.k,E.F,mode=mode,**kwargs)
    def codes(self,**kwargs): return [x['code'].removeprefix('DDTA-RC-') for x in self.run_compare(**kwargs)['diagnostics']]
    def test_exact_specialization_and_read_only(self) -> None:
        """Verify RC-API-01, RC-API-02, RC-API-03, RC-API-06, RC-SEL-02."""
        before=set(self.p),set(self.k); r=self.run_compare(); self.assertEqual(len(r['comparisons'][0]['matches']),2); self.assertEqual(r['diagnostics'],[]); self.assertEqual(before,(set(self.p),set(self.k))); self.assertEqual(json.dumps(r),json.dumps(self.run_compare()))
    def test_interval_inclusion(self) -> None:
        """Verify RC-CARD-03."""
        self.k.set((E.A,D.maxOccurs,Literal(3)))
        for prop in (D.minOccurs,D.maxOccurs): self.p.set((E.X,prop,Literal(2)))
        self.assertNotIn('CARDINALITY',self.codes())
        self.p.set((E.X,D.maxOccurs,Literal(4)))
        self.assertIn('CARDINALITY',self.codes())
    def test_reverse_specialization(self) -> None:
        """Verify RC-MATCH-02."""
        self.k.set((E.A,D.hasContentType,E.Special))
        self.p.set((E.X,D.hasContentType,E.General))
        self.assertIn('MISSING',self.codes())
        self.assertIn('ADDITIONAL-OUTPUT',self.codes())
    def test_partial_ambiguity_and_resolution(self) -> None:
        """Verify RC-MATCH-05."""
        self.p.add((E.C,D.hasContractElement,E.Z)); self.p.add((E.Z,D.hasContentType,E.General))
        result=self.run_compare(); self.assertIn('AMBIGUOUS',self.codes())
        self.assertEqual(len(result['comparisons'][0]['matches']),1)
        self.k.set((E.A,D.hasContentType,E.Special))
        self.assertNotIn('AMBIGUOUS',self.codes())
        self.assertEqual(len(self.run_compare()['comparisons'][0]['matches']),2)
    def test_names_and_order_independent(self) -> None:
        """Verify RC-MATCH-01."""
        old=self.run_compare(); rename={E.X:E.RenamedX,E.Y:E.RenamedY}
        p=Graph()
        for a,b,c in reversed(sorted(self.p,key=lambda v:tuple(map(str,v)))):
            p.add((rename.get(a,a),b,rename.get(c,c)))
        new=compare(p,self.k,E.F,mode='explicit')
        self.assertEqual(new['diagnostics'],old['diagnostics'])
        self.assertEqual(new['comparisons'][0]['matches'],[dict(m,concretePath=[str(rename.get(URIRef(x),x)) for x in m['concretePath']]) for m in old['comparisons'][0]['matches']])
    def test_specific_selection_per_direction(self) -> None:
        """Verify RC-SEL-04, RC-SEL-08."""
        self.k.add((E.Parent,D.hasReferenceInputContract,E.RI))
        self.k.add((E.Child,D.hasReferenceOutputContract,E.R2))
        refs={c['direction']:c['reference'] for c in self.run_compare()['comparisons']}
        self.assertEqual(refs,{'input':str(E.RI),'output':str(E.R2)})
    def test_identity_resolves_ambiguity(self) -> None:
        """Verify RC-MATCH-04, RC-IDENT-01."""
        self.k.add((E.Parent,D.hasReferenceInputContract,E.RI)); self.k.add((E.RI,D.hasContractElement,E.A))
        self.p.add((E.C,D.hasContractElement,E.Z)); self.p.add((E.Z,D.hasContentType,E.Special))
        self.assertIn('AMBIGUOUS',self.codes())
        self.p.add((E.F,D.hasInputContract,E.CI)); self.p.add((E.CI,D.hasContractElement,E.X))
        result=self.run_compare(); self.assertNotIn('AMBIGUOUS',self.codes())
        self.assertEqual([m['concretePath'] for c in result['comparisons'] for m in c['matches'] if m['referencePath']==[str(E.A)]],[[str(E.X)],[str(E.X)]])
    def test_conjunctive_content_types(self) -> None:
        """Verify RC-MATCH-02."""
        self.k.add((E.A,D.hasContentType,E.Other))
        self.assertIn('MISSING',self.codes())
        self.p.add((E.X,D.hasContentType,E.Other))
        self.assertNotIn('MISSING',self.codes())
        self.assertEqual(len(self.run_compare()['comparisons'][0]['matches']),2)
    def test_explicit_unknown_reference(self) -> None:
        """Verify RC-SEL-06."""
        self.assertEqual(self.codes(reference=E.Unknown),['REFERENCE-NOT-AVAILABLE'])
    def test_additional_input(self) -> None:
        """Verify RC-MATCH-06."""
        self.k.remove((E.Parent,D.hasReferenceOutputContract,E.R)); self.k.add((E.Parent,D.hasReferenceInputContract,E.R))
        self.p.remove((E.F,D.hasOutputContract,E.C)); self.p.add((E.F,D.hasInputContract,E.C))
        self.p.add((E.C,D.hasContractElement,E.Z)); self.p.add((E.Z,D.hasContentType,E.Unrelated))
        self.assertIn('ADDITIONAL-INPUT',self.codes())
    def test_extra_output(self) -> None:
        """Verify RC-MATCH-06."""
        self.p.add((E.C,D.hasContractElement,E.Z)); self.p.add((E.Z,D.hasContentType,E.Unrelated)); self.assertIn('ADDITIONAL-OUTPUT',self.codes())
    def test_missing_optional(self) -> None:
        """Verify RC-MATCH-06, RC-CARD-02."""
        self.p.remove((E.C,D.hasContractElement,E.Y)); self.assertIn('MISSING',self.codes()); self.k.set((E.B,D.minOccurs,Literal(0))); self.assertNotIn('MISSING',self.codes())
    def test_untyped(self) -> None:
        """Verify RC-ELIG-02, RC-MATCH-03, RC-MATCH-06."""
        self.p.remove((E.Y,D.hasContentType,None)); self.assertIn('CONTENT-TYPE-SUGGESTION',self.codes()); self.p.remove((E.X,D.hasContentType,None)); self.assertEqual(self.run_compare()['comparisons'][0]['status'],'not-adopted'); self.assertEqual(self.codes(),['CONTENT-TYPES-UNDOCUMENTED'])
    def test_unknown_and_wider(self) -> None:
        """Verify RC-CARD-01, RC-CARD-02."""
        self.p.set((E.X,D.minOccurs,Literal(0))); self.p.remove((E.Y,D.maxOccurs,None)); self.assertIn('CARDINALITY',self.codes()); self.assertIn('CARDINALITY-UNKNOWN',self.codes()); self.assertIn('CARDINALITY',self.codes(mode='explore'))
    def test_ambiguity(self) -> None:
        """Verify RC-MATCH-05."""
        self.p.add((E.C,D.hasContractElement,E.Z)); self.p.add((E.Z,D.hasContentType,E.Special)); self.assertIn('AMBIGUOUS',self.codes()); self.assertNotIn('ADDITIONAL-OUTPUT',self.codes())
    def test_nested(self) -> None:
        """Verify RC-STRUCT-01."""
        self.k.remove((E.R,D.hasContractElement,E.B)); self.k.add((E.A,D.hasSubContractElement,E.B)); self.assertIn('STRUCTURE-DIFFERENCE',self.codes()); self.p.remove((E.C,D.hasContractElement,E.Y)); self.p.add((E.X,D.hasSubContractElement,E.Y)); self.assertEqual(len(self.run_compare()['comparisons'][0]['matches']),2)
    def test_shared_identity(self) -> None:
        """Verify RC-IDENT-01."""
        self.k.add((E.Parent,D.hasReferenceInputContract,E.RI)); self.k.add((E.RI,D.hasContractElement,E.A)); self.p.add((E.F,D.hasInputContract,E.CI)); self.p.add((E.CI,D.hasContractElement,E.Z)); self.p.add((E.Z,D.hasContentType,E.Special)); self.assertIn('SHARED-IDENTITY-NOT-PRESERVED',self.codes()); self.assertNotIn('AMBIGUOUS',self.codes()); self.p.remove((E.CI,D.hasContractElement,E.Z)); self.p.add((E.CI,D.hasContractElement,E.X)); self.assertNotIn('AMBIGUOUS',self.codes())
    def test_most_specific(self) -> None:
        """Verify RC-SEL-01, RC-SEL-03, RC-SEL-06."""
        self.k.add((E.Child,D.hasReferenceOutputContract,E.R2)); self.assertEqual(self.run_compare()['comparisons'][0]['reference'],str(E.R2)); self.assertEqual(self.run_compare(reference=E.R)['comparisons'][0]['reference'],str(E.R))
    def test_no_contract(self) -> None:
        """Verify RC-ELIG-01."""
        self.p.remove((E.F,D.hasOutputContract,None)); self.assertIn('REFERENCE-AVAILABLE',self.codes())
    def test_bounded_and_cycle(self) -> None:
        """Verify RC-LIMIT-01, RC-LIMIT-02."""
        self.assertIn('MATCH-LIMIT',self.codes(limit=2)); self.p.add((E.X,D.hasSubContractElement,E.X)); self.assertIn('INVALID-STRUCTURE',self.codes())

    def test_interactive_diagnostics_are_conditional(self) -> None:
        """Verify RC-SEL-07."""
        self.p.remove((E.C,D.hasContractElement,E.Y))
        self.p.add((E.C,D.hasContractElement,E.Z)); self.p.add((E.Z,D.hasContentType,E.Unrelated))
        self.p.set((E.X,D.minOccurs,Literal(0)))
        r=self.run_compare(mode='explore'); codes={d['code'] for d in r['diagnostics']}
        self.assertEqual(codes,{'DDTA-RC-MISSING','DDTA-RC-ADDITIONAL-OUTPUT','DDTA-RC-CARDINALITY'})
        for d in r['diagnostics']:
            self.assertTrue(d['conditionalOnReference']); self.assertFalse(d['adoptionAsserted'])
            self.assertEqual(d['reference'],str(E.R)); self.assertEqual(d['direction'],'output'); self.assertEqual(d['functionType'],str(E.Parent))
            self.assertEqual(d['severity'],'warning'); self.assertIsNone(d['location'])
    def test_no_semantic_overlap_distinct_from_untyped(self) -> None:
        """Verify RC-ELIG-03."""
        for e in [E.X,E.Y]: self.p.set((e,D.hasContentType,E.Unrelated))
        for mode in ['explore','explicit']:
            r=self.run_compare(mode=mode); self.assertEqual(r['comparisons'][0]['status'],'no-evidence'); self.assertEqual(self.codes(mode=mode),['NO-SEMANTIC-OVERLAP']); self.assertEqual(r['diagnostics'][0]['severity'],'warning')
        for e in [E.X,E.Y]: self.p.remove((e,D.hasContentType,None))
        self.assertEqual(self.codes(),['CONTENT-TYPES-UNDOCUMENTED'])
    def test_reference_specific_coverage(self) -> None:
        """Verify RC-SEL-05, RC-COV-01."""
        self.k.remove((E.R,D.hasContractElement,E.B)); self.k.add((E.OtherFunction,D.hasReferenceOutputContract,E.R2)); self.k.add((E.R2,D.hasContractElement,E.B)); self.p.add((E.F,D.hasFunctionType,E.OtherFunction))
        self.p.add((E.C,D.hasContractElement,E.Z)); self.p.add((E.Z,D.hasContentType,E.Unrelated))
        r=self.run_compare(mode='explore'); ds=[d for d in r['diagnostics'] if d['code']=='DDTA-RC-ADDITIONAL-OUTPUT']
        self.assertEqual(len(ds),4)
        for d in ds:
            self.assertEqual(d['evidence']['coverageStatus'],'not-matched-in-selected-references' if d['subject']==str(E.Z) else 'covered-elsewhere')
        self.assertEqual(len(r['comparisons']),2)
    def test_unknown_other_reference_coverage(self) -> None:
        """Verify RC-COV-01."""
        self.k.add((E.OtherFunction,D.hasReferenceOutputContract,E.R2)); self.k.add((E.R2,D.hasContractElement,E.Z)); self.k.add((E.Z,D.hasContentType,E.Unrelated)); self.p.add((E.F,D.hasFunctionType,E.OtherFunction))
        self.p.add((E.C,D.hasContractElement,E.W)); self.p.add((E.W,D.hasContentType,E.Different))
        ds=[d for d in self.run_compare()['diagnostics'] if d['code']=='DDTA-RC-ADDITIONAL-OUTPUT']
        self.assertEqual(ds[0]['evidence']['coverageStatus'],'undetermined')
    def test_structure_paths(self) -> None:
        """Verify RC-STRUCT-02."""
        self.k.remove((E.R,D.hasContractElement,E.B)); self.k.add((E.A,D.hasSubContractElement,E.B))
        ds=self.run_compare(mode='explore')['diagnostics']; structural=next(d for d in ds if d['code']=='DDTA-RC-STRUCTURE-DIFFERENCE')
        self.assertEqual(structural['evidence']['referencePath'],[str(E.A),str(E.B)])
        self.assertEqual(structural['evidence']['concretePaths'],[[str(E.Y)]])
        extra=next(d for d in ds if d['code']=='DDTA-RC-ADDITIONAL-OUTPUT'); self.assertEqual(extra['evidence']['relatedStructuralReferencePaths'],[[str(E.A),str(E.B)]])
        self.assertNotIn('MISSING',self.codes())
    def test_identity_conflict_paths(self) -> None:
        """Verify RC-IDENT-02."""
        self.k.add((E.Parent,D.hasReferenceInputContract,E.RI)); self.k.add((E.RI,D.hasContractElement,E.A)); self.p.add((E.F,D.hasInputContract,E.CI)); self.p.add((E.CI,D.hasContractElement,E.Z)); self.p.add((E.Z,D.hasContentType,E.Special))
        ds=[d for d in self.run_compare(mode='explore')['diagnostics'] if d['code']=='DDTA-RC-SHARED-IDENTITY-NOT-PRESERVED']
        self.assertEqual(len(ds),2)
        for d in ds: self.assertEqual({tuple(o['concretePath']) for o in d['evidence']['occurrences']},{(str(E.X),),(str(E.Z),)})
        self.p.add((E.CI,D.hasContractElement,E.X))
        self.assertNotIn('SHARED-IDENTITY-NOT-PRESERVED',self.codes())

class GeneratedVocabularyTests(unittest.TestCase):
    def test_real_yaml_references(self) -> None:
        """Verify RC-ELIG-03."""
        from pathlib import Path
        from ddta_ontology.workflow import validate_sources,generate_turtle
        from ddta_ontology.config import load_config_file
        tool=Path(__file__).resolve().parents[1]; root=tool.parents[1]
        core=root/'ontologies/core/DDTA_CORE.md'; crypto=root/'ontologies/cryptography/DDTA_CRYPTOGRAPHY.md'; ref=crypto.with_name('DDTA_CRYPTOGRAPHY_CONTRACTS.md')
        k=Graph()
        for ttl in generate_turtle(validate_sources([core,crypto,ref],load_config_file(tool/'ontology-tool.yaml'))).turtle.values(): k.parse(data=ttl,format='turtle')
        C=Namespace('https://w3id.org/ddta/cryptography#'); p=Graph()
        for t in [(E.F,D.hasFunctionType,C.SymmetricEncryption),(E.F,D.hasOutputContract,E.Out),(E.Out,D.hasContractElement,E.Result),(E.Result,D.hasContentType,C.Ciphertext),(E.Result,D.minOccurs,Literal(1)),(E.Result,D.maxOccurs,Literal(1))]: p.add(t)
        r=compare(p,k,E.F,mode='explicit'); output=[x for x in r['comparisons'] if x['direction']=='output']; self.assertEqual(len(output),1); self.assertEqual(output[0]['reference'],str(C.SymmetricEncryptionReferenceOutput)); self.assertEqual(len(output[0]['matches']),1); self.assertEqual([x['code'] for x in r['diagnostics']],['DDTA-RC-REFERENCE-AVAILABLE'])
        p.set((E.Result,D.hasContentType,C.Plaintext))
        for mode in ('explore','explicit'):
            wrong=compare(p,k,E.F,mode=mode)
            self.assertEqual([(x['code'],x['severity']) for x in wrong['diagnostics'] if x.get('direction')=='output'],[('DDTA-RC-NO-SEMANTIC-OVERLAP','warning')])
        p.set((E.Result,D.hasContentType,C.Ciphertext))
        self.assertFalse([x for x in compare(p,k,E.F)['diagnostics'] if x.get('direction')=='output'])

    def test_new_domain_from_markdown(self) -> None:
        """Verify RC-API-07."""
        import hashlib
        from pathlib import Path
        from ddta_ontology.workflow import validate_sources,generate_turtle
        from ddta_ontology.config import load_config_file
        tool=Path(__file__).resolve().parents[1]; root=tool.parents[1]
        sources=sorted((tool/'ddta_ontology').rglob('*.py'))+sorted((tool.parent/'diagnostic-tool/ddta_diagnostics').rglob('*.py'))
        def hashes(): return [hashlib.sha256(path.read_bytes()).hexdigest() for path in sources]
        before=hashes()
        core=root/'ontologies/core/DDTA_CORE.md'; fixture=tool/'tests/fixtures/REFERENCE_MEASUREMENT.md'
        cfg=load_config_file(tool/'ontology-tool.yaml')
        base=generate_turtle(validate_sources([core],cfg)).turtle
        added=generate_turtle(validate_sources([core,fixture],cfg)).turtle
        from rdflib.compare import isomorphic
        self.assertTrue(isomorphic(Graph().parse(data=base['core'],format='turtle'),Graph().parse(data=added['core'],format='turtle')))
        m=Namespace('https://example.org/ddta/measurement#'); p=Graph()
        for triple in [(E.F,D.hasFunctionType,m.TemperatureMeasurement),(E.F,D.hasOutputContract,E.Out),(E.Out,D.hasContractElement,E.Reading),(E.Reading,D.hasContentType,m.PressureReading),(E.Reading,D.minOccurs,Literal(1)),(E.Reading,D.maxOccurs,Literal(1))]: p.add(triple)
        k=Graph().parse(data=base['core'],format='turtle')
        self.assertEqual(compare(p,k,E.F)['comparisons'],[])
        k.parse(data=added['measurement'],format='turtle')
        bad=compare(p,k,E.F); self.assertEqual([(d['code'],d['severity']) for d in bad['diagnostics']],[('DDTA-RC-NO-SEMANTIC-OVERLAP','warning')])
        p.set((E.Reading,D.hasContentType,m.CalibratedTemperatureReading))
        good=compare(p,k,E.F); self.assertEqual(good['diagnostics'],[]); self.assertEqual(len(good['comparisons'][0]['matches']),1)
        self.assertEqual(before,hashes())

if __name__=='__main__': unittest.main()
