"""Verify functional selection and ideal SECURITY hypotheses (PROCESS §9.3)."""
from dataclasses import FrozenInstanceError
from pathlib import Path
import sys
import tempfile
import unittest

from rdflib import Graph, Literal, Namespace, RDF
from prepare import prepare

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'baseline/tesiStabile/tools'
sys.path[:0] = [str(ROOT / 'integration/overlay/tools' / name)
                for name in ('common', 'security-tool')] + [
    str(BASE / name) for name in ('ontology-tool', 'diagnostic-tool', 'pattern-tool')]
from ddta_process_paths import (enumerate_composition, enumerate_paths,
                                resolve_function_uses)
from ddta_process_paths.paths import D, P
from ddta_security.path_analysis import analyze_paths
from ddta_security.semantics import load_semantics

X = Namespace('urn:ddta:function-use:')
C = Namespace('https://w3id.org/ddta/cryptography#')


def fixture() -> Graph:
    """Return the documented alternative call chains and their contracts."""
    return Graph().parse(ROOT / 'examples/paths/CONDITIONAL_FUNCTION_USE.ttl')


class FunctionSelectionTests(unittest.TestCase):
    """Exercise the common service without any SECURITY evaluation."""

    def test_alternatives(self):
        graph = fixture()
        paths = enumerate_paths(graph, X.P).paths
        composition = enumerate_composition(graph, X.P)
        self.assertFalse(composition.complete)
        self.assertEqual(len(composition.calls), 6)
        self.assertTrue(all("missing-initial-step" in issue
                            for issue in composition.issues))
        expected = [('FC', 'F1', 'F2', 'FD'), ('FA', 'FB')]
        for path, names in zip(paths, expected):
            uses = resolve_function_uses(graph, path)
            self.assertEqual(tuple(u.functions[0] for u in uses),
                             tuple(str(X[n]) for n in names))
            self.assertTrue(all(u.status == 'single' for u in uses))
            self.assertEqual(path.branches[0].condition, str(X.UseEncryption))
            self.assertNotIn(str(X.F), [f for u in uses for f in u.functions])

    def test_multiple_and_missing(self):
        graph = fixture()
        graph.add((X.PC, D.realizesFunction, X.FA))
        graph.remove((X.P1, D.realizesFunction, None))
        uses = resolve_function_uses(graph, enumerate_paths(graph, X.P).paths[0])
        self.assertEqual(uses[0].status, 'multiple')
        self.assertEqual(set(uses[0].functions), {str(X.FC), str(X.FA)})
        self.assertEqual(uses[1].status, 'undeclared')
        self.assertFalse(uses[1].functions)

    def test_invalid_target(self):
        graph = fixture()
        graph.set((X.PC, D.realizesFunction, Literal('invalid')))
        uses = resolve_function_uses(graph, enumerate_paths(graph, X.P).paths[0])
        self.assertEqual(uses[0].status, 'invalid-target')

    def test_immutable(self):
        graph = fixture()
        before = set(graph)
        path = enumerate_paths(graph, X.P).paths[0]
        uses = resolve_function_uses(graph, path)
        self.assertEqual(uses, resolve_function_uses(graph, path))
        self.assertEqual(before, set(graph))
        with self.assertRaises(FrozenInstanceError):
            uses[0].status = 'changed'

    def test_no_inference_from_containment(self):
        graph = fixture()
        graph.remove((X.SC, P.invokesProcess, X.PC))
        graph.add((X.P, P.hasSubProcess, X.PC))
        uses = resolve_function_uses(graph, enumerate_paths(graph, X.P).paths[0])
        self.assertNotIn(str(X.FC), [f for u in uses for f in u.functions])


