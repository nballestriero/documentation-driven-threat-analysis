"""SE-03.5b acceptance tests: minimum eligibility, PROCESS §7.2."""
from itertools import permutations
import unittest

from rdflib import Graph, Literal
from test_se035a import fixture, X, D, P, enumerate_paths


def threshold(names: str, minimum: int | None = None) -> Graph:
    """Build ANY (no minimum argument) or explicit N_OF_M fixture."""
    graph = fixture(names)
    graph.set((X.A, P.joinPolicy, Literal('ANY' if minimum is None else 'N_OF_M')))
    if minimum is not None:
        graph.add((X.A, P.requiredCount, Literal(minimum)))
    return graph


class ThresholdTests(unittest.TestCase):
    """Check complete enumeration of eligibility hypotheses, not executions."""

    def test_two_of_three(self):
        """Include all ordered sets of two or three eligible participants."""
        result = enumerate_paths(threshold('BCD', 2), X.Process)
        self.assertTrue(result.complete)
        expected = {tuple(str(X[n]) for n in order)
                    for size in (2, 3) for order in permutations('BCD', size)}
        self.assertEqual({p.steps[1:-1] for p in result.paths}, expected)
        self.assertEqual(len(result.paths), 12)
        self.assertEqual(len({p.id for p in result.paths}), 12)

    def test_any(self):
        """ANY permits one or more eligible members, not XOR."""
        result = enumerate_paths(threshold('BCD'), X.Process)
        self.assertTrue(result.complete)
        self.assertEqual(len(result.paths), 15)
        self.assertEqual({len(p.completions[0].eligible) for p in result.paths}, {1, 2, 3})

    def test_residual(self):
        """Keep original membership and the unknown residual separately."""
        for path in enumerate_paths(threshold('BCD', 2), X.Process).paths:
            completion = path.completions[0]
            self.assertEqual(completion.minimum, 2)
            self.assertEqual(set(completion.participants), {str(X[n]) for n in 'BCD'})
            self.assertEqual(set(completion.eligible), set(path.steps[1:-1]))
            self.assertEqual(set(completion.undetermined),
                             set(completion.participants) - set(completion.eligible))
            self.assertFalse(path.branches)

    def test_invalid_thresholds(self):
        """Reject invalid counts, including counts on ANY."""
        for value in (0, 4, -1, True):
            result = enumerate_paths(threshold('BCD', value), X.Process)
            self.assertFalse(result.complete)
            self.assertEqual(result.paths[0].reason, 'invalid-completion-count')
        graph = threshold('BC')
        graph.add((X.A, P.requiredCount, Literal(1)))
        self.assertFalse(enumerate_paths(graph, X.Process).complete)

    def test_criterion(self):
        """TERMINATED is not silently treated as SUCCESS."""
        graph = threshold('BC')
        graph.set((X.A, P.completionCriterion, Literal('TERMINATED')))
        result = enumerate_paths(graph, X.Process)
        self.assertTrue(all(p.completions[0].criterion == 'TERMINATED' for p in result.paths))

    def test_threshold_identity(self):
        """Same steps with a different threshold retain distinct identities."""
        one = enumerate_paths(threshold('BCD', 1), X.Process)
        two = enumerate_paths(threshold('BCD', 2), X.Process)
        self.assertFalse({p.id for p in one.paths} & {p.id for p in two.paths})

    def test_immutable(self):
        """Enumeration is deterministic and leaves the graph untouched."""
        graph = threshold('BCD', 2)
        before = set(graph)
        self.assertEqual(enumerate_paths(graph, X.Process), enumerate_paths(graph, X.Process))
        self.assertEqual(set(graph), before)

    def test_projection(self):
        """Preserve continuation without asserting a reduced group or data edge."""
        from test_se034 import _scoped_view
        graph = threshold('BCD', 2)
        for path in enumerate_paths(graph, X.Process).paths:
            scoped = _scoped_view(graph, X.Process, path)
            self.assertEqual(set(scoped.triples((None, D.hasNextStep, None))),
                             {(X.A, D.hasNextStep, X.Z)})
            if path.completions[0].undetermined:
                for predicate in (P.hasParticipantStep, P.requiredCount,
                                  P.joinPolicy, P.completionCriterion):
                    self.assertFalse(list(scoped.objects(X.A, predicate)))

    def test_complex_residual(self):
        """A complex participant cannot be hidden by choosing another member."""
        graph = threshold('BC')
        graph.add((X.C, P.invokesProcess, X.Other))
        self.assertFalse(enumerate_paths(graph, X.Process).complete)


class IntegrationTests(unittest.TestCase):
    """Actual SECURITY rule execution on an isolated eligibility projection."""

    def test_partial_evidence(self):
        """Unknown residual evidence is not credited to the selected hypothesis."""
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from test_se034 import ROOT, X as case, analyze_paths, load_semantics, prepare
        with TemporaryDirectory() as temp:
            project = prepare(Path(temp) / 'candidate')
            knowledge = Graph()
            for path in (project / 'owl').glob('*.ttl'):
                knowledge.parse(path)
            for name in ('crypto-security.ttl', 'context-types.ttl'):
                knowledge.parse(project / 'normative' / name)
            knowledge.parse(ROOT / 'examples/security/paths/ISOLATED_ALTERNATIVES_KNOWLEDGE.ttl')
            snapshot = load_semantics(ROOT / 'ontologies/security/evaluation/manifest.yaml')
            graph = Graph().parse(ROOT / 'examples/security/paths/UNORDERED_ANY.ttl')
            before = set(graph)
            result = analyze_paths(graph, knowledge, snapshot, case.Process)
            self.assertTrue(result['topologyComplete'])
            self.assertEqual(len(result['paths']), 4)
            for path in result['paths']:
                completion = path['completions'][0]
                eligible = {x.rsplit(':', 1)[-1] for x in completion['eligible']}
                analysis = path['analysis']
                self.assertEqual({e['target'] for e in analysis['payload']['securityEvidence']},
                                 {str(case[prefix + n]) for n in eligible
                                  for prefix in ('Store', 'Content')})
                self.assertEqual(len(analysis['occurrenceEdges']), len(eligible))
                self.assertFalse(analysis['payload']['goalEvaluations'])
                if completion['undetermined']:
                    self.assertEqual(path['residualParticipantState'], 'unknown')
                    self.assertEqual(path['analysisScope'], 'eligible-participants-and-continuation-only')
            self.assertEqual(set(graph), before)


if __name__ == '__main__':
    unittest.main(verbosity=2)
