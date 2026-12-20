"""Path-independent Turtle acquisition (RDF-01, VIS-F01/F05)."""
from __future__ import annotations

import unittest
from unittest.mock import patch

from rdflib import BNode, URIRef
from rdflib.namespace import RDF

from ddta_rdf import RdfParseError, parse_turtle_text


class TextParserTests(unittest.TestCase):
    """Use actual RDFLib semantics; never resolve against cwd."""

    def test_explicit_base(self) -> None:
        graph = parse_turtle_text("<item> a <kind> .",
                                 base_iri="https://example.invalid/model/")
        self.assertIn((URIRef("https://example.invalid/model/item"), RDF.type,
                       URIRef("https://example.invalid/model/kind")), graph)

    def test_absolute_in_text_base(self) -> None:
        for directive in ('@base <https://example.invalid/model/> .',
                          'BASE <https://example.invalid/model/>'):
            graph = parse_turtle_text(directive + " <item> a <kind> .")
            self.assertIn((URIRef("https://example.invalid/model/item"), RDF.type,
                           URIRef("https://example.invalid/model/kind")), graph)

    def test_relative_without_base_rejected(self) -> None:
        for text in ('<item> a <urn:kind> .', '<#item> a <urn:kind> .',
                     '<> a <urn:kind> .', '<//example.invalid/item> a <urn:kind> .',
                     '@prefix ex: <#> . ex:item a <urn:kind> .',
                     '<urn:x> <urn:p> "x"^^<#kind> .'):
            with self.subTest(text=text), self.assertRaises(RdfParseError):
                parse_turtle_text(text)

    def test_empty_and_absolute_source(self) -> None:
        self.assertEqual(len(parse_turtle_text("# empty")), 0)
        self.assertEqual(len(parse_turtle_text("<urn:item> a <urn:kind> .")), 1)

    def test_syntax_error_no_partial_result(self) -> None:
        for text in ("<urn:valid> a <urn:kind> . <urn:unfinished> a", "\ud800"):
            with self.subTest(text=repr(text)), self.assertRaises(RdfParseError):
                parse_turtle_text(text)

    def test_bad_base(self) -> None:
        with self.assertRaises(RdfParseError):
            parse_turtle_text("", base_iri="./relative")

    def test_blank_nodes_reproducible(self) -> None:
        text = "@prefix e: <urn:e:> . [] a e:Kind ; e:link [ a e:Other ] ."
        first, second = parse_turtle_text(text), parse_turtle_text(text)
        self.assertEqual(frozenset(first), frozenset(second))
        self.assertTrue(any(isinstance(s, BNode) for s in first.subjects()))
        self.assertEqual(dict(first.namespaces()), dict(second.namespaces()))

    def test_no_external_reads(self) -> None:
        with patch("rdflib.parser.URLInputSource", side_effect=AssertionError):
            graph = parse_turtle_text("<https://example.invalid/x> a <urn:kind> .")
        self.assertEqual(len(graph), 1)


if __name__ == "__main__":
    unittest.main()
