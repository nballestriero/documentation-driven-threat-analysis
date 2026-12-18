"""Standalone Turtle context composition and provenance tests (TC-01–07)."""
from dataclasses import FrozenInstanceError, replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rdflib import BNode, URIRef

from ddta_documentation import (
    DocumentSourceFailure, apply_document_perspective, build_document_navigation,
    compose_document_context, compose_project_context, load_schema_file,
    resolve_document_natures, select_documents, walk_documents,
)
from ddta_markdown import parse_text
from ddta_rdf import acquire_source

from test_relation_cycles import document
from test_selection import DEC, FR, MR, OTHER_MR, SEC, SR
from test_structure import GUIDE
from test_structure_project import FRAMING, make_index

A = "<urn:a> <urn:p> <urn:b> ."
B = "<urn:b> <urn:p> <urn:c> ."
C = "<urn:c> <urn:p> <urn:d> ."
DUP = tuple(map(URIRef, ("urn:a", "urn:p", "urn:b")))


def fence(text: str) -> str:
    """Return one exact semantic Turtle fence."""
    return "\n```turtle\n" + text + "\n```\n"


def source(identifier: str, parent: str | None = None,
           ttl: str = "") -> tuple[str, str]:
    """Build a minimal document with optional RDF, not a conformant draft."""
    path, text = document(identifier, parent)
    return path, text + ttl


