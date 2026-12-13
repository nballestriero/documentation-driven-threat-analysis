"""SE-06B: negative authoring checks for SEC-EXT-01 through SEC-EXT-05."""
from __future__ import annotations

import unittest
from rdflib import BNode, Graph, Literal, Namespace, RDF
import test_se03 as baseline
from ddta_security.specialist import D, S, validate_knowledge

ALT = Namespace('urn:ddta:review:other:')


class SpecialistTests(unittest.TestCase):
    """Verify isolated mutations of the existing non-crypto fixture."""

    @classmethod
    def setUpClass(cls) -> None:
        """Prepare the generated candidate vocabulary."""
        baseline.InterpreterTests.setUpClass()
        cls.addClassCleanup(baseline.InterpreterTests.doClassCleanups)

    def fixture(self) -> Graph:
        """Return a conforming asserted graph, without CRYPTOGRAPHY."""
        graph = Graph()
        for name in ('core', 'process', 'data', 'security'):
            graph.parse(baseline.InterpreterTests.project / 'owl' / (name + '.ttl'))
        graph.parse(baseline.ROOT / 'examples/security/extension/OTHER_KNOWLEDGE.ttl')
        self.assertEqual(validate_knowledge(graph), [])
        return graph

    def reject(self, graph: Graph, code: str, subject: str) -> None:
        """Assert a specific violation without graph mutation.

        Args:
            graph: Mutated asserted fixture.
            code: Expected SEC-EXT rule identifier.
            subject: Expected subject IRI or blank-node identifier.
        """
        before = set(graph)
        issues = validate_knowledge(graph)
        self.assertIn((code, str(subject)),
                      {(row['code'], row['subject']) for row in issues})
        self.assertEqual(issues, validate_knowledge(graph))
        self.assertEqual(before, set(graph))

    def test_effect_identity(self) -> None:
        """SEC-EXT-01 rejects effects without stable IRIs."""
        graph = self.fixture()
        effect = BNode()
        graph.add((effect, RDF.type, S.SecurityEffect))
        self.reject(graph, 'SEC-EXT-01', str(effect))

    def test_effect_fields(self) -> None:
        """SEC-EXT-01 rejects misplaced fields and unknown predicates."""
        for predicate, value in ((S.hasGoal, ALT.Goal),
                                 (S.referenceTarget, ALT.Result),
                                 (S.unknownRelation, ALT.Goal)):
            with self.subTest(predicate=predicate):
                graph = self.fixture()
                graph.add((ALT.Apply, predicate, value))
                self.reject(graph, 'SEC-EXT-01', str(ALT.Apply))

    def test_goal_cardinality(self) -> None:
        """SEC-EXT-02 rejects missing, multiple, undeclared and literal goals."""
        for value in (None, ALT.Other, ALT.Unknown, Literal('goal')):
            with self.subTest(value=value):
                graph = self.fixture()
                if value == ALT.Other:
                    graph.add((value, RDF.type, S.SecurityGoal))
                    graph.add((ALT.Effect, S.hasGoal, value))
                else:
                    graph.remove((ALT.Effect, S.hasGoal, None))
                    if value is not None:
                        graph.add((ALT.Effect, S.hasGoal, value))
                self.reject(graph, 'SEC-EXT-02', str(ALT.Effect))

    def test_target_cardinality(self) -> None:
        """SEC-EXT-03 rejects missing, multiple and invalid targets."""
        for value in (None, ALT.Output, ALT.Unknown, Literal('target')):
            with self.subTest(value=value):
                graph = self.fixture()
                if value != ALT.Output:
                    graph.remove((ALT.Effect, S.referenceTarget, None))
                if value is not None:
                    graph.add((ALT.Effect, S.referenceTarget, value))
                self.reject(graph, 'SEC-EXT-03', str(ALT.Effect))

    def test_input_only_target(self) -> None:
        """SEC-EXT-03 rejects an element belonging exclusively to input."""
        graph = self.fixture()
        graph.remove((ALT.Output, D.hasContractElement, ALT.Result))
        graph.add((ALT.Input, RDF.type, D.Contract))
        graph.add((ALT.Input, D.hasContractElement, ALT.Result))
        graph.add((ALT.Apply, D.hasReferenceInputContract, ALT.Input))
        self.reject(graph, 'SEC-EXT-03', str(ALT.Apply))

    def test_ambiguous_and_cyclic_target(self) -> None:
        """SEC-EXT-03 rejects repeated occurrences and recursive composition."""
        graph = self.fixture()
        graph.add((ALT.Output, D.hasContractElement, ALT.Parent))
        graph.add((ALT.Parent, D.hasSubContractElement, ALT.Result))
        self.reject(graph, 'SEC-EXT-03', str(ALT.Apply))
        graph = self.fixture()
        graph.add((ALT.Result, D.hasSubContractElement, ALT.Result))
        self.reject(graph, 'SEC-EXT-03', str(ALT.Apply))

    def test_function_type_and_effect(self) -> None:
        """SEC-EXT-04 rejects undeclared endpoints and orphan effects."""
        graph = self.fixture()
        graph.add((ALT.Unknown, S.appliesEffect, ALT.Effect))
        self.reject(graph, 'SEC-EXT-04', str(ALT.Unknown))
        graph = self.fixture()
        graph.add((ALT.Apply, S.appliesEffect, ALT.Unknown))
        self.reject(graph, 'SEC-EXT-04', str(ALT.Apply))
        graph = self.fixture()
        graph.remove((ALT.Apply, S.appliesEffect, ALT.Effect))
        self.reject(graph, 'SEC-EXT-04', str(ALT.Effect))

    def test_inverse(self) -> None:
        """SEC-EXT-05 requires declared inverse compatibility."""
        graph = self.fixture()
        graph.remove((ALT.Undo, D.isInverseFunctionOf, ALT.Apply))
        self.reject(graph, 'SEC-EXT-05', str(ALT.Undo))

    def test_inherited_references_and_inverse(self) -> None:
        """SEC-EXT-03/05 accept inherited declarations without crypto."""
        graph = self.fixture()
        graph.remove((ALT.Apply, S.appliesEffect, ALT.Effect))
        graph.add((ALT.Child, RDF.type, D.FunctionType))
        graph.add((ALT.Child, D.specializesFunctionType, ALT.Apply))
        graph.add((ALT.Child, S.appliesEffect, ALT.Effect))
        self.assertEqual(validate_knowledge(graph), [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
