"""Check RDF evidence projection independently of the external SHACL runtime."""
from dataclasses import asdict
from pathlib import Path
import unittest

from rdflib import BNode, Graph, Literal, URIRef

from ddta_diagnostics import load_catalog, load_policy
from ddta_shacl import Source, extract, inspect
from ddta_shacl.adapter import project_findings
from ddta_shacl.projection import evidence_for
from ddta_shacl.standard_validator import SH
from ddta_shacl.runtime import native_results

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / 'examples/demo'


class ProjectionTests(unittest.TestCase):
    """Use the recorded native Windows report, not a simulated runtime."""

    def setUp(self) -> None:
        """Read the exact previously recorded SPARQL report and rule catalog."""
        self.vocab = Graph().parse(DEMO / 'vocabulary.ttl', format='turtle')
        inspection = inspect(extract([Source('demo', DEMO / 'DEMO.md')]),
                             self.vocab, meta=False)
        self.assertFalse(inspection.issues)
        self.shapes = inspection.graph
        self.metadata = {'rules': [asdict(rule) for rule in inspection.rules]}
        self.project = Graph().parse(data='<urn:demo:One> <urn:demo:amount> -1 .',
                                     format='turtle')
        self.report = Graph().parse(ROOT / 'tests/fixtures/pyshacl_031_sparql_report.ttl',
                                    format='turtle')
        catalog = load_catalog(ROOT / 'ddta_shacl/diagnostic-catalog.yaml')
        self.policy = load_policy(ROOT / 'ddta_shacl/diagnostic-policy.yaml', catalog=catalog)

    def test_recorded_report_preserved(self) -> None:
        """SH-INT-04/05: preserve native terms, messages, graph and exact evidence."""
        before = set(self.report)
        findings, errors = project_findings(self.project, self.shapes, self.report,
                                            self.metadata, self.policy, 'it')
        self.assertFalse(errors)
        self.assertEqual(len(findings), 1)
        diagnostic = findings[0]['diagnostic']
        self.assertEqual(diagnostic['ruleId'], 'urn:demo:NonNegative')
        self.assertEqual(diagnostic['messageMode'], 'recovered-from-rule')
        self.assertEqual(diagnostic['severity'], 'error')
        self.assertEqual(diagnostic['semanticEvidence'][0]['focus'], 'object')
        self.assertEqual(diagnostic['semanticEvidence'][0]['object']['value'], '-1')
        self.assertEqual(set(self.report), before)

    def test_projection_error_preserves_native(self) -> None:
        """SH-INT-05: do not guess a lost language or a fictitious source triple."""
        result = native_results(self.report)[0]
        self.report.remove((result, SH.resultMessage, None))
        self.report.add((result, SH.resultMessage, Literal('ambiguous')))
        before = set(self.report)
        findings, errors = project_findings(self.project, self.shapes, self.report,
                                            self.metadata, self.policy, 'en')
        self.assertEqual(len(errors), 1)
        self.assertEqual(findings[0]['diagnostic']['code'], 'SHACL-PROJECTION-ERROR')
        self.assertFalse(findings[0]['diagnostic']['semanticEvidence'])
        self.assertEqual(set(self.report), before)

    def test_missing_complex_and_absent_evidence(self) -> None:
        """SH-INT-04: missing expectations and paths without invented triples."""
        focus = URIRef('urn:demo:One')
        path = URIRef('urn:demo:missing')
        shape = URIRef('urn:demo:Rule')
        result = evidence_for(self.project, self.shapes, shape, focus, path, None,
                              SH.MinCountConstraintComponent)
        self.assertEqual(result[0]['kind'], 'missing')
        self.assertNotIn('object', result[0])
        complex_path = evidence_for(self.project, self.shapes, shape, focus,
                                    BNode('path'), None, SH.MaxCountConstraintComponent)
        self.assertEqual(complex_path[0]['kind'], 'resource')
        self.assertEqual(evidence_for(self.project, self.shapes, shape,
                                     URIRef('urn:demo:Absent'), path, None,
                                     SH.MinCountConstraintComponent), [])

    def test_domain_and_returned_value(self) -> None:
        """SH-INT-04: anchors are actual target assertions; don't blame other values."""
        shape, focus, predicate = map(URIRef, ('urn:shape', 'urn:demo:One', 'urn:demo:amount'))
        self.shapes.add((shape, SH.targetSubjectsOf, predicate))
        self.project.add((focus, predicate, Literal(2)))
        anchors = evidence_for(self.project, self.shapes, shape, focus, None, focus,
                               SH.ClassConstraintComponent)
        self.assertEqual(len(anchors), 2)
        self.assertTrue(all(x['focus'] == 'subject' for x in anchors))
        selected = evidence_for(self.project, self.shapes, shape, focus, None,
                                Literal(-1), SH.SPARQLConstraintComponent)
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0]['object']['value'], '-1')
        self.assertEqual(selected[0]['focus'], 'object')
