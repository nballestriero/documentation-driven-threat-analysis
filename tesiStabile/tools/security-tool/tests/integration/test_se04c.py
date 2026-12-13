"""SE-04C: scope-local evaluation using the existing path service and evaluator."""
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from rdflib import Graph, Namespace
import test_functional_paths as base
from ddta_security.interpreter import analyze_goals
from ddta_security.path_analysis import analyze_paths
from ddta_security.policies import parse_policies
from ddta_security.semantics import validate_payload
from ddta_security.specialist import S
from pattern_engine import discover, resolve, run_pattern

D, P, X, C, ROOT = base.D, base.P, base.X, base.C, base.ROOT
LOCAL = Namespace('urn:ddta:se034:')
PLATE = Namespace('https://example.org/ddta/plate-gate#')
ALT = Namespace('urn:ddta:review:other:')


class PathGoalTests(unittest.TestCase):
    """Use actual captured knowledge, contracts, patterns and path APIs."""

    @classmethod
    def setUpClass(cls):
        base.FunctionalEvidenceTests.setUpClass()
        cls.addClassCleanup(base.FunctionalEvidenceTests.doClassCleanups)
        cls.knowledge = Graph()
        cls.knowledge += base.FunctionalEvidenceTests.knowledge
        cls.knowledge.parse(ROOT / 'examples/security/paths/ISOLATED_ALTERNATIVES_KNOWLEDGE.ttl')
        cls.snapshot = base.FunctionalEvidenceTests.snapshot
        registry = discover([ROOT / 'examples/security/policies/DDTA_POLICY_PATTERNS.md', ROOT /
                             'ontologies/patterns/DDTA_COMMUNICATION_PATTERNS.md'])
        cls.patterns = {key: resolve(registry, key, experimental=True) for key in registry}
        cls.rules = parse_policies((ROOT / 'examples/security/policies/POLICIES.yaml').read_text(),
                                   cls.patterns, cls.knowledge)

    def fixture(self, name='CONDITIONAL_FUNCTION_USE'):
        graph = Graph().parse(ROOT / f'examples/security/paths/{name}.ttl')
        graph.add((X.Ciphertext, S.requiresGoal, S.Confidentiality))
        return graph

    def evaluate(self, graph, process=X.P, **options):
        return analyze_paths(graph, self.knowledge, self.snapshot, process,
                             evaluate_goals=True, **options)

    @staticmethod
    def branch(result, outcome='TRUE'):
        return next(path for path in result['paths']
                    if path['branches'][0]['outcome'] == outcome)

    def hypothesis(self, result, outcome='TRUE'):
        return self.branch(result, outcome)['functionalUse']['hypothesis']

    @staticmethod
    def row(payload, target=X.Ciphertext, goal=S.Confidentiality):
        return next(row for row in payload['goalEvaluations']
                    if (row['target'], row['requiredGoal']) == (str(target), str(goal))
                    and 'requirementPolicy' not in row)

    def test_conditional(self):
        result = self.evaluate(self.fixture())
        yes, no = self.hypothesis(result), self.hypothesis(result, 'FALSE')
        row = self.row(yes['payload'])
        self.assertEqual(row['status'], 'covered')
        self.assertEqual(len(row['points']), 6)
        self.assertFalse(no['payload']['goalEvaluations'])
        self.assertIn(dict(target=str(X.Ciphertext), requiredGoal=str(S.Confidentiality)),
                      no['goalEvaluationScope']['omittedExplicitRequirements'])
        for path in result['paths']:
            self.assertFalse(path['analysis']['payload']['goalEvaluations'])
            self.assertEqual(path['feasibility'], 'unknown')
            self.assertEqual(path['functionalUse']['runtimeEffectState'], 'unknown')

    def test_same_target_different_coverage(self):
        graph = self.fixture()
        graph.set((X.FA, D.hasInputContract, X.Cipher))
        graph.set((X.FA, D.hasOutputContract, X.Cipher))
        graph.set((X.FB, D.hasInputContract, X.Cipher))
        result = self.evaluate(graph)
        self.assertEqual(self.row(self.hypothesis(result)['payload'])['status'], 'covered')
        row = self.row(self.hypothesis(result, 'FALSE')['payload'])
        self.assertEqual(row['status'], 'notDemonstrated')
        self.assertFalse(row['supportingEvidence'])

    def test_common_encryption(self):
        result = self.evaluate(self.fixture('COMMON_ENCRYPTION_FUNCTION_USE'))
        yes, no = self.hypothesis(result), self.hypothesis(result, 'FALSE')
        self.assertEqual(self.row(yes['payload'])['status'], 'covered')
        row = self.row(no['payload'])
        self.assertEqual(row['status'], 'covered')
        self.assertEqual([p['operation'] for p in row['points']], [str(X.FC)])
        self.assertFalse(no['payload']['effectRemovals'])
        self.assertTrue(yes['payload']['effectRemovals'])

    def test_wrong_branch(self):
        result = self.evaluate(self.fixture('WRONG_BRANCH_FUNCTION_USE'))
        self.assertTrue(result['modelAnalysis']['payload']['effectRemovals'])
        yes, no = self.hypothesis(result), self.hypothesis(result, 'FALSE')
        self.assertEqual(self.row(yes['payload'])['status'], 'covered')
        self.assertEqual(self.row(no['payload'])['status'], 'notDemonstrated')
        self.assertFalse(no['payload']['effectRemovals'])
        self.assertFalse(yes['payload']['effectRemovals'])
        self.assertFalse(self.row(no['payload'])['supportingEvidence'])

    def test_distinct_derived_representation(self):
        graph = self.fixture()
        graph.add((X.Recovered, S.requiresGoal, S.Confidentiality))
        payload = self.hypothesis(self.evaluate(graph))['payload']
        self.assertEqual(self.row(payload)['status'], 'covered')
        row = self.row(payload, X.Recovered)
        self.assertEqual(row['status'], 'notDemonstrated')
        self.assertFalse(row['supportingEvidence'])

    def test_missing_precedence(self):
        graph = self.fixture()
        graph.remove((X.F1, D.mustPrecede, X.F2))
        row = self.row(self.hypothesis(self.evaluate(graph))['payload'])
        self.assertEqual(row['status'], 'partiallyCovered')
        self.assertEqual({p['status'] for p in row['points']
                          if p['operation'] == str(X.F2)}, {'notDemonstrated'})

    def test_incomplete_and_repeated(self):
        graph = self.fixture()
        graph.remove((X.S1, D.hasNextStep, None))
        yes = self.branch(self.evaluate(graph))
        self.assertIsNone(yes['analysis'])
        self.assertIsNone(yes['functionalUse']['hypothesis'])
        graph = self.fixture()
        graph.set((X.S1, P.invokesProcess, X.PC))
        yes = self.branch(self.evaluate(graph))
        self.assertIsNone(yes['functionalUse']['hypothesis'])
        self.assertFalse(yes['analysis']['payload']['goalEvaluations'])

    def test_local_access_scope(self):
        graph = Graph().parse(ROOT / 'examples/security/paths/ISOLATED_ALTERNATIVES.ttl')
        for name in ('ContentB', 'ContentC', 'ValueB', 'ValueC'):
            graph.add((LOCAL[name], S.requiresGoal, S.Integrity))
        result = self.evaluate(graph, LOCAL.Process)
        for outcome, suffix in (('TRUE', 'B'), ('FALSE', 'C')):
            path = self.branch(result, outcome)
            payload = path['analysis']['payload']
            self.assertEqual(len(payload['goalEvaluations']), 2)
            self.assertEqual(self.row(payload, LOCAL['Content'+suffix], S.Integrity)['status'], 'covered')
            self.assertEqual(self.row(payload, LOCAL['Value'+suffix], S.Integrity)['status'], 'notDemonstrated')
            self.assertNotIn('functionalUse', path)
            self.assertEqual(len(path['analysis']['goalEvaluationScope']['omittedExplicitRequirements']), 2)

    def test_partial_group_scope(self):
        graph = Graph().parse(ROOT / 'examples/security/paths/UNORDERED_ANY.ttl')
        for name in ('ContentB', 'ContentC'):
            graph.add((LOCAL[name], S.requiresGoal, S.Integrity))
        result = self.evaluate(graph, LOCAL.Process)
        self.assertEqual(len(result['paths']), 4)
        for path in result['paths']:
            if path.get('residualParticipantState') == 'unknown':
                self.assertEqual(len(path['analysis']['payload']['goalEvaluations']), 1)
                self.assertEqual(len(path['analysis']['goalEvaluationScope']['omittedExplicitRequirements']), 1)

    def test_generic_specialist(self):
        graph = self.fixture()
        graph.set((X.Ciphertext, S.requiresGoal, ALT.Goal))
        for predicate, replacements in ((D.hasFunctionType, {
                C.Encryption: ALT.Apply, C.Decryption: ALT.Undo}),
                (D.hasContentType, {C.Plaintext: ALT.SourceType,
                                    C.Ciphertext: ALT.ResultType,
                                    C.CryptographicKey: ALT.AuxiliaryType})):
            for subject, value in list(graph.subject_objects(predicate)):
                if value in replacements:
                    graph.set((subject, predicate, replacements[value]))
        knowledge = Graph()
        knowledge += self.knowledge
        knowledge.parse(ROOT / 'examples/security/extension/OTHER_KNOWLEDGE.ttl')
        result = analyze_paths(graph, knowledge, self.snapshot, X.P, evaluate_goals=True)
        self.assertEqual(self.row(self.hypothesis(result)['payload'], X.Ciphertext, ALT.Goal)['status'], 'covered')

    def test_opt_in_and_model_equivalence(self):
        graph = self.fixture()
        before = set(graph), set(self.knowledge)
        raw = analyze_paths(graph, self.knowledge, self.snapshot, X.P)
        self.assertFalse(raw['modelAnalysis']['payload']['goalEvaluations'])
        result = self.evaluate(graph)
        self.assertEqual(result, self.evaluate(graph))
        self.assertEqual(before, (set(graph), set(self.knowledge)))
        self.assertEqual(result['modelAnalysis']['payload'],
                         analyze_goals(graph, self.knowledge, self.snapshot).payload)
        for path in result['paths']:
            original = next(p for p in raw['paths'] if p['id'] == path['id'])
            for view in (path['analysis'], path['functionalUse']['hypothesis']):
                validate_payload(view['payload'])
            self.assertEqual(path['analysis']['payload']['securityEvidence'],
                             original['analysis']['payload']['securityEvidence'])
            self.assertEqual(path['functionalUse']['hypothesis']['payload']['securityEvidence'],
                             original['functionalUse']['hypothesis']['payload']['securityEvidence'])

    def test_native_transit_match(self):
        graph = Graph().parse(ROOT / 'examples/security/plate-gate/04_BOTH.ttl')
        graph.parse(ROOT / 'examples/security/policies/BOUNDARIES.ttl')
        graph.parse(data='''
            @prefix d: <https://w3id.org/ddta/core#> .
            @prefix p: <https://w3id.org/ddta/process#> .
            @prefix ex: <https://example.org/ddta/plate-gate#> .
            ex:Caller a d:Process ; d:hasStep ex:SendCall, ex:ReceiveCall, ex:End ; p:hasInitialStep ex:SendCall .
            ex:SendCall a d:ProcessStep ; p:invokesProcess ex:SenderProcess ; d:hasNextStep ex:ReceiveCall .
            ex:ReceiveCall a d:ProcessStep ; p:invokesProcess ex:ReceiverProcess ; d:hasNextStep ex:End .
            ex:SenderProcess a d:Process ; d:realizesFunction ex:SendPlateImage .
            ex:ReceiverProcess a d:Process ; d:realizesFunction ex:ReceivePlateImage .
            ex:End a d:ProcessStep, p:ControlNode ; p:controlKind "END_PROCESS" .
            ''', format='turtle')
        with patch('pattern_engine.run_pattern', wraps=run_pattern) as run:
            result = self.evaluate(graph, PLATE.Caller, patterns=self.patterns,
                                   requirement_policies=self.rules, modules=['core'])
        self.assertEqual(run.call_count, 2)
        native = [r for r in result['modelAnalysis']['payload']['goalEvaluations'] if 'matchId' in r]
        self.assertEqual(len(native), 2)
        self.assertTrue(all(r['status'] == 'covered' for r in native))
        candidate = result['paths'][0]
        hypothesis = candidate['functionalUse']['hypothesis']['payload']
        rows = [r for r in hypothesis['goalEvaluations'] if 'matchId' in r]
        self.assertEqual(len(rows), 2)
        self.assertEqual({r['matchId'] for r in native}, {r['matchId'] for r in rows})
        self.assertTrue(all(r['status'] == 'notEvaluated' and not r['supportingEvidence'] for r in rows))
        self.assertFalse(hypothesis['securityEvidence'])
        self.assertFalse(candidate['analysis']['payload']['policySelections'])
        self.assertEqual(len(candidate['analysis']['goalEvaluationScope']['unprojectedPolicyMatches']), 2)
        validate_payload(hypothesis)

    def test_native_functional_pattern(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'pattern.ttl').write_text('''
                @prefix d: <https://w3id.org/ddta/core#> .
                @prefix r: <urn:ddta:role:functional:> .
                r:Source a d:Function ; d:hasOutputContract r:Output ; d:mustPrecede r:Destination .
                r:Destination a d:Function ; d:hasInputContract r:Input .
                r:Output a d:Contract ; d:hasContractElement r:Data .
                r:Input a d:Contract ; d:hasContractElement r:Data .
                r:Data a d:ContractElement .
                ''', encoding='utf-8')
            (root / 'pattern.md').write_text('''# Functional handoff fixture
```yaml ddta-pattern
record: pattern
id: PAT-FUNCTIONAL-HANDOFF
iri: urn:ddta:pattern:functional-handoff
module: core
category: functional
status: proposed
requires: [core]
definition:
  format: turtle
  file: pattern.ttl
variables:
  namespace: "urn:ddta:role:functional:"
inference: none
distinct:
  - [urn:ddta:role:functional:Source, urn:ddta:role:functional:Destination]
```
''', encoding='utf-8')
            registry = discover([root / 'pattern.md'])
            patterns = {key: resolve(registry, key, experimental=True) for key in registry}
            roles = 'urn:ddta:role:functional:'
            rules = [dict(id='TEST-HANDOFF', pattern='PAT-FUNCTIONAL-HANDOFF',
                          goal=str(S.Confidentiality),
                          where={roles+'Source': str(X.FC), roles+'Destination': str(X.F1)},
                          scope=dict(kind='path', start=dict(operation=roles+'Source',
                              direction='output', element=roles+'Data'),
                              end=dict(operation=roles+'Destination', direction='input',
                                       element=roles+'Data')))]
            result = self.evaluate(self.fixture(), patterns=patterns,
                                   requirement_policies=rules, modules=['core'])
            yes, no = self.hypothesis(result), self.hypothesis(result, 'FALSE')
            native = [r for r in result['modelAnalysis']['payload']['goalEvaluations'] if 'matchId' in r]
            self.assertEqual(len(native), 1)
            rows = [r for r in yes['payload']['goalEvaluations'] if 'matchId' in r]
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]['status'], 'covered')
            self.assertEqual(rows[0]['matchId'], native[0]['matchId'])
            self.assertTrue(rows[0]['supportingEvidence'])
            self.assertFalse(no['payload']['policySelections'])
            self.assertEqual(len(no['goalEvaluationScope']['unprojectedPolicyMatches']), 1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
