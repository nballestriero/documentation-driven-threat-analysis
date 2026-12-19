"""Local selection and standalone export without changing RDF assertions."""
import unittest
from unittest.mock import patch

from rdflib import BNode, Graph, Literal, URIRef
from rdflib.compare import isomorphic
from rdflib.namespace import RDF, XSD

from ddta_rdf import RdfExportError, RdfQueryError, select_triples, serialize_turtle

A, B, C, P, Q = map(URIRef, ("urn:a", "urn:b", "urn:c", "urn:p", "urn:q"))
TRIPLES = frozenset({(A, P, B), (B, P, C), (C, Q, Literal("ciao", lang="it"))})


class QueryTests(unittest.TestCase):
    """Qualify the supported local SPARQL fragment and fail-closed boundary."""

    def test_construct_and_shorthand(self) -> None:
        """RDF-Q01: both local CONSTRUCT forms return only current assertions."""
        for query in ("CONSTRUCT {?s ?p ?o} WHERE {?s ?p ?o}",
                      "CONSTRUCT WHERE {?s ?p ?o}"):
            with self.subTest(query=query):
                self.assertEqual(select_triples(TRIPLES, query), TRIPLES)

    def test_filter_values_and_prefix(self) -> None:
        """RDF-Q01: filter and VALUES use RDF identity, not textual labels."""
        query = """
        PREFIX ex: <urn:>
        CONSTRUCT { ?s ?p ?o }
        WHERE { VALUES ?p { ex:p } ?s ?p ?o FILTER(?s != ex:b) }
        """
        self.assertEqual(select_triples(TRIPLES, query), {(A, P, B)})

    def test_join_path_union_optional(self) -> None:
        """RDF-Q01: local graph pattern operators preserve assertion identity."""
        query = """
        CONSTRUCT {?s ?p ?o}
        WHERE {
          { ?s ?p ?o . ?o <urn:p>+ <urn:c> }
          UNION { ?s ?p ?o . FILTER(?p = <urn:q>) }
          OPTIONAL { ?s <urn:unused> ?x }
        }
        """
        self.assertEqual(select_triples(TRIPLES, query),
                         {(A, P, B), (C, Q, Literal("ciao", lang="it"))})

    def test_empty_result(self) -> None:
        """RDF-Q02: no matches is an ordinary empty subset."""
        query = "CONSTRUCT {?s ?p ?o} WHERE {?s ?p ?o FILTER(?p = <urn:none>)}"
        self.assertEqual(select_triples(TRIPLES, query), frozenset())

    def test_input_and_bnode_identity(self) -> None:
        """RDF-Q02: selection never relabels matched blank nodes."""
        node = BNode()
        triples = {(node, P, B), (A, Q, node)}
        before = set(triples)
        self.assertEqual(select_triples(triples,
                         "CONSTRUCT {?s ?p ?o} WHERE {?s ?p ?o FILTER(isBlank(?s))}"),
                         {(node, P, B)})
        self.assertEqual(triples, before)

    def test_unrelated_assertion_rejected(self) -> None:
        """RDF-Q02: never silently remove or accept constructed triples."""
        query = "CONSTRUCT {?s <urn:new> ?o} WHERE {?s <urn:p> ?o}"
        with self.assertRaisesRegex(RdfQueryError, "outside the input"):
            select_triples(TRIPLES, query)

    def test_new_blank_node_rejected(self) -> None:
        """RDF-Q02: new template blank nodes have no original assertion."""
        query = "CONSTRUCT {_:new <urn:p> ?o} WHERE {?s <urn:p> ?o}"
        with self.assertRaisesRegex(RdfQueryError, "outside the input"):
            select_triples(TRIPLES, query)

    def test_forbidden_queries_never_execute(self) -> None:
        """RDF-Q03: fail before Graph.query for unsupported syntax/algebra."""
        cases = (
            "",
            "SELECT * WHERE {?s ?p ?o}",
            "ASK {?s ?p ?o}",
            "DESCRIBE <urn:a>",
            "INSERT DATA { <urn:a> <urn:p> <urn:b> }",
            "CONSTRUCT {?s ?p ?o} FROM <file:///not-read> WHERE {?s ?p ?o}",
            "CONSTRUCT {?s ?p ?o} FROM NAMED <https://invalid.invalid/> "
            "WHERE {GRAPH ?g {?s ?p ?o}}",
            "CONSTRUCT {?s ?p ?o} WHERE {SERVICE <https://invalid.invalid/> {?s ?p ?o}}",
            "CONSTRUCT {?s ?p ?o} WHERE {GRAPH <urn:g> {?s ?p ?o}}",
            "CONSTRUCT {?s ?p ?o} WHERE {?s ?p ?o FILTER(<urn:function>(?s))}",
            "CONSTRUCT {?s ?p ?o} WHERE {?s ?p ?o FILTER EXISTS "
            "{SERVICE <https://invalid.invalid/> {?s ?p ?o}}}",
            "CONSTRUCT {?s ?p ?o} WHERE {{SELECT ?s ?p ?o WHERE "
            "{SERVICE <https://invalid.invalid/> {?s ?p ?o}}}}",
        )
        with patch("rdflib.Graph.query", side_effect=AssertionError) as execute:
            for query in cases:
                with self.subTest(query=query), self.assertRaises(RdfQueryError):
                    select_triples(TRIPLES, query)
            execute.assert_not_called()

    def test_keyword_in_literal_not_operator(self) -> None:
        """RDF-Q03: no textual keyword scanner rejects legitimate RDF terms."""
        triple = (A, P, Literal("SERVICE FROM GRAPH"))
        query = 'CONSTRUCT {?s ?p ?o} WHERE {?s ?p ?o FILTER(?o = "SERVICE FROM GRAPH")}'
        self.assertEqual(select_triples({triple}, query), {triple})

    def test_unknown_operator_rejected(self) -> None:
        """RDF-Q03: nested unsupported local operators are not silently enabled."""
        with self.assertRaisesRegex(RdfQueryError, "Unsupported"):
            select_triples(TRIPLES,
                "CONSTRUCT {?s ?p ?o} WHERE {?s ?p ?o FILTER EXISTS {?s ?p ?o}}")

    def test_evaluation_failure(self) -> None:
        """RDF-Q03: no fallback to all triples after evaluation errors."""
        with patch("rdflib.Graph.query", side_effect=RuntimeError("test failure")):
            with self.assertRaisesRegex(RdfQueryError, "test failure"):
                select_triples(TRIPLES, "CONSTRUCT WHERE {?s ?p ?o}")


