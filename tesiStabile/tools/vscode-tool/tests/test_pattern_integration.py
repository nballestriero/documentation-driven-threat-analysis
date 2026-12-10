"""Exercise real catalogs, captured graphs and independent Pattern workers."""
from dataclasses import replace
from importlib.util import find_spec
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from ddta_engine.base import DDTAEngine
from ddta_workspace import ContextResolver, ProjectConfig, ProjectIndex
from ddta_workspace.analysis import EngineManager, EngineRequest
from ddta_workspace.lsp_server import Server
from ddta_workspace.source_locator import locate
from ddta_workspace.worker_protocol import decode_request, encode_request
from pattern_adapter import PatternAdapter
from pattern_engine import discover, resolve, run_pattern
from pattern_knowledge import restore

ROOT = Path(__file__).resolve().parents[3]
CORE = 'PAT-COMM-01'
CRYPTO = 'PAT-CRYPTO-TRANSMISSION-01'
EXAMPLES = ROOT / 'examples/patterns/transmission'


class PatternIntegrationTests(unittest.TestCase):
    """PAT-INT-01–06: real models, without a mocked recognition algorithm."""

    @classmethod
    def setUpClass(cls) -> None:
        """Generate actual ontology vocabulary once for the class."""
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.owl = Path(tmp.name)
        subprocess.run([sys.executable, str(ROOT/'tools/ontology-tool/ontology_from_md.py'),
                        '--source', str(ROOT/'ontologies/core/DDTA_CORE.md'),
                        '--source', str(ROOT/'ontologies/cryptography/DDTA_CRYPTOGRAPHY.md'),
                        '--source', str(ROOT/'ontologies/cryptography/DDTA_CRYPTOGRAPHY_CONTRACTS.md'),
                        '--generate', '--output-dir', str(cls.owl)], check=True,
                       capture_output=True)

    def setUp(self) -> None:
        """Create a disposable project with explicitly selected sources."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.project = self.root/'project'
        self.project.mkdir()
        shutil.copytree(self.owl, self.project/'owl')
        shutil.copytree(ROOT/'ontologies/patterns', self.project/'patterns')
        crypto = self.project/'crypto'
        crypto.mkdir()
        shutil.copytree(ROOT/'ontologies/cryptography/patterns', crypto/'patterns')
        self.crypto_catalog = crypto/'DDTA_CRYPTOGRAPHY_PATTERNS.md'
        shutil.copyfile(ROOT/'ontologies/cryptography/DDTA_CRYPTOGRAPHY_PATTERNS.md', self.crypto_catalog)
        self.core_catalog = self.project/'patterns/DDTA_COMMUNICATION_PATTERNS.md'
        self.definition = crypto/'patterns/PAT_CRYPTO_TRANSMISSION_01.ttl'
        (self.project/'model').mkdir()
        self.model = self.project/'model/project.ttl'
        shutil.copyfile(EXAMPLES/'04_INFERRED.ttl', self.model)
        self.config = {'project': 'pattern-integration', 'frameworkRoot': str(ROOT),
                       'model': ['model/*.ttl'], 'knowledge': [],
                       'ontologyModules': {'core': 'owl/core.ttl',
                                           'cryptography': 'owl/cryptography.ttl'},
                       'activeModules': ['core', 'cryptography'],
                       'patterns': {'experimental': True, 'moduleSources': {
                           'core': ['patterns/DDTA_COMMUNICATION_PATTERNS.md'],
                           'cryptography': ['crypto/DDTA_CRYPTOGRAPHY_PATTERNS.md']}}}
        self.write_config()
        (self.project/'analysis-profile.yaml').write_text('engines: []\n', encoding='utf-8')
        self.manager = EngineManager()
        self.request = EngineRequest('patterns', options={'inference': 'rdfs-chain'})

    def write_config(self) -> None:
        """Write explicit selection, never infer modules from RDF prefixes."""
        (self.project/'ddta-project.yaml').write_text(json.dumps(self.config), encoding='utf-8')

    def resolver(self) -> ContextResolver:
        """Create the shared index and normative acquisition service."""
        index = ProjectIndex(ProjectConfig.load(self.project))
        index.refresh()
        return ContextResolver(index)

    def run_patterns(self, context, request=None):
        """Require a successful real registered worker execution."""
        result = self.manager.run(context, request or self.request)
        self.assertEqual(result['status'], 'completed', result)
        self.assertEqual(result['findings'], [])
        self.assertEqual(result['protocolVersion'], 1)
        return {row['id']: row for row in result['result']['patterns']}

    def test_native_equivalence_and_transport(self) -> None:
        """PAT-INT-02/03: inherited graphs and results equal standalone API."""
        resolver = self.resolver()
        context = resolver.resolve()
        self.assertTrue(issubclass(PatternAdapter, DDTAEngine))
        self.assertIsNone(context.knowledge.component_error('patterns'))
        artifact = context.knowledge.artifact('patterns')
        _, decoded, _ = decode_request(encode_request('pattern_adapter', context, {}))
        self.assertEqual(decoded.knowledge.revision, context.knowledge.revision)
        self.assertEqual(decoded.knowledge.artifact('patterns'), artifact)
        registry = discover([self.core_catalog, self.crypto_catalog])
        results = self.run_patterns(context)
        for entry in artifact.metadata()['patterns']:
            key = entry['id']
            pattern = resolve(registry, key, True)
            native = run_pattern(pattern, context.snapshot.graph('model'),
                                 context.knowledge.ontology_graph(),
                                 context.knowledge.active_modules, 'rdfs-chain')
            self.assertEqual(results[key]['native'], native)
            self.assertEqual(native['matchCount'], 1)
            self.assertEqual(set(restore(artifact.graph(), entry)['graph']), set(pattern['graph']))
        self.assertEqual([len(entry['membership']) for entry in artifact.metadata()['patterns']], [40, 45])
        self.assertEqual(self.manager.run(context, replace(self.request, enabled=False))['status'], 'disabled')
        self.assertEqual(self.manager.run(context, replace(self.request, options={'patternIds': ['unknown']}))['status'], 'failed')
        self.assertEqual(self.run_patterns(context, EngineRequest('patterns', options={'inference': 'none'}))[CRYPTO]['native']['matchCount'], 0)

    def test_location_and_model_edit(self) -> None:
        """PAT-INT-04: no inferred assertion or invented source coordinate."""
        resolver = self.resolver()
        context = resolver.resolve()
        row = self.run_patterns(context)[CRYPTO]
        native = row['native']['matches'][0]['evidence']
        anchors = row['matchEvidence'][0]['semanticEvidence']
        self.assertEqual(len(native), 45)
        self.assertEqual(len(anchors), 44)
        locations = locate(resolver.index, anchors, revision=context.snapshot.revision)
        self.assertTrue(locations)
        self.assertTrue(all(loc.path == self.model and loc.precision == 'term' for loc in locations))
        text = self.model.read_text(encoding='utf-8')
        resolver.index.update_buffer(self.model, '\n' + text, 1)
        moved = resolver.resolve()
        self.assertEqual(moved.knowledge.revision, context.knowledge.revision)
        self.assertEqual(resolver.knowledge.pattern_loads, 1)
        with self.assertRaisesRegex(ValueError, 'stale'):
            locate(resolver.index, anchors, revision=context.snapshot.revision)
        self.assertEqual(self.run_patterns(moved)[CRYPTO]['native'], row['native'])
        resolver.index.update_buffer(self.model, (EXAMPLES/'05_BROKEN.ttl').read_text(encoding='utf-8'), 2)
        self.assertEqual(self.run_patterns(resolver.resolve())[CRYPTO]['native']['matchCount'], 0)

    def test_selection_and_isolation(self) -> None:
        """PAT-INT-01/05: inactive catalogs ignored; proposed requires opt-in."""
        self.config['activeModules'] = ['core']
        self.crypto_catalog.write_text('broken', encoding='utf-8')
        self.write_config()
        context = self.resolver().resolve()
        self.assertEqual(set(self.run_patterns(context)), {CORE})
        self.config['patterns']['experimental'] = False
        self.write_config()
        context = self.resolver().resolve()
        self.assertEqual(self.run_patterns(context), {})
        self.assertEqual(context.knowledge.artifact('patterns').metadata()['excludedProposed'], [CORE])
        self.config['patterns']['moduleSources'] = {'core': ['crypto/DDTA_CRYPTOGRAPHY_PATTERNS.md']}
        self.write_config()
        context = self.resolver().resolve()
        self.assertEqual(self.manager.run(context, self.request)['status'], 'incomplete')
        self.assertEqual(self.manager.run(context, EngineRequest('contracts'))['status'], 'completed')

    def test_saved_dependency_reload_and_repair(self) -> None:
        """PAT-INT-05: reject stale artifact, restore after missing TTL repair."""
        server = Server(self.project, self.root/'reports')
        self.addCleanup(server.pool.shutdown)
        server.notify = lambda *args: None
        original = self.definition.read_text(encoding='utf-8')
        resolver = ContextResolver(server.index, server.knowledge)
        before = resolver.resolve()
        self.assertIn(self.definition, server.knowledge.pattern_paths())
        self.definition.unlink()
        server.handle('workspace/didChangeWatchedFiles', {'changes': [{'uri': self.definition.as_uri(), 'type': 3}]}, None)
        failed = resolver.resolve()
        self.assertNotEqual(before.knowledge.revision, failed.knowledge.revision)
        self.assertEqual(self.manager.run(failed, self.request)['status'], 'incomplete')
        self.assertIn(self.definition, server.knowledge.pattern_paths())
        self.assertEqual(self.manager.run(failed, EngineRequest('contracts'))['status'], 'completed')
        self.definition.write_text(original, encoding='utf-8')
        server.handle('workspace/didChangeWatchedFiles', {'changes': [{'uri': self.definition.as_uri(), 'type': 1}]}, None)
        self.assertEqual(self.run_patterns(resolver.resolve())[CRYPTO]['native']['matchCount'], 1)
        self.assertEqual(server.knowledge.pattern_loads, 3)

    def test_new_card_and_joint_profile(self) -> None:
        """PAT-INT-06: new declarative card and independent existing engines."""
        (self.core_catalog.parent/'new.ttl').write_text(
            '<urn:role:new> a <https://w3id.org/ddta/core#Function> .\n', encoding='utf-8')
        with self.core_catalog.open('a', encoding='utf-8') as stream:
            stream.write('''\n```yaml ddta-pattern
record: pattern
id: NEW
iri: urn:pattern:new
module: core
category: test
status: approved
requires: [core]
definition: {format: turtle, file: new.ttl}
variables: {namespace: 'urn:role:'}
inference: none
```\n''')
        resolver = self.resolver()
        context = resolver.resolve()
        self.assertGreater(self.run_patterns(context)['NEW']['native']['matchCount'], 0)
        contracts = EngineRequest('contracts')
        vocabulary = EngineRequest('vocabulary', options={'controlledNamespaces': ['https://w3id.org/ddta/core#']})
        profile = self.manager.analyze(resolver, (contracts, vocabulary, self.request))
        self.assertEqual([item['status'] for item in profile['engines']], ['completed']*3)
        for req, row in zip((contracts, vocabulary), profile['engines']):
            self.assertEqual(row['result'], self.manager.run(context, req)['result'])

    @unittest.skipUnless(find_spec('pyshacl'), 'Requires real pySHACL')
    def test_joint_shacl_profile(self) -> None:
        """PAT-INT-06: run all four motors against one acquired context."""
        self.config['shacl'] = {'generate': True, 'mode': 'candidate', 'moduleSources': {}}
        self.write_config()
        resolver = self.resolver()
        profile = self.manager.analyze(resolver, (EngineRequest('contracts'),
            EngineRequest('vocabulary', options={'controlledNamespaces': ['https://w3id.org/ddta/core#']}),
            EngineRequest('shacl', timeout=90), self.request))
        self.assertEqual([row['status'] for row in profile['engines']], ['completed']*4, profile['engines'])
        self.assertEqual(profile['engines'][3]['findings'], [])
