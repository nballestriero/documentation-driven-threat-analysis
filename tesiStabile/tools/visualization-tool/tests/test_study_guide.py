"""Study-guide regression cases; the actual DDTA renderer is reused."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest
import importlib.util
import re
from rdflib import Graph, Namespace, RDF

ROOT=Path(__file__).resolve().parents[1]
REPO=ROOT.parents[1]
sys.path.insert(0,str(ROOT/'src'))
from ddta_viz.catalog import Catalog, RuleError
from ddta_viz.extract_guides import extract_guides
from ddta_viz.compile_rules import compile_rules
from ddta_viz.project_view import project
from ddta_viz.render_mermaid import render
from ddta_viz.common import load_graph
D=Namespace('https://w3id.org/ddta/core#')
E=Namespace('https://example.org/study-regression#')

class StudyGuideTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=TemporaryDirectory();p=Path(cls.tmp.name)
        extract_guides([REPO/'ontologies/core/DDTA_CORE_VISUALIZATION.md'],p/'e.yaml')
        compile_rules([p/'e.yaml'],p/'c.yaml');cls.catalog=Catalog([p/'c.yaml'])
        spec=importlib.util.spec_from_file_location('regenerate_study',ROOT/'scripts/regenerate_core_guide_from_embedded_ttl.py')
        cls.regenerate=importlib.util.module_from_spec(spec);spec.loader.exec_module(cls.regenerate)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def graph(self,types,edges):
        g=Graph();g.bind('ddta',D);g.bind('ex',E)
        for n,t in types:g.add((E[n],RDF.type,D[t]))
        for s,p,o in edges:g.add((E[s],D[p],E[o]))
        return g
    def test_multiple_realizations_preserve_all_edges_and_unique_identity(self):
        g=self.graph([('P','Process'),('Q','Process'),('F','Function'),('G','Function')],
                     [('P','realizesFunction','F'),('Q','realizesFunction','F'),('Q','realizesFunction','G')])
        before=set(g);ir=project(g,self.catalog,strict=True);m=render(ir,self.catalog)
        self.assertEqual(set(g),before);self.assertEqual(len(ir['edges']),3)
        self.assertEqual(ir['realizationPlacements'],[])
        self.assertEqual(ir['statistics']['visualOccurrences'],4)
        self.assertEqual(m.count('(["realizesFunction"])'),3)
        self.assertEqual(m,render(project(g,self.catalog,strict=True),self.catalog))
    def test_independent_one_to_one_realizations_do_not_crash(self):
        g=self.graph([('P','Process'),('Q','Process'),('F','Function'),('G','Function')],
                     [('P','realizesFunction','F'),('Q','realizesFunction','G')])
        ir=project(g,self.catalog,strict=True)
        self.assertEqual(len(ir['realizationPlacements']),2)
        self.assertIn('realizesFunction',render(ir,self.catalog))
    def test_shared_content_one_rdf_identity_two_occurrences(self):
        g=self.graph([('A','Store'),('B','Store'),('C','StoredContent')],[('A','stores','C'),('B','stores','C')])
        before=set(g);ir=project(g,self.catalog,strict=True)
        self.assertEqual(set(g),before);self.assertEqual(len(ir['occurrences'][str(E.C)]),2)
        self.assertEqual(ir['statistics']['rdfIndividuals'],3)
        self.assertIn('SHARED_RDF_INDIVIDUAL',[x['code'] for x in ir['diagnostics']])
        self.assertEqual(render(ir,self.catalog),render(project(g,self.catalog,strict=True),self.catalog))
    def test_nested_boundary_and_overlap(self):
        g=self.graph([('A','Boundary'),('B','Boundary'),('C','Boundary'),('R','Resource')],
                     [('A','encloses','B'),('A','encloses','R'),('C','encloses','R')])
        ir=project(g,self.catalog,strict=True)
        self.assertEqual(len(ir['occurrences'][str(E.R)]),2)
        a=next(x for x in ir['roots'] if x['iri']==str(E.A))
        self.assertIn(str(E.B),[x['iri'] for x in a['children']]);self.assertIn('subgraph',render(ir,self.catalog))
    def test_containment_cycles_rejected(self):
        for typ,pred in [('Boundary','encloses'),('Store','stores')]:
            with self.subTest(typ=typ):
                g=self.graph([('A',typ),('B',typ)],[('A',pred,'B'),('B',pred,'A')])
                with self.assertRaisesRegex(RuleError,'Ciclo'):project(g,self.catalog)
    def test_study_examples_all_have_exact_reproducible_mermaid(self):
        text=(REPO/'ontologies/core/DDTA_CORE.md').read_text(encoding='utf-8-sig')
        cases=self.regenerate.get_study_examples(text)
        # RESOURCE-GPU was replaced by the static ontological extension figure.
        expected = {
            'BOUNDARY-NESTED',
            'CHANNEL-DECOMPOSITION',
            'CHANNEL-ENDPOINTS',
            'CONTENT-COPIES',
            'CONTENT-SHARING',
            'CONTENT-TYPE',
            'CONTRACT-SHARING',
            'ELEMENT-CARDINALITY',
            'ELEMENT-PARTS',
            'ELEMENT-SHARING',
            'EXTENSION-BOUNDARY',
            'EXTENSION-ML',
            'EXTENSION-NETWORK',
            'FUNCTION-TYPE',
            'RESOURCE-TYPE',
            'INTEGRATED-01',
            'INTEGRATED-02',
            'INTEGRATED-03',
            'MICRO-CORE',
            'PROVENANCE-INVERSE',
            'SHEET-02',
            'SHEET-03',
            'SHEET-04',
            'SHEET-05',
            'SHEET-07',
            'SHEET-08',
            'SHEET-09',
            'SHEET-10',
            'SHEET-11',
            'SHEET-12',
            'SHEET-13',
            'SHEET-14',
            'SHEET-15',
            'STEP-IDENTITY',
            'STEP-LOOP',
            'STORE-ACYCLIC',
        }
        self.assertEqual({case["id"] for case in cases}, expected)
        self.assertEqual(len(cases), len(expected))
        for case in cases:
            with self.subTest(case=case['id']):
                p=Path(self.tmp.name)/'case.ttl';p.write_text(case['ttl'],encoding='utf-8')
                g=load_graph([p]);m=render(project(g,self.catalog,view=case['view'],strict=True),self.catalog)
                self.assertEqual(case['old'],m)
        anchors=re.findall(r'<a id="(ddta-core-[0-9]{2})"></a>',text)
        self.assertEqual(len(set(anchors)),21)
        for anchor in anchors:self.assertIn(f'](#{anchor})',text)
        parts = re.findall(r'<a id="(ddta-core-part-[iv]+)"></a>', text)
        self.assertEqual(parts, ["ddta-core-part-" + n for n in ("i", "ii", "iii", "iv", "v")])
        for anchor in parts:self.assertIn(f'](#{anchor})', text)
    def test_orphan_mermaid_rejected(self):
        text=(REPO/'ontologies/core/DDTA_CORE.md').read_text(encoding='utf-8-sig')
        with self.assertRaises(ValueError):self.regenerate.get_study_examples(text+'\n```mermaid\nflowchart TB\n```\n')

if __name__=='__main__':unittest.main()