class ExportTests(unittest.TestCase):
    """Verify standalone Turtle assertions, including blank node topology."""

    def test_export_isomorphic(self) -> None:
        """RDF-E01: URI, typed literal, language and RDF collection round-trip."""
        head = BNode()
        triples = TRIPLES | {
            (A, Q, head), (head, RDF.first, Literal(7)),
            (head, RDF.rest, RDF.nil),
        }
        text = serialize_turtle(triples)
        expected = Graph()
        for triple in triples:
            expected.add(triple)
        self.assertTrue(isomorphic(Graph().parse(data=text, format="turtle"), expected))

    def test_empty_export(self) -> None:
        """RDF-E01: valid standalone empty Turtle."""
        self.assertEqual(len(Graph().parse(data=serialize_turtle(()), format="turtle")), 0)

    def test_relative_iri_rejected(self) -> None:
        """RDF-E02: never serialize unresolved relative identity as standalone."""
        with self.assertRaises(RdfExportError):
            serialize_turtle({(URIRef("relative"), P, B)})

    def test_normalization_change_rejected(self) -> None:
        """RDF-E02: detect lexical RDF term change, without global settings."""
        with self.assertRaises(RdfExportError):
            serialize_turtle({(A, P, Literal("01", datatype=XSD.integer,
                                            normalize=False))})

    def test_serializer_failure(self) -> None:
        """RDF-E02: never return arbitrary fallback text after serializer failure."""
        with patch("rdflib.Graph.serialize", side_effect=RuntimeError("test")):
            with self.assertRaisesRegex(RdfExportError, "test"):
                serialize_turtle(TRIPLES)

    def test_reserved_alias_and_input_order(self) -> None:
        """RDF-E03: collisions do not steal an explicitly declared alias."""
        namespaces = ["https://example.invalid/" + x + "#"
                      for x in ("a", "b", "c")]
        triples = [tuple(URIRef(ns + x) for x in ("S", "p", "O"))
                   for ns in namespaces]
        hints = [("ex", namespaces[0]), ("ex", namespaces[1]),
                 ("ex_2", namespaces[2])]
        text = serialize_turtle(triples, namespace_bindings=hints)
        for prefix, namespace in zip(("ex", "ex_3", "ex_2"), namespaces):
            self.assertIn(f"@prefix {prefix}: <{namespace}>", text)
        self.assertEqual(text, serialize_turtle(
            reversed(triples), namespace_bindings=reversed(hints)))
        self.assertEqual(set(Graph().parse(data=text, format="turtle")),
                         set(triples))

    def test_default_prefix_collision(self) -> None:
        """RDF-E03: the default alias is legal and independently resolved."""
        a, b = "https://example.invalid/a#", "https://example.invalid/b#"
        triples = [tuple(URIRef(ns + x) for x in ("S", "p", "O"))
                   for ns in (a, b)]
        text = serialize_turtle(triples, namespace_bindings=(("", a), ("", b)))
        self.assertIn(f"@prefix : <{a}>", text)
        self.assertIn(f"@prefix ns_2: <{b}>", text)
        self.assertEqual(set(Graph().parse(data=text, format="turtle")),
                         set(triples))

    def test_reparsed_shared_blank_node(self) -> None:
        """RDF-E03: explicit blank node labels are stable in detached output."""
        body = """@prefix ex: <https://example.invalid/#> .
        ex:A ex:p _:x . ex:B ex:p _:x . _:x ex:q "città"@it .
        """
        first = Graph().parse(data=body, format="turtle")
        second = Graph().parse(data=body, format="turtle")
        original = frozenset(first)
        hints = (("ex", "https://example.invalid/#"),)
        text = serialize_turtle(first, namespace_bindings=hints)
        self.assertEqual(text, serialize_turtle(second, namespace_bindings=hints))
        self.assertEqual(frozenset(first), original)
        self.assertTrue(isomorphic(
            first, Graph().parse(data=text, format="turtle")
        ))
