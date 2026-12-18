"""Qualify declarative generation with independent validators."""
from __future__ import annotations

import unittest

from ddta_documentation import (
    DocumentDraft, DocumentIndex, DocumentSchemaSnapshot, build_document_index,
    generate_document, generate_project_document, load_schema_document,
    load_schema_file, suggest_identifiers, validate_project_relations,
    validate_project_structure,
)
from ddta_markdown import parse_text

from test_schema import GUIDE, INFO, fence


class GenerationWorkflowTests(unittest.TestCase):
    """Exercise complete in-memory project revisions without allocating IDs."""

    @classmethod
    def setUpClass(cls) -> None:
        """Use the current normative guide, not a second category catalog."""
        cls.schema = load_schema_file(GUIDE)

    def start(
        self, schema: DocumentSchemaSnapshot | None = None,
    ) -> DocumentIndex:
        """Build a project with an explicitly authored framing draft."""
        schema = self.schema if schema is None else schema
        framing = generate_project_document(
            schema, title="Plate Gate", sections=("Context", "Scope"),
        )
        return build_document_index(
            schema, ((framing.project_path, framing.record.document),),
        )

    def choose(
        self, index: DocumentIndex, category: str, title: str, *,
        parent: str | None = None, variant: str | None = None,
        depends_on: tuple[str, ...] = (),
    ) -> DocumentDraft:
        """Simulate the author's explicit choice of a single proposal."""
        result = suggest_identifiers(
            index, category, scope="complete", variant=variant,
        )
        self.assertEqual(result.status, "suggested")
        self.assertEqual(len(result.proposals), 1)
        proposal = result.proposals[0]
        metadata: dict[str, object] = {
            "id": proposal.identifier, "title": title, "status": "underReview",
        }
        if parent is not None:
            metadata["parent"] = parent
        if depends_on:
            metadata["dependsOn"] = depends_on
        draft = generate_document(index.schema, category, metadata=metadata)
        self.assertEqual(draft.project_path, proposal.project_path)
        self.assertIs(draft.schema, index.schema)
        return draft

    def append(
        self, index: DocumentIndex, *drafts: DocumentDraft,
    ) -> DocumentIndex:
        """Publish a new simulated revision using already acquired Markdown."""
        pairs = [(r.project_path, r.document) for r in index.documents]
        for draft in drafts:
            self.assertIs(draft.schema, index.schema)
            self.assertNotIn(draft.project_path, index.by_path)
            pairs.append((draft.project_path, draft.record.document))
        updated = build_document_index(index.schema, pairs)
        for record in index.documents:
            self.assertIs(updated.by_path[record.project_path].document,
                          record.document)
        for draft in drafts:
            self.assertIs(updated.by_path[draft.project_path].document,
                          draft.record.document)
        return updated

    def hierarchy(self) -> DocumentIndex:
        """Build a real-category hierarchy and two unfinished requirements."""
        index = self.start()
        for category, title, parent, variant, expected in (
            ("MR", "Riconoscimento", None, None, "MR-001"),
            ("DEC", "Confronto OCR", "MR-001", "FUN", "DEC-001-FUN"),
            ("FR", "Confrontare identificativi", "DEC-001-FUN",
             None, "FR-001"),
            ("SR", "Proteggere risultati", "FR-001", None, "SR-001"),
        ):
            draft = self.choose(index, category, title,
                                parent=parent, variant=variant)
            self.assertEqual(draft.identifier, expected)
            self.assertFalse(index.find_identifier_occurrences(expected))
            index = self.append(index, draft)
        return index

    def test_hierarchy_drafts(self) -> None:
        """DG-01/03/07–15: proposals and drafts feed both validators."""
        index = self.hierarchy()
        structure = validate_project_structure(index, scope="complete")
        relations = validate_project_relations(index, scope="complete")
        self.assertEqual(structure.status, "nonconform")
        self.assertTrue(structure.complete)
        self.assertEqual([f.code for f in structure.findings],
                         ["DDTA-DOC-VERIFICATION-MIN"] * 2)
        self.assertEqual(relations.status, "conform")
        self.assertTrue(relations.complete)
        self.assertEqual(len(relations.resolution.references), 3)
        self.assertTrue(all(r.status == "resolved"
                            for r in relations.resolution.references))

    def test_author_completes_verification(self) -> None:
        """DG-11/15: author edits source, not a synthetic validation result."""
        original = self.hierarchy()
        pairs = []
        for record in original.documents:
            document = record.document
            if record.identifier in ("FR-001", "SR-001"):
                condition = (
                    "- V01: Due identificativi uguali producono concordanza.\n"
                    if record.identifier == "FR-001" else
                    "- V01: Un lettore non autorizzato non accede "
                    "ai risultati.\n"
                )
                document = parse_text(document.source + "\n" + condition)
            pairs.append((record.project_path, document))
        updated = build_document_index(original.schema, pairs)
        self.assertEqual(validate_project_structure(
            updated, scope="complete").status, "conform")
        self.assertEqual(validate_project_relations(
            updated, scope="complete").status, "conform")
        self.assertEqual(len(validate_project_structure(
            original, scope="complete").findings), 2)

    def test_proposal_does_not_allocate(self) -> None:
        """DG-03/07/15: only the next observed revision advances an ordinal."""
        index = self.start()
        draft = self.choose(index, "MR", "Nuovo MR")
        alternative = self.choose(index, "MR", "Altra bozza")
        self.assertEqual(draft.identifier, alternative.identifier)
        self.assertEqual(draft.project_path, alternative.project_path)
        self.assertNotEqual(draft.markdown, alternative.markdown)
        self.assertEqual(len(index.documents), 1)
        updated = self.append(index, draft)
        self.assertEqual(self.choose(updated, "MR", "Successivo").identifier,
                         "MR-002")
        self.assertEqual(self.choose(index, "MR", "Invariato").identifier,
                         "MR-001")

    def test_variants_advance_one_progression(self) -> None:
        """DG-03/04/07: the confirmed choice changes the next shared number."""
        root = self.start()
        index = self.append(root, self.choose(root, "MR", "Radice"))
        decision = self.choose(index, "DEC", "Decisione funzionale",
                               parent="MR-001", variant="FUN")
        updated = self.append(index, decision)
        choices = suggest_identifiers(updated, "DEC", scope="complete")
        self.assertEqual(tuple(p.identifier for p in choices.proposals),
                         ("DEC-002-FUN", "DEC-002-SEC"))
        security = self.choose(updated, "DEC", "Decisione di sicurezza",
                               parent="MR-001", variant="SEC")
        updated = self.append(updated, security)
        self.assertEqual(validate_project_structure(
            updated, scope="complete").status, "conform")
        self.assertEqual(validate_project_relations(
            updated, scope="complete").status, "conform")

    def test_stale_alternative_is_not_reserved(self) -> None:
        """DG-04/07/15: stale alternatives can violate global uniqueness."""
        root = self.start()
        index = self.append(root, self.choose(root, "MR", "Radice"))
        first = self.choose(index, "DEC", "Funzionale",
                            parent="MR-001", variant="FUN")
        second = self.choose(index, "DEC", "Sicurezza",
                             parent="MR-001", variant="SEC")
        updated = self.append(index, first, second)
        self.assertEqual([f.code for f in validate_project_structure(
            updated, scope="complete").findings],
            ["DDTA-DOC-SEQUENCE-DUPLICATE"])
        self.assertEqual(validate_project_relations(
            updated, scope="complete").status, "conform")

    def test_incoming_reference_becomes_resolved(self) -> None:
        """DG-02/07: references preserve evidence, without occupying IDs."""
        index = self.start()
        index = self.append(index, self.choose(
            index, "MR", "Radice", depends_on=("DEC-001-SEC",),
        ))
        self.assertEqual([f.code for f in validate_project_relations(
            index, scope="complete").findings], ["DDTA-DOC-REFERENCE-MISSING"])
        proposal = suggest_identifiers(
            index, "DEC", scope="complete", variant="SEC",
        ).proposals[0]
        self.assertEqual(proposal.identifier, "DEC-001-SEC")
        self.assertEqual(len(proposal.incoming_references), 1)
        self.assertIs(proposal.incoming_references[0], index.relations[0])
        updated = self.append(index, self.choose(
            index, "DEC", "Sicurezza", parent="MR-001", variant="SEC",
        ))
        self.assertEqual(validate_project_relations(
            updated, scope="complete").status, "conform")

    def test_incomplete_scope_cannot_authorize_suggestion(self) -> None:
        """DG-05/15: a selected subset cannot assert the next free number."""
        index = self.hierarchy()
        partial = build_document_index(
            index.schema, ((r.project_path, r.document)
                           for r in index.documents
                           if r.identifier == "MR-001"),
        )
        suggestion = suggest_identifiers(partial, "FR", scope="partial")
        self.assertEqual(suggestion.status, "incomplete")
        self.assertEqual(suggestion.proposals, ())
        self.assertFalse(validate_project_structure(
            partial, scope="partial").complete)

    def test_declarative_extension_workflow(self) -> None:
        """DS-15/16, DG-01/08–15: add a category via the guide alone."""
        text = self.schema.document.source.replace("\r\n", "\n")
        contract = next(
            block.content
            for block in self.schema.document.find_fenced_blocks(info=INFO)
            if "category: MR\n" in block.content
        )
        extra = (contract.replace("category: MR", "category: XX")
                 .replace("^MR-", "^XX-")
                 .replace("MR-{number}", "XX-{number}")
                 .replace("directory: MR", "directory: new-documents")
                 .replace("  - Intent\n", "  - Objective\n")
                 .replace("first: 1", "first: 7"))
        schema = load_schema_document(parse_text(text + "\n" + fence(extra)))
        index = self.start(schema)
        draft = self.choose(index, "XX", "Categoria sintetica")
        self.assertEqual(draft.identifier, "XX-007")
        self.assertEqual(draft.project_path, "new-documents/XX-007.md")
        self.assertIn("## Objective\n", draft.markdown)
        self.assertNotIn("## Intent\n", draft.markdown)
        updated = self.append(index, draft)
        self.assertEqual(validate_project_structure(
            updated, scope="complete").status, "conform")
        self.assertEqual(validate_project_relations(
            updated, scope="complete").status, "conform")
        self.assertEqual(self.choose(updated, "XX", "Successivo").identifier,
                         "XX-008")
        self.assertNotIn("XX", self.schema.categories)


if __name__ == "__main__":
    unittest.main()
