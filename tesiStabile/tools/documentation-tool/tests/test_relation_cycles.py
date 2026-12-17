"""Directed hierarchy cycle recognition over resolved evidence (DV-R06)."""
from __future__ import annotations

from dataclasses import FrozenInstanceError
import unittest
from unittest.mock import patch

from ddta_documentation import (
    DocumentSchemaSnapshot, DocumentSourceFailure, ReferenceResolutionResult,
    ReferenceScope,
    find_hierarchy_cycles, load_schema_document, load_schema_file,
    resolve_document_references, validate_project_relations,
)
from ddta_markdown import parse_text

from test_structure import GUIDE, metadata
from test_structure_project import FRAMING, make_index


def document(
    identifier: str, parent: str | None = None, *,
    dependencies: tuple[str, ...] = (), path: str | None = None,
) -> tuple[str, str]:
    """Build a minimal metadata-only source; structure is not under test."""
    fields = f"id: {identifier}\ntitle: T\nstatus: approved\n"
    if parent is not None:
        fields += f"parent: {parent}\n"
    if dependencies:
        fields += "dependsOn: [" + ", ".join(dependencies) + "]\n"
    return (
        path or f"{identifier.split('-')[0]}/{identifier}.md",
        metadata(fields),
    )


def recursive_schema(schema: DocumentSchemaSnapshot) -> DocumentSchemaSnapshot:
    """Add a synthetic category with both a root path and recursive parents."""
    block = next(b for b in schema.document.fenced_blocks
                 if b.info == "yaml ddta-document-schema"
                 and "category: FR\n" in b.content)
    extra = (
        block.content.replace("category: FR", "category: XX")
        .replace("^FR-", "^XX-")
        .replace("[0-9]{3}", "[0-9]{4}")
        .replace("(?!000)", "(?!0000)")
        .replace("directory: FR", "directory: XX")
        .replace("    - DEC\n", "    - MR\n    - XX\n")
    )
    return load_schema_document(parse_text(
        schema.document.source + "\n```yaml ddta-document-schema\n"
        + extra + "```\n",
    ))


