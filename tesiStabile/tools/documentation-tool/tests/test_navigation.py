"""Contracts for bounded source navigation (DN-01–07)."""
from __future__ import annotations

from dataclasses import FrozenInstanceError
import unittest
from unittest.mock import patch

from ddta_documentation import (
    DocumentNavigation, DocumentSchemaSnapshot, DocumentSourceFailure,
    NavigationDirection, ReferenceScope,
    build_document_navigation, check_reference_constraints,
    load_schema_file, resolve_document_references, walk_documents,
)

from test_relation_cycles import document, recursive_schema
from test_structure import GUIDE
from test_structure_project import FRAMING, make_index

MR = "MR/MR-001.md"
DEC = "DEC/DEC-001-FUN.md"
FR = "FR/FR-001.md"
SR = "SR/SR-001.md"


class NavigationTests(unittest.TestCase):
    """Reuse actual normative declarations and the existing index fixtures."""

    @classmethod
    def setUpClass(cls) -> None:
        """Acquire the real contract and a recursive-category extension."""
        cls.schema = load_schema_file(GUIDE)
        cls.recursive = recursive_schema(cls.schema)

    def branch(self, *, reverse: bool = False) -> DocumentNavigation:
        """Construct two branches and an independent dependency."""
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
        self, *sources: tuple[str, str], scope: ReferenceScope = "complete",
        failures: tuple[DocumentSourceFailure, ...] = (),
        schema: DocumentSchemaSnapshot | None = None,
    ) -> DocumentNavigation:
        """Build one navigation view for the explicitly supplied scope."""
        return build_document_navigation(
            make_index(schema or self.schema, *sources, failures=failures),
            scope=scope,
        )

    def paths(self, view: DocumentNavigation, seeds: tuple[str, ...],
              direction: NavigationDirection,
              depth: int | None) -> list[tuple[str, int]]:
        """Return paths and shortest distances of a public walk result."""
        result = walk_documents(
            view, seeds, direction=direction, max_depth=depth,
        )
        return [(visit.record.project_path, visit.depth)
                for visit in result.visits]

    def test_descendants_depth_zero(self) -> None:
        """DN-03: zero hops selects only the supplied seeds."""
        self.assertEqual(self.paths(self.branch(), (MR,), "descendants", 0),
                         [(MR, 0)])

    def test_descendants_depth_one(self) -> None:
        """DN-03: one hop selects Decision children, not their children."""
        self.assertEqual(
            self.paths(self.branch(), (MR,), "descendants", 1),
            [(MR, 0), (DEC, 1), ("DEC/DEC-002-SEC.md", 1)],
        )

    def test_descendants_depth_two(self) -> None:
        """DN-03: no requirement is included beyond the explicit limit."""
        self.assertEqual(
            self.paths(self.branch(), (MR,), "descendants", 2),
            [(MR, 0), (DEC, 1), ("DEC/DEC-002-SEC.md", 1),
             (FR, 2), ("FR/FR-002.md", 2)],
        )

    def test_unlimited_branch(self) -> None:
        """DN-03: a single branch excludes siblings and unrelated documents."""
        self.assertEqual(
            self.paths(self.branch(), (DEC,), "descendants", None),
            [(DEC, 0), (FR, 1), (SR, 2)],
        )

    def test_ancestors(self) -> None:
        """DN-02: ascending never descends into adjacent branches."""
        self.assertEqual(self.paths(self.branch(), (FR,), "ancestors", None),
                         [(FR, 0), (DEC, 1), (MR, 2)])

    def test_ancestor_limit(self) -> None:
        """DN-03: the parent direction respects its own depth limit."""
        self.assertEqual(self.paths(self.branch(), (SR,), "ancestors", 1),
                         [(SR, 0), (FR, 1)])

    def test_dependencies(self) -> None:
        """DN-02: dependency navigation never follows parent."""
        self.assertEqual(
            self.paths(self.branch(), (FR,), "dependencies", None),
            [(FR, 0), ("MR/MR-002.md", 1)],
        )

    def test_dependents(self) -> None:
        """DN-02: reverse dependencies do not introduce parent or children."""
        self.assertEqual(
            self.paths(self.branch(), ("MR/MR-002.md",), "dependents", None),
            [("MR/MR-002.md", 0), (FR, 1)],
        )

    def test_reciprocal_dependencies(self) -> None:
        """DN-04: dependency cycles terminate without losing written edges."""
        view = self.view(document("MR-001", dependencies=("MR-002",)),
                         document("MR-002", dependencies=("MR-001",)))
        result = walk_documents(
            view, (MR,), direction="dependencies", max_depth=None,
        )
        self.assertEqual([v.depth for v in result.visits], [0, 1])
        self.assertEqual(result.traversed, view.checks)
        self.assertEqual(result.blocked, ())

    def test_diamond_and_multiple_seeds(self) -> None:
        """DN-04: breadth-first distances are minimum across every seed."""
        view = self.view(
            document("MR-001", dependencies=("MR-002", "MR-003")),
            document("MR-002", dependencies=("MR-004",)),
            document("MR-003", dependencies=("MR-004",)),
            document("MR-004"),
        )
        result = walk_documents(
            view, (MR, "MR/MR-003.md", MR), direction="dependencies",
            max_depth=None,
        )
        self.assertEqual(result.seeds, (MR, "MR/MR-003.md"))
        self.assertEqual(
            [(v.record.identifier, v.depth) for v in result.visits],
            [("MR-001", 0), ("MR-003", 0), ("MR-002", 1), ("MR-004", 1)],
        )
        self.assertEqual(len(result.traversed), 4)

    def test_repeated_reference_occurrences(self) -> None:
        """DN-04/06: duplicate written references remain traceable."""
        view = self.view(
            document("MR-001", dependencies=("MR-002", "MR-002")),
            document("MR-002"),
        )
        result = walk_documents(
            view, (MR,), direction="dependencies", max_depth=None,
        )
        self.assertEqual(len(result.visits), 2)
        self.assertEqual([c.reference.relation.item_index
                          for c in result.traversed], [0, 1])

    def test_deterministic_inputs(self) -> None:
        """DN-04: changing acquisition or seed order does not change visits."""
        first, second = self.branch(), self.branch(reverse=True)
        a = walk_documents(first, (DEC, MR), direction="descendants",
                           max_depth=None)
        b = walk_documents(second, (MR, DEC), direction="descendants",
                           max_depth=None)
        self.assertEqual(a.visits, b.visits)
        self.assertEqual(a.traversed, b.traversed)

    def test_boundary_not_expanded(self) -> None:
        """DN-03: a boundary does not assert no additional information."""
        result = walk_documents(
            self.branch(), (MR,), direction="descendants", max_depth=1,
        )
        self.assertEqual(
            [visit.record.identifier for visit in result.boundary],
            ["DEC-001-FUN", "DEC-002-SEC"],
        )
        self.assertEqual(len(result.traversed), 2)
        self.assertEqual(result.blocked, ())

    def test_unlimited_no_boundary(self) -> None:
        """DN-03: unbounded traversal has no depth-cut boundary."""
        result = walk_documents(
            self.branch(), (DEC,), direction="descendants", max_depth=None,
        )
        self.assertEqual(result.boundary, ())

    def test_incompatible_parent_both_directions(self) -> None:
        """DN-05: incompatible resolved parent is visible, not traversed."""
        view = self.view(document("MR-001"), document("FR-001", "MR-001"))
        forward = walk_documents(view, (FR,), direction="ancestors",
                                 max_depth=None)
        reverse = walk_documents(view, (MR,), direction="descendants",
                                 max_depth=None)
        self.assertEqual(len(forward.visits), 1)
        self.assertEqual(len(reverse.visits), 1)
        self.assertEqual(forward.blocked, view.checks)
        self.assertEqual(reverse.blocked, view.checks)
        self.assertEqual(view.checks[0].parent_category, "nonconform")

    def test_forbidden_parent(self) -> None:
        """DN-05: a forbidden field never establishes a hierarchy edge."""
        view = self.view(document("MR-001", "MR-002"), document("MR-002"))
        result = walk_documents(view, (MR,), direction="ancestors",
                                max_depth=None)
        self.assertEqual(result.blocked[0].reference.status, "not-applicable")
        self.assertEqual(len(result.visits), 1)

    def test_self_reference(self) -> None:
        """DN-05: resolved self-dependency is blocked in both orientations."""
        view = self.view(document("MR-001", dependencies=("MR-001",)))
        for direction in ("dependencies", "dependents"):
            with self.subTest(direction=direction):
                result = walk_documents(view, (MR,), direction=direction,
                                        max_depth=None)
                self.assertEqual(result.blocked, view.checks)
                self.assertEqual(result.traversed, ())

    def test_ambiguous_target(self) -> None:
        """DN-05: no physical reverse edge is guessed for ambiguous targets."""
        view = self.view(document("MR-001"),
                         document("MR-001", path="other.md"),
                         document("DEC-001-FUN", "MR-001"))
        result = walk_documents(view, (DEC,), direction="ancestors",
                                max_depth=None)
        self.assertEqual(result.blocked[0].reference.status, "ambiguous")
        self.assertEqual(len(result.visits), 1)
        self.assertEqual(
            self.paths(view, (MR,), "descendants", None), [(MR, 0)],
        )
        self.assertEqual(len(view.index.find_incoming("MR-001")), 1)

    def test_missing_target(self) -> None:
        """DN-05: a missing target is not a fabricated visit."""
        view = self.view(document("FR-001", "DEC-001-FUN"))
        result = walk_documents(view, (FR,), direction="ancestors",
                                max_depth=None)
        self.assertEqual(result.blocked[0].reference.status, "missing")
        self.assertEqual(result.documents, (view.index.by_path[FR],))

    def test_partial_target(self) -> None:
        """DN-05/07: non-observation in partial scope is not proven absence."""
        view = self.view(document("FR-001", "DEC-001-FUN"), scope="partial")
        result = walk_documents(view, (FR,), direction="ancestors",
                                max_depth=None)
        self.assertEqual(result.blocked[0].reference.status, "not-evaluable")
        self.assertFalse(result.navigation.resolution.coverage_complete)

    def test_partial_resolved_target(self) -> None:
        """DN-07: an observed link is usable under explicitly partial scope."""
        view = self.view(document("MR-001"),
                         document("DEC-001-FUN", "MR-001"), scope="partial")
        self.assertEqual(self.paths(view, (DEC,), "ancestors", None),
                         [(DEC, 0), (MR, 1)])
        self.assertFalse(view.resolution.coverage_complete)

    def test_source_failure(self) -> None:
        """DN-07: preserve failure evidence rather than assume coverage."""
        failure = DocumentSourceFailure("FR/bad.md", "decode", "bad UTF-8")
        view = self.view(document("MR-001"), failures=(failure,))
        self.assertIs(view.resolution.source_failures[0], failure)
        self.assertFalse(view.resolution.coverage_complete)

    def test_non_effective_target(self) -> None:
        """DN-05: disputed metadata with one written ID is not a visit."""
        path, text = document("MR-001")
        view = self.view((path, text + document("MR-002")[1]),
                         document("DEC-001-FUN", "MR-001"))
        result = walk_documents(view, (DEC,), direction="ancestors",
                                max_depth=None)
        self.assertEqual(result.blocked[0].reference.status, "non-effective")
        self.assertEqual(len(result.visits), 1)

    def test_framing_is_not_a_virtual_relation(self) -> None:
        """DN-02: Project Framing has no invented ordinary relations."""
        view = self.branch()
        framing_path = FRAMING[0]
        self.assertEqual(
            self.paths(view, (framing_path,), "descendants", None),
            [(framing_path, 0)],
        )
        self.assertNotIn(framing_path, view.incoming)

    def test_incomplete_seed_is_retained(self) -> None:
        """DN-06: an explicit physical seed is not filtered by validity."""
        view = self.view(("FR/draft.md", "# Incomplete document"))
        self.assertEqual(self.paths(view, ("FR/draft.md",), "ancestors", None),
                         [("FR/draft.md", 0)])
        self.assertEqual(view.resolution.unresolved_identity_paths,
                         ("FR/draft.md",))

    def test_extension_recursive_parent(self) -> None:
        """DN-04/05: supported schema changes need no new traversal rules."""
        one, two = "XX/XX-0001.md", "XX/XX-0002.md"
        view = self.view(
            document("MR-001"), document("XX-0001", "MR-001"),
            document("XX-0002", "XX-0001"), schema=self.recursive,
        )
        self.assertEqual(self.paths(view, (two,), "ancestors", None),
                         [(two, 0), (one, 1), (MR, 2)])

    def test_recursive_hierarchy_cycle(self) -> None:
        """DN-04: even a forbidden cycle of category-compatible edges ends."""
        one, two = "XX/XX-0001.md", "XX/XX-0002.md"
        view = self.view(
            document("XX-0001", "XX-0002"), document("XX-0002", "XX-0001"),
            schema=self.recursive,
        )
        result = walk_documents(view, (one,), direction="ancestors",
                                max_depth=None)
        self.assertEqual([v.record.project_path for v in result.visits],
                         [one, two])
        self.assertEqual(len(result.traversed), 2)
        self.assertFalse(result.blocked)

    def test_long_chain_iterative(self) -> None:
        """DN-04: a chain deeper than a Python recursion limit is supported."""
        sources = tuple(
            document(f"XX-{i:04d}", "MR-001" if i == 1 else f"XX-{i-1:04d}")
            for i in range(1, 1101)
        )
        view = self.view(document("MR-001"), *sources, schema=self.recursive)
        result = walk_documents(view, (MR,), direction="descendants",
                                max_depth=None)
        self.assertEqual(len(result.visits), 1101)
        self.assertEqual(result.visits[-1].depth, 1100)

    def test_original_provenance(self) -> None:
        """DN-01/06: exact record, fence and relation identities are reused."""
        view = self.branch()
        result = walk_documents(
            view, (FR,), direction="ancestors", max_depth=1,
        )
        check = result.traversed[0]
        relation = check.reference.relation
        self.assertIs(check, view.outgoing[FR][0])
        self.assertIs(check, view.incoming[DEC][0])
        self.assertIs(relation, view.index.find_outgoing(FR)[0])
        self.assertIs(
            relation.block, view.index.by_path[FR].metadata_blocks[0],
        )
        self.assertIs(result.documents[1], check.reference.target.document)
        self.assertIs(result.navigation, view)

    def test_no_resolution_on_second_walk(self) -> None:
        """DN-01: repeated queries do not resolve or check references again."""
        view = self.branch()
        with patch(
            "ddta_documentation.navigation.resolve_document_references",
            side_effect=AssertionError("unexpected resolution"),
        ), patch(
            "ddta_documentation.navigation.check_reference_constraints",
            side_effect=AssertionError("unexpected constraint check"),
        ):
            self.paths(view, (FR,), "ancestors", None)
            self.paths(view, (FR,), "descendants", None)

    def test_immutable_result(self) -> None:
        """DN-06: consumers cannot mutate the shared view or walk results."""
        view = self.branch()
        result = walk_documents(view, (MR,), direction="descendants",
                                max_depth=1)
        with self.assertRaises(TypeError):
            view.outgoing[MR] = ()
        with self.assertRaises(TypeError):
            view.incoming[MR] = ()
        with self.assertRaises(FrozenInstanceError):
            result.visits = ()
        with self.assertRaises(FrozenInstanceError):
            result.visits[0].depth = 8

    def test_unknown_seed(self) -> None:
        """DN-03: a missing exact path cannot silently yield another record."""
        for seed in ("MR-001", "mr/MR-001.md", "absent.md"):
            with self.subTest(seed=seed), self.assertRaises(ValueError):
                self.paths(self.branch(), (seed,), "descendants", 1)

    def test_empty_seed_set(self) -> None:
        """DN-03: empty seeds select nothing, not the entire project."""
        self.assertEqual(
            self.paths(self.branch(), (), "descendants", None), [],
        )

    def test_string_not_seed_collection(self) -> None:
        """DN-03: reject an accidental string instead of walking characters."""
        with self.assertRaises(ValueError):
            walk_documents(
                self.branch(), MR, direction="ancestors", max_depth=1,
            )

    def test_invalid_depth(self) -> None:
        """DN-03: reject booleans, negative, non-integer and string limits."""
        view = self.branch()
        for depth in (-1, True, 1.5, "1"):
            with self.subTest(depth=depth), self.assertRaises(ValueError):
                walk_documents(view, (MR,), direction="descendants",
                               max_depth=depth)

    def test_invalid_direction(self) -> None:
        """DN-02: do not infer mixing of graph roles or orientations."""
        with self.assertRaises(ValueError):
            walk_documents(self.branch(), (MR,), direction="both", max_depth=1)

    def test_prepare_uses_shared_passes_once(self) -> None:
        """DN-01: the builder does not reimplement the two shared passes."""
        index = make_index(
            self.schema, document("MR-001"),
            document("DEC-001-FUN", "MR-001"),
        )
        with patch(
            "ddta_documentation.navigation.resolve_document_references",
            wraps=resolve_document_references,
        ) as resolver, patch(
            "ddta_documentation.navigation.check_reference_constraints",
            wraps=check_reference_constraints,
        ) as checker:
            view = build_document_navigation(index, scope="complete")
        resolver.assert_called_once_with(index, scope="complete")
        checker.assert_called_once_with(view.resolution)
        self.assertIs(view.index, index)

    def test_scope_must_be_explicit(self) -> None:
        """DN-07: no implicit complete-project coverage for navigation."""
        index = self.branch().index
        with self.assertRaises(TypeError):
            build_document_navigation(index)
        with self.assertRaises(ValueError):
            build_document_navigation(index, scope="unknown")
