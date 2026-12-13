"""Final integration: actual stdio authoring and a joint engine profile."""
import json
import os
from pathlib import Path
from importlib.util import find_spec
from queue import Queue, Empty
import subprocess
import sys
import tempfile
from threading import Thread
from time import monotonic
import unittest
from typing import Callable

from prepare import ROOT, prepare
from prepare_final_trial import configure_trial


class IntegrationClosureTests(unittest.TestCase):
    """Use production adapters and disposable project sources."""

    @classmethod
    def setUpClass(cls) -> None:
        """Prepare the candidate and explicit import roots."""
        directory = tempfile.TemporaryDirectory(prefix='ddta-final-')
        cls.addClassCleanup(directory.cleanup)
        cls.project = prepare(Path(directory.name) / 'candidate')
        cls.framework = cls.project.parent / 'framework/tesiStabile'
        cls.tools = cls.framework / 'tools'
        cls.paths = [str(cls.tools / name) for name in (
            'vscode-tool/server', 'common', 'diagnostic-tool',
            'vocabulary-tool', 'ontology-tool', 'pattern-tool',
            'shacl-tool', 'security-tool')]
        sys.path[:0] = cls.paths

    def setUp(self) -> None:
        """Restore sources changed by each test."""
        self.model = self.project / 'model/plate.ttl'
        self.profile = self.project / 'analysis-profile.yaml'
        self.config = self.project / 'ddta-project.yaml'
        self.policy = self.project / 'normative/policies/POLICIES.yaml'
        for path in (self.model, self.profile, self.config, self.policy):
            self.addCleanup(path.write_bytes, path.read_bytes())

    def test_automatic_stdio(self) -> None:
        """Verify actual automatic diagnosis, unsaved repair and relocation."""
        from ddta_workspace.lsp_server import receive, offset

        # A persistent peer finding confirms a completed fresh analysis,
        # rather than merely the immediate invalidation of old findings.
        sentinel = '\nex:PlateTransitPayload ddta:UnknownForIntegrationTest 1 .\n'
        examples = ROOT / 'examples/security/plate-gate'
        plain = (examples / '01_PLAIN.ttl').read_text(encoding='utf-8') + sentinel
        protected = (examples / '04_BOTH.ttl').read_text(encoding='utf-8') + sentinel
        self.model.write_text(plain, encoding='utf-8')
        original = self.model.read_bytes()
        self.profile.write_text(json.dumps({'engines': [
            {'id': 'security', 'timeout': 60},
            {'id': 'vocabulary', 'timeout': 60, 'options': {
                'controlledNamespaces': ['https://w3id.org/ddta/core#']}},
        ]}), encoding='utf-8')
        profile_bytes = self.profile.read_bytes()
        env = dict(os.environ, PYTHONPATH=os.pathsep.join(self.paths))
        process = subprocess.Popen([
            sys.executable, '-B', '-m', 'ddta_workspace.lsp_server',
            '--project', str(self.project), '--output',
            str(self.project.parent / 'stdio-reports')],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            cwd=self.project, env=env)
        messages = Queue()

        def read() -> None:
            """Read framed protocol messages until EOF."""
            try:
                while (message := receive(process.stdout)) is not None:
                    messages.put(message)
            finally:
                messages.put(None)

        reader = Thread(target=read, daemon=True)
        reader.start()

        def send(method: str, params: dict | None = None,
                 request_id: int | None = None) -> None:
            """Send a framed JSON-RPC request or notification."""
            value = {'jsonrpc': '2.0', 'method': method, 'params': params or {}}
            if request_id is not None:
                value['id'] = request_id
            body = json.dumps(value).encode('utf-8')
            process.stdin.write(
                f'Content-Length: {len(body)}\r\n\r\n'.encode() + body)
            process.stdin.flush()

        def wait(predicate: Callable[[dict], bool]) -> dict:
            """Wait for a specific event with a bounded deadline."""
            deadline = monotonic() + 150
            recent = []
            while monotonic() < deadline:
                try:
                    item = messages.get(timeout=max(0.01, deadline - monotonic()))
                except Empty:
                    break
                if item is None:
                    self.fail(f'LSP exited: {recent[-4:]}')
                if predicate(item):
                    return item
                recent.append(item)
            self.fail(f'Expected LSP event not received: {recent[-4:]}')

        uri = self.model.as_uri()
        if os.name == 'nt':
            uri = 'file:' + uri[5:].replace(':/', '%3A/', 1)

        def publication(version: int, expected: bool) -> list[dict]:
            """Require the fresh peer finding and expected SECURITY state."""
            def matches(message: dict) -> bool:
                """Match a document publication, not a response or log."""
                params = message.get('params', {})
                rows = params.get('diagnostics', [])
                return (message.get('method') == 'textDocument/publishDiagnostics'
                        and params.get('uri') == uri
                        and params.get('version') == version
                        and any(row.get('code') == 'VOC-UNKNOWN-TERM' for row in rows)
                        and any(row.get('source') == 'DDTA security'
                                for row in rows) == expected)
            return wait(matches)['params']['diagnostics']

        def check_requirement(rows: list[dict], text: str) -> None:
            """Verify exact primary range and design severity."""
            security = [row for row in rows if row.get('source') == 'DDTA security']
            explicit = [row for row in security
                        if row['code'] == 'SEC-GOAL-NOT-DEMONSTRATED'
                        and text[offset(text, row['range']['start']):
                                 offset(text, row['range']['end'])] == 'sec:requiresGoal']
            self.assertTrue(explicit, security)
            self.assertEqual(explicit[0]['severity'], 2)

        def change(version: int, text: str) -> None:
            """Replace only the editor buffer."""
            send('textDocument/didChange', {
                'textDocument': {'uri': uri, 'version': version},
                'contentChanges': [{'text': text}]})

        try:
            send('initialize', request_id=1)
            self.assertIn('capabilities', wait(lambda m: m.get('id') == 1)['result'])
            send('initialized')
            send('textDocument/didOpen', {'textDocument': {
                'uri': uri, 'version': 1, 'text': plain}})
            check_requirement(publication(1, True), plain)
            change(2, protected)
            publication(2, False)
            # After the automatic event, inspect the same revision through
            # the existing manual report to exclude a silent worker failure.
            send('ddta/analyze', request_id=5)
            response = wait(lambda m: m.get('id') == 5)
            self.assertIn('result', response, response)
            report_path = next((self.project.parent / 'stdio-reports').rglob('report.json'))
            report = json.loads(report_path.read_text(encoding='utf-8'))
            self.assertFalse(report['obsolete'])
            security = next(row for row in report['engines'] if row['id'] == 'security')
            self.assertEqual(security['status'], 'completed', security)
            goals = security['result']['payload']['goalEvaluations']
            self.assertTrue(goals)
            self.assertTrue(all(row['status'] == 'covered' for row in goals), goals)
            relocated = '\n# unsaved relocation\n' + plain
            change(3, relocated)
            check_requirement(publication(3, True), relocated)
            send('ddta/setEngineEnabled', {'id': 'security', 'enabled': False}, 2)
            state = wait(lambda m: m.get('id') == 2)['result']
            self.assertFalse(next(row for row in state if row['id'] == 'security')['enabled'])
            publication(3, False)
            send('ddta/setEngineEnabled', {'id': 'security', 'enabled': True}, 3)
            state = wait(lambda m: m.get('id') == 3)['result']
            self.assertTrue(next(row for row in state if row['id'] == 'security')['enabled'])
            check_requirement(publication(3, True), relocated)
            self.assertEqual(self.model.read_bytes(), original)
            self.assertEqual(self.profile.read_bytes(), profile_bytes)
            # All three edit-triggered publications preceded any manual
            # request for their revision; only the repaired result was inspected.
            send('shutdown', request_id=4)
            wait(lambda m: m.get('id') == 4)
            send('exit')
            self.assertEqual(process.wait(timeout=30), 0)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()
            process.stdin.close()
            process.stdout.close()
            reader.join(timeout=5)

    def test_five_engine_profile(self) -> None:
        """Verify all five adapters and isolated SECURITY acquisition failure."""
        from ddta_workspace.lsp_server import Server, FrozenResolver
        from ddta_workspace.analysis import EngineManager

        configure_trial(self.project, self.framework, protected=True)
        server = Server(self.project, self.project.parent / 'joint-reports')
        self.addCleanup(server.pool.shutdown)
        manager = EngineManager(framework_root=self.framework)

        def run() -> dict:
            """Capture one shared context and retain each engine outcome."""
            result = manager.analyze(FrozenResolver(server.index, server.knowledge),
                                     server.requests)
            return {row['id']: row for row in result['engines']}

        has_shacl = find_spec("pyshacl") is not None
        expected = dict.fromkeys(('contracts', 'vocabulary', 'patterns',
                                  'shacl', 'security'), 'completed')
        if not has_shacl:
            expected['shacl'] = 'incomplete'
        first = run()
        self.assertEqual({k: v['status'] for k, v in first.items()}, expected,
                         {k: v.get('error') for k, v in first.items()})
        self.policy.write_text('invalid: policy\n', encoding='utf-8')
        server.knowledge.refresh(server.index.snapshot(), reload_security=True)
        second = run()
        self.assertEqual({k: v['status'] for k, v in second.items()},
                         {**expected, 'security': 'incomplete'})
        # Compare classifications, not serialized SHACL blank-node identities.
        for key in sorted(expected.keys() - {'security', 'shacl'}):
            # The global knowledge revision must change on failed acquisition;
            # it is not part of the specialist's recognition result.
            before = dict(first[key]['result'])
            after = dict(second[key]['result'])
            before.pop('knowledgeRevision', None)
            after.pop('knowledgeRevision', None)
            self.assertEqual(before, after, key)
        if has_shacl:
            for run_result in (first, second):
                payload = run_result['shacl']['result']
                self.assertFalse(payload['nativeConforms'])
                self.assertTrue(payload['projectionComplete'])
                self.assertGreater(payload['findingCount'], 0)
        else:
            # Verify actual isolation even locally, then fail explicitly so
            # reproduce.py cannot count an incomplete run as a passing test.
            self.fail('Four engines and isolation verified; pyshacl missing, '
                      'five-engine positive regression incomplete')


if __name__ == '__main__':
    unittest.main(verbosity=2)
