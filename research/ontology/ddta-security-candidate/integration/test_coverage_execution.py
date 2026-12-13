"""SEC-07/SE-03.2c acceptance: execute declared coverage semantics."""
from copy import deepcopy
import unittest
from rdflib import RDF
import test_se032 as nested
from test_se032 import ALT, EX
import test_se03 as baseline
from ddta_security.interpreter import analyze
from ddta_security.semantics import validate_payload

S, D = baseline.S, baseline.D


class CoverageExecutionTests(unittest.TestCase):
    """Verify coverage without inventing independent mechanisms."""

    @classmethod
    def setUpClass(cls) -> None:
        nested.NestedTests.setUpClass()
        cls.addClassCleanup(nested.NestedTests.doClassCleanups)
        cls.snapshot = nested.NestedTests.snapshot

    def fixture(self, mode=S.IncludedDescendants, target=ALT.Envelope):
        """Build a nested independent specialist case with a protected root."""
        graph, knowledge = nested.NestedTests().fixture()
        # Align the reference header with the concrete header for a whole contract.
        knowledge.add((ALT.Envelope, D.hasSubContractElement, ALT.Header))
        knowledge.add((ALT.Header, RDF.type, D.ContractElement))
        knowledge.add((ALT.Header, D.hasContentType, ALT.AuxiliaryType))
        graph.add((EX.Header, D.hasContentType, ALT.AuxiliaryType))
        knowledge.set((ALT.Effect, S.referenceTarget, target))
        if mode is not None:
            knowledge.add((ALT.Effect, S.hasCoverageSemantics, mode))
        return graph, knowledge

    def execute(self, mode=S.IncludedDescendants, target=ALT.Envelope):
        """Run the ordinary interpreter on a fresh fixture."""
        graph, knowledge = self.fixture(mode, target)
        return analyze(graph, knowledge, self.snapshot)

    def test_descendants(self):
        """One direct protection covers the three nested descendants."""
        result = self.execute()
        direct = [r for r in result.payload['securityEvidence'] if r['kind']=='representationProtection']
        derived = [r for r in result.payload['securityEvidence'] if r['kind']=='derivedCoverage']
        self.assertEqual(len(direct), 1, result)
        self.assertEqual({r['target'] for r in derived}, set(map(str,(EX.Body, EX.Header, EX.PlateTransitPayload))))
        self.assertEqual({r['originEvidence'] for r in derived}, {direct[0]['id']})
        self.assertEqual(result, self.execute())

    def test_target_only(self):
        """TargetOnly and absent semantics never create coverage."""
        for mode in (S.TargetOnly, None):
            with self.subTest(mode=mode):
                result = self.execute(mode)
                self.assertEqual(len(result.payload['securityEvidence']), 1, result)
                self.assertFalse(any(i.get('rule')=='SEC-07' for i in result.issues))

    def test_unknown(self):
        """A valid but unhandled mode is explicitly unsupported."""
        graph, knowledge = self.fixture(ALT.FutureMode)
        knowledge.add((ALT.FutureMode, RDF.type, S.CoverageSemantics))
        result = analyze(graph, knowledge, self.snapshot)
        self.assertEqual(len(result.payload['securityEvidence']), 1)
        self.assertTrue(any(i.get('rule')=='SEC-07' and i['status']=='unsupported' for i in result.issues))

    def test_selective(self):
        """A nested target covers its descendants but not siblings or ancestors."""
        result = self.execute(target=ALT.Body)
        self.assertEqual({r['target'] for r in result.payload['securityEvidence']}, {str(EX.Body),str(EX.PlateTransitPayload)})

    def test_whole_contract(self):
        """A contract target is distinct from the covered roots."""
        result = self.execute(target=ALT.Output)
        direct = [r for r in result.payload['securityEvidence'] if r['kind']=='representationProtection']
        self.assertEqual([r['target'] for r in direct], [str(EX.PlateTransitContract)], result)
        self.assertEqual(len(result.payload['securityEvidence']), 5, result)

    def test_overlap(self):
        """Two independent effects retain separate origins."""
        graph, knowledge = self.fixture()
        for predicate, value in list(knowledge.predicate_objects(ALT.Effect)):
            knowledge.add((ALT.OtherEffect, predicate, value))
        knowledge.add((ALT.Apply, S.appliesEffect, ALT.OtherEffect))
        result = analyze(graph, knowledge, self.snapshot)
        derived = [r for r in result.payload['securityEvidence'] if r['kind']=='derivedCoverage']
        self.assertEqual(len(derived), 6, result)
        self.assertEqual(len({r['originEvidence'] for r in derived}), 2)

    def test_integrity(self):
        """Synthetic integrity effect uses identical coverage rules, not crypto code."""
        graph, knowledge = self.fixture()
        knowledge.set((ALT.Effect, S.hasGoal, S.Integrity))
        result = analyze(graph, knowledge, self.snapshot)
        self.assertEqual(len(result.payload['securityEvidence']), 4, result)
        self.assertEqual({r['goal'] for r in result.payload['securityEvidence']}, {str(S.Integrity)})

    def test_cryptography(self):
        """The actual EncryptionEffect covers an explicitly composed ciphertext."""
        graph = baseline.InterpreterTests().model('02_ENCRYPTED')
        knowledge = baseline.InterpreterTests.knowledge
        graph.add((EX.PlateTransitPayload, D.hasSubContractElement, EX.EnclosedField))
        graph.add((EX.EnclosedField, RDF.type, D.ContractElement))
        result = analyze(graph, knowledge, self.snapshot)
        derived = [r for r in result.payload['securityEvidence']
                   if r['kind'] == 'derivedCoverage']
        self.assertEqual([r['target'] for r in derived], [str(EX.EnclosedField)], result)
        self.assertEqual(derived[0]['goal'], str(S.Confidentiality))

    def test_payload_links(self):
        """Dangling or inconsistent derived evidence is rejected."""
        payload = self.execute().payload
        for field, value in [('originEvidence','unknown'),('concretePath',[str(EX.Header)])]:
            copy = deepcopy(payload)
            row = next(r for r in copy['securityEvidence'] if r['kind']=='derivedCoverage')
            row[field] = value
            with self.assertRaises(ValueError):
                validate_payload(copy)

    def test_ambiguous_occurrence(self):
        """Repeated descendant identities do not create ambiguous coverage."""
        graph, knowledge = self.fixture()
        graph.add((EX.Envelope, D.hasSubContractElement, EX.PlateTransitPayload))
        result = analyze(graph, knowledge, self.snapshot)
        self.assertFalse(any(r['kind']=='derivedCoverage' for r in result.payload['securityEvidence']), result)


if __name__ == '__main__':
    unittest.main(verbosity=2)
