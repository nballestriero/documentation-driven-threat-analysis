"""Composition and filtering of captured document selections (DL-01–07)."""
from __future__ import annotations

from dataclasses import FrozenInstanceError, replace
import unittest
from unittest.mock import patch

from ddta_documentation import (
    DocumentNavigation, DocumentSchemaSnapshot, DocumentSourceFailure,
    NavigationResult, NavigationVisit, build_document_navigation,
    load_schema_file, select_documents, walk_documents,
)

from test_relation_cycles import document, recursive_schema
from test_structure import GUIDE
from test_structure_project import FRAMING, make_index

MR = "MR/MR-001.md"
DEC = "DEC/DEC-001-FUN.md"
FR = "FR/FR-001.md"
SR = "SR/SR-001.md"
SEC = "DEC/DEC-002-SEC.md"
OTHER_FR = "FR/FR-002.md"
OTHER_MR = "MR/MR-002.md"


class SelectionTests(unittest.TestCase):
    """Use real contracts and explicit incremental source observations."""

    @classmethod
    def setUpClass(cls) -> None:
        """Load the current schema and one generic extension."""
        cls.schema = load_schema_file(GUIDE)
        cls.recursive = recursive_schema(cls.schema)

    def branch(
        self, *, reverse: bool = False,
    ) -> DocumentNavigation:
        """Construct two branches and a cross-cutting dependency."""
        sources = (
            FRAMING,
            document("MR-001"),
            document("DEC-001-FUN", "MR-001"),
            document("DEC-002-SEC", "MR-001"),
            document("FR-001", "DEC-001-FUN", dependencies=("MR-002",)),
            document("FR-002", "DEC-002-SEC"),
            document("SR-001", "FR-001"),
            document("MR-002"),
        )
        ordered = tuple(reversed(sources)) if reverse else sources
        return build_document_navigation(
            make_index(self.schema, *ordered), scope="complete",
        )

    def view(
        self, *sources: tuple[str, str],
        schema: DocumentSchemaSnapshot | None = None,
    ) -> DocumentNavigation:
        """Prepare explicitly supplied sources using the current contract."""
        return build_document_navigation(
            make_index(schema or self.schema, *sources), scope="complete",
        )

    def vertical(
        self, navigation: DocumentNavigation,
    ) -> tuple[NavigationResult, NavigationResult]:
        """Prepare independent up/down walks from the same FR."""
        return (
            walk_documents(navigation, (FR,), direction="ancestors",
                           max_depth=None),
            walk_documents(navigation, (FR,), direction="descendants",
                           max_depth=1),
        )

    def test_explicit_paths(self) -> None:
        """DL-01: direct paths select only those physical records."""
        view = self.branch()
        result = select_documents(view, paths=(SR, MR, SR))
        self.assertEqual(result.paths, (MR, SR))
        self.assertEqual(
            result.documents, (view.index.by_path[MR], view.index.by_path[SR]),
        )
        self.assertTrue(all(i.explicit for i in result.items))
        self.assertTrue(all(not i.contributions for i in result.items))

    def test_vertical_union_no_siblings(self) -> None:
        """DL-02: union of independent walks never expands sibling branches."""
        view = self.branch()
        walks = self.vertical(view)
        result = select_documents(view, walks=walks)
        self.assertEqual([r.project_path for r in result.documents],
                         [DEC, FR, MR, SR])
        self.assertEqual(result.walks, walks)
        self.assertFalse(any(i.explicit for i in result.items))

    def test_dependency_expansion_is_explicit(self) -> None:
        """DL-02: a dependency joins the selection only when requested."""
        view = self.branch()
        walks = self.vertical(view)
        dep = walk_documents(
            view, (FR,), direction="dependencies", max_depth=1,
        )
        result = select_documents(view, walks=(*walks, dep))
        self.assertIn(view.index.by_path[OTHER_MR], result.documents)
        self.assertNotIn(view.index.by_path[OTHER_FR], result.documents)
        self.assertNotIn(view.index.by_path[SEC], result.documents)

    def test_direct_and_walk_evidence(self) -> None:
        """DL-03: preserve all original contributions for a shared seed."""
        view = self.branch()
        up, down = self.vertical(view)
        result = select_documents(view, paths=(FR,), walks=(up, down))
        item = next(i for i in result.items if i.record.project_path == FR)
        self.assertTrue(item.explicit)
        self.assertEqual(len(item.contributions), 2)
        self.assertEqual([c.walk_index for c in item.contributions], [0, 1])
        self.assertIs(item.contributions[0].visit, up.visits[0])
        self.assertIs(item.contributions[1].visit, down.visits[0])
        self.assertIs(item.record, view.index.by_path[FR])
        self.assertIs(result.walks[0], up)

    def test_repeated_walk_contributions(self) -> None:
        """DL-03: duplicate input walks do not duplicate physical documents."""
        view = self.branch()
        up, _ = self.vertical(view)
        result = select_documents(view, walks=(up, up))
        self.assertEqual(len(result.documents), 3)
        for item in result.items:
            self.assertEqual(len(item.contributions), 2)
            self.assertIs(item.contributions[0].visit,
                          item.contributions[1].visit)

    def test_category_filter_after_walk(self) -> None:
        """DL-04: filtering a Decision does not prune its FR descendants."""
        view = self.branch()
        walk = walk_documents(
            view, (MR,), direction="descendants", max_depth=2,
        )
        result = select_documents(view, walks=(walk,), categories=("FR",))
        self.assertEqual([r.project_path for r in result.documents],
                         [FR, OTHER_FR])
        self.assertEqual([i.record.project_path for i in result.excluded],
                         [DEC, SEC, MR])
        self.assertTrue(all(i.exclusion == "category-mismatch"
                            for i in result.excluded))
        self.assertIs(result.walks[0], walk)

    def test_multiple_categories(self) -> None:
        """DL-04: an allowlist is a union of exact normative categories."""
        view = self.branch()
        result = select_documents(
            view, walks=self.vertical(view), categories=("SR", "MR", "MR"),
        )
        self.assertEqual(result.categories, ("MR", "SR"))
        self.assertEqual([r.project_path for r in result.documents], [MR, SR])

    def test_none_and_empty_filter_differ(self) -> None:
        """DL-04: no category restriction is not an empty allowlist."""
        view = self.branch()
        a = select_documents(view, paths=(MR, FR), categories=None)
        b = select_documents(view, paths=(MR, FR), categories=())
        self.assertEqual(len(a.documents), 2)
        self.assertEqual(b.documents, ())
        self.assertEqual(len(b.excluded), 2)

    def test_unresolved_declared_category(self) -> None:
        """DL-04: do not infer a category from an apparent FR filename."""
        path = "FR/FR-009.md"
        view = self.view((path, "# Incomplete document"))
        result = select_documents(view, paths=(path,), categories=("FR",))
        self.assertEqual(result.documents, ())
        self.assertEqual(result.excluded[0].exclusion, "category-unresolved")

    def test_unfiltered_incomplete_record(self) -> None:
        """DL-04: a direct path is consultable without category filters."""
        path = "FR/FR-009.md"
        view = self.view((path, "# Incomplete document"))
        result = select_documents(view, paths=(path,))
        self.assertIs(result.documents[0], view.index.by_path[path])

    def test_declared_not_filename_or_directory(self) -> None:
        """DL-04: the declared contract is independent of conflicting paths."""
        path = "FR/FR-009.md"
        view = self.view(document("MR-001", path=path))
        accepted = select_documents(view, paths=(path,), categories=("MR",))
        rejected = select_documents(view, paths=(path,), categories=("FR",))
        self.assertEqual(accepted.documents, (view.index.by_path[path],))
        self.assertEqual(rejected.excluded[0].exclusion, "category-mismatch")

    def test_duplicate_identity_retains_physical_paths(self) -> None:
        """DL-03/04: direct paths do not arbitrarily choose a duplicate ID."""
        view = self.view(document("MR-001"), document("MR-001", path="a.md"))
        result = select_documents(
            view, paths=(MR, "a.md"), categories=("MR",),
        )
        self.assertEqual([r.project_path for r in result.documents],
                         [MR, "a.md"])

    def test_framing_can_be_retained_independently(self) -> None:
        """DL-05: Project Framing is not a fabricated ordinary category."""
        view = self.branch()
        framing = FRAMING[0]
        result = select_documents(
            view, paths=(framing, MR, FR), categories=("MR",),
        )
        self.assertEqual({r.project_path for r in result.documents},
                         {framing, MR})
        self.assertEqual(result.excluded[0].record.project_path, FR)

    def test_framing_can_be_excluded(self) -> None:
        """DL-05: caller can omit a framing candidate from any selection."""
        view = self.branch()
        result = select_documents(
            view, paths=(FRAMING[0], MR), include_project_document=False,
        )
        self.assertEqual(result.documents, (view.index.by_path[MR],))
        self.assertEqual(result.excluded[0].exclusion,
                         "project-document-excluded")

    def test_no_implicit_framing(self) -> None:
        """DL-05: retaining framing does not discover or add it."""
        view = self.branch()
        result = select_documents(view, paths=(MR,))
        self.assertNotIn(view.index.by_path[FRAMING[0]], result.documents)

    def test_empty_request_is_empty(self) -> None:
        """DL-01: no paths and no walk do not mean the entire project."""
        result = select_documents(self.branch())
        self.assertEqual(result.items, ())
        self.assertEqual(result.documents, ())

    def test_explicit_whole_scope(self) -> None:
        """DL-01: the observed project-wide set can be requested explicitly."""
        view = self.branch()
        result = select_documents(view, paths=view.index.by_path)
        self.assertEqual(result.documents, view.index.documents)

    def test_new_category_requires_no_code_change(self) -> None:
        """DL-04: an extension category uses the same filter."""
        one = "XX/XX-0001.md"
        view = self.view(document("MR-001"), document("XX-0001", "MR-001"),
                         schema=self.recursive)
        result = select_documents(view, paths=(MR, one), categories=("XX",))
        self.assertEqual(result.documents, (view.index.by_path[one],))

    def test_foreign_navigation_rejected(self) -> None:
        """DL-06: equal records from a different view cannot be mixed."""
        a, b = self.branch(), self.branch()
        up, _ = self.vertical(a)
        with self.assertRaises(ValueError):
            select_documents(b, walks=(up,))

    def test_foreign_record_rejected(self) -> None:
        """DL-06: stale record objects cannot enter a current selection."""
        a, b = self.branch(), self.branch()
        up, _ = self.vertical(a)
        forged = replace(
            up, visits=(NavigationVisit(b.index.by_path[FR], 0),),
        )
        with self.assertRaises(ValueError):
            select_documents(a, walks=(forged,))

    def test_foreign_scope_rejected(self) -> None:
        """DL-06: even the same index with a different scope is a new view."""
        view = self.branch()
        partial = build_document_navigation(view.index, scope="partial")
        up, _ = self.vertical(partial)
        with self.assertRaises(ValueError):
            select_documents(view, walks=(up,))

    def test_no_second_walk_resolution_or_acquisition(self) -> None:
        """DL-02: composition consumes results without a second walk."""
        view = self.branch()
        walks = self.vertical(view)
        with patch(
            "ddta_documentation.navigation.resolve_document_references",
            side_effect=AssertionError("unexpected resolution"),
        ), patch(
            "ddta_documentation.navigation.walk_documents",
            side_effect=AssertionError("unexpected walk"),
        ), patch(
            "ddta_documentation.document.acquire_document",
            side_effect=AssertionError("unexpected acquisition"),
        ):
            result = select_documents(view, walks=walks)
        self.assertEqual(len(result.documents), 4)

    def test_partial_and_failure_preserved(self) -> None:
        """DL-07: retain scope and failure even when selecting a subset."""
        failure = DocumentSourceFailure("FR/bad.md", "decode", "bad UTF-8")
        index = make_index(
            self.schema, document("MR-001"), failures=(failure,),
        )
        view = build_document_navigation(index, scope="partial")
        result = select_documents(view, paths=(MR,))
        self.assertIs(result.navigation, view)
        self.assertIs(result.navigation.resolution.source_failures[0], failure)
        self.assertEqual(result.navigation.resolution.scope, "partial")
        self.assertFalse(result.navigation.resolution.coverage_complete)

    def test_blocked_and_boundary_retained(self) -> None:
        """DL-07: even excluded paths keep the original walk limitations."""
        view = self.view(document("MR-001", dependencies=("MR-002",)))
        blocked = walk_documents(view, (MR,), direction="dependencies",
                                 max_depth=None)
        boundary = walk_documents(view, (MR,), direction="dependencies",
                                  max_depth=0)
        result = select_documents(
            view, walks=(blocked, boundary), categories=("FR",),
        )
        self.assertEqual(result.documents, ())
        self.assertIs(result.walks[0].blocked[0], blocked.blocked[0])
        self.assertIs(result.walks[1].boundary[0], boundary.visits[0])

    def test_order_deterministic(self) -> None:
        """DL-03: acquisition/path order is not selection priority."""
        a, b = self.branch(), self.branch(reverse=True)
        left = select_documents(a, paths=(FR, MR), walks=self.vertical(a))
        right = select_documents(b, paths=(MR, FR), walks=self.vertical(b))
        self.assertEqual(left.items, right.items)
        self.assertEqual(left.documents, right.documents)

    def test_immutable_selection(self) -> None:
        """DL-03: cannot mutate the selected candidates or their evidence."""
        view = self.branch()
        result = select_documents(view, walks=self.vertical(view))
        with self.assertRaises(FrozenInstanceError):
            result.items = ()
        with self.assertRaises(FrozenInstanceError):
            result.items[0].explicit = False
        with self.assertRaises(FrozenInstanceError):
            result.items[0].contributions[0].walk_index = 9

    def test_unknown_path(self) -> None:
        """DL-01: reject unknown IDs or paths; do not resolve implicitly."""
        view = self.branch()
        for path in ("MR-001", "mr/MR-001.md", "bad.md"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                select_documents(view, paths=(path,))

    def test_unknown_category(self) -> None:
        """DL-04: unknown filter names are explicit input errors."""
        view = self.branch()
        for category in ("fr", "ProjectFraming", "OTHER"):
            with self.subTest(category=category):
                with self.assertRaises(ValueError):
                    select_documents(view, paths=(MR,), categories=(category,))

    def test_string_not_collection(self) -> None:
        """DL-01/04: reject single strings as path/category collections."""
        view = self.branch()
        with self.assertRaises(ValueError):
            select_documents(view, paths=MR)
        with self.assertRaises(ValueError):
            select_documents(view, paths=(MR,), categories="MR")

    def test_invalid_framing_flag(self) -> None:
        """DL-05: do not coerce integers or strings to a presentation flag."""
        view = self.branch()
        for value in (0, 1, "false", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                select_documents(view, include_project_document=value)

    def test_invalid_walk(self) -> None:
        """DL-06: reject unknown objects rather than guess a navigation."""
        with self.assertRaises(ValueError):
            select_documents(self.branch(), walks=(object(),))
