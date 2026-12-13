"""SE-04A: reuse R3 occurrence analysis and captured evaluation policies."""
import unittest
from rdflib import Graph, Namespace, RDF
import test_se03 as baseline
import test_coverage_execution as coverage
from ddta_security.interpreter import analyze, analyze_goals
from ddta_security.semantics import validate_payload

D, S, EX = baseline.D, baseline.S, baseline.EX
ALT = Namespace('urn:ddta:review:other:')
DUAL = 'DDTA-DUAL-TRANSIT-EXPERIMENTAL'


class GoalTests(unittest.TestCase):
    """Exercise the complete SE-03 to SE-04A composition."""

    @classmethod
    def setUpClass(cls):
        coverage.CoverageExecutionTests.setUpClass()
        cls.addClassCleanup(coverage.CoverageExecutionTests.doClassCleanups)
        cls.knowledge = baseline.InterpreterTests.knowledge
        cls.snapshot = baseline.InterpreterTests.snapshot

    def model(self, name='04_BOTH'):
        return baseline.InterpreterTests().model(name)

    def evaluate(self, graph, knowledge=None, policy=None):
        return analyze_goals(graph, self.knowledge if knowledge is None else knowledge,
                             self.snapshot, policy_id=policy).payload

    def row(self, payload, target=EX.PlateTransitPayload, goal=S.Confidentiality):
        return next(r for r in payload['goalEvaluations']
                    if (r['target'], r['requiredGoal']) == (str(target), str(goal)))

    def test_policies(self):
        """Recover four R3 transit variants; distinguish full point requirements."""
        for name, standard, dual, total, strict in [
                ('01_PLAIN', False, False, 'notDemonstrated', 'notDemonstrated'),
                ('02_ENCRYPTED', True, False, 'covered', 'partiallyCovered'),
                ('03_TUNNEL', True, False, 'partiallyCovered', 'notDemonstrated'),
                ('04_BOTH', True, True, 'covered', 'covered')]:
            for policy, expected, overall in [(None, standard, total), (DUAL, dual, strict)]:
                with self.subTest(name=name, policy=policy):
                    result = self.row(self.evaluate(self.model(name), policy=policy))
                    transit = next(p for p in result['points'] if p['mode'] == 'transit')
                    self.assertEqual(transit['status'] == 'covered', expected)
                    self.assertEqual(result['status'], overall)

    def test_evidence_unchanged(self):
        graph = self.model()
        original = analyze(graph, self.knowledge, self.snapshot).payload
        result = self.evaluate(graph)
        self.assertEqual({k:v for k,v in result.items() if k != 'goalEvaluations'},
                         {k:v for k,v in original.items() if k != 'goalEvaluations'})
        self.assertEqual(len(self.row(result)['supportingEvidence']), 2)
        validate_payload(result)

    def test_resource(self):
        """Protected payload is not protection of the channel itself."""
        for name, expected in [('02_ENCRYPTED','notDemonstrated'), ('04_BOTH','covered')]:
            graph = self.model(name)
            graph.add((EX.CameraToProcessingChannel, S.requiresGoal, S.Confidentiality))
            row = self.row(self.evaluate(graph), EX.CameraToProcessingChannel)
            self.assertEqual(row['status'], expected)
            self.assertEqual([p['mode'] for p in row['points']], ['resource'])

    def test_context_is_local(self):
        row = self.row(self.evaluate(self.model('03_TUNNEL')))
        self.assertTrue(all(p['status'] == 'notDemonstrated' for p in row['points']
                            if p['mode'] == 'representation'))

    def test_removal_does_not_transfer(self):
        graph = self.model()
        graph.add((EX.RecoveredPlateImage, S.requiresGoal, S.Confidentiality))
        payload = self.evaluate(graph)
        self.assertEqual(len(payload['effectRemovals']), 1)
        self.assertEqual(self.row(payload, EX.RecoveredPlateImage)['status'], 'notDemonstrated')
        self.assertEqual(self.row(payload)['status'], 'covered')

    def test_disconnected(self):
        graph = self.model('02_ENCRYPTED')
        graph.remove((EX.EncryptPlateImage, D.mustPrecede, EX.SendPlateImage))
        row = self.row(self.evaluate(graph))
        self.assertEqual(row['status'], 'partiallyCovered')
        self.assertEqual(next(p for p in row['points'] if p['mode']=='transit')['status'],
                         'notDemonstrated')

    def test_unresolved_transit(self):
        graph = self.model()
        graph.remove((EX.CameraToProcessingChannel, D.hasSource, None))
        row = self.row(self.evaluate(graph))
        self.assertEqual(row['status'], 'notEvaluated')
        self.assertEqual(next(p for p in row['points'] if p['mode']=='transit')['status'],
                         'notEvaluated')

    def test_stored(self):
        graph = self.model('01_PLAIN')
        knowledge = Graph()
        for triple in self.knowledge:
            knowledge.add(triple)
        knowledge.add((EX.ProtectedStore, RDF.type, D.ResourceType))
        knowledge.add((EX.ProtectedStore, S.protectsGoal, S.Integrity))
        graph.add((EX.CameraImageStore, D.hasResourceType, EX.ProtectedStore))
        for target in (EX.CameraImageStore, EX.StoredPlateImage):
            graph.add((target, S.requiresGoal, S.Integrity))
        payload = self.evaluate(graph, knowledge)
        for target in (EX.CameraImageStore, EX.StoredPlateImage):
            row = self.row(payload, target, S.Integrity)
            self.assertEqual(row['status'], 'covered')
            self.assertEqual(len(row['supportingEvidence']), 1)
        self.assertNotEqual(self.row(payload, EX.CameraImageStore, S.Integrity)['supportingEvidence'],
                            self.row(payload, EX.StoredPlateImage, S.Integrity)['supportingEvidence'])

    def test_no_scope_invention(self):
        graph = self.model()
        for target in (EX.CameraSystem, EX.EncryptPlateImage, EX.ReadPlateImageStep):
            graph.add((target, S.requiresGoal, S.Confidentiality))
        payload = self.evaluate(graph)
        for target in (EX.CameraSystem, EX.EncryptPlateImage, EX.ReadPlateImageStep):
            row = self.row(payload, target)
            self.assertEqual(row['status'], 'notEvaluated')
            self.assertEqual(row['points'], [])

    def test_independent_goal(self):
        graph, knowledge = coverage.CoverageExecutionTests().fixture()
        payload = self.evaluate(graph, knowledge)
        row = self.row(payload, goal=ALT.Goal)
        self.assertEqual(row['status'], 'covered')
        evidence = {r['id']: r for r in payload['securityEvidence']}
        self.assertTrue(all(evidence[i]['kind']=='derivedCoverage'
                            for i in row['supportingEvidence']))

    def test_aggregate_distinct(self):
        graph = self.model('02_ENCRYPTED')
        graph.add((EX.PlateTransitContract, S.requiresGoal, S.Confidentiality))
        payload = self.evaluate(graph)
        self.assertEqual(self.row(payload)['status'], 'covered')
        self.assertEqual(self.row(payload, EX.PlateTransitContract)['status'], 'notDemonstrated')

    def test_ambiguous_binding(self):
        graph = self.model('02_ENCRYPTED')
        graph.add((EX.PlateTransitContract, D.hasContractElement, EX.OtherPayload))
        for predicate, value in list(graph.predicate_objects(EX.PlateTransitPayload)):
            graph.add((EX.OtherPayload, predicate, value))
        row = self.row(self.evaluate(graph))
        self.assertEqual(row['status'], 'notEvaluated')

    def test_aggregate_local_binding(self):
        """Complete output contract binding is not copied from a member."""
        graph, knowledge = coverage.CoverageExecutionTests().fixture(target=ALT.Output)
        graph.add((EX.PlateTransitContract, S.requiresGoal, ALT.Goal))
        row = self.row(self.evaluate(graph, knowledge), EX.PlateTransitContract, ALT.Goal)
        origin = next(p for p in row['points'] if p['operation'] == str(EX.TransformPlateImage))
        self.assertEqual(origin['status'], 'covered')
        self.assertEqual(row['status'], 'notEvaluated')

    def test_unprotected_store(self):
        graph = self.model('01_PLAIN')
        graph.add((EX.StoredPlateImage, S.requiresGoal, S.Confidentiality))
        row = self.row(self.evaluate(graph), EX.StoredPlateImage)
        self.assertEqual(row['status'], 'notEvaluated')
        self.assertEqual(row['supportingEvidence'], [])

    def test_independent_occurrence(self):
        """An unrelated use of the same role does not borrow FC's effect."""
        graph = self.model('02_ENCRYPTED')
        graph.add((EX.OtherFunction, RDF.type, D.Function))
        graph.add((EX.OtherFunction, D.hasOutputContract, EX.PlateTransitContract))
        row = self.row(self.evaluate(graph))
        self.assertEqual(row['status'], 'partiallyCovered')
        point = next(p for p in row['points'] if p['operation'] == str(EX.OtherFunction))
        self.assertEqual(point['supportingEvidence'], [])

    def test_no_requirements_and_determinism(self):
        graph = self.model()
        before = set(graph), set(self.knowledge)
        self.assertEqual(self.evaluate(graph), self.evaluate(graph))
        self.assertEqual(before, (set(graph), set(self.knowledge)))
        graph.remove((None, S.requiresGoal, None))
        self.assertEqual(self.evaluate(graph)['goalEvaluations'], [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
