"""Contract-driven authoring requests through the actual LSP coordinator."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ddta_documentation import generate_document, suggest_identifiers
from ddta_markdown import parse_text
from ddta_workspace.lsp_server import Server
from test_documentation_workspace import FRAMEWORK, MR
from test_documentation_diagnostics import document


class DocumentationAuthoringTests(unittest.TestCase):
    """Use real guide, generator, Workspace revisions and request dispatcher."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        for directory in ("MR", "DEC", "FR", "model"):
            (self.root / directory).mkdir()
        self.mr = self.root / MR
        self.mr.write_text(document("MR-001"), encoding="utf-8")
        self.dec = self.root / "DEC/DEC-001-FUN.md"
        self.dec.write_text(document("DEC-001-FUN", "MR-001"), encoding="utf-8")
        self.config = {
            "project": "demo", "frameworkRoot": str(FRAMEWORK),
            "model": ["**/*.md"], "knowledge": [],
            "documentation": {"scope": "complete"},
        }
        (self.root / "analysis-profile.yaml").write_text("engines: []\n", encoding="utf-8")
        # Normative copy is outside model glob (different extension).
        self.guide = self.root / "guide.txt"
        self.guide.write_bytes((FRAMEWORK / "tools/documentation-tool/docs"
                                / "DDTA_DOCUMENTATION.md").read_bytes())
        self.server = self.open_server()

    def open_server(self) -> Server:
        """Create a real server using the current fixture configuration."""
        (self.root / "ddta-project.yaml").write_text(
            json.dumps(self.config), encoding="utf-8",
        )
        server = Server(self.root, self.root.parent / "ddta-authoring-output")
        self.addCleanup(server.pool.shutdown)
        server.documentation.guide = self.guide
        return server

    def request(self, name, params=None):
        """Pass requests through the production dispatcher and JSON boundary."""
        return json.loads(json.dumps(self.server.handle(
            "ddta/documentation" + name, params or {}, 1,
        )))

    def context(self):
        return self.request("AuthoringContext")

    def choices(self, category, identifier=None, token=None):
        params = {"token": token or self.context()["token"], "category": category}
        if identifier is not None:
            params["identifier"] = identifier
        return self.request("AuthoringChoices", params)

    def draft(self, category="MR", identifier="MR-002", token=None, **extra):
        params = {
            "token": token or self.context()["token"], "kind": "ordinary",
            "category": category, "metadata": {
                "id": identifier, "title": "Riconoscimento 😀", "status": "underReview",
            },
        }
        params.update(extra)
        return self.request("Draft", params)

    def test_contract_catalogue(self) -> None:
        """VS-DOCS-11: effective fields and section choices are authoritative."""
        context = self.context()
        capture = self.server.documentation.capture(self.server.index.snapshot())
        self.assertEqual(context["scope"], "complete")
        self.assertEqual(context["schemaVersion"], capture.index.schema.version)
        for card in context["categories"]:
            contract = capture.index.schema.categories[card["category"]]
            self.assertEqual(card["requiredSections"], list(contract.sections.required))
            self.assertEqual(card["optionalSections"], list(contract.sections.optional))
            self.assertEqual([f["name"] for f in card["fields"]], list(contract.metadata))
            self.assertEqual(card["parentCategories"], list(contract.parent.categories))
        self.assertEqual(context["projectDocument"]["filename"], "PROJECT_FRAMING.md")
        self.assertFalse(context["projectDocument"]["observed"])

    def test_native_proposals_and_alternatives(self) -> None:
        """VS-DOCS-12: identifiers and variants equal native suggestion results."""
        capture = self.server.documentation.capture(self.server.index.snapshot())
        for category in capture.index.schema.categories:
            actual = self.choices(category)
            expected = suggest_identifiers(capture.index, category, scope="complete")
            self.assertEqual(actual["identifierStatus"], expected.status)
            self.assertEqual([p["identifier"] for p in actual["proposals"]],
                             [p.identifier for p in expected.proposals])
        self.assertEqual([p["identifier"] for p in self.choices("DEC")["proposals"]],
                         ["DEC-002-FUN", "DEC-002-SEC"])

    def test_reference_filter(self) -> None:
        """VS-DOCS-12: observed compatible parent and self-excluding dependencies."""
        candidates = self.choices("DEC", "DEC-001-FUN")["referenceCandidates"]
        self.assertEqual([c["identifier"] for c in candidates["parent"]], ["MR-001"])
        self.assertEqual([c["identifier"] for c in candidates["dependsOn"]], ["MR-001"])
        self.assertNotIn("parent", self.choices("MR")["referenceCandidates"])

    def test_reference_ambiguity_and_framing(self) -> None:
        """VS-DOCS-12: ambiguity and special files do not become suggestions."""
        (self.root / "model/duplicate.md").write_text(
            document("MR-001"), encoding="utf-8",
        )
        (self.root / "PROJECT_FRAMING.md").write_text(
            document("MR-003"), encoding="utf-8",
        )
        self.server.index.refresh()
        self.assertEqual(self.choices("DEC")["referenceCandidates"]["parent"], [])

    def test_unsaved_revision_and_incoming(self) -> None:
        """VS-DOCS-12/14: unsaved identities and dangling references matter."""
        self.server.index.update_buffer(self.dec, document("DEC-001-FUN", "MR-002"), 1)
        proposal = self.choices("MR")["proposals"][0]
        self.assertEqual(proposal["incomingReferences"], [
            {"projectPath": "DEC/DEC-001-FUN.md", "kind": "parent"}
        ])
        self.server.index.update_buffer(self.mr, document("MR-009"), 1)
        self.assertEqual(self.choices("MR")["proposals"][0]["identifier"], "MR-010")
        self.assertIn("MR-001", self.mr.read_text(encoding="utf-8"))

    def test_partial_scope(self) -> None:
        """VS-DOCS-12: partial scope never implies an available next ordinal."""
        self.config["documentation"]["scope"] = "partial"
        self.server = self.open_server()
        result = self.choices("MR")
        self.assertEqual(result["identifierStatus"], "incomplete")
        self.assertEqual(result["proposals"], [])
        self.assertEqual(self.draft()["scope"], "partial")

    def test_native_draft_equivalent_and_read_only(self) -> None:
        """VS-DOCS-13: text from the native generator; no file creation."""
        capture = self.server.documentation.capture(self.server.index.snapshot())
        fields = {"id": "MR-002", "title": "Riconoscimento 😀", "status": "underReview"}
        expected = generate_document(capture.index.schema, "MR", metadata=fields,
                                     optional_sections=["Stakeholders"], include_turtle=True)
        before = {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        actual = self.draft(metadata=fields, optionalSections=["Stakeholders"], includeTurtle=True)
        self.assertEqual(actual["markdown"], expected.markdown)
        self.assertEqual(actual["projectPath"], expected.project_path)
        self.assertFalse(actual["physicalAvailabilityChecked"])
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob("*") if p.is_file()})

    def test_invalid_draft(self) -> None:
        """VS-DOCS-13: native generation rejects incompatible input."""
        for extra in ({"optionalSections": ["Unknown"]},
                      {"metadata": {"id": "MR-002", "title": "T", "status": "bad"}},
                      {"additionalSections": ["Unknown"]}):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                self.draft(**extra)

    def test_project_draft(self) -> None:
        """VS-DOCS-13: framing uses its own contract and no ordinary metadata."""
        result = self.request("Draft", {"token": self.context()["token"],
                                       "kind": "project", "title": "Project",
                                       "sections": ["Contesto"]})
        self.assertEqual(result["projectPath"], "PROJECT_FRAMING.md")
        self.assertEqual(result["markdown"], "# Project\n\n## Contesto\n")
        self.assertIsNone(result["identifier"])
        self.assertFalse((self.root / result["projectPath"]).exists())

    def test_duplicate_identity_and_sequence(self) -> None:
        """VS-DOCS-14: no proposal to create a competing observed identity."""
        with self.assertRaisesRegex(ValueError, "already observed"):
            self.draft(identifier="MR-001")
        with self.assertRaisesRegex(ValueError, "already observed"):
            self.draft(category="DEC", metadata={
                "id": "DEC-001-SEC", "title": "T", "status": "approved",
                "parent": "MR-001",
            })

    def test_path_collision(self) -> None:
        """VS-DOCS-14: even malformed observed source paths are occupied."""
        existing = self.root / "MR/MR-002.md"
        existing.write_text("# Unidentified\n", encoding="utf-8")
        self.server.index.refresh()
        with self.assertRaisesRegex(ValueError, "already observed"):
            self.draft()
        # A filename can occupy an alternative of a DEC sequence even
        # without an effective identity declaration.
        (self.root / "DEC/DEC-008-FUN.md").write_text(
            "# Unknown\n", encoding="utf-8",
        )
        self.server.index.refresh()
        with self.assertRaisesRegex(ValueError, "already observed"):
            self.draft(category="DEC", metadata={
                "id": "DEC-008-SEC", "title": "T", "status": "approved",
                "parent": "MR-001",
            })

    def test_stale_buffer_token(self) -> None:
        """VS-DOCS-14: changing a buffer invalidates previous wizard choices."""
        token = self.context()["token"]
        self.server.index.update_buffer(self.mr, document("MR-020"), 1)
        with self.assertRaisesRegex(ValueError, "context changed"):
            self.draft(token=token)
        with self.assertRaisesRegex(ValueError, "context changed"):
            self.choices("MR", token=token)
        self.assertNotEqual(token, self.context()["token"])

    def test_guide_revision_not_language_version(self) -> None:
        """VS-DOCS-14: guide edits invalidate even without Workspace changes."""
        before = self.context()
        text = self.guide.read_text(encoding="utf-8")
        self.guide.write_text(text.replace("  - Stakeholders", "  - Audience"),
                              encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "context changed"):
            self.draft(token=before["token"])
        after = self.context()
        self.assertEqual(before["revision"], after["revision"])
        self.assertEqual(before["schemaVersion"], after["schemaVersion"])
        self.assertNotEqual(before["token"], after["token"])

    def test_synthetic_category(self) -> None:
        """VS-DOCS-11/13: guide extension needs no new adapter branch."""
        text = self.guide.read_text(encoding="utf-8")
        card = next(block.content for block in parse_text(text).fenced_blocks
                    if block.info == "yaml ddta-document-schema"
                    and "category: MR" in block.content)
        new = card.replace("category: MR", "category: XX").replace("^MR-", "^XX-")
        new = new.replace("directory: MR", "directory: XX").replace("MR-{number}", "XX-{number}")
        new = new.replace("  - Intent", "  - Purpose")
        self.guide.write_text(text + "\n\n```yaml ddta-document-schema\n"
                              + new + "```\n", encoding="utf-8")
        self.assertIn("XX", [c["category"] for c in self.context()["categories"]])
        self.assertEqual(self.choices("XX")["proposals"][0]["identifier"], "XX-001")
        self.assertIn("## Purpose", self.draft("XX", "XX-001")["markdown"])

    def test_disabled_and_invalid_guide(self) -> None:
        """VS-DOCS-15: no implicit activation and no old results on guide failure."""
        token = self.context()["token"]
        self.guide.write_text("# Invalid\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            self.choices("MR", token=token)
        del self.config["documentation"]
        self.server = self.open_server()
        with patch.object(self.server.documentation, "_schema_for_capture",
                          side_effect=AssertionError):
            with self.assertRaisesRegex(ValueError, "not enabled"):
                self.context()

    def test_no_source_reacquisition(self) -> None:
        """VS-DOCS-11: choices reuse the current captured index."""
        context = self.context()
        count = self.server.index.parse_count
        with patch("ddta_documentation.build_document_index", side_effect=AssertionError):
            self.choices("MR", token=context["token"])
        self.assertEqual(self.server.index.parse_count, count)

    def test_unknown_param_rejected(self) -> None:
        """VS-DOCS-13: reject unsupported editing/write request parameters."""
        with self.assertRaises(ValueError):
            self.draft(write=True)
        with self.assertRaises(ValueError):
            self.request("AuthoringContext", {"write": True})
