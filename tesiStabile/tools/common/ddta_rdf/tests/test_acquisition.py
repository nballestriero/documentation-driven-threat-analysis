"""Functional qualification of the common RDF acquisition boundary."""
from dataclasses import FrozenInstanceError
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rdflib import BNode, URIRef
from rdflib.compare import isomorphic

from ddta_markdown import parse_text
from ddta_rdf import acquire_source, markdown_regions
from ddta_rdf.regions import inspect_fence

SIMPLE = '<urn:a> <urn:p> <urn:b> .'
TRIPLE = tuple(map(URIRef, ('urn:a', 'urn:p', 'urn:b')))


def fence(text: str) -> str:
    """Wrap an original Turtle buffer in a semantic Markdown fence."""
    return '`' * 3 + 'turtle\n' + text + '\n' + '`' * 3 + '\n'


class AcquisitionTests(unittest.TestCase):
    """Test syntax, exact provenance, isolation and failure semantics."""

    def setUp(self) -> None:
        self.path = Path(tempfile.gettempdir()).resolve() / 'absent-source.md'

    def test_existing_markdown(self) -> None:
        """RDF-01: share the original Markdown instance without a second parse."""
        text = '# 😀\n' + fence(SIMPLE)
        md = parse_text(text, source_id='buffer:one')
        with patch('ddta_rdf.acquisition.parse_text', side_effect=AssertionError):
            source = acquire_source(self.path, text, markdown=md)
        self.assertIs(source.markdown, md)
        self.assertTrue(source.complete)
        self.assertEqual(source.closed_triples, {TRIPLE})
        with self.assertRaises(ValueError):
            acquire_source(self.path, text + ' ', markdown=md)

    def test_raw_markdown_and_ttl(self) -> None:
        """RDF-01: raw acquisition once; TTL never parses Markdown."""
        text = fence(SIMPLE)
        with patch('ddta_rdf.acquisition.parse_text', wraps=parse_text) as parse:
            source = acquire_source(self.path, text)
            parse.assert_called_once_with(text, source_id=str(self.path))
        with patch('ddta_rdf.acquisition.parse_text', side_effect=AssertionError):
            ttl = acquire_source(self.path.with_suffix('.ttl'), SIMPLE)
        self.assertTrue(isomorphic(source.graph(), ttl.graph()))
        self.assertIsNone(ttl.markdown)

    def test_duplicate_triples_and_exact_spans(self) -> None:
        """RDF-02: distinct regions and duplicate occurrences are retained."""
        text = ('# 😀\n' + fence(SIMPLE + '\n' + SIMPLE) + fence(SIMPLE)
                ).replace('\n', '\r\n')
        source = acquire_source(self.path, text)
        self.assertEqual(len(source.graph()), 1)
        origins = source.origins(TRIPLE)
        self.assertEqual(len(origins), 2)
        self.assertEqual([len(x.occurrences) for x in origins], [2, 1])
        for item in origins:
            self.assertEqual(text[item.region.start:item.region.end], item.region.text)
            for occ in item.occurrences:
                for span, term in ((occ.subject, '<urn:a>'),
                                   (occ.predicate, '<urn:p>'),
                                   (occ.object, '<urn:b>')):
                    self.assertEqual(text[slice(*span)], term)

    def test_independent_scopes(self) -> None:
        """RDF-02: local prefixes, base IRI and blank nodes are independent."""
        a = '@prefix ex: <urn:first:> .\n_:a ex:p <relative> .'
        b = '@prefix ex: <urn:second:> .\n_:a ex:p <relative> .'
        source = acquire_source(self.path, fence(a) + fence(b))
        self.assertTrue(source.complete)
        left, right = source.contributions
        l, = left.triples
        r, = right.triples
        self.assertIsInstance(l[0], BNode)
        self.assertNotEqual(l[0], r[0])
        self.assertEqual((l[1], r[1]), (URIRef('urn:first:p'), URIRef('urn:second:p')))
        self.assertEqual(l[2], URIRef((self.path.parent / 'relative').as_uri()))
        self.assertEqual(l[2], r[2])

    def test_complex_provenance(self) -> None:
        """RDF-02: all triples in an RDF collection have a region origin."""
        source = acquire_source(self.path, fence('<urn:a> <urn:p> (<urn:b>) .'))
        self.assertEqual(len(source.graph()), 3)
        for triple in source.closed_triples:
            self.assertEqual(source.origins(triple), source.contributions)
        self.assertEqual(source.contributions[0].occurrences, ())

    def test_adapter_fallback(self) -> None:
        """RDF-03: parser failure of positional adapter does not invent spans."""
        with patch('ddta_rdf.parser.LocatedParser', side_effect=RuntimeError('test')):
            source = acquire_source(self.path, fence(SIMPLE))
        self.assertTrue(source.complete)
        self.assertEqual(source.closed_triples, {TRIPLE})
        self.assertEqual(source.contributions[0].occurrences, ())
        self.assertIn('test', source.contributions[0].location_error)

    def test_incomplete(self) -> None:
        """RDF-03: invalid and open regions never produce a complete graph."""
        source = acquire_source(self.path, fence(SIMPLE) +
                                fence(SIMPLE + '\nunknown:p <urn:p> <urn:c> .'))
        self.assertFalse(source.complete)
        self.assertEqual(source.closed_triples, {TRIPLE})
        self.assertEqual(source.contributions[1].editing_triples, {TRIPLE})
        self.assertIsNotNone(source.contributions[1].parse_issue)
        with self.assertRaises(ValueError):
            source.graph()
        with self.assertRaises(ValueError):
            source.origins(TRIPLE)
        opened = acquire_source(self.path, '```turtle\n' + SIMPLE)
        self.assertFalse(opened.complete)
        self.assertEqual(opened.closed_triples, frozenset())
        self.assertEqual(opened.editing_triples, {TRIPLE})

    def test_empty_exception_still_incomplete(self) -> None:
        """RDF-03: even an empty exception message cannot certify a graph."""
        with patch('ddta_rdf.acquisition.parse_region', side_effect=ValueError()):
            source = acquire_source(self.path, fence(SIMPLE))
        self.assertFalse(source.complete)
        self.assertEqual(source.error, 'Turtle block 1: ')

    def test_shape_policy(self) -> None:
        """RDF-01: shape facts are independent from semantic selection."""
        doc = parse_text('```turtle extra\n' + SIMPLE + '\n```\n')
        shape = inspect_fence(doc, doc.fenced_blocks[0])
        self.assertFalse(shape.exact_info)
        self.assertTrue(shape.root_column_zero)
        self.assertTrue(shape.closed)
        self.assertEqual(markdown_regions(doc), ())
        nested = acquire_source(self.path, '  ```turtle\n  ' + SIMPLE + '\n  ```\n')
        self.assertFalse(nested.complete)
        self.assertEqual(nested.contributions, ())

    def test_immutable_and_graph_copy(self) -> None:
        """RDF-04: mutating a returned graph cannot change the contribution."""
        source = acquire_source(self.path, fence(SIMPLE))
        graph = source.graph()
        graph.remove(TRIPLE)
        self.assertEqual(len(source.graph()), 1)
        with self.assertRaises(FrozenInstanceError):
            source.path = self.path.with_suffix('.ttl')
        with self.assertRaises(FrozenInstanceError):
            source.contributions[0].triples = frozenset()

    def test_invalid_inputs(self) -> None:
        """RDF-05: explicit source identity and supported formats."""
        with self.assertRaises(ValueError):
            acquire_source(Path('relative.md'), '')
        with self.assertRaises(ValueError):
            acquire_source(self.path.with_suffix('.ttl'), '', markdown=parse_text(''))
        self.assertFalse(acquire_source(self.path.with_suffix('.txt'), '').complete)
        self.assertTrue(acquire_source(self.path, '# no Turtle').complete)

    def test_namespace_snapshots(self) -> None:
        """RDF-E03: effective bindings are acquired per closed region."""
        first = '@prefix ex: <urn:first:> .\nex:a ex:p ex:b .'
        second = '@prefix : <urn:second:> .\n:a :p :b .'
        source = acquire_source(self.path, fence(first) + fence(second))
        self.assertTrue(source.complete, source.error)
        self.assertEqual(source.contributions[0].namespace_bindings,
                         (("ex", "urn:first:"),))
        self.assertEqual(source.contributions[1].namespace_bindings,
                         (("", "urn:second:"),))
        self.assertEqual(len(source.contributions[0].occurrences), 1)
        plain = acquire_source(self.path, fence(SIMPLE))
        self.assertEqual(plain.contributions[0].namespace_bindings, ())

    def test_namespace_fallback_and_invalid(self) -> None:
        """RDF-E03: fallback retains hints; incomplete regions do not."""
        body = '@prefix ex: <urn:first:> .\nex:a ex:p ex:b .'
        with patch('ddta_rdf.parser.LocatedParser', side_effect=RuntimeError):
            source = acquire_source(self.path, fence(body))
        self.assertTrue(source.complete)
        self.assertEqual(source.contributions[0].namespace_bindings,
                         (("ex", "urn:first:"),))
        for text in (fence(body + "\nunknown:x ex:p ex:b ."),
                     "```turtle\n" + body):
            source = acquire_source(self.path, text)
            self.assertFalse(source.complete)
            self.assertEqual(source.contributions[0].namespace_bindings, ())
