"""SE-05A: test actual evaluation results through common DDTA diagnostics."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

import test_se04b as b
import test_se04c as c

sys.path.insert(0, str(b.ROOT / 'baseline/tesiStabile/tools/common'))
from ddta_security.diagnostics import collect_findings, diagnose
from ddta_security.interpreter import Analysis, analyze_goals
from ddta_engine.protocol import validate_result
from ddta_diagnostics import load_catalog, load_policy
import ddta_security.diagnostics as adapter

D, S, EX = b.D, b.S, b.EX
DIRECTORY = Path(adapter.__file__).parent
DEFAULT = DIRECTORY / 'diagnostic-default.yaml'
REVIEW = DIRECTORY / 'diagnostic-review.yaml'


class DiagnosticTests(unittest.TestCase):
    """Exercise the shared classifier and common result schema, not VS Code."""

    @classmethod
    def setUpClass(cls):
        b.PatternGoalTests.setUpClass()
        cls.addClassCleanup(b.PatternGoalTests.doClassCleanups)
        cls.knowledge = b.PatternGoalTests.knowledge
        cls.snapshot = b.PatternGoalTests.snapshot

    def model(self, name='01_PLAIN'):
        return b.baseline.InterpreterTests().model(name)

    def evaluate(self, graph):
        return analyze_goals(graph, self.knowledge, self.snapshot)

    def test_explicit_anchor(self):
        graph = self.model()
        result = self.evaluate(graph)
        output = diagnose(graph, result, policy_source=DEFAULT)
        validate_result(output)
        row = output['findings'][0]['diagnostic']
        self.assertEqual(row['code'], 'SEC-GOAL-NOT-DEMONSTRATED')
        self.assertEqual(row['severity'], 'warning')
        anchor = row['semanticEvidence'][0]
        self.assertEqual(anchor['kind'], 'triple')
        self.assertEqual(anchor['predicate'], str(S.requiresGoal))
        self.assertEqual(anchor['subject']['value'], str(EX.PlateTransitPayload))

    def test_policies(self):
        graph = self.model('03_TUNNEL')
        result = self.evaluate(graph)
        design = diagnose(graph, result, policy_source=DEFAULT)
        review = diagnose(graph, result, policy_source=REVIEW)
        self.assertEqual(design['payload'], review['payload'])
        a, b_ = (item['findings'][0]['diagnostic'] for item in (design, review))
        self.assertEqual(a['code'], 'SEC-GOAL-PARTIAL')
        self.assertEqual((a['severity'], b_['severity']), ('warning', 'error'))
        self.assertEqual(a['evaluation'], b_['evaluation'])
        self.assertEqual(a['semanticEvidence'], b_['semanticEvidence'])

    def test_missing_classification(self):
        graph = self.model()
        policy = load_policy(DEFAULT, catalog=load_catalog(DIRECTORY / 'diagnostic-catalog.yaml'))
        policy['severity'].pop('SEC-GOAL-NOT-DEMONSTRATED')
        result = diagnose(graph, self.evaluate(graph), policy_source=policy)
        row = result['findings'][0]['diagnostic']
        self.assertEqual(row['classificationStatus'], 'missing')
        self.assertEqual(row['severity'], 'error')
        self.assertEqual(row['configurationError']['code'], 'DDTA-DIAG-MISSING-CLASSIFICATION')

    def test_covered_and_no_requirements(self):
        graph = self.model('04_BOTH')
        self.assertFalse(diagnose(graph, self.evaluate(graph), policy_source=DEFAULT)['findings'])
        graph.remove((None, S.requiresGoal, None))
        self.assertFalse(diagnose(graph, self.evaluate(graph), policy_source=DEFAULT)['findings'])

    def test_no_scope_invention(self):
        graph = self.model('04_BOTH')
        graph.add((EX.EncryptPlateImage, S.requiresGoal, S.Confidentiality))
        row = diagnose(graph, self.evaluate(graph), policy_source=DEFAULT)['findings'][0]['diagnostic']
        self.assertEqual(row['code'], 'SEC-GOAL-NOT-EVALUATED')
        self.assertEqual(row['severity'], 'information')

    def test_pattern_anchors(self):
        helper = b.PatternGoalTests()
        graph = helper.model('01_PLAIN')
        result = Analysis(helper.evaluate(graph), ())
        rows = collect_findings(graph, result)
        self.assertTrue(rows)
        for row in rows:
            self.assertIn('matchId', row['evaluation'])
            self.assertIn('requirementPolicy', row['evaluation'])
            self.assertEqual(row['semanticEvidence'][0]['kind'], 'resource')
            self.assertFalse(any(a['kind'] == 'triple' for a in row['semanticEvidence']))
            self.assertNotIn('severity', row)
        validate_result(diagnose(graph, result, policy_source=DEFAULT))

    def test_no_match(self):
        helper = b.PatternGoalTests()
        graph = helper.model('01_PLAIN', boundaries=False)
        rules = [rule for rule in helper.rules if rule['id'] == 'A-TO-B']
        payload = helper.evaluate(graph, rules=rules)
        self.assertEqual(payload['policySelections'][0]['status'], 'noMatch')
        self.assertFalse(payload['goalEvaluations'])
        self.assertFalse(collect_findings(graph, Analysis(payload, ())))

    def test_immutable_and_deterministic(self):
        graph = self.model()
        result = self.evaluate(graph)
        original = deepcopy(result.payload)
        triples = set(graph)
        one = diagnose(graph, result, policy_source=DEFAULT)
        two = diagnose(graph, result, policy_source=DEFAULT)
        self.assertEqual(one, two)
        self.assertEqual(result.payload, original)
        self.assertEqual(set(graph), triples)
        one['findings'][0]['diagnostic']['evaluation']['points'].clear()
        self.assertEqual(result.payload, original)

    def test_contradiction_only_explicit(self):
        graph = self.model()
        result = self.evaluate(graph)
        self.assertEqual(collect_findings(graph, result)[0]['code'], 'SEC-GOAL-NOT-DEMONSTRATED')
        payload = deepcopy(result.payload)
        payload['goalEvaluations'][0]['status'] = 'contradicted'
        self.assertEqual(collect_findings(graph, Analysis(payload, ()))[0]['code'],
                         'SEC-GOAL-CONTRADICTED')


class CandidateTests(unittest.TestCase):
    """Path-local findings retain candidate provenance and assumptions."""

    @classmethod
    def setUpClass(cls):
        c.PathGoalTests.setUpClass()
        cls.addClassCleanup(c.PathGoalTests.doClassCleanups)

    def test_candidates(self):
        helper = c.PathGoalTests()
        graph = helper.fixture()
        graph.set((c.X.FA, D.hasInputContract, c.X.Cipher))
        graph.set((c.X.FA, D.hasOutputContract, c.X.Cipher))
        graph.set((c.X.FB, D.hasInputContract, c.X.Cipher))
        result = helper.evaluate(graph)
        output = diagnose(graph, result, policy_source=DEFAULT)
        validate_result(output)
        rows = [r['diagnostic'] for r in output['findings']
                if r['diagnostic']['evaluationScope']['kind'] == 'conditional-functional']
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['evaluationScope']['pathId'], helper.branch(result, 'FALSE')['id'])
        self.assertEqual(rows[0]['evaluationScope']['runtimeEffectState'], 'unknown')
        self.assertTrue(rows[0]['evaluationScope']['assumptions'])
        self.assertEqual(rows[0]['code'], 'SEC-GOAL-NOT-DEMONSTRATED')

    def test_omitted_requirement(self):
        helper = c.PathGoalTests()
        graph = helper.fixture()
        result = helper.evaluate(graph)
        omitted = helper.branch(result, 'FALSE')['id']
        rows = collect_findings(graph, result)
        self.assertFalse(any(row['evaluationScope'].get('pathId') == omitted
                             for row in rows))


if __name__ == '__main__':
    unittest.main(verbosity=2)
