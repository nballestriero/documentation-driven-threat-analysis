"""Declared presentation semantics and context provenance (DP-01–08)."""
from __future__ import annotations

from dataclasses import FrozenInstanceError, replace
from types import MappingProxyType
import unittest
from unittest.mock import patch

from ddta_documentation import (
    DocumentNavigation, DocumentPerspective, DocumentSchemaSnapshot,
    DocumentSourceFailure, PerspectiveItem, ReferenceScope,
    apply_document_perspective,
    build_document_navigation, load_schema_document, load_schema_file,
    resolve_document_natures, select_documents, walk_documents,
)
from ddta_markdown import parse_text

from test_relation_cycles import document, recursive_schema
from test_selection import DEC, FR, MR, OTHER_FR, OTHER_MR, SEC, SR
from test_structure import GUIDE
from test_structure_project import FRAMING, make_index


class PerspectiveTests(unittest.TestCase):
    """Test profile interpretation against actual normative declarations."""

    @classmethod
    def setUpClass(cls) -> None:
        """Acquire the real guide and an extensible recursive contract."""
        cls.schema = load_schema_file(GUIDE)
        cls.recursive = recursive_schema(cls.schema)

    def view(
        self, *sources: tuple[str, str], scope: ReferenceScope = "complete",
        schema: DocumentSchemaSnapshot | None = None,
        failures: tuple[DocumentSourceFailure, ...] = (),
    ) -> DocumentNavigation:
        """Acquire a specific navigation revision."""
        return build_document_navigation(
            make_index(schema or self.schema, *sources, failures=failures),
            scope=scope,
        )

    def branch(self, *, reverse: bool = False) -> DocumentNavigation:
        """Provide two branches and an independent dependency destination."""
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
        return self.view(*(reversed(sources) if reverse else sources))

    def apply(
        self, view: DocumentNavigation, perspective: str,
        paths: tuple[str, ...] | None = None, *,
        categories: tuple[str, ...] | None = None,
        framing: bool = True,
    ) -> DocumentPerspective:
        """Apply one profile to an explicitly chosen set of records."""
        selection = select_documents(
            view, paths=tuple(view.index.by_path) if paths is None else paths,
            categories=categories, include_project_document=framing,
        )
        return apply_document_perspective(
            selection, resolve_document_natures(view),
            perspective=perspective,
        )

    def roles(self, result: DocumentPerspective) -> dict[str, str | None]:
        """Return presentation roles without inferring actual nature."""
        return {item.record.project_path: item.role for item in result.items}

    def item(self, result: DocumentPerspective, path: str) -> PerspectiveItem:
        """Find the exact path in a presentation."""
        return next(item for item in result.items
                    if item.record.project_path == path)

    def variant(self, old: str, new: str) -> DocumentSchemaSnapshot:
        """Acquire a changed policy from a normative source revision."""
        source = self.schema.document.source.replace("\r\n", "\n")
        self.assertEqual(source.count(old), 1, "Unexpected normative baseline")
        return load_schema_document(parse_text(source.replace(old, new, 1)))

    def test_functional_whole_scope(self) -> None:
        """DP-01/02: functional includes common and functional natures."""
        result = self.apply(self.branch(), "functional")
        self.assertEqual(self.roles(result), {
            DEC: "primary", SEC: None, FR: "primary", OTHER_FR: None,
            MR: "primary", OTHER_MR: "primary", SR: None,
            FRAMING[0]: "project-document",
        })
        self.assertEqual(result.context_walks, ())
        self.assertEqual(self.item(result, SR).exclusion, "nature-mismatch")

    def test_security_whole_scope(self) -> None:
        """DP-02/03: security roots get their actual, non-primary ancestors."""
        result = self.apply(self.branch(), "security")
        self.assertEqual(self.roles(result), {
            DEC: "context", SEC: "primary", FR: "context",
            OTHER_FR: "primary", MR: "context", OTHER_MR: None,
            SR: "primary", FRAMING[0]: "project-document",
        })
        self.assertEqual([x.record.project_path for x in result.primary],
                         [SEC, OTHER_FR, SR])
        self.assertEqual([x.record.project_path for x in result.contextual],
                         [DEC, FR, MR])
        self.assertEqual(self.item(result, FR).nature_resolution.nature,
                         "functional")
        self.assertEqual(self.item(result, MR).nature_resolution.nature,
                         "common")

    def test_integrated_whole_scope(self) -> None:
        """DP-02/04: all resolved natures are primary; framing is separate."""
        result = self.apply(self.branch(), "integrated")
        self.assertEqual(len(result.primary), 7)
        self.assertEqual(len(result.project_documents), 1)
        self.assertEqual(result.context_walks, ())
        self.assertEqual(len(result.documents), 8)
        self.assertEqual(result.excluded, ())

    def test_narrow_security_selection(self) -> None:
        """DP-03: expansion ascends only; no sibling branch or dependency."""
        result = self.apply(self.branch(), "security", (SR,))
        self.assertEqual(self.roles(result), {
            DEC: "context", FR: "context", MR: "context", SR: "primary",
        })
        self.assertIsNone(self.item(result, FR).base_item)
        self.assertEqual(result.selection.paths, (SR,))
        self.assertEqual(len(result.selection.documents), 1)

    def test_primary_nature_outside_candidates_is_context(self) -> None:
        """DP-03: a security ancestor is not promoted if outside the base."""
        result = self.apply(self.branch(), "security", (OTHER_FR,))
        self.assertEqual(self.roles(result), {
            SEC: "context", OTHER_FR: "primary", MR: "context",
        })
        self.assertEqual(self.item(result, SEC).nature_resolution.nature,
                         "security")

    def test_context_can_restore_category_exclusion(self) -> None:
        """DP-03/06: context may include a filtered ancestor, with evidence."""
        result = self.apply(self.branch(), "security", (SR, FR, DEC, MR, SEC),
                            categories=("SR",))
        self.assertEqual(self.roles(result), {
            DEC: "context", FR: "context", MR: "context", SR: "primary",
            SEC: None,
        })
        fr = self.item(result, FR)
        self.assertEqual(fr.base_item.exclusion, "category-mismatch")
        self.assertIsNone(fr.exclusion)
        self.assertEqual(self.item(result, SEC).exclusion, "base-excluded")
        self.assertFalse(fr.base_item.included)

    def test_no_primary_no_context(self) -> None:
        """DP-03: excluded/nonmatching candidates never seed ascent."""
        result = self.apply(self.branch(), "security", (FR, DEC, MR))
        self.assertEqual(result.included, ())
        self.assertEqual(result.context_walks, ())
        self.assertEqual(len(result.excluded), 3)

    def test_empty_request(self) -> None:
        """DP-01: no implicit whole-project selection."""
        result = self.apply(self.branch(), "security", ())
        self.assertEqual(result.items, ())
        self.assertEqual(result.context_walks, ())

    def test_no_implicit_context_when_disabled(self) -> None:
        """DP-03: functional/integrated policies do not widen base scope."""
        for profile in ("functional", "integrated"):
            with self.subTest(profile=profile):
                result = self.apply(self.branch(), profile, (FR,))
                self.assertEqual(self.roles(result), {FR: "primary"})
                self.assertEqual(result.context_walks, ())

    def test_framing_respects_explicit_selection(self) -> None:
        """DP-04: framing neither seeds context nor gains ordinary nature."""
        for profile in ("security", "functional", "integrated"):
            with self.subTest(profile=profile):
                result = self.apply(self.branch(), profile, (FRAMING[0],))
                self.assertEqual(self.roles(result),
                                 {FRAMING[0]: "project-document"})
                self.assertEqual(result.context_walks, ())
                self.assertIsNone(result.project_documents[0]
                                  .nature_resolution.nature)

    def test_framing_excluded(self) -> None:
        """DP-04: perspective cannot override an explicit framing exclusion."""
        result = self.apply(self.branch(), "security",
                            (SR, FRAMING[0]), framing=False)
        item = self.item(result, FRAMING[0])
        self.assertIsNone(item.role)
        self.assertEqual(item.exclusion, "base-excluded")
        self.assertEqual(item.base_item.exclusion, "project-document-excluded")

    def test_framing_is_not_a_context_target(self) -> None:
        """DP-04/05: illegal framing metadata does not establish a parent."""
        view = self.view(document("MR-001", path=FRAMING[0]),
                         document("DEC-002-SEC", "MR-001"))
        result = self.apply(view, "security", (SEC,))
        self.assertEqual(self.roles(result), {SEC: "primary"})
        self.assertEqual(len(result.context_walks[0].blocked), 1)

    def test_unresolved_retained_only_by_policy(self) -> None:
        """DP-02: unresolved candidates never become primary under all."""
        view = self.view(document("FR-001", "DEC-001-FUN"),
                         ("FR/FR-009.md", "# Editing"))
        for profile in ("functional", "security", "integrated"):
            with self.subTest(profile=profile):
                result = self.apply(view, profile)
                if profile == "integrated":
                    self.assertEqual(len(result.unresolved), 2)
                    self.assertTrue(all(x.included for x in result.items))
                else:
                    self.assertEqual(result.included, ())
                    self.assertTrue(all(x.exclusion == "nature-unresolved"
                                        for x in result.items))
                self.assertEqual(result.primary, ())
                self.assertEqual(result.context_walks, ())
                self.assertTrue(all(x.nature_resolution.nature is None
                                    for x in result.items))

    def test_unresolved_base_exclusion_is_not_overridden(self) -> None:
        """DP-02: includeUnresolved does not undo a base category filter."""
        result = self.apply(self.view((FR, "# Editing")), "integrated",
                            categories=("FR",))
        self.assertEqual(self.item(result, FR).exclusion, "base-excluded")
        self.assertEqual(result.unresolved, ())

    def test_unresolved_ancestor_remains_context(self) -> None:
        """DP-03: usable parent evidence is pertinent despite uncertainty."""
        view = self.view(document("SR-001", "FR-001"), document("FR-001"))
        result = self.apply(view, "security", (SR,))
        item = self.item(result, FR)
        self.assertEqual(item.role, "context")
        self.assertEqual(item.nature_resolution.status, "unresolved")
        self.assertEqual(result.unresolved, ())

    def test_context_precedes_unresolved_retention(self) -> None:
        """DP-03: one role per record, actual unresolved nature preserved."""
        schema = self.variant(
            "security:\n    primaryNatures:\n    - security\n"
            "    ancestorContext: true\n    includeUnresolved: false",
            "security:\n    primaryNatures:\n    - security\n"
            "    ancestorContext: true\n    includeUnresolved: true",
        )
        view = self.view(document("SR-001", "FR-001"), document("FR-001"),
                         document("FR-002"), schema=schema)
        result = self.apply(view, "security")
        self.assertEqual(self.roles(result), {
            FR: "context", OTHER_FR: "unresolved", SR: "primary",
        })
        self.assertEqual(self.item(result, FR).nature_resolution.status,
                         "unresolved")

    def test_unresolved_candidate_does_not_seed_context(self) -> None:
        """DP-03: an unresolved candidate does not become a context root."""
        schema = self.variant(
            "security:\n    primaryNatures:\n    - security\n"
            "    ancestorContext: true\n    includeUnresolved: false",
            "security:\n    primaryNatures:\n    - security\n"
            "    ancestorContext: true\n    includeUnresolved: true",
        )
        # An admissible inherited chain terminating without a local nature.
        extended = recursive_schema(schema)
        view = self.view(document("XX-0001", "XX-0002"), document("XX-0002"),
                         schema=extended)
        result = self.apply(view, "security", ("XX/XX-0001.md",))
        self.assertEqual(self.roles(result), {"XX/XX-0001.md": "unresolved"})
        self.assertEqual(result.context_walks, ())

    def test_primary_remains_primary_with_context(self) -> None:
        """DP-03/06: context from another primary preserves primary role."""
        result = self.apply(self.branch(), "security", (SEC, OTHER_FR))
        item = self.item(result, SEC)
        self.assertEqual(item.role, "primary")
        self.assertEqual(len(item.context_contributions), 1)
        self.assertEqual(item.context_contributions[0].primary.project_path,
                         OTHER_FR)

    def test_multiple_primary_contributions(self) -> None:
        """DP-06: one context record retains each primary and its distance."""
        result = self.apply(self.branch(), "security", (SR, OTHER_FR, SEC))
        mr = self.item(result, MR)
        self.assertEqual(
            [(c.primary.project_path, c.visit.depth)
             for c in mr.context_contributions],
            [(SEC, 1), (OTHER_FR, 2), (SR, 3)],
        )
        for contribution, walk in zip(mr.context_contributions,
                                      result.context_walks):
            self.assertIs(contribution.walk, walk)
            self.assertIs(contribution.visit, walk.visits[-1])
            self.assertIs(contribution.visit.record, mr.record)

    def test_explicit_dependency_selection_is_retained(self) -> None:
        """DP-03: include permitted candidates from explicit dependencies."""
        view = self.branch()
        walk = walk_documents(
            view, (FR,), direction="dependencies", max_depth=1,
        )
        selection = select_documents(view, walks=(walk,))
        result = apply_document_perspective(
            selection, resolve_document_natures(view),
            perspective="functional",
        )
        self.assertEqual(self.roles(result),
                         {FR: "primary", OTHER_MR: "primary"})
        self.assertIs(result.selection.walks[0], walk)
        base = self.item(result, OTHER_MR).base_item
        self.assertIs(base.contributions[0].visit, walk.visits[1])

    def test_missing_parent_blocked(self) -> None:
        """DP-05: context does not invent a missing document."""
        view = self.view(document("SR-001", "FR-001"))
        result = self.apply(view, "security")
        self.assertEqual(self.roles(result), {SR: "primary"})
        blocked = result.context_walks[0].blocked
        self.assertEqual(blocked[0].reference.status, "missing")
        self.assertIs(blocked[0], view.outgoing[SR][0])

    def test_partial_parent_blocked(self) -> None:
        """DP-05/07: absence cannot be inferred from a partial scope."""
        view = self.view(document("SR-001", "FR-001"), scope="partial")
        result = self.apply(view, "security")
        self.assertEqual(result.context_walks[0].blocked[0].reference.status,
                         "not-evaluable")
        self.assertEqual(result.natures.navigation.resolution.scope, "partial")

    def test_partial_observed_parent(self) -> None:
        """DP-05/07: admissible context is available in partial scope."""
        view = self.view(document("SR-001", "FR-001"), document("FR-001"),
                         scope="partial")
        result = self.apply(view, "security", (SR,))
        self.assertEqual(self.roles(result), {FR: "context", SR: "primary"})
        self.assertEqual(result.natures.navigation.resolution.scope, "partial")

    def test_ambiguous_parent(self) -> None:
        """DP-05: neither ambiguous target may enter context automatically."""
        view = self.view(document("SR-001", "FR-001"), document("FR-001"),
                         document("FR-001", path="alt/requirement.md"))
        result = self.apply(view, "security", (SR,))
        self.assertEqual(self.roles(result), {SR: "primary"})
        self.assertEqual(result.context_walks[0].blocked[0].reference.status,
                         "ambiguous")

    def test_incompatible_parent(self) -> None:
        """DP-05: category-incompatible parent is blocked by navigation."""
        view = self.view(document("DEC-002-SEC", "FR-001"),
                         document("FR-001"))
        result = self.apply(view, "security", (SEC,))
        self.assertEqual(self.roles(result), {SEC: "primary"})
        self.assertEqual(result.context_walks[0].blocked[0].parent_category,
                         "nonconform")

    def test_non_effective_parent(self) -> None:
        """DP-05: non-effective identity observations are not context."""
        path, text = document("FR-001")
        view = self.view(document("SR-001", "FR-001"),
                         (path, text + "\n" + document("FR-002")[1]))
        result = self.apply(view, "security", (SR,))
        self.assertEqual(self.roles(result), {SR: "primary"})
        self.assertEqual(result.context_walks[0].blocked[0].reference.status,
                         "non-effective")

    def test_source_failure(self) -> None:
        """DP-07: inaccessible sources and coverage are carried unchanged."""
        failure = DocumentSourceFailure(FR, "io", "Unavailable")
        view = self.view(document("SR-001", "FR-001"), failures=(failure,))
        result = self.apply(view, "security")
        self.assertEqual(result.natures.navigation.index.source_failures,
                         (failure,))
        self.assertEqual(self.roles(result), {SR: "primary"})
        self.assertEqual(result.context_walks[0].blocked[0].reference.status,
                         "not-evaluable")

    def test_dependency_not_context(self) -> None:
        """DP-03: dependsOn is never expanded implicitly by ancestorContext."""
        view = self.view(document("SR-001", dependencies=("MR-001",)),
                         document("MR-001"))
        result = self.apply(view, "security", (SR,))
        self.assertEqual(self.roles(result), {SR: "primary"})
        self.assertEqual(result.context_walks[0].traversed, ())

    def fixed_recursive(self) -> DocumentSchemaSnapshot:
        """Make a declared recursive category with a local security nature."""
        source = self.recursive.document.source.replace("\r\n", "\n")
        block = next(b for b in self.recursive.document.fenced_blocks
                     if b.info == "yaml ddta-document-schema"
                     and "category: XX\n" in b.content)
        return load_schema_document(parse_text(source.replace(
            block.content, block.content.replace(
                "mode: inheritParent", "mode: fixed\n  value: security",
            ), 1,
        )))

    def test_context_cycle_terminates(self) -> None:
        """DP-05: cycles do not repeat or attach the seed to itself."""
        schema = self.fixed_recursive()
        view = self.view(document("XX-0001", "XX-0002"),
                         document("XX-0002", "XX-0001"), schema=schema)
        result = self.apply(view, "security", ("XX/XX-0001.md",))
        self.assertEqual(self.roles(result), {
            "XX/XX-0001.md": "primary", "XX/XX-0002.md": "context",
        })
        self.assertEqual(len(result.context_walks[0].traversed), 2)
        self.assertEqual(result.primary[0].context_contributions, ())

    def test_self_parent_blocked(self) -> None:
        """DP-05: self-parent cannot generate a context contribution."""
        view = self.view(document("XX-0001", "XX-0001"),
                         schema=self.fixed_recursive())
        result = self.apply(view, "security")
        self.assertEqual(len(result.primary), 1)
        self.assertEqual(result.contextual, ())
        self.assertEqual(result.context_walks[0].blocked[0].self_reference,
                         "nonconform")

    def test_long_ancestor_chain(self) -> None:
        """DP-05: context navigation is not constrained by recursion depth."""
        sources = [document("MR-001")]
        sources.extend(document(f"XX-{i:04d}", f"XX-{i+1:04d}")
                       for i in range(1, 1050))
        sources.append(document("XX-1050", "MR-001"))
        view = self.view(*sources, schema=self.fixed_recursive())
        result = self.apply(view, "security", ("XX/XX-0001.md",))
        self.assertEqual(len(result.primary), 1)
        self.assertEqual(len(result.contextual), 1050)
        self.assertEqual(result.context_walks[0].visits[-1].depth, 1050)

    def test_duplicate_local_identity(self) -> None:
        """DP-02/06: distinct physical primary candidates are never merged."""
        view = self.view(document("DEC-002-SEC", "MR-001"),
                         document("DEC-002-SEC", "MR-001",
                                  path="alt/choice.md"),
                         document("MR-001"))
        result = self.apply(view, "security")
        self.assertEqual(len(result.primary), 2)
        self.assertEqual(len(self.item(result, MR).context_contributions), 2)

    def test_unknown_profile(self) -> None:
        """DP-01: unknown names and invalid request types are rejected."""
        view = self.branch()
        for profile in ("Security", "", "all", None, True, []):
            with self.subTest(profile=profile), self.assertRaises(ValueError):
                self.apply(view, profile)

    def test_new_profile_and_domain(self) -> None:
        """DP-08: new declared nature and perspective need no Python fork."""
        source = self.schema.document.source.replace("\r\n", "\n")
        source = source.replace("- security\nperspectives:",
                                "- security\n- assurance\nperspectives:", 1)
        source = source.replace(
            "perspectives:\n",
            "perspectives:\n  assurance:\n"
            "    primaryNatures: [assurance]\n"
            "    ancestorContext: false\n"
            "    includeUnresolved: false\n", 1,
        ).replace("value: common", "value: assurance", 1)
        schema = load_schema_document(parse_text(source))
        view = self.view(document("MR-001"), document("DEC-001-FUN"),
                         schema=schema)
        result = self.apply(view, "assurance")
        self.assertEqual(self.roles(result), {DEC: None, MR: "primary"})
        self.assertIs(result.policy, schema.common.perspectives["assurance"])

    def test_changed_profile_is_authoritative(self) -> None:
        """DP-08: changing a declared profile changes actual roles."""
        schema = self.variant("primaryNatures:\n    - security",
                              "primaryNatures:\n    - functional")
        view = self.view(document("FR-001", "DEC-001-FUN"),
                         document("DEC-001-FUN"), document("SR-001", "FR-001"),
                         schema=schema)
        result = self.apply(view, "security")
        self.assertEqual(self.roles(result), {
            DEC: "primary", FR: "primary", SR: None,
        })

    def test_foreign_navigation_and_scope(self) -> None:
        """DP-01: equivalent records do not permit mixed view revisions."""
        nav = self.branch()
        selection = select_documents(nav, paths=(SR,))
        for other in (self.branch(), build_document_navigation(
            nav.index, scope="partial",
        )):
            with self.subTest(scope=other.resolution.scope):
                with self.assertRaises(ValueError):
                    apply_document_perspective(
                        selection, resolve_document_natures(other),
                        perspective="security",
                    )

    def test_foreign_selection_record(self) -> None:
        """DP-01: a mismatched physical revision in a selection is rejected."""
        nav = self.branch()
        selection = select_documents(nav, paths=(SR,))
        foreign = self.branch().index.by_path[SR]
        bad = replace(selection, items=(
            replace(selection.items[0], record=foreign),
        ))
        with self.assertRaises(ValueError):
            apply_document_perspective(
                bad, resolve_document_natures(nav), perspective="security",
            )

    def test_inconsistent_nature_snapshot(self) -> None:
        """DP-01: an incomplete or foreign nature map is not combined."""
        nav = self.branch()
        selection = select_documents(nav, paths=(SR,))
        natures = resolve_document_natures(nav)
        mapping = dict(natures.by_path)
        mapping.pop(SR)
        bad = replace(natures, by_path=MappingProxyType(mapping))
        foreign = resolve_document_natures(self.branch())
        foreign_mapping = dict(foreign.by_path)
        other = replace(natures, by_path=MappingProxyType(foreign_mapping),
                        resolutions=foreign.resolutions)
        for snapshot in (bad, other):
            with self.assertRaises(ValueError):
                apply_document_perspective(selection, snapshot,
                                           perspective="security")

    def test_original_evidence(self) -> None:
        """DP-06: exact base item, nature, record, policy and view survive."""
        nav = self.branch()
        selection = select_documents(nav, paths=(FR, SR))
        natures = resolve_document_natures(nav)
        result = apply_document_perspective(selection, natures,
                                            perspective="security")
        item = self.item(result, FR)
        self.assertIs(item.base_item, selection.items[0])
        self.assertIs(item.nature_resolution, natures.by_path[FR])
        self.assertIs(item.record, nav.index.by_path[FR])
        self.assertIs(result.policy,
                      self.schema.common.perspectives["security"])
        self.assertIs(result.natures, natures)
        self.assertIs(result.selection, selection)

    def test_no_reacquisition_or_resolution(self) -> None:
        """DP-06/07: reuse the shared navigator only for requested context."""
        nav = self.branch()
        selection = select_documents(nav, paths=(SR,))
        natures = resolve_document_natures(nav)
        with patch("ddta_documentation.perspective.walk_documents",
                   wraps=walk_documents) as walk, patch(
            "ddta_documentation.navigation.resolve_document_references",
            side_effect=AssertionError,
        ), patch("ddta_documentation.navigation.check_reference_constraints",
                 side_effect=AssertionError), patch(
            "ddta_documentation.nature.resolve_document_natures",
            side_effect=AssertionError,
        ), patch("ddta_documentation.document.acquire_document",
                 side_effect=AssertionError), patch(
            "ddta_documentation.structure.validate_document_structure",
            side_effect=AssertionError,
        ), patch(
            "ddta_documentation.relation_validation.validate_project_relations",
            side_effect=AssertionError,
        ):
            apply_document_perspective(selection, natures,
                                       perspective="functional")
            walk.assert_not_called()
            apply_document_perspective(selection, natures,
                                       perspective="security")
            walk.assert_called_once_with(nav, (SR,), direction="ancestors",
                                         max_depth=None)

    def test_order_deterministic(self) -> None:
        """DP-06: source and input ordering do not determine role ordering."""
        a = self.apply(self.branch(), "security", (SR, SEC, OTHER_FR))
        b = self.apply(self.branch(reverse=True), "security",
                       (OTHER_FR, SEC, SR))
        self.assertEqual(a, b)
        self.assertEqual(tuple(self.roles(a)), tuple(sorted(self.roles(a))))

    def test_immutable_result(self) -> None:
        """DP-06: no mutation of view, item, or context contribution."""
        result = self.apply(self.branch(), "security", (SR,))
        with self.assertRaises(FrozenInstanceError):
            result.items = ()
        with self.assertRaises(FrozenInstanceError):
            result.contextual[0].role = "primary"
        with self.assertRaises(FrozenInstanceError):
            result.contextual[0].context_contributions[0].visit = None
        self.assertEqual(result.documents,
                         tuple(item.record for item in result.included))
