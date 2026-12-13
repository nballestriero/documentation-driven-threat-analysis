"""SE-03.2 acceptance tests: explicit nested and aggregate occurrences."""
import unittest
from rdflib import Graph, Namespace, RDF
import test_se03 as baseline
from ddta_security.interpreter import analyze
from ddta_security.occurrences import unique_element_paths, project_path

D, EX = baseline.D, baseline.EX
ALT = Namespace('urn:ddta:review:other:')


class NestedTests(unittest.TestCase):
    """Check nested bindings and conservative removal without new semantics."""

    @classmethod
    def setUpClass(cls):
        """Reuse the existing candidate setup and specialist fixture."""
        baseline.InterpreterTests.setUpClass()
        cls.addClassCleanup(baseline.InterpreterTests.doClassCleanups)
        cls.snapshot = baseline.InterpreterTests.snapshot
        cls.knowledge = Graph()
        for name in ('core', 'process', 'data', 'security'):
            cls.knowledge.parse(baseline.InterpreterTests.project / 'owl' / (name + '.ttl'))
        cls.knowledge.parse(baseline.ROOT / 'examples/security/extension/OTHER_KNOWLEDGE.ttl')
        cls.knowledge.parse(baseline.ROOT / 'examples/security/CONTEXT_TYPES.ttl')

    def fixture(self):
        """Nest a protected payload two levels deep, leaving a sibling."""
        graph = Graph().parse(baseline.ROOT / 'examples/security/extension/OTHER_PROJECT.ttl')
        knowledge = Graph()
        for triple in self.knowledge:
            knowledge.add(triple)
        for target, outer, inner, contract, leaf in [
            (knowledge, ALT.Envelope, ALT.Body, ALT.Output, ALT.Result),
            (graph, EX.Envelope, EX.Body, EX.PlateTransitContract, EX.PlateTransitPayload),
        ]:
            target.remove((contract, D.hasContractElement, leaf))
            target.add((contract, D.hasContractElement, outer))
            target.add((outer, D.hasSubContractElement, inner))
            target.add((inner, D.hasSubContractElement, leaf))
            for node in (outer, inner):
                target.add((node, RDF.type, D.ContractElement))
                target.add((node, D.hasContentType, ALT.ContainerType))
        knowledge.add((ALT.ContainerType, RDF.type, D.ContentType))
        graph.remove((EX.DecryptionInput, D.hasContractElement, EX.PlateTransitPayload))
        graph.add((EX.DecryptionInput, D.hasContractElement, EX.Envelope))
        # Sibling is not part of the effect's declared target.
        graph.add((EX.Envelope, D.hasSubContractElement, EX.Header))
        graph.add((EX.Header, RDF.type, D.ContractElement))
        return graph, knowledge

    def test_nested_removal(self):
        """SEC-R2/R5: bind the nested leaf and remove only its effect."""
        graph, knowledge = self.fixture()
        result = analyze(graph, knowledge, self.snapshot)
        rows = result.payload['securityEvidence']
        self.assertEqual(len(rows), 1, result)
        self.assertEqual(rows[0]['binding']['concretePath'],
                         list(map(str, (EX.Envelope, EX.Body, EX.PlateTransitPayload))))
        self.assertEqual(rows[0]['target'], str(EX.PlateTransitPayload))
        self.assertEqual(len(result.payload['effectRemovals']), 1, result)
        self.assertEqual(result.payload['effectRemovals'][0]['target'],
                         str(EX.RecoveredPlateImage))

    def test_nested_output(self):
        """SEC-R5: the derived target can itself be nested."""
        graph, knowledge = self.fixture()
        graph.remove((EX.RecoveredPlateContract, D.hasContractElement, EX.RecoveredPlateImage))
        graph.add((EX.RecoveredPlateContract, D.hasContractElement, EX.RecoveredEnvelope))
        graph.add((EX.RecoveredEnvelope, RDF.type, D.ContractElement))
        graph.add((EX.RecoveredEnvelope, D.hasSubContractElement, EX.RecoveredPlateImage))
        result = analyze(graph, knowledge, self.snapshot)
        self.assertEqual(len(result.payload['effectRemovals']), 1, result)
        self.assertEqual(result.payload['effectRemovals'][0]['target'], str(EX.RecoveredPlateImage))

    def test_aggregate_element_removal(self):
        """SEC-R5: a composed element is a target in its own right."""
        graph, knowledge = self.fixture()
        knowledge.set((ALT.Effect, baseline.S.referenceTarget, ALT.Body))
        graph.set((EX.RecoveredPlateImage, D.isDerivedFrom, EX.Body))
        result = analyze(graph, knowledge, self.snapshot)
        rows = result.payload['securityEvidence']
        self.assertEqual(len(rows), 1, result)
        self.assertEqual(rows[0]['target'], str(EX.Body))
        self.assertEqual(len(result.payload['effectRemovals']), 1, result)
        self.assertEqual(result.payload['effectRemovals'][0]['inputTarget'], str(EX.Body))

    def test_nested_channel(self):
        """SEC-R4: explicit shared nested roles have local transit evidence."""
        graph, knowledge = self.fixture()
        net = Namespace('urn:ddta:security:example:')
        graph.set((EX.CameraToProcessingChannel, D.hasResourceType, net.EncryptedChannel))
        result = analyze(graph, knowledge, self.snapshot)
        transit = {row['target'] for row in result.payload['securityEvidence']
                   if row.get('context', {}).get('kind') == 'transit'}
        self.assertEqual(transit, set(map(str, (EX.Envelope, EX.Body,
                                               EX.PlateTransitPayload, EX.Header))))

    def test_no_implicit_whole_contract_removal(self):
        """SEC-R5: whole-contract binding is not element-level removal."""
        graph, knowledge = self.fixture()
        graph.remove((EX.Envelope, D.hasSubContractElement, EX.Header))
        knowledge.set((ALT.Effect, baseline.S.referenceTarget, ALT.Output))
        result = analyze(graph, knowledge, self.snapshot)
        self.assertEqual(result.payload['securityEvidence'][0]['target'], str(EX.PlateTransitContract))
        self.assertFalse(result.payload['effectRemovals'])

    def test_no_parent_inference(self):
        """SEC-R5: a derivation from the parent does not establish leaf removal."""
        graph, knowledge = self.fixture()
        graph.remove((EX.RecoveredPlateImage, D.isDerivedFrom, EX.PlateTransitPayload))
        graph.add((EX.RecoveredPlateImage, D.isDerivedFrom, EX.Envelope))
        result = analyze(graph, knowledge, self.snapshot)
        self.assertFalse(result.payload['effectRemovals'])

    def test_duplicate_path(self):
        """SEC-R5: repeated element identities in one port cannot be collapsed."""
        graph, knowledge = self.fixture()
        graph.add((EX.Envelope, D.hasSubContractElement, EX.PlateTransitPayload))
        paths = unique_element_paths(graph, EX.RestorePlateImage, D.hasInputContract)
        self.assertNotIn(EX.PlateTransitPayload, paths)
        result = analyze(graph, knowledge, self.snapshot)
        self.assertFalse(result.payload['effectRemovals'])

    def test_cyclic_composition(self):
        """Invalid recursive composition cannot create projected handoffs."""
        graph, _ = self.fixture()
        graph.add((EX.Body, D.hasSubContractElement, EX.Envelope))
        self.assertFalse(unique_element_paths(graph, EX.TransformPlateImage, D.hasOutputContract))
        self.assertFalse(any(node[0] == EX.TransformPlateImage and node[1] == 'output'
                             for nodes in project_path(graph).values() for node in nodes))


if __name__ == '__main__':
    unittest.main(verbosity=2)
