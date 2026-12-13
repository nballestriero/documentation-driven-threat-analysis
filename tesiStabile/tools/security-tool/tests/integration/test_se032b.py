"""SEC-R5: whole-contract removal and explicit provenance regression tests."""
from copy import deepcopy
import unittest
from rdflib import RDF
import test_coverage_execution as coverage
from test_se032 import ALT, EX
from ddta_security.interpreter import analyze
from ddta_security.semantics import validate_payload

D, S = coverage.D, coverage.S


class WholeContractTests(unittest.TestCase):
    """Keep contract identity, explicit transformation and effect origin distinct."""

    @classmethod
    def setUpClass(cls) -> None:
        """Reuse the independent specialist fixture and captured catalog."""
        coverage.CoverageExecutionTests.setUpClass()
        cls.addClassCleanup(coverage.CoverageExecutionTests.doClassCleanups)
        cls.snapshot = coverage.CoverageExecutionTests.snapshot

    def fixture(self):
        """Document a complete inverse over the same transmitted contract."""
        graph, knowledge = coverage.CoverageExecutionTests().fixture(target=ALT.Output)
        graph.remove((EX.RestorePlateImage, D.hasInputContract, EX.DecryptionInput))
        graph.add((EX.RestorePlateImage, D.hasInputContract, EX.PlateTransitContract))
        graph.remove((EX.RecoveredPlateContract, D.hasContractElement, EX.RecoveredPlateImage))
        graph.add((EX.RecoveredPlateContract, D.hasContractElement, EX.RecoveredEnvelope))
        for parent, child in [(EX.RecoveredEnvelope, EX.RecoveredBody),
                              (EX.RecoveredEnvelope, EX.RecoveredHeader),
                              (EX.RecoveredBody, EX.RecoveredPlateImage)]:
            graph.add((parent, D.hasSubContractElement, child))
        for target, source in [(EX.RecoveredEnvelope, EX.Envelope),
                               (EX.RecoveredBody, EX.Body),
                               (EX.RecoveredHeader, EX.Header),
                               (EX.RecoveredPlateImage, EX.PlateTransitPayload)]:
            graph.add((target, RDF.type, D.ContractElement))
            graph.set((target, D.isDerivedFrom, source))
        return graph, knowledge

    def test_complete(self):
        """One whole removal references its historical direct protection."""
        graph, knowledge = self.fixture()
        before = set(graph), set(knowledge)
        result = analyze(graph, knowledge, self.snapshot)
        rows = result.payload['effectRemovals']
        self.assertEqual(len(rows), 1, result)
        row = rows[0]
        self.assertEqual(row['target'], str(EX.RecoveredPlateContract))
        self.assertEqual(row['inputTarget'], str(EX.PlateTransitContract))
        evidence = result.payload['securityEvidence']
        direct = next(r for r in evidence if r['kind']=='representationProtection')
        self.assertEqual(row['originEvidence'], direct['id'])
        self.assertEqual(len(evidence), 5)
        self.assertEqual({r['originEvidence'] for r in evidence if r['kind']=='derivedCoverage'}, {direct['id']})
        self.assertEqual(before, (set(graph), set(knowledge)))
        self.assertEqual(result, analyze(graph, knowledge, self.snapshot))

    def test_partial(self):
        """An undocumented member transformation does not remove a whole effect."""
        graph, knowledge = self.fixture()
        graph.remove((EX.RecoveredHeader, D.isDerivedFrom, None))
        self.assertFalse(analyze(graph, knowledge, self.snapshot).payload['effectRemovals'])

    def test_same_members_different_contract(self):
        """Equal element sets cannot substitute for explicit contract identity."""
        graph, knowledge = self.fixture()
        graph.add((EX.OtherInput, RDF.type, D.Contract))
        graph.add((EX.OtherInput, D.hasContractElement, EX.Envelope))
        graph.set((EX.RestorePlateImage, D.hasInputContract, EX.OtherInput))
        self.assertFalse(analyze(graph, knowledge, self.snapshot).payload['effectRemovals'])

    def test_disconnected(self):
        """Inverse types alone cannot connect two whole-contract occurrences."""
        graph, knowledge = self.fixture()
        graph.remove((EX.ReceivePlateImage, D.mustPrecede, EX.RestorePlateImage))
        self.assertFalse(analyze(graph, knowledge, self.snapshot).payload['effectRemovals'])

    def test_changed_structure(self):
        """A different parent path fails the conservative complete profile."""
        graph, knowledge = self.fixture()
        graph.remove((EX.RecoveredEnvelope, D.hasSubContractElement, EX.RecoveredHeader))
        graph.add((EX.RecoveredBody, D.hasSubContractElement, EX.RecoveredHeader))
        self.assertFalse(analyze(graph, knowledge, self.snapshot).payload['effectRemovals'])

    def test_ambiguous_derivation(self):
        """Multiple explicit origins do not authorize a guessed correspondence."""
        graph, knowledge = self.fixture()
        graph.add((EX.RecoveredHeader, D.isDerivedFrom, EX.Body))
        self.assertFalse(analyze(graph, knowledge, self.snapshot).payload['effectRemovals'])

    def test_independent_effect(self):
        """Removing one effect does not remove another protection or its coverage."""
        graph, knowledge = self.fixture()
        for predicate, value in list(knowledge.predicate_objects(ALT.Effect)):
            knowledge.add((ALT.OtherEffect, predicate, value))
        knowledge.add((ALT.Apply, S.appliesEffect, ALT.OtherEffect))
        result = analyze(graph, knowledge, self.snapshot)
        self.assertEqual(len(result.payload['securityEvidence']), 10, result)
        self.assertEqual([r['effect'] for r in result.payload['effectRemovals']], [str(ALT.Effect)])

    def test_origin_validation(self):
        """Removal links cannot refer to missing or derived evidence."""
        graph, knowledge = self.fixture()
        payload = analyze(graph, knowledge, self.snapshot).payload
        for invalid in ('unknown', next(r['id'] for r in payload['securityEvidence'] if r['kind']=='derivedCoverage')):
            candidate = deepcopy(payload)
            candidate['effectRemovals'][0]['originEvidence'] = invalid
            with self.assertRaises(ValueError):
                validate_payload(candidate)


if __name__ == '__main__':
    unittest.main(verbosity=2)
