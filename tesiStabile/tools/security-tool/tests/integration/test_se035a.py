"""SE-03.5a: isolated full-completion groups, PROCESS §7.2."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from rdflib import Graph, Literal, RDF
from test_se033 import X, D, P, enumerate_paths


def fixture(names='BC'):
    """Construct an explicit full-completion block with ordinary members."""
    graph = Graph()
    graph.add((X.Process, RDF.type, D.Process))
    graph.add((X.Process, P.hasInitialStep, X.A))
    for name in 'AZ' + names:
        graph.add((X.Process, D.hasStep, X[name]))
        graph.add((X[name], RDF.type, D.ProcessStep))
    for node, kind in ((X.A, 'CONCURRENT_SPLIT'), (X.Z, 'END_PROCESS')):
        graph.add((node, RDF.type, P.ControlNode))
        graph.add((node, P.controlKind, Literal(kind)))
    for name in names:
        graph.add((X.A, P.hasParticipantStep, X[name]))
    graph.add((X.A, D.hasNextStep, X.Z))
    graph.add((X.A, P.joinPolicy, Literal('ALL')))
    graph.add((X.A, P.completionCriterion, Literal('SUCCESS')))
    return graph


class GroupTests(unittest.TestCase):
    """Verify enumeration, limitations and preservation of RDF semantics."""

    def test_all(self):
        graph = fixture()
        before = set(graph)
        result = enumerate_paths(graph, X.Process)
        self.assertTrue(result.complete)
        self.assertEqual({p.steps for p in result.paths}, {
            tuple(map(str, (X.A, X.B, X.C, X.Z))),
            tuple(map(str, (X.A, X.C, X.B, X.Z)))})
        self.assertTrue(all(not p.branches for p in result.paths))
        self.assertEqual(set(graph), before)
        self.assertEqual(result, enumerate_paths(graph, X.Process))

    def test_three(self):
        result = enumerate_paths(fixture('BCD'), X.Process)
        self.assertTrue(result.complete)
        self.assertEqual(len(result.paths), 6)
        self.assertEqual(len({p.id for p in result.paths}), 6)

    def test_full_threshold(self):
        graph = fixture()
        graph.set((X.A, P.joinPolicy, Literal('N_OF_M')))
        graph.add((X.A, P.requiredCount, Literal(2)))
        result = enumerate_paths(graph, X.Process)
        self.assertTrue(result.complete)
        self.assertEqual(len(result.paths), 2)
        self.assertEqual(result.paths[0].completions[0].policy, 'N_OF_M')

    def test_partial(self):
        graph = fixture()
        graph.set((X.A, P.joinPolicy, Literal('N_OF_M')))
        graph.add((X.A, P.requiredCount, Literal(1)))
        result = enumerate_paths(graph, X.Process)
        self.assertTrue(result.complete)
        self.assertEqual(len(result.paths), 4)

    def test_any(self):
        graph = fixture()
        graph.set((X.A, P.joinPolicy, Literal('ANY')))
        self.assertTrue(enumerate_paths(graph, X.Process).complete)

    def test_criterion(self):
        graph = fixture()
        first = enumerate_paths(graph, X.Process)
        graph.set((X.A, P.completionCriterion, Literal('TERMINATED')))
        second = enumerate_paths(graph, X.Process)
        self.assertEqual(second.paths[0].completions[0].criterion, 'TERMINATED')
        self.assertNotEqual(first.paths[0].id, second.paths[0].id)

    def test_invalid_count(self):
        graph = fixture()
        graph.add((X.A, P.requiredCount, Literal(2)))
        self.assertEqual(enumerate_paths(graph, X.Process).paths[0].reason,
                         'invalid-completion-count')

    def test_participant_link(self):
        graph = fixture()
        graph.add((X.B, D.hasNextStep, X.C))
        self.assertEqual(enumerate_paths(graph, X.Process).paths[0].reason,
                         'participant-control-links-unsupported')

    def test_invoked_participant(self):
        graph = fixture()
        graph.add((X.B, P.invokesProcess, X.Other))
        self.assertEqual(enumerate_paths(graph, X.Process).paths[0].reason,
                         'complex-participant-unsupported')

    def test_outside_participant(self):
        graph = fixture()
        graph.add((X.A, P.hasParticipantStep, X.Other))
        self.assertEqual(enumerate_paths(graph, X.Process).paths[0].reason,
                         'invalid-participant-membership')

    def test_scoped_projection(self):
        from test_se034 import _scoped_view
        graph = fixture()
        for path in enumerate_paths(graph, X.Process).paths:
            projected = _scoped_view(graph, X.Process, path)
            self.assertEqual(set(projected.triples((None, D.hasNextStep, None))),
                             {(X.A, D.hasNextStep, X.Z)})
            self.assertEqual(set(projected.objects(X.A, P.hasParticipantStep)),
                             {X.B, X.C})


class GroupIntegrationTests(unittest.TestCase):
    """Use actual SECURITY rules without manufacturing data succession."""

    def test_both_accesses(self):
        """Each order includes both stores but no invented inter-step edge."""
        from test_se034 import ROOT, X as case
        from test_se034 import analyze_paths, load_semantics, prepare
        with TemporaryDirectory() as temp:
            project = prepare(Path(temp) / 'candidate')
            knowledge = Graph()
            for path in (project / 'owl').glob('*.ttl'):
                knowledge.parse(path)
            for name in ('crypto-security.ttl', 'context-types.ttl'):
                knowledge.parse(project / 'normative' / name)
            knowledge.parse(ROOT / 'examples/security/paths/ISOLATED_ALTERNATIVES_KNOWLEDGE.ttl')
            graph = Graph().parse(ROOT / 'examples/security/paths/UNORDERED_ALL.ttl')
            snapshot = load_semantics(ROOT / 'ontologies/security/evaluation/manifest.yaml')
            before = set(graph)
            result = analyze_paths(graph, knowledge, snapshot, case.Process)
            self.assertTrue(result['topologyComplete'])
            self.assertEqual(len(result['paths']), 2)
            for record in result['paths']:
                self.assertEqual(record['feasibility'], 'unknown')
                self.assertEqual(record['completions'][0]['criterion'], 'SUCCESS')
                analysis = record['analysis']
                self.assertEqual({e['target'] for e in analysis['payload']['securityEvidence']},
                                 {str(case[name]) for name in ('StoreB', 'ContentB',
                                                               'StoreC', 'ContentC')})
                self.assertEqual(len(analysis['occurrenceEdges']), 2)
                self.assertTrue(all(source[1] == 'stored' and target[1] == 'output'
                                    for source, target in analysis['occurrenceEdges']))
                self.assertFalse(analysis['payload']['goalEvaluations'])
            self.assertEqual(set(graph), before)


if __name__ == '__main__':
    unittest.main(verbosity=2)
