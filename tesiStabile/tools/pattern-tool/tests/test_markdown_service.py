"""Functional checks for shared Markdown acquisition (MD-08C)."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import pattern_engine as engine


CARD = """record: pattern
id: TEST-001
iri: urn:pattern:test
module: core
category: test
status: approved
requires: [core]
definition: {format: turtle, file: definition.ttl}
variables: {namespace: 'urn:role:'}
inference: none
"""


class MarkdownServiceTests(unittest.TestCase):
    """Preserve discovery semantics independently of reference ontologies."""

    def test_acquisition_and_selection(self) -> None:
        """MD-08C, PAT-INT-01: acquire once; preserve selection and dependencies."""
        with TemporaryDirectory() as directory:
            root = Path(directory)
            definition = root / 'definition.ttl'
            definition.write_text('<urn:role:a> a <urn:Class> .', encoding='utf-8')
            catalog = root / 'catalog.md'
            example = '````markdown\n```yaml ddta-pattern\ninvalid\n```\n````\n'
            source = example + '``` yaml ddta-pattern  \n' + CARD + '```\n'
            catalog.write_bytes(('\ufeff' + source.replace('\n', '\r\n')).encode('utf-8'))
            dependencies = []
            with patch.object(engine, 'parse_text', wraps=engine.parse_text) as parse:
                registry = engine.discover([catalog, root], on_definition=dependencies.append)
            self.assertEqual(parse.call_count, 1)
            self.assertEqual(list(registry), ['TEST-001'])
            self.assertEqual(registry['TEST-001'][1], definition.resolve())
            self.assertEqual(dependencies, [definition.resolve()])
            self.assertEqual(registry['TEST-001'][0]['iri'], 'urn:pattern:test')

    def test_nested_and_incomplete_selection(self) -> None:
        """MD-08C: preserve existing nested and incomplete fence admission."""
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'definition.ttl').touch()
            catalog = root / 'catalog.md'
            for source in (
                ''.join('> ' + line + '\n' for line in
                        ('```yaml ddta-pattern\n' + CARD + '```').splitlines()),
                '```yaml ddta-pattern\n' + CARD,
            ):
                with self.subTest(source=source):
                    catalog.write_text(source, encoding='utf-8')
                    self.assertEqual(list(engine.discover([catalog])), ['TEST-001'])

    def test_yaml_and_missing_definition_errors(self) -> None:
        """PAT-INT-01: preserve invalid YAML and missing dependency reporting."""
        with TemporaryDirectory() as directory:
            root = Path(directory)
            catalog = root / 'catalog.md'
            catalog.write_text('```yaml ddta-pattern\n' + CARD + 'id: duplicate\n```\n',
                               encoding='utf-8')
            with self.assertRaisesRegex(engine.ConfigError, 'Duplicate or invalid YAML key'):
                engine.discover([catalog])
            catalog.write_text('```yaml ddta-pattern\n' + CARD + '```\n', encoding='utf-8')
            dependencies = []
            with self.assertRaisesRegex(engine.ConfigError, 'missing TTL'):
                engine.discover([catalog], on_definition=dependencies.append)
            self.assertEqual(dependencies, [(root / 'definition.ttl').resolve()])
