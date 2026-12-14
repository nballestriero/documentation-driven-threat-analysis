"""WP02-BUG-02: actual RDF acquisition and LSP fallback (VS-DOC-03/VS-EDIT-03)."""
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from ddta_workspace.lsp_server import Server
from ddta_workspace.workspace import ProjectConfig, ProjectIndex

ROOT = Path(os.environ.get(
    'DDTA_TEST_FRAMEWORK_ROOT', str(Path(__file__).resolve().parents[3])
)).resolve()
PREFIX = '@prefix demo: <urn:demo:> .\n'
VALID = PREFIX + 'demo:item demo:amount 1 .\n'
INVALID = PREFIX + '\ndemo:item a demo:Measurement ;\n    unknown:amount 1 .\n'


class ParseLocationTests(unittest.TestCase):
    """Use actual parser, immutable document snapshots and diagnostic publisher."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.path = self.root / 'probe.ttl'
        self.path.write_text(VALID, encoding='utf-8')
        self.index = ProjectIndex(ProjectConfig(self.root, ROOT, 'parse-probe',
                                                ('*.ttl', '*.md'), ()))
        self.index.refresh()
        self.server = Server.__new__(Server)
        self.server.index = self.index
        self.server.open_uris = {}
        self.server.published = set()
        self.server.external = None
        self.messages = []
        self.server.notify = lambda method, params: self.messages.append(params)

    def publish(self, path: Path) -> dict:
        """Collect the real publisher output for a selected document."""
        self.messages.clear()
        self.server.publish()
        return next((m for m in self.messages if m['uri'] == path.as_uri()),
                    {'diagnostics': []})

    def edit(self, text: str, version: int = 1) -> dict:
        """Update the real index with unsaved text, then publish."""
        self.index.update_buffer(self.path, text, version)
        return self.publish(self.path)

    def check_position(self, path: Path, text: str, payload: dict) -> None:
        """Compute an independent expected UTF-16 position of the known token."""
        before = text[:text.index('unknown:amount')]
        expected = {'line': before.count('\n'), 'character': len(
            before.rsplit('\n', 1)[-1].encode('utf-16-le')) // 2}
        self.assertFalse(self.index.snapshot().complete)
        self.assertEqual(len(payload['diagnostics']), 1)
        diagnostic = payload['diagnostics'][0]
        self.assertEqual(diagnostic['code'], 'DDTA-PARSE')
        self.assertEqual(diagnostic['severity'], 1)
        self.assertEqual(diagnostic['range']['start'], expected, diagnostic)
        self.assertIn('unknown', diagnostic['message'])
        self.assertEqual(self.index.documents[path].text, text)

    def test_p01_unbound_prefix(self) -> None:
        """P01: precise fallback for an actual unbound prefix."""
        self.check_position(self.path, INVALID, self.edit(INVALID))

    def test_p02_unicode(self) -> None:
        """P02: non-BMP and accented characters before the error on its line."""
        text = PREFIX + 'demo:item demo:label "è😀" ; unknown:amount 1 .\n'
        self.check_position(self.path, text, self.edit(text))

    def test_p03_crlf(self) -> None:
        """P03: CRLF retained in the unsaved source."""
        text = INVALID.replace('\n', '\r\n')
        self.check_position(self.path, text, self.edit(text))

    def test_p04_markdown(self) -> None:
        """P04: map an error in the second Turtle fence to the host document."""
        path = self.root / 'probe.md'
        path.write_text('# example\n```turtle\n' + VALID + '```\n', encoding='utf-8')
        self.index.refresh()
        text = '# title 😀\r\n```turtle\r\n' + VALID.replace('\n', '\r\n') + \
            '```\r\n\r\n~~~turtle\r\n' + INVALID.replace('\n', '\r\n') + '~~~\r\n'
        self.index.update_buffer(path, text, 1)
        self.check_position(path, text, self.publish(path))

    def test_p05_external_priority(self) -> None:
        """P05: current external syntax error suppresses redundant fallback."""
        syntax = {'code': 'syntax', 'source': 'turtle', 'severity': 1,
                  'message': 'External error', 'range': {
                      'start': {'line': 3, 'character': 4},
                      'end': {'line': 3, 'character': 18}}}
        self.server.external = SimpleNamespace(diagnostics=lambda path, version: [syntax])
        self.assertEqual(self.edit(INVALID)['diagnostics'], [syntax])
        self.assertFalse(self.index.snapshot().complete)

    def test_p06_no_position(self) -> None:
        """P06: unknown parser failure must not invent a source position."""
        with patch('ddta_workspace.workspace.parse_region', side_effect=ValueError('no position')):
            payload = self.edit(INVALID)
        diagnostic = payload['diagnostics'][0]
        self.assertEqual(diagnostic['code'], 'DDTA-PARSE')
        self.assertEqual(diagnostic['range'], {'start': {'line': 0, 'character': 0},
                                               'end': {'line': 0, 'character': 0}})
        self.assertFalse(self.index.snapshot().complete)

    def test_p07_repair(self) -> None:
        """P07: invalid graph unavailable; corrected unsaved graph is usable."""
        self.edit(INVALID)
        self.assertFalse(self.index.snapshot().complete)
        with self.assertRaises(ValueError):
            self.index.snapshot().graph('model')
        payload = self.edit(VALID.replace(' 1 ', ' 2 '), 2)
        self.assertEqual(payload['diagnostics'], [])
        self.assertEqual(payload['version'], 2)
        self.assertTrue(self.index.snapshot().complete)
        self.assertEqual(len(self.index.snapshot().graph('model')), 1)
        self.assertEqual(self.path.read_text(encoding='utf-8'), VALID)

    def test_p08_stale_edit(self) -> None:
        """P08: stale buffer version cannot reintroduce a parse diagnostic."""
        self.edit(INVALID)
        self.edit(VALID, 2)
        self.assertFalse(self.index.update_buffer(self.path, INVALID, 1))
        self.assertEqual(self.publish(self.path)['diagnostics'], [])
        self.assertEqual(self.index.documents[self.path].version, 2)
        self.assertTrue(self.index.snapshot().complete)


if __name__ == '__main__':
    unittest.main(verbosity=2)
