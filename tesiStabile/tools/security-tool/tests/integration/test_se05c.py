"""SE-05C: existing analysis observations use the shared diagnostic contract."""
from copy import deepcopy
import unittest

import test_se05a as a
import test_se034 as local
from ddta_security.diagnostics import collect_observations, diagnose
from ddta_security.interpreter import Analysis, analyze
from ddta_engine.protocol import validate_result
from ddta_diagnostics import load_catalog, load_policy


class ObservationTests(unittest.TestCase):
    """Keep observations distinct from goal findings and preserve provenance."""

    @classmethod
    def setUpClass(cls):
        a.DiagnosticTests.setUpClass()
        cls.addClassCleanup(a.DiagnosticTests.doClassCleanups)
        local.CandidateTests.setUpClass()
        cls.addClassCleanup(local.CandidateTests.doClassCleanups)
        a.c.PathGoalTests.setUpClass()
        cls.addClassCleanup(a.c.PathGoalTests.doClassCleanups)

    def run_diagnostics(self, graph, result, policy=a.DEFAULT):
        """Execute the actual shared classification and validation pipeline."""
        output = diagnose(graph, result, policy_source=policy,
                          include_analysis_issues=True)
        validate_result(output)
        return output

    def test_rule_ambiguity(self):
        """A real ambiguous role is reported by the interpreter."""
        helper = a.DiagnosticTests()
        graph = helper.model('04_BOTH')
        graph.add((a.EX.PlateTransitContract, a.D.hasContractElement,
                   a.EX.OtherPayload))
        for predicate, value in list(graph.predicate_objects(a.EX.PlateTransitPayload)):
            graph.add((a.EX.OtherPayload, predicate, value))
        result = analyze(graph, helper.knowledge, helper.snapshot)
        rows = collect_observations(graph, result)
        self.assertTrue(any(row['code'] == 'SEC-ANALYSIS-AMBIGUOUS' for row in rows))
        self.assertTrue(all(row['observation'] in result.issues for row in rows))
        self.run_diagnostics(graph, result)

    def test_rule_unresolved(self):
        """Disconnected inverse reports an existing SEC-R5 observation."""
        helper = a.DiagnosticTests()
        graph = helper.model('04_BOTH')
        graph.remove((a.EX.ReceivePlateImage, a.D.mustPrecede, a.EX.DecryptPlateImage))
        result = analyze(graph, helper.knowledge, helper.snapshot)
        rows = collect_observations(graph, result)
        row = next(r for r in rows if r['observation']['rule'] == 'SEC-R5')
        self.assertEqual(row['code'], 'SEC-ANALYSIS-UNRESOLVED')
        self.assertEqual(row['subject'], str(a.EX.DecryptPlateImage))
        self.run_diagnostics(graph, result)

    def test_unlocated_and_unknown_service(self):
        """An observation with no bindings remains unlocated, not fabricated."""
        helper = a.DiagnosticTests()
        graph = helper.model()
        result = helper.evaluate(graph)
        issue = dict(rule='fixture', status='unsupported')
        output = self.run_diagnostics(graph, Analysis(result.payload, (issue,)))
        row = next(r for r in output['findings']
                   if r['diagnostic']['code'] == 'SEC-ANALYSIS-UNSUPPORTED')
        self.assertFalse(row['diagnostic']['semanticEvidence'])
        self.assertNotIn('contextResource', row)
        self.assertEqual(row['diagnostic']['severity'], 'information')

    def test_access_scope(self):
        """Missing output contract is reported only in the affected branch."""
        helper = local.CandidateTests()
        graph = helper.fixture()
        graph.remove((local.X.B, local.P.declaresOutputContract, None))
        result = helper.run_paths(graph)
        rows = [r for r in collect_observations(graph, result)
                if r['code'] == 'SEC-ACCESS-CONTRACT-UNRESOLVED']
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['subject'], str(local.X.B))
        self.assertEqual(rows[0]['evaluationScope']['branches'][0]['outcome'], 'TRUE')
        self.run_diagnostics(graph, result)

    def test_incomplete_path(self):
        """An incomplete prefix keeps its identity and is not a goal failure."""
        helper = local.CandidateTests()
        graph = helper.fixture()
        graph.remove((local.X.B, local.D.hasNextStep, local.X.Z))
        result = helper.run_paths(graph)
        rows = [r for r in collect_observations(graph, result)
                if r['code'] == 'SEC-PATH-INCOMPLETE']
        path = next(p for p in result['paths'] if p['status'] != 'candidate')
        self.assertEqual(len([r for r in rows if r['evaluationScope'].get('pathId') == path['id']]), 1)
        self.assertTrue(all('evaluation' not in r for r in rows))
        self.run_diagnostics(graph, result)

    def test_missing_entry(self):
        """No fabricated path when only process-level topology exists."""
        helper = local.CandidateTests()
        graph = helper.fixture()
        graph.remove((local.X.Process, local.P.hasInitialStep, None))
        result = helper.run_paths(graph)
        rows = collect_observations(graph, result)
        row = next(r for r in rows if r['observation'].get('reason') == 'missing-initial-step')
        self.assertEqual(row['subject'], str(local.X.Process))
        self.assertNotIn('pathId', row['evaluationScope'])
        self.run_diagnostics(graph, result)

    def test_functional_limit(self):
        """Repeated invocation does not imply a runtime contradiction."""
        helper = a.c.PathGoalTests()
        graph = helper.fixture()
        graph.set((a.c.X.S1, a.c.P.invokesProcess, a.c.X.PC))
        result = helper.evaluate(graph)
        rows = [r for r in collect_observations(graph, result)
                if r['code'] == 'SEC-FUNCTIONAL-LIMITATION']
        self.assertTrue(rows)
        self.assertEqual(rows[0]['observation']['reason'], 'non-unique-functional-occurrences')
        self.assertEqual(rows[0]['evaluationScope']['runtimeEffectState'], 'unknown')
        self.run_diagnostics(graph, result)

    def test_policy_and_compatibility(self):
        """Opt-in preserves old clients; classification does not change semantics."""
        helper = local.CandidateTests()
        graph = helper.fixture()
        graph.remove((local.X.Process, local.P.hasInitialStep, None))
        result = helper.run_paths(graph)
        original = deepcopy(result)
        design = self.run_diagnostics(graph, result)
        review = self.run_diagnostics(graph, result, a.REVIEW)
        self.assertEqual(design['payload'], review['payload'])
        self.assertEqual(result, original)
        self.assertEqual(design, self.run_diagnostics(graph, result))
        self.assertFalse(diagnose(graph, result, policy_source=a.DEFAULT)['findings'])
        row = next(r['diagnostic'] for r in design['findings'] if r['diagnostic']['code'] == 'SEC-PATH-INCOMPLETE')
        self.assertEqual(row['severity'], 'information')
        policy = load_policy(a.DEFAULT, catalog=load_catalog(a.DIRECTORY / 'diagnostic-catalog.yaml'))
        policy['severity'].pop('SEC-PATH-INCOMPLETE')
        output = self.run_diagnostics(graph, result, policy)
        self.assertTrue(any(r['diagnostic']['classificationStatus'] == 'missing' for r in output['findings']))


if __name__ == '__main__':
    unittest.main(verbosity=2)
