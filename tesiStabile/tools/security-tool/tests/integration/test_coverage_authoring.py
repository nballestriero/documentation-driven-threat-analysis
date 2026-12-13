"""SEC-07/SEC-EXT-09: specialist coverage authoring acceptance."""
from __future__ import annotations

import unittest
from rdflib import Graph, Literal, RDF, URIRef
import test_se03 as baseline
from ddta_security.specialist import S, validate_knowledge, validate_project


class CoverageAuthoringTests(unittest.TestCase):
    """Check declarations without asserting operational coverage support."""

    @classmethod
    def setUpClass(cls) -> None:
        """Generate the candidate ontology using the existing pipeline."""
        baseline.InterpreterTests.setUpClass()
        cls.addClassCleanup(baseline.InterpreterTests.doClassCleanups)
        cls.project = baseline.InterpreterTests.project

    def fixture(self) -> Graph:
        """Load asserted ontologies and independent specialist knowledge."""
        graph = Graph()
        for name in ('core', 'process', 'data', 'security'):
            graph.parse(self.project / 'owl' / (name + '.ttl'))
        graph.parse(baseline.ROOT / 'examples/security/extension/OTHER_KNOWLEDGE.ttl')
        return graph

    def test_vocabulary(self) -> None:
        """SEC-07: generated ontology contains both initial modes."""
        graph = self.fixture()
        for mode in (S.TargetOnly, S.IncludedDescendants):
            self.assertIn((mode, RDF.type, S.CoverageSemantics), graph)

    def test_optional(self) -> None:
        """SEC-EXT-09: old overlays remain valid without a coverage mode."""
        self.assertEqual(validate_knowledge(self.fixture()), [])

    def test_modes(self) -> None:
        """Both modes are admissible without CRYPTOGRAPHY."""
        graph = self.fixture()
        effect = next(graph.subjects(RDF.type, S.SecurityEffect))
        for mode in (S.TargetOnly, S.IncludedDescendants):
            graph.set((effect, S.hasCoverageSemantics, mode))
            self.assertEqual(validate_knowledge(graph), [])

    def test_multiple(self) -> None:
        """Multiple modes on the same effect are not silently selected."""
        graph = self.fixture()
        effect = next(graph.subjects(RDF.type, S.SecurityEffect))
        for mode in (S.TargetOnly, S.IncludedDescendants):
            graph.add((effect, S.hasCoverageSemantics, mode))
        self.assertIn('SEC-EXT-09', {x['code'] for x in validate_knowledge(graph)})

    def test_invalid_mode(self) -> None:
        """An undeclared mode or literal is rejected."""
        graph = self.fixture()
        effect = next(graph.subjects(RDF.type, S.SecurityEffect))
        for mode in (URIRef('urn:test:unknown'), Literal(True)):
            graph.set((effect, S.hasCoverageSemantics, mode))
            self.assertIn('SEC-EXT-09', {x['code'] for x in validate_knowledge(graph)})

    def test_extensible_vocabulary(self) -> None:
        """A newly declared mode is valid knowledge, not executable semantics."""
        graph = self.fixture()
        effect = next(graph.subjects(RDF.type, S.SecurityEffect))
        mode = URIRef('urn:test:future-mode')
        graph.add((mode, RDF.type, S.CoverageSemantics))
        graph.add((effect, S.hasCoverageSemantics, mode))
        self.assertEqual(validate_knowledge(graph), [])

    def test_project_declaration(self) -> None:
        """The project cannot declare specialist coverage semantics."""
        knowledge = self.fixture()
        project = Graph()
        project.add((URIRef('urn:test:subject'), S.hasCoverageSemantics,
                     S.IncludedDescendants))
        self.assertIn('SEC-EXT-07', {x['code'] for x in
                                     validate_project(project, project, knowledge)})

    def test_wrong_subject(self) -> None:
        """A mode cannot be attached directly to a functional type."""
        graph = self.fixture()
        graph.add((URIRef('urn:test:function-type'), S.hasCoverageSemantics,
                   S.TargetOnly))
        self.assertIn('SEC-EXT-01', {x['code'] for x in validate_knowledge(graph)})


if __name__ == '__main__':
    unittest.main(verbosity=2)
