"""Public index query and resolution contracts (DI-07, DI-13–15)."""
from __future__ import annotations

from dataclasses import FrozenInstanceError
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ddta_documentation import (
    DocumentIndex, DocumentSchemaSnapshot, DocumentSourceFailure,
    build_document_index, build_document_index_from_files,
    load_schema_document, load_schema_file,
)
from ddta_markdown import MarkdownDocument, parse_text

GUIDE = Path(__file__).resolve().parents[1] / "docs" / "DDTA_DOCUMENTATION.md"


def meta(content: str) -> str:
    """Wrap one written metadata mapping."""
    return f"```yaml ddta-document\n{content}```\n\n"


def source(path: str, text: str) -> tuple[str, MarkdownDocument]:
    """Pair a logical path with a captured Markdown revision."""
    return path, parse_text(text, source_id=f"buffer:{path}")


class QueryTests(unittest.TestCase):
    """Use only the public query API of a real-schema index."""

    @classmethod
    def setUpClass(cls) -> None:
        """Load the real normative guide once."""
        cls.schema = load_schema_file(GUIDE)

    def build(self, *pairs: tuple[str, str]) -> DocumentIndex:
        """Build a bounded immutable index from synthetic source text."""
        return build_document_index(
            self.schema, (source(path, text) for path, text in pairs),
        )

    def test_find_all(self) -> None:
        """DI-13: all matches retain the canonical index order."""
        index = self.build(
            ("FR/b.md", meta("id: FR-002\n")),
            ("FR/a.md", meta("id: FR-001\n")),
            ("notes.md", "# unrelated"),
        )
        self.assertEqual(index.find_documents(), index.documents)
        self.assertEqual(
            [record.project_path for record in index.find_documents()],
            ["FR/a.md", "FR/b.md"],
        )

    def test_find_exact_path(self) -> None:
        """DI-13: path queries never normalize case or choose aliases."""
        index = self.build(("FR/FR-001.md", meta("id: FR-001\n")))
        self.assertEqual(
            index.find_documents(project_path="FR/FR-001.md"),
            (index.documents[0],),
        )
        self.assertEqual(index.find_documents(project_path="fr/FR-001.md"), ())
        self.assertEqual(index.find_documents(project_path="FR"), ())

    def test_filter_category_evidence(self) -> None:
        """DI-02, DI-13: category evidence selectors are independent."""
        index = self.build(
            ("MR/DEC-003-FUN.md", meta("id: FR-018\n")),
            ("FR/draft.md", "# incomplete"),
        )
        mismatch = index.by_path["MR/DEC-003-FUN.md"]
        incomplete = index.by_path["FR/draft.md"]
        self.assertEqual(index.find_documents(category="FR"), (mismatch,))
        self.assertEqual(index.find_documents(category="DEC"), ())
        self.assertEqual(index.find_documents(
            category="DEC", category_evidence="filename",
        ), (mismatch,))
        self.assertEqual(index.find_documents(
            category="MR", category_evidence="directory",
        ), (mismatch,))
        self.assertEqual(index.find_documents(
            category="FR", category_evidence="any",
        ), (incomplete, mismatch))

    def test_conjunctive_document_filters(self) -> None:
        """DI-13: filters combine; conflicting evidence is not repaired."""
        index = self.build(
            ("MR/DEC-003-FUN.md", meta("id: FR-018\n")),
            ("FR/FR-018.md", meta("id: FR-018\n")),
        )
        self.assertEqual(index.find_documents(
            project_path="MR/DEC-003-FUN.md", category="DEC",
        ), ())
        self.assertEqual(index.find_documents(
            project_path="MR/DEC-003-FUN.md", category="DEC",
            category_evidence="filename",
        ), (index.by_path["MR/DEC-003-FUN.md"],))
        self.assertEqual(index.find_documents(category="unknown"), ())

    def test_project_document_filter(self) -> None:
        """DI-13: special-name observation does not assert correct layout."""
        index = self.build(
            ("PROJECT_FRAMING.md", "# framing"),
            ("FR/PROJECT_FRAMING.md", "# misplaced"),
            ("FR/FR-001.md", meta("id: FR-001\n")),
        )
        self.assertEqual(
            [record.project_path for record in index.find_documents(
                project_document_name=True,
            )],
            ["FR/PROJECT_FRAMING.md", "PROJECT_FRAMING.md"],
        )
        self.assertEqual(index.find_documents(project_document_name=False),
                         (index.by_path["FR/FR-001.md"],))

    def test_document_filter_competing_declarations(self) -> None:
        """DI-05, DI-13: declared category is an effective observation."""
        index = self.build(("notes/draft.md",
                            meta("id: FR-001\n") + meta("id: FR-002\n")))
        self.assertEqual(index.find_documents(category="FR"), ())
        self.assertEqual(index.find_documents(
            category="FR", category_evidence="any",
        ), ())
        self.assertEqual(len(index.find_identifier_occurrences("FR-001")), 1)

    def test_bad_selectors(self) -> None:
        """DI-13: unsupported selectors cannot silently suppress results."""
        index = self.build()
        with self.assertRaises(ValueError):
            index.find_documents(category_evidence="unknown")
        with self.assertRaises(ValueError):
            index.find_incoming("missing", kind="unknown")
        with self.assertRaises(ValueError):
            index.find_outgoing("missing.md", kind="unknown")

    def test_identifier_queries(self) -> None:
        """DI-06, DI-13: preserve all written ID occurrences."""
        index = self.build(
            ("FR/a.md", meta("id: FR-001\n")),
            ("FR/b.md", meta("id: FR-001\n") + meta("id: FR-002\n")),
            ("FR/c.md", meta("id: FR-001\n")),
        )
        all_matches = index.find_identifier_occurrences("FR-001")
        self.assertIs(all_matches, index.by_identifier["FR-001"])
        self.assertEqual(len(all_matches), 3)
        self.assertEqual([o.effective for o in all_matches],
                         [True, False, True])
        self.assertEqual(index.find_identifier_occurrences(
            "FR-001", effective_only=True,
        ), (all_matches[0], all_matches[2]))
        self.assertEqual(index.find_identifier_occurrences("fr-001"), ())

    def test_sequence_queries(self) -> None:
        """DI-06, DI-13: lookup uses stored keys, not guessed progressions."""
        index = self.build(
            ("DEC/a.md", meta("id: DEC-003-FUN\n")),
            ("DEC/b.md", meta("id: DEC-003-SEC\n")
             + meta("id: DEC-004-FUN\n")),
        )
        matches = index.find_sequence_occurrences("DEC", "DEC-003")
        self.assertIs(matches, index.by_sequence[("DEC", "DEC-003")])
        self.assertEqual([o.identifier for o in matches],
                         ["DEC-003-FUN", "DEC-003-SEC"])
        self.assertEqual(index.find_sequence_occurrences(
            "DEC", "DEC-003", effective_only=True,
        ), (matches[0],))
        self.assertEqual(index.find_sequence_occurrences("DEC", "003"), ())
        self.assertEqual(index.find_sequence_occurrences("MR", "DEC-003"), ())

    def test_resolved(self) -> None:
        """DI-14: a sole usable declaration resolves to the same record."""
        index = self.build(("FR/FR-001.md", meta("id: FR-001\n")))
        result = index.resolve_identifier("FR-001")
        self.assertEqual(result.status, "resolved")
        self.assertEqual(result.identifier, "FR-001")
        self.assertTrue(result.is_resolved)
        self.assertTrue(result.acquisition_complete)
        self.assertIs(result.document, index.documents[0])
        self.assertIs(result.occurrences, index.by_identifier["FR-001"])

    def test_resolution_not_validation(self) -> None:
        """DI-14: observed invalid strings are not silently normalized."""
        index = self.build(("FR/draft.md", meta("id: FR-000\n")))
        result = index.resolve_identifier("FR-000")
        self.assertTrue(result.is_resolved)
        self.assertIsNone(result.occurrences[0].document_type)
        self.assertIs(result.document, index.documents[0])

    def test_missing_not_observed(self) -> None:
        """DI-14: a filename is not a written identity declaration."""
        index = self.build(("FR/FR-001.md", "missing metadata"))
        result = index.resolve_identifier("FR-001")
        self.assertEqual(result.status, "not-observed")
        self.assertEqual(result.occurrences, ())
        self.assertIsNone(result.document)
        self.assertFalse(result.is_resolved)

    def test_ambiguous_distinct_files(self) -> None:
        """DI-14: no first/last-wins resolution across files."""
        index = self.build(
            ("FR/a.md", meta("id: FR-001\n")),
            ("FR/b.md", meta("id: FR-001\n")),
        )
        result = index.resolve_identifier("FR-001")
        self.assertEqual(result.status, "ambiguous")
        self.assertEqual(len(result.occurrences), 2)
        self.assertIsNone(result.document)
        self.assertFalse(result.is_resolved)

    def test_ambiguous_even_with_effective_occurrence(self) -> None:
        """DI-14: competing evidence is never filtered out in resolution."""
        index = self.build(
            ("FR/a.md", meta("id: FR-001\n")),
            ("FR/b.md", meta("id: FR-001\n") + meta("id: FR-002\n")),
        )
        self.assertEqual(len(index.find_identifier_occurrences(
            "FR-001", effective_only=True,
        )), 1)
        result = index.resolve_identifier("FR-001")
        self.assertEqual(result.status, "ambiguous")
        self.assertEqual(len(result.occurrences), 2)
        self.assertIsNone(result.document)

    def test_ambiguous_same_file(self) -> None:
        """DI-14: two occurrences in a file remain competing evidence."""
        index = self.build((
            "FR/a.md", meta("id: FR-001\n") + meta("id: FR-001\n"),
        ))
        result = index.resolve_identifier("FR-001")
        self.assertEqual(result.status, "ambiguous")
        self.assertEqual([o.block_index for o in result.occurrences], [0, 1])

    def test_non_effective_single_occurrence(self) -> None:
        """DI-14: one ID occurrence may belong to competing declarations."""
        index = self.build((
            "FR/a.md", meta("id: FR-001\n") + meta("id: FR-002\n"),
        ))
        result = index.resolve_identifier("FR-001")
        self.assertEqual(result.status, "non-effective")
        self.assertEqual(len(result.occurrences), 1)
        self.assertFalse(result.is_resolved)
        self.assertIsNone(result.document)

    def test_outgoing_and_incoming(self) -> None:
        """DI-07, DI-13: role filters reuse original edge objects."""
        index = self.build(
            ("FR/a.md", meta(
                "id: FR-001\nparent: DEC-001-FUN\n"
                "dependsOn: [FR-002, FR-002]\n",
            )),
            ("FR/b.md", meta("id: FR-002\nparent: DEC-001-FUN\n")),
        )
        edges = index.find_outgoing("FR/a.md")
        self.assertIs(edges, index.outgoing["FR/a.md"])
        self.assertEqual(index.find_outgoing("FR/a.md", kind="parent"),
                         (edges[0],))
        self.assertEqual(index.find_outgoing("FR/a.md", kind="dependsOn"),
                         edges[1:])
        parent_edges = index.find_incoming("DEC-001-FUN", kind="parent")
        self.assertEqual(len(parent_edges), 2)
        self.assertIs(parent_edges[0], edges[0])
        self.assertEqual(index.find_incoming("FR-002", kind="dependsOn"),
                         edges[1:])
        self.assertIs(index.find_incoming("FR-002"), index.incoming["FR-002"])
        self.assertEqual(index.find_incoming("FR-002", kind="parent"), ())

    def test_effective_relation_filter(self) -> None:
        """DI-13: the optional filter cannot affect raw relation evidence."""
        index = self.build(
            ("FR/a.md", meta("id: FR-001\nparent: DEC-001-FUN\n")),
            ("FR/b.md",
             meta("id: FR-002\nparent: DEC-001-FUN\n")
             + meta("id: FR-003\nparent: DEC-001-FUN\n")),
        )
        all_edges = index.find_incoming("DEC-001-FUN")
        self.assertEqual(len(all_edges), 3)
        self.assertEqual(index.find_incoming(
            "DEC-001-FUN", kind="parent", effective_only=True,
        ), (all_edges[0],))
        self.assertEqual(index.find_outgoing(
            "FR/b.md", effective_only=True,
        ), ())

    def test_target_ambiguity_does_not_change_raw_edges(self) -> None:
        """DI-07, DI-14: raw reverse lookup does not resolve its target."""
        index = self.build(
            ("FR/a.md", meta("id: FR-001\n")),
            ("FR/b.md", meta("id: FR-001\n")),
            ("FR/c.md", meta("id: FR-003\ndependsOn: [FR-001, FR-999]\n")),
        )
        self.assertEqual(index.resolve_identifier("FR-001").status,
                         "ambiguous")
        self.assertEqual(index.resolve_identifier("FR-999").status,
                         "not-observed")
        self.assertEqual(len(index.find_incoming("FR-001")), 1)
        self.assertEqual(len(index.find_incoming("FR-999")), 1)

    def test_empty_reference_queries(self) -> None:
        """DI-13: absent keys return empty immutable tuples."""
        index = self.build()
        self.assertEqual(index.find_outgoing("missing.md"), ())
        self.assertEqual(index.find_incoming("missing"), ())

    def test_no_transitive_inference(self) -> None:
        """DI-07, DI-13: chained dependencies do not create a new edge."""
        index = self.build(
            ("FR/a.md", meta("id: FR-001\ndependsOn: [FR-002]\n")),
            ("FR/b.md", meta("id: FR-002\ndependsOn: [FR-003]\n")),
            ("FR/c.md", meta("id: FR-003\ndependsOn: [FR-001]\n")),
        )
        self.assertEqual([r.target_id for r in index.find_outgoing("FR/a.md")],
                         ["FR-002"])
        self.assertEqual([r.source.project_path
                          for r in index.find_incoming("FR-003")],
                         ["FR/b.md"])

    def test_query_extended_category(self) -> None:
        """DI-11, DI-13: new declared categories need no query change."""
        guide = self.schema.document
        original = next(
            block.content for block in guide.find_fenced_blocks(
                info="yaml ddta-document-schema",
            ) if "category: FR\n" in block.content
        )
        new = original.replace("category: FR", "category: XR")
        new = new.replace("pattern: ^FR-", "pattern: ^XR-")
        new = new.replace("directory: FR", "directory: Extended")
        schema = load_schema_document(parse_text(
            guide.source + "\n\n```yaml ddta-document-schema\n"
            + new + "```\n",
        ))
        index = build_document_index(schema, [
            source("Extended/XR-001.md", meta("id: XR-001\n")),
        ])
        self.assertEqual(index.find_documents(category="XR"),
                         index.documents)
        self.assertEqual(len(index.find_sequence_occurrences(
            "XR", "XR-001",
        )), 1)
        self.assertTrue(index.resolve_identifier("XR-001").is_resolved)

    def test_query_no_reacquisition_or_normative_rematch(self) -> None:
        """DI-13: queries reuse the original observations and scope."""
        index = self.build(("FR/a.md", meta(
            "id: FR-001\nparent: DEC-001-FUN\n",
        )))
        with patch("ddta_documentation.index.acquire_document",
                   side_effect=AssertionError), patch(
            "ddta_documentation.index.parse_file", side_effect=AssertionError,
        ), patch.object(
            DocumentSchemaSnapshot, "category_for_id",
            side_effect=AssertionError,
        ):
            self.assertEqual(len(index.find_documents(category="FR")), 1)
            self.assertEqual(len(index.find_identifier_occurrences(
                "FR-001",
            )), 1)
            self.assertEqual(len(index.find_sequence_occurrences(
                "FR", "FR-001",
            )), 1)
            self.assertTrue(index.resolve_identifier("FR-001").is_resolved)
            self.assertEqual(len(index.find_outgoing("FR/a.md")), 1)
            self.assertEqual(len(index.find_incoming("DEC-001-FUN")), 1)

    def test_incomplete_file_acquisition(self) -> None:
        """DI-15: unresolved identity is not proven absent on failed read."""
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "FR-001.md").write_bytes(
                meta("id: FR-001\n").encode("utf-8"),
            )
            index = build_document_index_from_files(
                self.schema, root, ["FR-001.md", "missing.md"],
            )
            self.assertFalse(index.acquisition_complete)
            found = index.resolve_identifier("FR-001")
            self.assertEqual(found.status, "resolved")
            self.assertFalse(found.acquisition_complete)
            self.assertIs(found.source_failures, index.source_failures)
            missing = index.resolve_identifier("FR-999")
            self.assertEqual(missing.status, "not-observed")
            self.assertFalse(missing.acquisition_complete)
            self.assertIsNone(missing.document)

    def test_external_failure_evidence(self) -> None:
        """DI-15: Workspace may supply failures along with snapshots."""
        failures = [
            DocumentSourceFailure("FR/b.md", "io", "cannot read"),
            DocumentSourceFailure("FR/a.md", "decode", "invalid UTF-8"),
        ]
        index = build_document_index(
            self.schema, [source("FR/c.md", meta("id: FR-001\n"))],
            source_failures=failures,
        )
        failures.clear()
        self.assertFalse(index.acquisition_complete)
        self.assertEqual([f.project_path for f in index.source_failures],
                         ["FR/a.md", "FR/b.md"])
        self.assertNotIn("FR/a.md", index.excluded_paths)
        self.assertNotIn("FR/b.md", index.by_path)
        self.assertEqual(index.resolve_identifier("FR-001").status,
                         "resolved")

    def test_failure_only_scope(self) -> None:
        """DI-15: an entirely unreadable scope is not an empty project."""
        index = build_document_index(
            self.schema, [],
            source_failures=[DocumentSourceFailure("FR/a.md", "io", "lost")],
        )
        self.assertEqual(index.documents, ())
        self.assertFalse(index.acquisition_complete)
        self.assertFalse(
            index.resolve_identifier("FR-001").acquisition_complete,
        )

    def test_duplicate_failure_paths(self) -> None:
        """DI-15: one exact path cannot report two conflicting states."""
        failure = DocumentSourceFailure("FR/a.md", "io", "lost")
        with self.assertRaises(ValueError):
            build_document_index(
                self.schema, [], source_failures=[failure, failure],
            )
        with self.assertRaises(ValueError):
            build_document_index(
                self.schema, [source("FR/a.md", "")],
                source_failures=[failure],
            )

    def test_invalid_failure_evidence(self) -> None:
        """DI-15: external failure evidence obeys the input contract."""
        for failure, error in (
            (DocumentSourceFailure("../a.md", "io", "lost"), ValueError),
            (DocumentSourceFailure("a.md", "unknown", "lost"), ValueError),
            (DocumentSourceFailure("a.md", "io", None), TypeError),
            ("not a failure", TypeError),
        ):
            with self.subTest(failure=failure), self.assertRaises(error):
                build_document_index(
                    self.schema, [], source_failures=[failure],
                )

    def test_resolution_immutable(self) -> None:
        """DI-09, DI-14: resolution does not mutate or replace evidence."""
        index = self.build(("FR/a.md", meta("id: FR-001\n")))
        first = index.resolve_identifier("FR-001")
        self.assertEqual(first, index.resolve_identifier("FR-001"))
        with self.assertRaises(FrozenInstanceError):
            first.identifier = "FR-002"
        with self.assertRaises(FrozenInstanceError):
            first.occurrences = ()
        self.assertEqual(index.find_identifier_occurrences("FR-001"),
                         first.occurrences)
