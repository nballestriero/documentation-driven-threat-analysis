"""Functional checks for shared Markdown acquisition (MD-08D)."""

from pathlib import Path
import unittest
from unittest.mock import patch

from ddta_workspace import document_regions as regions
from ddta_rdf import regions as rdf_regions
from ddta_workspace.positions import offset, position


class MarkdownServiceTests(unittest.TestCase):
    """Preserve original Turtle buffers and their exact editor coordinates."""

    def test_acquisition_and_original_coordinates(self) -> None:
        """VS-MD-01/02: one acquisition, exact raw text and UTF-16 coordinates."""
        path = Path('unsaved.md')
        first = '# 😀\r\n<urn:a> <urn:b> "é" .\r\n'
        second = '<urn:c> <urn:d> <urn:e> .'
        text = ('# 😀\r\n````text\r\n```turtle\r\nignored\r\n```\r\n````\r\n'
                '``` turtle  \r\n' + first + '   ```\r\n~~~turtle\r\n' + second)
        with patch.object(rdf_regions, 'parse_text', wraps=rdf_regions.parse_text) as parse:
            one, two = regions.turtle_regions(path, text)
        parse.assert_called_once_with(text, source_id=str(path))
        self.assertEqual((one.text, two.text), (first, second))
        self.assertTrue(one.closed)
        self.assertFalse(two.closed)
        for region in (one, two):
            self.assertEqual(text[region.start:region.end], region.text)
            self.assertEqual(region.original(len(region.text)), region.end)
            for i, character in enumerate(region.text):
                point = region.original(i)
                self.assertEqual(text[point], character)
                if character != '\n' or not text[:point].endswith('\r'):
                    self.assertEqual(offset(text, position(text, point)), point)
        self.assertIsNone(regions.region_at(path, text, one.end, (one, two)))
        self.assertIs(regions.region_at(path, text, len(text), (one, two)), two)

    def test_format_policy_and_empty_eof(self) -> None:
        """VS-MD-01/02: reject unsupported containers, preserve incomplete EOF."""
        path = Path('unsaved.md')
        for text in ('  ```turtle\n```\n', '> ```turtle\n> ```\n',
                     '- ```turtle\n  ```\n', '```turtle\rabc'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                regions.turtle_regions(path, text)
        for text in ('```turtle', '```turtle\n'):
            region, = regions.turtle_regions(path, text)
            self.assertEqual((region.text, region.start, region.end),
                             ('', len(text), len(text)))
            self.assertFalse(region.closed)
        self.assertEqual(regions.turtle_regions(path, '```turtle extra\n```'), ())
        with patch.object(rdf_regions, 'parse_text') as parse:
            region, = regions.turtle_regions(Path('model.ttl'), 'x\r\n')
            parse.assert_not_called()
        self.assertEqual((region.text, region.start, region.end), ('x\r\n', 0, 3))
