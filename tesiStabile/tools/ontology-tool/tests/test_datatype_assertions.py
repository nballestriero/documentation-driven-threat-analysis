"""Literal assertions: generic validation and deterministic RDF export."""
import tempfile
import unittest
from pathlib import Path
from rdflib import Graph, Namespace, Literal, XSD
from ddta_ontology.workflow import validate_sources, generate_turtle
from ddta_ontology.errors import OntologySourceError

N = Namespace('https://example.org/ddta/network#')
SAMPLE = Path(__file__).parent / 'fixtures/NETWORK_SAMPLE.md'

class DatatypeAssertionTests(unittest.TestCase):
    def source(self, datatype='xsd:nonNegativeInteger', value='1', prop='network:metric', range_='xsd:nonNegativeInteger', domain='network:Router', extra=''):
        base = SAMPLE.read_text(encoding='utf-8')
        start = base.index('```yaml ddta-ontology\nrecord: object-properties')
        dp = base[start:].replace('object-properties','datatype-properties').replace('network:connectsTo','network:metric').replace('range: network:Router',f'range: {range_}').replace('domain: network:Router', f'domain: {domain}')
        return base+'\n'+dp+f'''
```yaml ddta-ontology
record: named-individuals
module: network
status: approved
class: network:Router
individuals:
  - iri: network:R1
    label: {{en: Router one, it: Router uno}}
    datatypeAssertions:
      - property: {prop}
{f"        datatype: {datatype}" if datatype else ""}
        value: {value}
{extra}
```
'''
    def export(self, text):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'source.md'; p.write_text(text, encoding='utf-8')
            v=validate_sources([p]); ttl=generate_turtle(v).turtle['network']
            self.assertEqual(ttl,generate_turtle(validate_sources([p])).turtle['network'])
            return Graph().parse(data=ttl,format='turtle')
    def test_literal_types(self):
        for dt, lexical, val in [('nonNegativeInteger','0',0),('positiveInteger','2',2),('integer','-3',-3),('boolean','true',True),('string','"01"','01'),('string','""','')]:
            with self.subTest(dt=dt):
                g=self.export(self.source('xsd:'+dt,lexical,range_='xsd:'+dt))
                self.assertIn((N.R1,N.metric,Literal(val,datatype=XSD[dt])),g)
    def test_invalid_values(self):
        for dt,val in [('nonNegativeInteger','-1'),('positiveInteger','0'),('integer','true'),('integer','1.5'),('integer','null'),('boolean','maybe'),('unsignedByte','256'),('date','"2025-02-30"')]:
            with self.subTest(dt=dt,val=val),self.assertRaises(OntologySourceError):
                self.export(self.source('xsd:'+dt,val,range_='xsd:'+dt))
    def test_range_inference(self):
        g=self.export(self.source(datatype=None))
        self.assertIn((N.R1,N.metric,Literal(1,datatype=XSD.nonNegativeInteger)),g)
    def test_more_standard_datatypes(self):
        for dt, lexical in [('decimal','"12.345"'),('date','"2026-12-06"'),('dateTime','"2026-12-06T15:00:00Z"'),('unsignedByte','255'),('duration','"P1D"')]:
            with self.subTest(dt=dt):
                g=self.export(self.source(None,lexical,range_='xsd:'+dt))
                self.assertIn((N.R1,N.metric,Literal(lexical.strip('"'),datatype=XSD[dt])),g)
    def test_unknown_datatype(self):
        with self.assertRaisesRegex(OntologySourceError,'unknown or unsupported datatype'):
            self.export(self.source(None,'"abc"',range_='xsd:notARealDatatype'))
    def test_unverifiable_datatype(self):
        with self.assertRaisesRegex(OntologySourceError,'not verifiable'):
            self.export(self.source(None,'"abc"',range_='xsd:QName'))
    def test_ambiguous_range(self):
        with self.assertRaisesRegex(OntologySourceError,'ambiguous literal range'):
            self.export(self.source(None,'1',range_='rdfs:Literal'))
        g=self.export(self.source('xsd:integer','1',range_='rdfs:Literal'))
        self.assertIn((N.R1,N.metric,Literal(1,datatype=XSD.integer)),g)
    def test_cross_module_range(self):
        network = self.source().split('```yaml ddta-ontology\nrecord: named-individuals')[0]
        extension = """
```yaml ddta-namespace
module: extension
prefix: ext
namespace: https://example.org/ddta/extension#
```
```yaml ddta-ontology
record: named-individuals
module: extension
status: approved
class: network:Router
individuals:
  - iri: ext:R2
    label: {en: Router two, it: Router due}
    datatypeAssertions:
      - property: network:metric
        value: 7
```
"""
        with tempfile.TemporaryDirectory() as tmp:
            a,b=Path(tmp)/'network.md',Path(tmp)/'extension.md'
            a.write_text(network,encoding='utf-8'); b.write_text(extension,encoding='utf-8')
            v=validate_sources([a,b]); output=generate_turtle(v).turtle
            self.assertEqual(output,generate_turtle(validate_sources([b,a])).turtle)
            g=Graph().parse(data=output['extension'],format='turtle')
            ext=Namespace('https://example.org/ddta/extension#')
            self.assertIn((ext.R2,N.metric,Literal(7,datatype=XSD.nonNegativeInteger)),g)
    def test_duplicate_after_normalization(self):
        with self.assertRaisesRegex(OntologySourceError,'duplicate datatype assertion'):
            self.export(self.source(None, '1', extra='      - {property: network:metric, datatype: xsd:nonNegativeInteger, value: "01"}'))
    def test_non_scalar(self):
        for value in ('[1, 2]', '{x: 1}', 'null', '2026-12-06'):
            with self.subTest(value=value),self.assertRaisesRegex(OntologySourceError,'expected scalar'):
                self.export(self.source(None,value))
    def test_core_cardinalities(self):
        from ddta_ontology.config import load_config_file
        root = Path(__file__).resolve().parents[1]
        guide = root.parents[1] / 'ontologies/core/DDTA_CORE.md'
        cfg = load_config_file(root / 'ontology-tool.yaml')
        ext = """
```yaml ddta-namespace
module: extension
prefix: ext
namespace: https://example.org/ddta/extension#
```
```yaml ddta-ontology
record: named-individuals
module: extension
status: approved
class: ddta:ContractElement
individuals:
  - iri: ext:Element
    label: {en: Element, it: Elemento}
    datatypeAssertions:
      - property: ddta:minOccurs
        value: 0
      - property: ddta:maxOccurs
        value: 1
```
"""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'extension.md'
            path.write_text(ext, encoding='utf-8')
            v=validate_sources([guide,path],cfg)
            ttl=generate_turtle(v).turtle
            graph=Graph().parse(data=ttl['extension'],format='turtle')
            dd=Namespace('https://w3id.org/ddta/core#')
            subject=Namespace('https://example.org/ddta/extension#').Element
            for prop, value in ((dd.minOccurs,0),(dd.maxOccurs,1)):
                self.assertIn((subject,prop,Literal(value,datatype=XSD.nonNegativeInteger)),graph)
    def test_wrong_property_and_range(self):
        for kwargs in [{'prop':'network:connectsTo'},{'prop':'network:Unknown'},{'datatype':'xsd:integer'}]:
            with self.subTest(kwargs=kwargs),self.assertRaises(OntologySourceError):
                self.export(self.source(**kwargs))
    def test_duplicate(self):
        with self.assertRaisesRegex(OntologySourceError,'duplicate datatype assertion'):
            self.export(self.source(extra='      - {property: network:metric, datatype: xsd:nonNegativeInteger, value: 1}'))
    def test_wrong_domain(self):
        text=self.source(domain='network:Other')+'''
```yaml ddta-ontology
record: class
module: network
iri: network:Other
status: approved
label: {en: Other, it: Altro}
definition: {en: Another class, it: Altra classe}
```
'''
        with self.assertRaisesRegex(OntologySourceError,'domain mismatch'):
            self.export(text)
    def test_object_and_datatype_together(self):
        text=self.source().replace('    datatypeAssertions:', '    objectAssertions:\n      - {property: network:connectsTo, target: network:R1}\n    datatypeAssertions:')
        g=self.export(text)
        self.assertIn((N.R1,N.connectsTo,N.R1),g)
        self.assertIn((N.R1,N.metric,Literal(1,datatype=XSD.nonNegativeInteger)),g)