class TurtleContextTests(unittest.TestCase):
    """Use one real normative schema and explicitly acquired source revisions."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.schema = load_schema_file(GUIDE)

    def setUp(self) -> None:
        self.root = Path(tempfile.gettempdir()).resolve() / "ddta-context"

    def view(self, *documents, scope="complete", failures=()):
        """Build a navigation snapshot over only the supplied texts."""
        return build_document_navigation(
            make_index(self.schema, *documents, failures=failures), scope=scope,
        )

    def branch(self):
        """Create two branches with a duplicated RDF assertion."""
        return self.view(
            FRAMING, source("MR-001", ttl=fence(A)),
            source("DEC-001-FUN", "MR-001", fence(A + "\n" + B)),
            source("FR-001", "DEC-001-FUN", fence(C)),
            source("SR-001", "FR-001", fence(A)),
            source("DEC-002-SEC", "MR-001", fence("<urn:x> <urn:p> <urn:y> .")),
            source("MR-002", ttl=fence("<urn:outside> <urn:p> <urn:outside> .")),
        )

    def capture(self, selection, sources=None):
        """Compose using the same original logical project root."""
        return compose_document_context(selection, project_root=self.root,
                                        sources=sources)

    def test_explicit_selected_union(self) -> None:
        """TC-01: no automatic document inclusion or conformity prerequisite."""
        view = self.branch()
        selection = select_documents(view, paths=(MR, DEC))
        context = self.capture(selection)
        self.assertIs(context.selection, selection)
        self.assertEqual([x.project_path for x in context.sources], [DEC, MR])
        self.assertEqual(len(context.graph()), 2)
        self.assertTrue(context.rdf_complete)
        self.assertTrue(all(x.role == "selected" for x in context.sources))
        self.assertIs(context.sources[0].record, view.index.by_path[DEC])

    def test_duplicate_provenances(self) -> None:
        """TC-02: one triple, multiple source/region/occurrence origins."""
        view = self.view(source("MR-001", ttl=fence(A + "\n" + A) + fence(A)),
                         source("MR-002", ttl=fence(A)))
        context = self.capture(select_documents(view, paths=(OTHER_MR, MR)))
        self.assertEqual(len(context.graph()), 1)
        origins = context.origins(DUP)
        self.assertEqual([x.source.project_path for x in origins], [MR, MR, OTHER_MR])
        self.assertEqual([len(x.occurrences) for x in origins], [2, 1, 1])
        for origin in origins:
            for occ in origin.occurrences:
                self.assertEqual(origin.source.rdf.text[slice(*occ.subject)], "<urn:a>")
        self.assertEqual(context.origins(tuple(map(URIRef, ("urn:x", "urn:p", "urn:y")))), ())

    def test_perspective_roles(self) -> None:
        """TC-03: preserve security primary/context and excluded base evidence."""
        view = self.branch()
        selection = select_documents(view, paths=tuple(view.index.by_path),
                                     include_project_document=True)
        perspective = apply_document_perspective(
            selection, resolve_document_natures(view), perspective="security",
        )
        context = self.capture(perspective)
        self.assertIs(context.selection, perspective)
        self.assertEqual({x.project_path: x.role for x in context.sources}, {
            MR: "context", DEC: "context", FR: "context", SR: "primary",
            SEC: "primary", FRAMING[0]: "project-document",
        })
        self.assertEqual(context.walks, perspective.context_walks)
        self.assertEqual({x.source.role for x in context.origins(DUP)},
                         {"context", "primary"})
        self.assertNotIn(URIRef("urn:outside"), set(context.graph().subjects()))

    def test_unresolved_perspective_role(self) -> None:
        """TC-03: integrated retains unresolved documents without promotion."""
        view = self.view(source("FR-001", "DEC-001-FUN", fence(A)))
        selection = select_documents(view, paths=(FR,))
        perspective = apply_document_perspective(
            selection, resolve_document_natures(view), perspective="integrated",
        )
        context = self.capture(perspective)
        self.assertEqual(context.sources[0].role, "unresolved")
        self.assertTrue(context.rdf_complete)
        self.assertEqual(context.origins(DUP)[0].source.role, "unresolved")

    def test_acquire_from_existing_markdown(self) -> None:
        """TC-05: direct acquisition delegates without reparsing Markdown."""
        view = self.branch()
        selection = select_documents(view, paths=(MR,))
        with patch("ddta_rdf.acquisition.parse_text", side_effect=AssertionError):
            context = self.capture(selection)
        self.assertIs(context.sources[0].rdf.markdown, view.index.by_path[MR].document)

    def test_empty_source_is_ready(self) -> None:
        """TC-04: no semantic Turtle is not an acquisition failure."""
        view = self.view(FRAMING, source("MR-001"))
        context = self.capture(select_documents(view, paths=(MR, FRAMING[0]),
                                                include_project_document=True))
        self.assertTrue(context.rdf_complete)
        self.assertEqual(len(context.graph()), 0)
        self.assertEqual([x.status for x in context.sources], ["ready", "ready"])

    def test_empty_selection(self) -> None:
        """TC-04: explicit empty selection is not a request for all sources."""
        context = self.capture(select_documents(self.branch(), paths=()))
        self.assertEqual(context.sources, ())
        self.assertEqual(len(context.graph()), 0)

    def test_reuse_exact_source(self) -> None:
        """TC-05: existing contribution is used directly, no parser calls."""
        view = self.branch()
        doc = view.index.by_path[MR].document
        rdf = acquire_source(self.root / MR, doc.source, markdown=doc)
        selection = select_documents(view, paths=(MR,))
        with patch("ddta_documentation.turtle_context.acquire_source",
                   side_effect=AssertionError):
            context = self.capture(selection, {MR: rdf})
        self.assertIs(context.sources[0].rdf, rdf)

    def test_missing_supplied_source_no_fallback(self) -> None:
        """TC-05/06: missing cache entry stays unavailable, even if buffer exists."""
        view = self.branch()
        selection = select_documents(view, paths=(MR, FR))
        doc = view.index.by_path[MR].document
        rdf = acquire_source(self.root / MR, doc.source, markdown=doc)
        with patch("ddta_documentation.turtle_context.acquire_source",
                   side_effect=AssertionError):
            context = self.capture(selection, {MR: rdf})
        self.assertFalse(context.rdf_complete)
        self.assertEqual([x.project_path for x in context.unavailable], [FR])
        self.assertEqual(context.unavailable[0].status, "unavailable")
        with self.assertRaises(ValueError):
            context.graph()
        self.assertEqual(len(context.available_graph()), 1)

    def test_stale_source(self) -> None:
        """TC-05: same logical path, different text cannot join a newer selection."""
        old = self.branch().index.by_path[MR].document
        rdf = acquire_source(self.root / MR, old.source, markdown=old)
        newer = self.view(source("MR-001", ttl=fence(B)))
        with self.assertRaisesRegex(ValueError, "revision mismatch"):
            self.capture(select_documents(newer, paths=(MR,)), {MR: rdf})

    def test_equal_but_independent_revision(self) -> None:
        """TC-05: preserve snapshot identity even when contents are equal."""
        view = self.branch()
        doc = view.index.by_path[MR].document
        different = parse_text(doc.source, source_id=doc.source_id)
        self.assertIsNot(doc, different)
        rdf = acquire_source(self.root / MR, different.source, markdown=different)
        with self.assertRaisesRegex(ValueError, "revision mismatch"):
            self.capture(select_documents(view, paths=(MR,)), {MR: rdf})

    def test_wrong_physical_path(self) -> None:
        """TC-05: same Markdown snapshot does not authorize another base IRI."""
        view = self.branch()
        doc = view.index.by_path[MR].document
        rdf = acquire_source(self.root / "other.md", doc.source, markdown=doc)
        with self.assertRaisesRegex(ValueError, "path mismatch"):
            self.capture(select_documents(view, paths=(MR,)), {MR: rdf})

    def test_unselected_cache_entries_ignored(self) -> None:
        """TC-01: unrelated captured RDF cannot widen document selection."""
        view = self.branch()
        supplied = {p: acquire_source(self.root / p, r.document.source,
                                      markdown=r.document)
                    for p, r in view.index.by_path.items()}
        context = self.capture(select_documents(view, paths=(MR,)), supplied)
        self.assertEqual(len(context.graph()), 1)
        self.assertEqual(len(context.sources), 1)

    def test_incomplete_document_excluded_atomically(self) -> None:
        """TC-06: no partial source or editing recovery in available RDF."""
        view = self.view(source("MR-001", ttl=fence(A) + fence("bad:t <urn:p> <urn:o> .")),
                         source("MR-002", ttl=fence(B)))
        context = self.capture(select_documents(view, paths=(MR, OTHER_MR)))
        self.assertFalse(context.rdf_complete)
        self.assertEqual(context.unavailable[0].status, "incomplete")
        self.assertTrue(context.unavailable[0].rdf.closed_triples)
        self.assertNotIn(DUP, context.available_graph())
        self.assertEqual(context.origins(DUP), ())
        with self.assertRaises(ValueError):
            context.graph()

    def test_open_fence(self) -> None:
        """TC-06: editing-only recovered RDF does not contribute."""
        view = self.view(source("MR-001", ttl="\n```turtle\n" + A))
        context = self.capture(select_documents(view, paths=(MR,)))
        self.assertFalse(context.rdf_complete)
        self.assertTrue(context.sources[0].rdf.editing_triples)
        self.assertEqual(len(context.available_graph()), 0)

    def test_coverage_separate_from_rdf(self) -> None:
        """TC-06: retain partial scope, acquisition failure and blocked walk."""
        failure = DocumentSourceFailure(MR, "io", "unavailable")
        view = self.view(source("DEC-001-FUN", "MR-001", fence(A)),
                         scope="partial", failures=(failure,))
        walk = walk_documents(view, (DEC,), direction="ancestors", max_depth=None)
        context = self.capture(select_documents(view, walks=(walk,)))
        self.assertEqual(context.scope, "partial")
        self.assertEqual(context.source_failures, (failure,))
        self.assertIs(context.walks[0], walk)
        self.assertTrue(walk.blocked)
        self.assertTrue(context.rdf_complete)
        self.assertEqual(len(context.graph()), 1)

    def test_boundary_preserved(self) -> None:
        """TC-03: a bounded walk never implies full graph closure."""
        view = self.branch()
        walk = walk_documents(view, (FR,), direction="ancestors", max_depth=1)
        context = self.capture(select_documents(view, walks=(walk,)))
        self.assertIs(context.walks[0], walk)
        self.assertEqual([x.record.project_path for x in walk.boundary], [DEC])
        self.assertEqual([x.project_path for x in context.sources], [DEC, FR])

    def test_region_fallback_and_immutability(self) -> None:
        """TC-02/04: complex statement origins, detached graph, frozen tables."""
        view = self.view(source("MR-001", ttl=fence("<urn:a> <urn:p> (<urn:b>) .")))
        context = self.capture(select_documents(view, paths=(MR,)))
        graph = context.graph()
        self.assertEqual(len(graph), 3)
        for t in graph:
            origin, = context.origins(t)
            self.assertEqual(origin.occurrences, ())
        graph.remove((None, None, None))
        self.assertEqual(len(context.graph()), 3)
        with self.assertRaises(TypeError):
            context.by_triple[DUP] = ()
        with self.assertRaises(FrozenInstanceError):
            context.scope = "partial"

    def test_project_context(self) -> None:
        """TC-07: explicit TTL and unclassified Markdown are composable."""
        sources = {
            "model.ttl": acquire_source(self.root / "model.ttl", A),
            "notes.md": acquire_source(self.root / "notes.md", fence(A + "\n" + B)),
        }
        context = compose_project_context(sources, project_root=self.root,
                                          scope="complete")
        self.assertIsNone(context.selection)
        self.assertEqual(context.scope, "complete")
        self.assertEqual(len(context.graph()), 2)
        self.assertEqual(len(context.origins(DUP)), 2)
        self.assertTrue(all(x.role == "project" for x in context.sources))
        sources.clear()
        self.assertEqual(len(context.graph()), 2)

    def test_project_failure(self) -> None:
        """TC-07: explicit missing project source prevents strict graph."""
        failure = DocumentSourceFailure("missing.ttl", "io", "not read")
        context = compose_project_context(
            {"model.ttl": acquire_source(self.root / "model.ttl", A)},
            project_root=self.root, source_failures=(failure,), scope="complete",
        )
        self.assertFalse(context.rdf_complete)
        self.assertIs(context.unavailable[0].failure, failure)
        self.assertEqual(len(context.available_graph()), 1)
        with self.assertRaises(ValueError):
            context.graph()

    def test_project_invalid_paths_and_scope(self) -> None:
        """TC-07: refuse ambiguous or traversing paths and unsupported scope."""
        rdf = acquire_source(self.root / "model.ttl", A)
        with self.assertRaises(ValueError):
            compose_project_context({"../model.ttl": rdf}, project_root=self.root)
        with self.assertRaises(ValueError):
            compose_project_context({}, project_root=Path("relative"))
        with self.assertRaises(ValueError):
            compose_project_context({}, project_root=self.root, scope="unknown")
        with self.assertRaises(ValueError):
            compose_project_context(
                {"model.ttl": rdf}, project_root=self.root,
                source_failures=(DocumentSourceFailure("model.ttl", "io", "x"),),
            )

    def test_independent_blank_nodes_and_relative_iris(self) -> None:
        """TC-02: preserve the identities resolved by each original source."""
        text = "_:a <urn:p> <relative> ."
        view = self.view(source("MR-001", ttl=fence(text)),
                         source("DEC-001-FUN", "MR-001", fence(text)))
        graph = self.capture(select_documents(view, paths=(MR, DEC))).graph()
        nodes = set(graph.subjects())
        self.assertEqual(len(nodes), 2)
        self.assertTrue(all(isinstance(n, BNode) for n in nodes))
        self.assertEqual(set(graph.objects()), {
            URIRef((self.root / "MR/relative").as_uri()),
            URIRef((self.root / "DEC/relative").as_uri()),
        })

    def test_reject_inconsistent_blank_scope(self) -> None:
        """TC-02: never merge accidentally shared blank nodes across parses."""
        rdf = acquire_source(self.root / "a.ttl", "_:x <urn:p> <urn:b> .")
        clone = replace(rdf, path=self.root / "b.ttl")
        with self.assertRaisesRegex(ValueError, "Blank node shared"):
            compose_project_context({"a.ttl": rdf, "b.ttl": clone},
                                    project_root=self.root)
