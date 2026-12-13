"""VS-MOD-04: generic session controls over registered workers."""
from concurrent.futures import Future
import json
from pathlib import Path
import shutil
import sys
import tempfile
from time import monotonic, sleep
import unittest

from prepare import ROOT, prepare


class EngineControlsTests(unittest.TestCase):
    """Use a disposable framework, actual server and independent workers."""

    @classmethod
    def setUpClass(cls) -> None:
        """Prepare one candidate and register an existing synthetic fixture."""
        directory = tempfile.TemporaryDirectory(prefix='ddta-se07c1-')
        cls.addClassCleanup(directory.cleanup)
        cls.project = prepare(Path(directory.name) / 'candidate')
        cls.framework = cls.project.parent / 'framework/tesiStabile'
        tools = cls.framework / 'tools'
        sys.path[:0] = [str(tools / name) for name in (
            'vscode-tool/server', 'common', 'diagnostic-tool',
            'vocabulary-tool', 'ontology-tool', 'pattern-tool', 'security-tool')]
        cls.profile = cls.project / 'analysis-profile.yaml'
        cls.profile.write_text(json.dumps({'engines': [
            {'id': 'security', 'enabled': True, 'timeout': 60,
             'options': {'diagnosticPolicy': 'design'}},
            {'id': 'patterns', 'enabled': False, 'timeout': 42,
             'options': {'inference': 'rdfs-chain'}},
            {'id': 'unavailable-test', 'enabled': False},
        ]}), encoding='utf-8')
        cls.model = cls.project / 'model/plate.ttl'
        shutil.copyfile(ROOT / 'examples/security/plate-gate/01_PLAIN.ttl', cls.model)
        (cls.project / 'model/native.ttl').write_text(
            '@prefix d: <https://w3id.org/ddta/core#> .\n'
            '<urn:demo:Result> d:maxOccurs <urn:demo:Pressure> .\n',
            encoding='utf-8')
        manifest = tools / 'vscode-tool/server/engines.json'
        data = json.loads(manifest.read_text(encoding='utf-8'))
        data['engines']['native-test'] = {
            'module': 'fixture_findings', 'importRoots': ['../tests']}
        manifest.write_text(json.dumps(data), encoding='utf-8')

    def setUp(self) -> None:
        """Start a fresh session and capture real publication notifications."""
        from ddta_workspace.lsp_server import Server

        self.server = Server(self.project, self.project.parent / 'reports')
        self.addCleanup(self.server.pool.shutdown)
        self.notifications = {}
        self.server.notify = self.notify
        self.original_profile = self.profile.read_bytes()

    def notify(self, method: str, params: dict) -> None:
        """Track the latest published diagnostics for each URI."""
        if method == 'textDocument/publishDiagnostics':
            self.notifications[params['uri']] = params['diagnostics']

    def states(self) -> dict:
        """Read the generic list through the LSP dispatch method."""
        return {row['id']: row for row in
                self.server.handle('ddta/listEngines', {}, 1)}

    def toggle(self, name: str, enabled: bool) -> dict:
        """Set exactly one engine through the generic LSP dispatch method."""
        return {row['id']: row for row in self.server.handle(
            'ddta/setEngineEnabled', {'id': name, 'enabled': enabled}, 2)}

    def finish(self) -> dict:
        """Drive the real coordinator until the current job is published."""
        deadline = monotonic() + 90
        while monotonic() < deadline:
            self.server.tick()
            if self.server.future is None and self.server.last_results is not None:
                if self.server.due == float('inf'):
                    return self.server.last_results
            sleep(0.03)
        self.fail('Current engine job did not finish')

    def sources(self) -> set[str]:
        """Return sources of actual diagnostics currently visible to the client."""
        return {item['source'] for values in self.notifications.values()
                for item in values}

    def test_registry_and_profile(self) -> None:
        """Discover registered IDs, keep options and never rewrite the profile."""
        states = self.states()
        self.assertTrue(states['security']['enabled'])
        self.assertTrue(states['native-test']['registered'])
        self.assertFalse(states['native-test']['configured'])
        self.assertFalse(states['native-test']['enabled'])
        self.assertFalse(states['vocabulary']['configured'])
        self.assertFalse(states['vocabulary']['enabled'])
        self.assertFalse(states['unavailable-test']['registered'])
        self.toggle('patterns', True)
        request = next(r for r in self.server.requests if r.id == 'patterns')
        self.assertEqual(request.options, {'inference': 'rdfs-chain'})
        self.assertEqual(request.timeout, 42)
        self.toggle('vocabulary', True)
        request = next(r for r in self.server.requests if r.id == 'vocabulary')
        self.assertEqual((request.enabled, request.timeout, request.options),
                         (True, 30, {}))
        self.assertEqual(self.original_profile, self.profile.read_bytes())
        generation = self.server.generation
        self.toggle('vocabulary', True)
        self.assertEqual(self.server.generation, generation)

    def test_invalid_requests(self) -> None:
        """Reject unknown IDs, unavailable activation and invalid flags."""
        before = self.server.requests
        for params in ({'id': 'unknown', 'enabled': True},
                       {'id': 'unavailable-test', 'enabled': True},
                       {'id': 'security', 'enabled': 'false'},
                       {'id': 'security'},
                       {'id': 'security', 'enabled': True, 'extra': 1}):
            with self.subTest(params=params), self.assertRaises(ValueError):
                self.server.handle('ddta/setEngineEnabled', params, 2)
        self.assertEqual(self.server.requests, before)
        self.assertEqual(self.server.generation, 0)
        with self.assertRaises(NotImplementedError):
            self.server.handle('ddta/setContracts', {'enabled': False}, 2)

    def test_real_workers_and_stale_generation(self) -> None:
        """Toggle SECURITY and a registry-only peer, retaining current findings."""
        self.toggle('native-test', True)
        self.server.handle('initialized', {}, None)
        initial = self.finish()
        self.assertEqual({e['id']: e['status'] for e in initial['engines']},
                         {'security': 'completed', 'native-test': 'completed',
                          'patterns': 'disabled', 'unavailable-test': 'disabled'})
        self.assertIn('DDTA security', self.sources())
        self.assertIn('DDTA native-test', self.sources())
        # Replay an actually computed result at a superseded generation to
        # exercise the same publication gate without a timing-dependent race.
        previous_generation = self.server.generation
        old = Future()
        old.set_result(initial)
        self.server.future = old
        self.server.job_generation = previous_generation
        self.server.job_id = None
        self.toggle('security', False)
        self.assertNotIn('DDTA security', self.sources())
        self.assertIn('DDTA native-test', self.sources())
        self.server.tick()
        self.assertNotIn('DDTA security', self.sources())
        self.assertIn('DDTA native-test', self.sources())
        disabled = self.finish()
        self.assertEqual(next(e for e in disabled['engines']
                              if e['id'] == 'security')['status'], 'disabled')
        self.toggle('security', True)
        restored = self.finish()
        self.assertEqual(next(e for e in restored['engines']
                              if e['id'] == 'security')['status'], 'completed')
        self.assertIn('DDTA security', self.sources())
        self.toggle('native-test', False)
        self.assertNotIn('DDTA native-test', self.sources())
        self.assertIn('DDTA security', self.sources())
        self.assertEqual(self.original_profile, self.profile.read_bytes())


if __name__ == '__main__':
    unittest.main(verbosity=2)
