"""Exercise the actual stdio protocol and original Contracts worker."""
import json
import os
from unittest.mock import patch
import nturl2path
from pathlib import Path
from queue import Queue
import shutil
import subprocess
import sys
import tempfile
from threading import Thread
from time import monotonic
import unittest

from ddta_workspace.lsp_server import receive, position, offset, file_path, Server
from ddta_workspace.source_index import ParseIssue
from ddta_workspace.workspace import ExtractedDocument
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]


class ProtocolTests(unittest.TestCase):
    """Verify wire messages without requiring a graphical editor."""

    def test_positions(self):
        """VS-EDIT-03: Unicode offsets use UTF-16, not Python code points."""
        text = 'a😀b\nè'
        for i in range(len(text) + 1):
            self.assertEqual(offset(text, position(text, i)), i)

    def test_encoded_drive(self):
        """VS-DOC-01: VS Code URI drive normalization before Windows decoding."""
        with patch('ddta_workspace.lsp_server.url2pathname', wraps=nturl2path.url2pathname) as decoder:
            file_path('file:///c%3A/Users/A%20B/literal%2520.ttl')
            decoder.assert_called_once_with('/c:/Users/A%20B/literal%2520.ttl')
            self.assertEqual(nturl2path.url2pathname('/c:/Users/A%20B/literal%2520.ttl').lower(), 'c:\\users\\a b\\literal%20.ttl')

    def test_external_syntax(self):
        """VS-ENV-02: suppress duplicate syntax publication, not parser state."""
        path = ROOT / 'example.ttl'
        source = '# comment\ninvalid syntax'
        syntax = {'code': 'syntax', 'source': 'turtle', 'severity': 1,
                  'message': 'Expected dot', 'range': {
                      'start': {'line': 1, 'character': 0},
                      'end': {'line': 1, 'character': 1}}}
        # VS-DOC-03: exercise both an unavailable parser position and a
        # verified position supplied by the immutable document contract.
        for issue, expected_range in (
            (None, {'start': {'line': 0, 'character': 0},
                    'end': {'line': 0, 'character': 0}}),
            (ParseIssue((10, 11), 'Expected dot'), syntax['range']),
        ):
            with self.subTest(parse_issue=issue):
                doc = ExtractedDocument(
                    path=path, role='model', text=source, version=1,
                    triples=frozenset(), error='invalid syntax',
                    parse_issue=issue,
                )
                server = Server.__new__(Server)
                server.index = SimpleNamespace(documents={path: doc})
                server.open_uris = {}
                server.published = set()
                notifications = []
                server.notify = lambda method, params: notifications.append(params)
                server.external = None
                server.publish()
                fallback = notifications[-1]['diagnostics']
                self.assertEqual(len(fallback), 1)
                self.assertEqual(fallback[0]['code'], 'DDTA-PARSE')
                self.assertEqual(fallback[0]['range'], expected_range)
                self.assertEqual(notifications[-1]['version'], 1)
                if issue is not None:
                    self.assertIn(issue.reason, fallback[0]['message'])
                server.external = SimpleNamespace(
                    diagnostics=lambda *args: [syntax])
                server.publish()
                self.assertEqual(notifications[-1]['diagnostics'], [syntax])
                server.external = None
                server.publish()
                self.assertEqual(notifications[-1]['diagnostics'], fallback)
                self.assertEqual(doc.error, 'invalid syntax')
                self.assertEqual(doc.parse_issue, issue)

    def test_session(self):
        """VS-RC-02, VS-MOD-04, VS-RPT-01: live edit and manual report."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            project = root / 'project'
            shutil.copytree(ROOT / 'examples' / 'contract-project', project)
            config = project / 'ddta-project.yaml'
            framework = Path(os.environ['DDTA_ONTOLOGY_TOOL']).resolve().parents[1]
            config.write_text(config.read_text().replace('../../../..', json.dumps(str(framework))), encoding='utf-8')
            schema = project / 'schema.ttl'
            with config.open('a', encoding='utf-8') as stream:
                stream.write('\nontologyModules: {core: schema.ttl}\nactiveModules: [core]\n')
            schema.write_text('@prefix d: <https://w3id.org/ddta/core#> . @prefix owl: <http://www.w3.org/2002/07/owl#> . @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> . d:Function a owl:Class . d:Contract a owl:Class . d:hasOutputContract a owl:ObjectProperty ; rdfs:domain d:Function ; rdfs:range d:Contract ; rdfs:comment \"contract description\" .', encoding='utf-8')
            # Match the extension's environment: server and common on PYTHONPATH.
            # The worker must resolve dependencies from the project configuration.
            deployment = root / 'deployment'
            shutil.copytree(ROOT / 'server', deployment / 'server')
            shutil.copytree(ROOT.parent / 'common', deployment / 'common')
            env = dict(os.environ, PYTHONPATH=os.pathsep.join((
                str(deployment / 'server'), str(deployment / 'common'))))
            process = subprocess.Popen([sys.executable, '-B', '-m', 'ddta_workspace.lsp_server', '--project', str(project), '--output', str(root / 'reports')], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env, cwd=project)
            messages = Queue()
            def read():
                while (message := receive(process.stdout)) is not None:
                    messages.put(message)
            Thread(target=read, daemon=True).start()
            def send(method, params=None, id=None):
                message = {'jsonrpc': '2.0', 'method': method, 'params': params or {}}
                if id is not None:
                    message['id'] = id
                body = json.dumps(message).encode()
                process.stdin.write(f'Content-Length: {len(body)}\r\n\r\n'.encode() + body)
                process.stdin.flush()
            def wait(predicate):
                deadline = monotonic() + 25
                while monotonic() < deadline:
                    message = messages.get(timeout=max(0.01, deadline - monotonic()))
                    if predicate(message):
                        return message
                self.fail('Expected message not received')
            try:
                send('initialize', id=1)
                self.assertIn('capabilities', wait(lambda m: m.get('id') == 1)['result'])
                send('initialized')
                first = wait(lambda m: any(d.get('code') == 'DDTA-RC-NO-SEMANTIC-OVERLAP' for d in m.get('params', {}).get('diagnostics', [])))
                uri = first['params']['uri']
                path = project / 'model' / 'elements.ttl'
                text = path.read_text()
                send('textDocument/didOpen', {'textDocument': {'uri': path.as_uri(), 'text': text, 'version': 1}})
                send('textDocument/didChange', {'textDocument': {'uri': path.as_uri(), 'version': 2}, 'contentChanges': [{'text': text.replace('Pressure', 'Temperature')}]})
                send('ddta/analyze', id=2)
                report = wait(lambda m: m.get('id') == 2)
                self.assertIn('result', report)
                data = json.loads(next((root / 'reports').rglob('report.json')).read_text())
                self.assertEqual(data['engines'][0]['status'], 'completed')
                self.assertFalse(any(d['code'] == 'DDTA-RC-NO-SEMANTIC-OVERLAP' for f in data['engines'][0]['result']['functions'] for d in f['diagnostics']))
                send('ddta/listEngines', id=30)
                states = wait(lambda m: m.get('id') == 30)['result']
                self.assertTrue(next(s for s in states if s['id'] == 'contracts')['enabled'])
                send('ddta/setEngineEnabled', {'id': 'contracts', 'enabled': False}, 3)
                states = wait(lambda m: m.get('id') == 3)['result']
                self.assertFalse(next(s for s in states if s['id'] == 'contracts')['enabled'])
                functions = project / 'model' / 'functions.ttl'
                # Real VS Code uses an encoded drive colon and may send CRLF.
                functions_uri = functions.as_uri()
                if os.name == 'nt':
                    functions_uri = 'file:' + functions_uri[5:].replace(':/', '%3A/', 1)
                original = functions.read_text().replace('\n', '\r\n')
                send('textDocument/didOpen', {'textDocument': {'uri': functions_uri, 'text': original, 'version': 1}})
                for version, suffix, expected in (
                    (2, 'ex:New a d:Fun', 'd:Function'),
                    (3, 'ex:New a d:Function ;\r\n    d:', 'd:hasOutputContract'),
                    (4, 'ex:New a d:Function ; d:hasOutputContract ex:', 'ex:Output'),
                ):
                    partial = original + '\r\n' + suffix
                    send('textDocument/didChange', {'textDocument': {'uri': functions_uri, 'version': version}, 'contentChanges': [{'text': partial}]})
                    send('textDocument/completion', {'textDocument': {'uri': functions_uri}, 'position': position(partial, len(partial))}, 10 + version)
                    response = wait(lambda m: m.get('id') == 10 + version)
                    self.assertIn(expected, [s['label'] for s in response['result']])
                send('textDocument/hover', {'textDocument': {'uri': functions_uri}, 'position': position(partial, partial.index('d:hasOutputContract') + 4)}, 20)
                self.assertEqual(wait(lambda m: m.get('id') == 20)['result']['contents']['value'], 'contract description')
                send('ddta/health', id=21)
                self.assertFalse(wait(lambda m: m.get('id') == 21)['result']['parseComplete'])
                # VS-EDIT-02/03: an identity declared in the same unsaved file.
                local = original + '\r\n# 😀\r\nex:LocalOutput a d:Contract .'
                partial = local + '\r\nex:New a d:Function ; d:hasOutputContract ex:LocalOut'
                send('textDocument/didChange', {'textDocument': {'uri': functions_uri, 'version': 5}, 'contentChanges': [{'text': partial}]})
                send('textDocument/completion', {'textDocument': {'uri': functions_uri}, 'position': position(partial, len(partial))}, 23)
                response = wait(lambda m: m.get('id') == 23)
                self.assertEqual([s['label'] for s in response['result']], ['ex:LocalOutput'])
                edit = response['result'][0]['textEdit']
                self.assertEqual(partial[offset(partial, edit['range']['start']):
                                         offset(partial, edit['range']['end'])], 'ex:LocalOut')
                send('ddta/health', id=24)
                self.assertFalse(wait(lambda m: m.get('id') == 24)['result']['parseComplete'])
                completed = original + '\r\nex:New a d:Function ; d:hasOutputContract ex:Output .'
                send('textDocument/didChange', {'textDocument': {'uri': functions_uri, 'version': 6}, 'contentChanges': [{'text': completed}]})
                cleared = wait(lambda m: m.get('method') == 'textDocument/publishDiagnostics' and m.get('params', {}).get('uri') == functions_uri and m['params'].get('version') == 6)
                self.assertEqual(cleared['params']['diagnostics'], [])
                send('ddta/health', id=22)
                self.assertTrue(wait(lambda m: m.get('id') == 22)['result']['parseComplete'])
                send('shutdown', id=5)
                wait(lambda m: m.get('id') == 5)
                send('exit')
                self.assertEqual(process.wait(timeout=10), 0)
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
                process.stdin.close()
                process.stdout.close()
