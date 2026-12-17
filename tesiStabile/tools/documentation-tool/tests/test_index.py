"""Project-level indexing tests for DI-01, DI-05–12."""
from __future__ import annotations

from dataclasses import FrozenInstanceError
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ddta_documentation import (
    DocumentIndex, DocumentSchemaError, acquire_document, build_document_index,
    build_document_index_from_files, load_schema_document, load_schema_file,
)
from ddta_markdown import MarkdownDocument, parse_text

GUIDE = Path(__file__).resolve().parents[1] / "docs" / "DDTA_DOCUMENTATION.md"


def meta(content: str) -> str:
    """Wrap supplied metadata without normalizing its written values."""
    return f"```yaml ddta-document\n{content}```\n\n"


def source(path: str, text: str) -> tuple[str, MarkdownDocument]:
    """Provide one revision and its logical project path."""
    return path, parse_text(text, source_id=f"buffer:{path}")


class IndexTests(unittest.TestCase):
    """Build project indices from the real and extended normative guides."""

    @classmethod
    def setUpClass(cls) -> None:
        """Load the real normative source once."""
        cls.schema = load_schema_file(GUIDE)

    def build(self, *pairs: tuple[str, str]) -> DocumentIndex:
        """Construct an index from caller-supplied source texts."""
        return build_document_index(
            self.schema, (source(path, text) for path, text in pairs),
        )

    def test_empty(self) -> None:
        """DI-06–07: an empty source set is an observable valid input."""
        index = self.build()
        self.assertIs(index.schema, self.schema)
        self.assertEqual(index.documents, ())
        self.assertEqual(index.by_path, {})
        self.assertEqual(index.by_identifier, {})
        self.assertEqual(index.by_sequence, {})
        self.assertEqual(index.relations, ())
        self.assertEqual(index.source_failures, ())

    def test_candidate_signals(self) -> None:
        """DI-12: each of the four independent signals is sufficient."""
        index = self.build(
            ("elsewhere/PROJECT_FRAMING.md", "# Framing"),
            ("FR/arbitrary.md", "incomplete"),
            ("elsewhere/FR-003.md", ""),
            ("elsewhere/notes.md", meta("id: MR-001\n")),
            ("notes/README.md", "# Notes"),
        )
        self.assertEqual(set(index.by_path), {
            "elsewhere/PROJECT_FRAMING.md", "FR/arbitrary.md",
            "elsewhere/FR-003.md", "elsewhere/notes.md",
        })
        self.assertEqual(index.excluded_paths, ("notes/README.md",))
        self.assertEqual(set(index.by_identifier), {"MR-001"})

    def test_invalid_fence_candidates(self) -> None:
        """DI-05, DI-12: malformed and nested declared fences are evidence."""
        index = self.build(
            ("notes/a.md", meta("id: [broken\n")),
            ("notes/b.md", "```yaml ddta-document\nid: FR-001\n"),
            ("notes/c.md", "> ```yaml ddta-document\n> id: FR-001\n> ```\n"),
            ("notes/d.md", "````markdown\n" + meta("id: FR-001\n") + "````\n"),
        )
        self.assertEqual(set(index.by_path), {
            "notes/a.md", "notes/b.md", "notes/c.md",
        })
        self.assertEqual(index.excluded_paths, ("notes/d.md",))
        self.assertEqual(index.by_identifier, {})

    def test_special_document(self) -> None:
        """DI-05: do not fabricate an ID or reject misplaced framing."""
        index = self.build(
            ("PROJECT_FRAMING.md", "# Project"),
            ("notes/project_framing.md", "# Other"),
        )
        self.assertEqual(len(index.documents), 2)
        self.assertTrue(all(item.project_document_name
                            for item in index.documents))
        self.assertEqual(index.by_identifier, {})

    def test_unrelated_turtle(self) -> None:
        """DI-12: Turtle alone does not classify project documentation."""
        index = self.build(("notes/model.md", "```turtle\na b c .\n```\n"))
        self.assertEqual(index.documents, ())
        self.assertEqual(index.excluded_paths, ("notes/model.md",))

    def test_duplicate_identity(self) -> None:
        """DI-06: two source records do not overwrite one another."""
        index = self.build(
            ("FR/FR-008.md", meta("id: FR-008\n")),
            ("notes/copy.md", meta("id: FR-008\n")),
        )
        matches = index.by_identifier["FR-008"]
        self.assertEqual([o.record.project_path for o in matches],
                         ["FR/FR-008.md", "notes/copy.md"])
        self.assertTrue(all(o.effective for o in matches))
        self.assertEqual(index.by_sequence[("FR", "FR-008")], matches)

    def test_duplicate_metadata_fences(self) -> None:
        """DI-05–06: preserve competing ID declarations without a winner."""
        index = self.build((
            "FR/FR-008.md",
            meta("id: FR-008\nparent: DEC-001-FUN\n")
            + meta("id: FR-009\nparent: DEC-002-SEC\n"),
        ))
        self.assertEqual(set(index.by_identifier), {"FR-008", "FR-009"})
        self.assertIsNone(index.documents[0].identifier)
        for key in ("FR-008", "FR-009"):
            self.assertFalse(index.by_identifier[key][0].effective)
        self.assertEqual([r.block_index for r in index.relations], [0, 1])
        self.assertTrue(all(not r.effective for r in index.relations))

    def test_repeated_id_in_same_file(self) -> None:
        """DI-06: repeated ID evidence is individually addressable."""
        index = self.build((
            "FR/FR-001.md",
            meta("id: FR-001\n") + meta("id: FR-001\n"),
        ))
        occurrences = index.by_identifier["FR-001"]
        self.assertEqual([o.block_index for o in occurrences], [0, 1])
        self.assertIs(occurrences[0].record, occurrences[1].record)
        self.assertIsNot(occurrences[0].block, occurrences[1].block)

    def test_sequence_key_collision(self) -> None:
        """DI-06: DEC progression is common to FUN and SEC."""
        index = self.build(
            ("DEC/DEC-003-FUN.md", meta("id: DEC-003-FUN\n")),
            ("DEC/DEC-003-SEC.md", meta("id: DEC-003-SEC\n")),
            ("MR/MR-003.md", meta("id: MR-003\n")),
        )
        self.assertEqual(len(index.by_identifier), 3)
        collision = index.by_sequence[("DEC", "DEC-003")]
        self.assertEqual([o.identifier for o in collision],
                         ["DEC-003-FUN", "DEC-003-SEC"])
        self.assertEqual(len(index.by_sequence[("MR", "MR-003")]), 1)

    def test_invalid_string_identity(self) -> None:
        """DI-05–06: invalid strings are evidence, not sequence keys."""
        index = self.build(
            ("FR/FR-000.md", meta("id: FR-000\n")),
            ("FR/a.md", meta('id: ""\n')),
            ("FR/b.md", meta("id: 42\n")),
            ("FR/c.md", meta("title: No identity\n")),
        )
        self.assertEqual(set(index.by_identifier), {"FR-000", ""})
        self.assertEqual(index.by_sequence, {})
        self.assertIsNone(index.by_identifier[""][0].document_type)

    def test_filename_does_not_create_identity(self) -> None:
        """DI-05–06: physical naming is not a metadata declaration."""
        index = self.build(("FR/FR-018.md", "# Missing metadata"))
        self.assertEqual(index.by_identifier, {})
        self.assertIsNotNone(index.documents[0].filename_type)

    def test_case_preservation(self) -> None:
        """DI-08: case-distinct logical inputs are not silently merged."""
        index = self.build(
            ("FR/FR-018.md", meta("id: FR-018\n")),
            ("fr/FR-018.md", meta("id: FR-018\n")),
        )
        self.assertEqual(len(index.by_path), 2)
        self.assertEqual(len(index.by_identifier["FR-018"]), 2)

    def test_forward_and_reverse_relations(self) -> None:
        """DI-07: explicit parent and dependencies are indexed both ways."""
        index = self.build(
            ("DEC/DEC-004-FUN.md", meta("id: DEC-004-FUN\n")),
            ("FR/FR-018.md", meta(
                "id: FR-018\nparent: DEC-004-FUN\n"
                "dependsOn: [FR-019, FR-020]\n",
            )),
            ("FR/FR-019.md", meta("id: FR-019\nparent: DEC-004-FUN\n")),
        )
        edges = index.outgoing["FR/FR-018.md"]
        self.assertEqual([(e.kind, e.target_id) for e in edges], [
            ("parent", "DEC-004-FUN"),
            ("dependsOn", "FR-019"),
            ("dependsOn", "FR-020"),
        ])
        self.assertEqual(len(index.incoming["DEC-004-FUN"]), 2)
        self.assertIs(index.incoming["FR-019"][0], edges[1])
        self.assertEqual(index.incoming["FR-020"], (edges[2],))
        self.assertNotIn("FR-020", index.by_identifier)

    def test_reference_duplicates_and_self(self) -> None:
        """DI-07: self and duplicated references are not discarded."""
        index = self.build((
            "FR/FR-001.md", meta(
                "id: FR-001\nparent: FR-001\n"
                "dependsOn: [FR-001, FR-001]\n",
            ),
        ))
        self.assertEqual(len(index.incoming["FR-001"]), 3)
        self.assertEqual([r.item_index for r in index.relations],
                         [None, 0, 1])

    def test_cycles_not_expanded(self) -> None:
        """DI-07: cycles stay finite explicit observations."""
        index = self.build(
            ("FR/FR-001.md", meta(
                "id: FR-001\nparent: FR-002\ndependsOn: [FR-002]\n",
            )),
            ("FR/FR-002.md", meta(
                "id: FR-002\nparent: FR-001\ndependsOn: [FR-001]\n",
            )),
        )
        self.assertEqual(len(index.relations), 4)
        self.assertEqual(len(index.incoming["FR-001"]), 2)
        self.assertEqual(len(index.incoming["FR-002"]), 2)

    def test_no_inferred_transitive_edge(self) -> None:
        """DI-07: no derived parent or dependency is invented."""
        index = self.build(
            ("MR/MR-001.md", meta("id: MR-001\n")),
            ("DEC/DEC-001-FUN.md", meta("id: DEC-001-FUN\nparent: MR-001\n")),
            ("FR/FR-001.md", meta("id: FR-001\nparent: DEC-001-FUN\n")),
        )
        self.assertEqual(len(index.incoming["MR-001"]), 1)
        self.assertEqual(len(index.outgoing["FR/FR-001.md"]), 1)

    def test_reference_wrong_types(self) -> None:
        """DI-05, DI-07: preserve values without coercing them to strings."""
        text = meta("id: FR-001\nparent: 7\ndependsOn: [null, FR-002, 9]\n")
        index = self.build(("FR/FR-001.md", text))
        self.assertEqual(len(index.relations), 1)
        self.assertEqual(index.relations[0].target_id, "FR-002")
        self.assertEqual(index.relations[0].item_index, 1)
        self.assertEqual(index.documents[0].metadata["parent"], 7)
        other = self.build(("FR/FR-001.md", meta(
            "id: FR-001\ndependsOn: FR-002\n",
        )))
        self.assertEqual(other.relations, ())
        self.assertEqual(other.documents[0].metadata["dependsOn"], "FR-002")

    def test_ambiguous_target(self) -> None:
        """DI-07: reverse edges are keyed by ID, never by an arbitrary file."""
        index = self.build(
            ("FR/a.md", meta("id: FR-001\n")),
            ("FR/b.md", meta("id: FR-001\n")),
            ("FR/c.md", meta("id: FR-002\ndependsOn: [FR-001]\n")),
        )
        self.assertEqual(len(index.by_identifier["FR-001"]), 2)
        self.assertEqual(len(index.incoming["FR-001"]), 1)
        self.assertEqual(index.incoming["FR-001"][0].source.project_path,
                         "FR/c.md")

    def test_reference_without_source_id(self) -> None:
        """DI-05, DI-07: malformed/incomplete sources retain written edges."""
        index = self.build(("FR/draft.md", meta(
            "parent: DEC-001-FUN\ndependsOn: ['']\n",
        )))
        self.assertIsNone(index.documents[0].identifier)
        self.assertEqual(set(index.incoming), {"DEC-001-FUN", ""})

    def test_forbidden_parent_evidence(self) -> None:
        """DI-07: acquisition does not enforce category relationship rules."""
        index = self.build(("MR/MR-001.md", meta(
            "id: MR-001\nparent: FR-001\n",
        )))
        self.assertEqual(len(index.relations), 1)
        self.assertEqual(index.relations[0].kind, "parent")

    def test_snapshot_and_location(self) -> None:
        """DI-01, DI-08: occurrence and edge reuse the exact original fence."""
        text = meta("id: FR-001\nparent: DEC-001-FUN\n")
        text = text.replace("\n", "\r\n")
        path, revision = source("FR/FR-001.md", text)
        index = build_document_index(self.schema, [(path, revision)])
        occurrence = index.by_identifier["FR-001"][0]
        relation = index.relations[0]
        self.assertIs(occurrence.record.document, revision)
        self.assertIs(occurrence.block, relation.block)
        self.assertEqual(revision.extract(relation.block.fence.span),
                         text[:-2])
        self.assertEqual(revision.source_id, "buffer:FR/FR-001.md")

    def test_order_deterministic(self) -> None:
        """DI-09: order of input enumeration cannot change the index."""
        pairs = [
            source("FR/z.md", meta("id: FR-001\nparent: DEC-001-FUN\n")),
            source("FR/a.md", meta("id: FR-001\nparent: DEC-001-FUN\n")),
            source("notes/README.md", "# Notes"),
        ]
        first = build_document_index(self.schema, pairs)
        second = build_document_index(self.schema, reversed(pairs))
        self.assertEqual(first, second)
        self.assertEqual(list(first.by_path), ["FR/a.md", "FR/z.md"])
        self.assertEqual([r.source.project_path for r in first.relations],
                         ["FR/a.md", "FR/z.md"])

    def test_immutable_index(self) -> None:
        """DI-09: all published collections are immutable."""
        index = self.build(("FR/FR-001.md", meta(
            "id: FR-001\nparent: DEC-001-FUN\n",
        )))
        for mapping in (index.by_path, index.by_identifier, index.by_sequence,
                        index.outgoing, index.incoming):
            with self.assertRaises(TypeError):
                mapping["new"] = ()
        with self.assertRaises(FrozenInstanceError):
            index.documents = ()
        with self.assertRaises(FrozenInstanceError):
            index.relations[0].target_id = "other"
        with self.assertRaises(FrozenInstanceError):
            index.by_identifier["FR-001"][0].identifier = "other"

    def test_duplicate_input_path(self) -> None:
        """DI-09: duplicate input revisions at one exact path are ambiguous."""
        pair = source("FR/a.md", "# One")
        with self.assertRaisesRegex(ValueError, "Duplicate project source"):
            build_document_index(self.schema, [pair, pair])

    def test_invalid_input_path(self) -> None:
        """DI-08: malformed logical paths cannot enter the index."""
        with self.assertRaises(ValueError):
            self.build(("../FR/a.md", "# Outside"))

    def test_snapshot_input_type(self) -> None:
        """DI-01: no implicit parsing or conversion of raw strings."""
        with self.assertRaises(TypeError):
            build_document_index(self.schema, [("FR/a.md", "raw text")])

    def test_no_files_or_second_parse(self) -> None:
        """DI-01: use snapshots in memory without reading or parsing again."""
        pair = source("FR/FR-001.md", meta("id: FR-001\n"))
        with patch(
            "ddta_documentation.index.parse_file",
            side_effect=AssertionError("unexpected file access"),
        ), patch(
            "ddta_documentation.index.acquire_document",
            wraps=acquire_document,
        ) as observation:
            index = build_document_index(self.schema, [pair])
        self.assertEqual(observation.call_count, 1)
        self.assertIs(index.documents[0].document, pair[1])

    def test_file_scope_and_failures(self) -> None:
        """DI-05, DI-08, DI-12: read only listed files; retain I/O errors."""
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "FR").mkdir()
            (root / "FR/FR-001.md").write_bytes(
                meta("id: FR-001\n").encode("utf-8"),
            )
            (root / "FR/FR-002.md").write_text(
                meta("id: FR-002\n"), encoding="utf-8",
            )
            (root / "unrelated.md").write_text("# notes", encoding="utf-8")
            (root / "bad.md").write_bytes(b"\xff")
            index = build_document_index_from_files(self.schema, root, [
                "bad.md", "FR/FR-001.md", "missing.md", "unrelated.md",
            ])
            self.assertEqual(set(index.by_path), {"FR/FR-001.md"})
            self.assertEqual(index.excluded_paths, ("unrelated.md",))
            self.assertEqual(
                [(f.project_path, f.kind) for f in index.source_failures],
                [("bad.md", "decode"), ("missing.md", "io")],
            )
            self.assertEqual(index.documents[0].document.source_id,
                             str((root / "FR/FR-001.md").resolve()))

    def test_file_scope_duplicate(self) -> None:
        """DI-08–09: validate all paths before first source read."""
        with tempfile.TemporaryDirectory() as temp, patch(
            "ddta_documentation.index.parse_file",
            side_effect=AssertionError("unexpected file access"),
        ):
            with self.assertRaises(ValueError):
                build_document_index_from_files(
                    self.schema, temp, ["FR/a.md", "FR/a.md"],
                )

    def test_file_scope_escape(self) -> None:
        """DI-08: reject a symlink resolving outside the project root."""
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            root.mkdir()
            outside = Path(temp) / "outside.md"
            outside.write_text("# outside", encoding="utf-8")
            try:
                (root / "alias.md").symlink_to(outside)
            except (OSError, NotImplementedError):
                # Windows can disallow creation; simulate only resolution.
                with patch("ddta_documentation.index.Path.resolve",
                           autospec=True,
                           side_effect=lambda path, **kwargs: (
                               root if path == root else outside
                           )), patch("ddta_documentation.index.parse_file",
                                     side_effect=AssertionError):
                    with self.assertRaises(ValueError):
                        build_document_index_from_files(
                            self.schema, root, ["alias.md"],
                        )
            else:
                with patch("ddta_documentation.index.parse_file",
                           side_effect=AssertionError):
                    with self.assertRaises(ValueError):
                        build_document_index_from_files(
                            self.schema, root, ["alias.md"],
                        )

    def test_extension(self) -> None:
        """DI-11–12: new category and renamed framing need no code change."""
        guide = self.schema.document
        original = next(
            block.content for block in guide.find_fenced_blocks(
                info="yaml ddta-document-schema",
            ) if "category: FR\n" in block.content
        )
        new = original.replace("category: FR", "category: XR")
        new = new.replace("pattern: ^FR-", "pattern: ^XR-")
        new = new.replace("directory: FR", "directory: Extended")
        changed = guide.source.replace(
            "filename: PROJECT_FRAMING.md", "filename: PROJECT_CONTEXT.md",
        )
        schema = load_schema_document(parse_text(
            changed + "\n\n```yaml ddta-document-schema\n" + new + "```\n",
        ))
        index = build_document_index(schema, [
            source("Extended/draft.md", "# draft"),
            source("PROJECT_CONTEXT.md", "# framing"),
            source("other/XR-001.md", meta("id: XR-001\n")),
            source("PROJECT_FRAMING.md", "# old name"),
        ])
        self.assertEqual(set(index.by_path), {
            "Extended/draft.md", "PROJECT_CONTEXT.md", "other/XR-001.md",
        })
        self.assertEqual(index.excluded_paths, ("PROJECT_FRAMING.md",))
        self.assertEqual(len(index.by_sequence[("XR", "XR-001")]), 1)

    def test_normative_ambiguity_in_competing_fences(self) -> None:
        """DI-06: inspect every ID, propagating normative ambiguity."""
        guide = self.schema.document
        original = next(
            block.content for block in guide.find_fenced_blocks(
                info="yaml ddta-document-schema",
            ) if "category: FR\n" in block.content
        )
        new = original.replace("category: FR", "category: XR")
        new = new.replace("pattern: ^FR-", "pattern: ^(?:FR|XR)-")
        new = new.replace("directory: FR", "directory: XR")
        schema = load_schema_document(parse_text(
            guide.source + "\n\n```yaml ddta-document-schema\n"
            + new + "```\n",
        ))
        with self.assertRaises(DocumentSchemaError):
            build_document_index(schema, [source(
                "FR/draft.md", meta("id: FR-001\n") + meta("id: MR-001\n"),
            )])

    def test_bad_sequence_key(self) -> None:
        """DI-06: no fallback on a concrete sequence extraction failure."""
        guide = self.schema.document
        original = next(
            block.content for block in guide.find_fenced_blocks(
                info="yaml ddta-document-schema",
            ) if "category: FR\n" in block.content
        )
        changed = original.replace(
            "filename: '{id}.md'\n",
            "filename: '{id}.md'\n  sequenceKeyPattern: ^(WRONG)$\n",
        )
        schema = load_schema_document(parse_text(
            guide.source.replace("\r\n", "\n").replace(original, changed),
        ))
        with self.assertRaises(DocumentSchemaError):
            build_document_index(schema, [
                source("FR/FR-001.md", meta("id: FR-001\n")),
            ])