class FunctionalEvidenceTests(unittest.TestCase):
    """Exercise the real external catalog and existing Contracts comparator."""

    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        project = prepare(Path(tmp.name) / 'candidate')
        cls.knowledge = Graph()
        for path in (project / 'owl').glob('*.ttl'):
            cls.knowledge.parse(path)
        for name in ('crypto-security.ttl', 'context-types.ttl'):
            cls.knowledge.parse(project / 'normative' / name)
        cls.snapshot = load_semantics(ROOT / 'ontologies/security/evaluation/manifest.yaml')

    def analyze(self, graph):
        return analyze_paths(graph, self.knowledge, self.snapshot, X.P)

    @staticmethod
    def selected(result, outcome='TRUE'):
        return next(p['functionalUse'] for p in result['paths']
                    if p['branches'][0]['outcome'] == outcome)

    def test_ideal_chain(self):
        result = self.analyze(fixture())
        a, b = self.selected(result), self.selected(result, 'FALSE')
        self.assertTrue(result['topologyComplete'])
        self.assertEqual(a['runtimeEffectState'], 'unknown')
        self.assertTrue(all(c['completion'] == 'unknown' for c in a['calls']))
        pa, pb = a['hypothesis']['payload'], b['hypothesis']['payload']
        self.assertEqual(len(pa['securityEvidence']), 1)
        self.assertEqual(len(pa['effectRemovals']), 1)
        effect, removal = pa['securityEvidence'][0], pa['effectRemovals'][0]
        self.assertEqual(effect['origin']['entity'], str(X.FC))
        self.assertEqual(removal['originEvidence'], effect['id'])
        self.assertEqual(removal['occurrence']['operation'], str(X.FD))
        self.assertEqual(removal['target'], str(X.Recovered))
        self.assertFalse(pb['securityEvidence'])
        self.assertFalse(pb['effectRemovals'])
        self.assertFalse(pa['goalEvaluations'])
        self.assertFalse(pb['goalEvaluations'])
        for p in result['paths']:
            self.assertEqual(p['invokedProcessEffects'], 'unknown')
            self.assertFalse(p['analysis']['payload']['idealEffects'])
            self.assertFalse(p['analysis']['payload']['effectRemovals'])

    def test_no_precedence(self):
        graph = fixture()
        graph.remove((X.F1, D.mustPrecede, X.F2))
        a = self.selected(self.analyze(graph))['hypothesis']
        self.assertFalse(a['payload']['effectRemovals'])
        self.assertTrue(a['payload']['securityEvidence'])
        self.assertTrue(any(i['rule'] == 'SEC-R5' for i in a['issues']))
        self.assertNotIn([[str(X.F1), 'output', str(X.Ciphertext)],
                          [str(X.F2), 'input', str(X.Ciphertext)]], a['occurrenceEdges'])

    def test_no_data_correspondence(self):
        graph = fixture()
        graph.set((X.F2, D.hasOutputContract, X.AlternativeOutput))
        a = self.selected(self.analyze(graph))['hypothesis']
        self.assertFalse(a['payload']['effectRemovals'])
        self.assertTrue(a['payload']['securityEvidence'])

    def test_inverse_in_wrong_branch(self):
        graph = fixture()
        graph.set((X.S2, D.hasNextStep, X.End))
        graph.set((X.SB, D.hasNextStep, X.SD))
        result = self.analyze(graph)
        self.assertTrue(result['modelAnalysis']['payload']['effectRemovals'])
        a, b = self.selected(result), self.selected(result, 'FALSE')
        self.assertFalse(a['hypothesis']['payload']['effectRemovals'])
        self.assertFalse(b['hypothesis']['payload']['effectRemovals'])
        self.assertTrue(any(i['rule'] == 'SEC-R5' for i in b['hypothesis']['issues']))

    def test_common_encryption(self):
        graph = fixture()
        graph.set((X.P, P.hasInitialStep, X.SC))
        graph.set((X.SC, D.hasNextStep, X.Choice))
        graph.set((X.Choice, P.hasTrueNextStep, X.S1))
        result = self.analyze(graph)
        a, b = self.selected(result), self.selected(result, 'FALSE')
        self.assertEqual(len(a['hypothesis']['payload']['effectRemovals']), 1)
        self.assertEqual(len(b['hypothesis']['payload']['securityEvidence']), 1)
        self.assertEqual(b['hypothesis']['payload']['securityEvidence'][0]['target'],
                         str(X.Ciphertext))
        self.assertFalse(b['hypothesis']['payload']['effectRemovals'])
        self.assertEqual(b['runtimeEffectState'], 'unknown')

    def test_repeated_and_multiple(self):
        for target in ('repeat', 'multiple', 'missing'):
            with self.subTest(target=target):
                graph = fixture()
                if target == 'repeat':
                    graph.set((X.S1, P.invokesProcess, X.PC))
                elif target == 'multiple':
                    graph.add((X.PC, D.realizesFunction, X.FA))
                else:
                    graph.remove((X.P1, D.realizesFunction, None))
                a = self.selected(self.analyze(graph))
                self.assertIsNone(a['hypothesis'])
                self.assertIn('non-unique-functional-occurrences', a['limitations'])
                self.assertEqual(len(a['calls']), 4)

    def test_order_alignment(self):
        graph = fixture()
        graph.add((X.F2, D.mustPrecede, X.FC))
        a = self.selected(self.analyze(graph))
        self.assertIsNone(a['hypothesis'])
        self.assertIn('functional-precedence-not-aligned-with-call-order', a['limitations'])

    def test_incomplete(self):
        graph = fixture()
        graph.remove((X.S1, D.hasNextStep, None))
        result = self.analyze(graph)
        a = self.selected(result)
        self.assertIsNone(a['hypothesis'])
        self.assertTrue(a['calls'])
        self.assertIn('incomplete-or-residual-path', a['limitations'])
        self.assertFalse(result['topologyComplete'])

    def test_derived_coverage_reference(self):
        graph = fixture()
        graph.add((X.Ciphertext, D.hasSubContractElement, X.Enclosed))
        graph.add((X.Enclosed, RDF.type, D.ContractElement))
        a = self.selected(self.analyze(graph))
        rows = a['hypothesis']['payload']['securityEvidence']
        self.assertTrue(any(r['kind'] == 'derivedCoverage' for r in rows))
        self.assertEqual(set(a['calls'][0]['interfaces'][0]['expectedEvidenceIds']),
                         {r['id'] for r in rows})

    def test_distinct_derived_representation(self):
        """A new derived identity does not automatically inherit FC's effect."""
        graph = fixture()
        graph.set((X.P, P.hasInitialStep, X.SC))
        graph.set((X.SC, D.hasNextStep, X.Choice))
        graph.set((X.Choice, P.hasTrueNextStep, X.S1))
        graph.add((X.FC, D.mustPrecede, X.FA))
        graph.set((X.FA, D.hasInputContract, X.Cipher))
        graph.set((X.FA, D.hasOutputContract, X.Cipher))
        graph.set((X.FB, D.hasInputContract, X.Cipher))
        graph.set((X.AlternativePlain, D.isDerivedFrom, X.Ciphertext))
        b = self.selected(self.analyze(graph), 'FALSE')['hypothesis']['payload']
        self.assertEqual({r['target'] for r in b['securityEvidence']},
                         {str(X.Ciphertext)})
        self.assertFalse(b['effectRemovals'])

    def test_two_realizations_of_one_function(self):
        """Separate processes can realize the same function in alternatives."""
        graph = fixture()
        graph.set((X.PA, D.realizesFunction, X.FC))
        result = self.analyze(graph)
        a, b = self.selected(result), self.selected(result, 'FALSE')
        self.assertNotEqual(a['calls'][0]['process'], b['calls'][0]['process'])
        self.assertEqual(a['calls'][0]['functions'], b['calls'][0]['functions'])
        self.assertEqual(a['calls'][0]['interfaces'][0]['expectedEvidenceIds'],
                         b['calls'][0]['interfaces'][0]['expectedEvidenceIds'])
        self.assertTrue(a['hypothesis']['payload']['effectRemovals'])
        self.assertFalse(b['hypothesis']['payload']['effectRemovals'])

    def test_generic_specialist(self):
        """The same path logic works with external non-crypto semantics."""
        alt = Namespace('urn:ddta:review:other:')
        graph = fixture()
        for predicate, replacements in ((D.hasFunctionType, {
                C.Encryption: alt.Apply, C.Decryption: alt.Undo}),
                (D.hasContentType, {C.Plaintext: alt.SourceType,
                                    C.Ciphertext: alt.ResultType,
                                    C.CryptographicKey: alt.AuxiliaryType})):
            for subject, value in list(graph.subject_objects(predicate)):
                if value in replacements:
                    graph.set((subject, predicate, replacements[value]))
        knowledge = Graph()
        knowledge += self.knowledge
        knowledge.parse(ROOT / 'examples/extension/OTHER_KNOWLEDGE.ttl')
        result = analyze_paths(graph, knowledge, self.snapshot, X.P)
        a, b = self.selected(result), self.selected(result, 'FALSE')
        payload = a['hypothesis']['payload']
        self.assertEqual(payload['securityEvidence'][0]['goal'], str(alt.Goal))
        self.assertEqual(payload['effectRemovals'][0]['effect'], str(alt.Effect))
        self.assertFalse(b['hypothesis']['payload']['securityEvidence'])

    def test_unrelated_functions_not_imported(self):
        """Even a valid global effect from a different system stays global."""
        graph = fixture()
        graph.parse(ROOT / 'examples/plate-gate/02_ENCRYPTED.ttl')
        result = self.analyze(graph)
        self.assertEqual(len(result['modelAnalysis']['payload']['effectRemovals']), 2)
        a = self.selected(result)['hypothesis']['payload']
        self.assertEqual(len(a['effectRemovals']), 1)
        self.assertEqual(a['effectRemovals'][0]['origin']['entity'], str(X.FC))

    def test_determinism(self):
        graph = fixture()
        before = set(graph), set(self.knowledge)
        self.assertEqual(self.analyze(graph), self.analyze(graph))
        self.assertEqual(before, (set(graph), set(self.knowledge)))


if __name__ == '__main__':
    unittest.main(verbosity=2)
