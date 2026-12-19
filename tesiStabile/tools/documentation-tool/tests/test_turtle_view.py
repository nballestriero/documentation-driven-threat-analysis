"""Projection and export over a captured documentary RDF context (TV-01–04)."""
from dataclasses import FrozenInstanceError, replace
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rdflib import Graph, URIRef
from rdflib.compare import isomorphic

from ddta_documentation import (
    apply_document_perspective, build_document_navigation,
    compose_document_context, export_turtle_view, load_schema_file,
    resolve_document_natures, select_documents, select_turtle_view,
)
from ddta_rdf import RdfQueryError
from test_selection import DEC, MR, OTHER_MR
from test_structure import GUIDE
from test_structure_project import make_index
from test_turtle_context import A, B, C, DUP, fence, source

QUERY = "CONSTRUCT WHERE { <urn:a> <urn:p> ?o }"
EMPTY = "CONSTRUCT WHERE { <urn:missing> ?p ?o }"


class TurtleViewTests(unittest.TestCase):
    """Use real acquired document revisions and declared perspectives."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.schema = load_schema_file(GUIDE)

    def index(self, *documents, scope="complete"):
        return build_document_navigation(
            make_index(self.schema, *documents), scope=scope,
        )

    def capture(self, navigation, paths):
        return compose_document_context(
            select_documents(navigation, paths=paths),
            project_root=Path(tempfile.gettempdir()).resolve() / "ddta-view",
        )

    def branch(self):
        return self.index(
            source("MR-001", ttl=fence(A)),
            source("DEC-001-FUN", "MR-001", fence(A + "\n" + B)),
            source("FR-001", "DEC-001-FUN", fence(C)),
            source("SR-001", "FR-001", fence(A)),
            source("MR-002", ttl=fence(C)),
        )

    def test_full_view(self) -> None:
        """TV-01: no query preserves exactly the original requested union."""
        context = self.capture(self.branch(), (MR, DEC))
        view = select_turtle_view(context)
        self.assertIs(view.context, context)
        self.assertEqual(view.triples, context.available_triples)
        self.assertIsNone(view.query)
        self.assertEqual(len(view.triples), 2)

    def test_query_provenance(self) -> None:
        """TV-02: preserve every assertion origin, not just one match."""
        context = self.capture(self.branch(), (MR, DEC))
        view = select_turtle_view(context, QUERY)
        self.assertEqual(view.triples, frozenset({DUP}))
        self.assertEqual(view.origins(DUP), context.origins(DUP))
        self.assertEqual(len(view.origins(DUP)), 2)
        for omitted in context.available_triples - view.triples:
            self.assertEqual(view.origins(omitted), ())
        self.assertEqual(view.query, QUERY)

    def test_perspective_roles(self) -> None:
        """TV-02: the source roles and exclusion evidence survive query."""
        nav = self.branch()
        selection = select_documents(nav, paths=tuple(nav.index.by_path))
        perspective = apply_document_perspective(
            selection, resolve_document_natures(nav), perspective="security",
        )
        context = compose_document_context(
            perspective, project_root=Path(tempfile.gettempdir()).resolve(),
        )
        view = select_turtle_view(context, QUERY)
        self.assertIs(view.context.selection, perspective)
        self.assertEqual({o.source.role for o in view.origins(DUP)},
                         {"context", "primary"})

    def test_no_reacquisition(self) -> None:
        """TV-01: query/export never acquire source documents again."""
        context = self.capture(self.branch(), (MR, DEC))
        with patch("ddta_documentation.turtle_context.acquire_source",
                   side_effect=AssertionError):
            text = export_turtle_view(select_turtle_view(context, QUERY))
        self.assertEqual(len(Graph().parse(data=text, format="turtle")), 1)

    def test_empty_query(self) -> None:
        """TV-01: empty graph is a valid result, without fallback."""
        view = select_turtle_view(self.capture(self.branch(), (MR, DEC)), EMPTY)
        self.assertFalse(view.triples)
        self.assertEqual(len(Graph().parse(data=export_turtle_view(view),
                                          format="turtle")), 0)

    def test_incomplete_requires_opt_in(self) -> None:
        """TV-03: strict mode rejects before evaluating either view."""
        nav = self.index(
            source("MR-001", ttl=fence(A) + fence("bad:t <urn:p> <urn:o> .")),
            source("MR-002", ttl=fence(B)),
        )
        context = self.capture(nav, (MR, OTHER_MR))
        with patch("ddta_documentation.turtle_view.select_triples",
                   side_effect=AssertionError):
            for query in (None, QUERY):
                with self.assertRaisesRegex(ValueError, "incomplete"):
                    select_turtle_view(context, query)

    def test_partial_never_includes_incomplete_source(self) -> None:
        """TV-03: explicit opt-in retains source and scope evidence."""
        nav = self.index(
            source("MR-001", ttl=fence(A) + fence("bad:t <urn:p> <urn:o> .")),
            source("MR-002", ttl=fence(B)), scope="partial",
        )
        context = self.capture(nav, (MR, OTHER_MR))
        view = select_turtle_view(context, allow_partial=True)
        self.assertIs(view.context, context)
        self.assertTrue(view.allow_partial)
        self.assertFalse(view.context.rdf_complete)
        self.assertEqual(len(view.context.unavailable), 1)
        self.assertNotIn(DUP, view.triples)
        filtered = select_turtle_view(context, QUERY, allow_partial=True)
        self.assertFalse(filtered.triples)

    def test_export_only_selected_graph(self) -> None:
        """TV-04: standalone TTL is isomorphic to exactly the selected view."""
        view = select_turtle_view(self.capture(self.branch(), (MR, DEC)), QUERY)
        restored = Graph().parse(data=export_turtle_view(view), format="turtle")
        self.assertTrue(isomorphic(restored, view.graph()))
        self.assertEqual(frozenset(restored), frozenset({DUP}))

    def test_detached_and_frozen(self) -> None:
        """TV-02: the view and source remain immutable across graph use."""
        view = select_turtle_view(self.capture(self.branch(), (MR, DEC)), QUERY)
        view.graph().remove(DUP)
        self.assertIn(DUP, view.graph())
        self.assertIn(DUP, view.context.available_triples)
        with self.assertRaises(FrozenInstanceError):
            view.query = EMPTY

    def test_reject_foreign_triple(self) -> None:
        """TV-02: a direct projection may not contain foreign assertions."""
        view = select_turtle_view(self.capture(self.branch(), (MR,)), QUERY)
        foreign = tuple(map(URIRef, ("urn:x", "urn:p", "urn:y")))
        with self.assertRaises(ValueError):
            replace(view, triples=frozenset({foreign}))
        with self.assertRaises(TypeError):
            replace(view, triples={DUP})

    def test_reject_invalid_query(self) -> None:
        """TV-01: selection errors propagate, never replace query by union."""
        with self.assertRaises(RdfQueryError):
            select_turtle_view(self.capture(self.branch(), (MR,)),
                               "SELECT * WHERE {?s ?p ?o}")

    def test_export_uses_only_contributing_bindings(self) -> None:
        """DOC-05C: reuse selected region metadata, not unrelated aliases."""
        a = '@prefix ex: <https://example.invalid/a#> .\nex:S ex:p ex:O .'
        b = '@prefix ex: <https://example.invalid/b#> .\nex:S ex:p ex:O .'
        nav = self.index(
            source("MR-001", ttl=fence(a)),
            source("DEC-001-FUN", "MR-001", fence(a)),
            source("MR-002", ttl=fence(b)),
        )
        context = self.capture(nav, (MR, DEC, OTHER_MR))
        view = select_turtle_view(
            context, "CONSTRUCT WHERE { <https://example.invalid/a#S> ?p ?o }"
        )
        triple, = view.triples
        original = view.origins(triple)
        self.assertEqual(len(original), 2)
        text = export_turtle_view(view)
        self.assertIn("@prefix ex: <https://example.invalid/a#>", text)
        self.assertNotIn("https://example.invalid/b#", text)
        self.assertEqual(set(Graph().parse(data=text, format="turtle")),
                         {triple})
        self.assertEqual(view.origins(triple), original)
