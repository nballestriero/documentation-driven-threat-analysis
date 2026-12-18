"""Tests for project indexing and snapshots (VS-INDEX, VS-DOC, VS-CTX)."""
import shutil
import tempfile
import unittest
from pathlib import Path

from rdflib import URIRef
from ddta_workspace import ProjectConfig, ProjectIndex

EXAMPLE = Path(__file__).resolve().parents[1] / "examples/contract-project"
RESULT = URIRef("urn:demo:Result")
OUTPUT = URIRef("urn:demo:Output")


class WorkspaceTests(unittest.TestCase):
    """Use isolated copies; never edit the permanent example."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "project"
        shutil.copytree(EXAMPLE, self.root)
        self.index = ProjectIndex(ProjectConfig.load(self.root))
        self.index.refresh()
        self.elements = self.root / "model/elements.ttl"
        self.contracts = self.root / "model/contracts.ttl"
        self.functions = self.root / "model/functions.ttl"

    def test_cross_file(self):
        """VS-INDEX-01/02: one identity across source boundaries."""
        self.assertEqual(self.index.locations(RESULT), (self.elements,))
        self.assertEqual(self.index.referenced_by(RESULT), (self.contracts,))
        self.assertEqual(self.index.locations(OUTPUT), (self.contracts,))
        self.assertEqual(self.index.referenced_by(OUTPUT), (self.functions,))
        self.assertEqual(len(self.index.snapshot().graph("model")), 9)
        self.assertTrue(self.index.snapshot().complete)

    def test_incremental(self):
        """VS-INDEX-03/04: one parse, stable snapshot and reverse index."""
        before = self.index.snapshot()
        count = self.index.parse_count
        source = self.elements.read_text()
        self.index.update_buffer(self.elements, source.replace("Pressure", "Temperature"), 1)
        self.assertEqual(self.index.parse_count, count + 1)
        self.assertEqual(self.index.refresh(), set())
        self.assertEqual(self.index.parse_count, count + 1)
        self.assertEqual(self.elements.read_text(), source)
        self.assertNotEqual(set(before.graph("model")), set(self.index.snapshot().graph("model")))
        self.assertFalse(self.index.update_buffer(self.elements, source, 1))
        self.index.close_buffer(self.elements)
        self.assertEqual(set(before.graph("model")), set(self.index.snapshot().graph("model")))

    def test_shared_rdf_revision(self):
        """RDF-04, VS-INDEX-03: retain the exact RDF source across revisions."""
        before = self.index.documents[self.elements]
        source = before.rdf_source
        self.assertIsNotNone(source)
        self.assertEqual(source.path, self.elements)
        self.assertEqual(source.text, before.text)
        self.assertEqual(source.closed_triples, before.triples)
        self.index.update_buffer(self.elements, before.text, 1)
        self.assertIs(self.index.documents[self.elements].rdf_source, source)
        self.index.update_buffer(self.elements, before.text + "\n# new", 2)
        after = self.index.documents[self.elements]
        self.assertIsNot(after.rdf_source, source)
        self.assertEqual(after.rdf_source.text, after.text)
        self.assertEqual(source.text, before.text)

    def test_shared_rdf_editing_policy(self):
        """RDF-03: retain source facts but expose recovery only to model editing."""
        from ddta_workspace import TurtleExtractor

        text = '<urn:a> <urn:p> <urn:b> .\nunknown:p <urn:p> <urn:c> .'
        for role in ('model', 'knowledge'):
            doc = TurtleExtractor().extract(self.elements, role, text, 1)
            self.assertIsNotNone(doc.error)
            self.assertFalse(doc.rdf_source.complete)
            self.assertTrue(doc.rdf_source.editing_triples)
            self.assertEqual(bool(doc.editing_triples), role == 'model')
            self.assertEqual(doc.occurrences, ())

    def test_invalid(self):
        """VS-DOC-03: malformed buffers cannot silently reuse old graphs."""
        self.index.update_buffer(self.elements, 'not valid Turtle !!!', 1)
        self.assertFalse(self.index.snapshot().complete)
        self.assertEqual(self.index.locations(RESULT), ())
        with self.assertRaises(ValueError):
            self.index.snapshot().graph("model")
        self.index.close_buffer(self.elements)
        self.assertTrue(self.index.snapshot().complete)

    def test_rename_delete(self):
        """VS-INDEX-05: remove old contributions after filesystem changes."""
        renamed = self.elements.with_name("renamed.ttl")
        self.elements.rename(renamed)
        self.index.refresh()
        self.assertEqual(self.index.locations(RESULT), (renamed,))
        renamed.unlink()
        self.index.refresh()
        self.assertEqual(self.index.locations(RESULT), ())
        self.assertEqual(self.index.referenced_by(RESULT), (self.contracts,))

    def test_duplicate_triple(self):
        """VS-INDEX-02: assertions in two sources survive one removal."""
        copy = self.elements.with_name("duplicate.ttl")
        shutil.copyfile(self.elements, copy)
        before = set(self.index.snapshot().graph("model"))
        self.index.refresh()
        self.assertEqual(set(self.index.locations(RESULT)), {copy, self.elements})
        self.elements.unlink()
        self.index.refresh()
        self.assertEqual(set(self.index.snapshot().graph("model")), before)

    def test_related(self):
        """VS-CTX-01: direct dependencies are not a complete context."""
        self.assertIn(self.contracts, self.index.related_documents(self.elements))
        self.assertNotIn(self.functions, self.index.related_documents(self.elements))

    def test_scale(self):
        """VS-INDEX-06: number of parses per edit is independent of file count."""
        for size in (10, 100, 1000):
            with self.subTest(size=size):
                for n in range(size):
                    (self.root / f"model/synthetic-{n}.ttl").write_text(
                        f"<urn:synthetic:{n}> <urn:property> <urn:value> .\n", encoding="utf-8")
                self.index.refresh()
                count = self.index.parse_count
                self.index.update_buffer(self.elements, self.elements.read_text() + f"\n# {size}", size)
                self.assertEqual(self.index.parse_count - count, 1)

    def test_overlap(self):
        """VS-DOC-04: reject ambiguous source roles."""
        config = ProjectConfig(self.root, self.root, "demo", ("model/*.ttl",), ("model/*.ttl",))
        with self.assertRaises(ValueError):
            config.sources()
