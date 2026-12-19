"""Standalone DOC-05B regression cases against the real schema and APIs."""
from pathlib import Path
import unittest
from typing import Iterable

from ddta_markdown import MarkdownDocument, parse_text
from ddta_documentation import (
    DocumentSchemaSnapshot, DocumentSelection, DocumentTree, ReferenceScope,
    build_document_index, build_document_navigation, build_document_tree,
    load_schema_document, load_schema_file, select_default_context,
    select_tree_documents,
)

GUIDE = Path(__file__).resolve().parents[1] / "docs/DDTA_DOCUMENTATION.md"


def source(
    identifier: str, parent: str | None = None,
    dependency: str | None = None,
) -> MarkdownDocument:
    """Build minimal observed metadata, not a normative approved document."""
    fields = [f"id: {identifier}", f"title: {identifier}", "status: approved"]
    if parent is not None:
        fields.append(f"parent: {parent}")
    if dependency is not None:
        fields.extend(["dependsOn:", f"- {dependency}"])
    return parse_text("```yaml ddta-document\n" + "\n".join(fields)
                      + f"\n```\n\n# {identifier}\n")


class ContextSelectionTests(unittest.TestCase):
    """Check policy independently of LSP, RDF composition and the editor."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.schema = load_schema_file(GUIDE)

    def setUp(self) -> None:
        self.sources = [
            ("MR/MR-001.md", source("MR-001")),
            ("MR/MR-002.md", source("MR-002")),
            ("DEC/DEC-001-FUN.md", source("DEC-001-FUN", "MR-001")),
            ("DEC/DEC-002-FUN.md", source("DEC-002-FUN", "MR-001", "MR-002")),
            ("DEC/DEC-003-SEC.md", source("DEC-003-SEC", "MR-001")),
            ("FR/FR-001.md", source("FR-001", "DEC-001-FUN")),
        ]

    def tree(
        self, *, extra: Iterable[tuple[str, MarkdownDocument]] = (),
        replace_path: str | None = None,
        replacement: MarkdownDocument | None = None,
        scope: ReferenceScope = "complete", schema: DocumentSchemaSnapshot | None = None,
    ) -> DocumentTree:
        """Create a fresh immutable index from the indicated observations."""
        entries = [(p, replacement if p == replace_path
                    and replacement is not None else d)
                   for p, d in self.sources] + list(extra)
        index = build_document_index(schema or self.schema, entries)
        return build_document_tree(build_document_navigation(index, scope=scope))

    @staticmethod
    def ids(selection: DocumentSelection) -> set[str | None]:
        """Return selected identifiers for a readable exact-set assertion."""
        return {record.identifier for record in selection.documents}

    def test_default(self) -> None:
        tree = self.tree()
        result = select_default_context(tree, "DEC/DEC-001-FUN.md")
        self.assertEqual(result.status, "ready")
        self.assertEqual(self.ids(result.selection),
                         {"MR-001", "DEC-001-FUN", "DEC-002-FUN", "DEC-003-SEC",
                          "FR-001"})

    def test_leaf_ancestors(self) -> None:
        result = select_default_context(self.tree(), "FR/FR-001.md")
        self.assertEqual(result.status, "ready")
        self.assertEqual(self.ids(result.selection), {"MR-001", "DEC-001-FUN", "FR-001"})

    def test_root_has_no_siblings(self) -> None:
        result = select_default_context(self.tree(), "MR/MR-001.md")
        self.assertEqual(result.status, "ready")
        self.assertEqual(self.ids(result.selection), {
            "MR-001", "DEC-001-FUN", "DEC-002-FUN", "DEC-003-SEC",
        })

    def test_depth_and_flags(self) -> None:
        """DOC05-C02: all controls are independent of document category."""
        tree = self.tree()
        path = "MR/MR-001.md"
        for depth, expected in (
            (0, set()),
            (1, {"DEC-001-FUN", "DEC-002-FUN", "DEC-003-SEC"}),
            (2, {"DEC-001-FUN", "DEC-002-FUN", "DEC-003-SEC", "FR-001"}),
            (None, {"DEC-001-FUN", "DEC-002-FUN", "DEC-003-SEC", "FR-001"}),
        ):
            with self.subTest(depth=depth):
                result = select_default_context(
                    tree, path, include_current=False, include_ancestors=False,
                    include_siblings=False, descendants_depth=depth)
                self.assertEqual(self.ids(result.selection), expected)
        anchor = "DEC/DEC-001-FUN.md"
        for options, expected in (
            ({"include_current": True}, {"DEC-001-FUN"}),
            ({"include_ancestors": True}, {"MR-001"}),
            ({"include_siblings": True}, {"DEC-002-FUN", "DEC-003-SEC"}),
            ({"descendants_depth": 1}, {"FR-001"}),
            ({}, set()),
        ):
            with self.subTest(options=options):
                policy = dict(include_current=False, include_ancestors=False,
                              include_siblings=False, descendants_depth=0)
                policy.update(options)
                self.assertEqual(self.ids(select_default_context(
                    tree, anchor, **policy).selection), expected)

    def test_previous_policy_explicit(self) -> None:
        """The old contextual choice is now an ordinary explicit policy."""
        result = select_default_context(
            self.tree(), "DEC/DEC-001-FUN.md", include_current=False,
            descendants_depth=0)
        self.assertEqual(self.ids(result.selection),
                         {"MR-001", "DEC-002-FUN", "DEC-003-SEC"})

    def test_invalid_policy(self) -> None:
        """Reject invalid direct API values, including boolean depths."""
        tree = self.tree()
        for options in ({"include_current": 1}, {"include_siblings": "false"},
                        {"descendants_depth": True}, {"descendants_depth": -1},
                        {"descendants_depth": 1.5}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                select_default_context(tree, "MR/MR-001.md", **options)

    def test_parent_missing(self) -> None:
        tree = self.tree(replace_path="DEC/DEC-001-FUN.md",
                         replacement=source("DEC-001-FUN", "MR-099"))
        result = select_default_context(tree, "DEC/DEC-001-FUN.md")
        self.assertEqual(result.status, "unresolved")
        self.assertEqual(result.selection.documents, ())
        self.assertEqual(tree.by_path["DEC/DEC-001-FUN.md"].status,
                         "parent-unresolved")
        self.assertEqual(select_default_context(tree, "FR/FR-001.md").status,
                         "unresolved")

    def test_ambiguous_parent(self) -> None:
        tree = self.tree(extra=(("duplicate/MR-001.md", source("MR-001")),))
        result = select_default_context(tree, "DEC/DEC-001-FUN.md")
        self.assertEqual(result.status, "unresolved")
        self.assertEqual(result.selection.documents, ())
        self.assertEqual(tree.by_path["MR/MR-001.md"].status,
                         "identity-unresolved")
        self.assertIn("duplicate/MR-001.md", tree.by_path)

    def test_missing_required_parent(self) -> None:
        tree = self.tree(replace_path="DEC/DEC-001-FUN.md",
                         replacement=source("DEC-001-FUN"))
        self.assertEqual(select_default_context(tree, "DEC/DEC-001-FUN.md")
                         .status, "unresolved")

    def test_invalid_nonstring_parent_not_root(self) -> None:
        tree = self.tree(replace_path="MR/MR-001.md",
                         replacement=source("MR-001", "42"))
        self.assertEqual(tree.by_path["MR/MR-001.md"].status, "parent-unresolved")

    def test_hierarchy_cycle(self) -> None:
        entries = [
            ("DEC/DEC-010-FUN.md", source("DEC-010-FUN", "DEC-011-FUN")),
            ("DEC/DEC-011-FUN.md", source("DEC-011-FUN", "DEC-010-FUN")),
        ]
        tree = self.tree(extra=entries)
        self.assertEqual(len(tree.cycles), 1)
        for path, _ in entries:
            self.assertEqual(tree.by_path[path].status, "hierarchy-cycle")
            self.assertIsNone(tree.by_path[path].parent_path)
            self.assertEqual(select_default_context(tree, path).status,
                             "unresolved")

    def test_single_and_branch_selection_do_not_expand_dependencies(self) -> None:
        tree = self.tree()
        single = select_tree_documents(tree, paths=["MR/MR-001.md"])
        self.assertEqual(self.ids(single), {"MR-001"})
        branch = select_tree_documents(
            tree, paths=["FR/FR-001.md"],
            branches=["MR/MR-001.md", "DEC/DEC-001-FUN.md"],
        )
        self.assertEqual(self.ids(branch), {
            "MR-001", "DEC-001-FUN", "DEC-002-FUN", "DEC-003-SEC", "FR-001",
        })
        self.assertEqual(len(branch.documents), 5)
        self.assertIs(branch.navigation, tree.navigation)

    def test_invalid_node_explicit_selection(self) -> None:
        tree = self.tree(replace_path="DEC/DEC-001-FUN.md",
                         replacement=source("DEC-001-FUN", "MR-099"))
        self.assertEqual(self.ids(select_tree_documents(
            tree, paths=["DEC/DEC-001-FUN.md"])), {"DEC-001-FUN"})

    def test_tree_remains_complete_when_selection_partial(self) -> None:
        tree = self.tree(scope="partial", extra=(
            ("notes.txt.md", parse_text("# Unclassified")),
            ("PROJECT_FRAMING.md", parse_text("# Project")),
        ))
        self.assertEqual(len(tree.nodes), 7)
        self.assertIn("notes.txt.md", tree.navigation.index.excluded_paths)
        self.assertFalse(tree.navigation.resolution.coverage_complete)
        framing = select_default_context(tree, "PROJECT_FRAMING.md")
        self.assertEqual(framing.status, "not-applicable")
        self.assertEqual(framing.selection.documents, ())

    def test_new_category_via_existing_loader(self) -> None:
        original = self.schema.document
        root = next(block for block in original.find_fenced_blocks(
            info="yaml ddta-document-schema")
                    if "record: documentType" in block.content
                    and "category: MR" in block.content)
        extension = root.content.replace("MR", "UX")
        schema = load_schema_document(parse_text(
            original.source + "\n\n```yaml ddta-document-schema\n"
            + extension.rstrip() + "\n```\n"
        ))
        tree = self.tree(schema=schema, extra=(("UX/UX-001.md", source("UX-001")),))
        self.assertEqual(tree.by_path["UX/UX-001.md"].status, "root")
        self.assertEqual(select_default_context(tree, "UX/UX-001.md").status,
                         "ready")

    def test_unknown_path_rejected(self) -> None:
        with self.assertRaises(ValueError):
            select_tree_documents(self.tree(), branches=["unknown.md"])


if __name__ == "__main__":
    unittest.main()
