import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from rdflib import Graph, Namespace, RDF
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ddta_shacl import Source, extract, inspect
from ddta_shacl.runtime import execute_native, native_results
from rdflib.compare import isomorphic

DD = Namespace("https://w3id.org/ddta/core#")
SH = Namespace("http://www.w3.org/ns/shacl#")
GUIDE = Path(__file__).resolve().parents[3] / "ontologies/core/DDTA_CORE.md"

class NativeShaclTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.blocks = extract([Source("core", GUIDE)])
        cls.inspection = inspect(cls.blocks, meta=bool(importlib.util.find_spec("pyshacl")))
        if cls.inspection.issues:
            raise AssertionError(cls.inspection.issues)
        cls.shapes = cls.inspection.graph

    def test_export(self):
        again = extract([Source("core", GUIDE)])
        self.assertEqual(self.blocks, again)
        self.assertTrue(isomorphic(self.shapes, inspect(again, meta=False).graph))
        self.assertEqual(len(set(self.shapes.subjects(RDF.type, SH.NodeShape))), 13)
        self.assertEqual(len(set(self.shapes.subjects(RDF.type, SH.PropertyShape))), 20)
        self.assertFalse(list(self.shapes.triples((None, SH.property, None))))
        self.assertNotIn("DDTA-STUDY-EXAMPLE", "\n".join(block.content for block in self.blocks))

    def test_cycle_queries(self):
        for name, prop in [("StoreContainmentShape", "stores"), ("BoundaryContainmentShape", "encloses")]:
            query = str(self.shapes.value(self.shapes.value(DD[name], SH.sparql), SH.select))
            a,b,c = DD.A,DD.B,DD.C
            for edges, expected in [([],False), ([(a,b),(b,c)],False), ([(a,a)],True), ([(a,b),(b,a)],True), ([(a,b),(b,c),(c,a)],True), ([(a,c),(b,c)],False)]:
                graph = Graph()
                for src,dst in edges: graph.add((src,DD[prop],dst))
                self.assertEqual(bool(list(graph.query(query,initBindings={"this":a}))),expected)

    @unittest.skipUnless(importlib.util.find_spec("pyshacl"), "pySHACL required for engine tests")
    def test_engine(self):
        prefix = "@prefix d: <https://w3id.org/ddta/core#> .\n"
        cases = [("d:A a d:Contract .", True, "CON-01"), ("d:A a d:Contract ; d:hasContractElement d:B .", True, None), ("d:A d:stores d:B . d:B d:stores d:A .", False,"STO-01"), ("d:A d:encloses d:A .", False,"BND-01"), ("d:A d:hasStep d:S . d:B d:hasStep d:S .",False,"STP-01"), ("d:A d:hasStep d:S . d:B d:hasStep d:T . d:S d:hasNextStep d:T .",False,"STP-02"), ("d:S d:usesChannel d:C .",False,"CMF-01"), ("d:F a d:Function ; d:hasInputContract d:C .",False,"FUN-06"), ("d:A d:hasStep d:S,d:T . d:S d:hasNextStep d:T . d:T d:hasNextStep d:S .",True,None)]
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"data.ttl"
            for triples, expected, code in cases:
                with self.subTest(code=code, triples=triples):
                    path.write_text(prefix+triples,encoding="utf8")
                    _,report=execute_native(Graph().parse(path, format="turtle"), Graph(), self.shapes)
                    ok=not any(report.value(node, SH.resultSeverity) == SH.Violation for node in native_results(report))
                    self.assertEqual(ok,expected)
                    messages=[str(m) for m in report.objects(None,SH.resultMessage)]
                    if code: self.assertTrue(any(code in m for m in messages), messages)
                    else: self.assertEqual(messages,[])

    def test_cmf_shape_structure(self):
        shape = DD.ExplicitCommunicationFunctionShape
        self.assertEqual(self.shapes.value(shape, SH["class"]), DD.CommunicationFunction)
        self.assertEqual(set(self.shapes.objects(shape, SH.targetSubjectsOf)),
                         {DD.usesChannel, DD.usesChannelForInput, DD.usesChannelForOutput})
        self.assertEqual(self.shapes.value(shape, SH.severity), SH.Violation)

    @unittest.skipUnless(importlib.util.find_spec("pyshacl"), "pySHACL required for engine tests")
    def test_cmf_specialization_and_optional_contracts(self):
        prefix = ("@prefix d: <https://w3id.org/ddta/core#> .\n"
                  "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .\n")
        hierarchy = "d:CommunicationFunction rdfs:subClassOf d:Function . d:NetworkSend rdfs:subClassOf d:CommunicationFunction .\n"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"data.ttl"
            for prop in ("usesChannel", "usesChannelForInput", "usesChannelForOutput"):
                for cls, expected in (("Function", False), ("CommunicationFunction", True), ("NetworkSend", True)):
                    with self.subTest(prop=prop, cls=cls):
                        path.write_text(prefix+hierarchy+f"d:F a d:{cls} ; d:{prop} d:C .", encoding="utf8")
                        _, report = execute_native(Graph().parse(path, format="turtle"), Graph(), self.shapes)
                        ok = not any(report.value(node, SH.resultSeverity) == SH.Violation for node in native_results(report))
                        self.assertEqual(ok, expected)
                        messages = [str(m) for m in report.objects(None, SH.resultMessage)]
                        self.assertEqual(any("CMF-01" in m for m in messages), not expected)
            path.write_text(prefix+hierarchy+"d:F a d:CommunicationFunction .", encoding="utf8")
            _, report = execute_native(Graph().parse(path, format="turtle"), Graph(), self.shapes)
            ok = not any(report.value(node, SH.resultSeverity) == SH.Violation for node in native_results(report))
            self.assertTrue(ok)
            self.assertFalse(list(report.subjects(RDF.type, SH.ValidationResult)))

if __name__ == "__main__": unittest.main()
