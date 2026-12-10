"""Verify SHACL acquisition, generic transport, independent workers and evidence."""
from dataclasses import replace
from importlib.util import find_spec
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from rdflib import BNode, Graph, Literal, URIRef
from rdflib.namespace import XSD

from ddta_engine.base import DDTAEngine
from ddta_shacl.adapter import ShaclAdapter
from ddta_workspace import ContextResolver, KnowledgeContext, ProjectConfig, ProjectIndex
from ddta_workspace.analysis import EngineManager, EngineRequest
from ddta_workspace.lsp_server import Server
from ddta_workspace.normative_artifact import NormativeArtifact
from ddta_workspace.source_locator import locate
from ddta_workspace.worker_protocol import decode_request, encode_request

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT.parents[1] / 'tools/shacl-tool/examples/demo'
HAS_SHACL = find_spec('pyshacl') is not None


class ShaclIntegrationTests(unittest.TestCase):
    """Use isolated configuration, real workers and real saved normative files."""

    def setUp(self) -> None:
        """Create a project with an inactive, deliberately invalid shape source."""
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.project = self.root / 'project'
        shutil.copytree(ROOT / 'examples/contract-project', self.project)
        self.config_path = self.project / 'ddta-project.yaml'
        self.owl = self.project / 'owl'
        self.owl.mkdir()
        self.shapes = self.project / 'shapes'
        self.shapes.mkdir()
        shutil.copyfile(DEMO / 'vocabulary.ttl', self.owl / 'demo.ttl')
        with (self.owl / 'demo.ttl').open('a', encoding='utf-8') as stream:
            stream.write('''
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
demo:amount rdfs:domain demo:Measurement ; rdfs:range xsd:integer .
''')
        (self.owl / 'inactive.ttl').write_text(
            '<urn:demo:Inactive> a <http://www.w3.org/2002/07/owl#Class> .',
            encoding='utf-8')
        self.shape = self.shapes / 'demo.md'
        shutil.copyfile(DEMO / 'DEMO.md', self.shape)
        self.inactive = self.shapes / 'inactive.md'
        self.inactive.write_text('```turtle ddta-shacl\nbroken !\n```\n', encoding='utf-8')
        self.cases = self.shapes / 'cases.json'
        shutil.copyfile(DEMO / 'cases.json', self.cases)
        self.config = {'project': 'shacl-integration',
                       'frameworkRoot': str(ROOT.parents[1]),
                       'model': ['model/*.ttl'],
                       'knowledge': ['knowledge/measurement.ttl'],
                       'ontologyModules': {'demo': 'owl/demo.ttl',
                                           'inactive': 'owl/inactive.ttl'},
                       'activeModules': ['demo'],
                       'shacl': {'mode': 'candidate', 'generate': True,
                                 'moduleSources': {'demo': ['shapes/demo.md'],
                                                   'inactive': ['shapes/inactive.md']}}}
        self.model = self.project / 'model/measurements.ttl'
        self.text = '@prefix ex: <urn:demo:> .\nex:One a ex:Measurement ; ex:amount -1 ; ex:Unknown 2 .\n'
        self.model.write_text(self.text, encoding='utf-8')
        self.write_config()
        self.manager = EngineManager()
        self.shacl = EngineRequest('shacl', timeout=60)
        self.contracts = EngineRequest('contracts')
        self.vocabulary = EngineRequest('vocabulary', options={
            'controlledNamespaces': ['urn:demo:']})

    def write_config(self) -> None:
        """Serialize the explicitly selected modules and shape source roles."""
        self.config_path.write_text(json.dumps(self.config), encoding='utf-8')

    def resolver(self) -> ContextResolver:
        """Build the real shared index and knowledge acquisition service."""
        index = ProjectIndex(ProjectConfig.load(self.project))
        index.refresh()
        return ContextResolver(index)

    def test_explicit_config_and_no_implicit_activation(self) -> None:
        """SH-INT-01: ownership, active selection and absence are explicit."""
        config = ProjectConfig.load(self.project)
        self.assertEqual(config.shape_sources, (('demo', self.shape.resolve()),))
        self.assertNotIn(self.shape.resolve(), config.sources())
        self.config['shacl']['moduleSources']['inactive'] = ['shapes/demo.md']
        self.write_config()
        with self.assertRaisesRegex(ValueError, 'ownership'):
            ProjectConfig.load(self.project)
        self.config['shacl']['moduleSources']['inactive'] = ['shapes/inactive.md']
        self.config['shacl']['mode'] = 'qualified'
        self.write_config()
        with self.assertRaisesRegex(ValueError, 'SHACL selection'):
            ProjectConfig.load(self.project)
        del self.config['shacl']
        self.write_config()
        ctx = self.resolver().resolve()
        request = json.loads(encode_request('fixture_engine', ctx, {}))
        self.assertEqual(request['protocolVersion'], 3)
        self.assertEqual(request['knowledge']['artifacts'], [])
        self.assertEqual(self.manager.run(ctx, self.shacl)['status'], 'incomplete')
        self.assertEqual(self.manager.run(ctx, self.contracts)['status'], 'completed')

    def test_artifact_transport_and_required_knowledge(self) -> None:
        """KC-07/08: v3 preserves RDF identity and metadata; rejects mutations."""
        del self.config['shacl']
        self.write_config()
        context = self.resolver().resolve()
        graph = Graph()
        graph.add((BNode('shape-node'), URIRef('urn:p'),
                   Literal('01', datatype=XSD.integer, normalize=False)))
        artifact = NormativeArtifact.capture('example', graph, {'catalog': ['a']})
        knowledge = KnowledgeContext.capture(context.knowledge.vocabulary,
                                             context.snapshot, (artifact,))
        captured = replace(context, knowledge=knowledge)
        wire = encode_request('fixture_engine', captured, {})
        self.assertEqual(json.loads(wire)['protocolVersion'], 3)
        _, restored, _ = decode_request(wire)
        item = restored.knowledge.artifact('example')
        self.assertEqual(item, artifact)
        self.assertEqual(restored.knowledge.revision, knowledge.revision)
        item.graph().remove((None, None, None))
        item.metadata()['catalog'].append('b')
        self.assertEqual(len(item.graph()), 1)
        self.assertEqual(item.metadata(), {'catalog': ['a']})
        for mutation in ('version', 'metadata', 'duplicate', 'error'):
            bad = json.loads(wire)
            if mutation == 'version':
                bad['protocolVersion'] = 2
            elif mutation == 'metadata':
                bad['knowledge']['artifacts'][0]['metadata']['catalog'] = []
            elif mutation == 'duplicate':
                bad['knowledge']['artifacts'] *= 2
            else:
                bad['knowledge']['artifacts'][0]['error'] = 'bad'
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                decode_request(json.dumps(bad).encode())
        self.assertEqual(self.manager.run(captured, self.contracts)['status'], 'completed')
        self.assertEqual(self.manager.run(captured, self.shacl)['status'], 'incomplete')

    def test_invalid_normative_composition_isolated(self) -> None:
        """SH-INT-02/06: invalid active shapes do not poison other engines."""
        self.shape.write_text('```turtle ddta-shacl\nbroken !\n```\n', encoding='utf-8')
        resolver = self.resolver()
        context = resolver.resolve()
        self.assertIsNone(context.knowledge_error)
        artifact = context.knowledge.artifact('shacl')
        self.assertIn('SH-TTL-01', artifact.error)
        self.assertFalse(artifact.triples)
        report = self.manager.analyze(resolver, (self.shacl, self.contracts, self.vocabulary))
        self.assertEqual([x['status'] for x in report['engines']],
                         ['incomplete', 'completed', 'completed'], report)
        self.assertTrue(report['knowledgeComponents']['shacl'])
        self.assertEqual(resolver.knowledge.artifact_loads, 1)
        self.assertEqual(self.manager.run(context, replace(self.shacl, enabled=False))['status'], 'disabled')
        resolver.index.update_buffer(self.model, self.text + '# unsaved\n', 1)
        self.assertIs(resolver.resolve().knowledge, context.knowledge)
        self.assertEqual(resolver.knowledge.artifact_loads, 1)

    @unittest.skipIf(HAS_SHACL, 'Test specifically exercises missing dependency')
    def test_missing_pyshacl_is_not_certification(self) -> None:
        """SH-INT-02: absence of Meta-SHACL is incomplete, not verification."""
        context = self.resolver().resolve()
        self.assertIn('meta=unavailable', context.knowledge.artifact('shacl').error)
        self.assertEqual(self.manager.run(context, self.shacl)['status'], 'incomplete')
        self.assertEqual(self.manager.run(context, self.vocabulary)['status'], 'completed')

    @unittest.skipUnless(HAS_SHACL, 'Actual pySHACL required')
    def test_real_joint_profile_and_location(self) -> None:
        """SH-INT-03/04/05/06: real composed worker, correction, policy and locator."""
        self.assertTrue(issubclass(ShaclAdapter, DDTAEngine))
        resolver = self.resolver()
        ctx = resolver.resolve()
        artifact = ctx.knowledge.artifact('shacl')
        self.assertIsNone(artifact.error, artifact.error)
        catalog = artifact.metadata()
        self.assertEqual(catalog['qualificationMode'], 'candidate')
        self.assertEqual(len(catalog['rules']), 5)
        self.assertEqual({r['block']['module'] for r in catalog['rules']}, {'demo'})
        self.assertTrue(catalog['generation']['compositionVerified'])
        # Prove the worker does not need the shape file after capture.
        original = self.shape.read_bytes()
        self.shape.unlink()
        result = self.manager.analyze(resolver, (self.contracts, self.vocabulary, self.shacl))
        c, v, s = result['engines']
        self.assertEqual([e['status'] for e in result['engines']], ['completed'] * 3, result)
        self.assertEqual(c['result'], self.manager.run(ctx, self.contracts)['result'])
        self.assertTrue(v['findings'])
        self.assertFalse(s['result']['nativeConforms'])
        self.assertTrue(s['result']['projectionComplete'], s['result']['projectionErrors'])
        self.assertEqual(s['result']['qualificationMode'], 'candidate')
        self.assertTrue(s['result']['nativeTriples'])
        f = next(row['diagnostic'] for row in s['findings']
                 if row['diagnostic']['ruleId'] == 'urn:demo:NonNegative')
        self.assertEqual(f['severity'], 'error')
        self.assertEqual(set(f['messages']), {'it', 'en'})
        locations = locate(resolver.index, f['semanticEvidence'], revision=ctx.snapshot.revision)
        self.assertEqual(len(locations), 1)
        self.assertEqual(locations[0].path, self.model)
        start, end = locations[0].span
        self.assertEqual(self.text[start:end], '-1')
        policy = {'record': 'diagnostic-policy', 'id': 'TRIAL', 'version': 1,
                  'severity': {'SHACL-VIOLATION': 'warning'}}
        changed = self.manager.run(ctx, replace(self.shacl, options={'policy': policy}))
        self.assertEqual(changed['status'], 'completed', changed)
        altered = next(row['diagnostic'] for row in changed['findings']
                       if row['diagnostic']['ruleId'] == f['ruleId'])
        self.assertEqual(altered['severity'], 'warning')
        self.assertEqual(altered['nativeSeverity'], f['nativeSeverity'])
        self.assertEqual(altered['semanticEvidence'], f['semanticEvidence'])
        self.assertFalse(changed['result']['nativeConforms'])
        missing = self.manager.run(ctx, replace(self.shacl, options={
            'policy': {**policy, 'severity': {}}}))
        self.assertEqual(missing['findings'][0]['diagnostic']['classificationStatus'], 'missing')
        self.shape.write_bytes(original)
        resolver.index.update_buffer(self.model, self.text.replace('-1', '1'), 1)
        new = resolver.resolve()
        self.assertIs(new.knowledge, ctx.knowledge)
        corrected = self.manager.run(new, self.shacl)
        self.assertTrue(corrected['result']['nativeConforms'], corrected)
        self.assertFalse(corrected['findings'])
        self.assertEqual(resolver.knowledge.artifact_loads, 1)
        with self.assertRaisesRegex(ValueError, 'stale'):
            locate(resolver.index, f['semanticEvidence'], revision=ctx.snapshot.revision)
        # Independently trigger a structural range/datatype error in the model.
        resolver.index.update_buffer(self.model, self.text.replace('-1', 'ex:Wrong'), 2)
        structural = self.manager.run(resolver.resolve(), self.shacl)
        self.assertTrue(any(row['diagnostic'].get('ruleId', '').startswith('urn:ddta:generated:')
                            for row in structural['findings']), structural)

    @unittest.skipUnless(HAS_SHACL, 'Actual pySHACL required')
    def test_real_reload_and_stale_results(self) -> None:
        """SH-INT-06: invalid saved shapes invalidate their component only."""
        server = Server(self.project, self.root / 'reports')
        self.addCleanup(server.pool.shutdown)
        resolver = ContextResolver(server.index, server.knowledge)
        previous = resolver.resolve().knowledge
        self.assertIsNone(previous.artifact('shacl').error)
        old = self.manager.analyze(resolver, (self.shacl,))
        notifications = []
        server.notify = lambda method, params: notifications.append((method, params))
        original = self.shape.read_bytes()
        self.shape.write_text('```turtle ddta-shacl\nbroken !\n```\n', encoding='utf-8')
        server.handle('workspace/didChangeWatchedFiles', {'changes': [
            {'uri': self.shape.as_uri(), 'type': 2}]}, None)
        current = resolver.resolve()
        self.assertNotEqual(previous.revision, current.knowledge.revision)
        self.assertEqual(server.knowledge.last_verified_artifacts, previous.artifacts)
        self.assertEqual(server.knowledge.registry_loads, 1)
        self.assertEqual(self.manager.run(current, self.shacl)['status'], 'incomplete')
        self.assertEqual(self.manager.run(current, self.contracts)['status'], 'completed')
        notifications.clear()
        server.publish(old)
        self.assertFalse(any(params.get('diagnostics') for _, params in notifications))
        self.shape.write_bytes(original)
        server.handle('workspace/didChangeWatchedFiles', {'changes': [
            {'uri': self.shape.as_uri(), 'type': 2}]}, None)
        self.assertEqual(self.manager.run(resolver.resolve(), self.shacl)['status'], 'completed')
        self.assertEqual(server.knowledge.registry_loads, 1)
        self.assertEqual(server.knowledge.artifact_loads, 3)

    @unittest.skipUnless(HAS_SHACL, 'Actual pySHACL required')
    def test_real_qualification_gate(self) -> None:
        """SH-INT-07: qualified mode requires matching real positive/negative cases."""
        self.config['shacl'].update(mode='qualified', generate=False,
                                    cases='shapes/cases.json')
        self.write_config()
        resolver = self.resolver()
        ctx = resolver.resolve()
        artifact = ctx.knowledge.artifact('shacl')
        self.assertIsNone(artifact.error, artifact.error)
        metadata = artifact.metadata()
        self.assertEqual(metadata['qualificationMode'], 'qualified')
        self.assertEqual(set(metadata['qualification']['coverage']),
                         {'urn:demo:IntegerDatatype', 'urn:demo:NonNegative'})
        self.assertEqual(self.manager.run(ctx, self.shacl)['status'], 'completed')
        self.cases.write_text('{"cases": []}', encoding='utf-8')
        resolver.knowledge.refresh(resolver.index.snapshot(), reload_shapes=True)
        updated = resolver.resolve()
        self.assertIn('qualification failed', updated.knowledge.artifact('shacl').error)
        self.assertEqual(self.manager.run(updated, self.shacl)['status'], 'incomplete')
        self.assertEqual(self.manager.run(updated, self.vocabulary)['status'], 'completed')


if __name__ == '__main__':
    unittest.main()
