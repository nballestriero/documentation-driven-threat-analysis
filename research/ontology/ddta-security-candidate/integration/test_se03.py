"""SE-03 acceptance tests with the original candidate fixtures."""
from pathlib import Path
import sys
import tempfile
import unittest
from rdflib import Graph, Namespace, RDF
from prepare import prepare

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'baseline/tesiStabile/tools'
sys.path[:0] = [str(ROOT / 'integration/overlay/tools/security-tool')] + [
    str(BASE / name) for name in ('ontology-tool', 'diagnostic-tool', 'pattern-tool')]
from ddta_security.interpreter import analyze, interpret
from ddta_security.semantics import load_semantics
from pattern_engine import materialize

D = Namespace('https://w3id.org/ddta/core#')
S = Namespace('https://w3id.org/ddta/security#')
EX = Namespace('https://example.org/ddta/plate-gate#')


class InterpreterTests(unittest.TestCase):
    """Check concrete evidence, provenance, isolation and bounded resolution."""

    @classmethod
    def setUpClass(cls):
        """Prepare the same candidate knowledge as SE-02."""
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        project = prepare(Path(tmp.name) / 'candidate')
        cls.knowledge = Graph()
        for path in (project / 'owl').glob('*.ttl'):
            cls.knowledge.parse(path)
        for name in ('crypto-security.ttl', 'context-types.ttl'):
            cls.knowledge.parse(project / 'normative' / name)
        cls.snapshot = load_semantics(ROOT / 'ontologies/security/evaluation/manifest.yaml')
        cls.project = project

    def model(self, name='04_BOTH'):
        """Return a fresh fixture graph."""
        return Graph().parse(ROOT / 'examples/plate-gate' / (name + '.ttl'))

    def test_variants(self):
        """SE-I01: the four plate scenarios keep protection origins separate."""
        for name, rep, ctx, removed in [('01_PLAIN',0,0,0), ('02_ENCRYPTED',1,0,1),
                                        ('03_TUNNEL',0,1,0), ('04_BOTH',1,1,1)]:
            with self.subTest(name=name):
                result = analyze(self.model(name), self.knowledge, self.snapshot)
                rows = result.payload['securityEvidence']
                self.assertEqual(sum(r['kind']=='representationProtection' for r in rows), rep)
                self.assertEqual(sum(r.get('context', {}).get('kind')=='transit' for r in rows), ctx)
                self.assertEqual(len(result.payload['effectRemovals']), removed)
                self.assertEqual(result.issues, ())

    def test_no_requirements(self):
        """SE-I02: discovery is independent of requirement declarations."""
        graph = self.model()
        before = analyze(graph, self.knowledge, self.snapshot)
        graph.remove((None, S.requiresGoal, None))
        self.assertEqual(before, analyze(graph, self.knowledge, self.snapshot))

    def test_determinism(self):
        """SE-I03: identifiers and source graphs remain stable."""
        graph = self.model()
        before = set(graph), set(self.knowledge)
        result = analyze(graph, self.knowledge, self.snapshot)
        self.assertEqual(result, analyze(graph, self.knowledge, self.snapshot))
        self.assertEqual(before, (set(graph), set(self.knowledge)))
        self.assertEqual(len({r['id'] for r in result.payload['securityEvidence']}),
                         len(result.payload['securityEvidence']))

    def test_missing_service(self):
        """SE-I04: missing resolver is explicit, never fabricated evidence."""
        view = materialize(self.model(), self.knowledge)
        result = interpret(self.snapshot, view, self.knowledge, {})
        self.assertEqual(result.payload['idealEffects'][0]['resolutionStatus'], 'unsupported')
        self.assertTrue(result.issues)
        self.assertFalse(result.payload['effectRemovals'])

    def test_disconnected_inverse(self):
        """SE-I05: inverse types alone do not establish concrete removal."""
        graph = self.model()
        graph.remove((EX.ReceivePlateImage, D.mustPrecede, EX.DecryptPlateImage))
        result = analyze(graph, self.knowledge, self.snapshot)
        self.assertFalse(result.payload['effectRemovals'])
        self.assertTrue(any(r['rule']=='SEC-R5' for r in result.issues))

    def test_context_not_intrinsic(self):
        """SE-I06: tunnel-only evidence is local to the channel."""
        result = analyze(self.model('03_TUNNEL'), self.knowledge, self.snapshot)
        rows = result.payload['securityEvidence']
        self.assertEqual({r['context']['kind'] for r in rows}, {'resource','transit'})
        self.assertEqual({r['origin']['entity'] for r in rows}, {str(EX.CameraToProcessingChannel)})

    def test_specialist_extension(self):
        """SE-I07: new goal/effect work without CRYPTOGRAPHY loaded."""
        knowledge = Graph()
        for name in ('core','process','data','security'):
            knowledge.parse(self.project / 'owl' / (name + '.ttl'))
        knowledge.parse(ROOT / 'examples/extension/OTHER_KNOWLEDGE.ttl')
        knowledge.parse(ROOT / 'examples/CONTEXT_TYPES.ttl')
        graph = Graph().parse(ROOT / 'examples/extension/OTHER_PROJECT.ttl')
        result = analyze(graph, knowledge, self.snapshot)
        self.assertEqual(result.payload['idealEffects'][0]['resolutionStatus'], 'resolved')
        self.assertEqual(result.payload['securityEvidence'][0]['goal'], 'urn:ddta:review:other:Goal')
        self.assertEqual(len(result.payload['effectRemovals']), 1)

    def test_ambiguous_outputs(self):
        """SE-I08: unsupported multiple output contracts must not be chosen."""
        graph = self.model()
        graph.add((EX.EncryptPlateImage, D.hasOutputContract, EX.OtherContract))
        graph.add((EX.OtherContract, RDF.type, D.Contract))
        graph.add((EX.OtherContract, D.hasContractElement, EX.OtherPayload))
        for predicate, value in graph.predicate_objects(EX.PlateTransitPayload):
            graph.add((EX.OtherPayload, predicate, value))
        result = analyze(graph, self.knowledge, self.snapshot)
        self.assertEqual(result.payload['idealEffects'][0]['resolutionStatus'], 'unresolved')
        self.assertFalse(any(r['kind']=='representationProtection'
                             for r in result.payload['securityEvidence']))
        self.assertFalse(result.payload['effectRemovals'])

    def test_ambiguous_elements(self):
        """SE-I11: an ambiguous role in one contract remains ambiguous."""
        graph = self.model()
        graph.add((EX.PlateTransitContract, D.hasContractElement, EX.OtherPayload))
        for predicate, value in graph.predicate_objects(EX.PlateTransitPayload):
            graph.add((EX.OtherPayload, predicate, value))
        result = analyze(graph, self.knowledge, self.snapshot)
        ideal = result.payload['idealEffects'][0]
        self.assertEqual(ideal['resolutionStatus'], 'ambiguous')
        self.assertEqual(set(ideal['candidateTargets']),
                         {str(EX.OtherPayload), str(EX.PlateTransitPayload)})

    def test_store_context(self):
        """SE-I09: stored content and its resource have separate local records."""
        knowledge = Graph()
        for triple in self.knowledge:
            knowledge.add(triple)
        knowledge.add((EX.SecureStoreType, RDF.type, D.ResourceType))
        knowledge.add((EX.SecureStoreType, S.protectsGoal, S.Integrity))
        model = self.model('01_PLAIN')
        model.add((EX.CameraImageStore, D.hasResourceType, EX.SecureStoreType))
        result = analyze(model, knowledge, self.snapshot)
        self.assertEqual({(r['context']['kind'], r['target'])
                          for r in result.payload['securityEvidence']},
                         {('resource', str(EX.CameraImageStore)),
                          ('stored', str(EX.StoredPlateImage))})

    def test_external_rule_duplicate(self):
        """SE-I10: a new rule is loaded, executed and provenance is merged."""
        import shutil
        import yaml
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / 'evaluation'
            shutil.copytree(ROOT / 'ontologies/security/evaluation', root)
            rule = yaml.safe_load((root / 'rules/SEC-R4-RESOURCE.yaml').read_text())
            rule['id'] = 'SEC-EXTERNAL-RESOURCE'
            (root / 'rules/extra.yaml').write_text(yaml.safe_dump(rule))
            manifest = root / 'manifest.yaml'
            value = yaml.safe_load(manifest.read_text())
            value['rules'].append('rules/extra.yaml')
            manifest.write_text(yaml.safe_dump(value))
            snapshot = load_semantics(manifest)
            original = analyze(self.model(), self.knowledge, self.snapshot)
            updated = analyze(self.model(), self.knowledge, snapshot)
            self.assertEqual(len(original.payload['securityEvidence']),
                             len(updated.payload['securityEvidence']))
            resource = next(r for r in updated.payload['securityEvidence']
                            if r.get('context', {}).get('kind') == 'resource')
            self.assertIn('SEC-EXTERNAL-RESOURCE', resource['derivation']['rules'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
