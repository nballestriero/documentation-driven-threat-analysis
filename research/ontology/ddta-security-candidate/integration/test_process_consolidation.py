"""Conservative profile boundaries, DDTA_PROCESS.md §§7.2, 9.1–9.2."""
import unittest

from rdflib import Literal
from test_se033 import D, P, X, enumerate_paths
import test_se033 as fixtures
from test_se035a import fixture as group_fixture


class ConsolidationTests(unittest.TestCase):
    """Check that unsupported semantics cannot appear as complete paths."""

    def linear(self):
        """Return a three-step process with an explicit end."""
        graph = fixtures.PathTests().fixture()
        fixtures.PathTests.edge(graph, X.A, X.B)
        fixtures.PathTests.edge(graph, X.B, X.Z)
        return graph

    def check_boundary(self, graph, reason):
        """Assert a conservative stop and an unchanged source graph."""
        before = set(graph)
        result = enumerate_paths(graph, X.Process)
        self.assertFalse(result.complete)
        self.assertEqual(len(result.paths), 1)
        self.assertEqual(result.paths[0].status, 'incomplete')
        self.assertEqual(result.paths[0].reason, reason)
        self.assertEqual(before, set(graph))

    def test_wait(self):
        """WAIT is not an unconditional transition (PROCESS §7.2)."""
        graph = self.linear()
        fixtures.PathTests.control(graph, X.B, 'WAIT')
        graph.add((X.B, P.evaluatesCondition, X.Criterion))
        self.check_boundary(graph, 'wait-continuation-unsupported')

    def test_end_branch(self):
        """END_BRANCH does not terminate the entire process (§7.2)."""
        graph = self.linear()
        fixtures.PathTests.control(graph, X.B, 'END_BRANCH')
        graph.remove((X.B, D.hasNextStep, X.Z))
        self.check_boundary(graph, 'branch-termination-unsupported')

    def test_end_process_successor(self):
        """An end with an outgoing edge must not become a complete path."""
        graph = self.linear()
        graph.add((X.Z, D.hasNextStep, X.A))
        self.check_boundary(graph, 'end-process-with-successor-unsupported')

    def test_condition_outside_decision(self):
        """Do not discard a condition on an unsupported control context."""
        graph = self.linear()
        fixtures.PathTests.control(graph, X.B, 'XOR_MERGE')
        graph.add((X.B, P.evaluatesCondition, X.Criterion))
        self.check_boundary(graph, 'condition-context-unsupported')

    def test_group_condition(self):
        """A compound control with an extra criterion is not simplified."""
        graph = group_fixture()
        graph.add((X.A, P.evaluatesCondition, X.Criterion))
        self.check_boundary(graph, 'condition-context-unsupported')

    def test_completion_outside_group(self):
        """Completion declarations require a supported compound context."""
        for predicate, value in ((P.joinPolicy, Literal('ALL')),
                                 (P.requiredCount, Literal(1)),
                                 (P.completionCriterion, Literal('SUCCESS')),
                                 (P.hasParticipantStep, X.Z)):
            with self.subTest(predicate=predicate):
                graph = self.linear()
                graph.add((X.B, predicate, value))
                self.check_boundary(graph, 'completion-context-unsupported')

    def test_participant_metadata(self):
        """An ordinary member with control metadata is not silently flattened."""
        for predicate, value in ((P.evaluatesCondition, X.Criterion),
                                 (P.joinPolicy, Literal('ANY'))):
            with self.subTest(predicate=predicate):
                graph = group_fixture()
                graph.add((X.B, predicate, value))
                self.check_boundary(graph, 'complex-participant-unsupported')

    def test_independent_entries(self):
        """Independent starts are legal but not a choice (§9.1)."""
        graph = self.linear()
        graph.add((X.Process, P.hasInitialStep, X.B))
        result = enumerate_paths(graph, X.Process)
        self.assertFalse(result.complete)
        self.assertFalse(result.paths)
        self.assertIn('multiple-independent-entries-unsupported', result.issues)


if __name__ == '__main__':
    unittest.main(verbosity=2)
