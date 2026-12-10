"""Verify the shared normative context, transport and source location service."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from rdflib import URIRef

from ddta_workspace import ContextResolver, ProjectConfig
from ddta_workspace.analysis import EngineManager, EngineRequest
from ddta_workspace.lsp_server import Server
from ddta_workspace.source_locator import locate
from ddta_workspace.worker_protocol import decode_request, encode_request


ROOT = Path(__file__).resolve().parents[1]
PREFIX = (
    '@prefix d: <https://w3id.org/ddta/core#> .\n'
    '@prefix ex: <urn:demo:> .\n'
    '@prefix owl: <http://www.w3.org/2002/07/owl#> .\n'
    '@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .\n'
)
CORE = PREFIX + (
    'd:Function a owl:Class .\n'
    'ex:SpecialFunction a owl:Class ; rdfs:subClassOf d:Function .\n'
    'ex:Union a owl:Class ; owl:equivalentClass '
    '[ a owl:Class ; owl:unionOf (d:Function ex:SpecialFunction) ] .\n'
)
INACTIVE = PREFIX + 'ex:InactiveClass a owl:Class .\n'


class KnowledgeContextTests(unittest.TestCase):
    """Use actual files, registry, editor and independent Contracts worker."""

    def setUp(self) -> None:
        """Build a disposable project with explicit active and inactive modules."""
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.project = self.root / 'project'
        shutil.copytree(ROOT / 'examples/contract-project', self.project)
        self.config_path = self.project / 'ddta-project.yaml'
        self.config = {
            'project': 'knowledge-demo',
            'frameworkRoot': str(ROOT.parents[1]),
            'model': ['model/*.ttl'],
            'knowledge': ['knowledge/measurement.ttl'],
            'ontologyModules': {'core': 'owl/core.ttl', 'extra': 'owl/extra.ttl'},
            'activeModules': ['core'],
            'moduleKnowledge': {'core': ['knowledge/core.ttl'],
                                'extra': ['knowledge/extra.ttl']},
        }
        self.config_path.write_text(json.dumps(self.config), encoding='utf-8')
        self.core = self.project / 'owl/core.ttl'
        self.extra = self.project / 'owl/extra.ttl'
        self.core.parent.mkdir()
        self.core.write_text(CORE, encoding='utf-8')
        self.extra.write_text(INACTIVE, encoding='utf-8')
        self.unselected = self.project / 'owl/unselected.ttl'
        self.unselected.write_text(PREFIX + 'ex:UnselectedClass a owl:Class .',
                                   encoding='utf-8')
        self.active_reference = self.project / 'knowledge/core.ttl'
        self.active_reference.write_text(PREFIX + 'ex:ActiveRef ex:p 1 .',
                                         encoding='utf-8')
        self.inactive_reference = self.project / 'knowledge/extra.ttl'
        self.inactive_reference.write_text(PREFIX + 'ex:InactiveRef ex:p 1 .',
                                           encoding='utf-8')
        self.model = self.project / 'model/functions.ttl'
        self.model.write_text(self.model.read_text(encoding='utf-8').replace(
            'a d:Function', 'a ex:SpecialFunction'), encoding='utf-8')
        self.server = Server(self.project, self.root / 'reports')
        self.addCleanup(self.server.pool.shutdown)
        self.notifications = []
        self.server.notify = lambda method, params: self.notifications.append(
            (method, params))
        self.service = self.server.knowledge
        self.resolver = ContextResolver(self.server.index, self.service)

    def suggestions(self, fragment: str = 'ex:') -> set[str]:
        """Obtain class completions using the actual managed EditingService."""
        text = PREFIX + 'ex:New a ' + fragment
        return {item.text for item in self.server.editing.complete(
            self.model, text, len(text))}

    def analyze(self) -> dict:
        """Execute the actual registered Contracts adapter in its subprocess."""
        return EngineManager(framework_root=ROOT.parents[1]).analyze(
            self.resolver, (EngineRequest('contracts'),))

    def watch(self, path: Path) -> None:
        """Send the same watched-file notification as the editor client."""
        self.server.handle('workspace/didChangeWatchedFiles', {
            'changes': [{'uri': path.as_uri(), 'type': 2}]}, None)

    def test_selection_and_contracts(self) -> None:
        """KC-01/02: one active OWL view for editor, references and worker."""
        context = self.resolver.resolve().knowledge
        self.assertIsNotNone(context)
        self.assertEqual(context.active_modules, ('core',))
        self.assertTrue(context.vocabulary.lookup('urn:demo:InactiveClass',
                                                   active_only=False))
        self.assertFalse(context.vocabulary.lookup('urn:demo:InactiveClass'))
        self.assertFalse(context.vocabulary.lookup('urn:demo:UnselectedClass',
                                                    active_only=False))
        self.assertIn('ex:SpecialFunction', self.suggestions())
        self.assertNotIn('ex:InactiveClass', self.suggestions())
        self.assertEqual(set(self.server.editing.schema),
                         set(context.ontology_graph()))
        self.assertIn((URIRef('urn:demo:ActiveRef'), None, None),
                      context.reference_graph())
        self.assertNotIn((URIRef('urn:demo:InactiveRef'), None, None),
                         context.reference_graph())
        # Function discovery requires the active OWL subclass assertion;
        # the reference comparator still receives the original references.
        result = self.analyze()
        self.assertEqual(result['knowledgeRevision'], context.revision)
        self.assertEqual(result['engines'][0]['status'], 'completed', result)
        functions = result['engines'][0]['result']['functions']
        self.assertEqual([item['function'] for item in functions],
                         ['urn:demo:Measure'])
        self.assertTrue(functions[0]['diagnostics'])

    def test_cache_and_isolation(self) -> None:
        """KC-02/04: model edits reuse knowledge; graph access cannot mutate it."""
        first = self.resolver.resolve().knowledge
        owl = first.ontology_graph()
        refs = first.reference_graph()
        owl.remove((None, None, None))
        refs.remove((None, None, None))
        self.assertTrue(len(first.ontology_graph()))
        self.assertTrue(len(first.reference_graph()))
        self.server.index.update_buffer(self.model,
            self.model.read_text(encoding='utf-8') + '\n# changed\n', 1)
        next_context = self.resolver.resolve()
        self.assertIs(next_context.knowledge, first)
        self.assertEqual(self.service.registry_loads, 1)
        self.assertGreater(next_context.snapshot.revision, 0)
        # A reference edit changes only the normative capture, not OWL parsing.
        self.server.index.update_buffer(self.active_reference,
            PREFIX + 'ex:ActiveRef ex:p 2 .', 1)
        changed = self.resolver.resolve().knowledge
        self.assertNotEqual(first.revision, changed.revision)
        self.assertEqual(set(first.ontology_graph()), set(changed.ontology_graph()))
        self.assertNotEqual(set(first.reference_graph()), set(changed.reference_graph()))
        self.assertEqual(self.service.registry_loads, 1)

    def test_transport(self) -> None:
        """KC-03/04: restore identical registry, blank nodes and references."""
        first = self.resolver.resolve()
        data = encode_request('fixture_engine', first, {})
        module, restored, options = decode_request(data)
        self.assertEqual(module, 'fixture_engine')
        self.assertEqual(options, {})
        self.assertEqual(first.knowledge.revision, restored.knowledge.revision)
        self.assertEqual(first.knowledge.vocabulary.report(),
                         restored.knowledge.vocabulary.report())
        self.assertEqual(set(first.knowledge.ontology_graph()),
                         set(restored.knowledge.ontology_graph()))
        self.assertEqual(set(first.knowledge.reference_graph()),
                         set(restored.knowledge.reference_graph()))
        self.assertEqual(first.snapshot.revision, restored.snapshot.revision)
        altered = json.loads(data)
        altered['knowledge']['revision'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'revision'):
            decode_request(json.dumps(altered).encode('utf-8'))

    def test_atomic_reload_and_old_results(self) -> None:
        """KC-05: invalid reload retains last valid view, prevents old publication."""
        first = self.resolver.resolve().knowledge
        old_result = self.analyze()
        self.server.publish(old_result)
        self.assertTrue(any(params.get('diagnostics') for method, params in
                            self.notifications if method == 'textDocument/publishDiagnostics'))
        self.notifications.clear()
        self.core.write_text('broken RDF !', encoding='utf-8')
        self.watch(self.core)
        self.assertIs(self.service.current, first)
        self.assertTrue(self.service.error)
        self.assertIn('ex:SpecialFunction', self.suggestions())
        incomplete = self.analyze()
        self.assertEqual(incomplete['engines'][0]['status'], 'incomplete')
        self.core.write_text(CORE + 'ex:NewClass a owl:Class .', encoding='utf-8')
        self.watch(self.core)
        self.assertIsNone(self.service.error)
        self.assertNotEqual(self.service.current.revision, first.revision)
        self.assertIn('ex:NewClass', self.suggestions())
        self.notifications.clear()
        self.server.publish(old_result)
        self.assertFalse(any(params.get('diagnostics') for method, params in
                             self.notifications if method == 'textDocument/publishDiagnostics'))
        self.assertEqual(self.analyze()['engines'][0]['status'], 'completed')

    def test_inactive_catalog(self) -> None:
        """KC-02/05: inactive edits do not reload; explicit reload refreshes catalog."""
        first = self.service.current
        self.extra.write_text(INACTIVE + 'ex:InactiveNew a owl:Class .',
                              encoding='utf-8')
        self.watch(self.extra)
        self.assertEqual(self.service.registry_loads, 1)
        self.assertIs(self.service.current, first)
        self.assertTrue(self.server._knowledge_status()['catalogDirty'])
        status = self.server.handle('ddta/reloadKnowledge', {}, 1)
        self.assertFalse(status['catalogDirty'])
        self.assertNotEqual(status['knowledgeRevision'], first.revision)
        self.assertTrue(self.service.current.vocabulary.lookup(
            'urn:demo:InactiveNew', active_only=False))
        self.assertNotIn('ex:InactiveNew', self.suggestions())

    def test_shared_location(self) -> None:
        """KC-06: one locator resolves reference evidence and rejects stale revisions."""
        index = self.server.index
        revision = index.revision
        evidence = [{'kind': 'triple', 'graph': 'knowledge',
                     'subject': {'kind': 'iri', 'value': 'urn:demo:ActiveRef'},
                     'predicate': 'urn:demo:p',
                     'object': {'kind': 'literal', 'value': '1', 'language': None,
                                'datatype': 'http://www.w3.org/2001/XMLSchema#integer'},
                     'focus': 'object'}]
        locations = locate(index, evidence, revision=revision)
        self.assertEqual(len(locations), 1)
        self.assertEqual(locations[0].path, self.active_reference)
        start, end = locations[0].span
        self.assertEqual(index.documents[self.active_reference].text[start:end], '1')
        index.update_buffer(self.active_reference, '\n' +
            self.active_reference.read_text(encoding='utf-8'), 1)
        with self.assertRaisesRegex(ValueError, 'stale'):
            locate(index, evidence, revision=revision)
        with self.assertRaisesRegex(ValueError, 'stale'):
            locations[0].range(index)
        self.assertEqual(locate(index, evidence, revision=index.revision)[0].span,
                         (start + 1, end + 1))

    def test_invalid_reference(self) -> None:
        """KC-05: invalid reference buffers never replace valid knowledge."""
        first = self.service.current
        self.server.index.update_buffer(self.active_reference, 'broken RDF !', 1)
        context = self.resolver.resolve()
        self.assertIs(context.knowledge, first)
        self.assertTrue(context.knowledge_error)
        self.assertEqual(self.analyze()['engines'][0]['status'], 'incomplete')
        self.server.index.update_buffer(self.active_reference,
            PREFIX + 'ex:ActiveRef ex:p 3 .', 2)
        context = self.resolver.resolve()
        self.assertIsNone(context.knowledge_error)
        self.assertNotEqual(context.knowledge.revision, first.revision)
        self.assertEqual(self.service.registry_loads, 1)

    def test_explicit_config(self) -> None:
        """KC-01/02: reject missing/unknown modules and overlapping OWL sources."""
        for fields in ({'ontologyModules': {}, 'activeModules': []},
                       {'activeModules': ['unknown']},
                       {'model': ['model/*.ttl', 'owl/*.ttl']}):
            with self.subTest(fields=fields):
                self.config_path.write_text(json.dumps(dict(self.config, **fields)),
                                            encoding='utf-8')
                with self.assertRaises(ValueError):
                    ProjectConfig.load(self.project).sources()


if __name__ == '__main__':
    unittest.main()
