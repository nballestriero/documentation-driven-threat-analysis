"""Validate vocabulary roles without imposing closed-world individual rules."""
import unittest
from rdflib import Graph
from ddta_vocabulary.api import OntologySource, load_vocabulary
from ddta_vocabulary.validation import recognize

PREFIX = """@prefix v: <urn:v:> . @prefix e: <urn:e:> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
"""


def graph(text: str) -> Graph:
    """Parse one standalone RDF fixture."""
    return Graph().parse(data=PREFIX + text, format="turtle")


class VocabularyValidationTests(unittest.TestCase):
    """VOC-VAL-01–04: controlled terms and exact semantic evidence."""

    def setUp(self) -> None:
        self.registry = load_vocabulary([
            OntologySource("core", "core.ttl", graph(
                "v:C a owl:Class . v:p a owl:ObjectProperty .")),
            OntologySource("extra", "extra.ttl", graph(
                "v:Inactive a owl:Class . v:q a owl:ObjectProperty .")),
        ]).select_modules(["core"])

    def test_roles_and_scope(self) -> None:
        """VOC-VAL-01/02: distinguish new resources, wrong roles and modules."""
        project = graph("e:X a v:C, v:Missing, v:Inactive, v:p ; "
                        "v:p e:New ; v:C e:Y ; v:unknown e:Y ; "
                        "v:q e:Y ; e:external e:Y .")
        original = set(project)
        findings = recognize(project, self.registry, ["urn:v:"])
        expected = {
            ("VOC-UNKNOWN-TERM", "urn:v:Missing", "object"),
            ("VOC-INACTIVE-TERM", "urn:v:Inactive", "object"),
            ("VOC-WRONG-CATEGORY", "urn:v:p", "object"),
            ("VOC-WRONG-CATEGORY", "urn:v:C", "predicate"),
            ("VOC-UNKNOWN-TERM", "urn:v:unknown", "predicate"),
            ("VOC-INACTIVE-TERM", "urn:v:q", "predicate"),
        }
        self.assertEqual(len(findings), len(expected))
        self.assertEqual({(f["code"], f["term"],
                           f["semanticEvidence"][0]["focus"])
                          for f in findings}, expected)
        self.assertEqual(set(project), original)
        self.assertEqual(findings, recognize(project, self.registry, ["urn:v:"]))

    def test_identity_and_categories(self) -> None:
        """VOC-VAL-02/03: full IRIs, active category and extension by data."""
        project = graph("e:X a v:Inactive ; v:q e:Y .")
        self.assertEqual(recognize(project, self.registry.select_modules(
            ["core", "extra"]), ["urn:v:"]), [])
        self.assertEqual(len(recognize(graph("e:X a <urn:other:C> ."),
                                        self.registry, ["urn:other:"])), 1)

    def test_scope_and_exact_evidence(self) -> None:
        """VOC-VAL-01/04: refuse missing scope and preserve typed RDF terms."""
        project = graph('[] v:unknown "hello"@it .')
        for scopes in ([], [""], ["urn:v:", "urn:v:"], "urn:v:", None, [":"], ["urn: x:"]):
            with self.subTest(scopes=scopes), self.assertRaises(ValueError):
                recognize(project, self.registry, scopes)
        item = recognize(project, self.registry, ["urn:v:"])[0]
        evidence = item["semanticEvidence"][0]
        subject, predicate, obj = next(iter(project))
        self.assertEqual(evidence["subject"], {"kind": "blank", "value": str(subject)})
        self.assertEqual(evidence["predicate"], str(predicate))
        self.assertEqual(evidence["object"], {"kind": "literal", "value": str(obj),
                                              "language": "it", "datatype": None})
