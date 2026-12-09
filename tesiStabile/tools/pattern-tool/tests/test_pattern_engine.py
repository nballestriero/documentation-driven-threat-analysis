import copy, hashlib, json, subprocess, sys, tempfile, unittest
from pathlib import Path
from rdflib import Graph, URIRef, Literal, RDF, OWL
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tools/pattern-tool'))
import pattern_engine as e
D=URIRef('https://w3id.org/ddta/core#Function')
P='https://example.org/ddta/pattern/comm01#'
X='https://example.org/ddta/transmission#'
C='https://w3id.org/ddta/cryptography#'

class Tests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
    cls.tmp=tempfile.TemporaryDirectory(); cls.out=Path(cls.tmp.name)
    subprocess.run([sys.executable,str(ROOT/'tools/ontology-tool/ontology_from_md.py'),'--source',str(ROOT/'ontologies/core/DDTA_CORE.md'),'--source',str(ROOT/'ontologies/cryptography/DDTA_CRYPTOGRAPHY.md'),'--source',str(ROOT/'ontologies/cryptography/DDTA_CRYPTOGRAPHY_CONTRACTS.md'),'--generate','--output-dir',str(cls.out)],check=True,capture_output=True)
    cls.k=e.read_graph([cls.out/'core.ttl',cls.out/'cryptography.ttl']); cls.reg=e.discover([ROOT/'ontologies/patterns',ROOT/'ontologies/cryptography']); cls.core=e.resolve(cls.reg,'PAT-COMM-01',True); cls.crypto=e.resolve(cls.reg,'PAT-CRYPTO-TRANSMISSION-01',True)
 @classmethod
 def tearDownClass(cls): cls.tmp.cleanup()
 def project(self,name): return e.read_graph([ROOT/'examples/patterns/transmission'/name])
 def runp(self,p,g,profile='none'): return e.run_pattern(p,g,self.k,['core','cryptography'],profile)
 def test_counts(self):
    self.assertEqual(len(self.core['graph']),40); self.assertEqual(len(self.crypto['graph']),45); self.assertTrue(set(self.core['graph'])<=set(self.crypto['graph']))
 def test_cases(self):
    for name,expected in [('01_GENERIC.ttl',(1,0,1,0)),('02_PLAINTEXT.ttl',(1,0,1,0)),('03_ENCRYPTED.ttl',(1,1,1,1)),('04_INFERRED.ttl',(1,0,1,1)),('05_BROKEN.ttl',(0,0,0,0)),('06_MIXED.ttl',(1,1,1,1))]:
        with self.subTest(name=name):
            g=self.project(name); vals=[]
            for profile in ['none','rdfs-chain']:
                a=self.runp(self.core,g,profile); b=self.runp(self.crypto,g,profile); vals.extend([a['matchCount'],b['matchCount']]); self.assertTrue(all(any(all(m['bindings'].get(k)==v for k,v in x['bindings'].items()) for x in a['matches']) for m in b['matches']))
            self.assertEqual(tuple(vals),expected)
 def test_evidence(self):
    g=self.project('04_INFERRED.ttl'); report=self.runp(self.crypto,g,'rdfs-chain'); m=report['matches'][0]; self.assertEqual(len(m['evidence']),45); self.assertEqual(m['bindings'][P+'FunA']['value'],X+'PrepareMessage'); self.assertEqual([(x['predicate'],x['object']['value']) for x in m['evidence'] if x['origin']=='inferred'],[('https://w3id.org/ddta/core#hasFunctionType',C+'Encryption')]); self.assertEqual(len(g),45)
 def test_determinism(self):
    g=self.project('03_ENCRYPTED.ttl'); other=Graph(); [other.add(t) for t in reversed(e.triples(g))]; self.assertEqual(self.runp(self.crypto,g),self.runp(self.crypto,other)); self.assertEqual(e.compile_query(self.crypto),e.compile_query(e.resolve(self.reg,'PAT-CRYPTO-TRANSMISSION-01',True)))
 def test_proposed_opt_in(self):
    with self.assertRaises(e.ConfigError): e.resolve(self.reg,'PAT-COMM-01')
 def test_missing_module(self):
    with self.assertRaises(e.ConfigError): e.run_pattern(self.crypto,self.project('03_ENCRYPTED.ttl'),self.k,['core'])
 def test_cycle(self):
    reg=copy.deepcopy(self.reg); reg['PAT-COMM-01'][0]['extends']='PAT-CRYPTO-TRANSMISSION-01'
    with self.assertRaises(e.ConfigError): e.resolve(reg,'PAT-COMM-01',True)
 def test_missing_parent(self):
    reg=copy.deepcopy(self.reg); reg['PAT-COMM-01'][0]['extends']='NOT-FOUND'
    with self.assertRaises(e.ConfigError): e.resolve(reg,'PAT-COMM-01',True)
 def test_invalid_distinct(self):
    reg=copy.deepcopy(self.reg); reg['PAT-COMM-01'][0]['distinct']=[[P+'FunA',P+'missing']]
    with self.assertRaises(e.ConfigError): e.resolve(reg,'PAT-COMM-01',True)
 def test_duplicate_catalog(self):
    f=self.out/'duplicate.md'; original=ROOT/'ontologies/patterns/DDTA_COMMUNICATION_PATTERNS.md'; text=original.read_text().replace('definitions/PAT_COMM_01.ttl','duplicate.ttl'); (self.out/'duplicate.ttl').write_text(self.reg['PAT-COMM-01'][1].read_text()); f.write_text(text+'\n'+text)
    with self.assertRaises(e.ConfigError): e.discover([f])
 def test_unknown_new_pattern_without_code_change(self):
    source=ROOT/'tools/pattern-tool/pattern_engine.py'; before=hashlib.sha256(source.read_bytes()).hexdigest()
    f=self.out/'new.md'; (self.out/'new.ttl').write_text('@prefix d: <https://w3id.org/ddta/core#> .\n<urn:role:one> a d:Function .\n')
    f.write_text('''```yaml ddta-pattern
record: pattern
id: ANY-NEW-001
iri: urn:pattern:new
module: core
category: new
status: proposed
requires: [core]
definition: {format: turtle, file: new.ttl}
variables: {namespace: 'urn:role:'}
inference: none
```
'''); reg=e.discover([f]); p=e.resolve(reg,'ANY-NEW-001',True); report=self.runp(p,self.project('03_ENCRYPTED.ttl')); self.assertEqual(report['matchCount'],2); self.assertEqual(before,hashlib.sha256(source.read_bytes()).hexdigest())
 def test_query_matches_standard_sparql(self):
    g=Graph(); pred=URIRef('urn:p'); a,b=URIRef('urn:a'),URIRef('urn:b'); g.add((a,pred,a));g.add((a,pred,b));g.add((b,pred,b));
    for q in ['SELECT DISTINCT ?a WHERE {?a <urn:p> ?a} ORDER BY ?a','SELECT ?a ?b WHERE {?a <urn:p> ?b FILTER(!sameTerm(?a,?b))} ORDER BY ?a ?b']:
        self.assertEqual(e.selective_query(g,q),list(g.query(q)))
 def test_no_vocabulary_matches(self):
    g=self.project('03_ENCRYPTED.ttl'); p=self.crypto; g.add((URIRef(P+'FunA'),RDF.type,D))
    with self.assertRaises(e.ConfigError): self.runp(p,g)
 def test_unknown_predicate(self):
    p=copy.copy(self.core); g=Graph();g+=p['graph'];g.add((URIRef(P+'FunA'),URIRef('urn:unknown:property'),URIRef(P+'FunB')));p['graph']=g
    with self.assertRaises(e.ConfigError): self.runp(p,self.project('01_GENERIC.ttl'))
 def test_same_role_distinct(self):
    g=self.project('01_GENERIC.ttl'); a,b=URIRef(X+'PrepareMessage'),URIRef(X+'RecoverMessage'); h=Graph()
    for t in g: h.add(tuple(a if v==b else v for v in t))
    self.assertEqual(self.runp(self.core,h)['matchCount'],0)
 def test_namespace_collision(self):
    reg=copy.deepcopy(self.reg); reg['PAT-CRYPTO-TRANSMISSION-01'][0]['variables']={'namespace':P+'nested:'}
    with self.assertRaises(e.ConfigError): e.resolve(reg,'PAT-CRYPTO-TRANSMISSION-01',True)
 def test_blank_node_pattern(self):
    reg=copy.deepcopy(self.reg); f=self.out/'blank.ttl'; f.write_text('<urn:role:one> <urn:p> [] .'); reg['PAT-COMM-01']=(reg['PAT-COMM-01'][0],f)
    with self.assertRaises(e.ConfigError): e.resolve(reg,'PAT-COMM-01',True)
if __name__=='__main__': unittest.main()