class CycleTests(unittest.TestCase):
    """Check graph traversal without a second acquisition or resolution."""

    @classmethod
    def setUpClass(cls) -> None:
        """Load the real guide and an extension from the same declaration."""
        cls.schema = load_schema_file(GUIDE)
        cls.recursive = recursive_schema(cls.schema)

    def resolution(
        self, *sources: tuple[str, str], scope: ReferenceScope = "complete",
        schema: DocumentSchemaSnapshot | None = None,
        failures: tuple[DocumentSourceFailure, ...] = (),
    ) -> ReferenceResolutionResult:
        """Construct immutable evidence once from the requested sources."""
        return resolve_document_references(
            make_index(schema or self.schema, *sources, failures=failures),
            scope=scope,
        )

    def test_two_node_cycle(self) -> None:
        """DV-R06: independently incompatible categories can form a cycle."""
        result = self.resolution(document("FR-018", "FR-019"),
                                 document("FR-019", "FR-018"))
        cycles = find_hierarchy_cycles(result)
        self.assertEqual(len(cycles), 1)
        self.assertEqual(cycles[0].project_paths,
                         ("FR/FR-018.md", "FR/FR-019.md"))
        for ref, original in zip(cycles[0].references, result.references):
            self.assertIs(ref, original)

    def test_three_node_cycle_with_tail(self) -> None:
        """DV-R06: preserve directed order, exclude nonmember incoming tail."""
        result = self.resolution(
            document("FR-001", "FR-004"), document("FR-002", "FR-004"),
            document("FR-004", "FR-003"), document("FR-003", "FR-002"),
        )
        cycles = find_hierarchy_cycles(result)
        self.assertEqual(len(cycles), 1)
        cycle = cycles[0]
        self.assertEqual(cycle.project_paths,
                         ("FR/FR-002.md", "FR/FR-004.md", "FR/FR-003.md"))
        for i, ref in enumerate(cycle.references):
            next_ref = cycle.references[(i + 1) % len(cycle.references)]
            self.assertIs(ref.target.document, next_ref.relation.source)

    def test_disconnected_cycles_deterministic(self) -> None:
        """DV-R06/07: one canonical report per directed cycle, stable order."""
        sources = (
            document("FR-018", "FR-019"), document("FR-019", "FR-018"),
            document("FR-009", "FR-002"), document("FR-002", "FR-009"),
            document("FR-001", "FR-019"), document("FR-010", "FR-002"),
        )
        a = find_hierarchy_cycles(self.resolution(*sources))
        b = find_hierarchy_cycles(self.resolution(*reversed(sources)))
        self.assertEqual(a, b)
        self.assertEqual([x.project_paths for x in a], [
            ("FR/FR-002.md", "FR/FR-009.md"),
            ("FR/FR-018.md", "FR/FR-019.md"),
        ])

    def test_acyclic_chain(self) -> None:
        """DV-R06: a chain and converging incoming edges are not cycles."""
        result = self.resolution(
            document("MR-001"), document("DEC-001-FUN", "MR-001"),
            document("FR-001", "DEC-001-FUN"),
            document("FR-002", "DEC-001-FUN"),
        )
        self.assertEqual(find_hierarchy_cycles(result), ())

    def test_parent_self_not_cycle_finding(self) -> None:
        """DV-R05/06: direct self-parent is already covered by DV-R05."""
        result = self.resolution(document("FR-001", "FR-001"))
        self.assertEqual(find_hierarchy_cycles(result), ())

    def test_dependency_cycles_ignored(self) -> None:
        """DV-R06: reciprocal and indirect dependencies are allowed."""
        result = self.resolution(
            document("MR-001", dependencies=("MR-002",)),
            document("MR-002", dependencies=("MR-003",)),
            document("MR-003", dependencies=("MR-001",)),
        )
        self.assertEqual(find_hierarchy_cycles(result), ())

    def test_mixed_edge_roles_not_cycle(self) -> None:
        """DV-R06: mixing a parent and a dependency cannot create a cycle."""
        result = self.resolution(
            document("MR-001", dependencies=("DEC-001-FUN",)),
            document("DEC-001-FUN", "MR-001"),
        )
        self.assertEqual(find_hierarchy_cycles(result), ())

    def test_missing_target_does_not_close_cycle(self) -> None:
        """DV-R06: a path with no resolved return edge is not a cycle."""
        result = self.resolution(document("FR-001", "FR-002"),
                                 document("FR-002", "FR-003"))
        self.assertEqual(find_hierarchy_cycles(result), ())

    def test_ambiguous_id_does_not_close_cycle(self) -> None:
        """DV-R06/07: never choose a competing identity as cycle member."""
        result = self.resolution(
            document("FR-001", "FR-002"), document("FR-002", "FR-001"),
            document("FR-002", path="other.md"),
        )
        self.assertEqual(find_hierarchy_cycles(result), ())

    def test_duplicate_source_identifier_not_joined(self) -> None:
        """DV-R06: key the graph by resolved paths, not written IDs."""
        result = self.resolution(
            document("FR-001", "FR-002", path="a.md"),
            document("FR-001", "FR-003", path="b.md"),
            document("FR-002", "FR-001"), document("FR-003"),
        )
        self.assertEqual(find_hierarchy_cycles(result), ())

    def test_non_effective_target_does_not_close_cycle(self) -> None:
        """DV-R06: a disputed mapping never contributes a guessed edge."""
        path, text = document("FR-002", "FR-001")
        result = self.resolution(
            document("FR-001", "FR-002"),
            (path, text + document("FR-003", "FR-001")[1]),
        )
        self.assertEqual(find_hierarchy_cycles(result), ())

    def test_forbidden_parent_not_cycle(self) -> None:
        """DV-R02: structural inadmissibility excludes that edge."""
        result = self.resolution(
            document("MR-001", "DEC-001-FUN"),
            document("DEC-001-FUN", "MR-001"),
        )
        self.assertEqual(find_hierarchy_cycles(result), ())

    def test_project_framing_not_cycle(self) -> None:
        """DV-R02: the framing document is not a node of the ordinary graph."""
        result = self.resolution(
            document("FR-001", "FR-002"),
            document("FR-002", "FR-001", path=FRAMING[0]),
        )
        self.assertEqual(find_hierarchy_cycles(result), ())

    def test_partial_cycle_is_retained(self) -> None:
        """DV-R08: an observed cycle is not erased by partial scope."""
        result = self.resolution(
            document("FR-001", "FR-002"), document("FR-002", "FR-001"),
            scope="partial",
        )
        self.assertFalse(result.coverage_complete)
        self.assertEqual(len(find_hierarchy_cycles(result)), 1)

    def test_failed_scope_cycle_is_retained(self) -> None:
        """DV-R08: unrelated failed sources cannot erase a closed cycle."""
        result = self.resolution(
            document("FR-001", "FR-002"), document("FR-002", "FR-001"),
            failures=(DocumentSourceFailure("lost.md", "io", "failed"),),
        )
        self.assertFalse(result.coverage_complete)
        self.assertEqual(len(find_hierarchy_cycles(result)), 1)

    def test_recursive_declared_category_cycle(self) -> None:
        """DV-R09: even compatible recursive categories must be acyclic."""
        index = make_index(
            self.recursive, document("XX-0001", "XX-0002"),
            document("XX-0002", "XX-0001"),
        )
        result = validate_project_relations(index, scope="complete")
        self.assertEqual([f.rule_id for f in result.findings], ["DV-R06"])
        self.assertTrue(all(c.parent_category == "conform"
                            for c in result.constraints))

    def test_recursive_category_chain_allowed(self) -> None:
        """DV-R09: a recursive category with a root alternative is legal."""
        index = make_index(
            self.recursive, document("XX-0001", "XX-0002"),
            document("XX-0002", "MR-001"), document("MR-001"),
        )
        result = validate_project_relations(index, scope="complete")
        self.assertEqual(result.status, "conform")
        self.assertEqual(result.cycles, ())

    def test_long_chain_iterative(self) -> None:
        """DV-R06: traverse more than Python's usual recursion depth."""
        sources = [
            document(f"XX-{i:04}", f"XX-{i + 1:04}")
            for i in range(1, 1200)
        ]
        sources.append(document("XX-1200", "XX-1199"))
        result = self.resolution(*sources, schema=self.recursive)
        cycles = find_hierarchy_cycles(result)
        self.assertEqual(len(cycles), 1)
        self.assertEqual(cycles[0].project_paths,
                         ("XX/XX-1199.md", "XX/XX-1200.md"))

    def test_logical_path_order_not_id_order(self) -> None:
        """DV-R07: canonical rotation uses the actual logical source path."""
        result = self.resolution(
            document("FR-001", "FR-002", path="z.md"),
            document("FR-002", "FR-001", path="a.md"),
        )
        cycle = find_hierarchy_cycles(result)[0]
        self.assertEqual(cycle.project_paths, ("a.md", "z.md"))
        self.assertEqual(cycle.references[0].relation.source.identifier,
                         "FR-002")

    def test_immutable_cycle(self) -> None:
        """DV-R07: returned cycle and original evidence remain immutable."""
        cycle = find_hierarchy_cycles(self.resolution(
            document("FR-001", "FR-002"), document("FR-002", "FR-001"),
        ))[0]
        with self.assertRaises(FrozenInstanceError):
            cycle.references = ()

    def test_empty_graph(self) -> None:
        """DV-R06: no applicable edges means no observed cycle."""
        self.assertEqual(find_hierarchy_cycles(self.resolution()), ())

    def test_no_second_lookup(self) -> None:
        """DV-R01/10: cycle pass consumes resolved records only."""
        result = self.resolution(
            document("FR-001", "FR-002"), document("FR-002", "FR-001"),
        )
        with patch("builtins.open", side_effect=AssertionError("I/O")), patch(
            "ddta_documentation.index_models.DocumentIndex.resolve_identifier",
            side_effect=AssertionError("lookup"),
        ), patch("ddta_documentation.relations.resolve_document_references",
                 side_effect=AssertionError("resolution")):
            self.assertEqual(len(find_hierarchy_cycles(result)), 1)


if __name__ == "__main__":
    unittest.main()
