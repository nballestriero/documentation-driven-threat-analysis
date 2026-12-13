"""SE-04B: recover R4 requirements with the consolidated point evaluator."""
import copy
import unittest
from rdflib import Graph, RDF, URIRef
import test_se03 as baseline
from ddta_security.interpreter import analyze_goals
from ddta_security.policies import parse_policies
from pattern_engine import discover, resolve

D, S, EX = baseline.D, baseline.S, baseline.EX
ROOT = baseline.ROOT
P = ROOT / 'examples/policies'
ROLE = 'urn:ddta:role:transit:'
DUAL = 'DDTA-DUAL-TRANSIT-EXPERIMENTAL'


class PatternGoalTests(unittest.TestCase):
    """Use original R4 fixtures, with no new ontological terms."""

    @classmethod
    def setUpClass(cls):
        baseline.InterpreterTests.setUpClass()
        cls.addClassCleanup(baseline.InterpreterTests.doClassCleanups)
        cls.knowledge = baseline.InterpreterTests.knowledge
        cls.snapshot = baseline.InterpreterTests.snapshot
        registry = discover([P / 'DDTA_POLICY_PATTERNS.md', ROOT /
                             'baseline/tesiStabile/ontologies/patterns/DDTA_COMMUNICATION_PATTERNS.md'])
        cls.patterns = {key: resolve(registry, key, experimental=True) for key in registry}
        cls.rules = parse_policies((P / 'POLICIES.yaml').read_text(), cls.patterns, cls.knowledge)
        cls.long = parse_policies((P / 'LONG_PATH.yaml').read_text(), cls.patterns, cls.knowledge)

    def model(self, name='04_BOTH', boundaries=True):
        graph = baseline.InterpreterTests().model(name)
        graph.remove((None, S.requiresGoal, None))
        if boundaries:
            graph += Graph().parse(P / 'BOUNDARIES.ttl')
        return graph

    def evaluate(self, graph, rules=None, policy=None):
        return analyze_goals(graph, self.knowledge, self.snapshot, policy_id=policy,
                             patterns=self.patterns, requirement_policies=self.rules if rules is None else rules,
                             modules=['core']).payload

    def test_variants(self):
        for name, standard, dual in [('01_PLAIN',False,False), ('02_ENCRYPTED',True,False),
                                     ('03_TUNNEL',True,False), ('04_BOTH',True,True)]:
            for policy, expected in [(None,standard),(DUAL,dual)]:
                with self.subTest(name=name, policy=policy):
                    result = self.evaluate(self.model(name), policy=policy)
                    self.assertEqual(len(result['goalEvaluations']), 2)
                    self.assertTrue(all(len(r['points']) == 1 and (r['status']=='covered') == expected
                                        for r in result['goalEvaluations']))

    def test_new_and_repaired(self):
        graph = self.model(); graph += Graph().parse(P / 'NEW_COMMUNICATION.ttl')
        result = self.evaluate(graph)
        self.assertEqual(len(result['goalEvaluations']), 4)
        self.assertEqual({r['scope']['channel']:r['status'] for r in result['goalEvaluations']},
                         {str(EX.CameraToProcessingChannel):'covered', str(EX.StatusChannel):'notDemonstrated'})
        graph.set((EX.StatusChannel, D.hasResourceType, URIRef('urn:ddta:security:example:EncryptedChannel')))
        self.assertTrue(all(r['status']=='covered' for r in self.evaluate(graph)['goalEvaluations']))

    def test_no_match(self):
        result = self.evaluate(self.model(boundaries=False))
        self.assertEqual({r['id']:r['status'] for r in result['policySelections']}['A-TO-B'], 'noMatch')
        self.assertEqual(len(result['goalEvaluations']), 1)

    def test_ambiguous_channel(self):
        graph = self.model(); graph.add((EX.SendPlateImage,D.usesChannelForOutput,EX.OtherChannel))
        self.assertTrue(all(r['status']=='notEvaluated' for r in self.evaluate(graph)['goalEvaluations']))

    def test_long_path(self):
        result = self.evaluate(self.model('02_ENCRYPTED'), self.long)
        self.assertEqual(len(result['goalEvaluations']), 1)
        row = result['goalEvaluations'][0]
        self.assertEqual(row['status'], 'covered')
        self.assertEqual(len(row['points']), 7)

    def test_path_not_transit(self):
        rules = copy.deepcopy(self.rules[:1]); rules[0]['scope']['kind']='path'; del rules[0]['scope']['channel']
        row = self.evaluate(self.model('03_TUNNEL'), rules)['goalEvaluations'][0]
        self.assertEqual(row['status'],'partiallyCovered')
        self.assertEqual(len(row['points']),3)

    def test_additive_immutable(self):
        graph = self.model(); graph.add((EX.PlateTransitPayload,S.requiresGoal,S.Confidentiality))
        before = set(graph), set(self.knowledge)
        plain = self.evaluate(graph, [])
        result = self.evaluate(graph)
        self.assertEqual(result, self.evaluate(graph))
        self.assertEqual(before, (set(graph),set(self.knowledge)))
        self.assertEqual(result['goalEvaluations'][0],plain['goalEvaluations'][0])
        self.assertEqual(result['securityEvidence'],plain['securityEvidence'])
        self.assertEqual(len(result['goalEvaluations']),3)

    def test_filter(self):
        graph = self.model(); graph += Graph().parse(P / 'NEW_COMMUNICATION.ttl')
        rules = copy.deepcopy(self.rules[:1]); rules[0]['where']={ROLE+'Sender':str(EX.SendPlateImage)}
        self.assertEqual(len(self.evaluate(graph,rules)['goalEvaluations']),1)

    def test_no_exchange(self):
        graph = self.model()
        graph.remove((EX.ReceivePlateImage, D.usesChannelForInput, None))
        result = self.evaluate(graph)
        self.assertEqual(result['goalEvaluations'], [])
        self.assertTrue(all(r['status']=='noMatch' for r in result['policySelections']))

    def test_ambiguous_upstream(self):
        graph = self.model('04_BOTH')
        graph.add((EX.PlateTransitContract, D.hasContractElement, EX.OtherInput))
        graph.add((EX.OtherInput, RDF.type, D.ContractElement))
        graph.add((EX.PlateTransitPayload, D.isDerivedFrom, EX.OtherInput))
        result = self.evaluate(graph)
        rows = [r for r in result['goalEvaluations'] if r['target']==str(EX.PlateTransitPayload)]
        self.assertTrue(rows)
        self.assertTrue(all(r['status']=='notEvaluated' for r in rows))

    def test_native_match_provenance(self):
        from unittest.mock import patch
        from pattern_engine import run_pattern
        rule = copy.deepcopy(self.rules[0]); rule['id'] = 'SECOND-TRANSIT'
        graph = self.model()
        with patch('pattern_engine.run_pattern', wraps=run_pattern) as run:
            payload = self.evaluate(graph, [self.rules[0], rule])
        self.assertEqual(run.call_count, 1)
        self.assertEqual(len(payload['policySelections']), 2)
        a, b = payload['goalEvaluations']
        self.assertEqual(a['matchId'], b['matchId'])
        self.assertEqual(a['binding'], b['binding'])
        self.assertNotEqual(a['requirementPolicy'], b['requirementPolicy'])

    def test_new_goal(self):
        goal = URIRef('urn:ddta:review:other:Traceability')
        knowledge = Graph(); knowledge += self.knowledge
        knowledge.add((goal, RDF.type, S.SecurityGoal))
        knowledge.add((URIRef('urn:ddta:security:example:EncryptedChannel'), S.protectsGoal, goal))
        rules = copy.deepcopy(self.rules[:1]); rules[0]['goal']=str(goal)
        payload = analyze_goals(self.model('03_TUNNEL'), knowledge, self.snapshot,
                                patterns=self.patterns, requirement_policies=rules,
                                modules=['core']).payload
        self.assertEqual(payload['goalEvaluations'][0]['requiredGoal'], str(goal))
        self.assertEqual(payload['goalEvaluations'][0]['status'], 'covered')

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            self.evaluate(self.model(),self.rules+self.rules)


if __name__ == '__main__':
    unittest.main(verbosity=2)
