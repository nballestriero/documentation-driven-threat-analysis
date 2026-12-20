"""VIS-RULE02/03: use the real DDTA Vocabulary Registry, never a fake."""
from __future__ import annotations

import unittest

from rdflib import Graph
from ddta_vocabulary.api import OntologySource, load_vocabulary
from ddta_viz.rule_authority import primary_owner, require_primary_authority


class AuthorityTests(unittest.TestCase):
    """Validate ownership by full RDF identity, including inactive modules."""

    def setUp(self) -> None:
        core = Graph().parse(data="""
            @prefix a: <urn:demo:base:> .
            @prefix owl: <http://www.w3.org/2002/07/owl#> .
            a:Node a owl:Class .
            a:connects a owl:ObjectProperty .
        """, format="turtle")
        extension = Graph().parse(data="""
            @prefix b: <urn:demo:new:> .
            @prefix a: <urn:demo:base:> .
            @prefix owl: <http://www.w3.org/2002/07/owl#> .
            @prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
            b:Node a owl:Class ; rdfs:subClassOf a:Node .
        """, format="turtle")
        self.sources = [
            OntologySource("base", "base.ttl", core),
            OntologySource("new", "new.ttl", extension),
        ]
        self.registry = load_vocabulary(self.sources).select_modules(["base"])

    def test_owner_has_primary_authority(self) -> None:
        require_primary_authority(self.registry, "base", "urn:demo:base:Node",
                                  "class")

    def test_new_specialization_owns_its_term(self) -> None:
        require_primary_authority(self.registry, "new", "urn:demo:new:Node",
                                  "class")

    def test_extension_cannot_override_base(self) -> None:
        with self.assertRaisesRegex(ValueError, "owner is base"):
            require_primary_authority(self.registry, "new", "urn:demo:base:Node",
                                      "class")

    def test_property_owner(self) -> None:
        self.assertEqual(primary_owner(self.registry, "urn:demo:base:connects",
                                       "property"), "base")

    def test_unknown_iri_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "Unresolved"):
            primary_owner(self.registry, "urn:demo:unknown:Node", "class")

    def test_wrong_category_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "not a property"):
            primary_owner(self.registry, "urn:demo:base:Node", "property")

    def test_duplicate_authority_rejected(self) -> None:
        duplicate = OntologySource("duplicate", "duplicate.ttl",
                                   self.sources[0].graph)
        registry = load_vocabulary([*self.sources, duplicate])
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            primary_owner(registry, "urn:demo:base:Node", "class")


if __name__ == "__main__":
    unittest.main()
