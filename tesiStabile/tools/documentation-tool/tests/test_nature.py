"""Effective nature and inheritance evidence (NT-01–07)."""
from __future__ import annotations

from dataclasses import FrozenInstanceError
import unittest
from unittest.mock import patch

from ddta_documentation import (
    DocumentNatureSnapshot, DocumentSchemaError, DocumentSchemaSnapshot,
    DocumentSourceFailure, ReferenceScope, build_document_navigation,
    load_schema_document, load_schema_file, resolve_document_natures,
)
from ddta_markdown import parse_text

from test_navigation import DEC, FR, MR, SR
from test_relation_cycles import document, recursive_schema
from test_structure import GUIDE, metadata
from test_structure_project import FRAMING, make_index


class NatureTests(unittest.TestCase):
    """Use the actual guide, not category logic duplicated in fixtures."""

    @classmethod
    def setUpClass(cls) -> None:
        """Acquire the current guide and a recursive-category extension."""
        cls.schema = load_schema_file(GUIDE)
        cls.recursive = recursive_schema(cls.schema)

    def resolve(
        self, *sources: tuple[str, str], scope: ReferenceScope = "complete",
        schema: DocumentSchemaSnapshot | None = None,
        failures: tuple[DocumentSourceFailure, ...] = (),
    ) -> DocumentNatureSnapshot:
        """Acquire each test's explicit scope and resolve nature once."""
        return resolve_document_natures(build_document_navigation(
            make_index(schema or self.schema, *sources, failures=failures),
            scope=scope,
        ))

    def variant(self, old: str, new: str) -> DocumentSchemaSnapshot:
        """Alter an exact normative declaration, then load it normally."""
        source = self.schema.document.source.replace("\r\n", "\n")
        self.assertIn(old, source)
        return load_schema_document(parse_text(source.replace(old, new, 1)))

    def test_local_rules(self) -> None:
        """NT-01/02: fixed and captured nature without a resolved parent."""
        result = self.resolve(document("MR-001"), document("DEC-001-FUN"),
                              document("DEC-002-SEC"), document("SR-001"))
        self.assertEqual(
            {r.record.identifier: r.nature for r in result.resolutions},
            {"MR-001": "common", "DEC-001-FUN": "functional",
             "DEC-002-SEC": "security", "SR-001": "security"},
        )
        for item in result.resolutions:
            self.assertEqual(item.status, "resolved")
            self.assertIsNone(item.reason)
            self.assertIsNone(item.inherited_from)
            self.assertEqual(item.parent_checks, ())

    def test_inherit_functional(self) -> None:
        """NT-03: FR follows its actual functional Decision."""
        result = self.resolve(document("FR-001", "DEC-001-FUN"),
                              document("DEC-001-FUN"))
        self.assertEqual(result.by_path[FR].nature, "functional")
        self.assertEqual(result.by_path[FR].status, "resolved")
        self.assertIsNone(result.by_path[FR].reason)

    def test_inherit_security(self) -> None:
        """NT-03: the same FR category can inherit a security nature."""
        result = self.resolve(document("FR-001", "DEC-001-SEC"),
                              document("DEC-001-SEC"))
        self.assertEqual(result.by_path[FR].nature, "security")

    def test_fixed_child_does_not_inherit(self) -> None:
        """NT-02: SR retains its own rule under a functional parent."""
        result = self.resolve(document("SR-001", "FR-001"),
                              document("FR-001", "DEC-001-FUN"),
                              document("DEC-001-FUN"))
        self.assertEqual(result.by_path[FR].nature, "functional")
        self.assertEqual(result.by_path[SR].nature, "security")
        self.assertEqual(result.trace(SR), (result.by_path[SR],))

    def test_framing(self) -> None:
        """NT-01: no artificial ordinary nature for Project Framing."""
        result = self.resolve(FRAMING)
        item = result.by_path[FRAMING[0]]
        self.assertEqual(item.status, "not-applicable")
        self.assertIsNone(item.nature)
        self.assertIsNone(item.reason)

    def test_framing_with_illegal_identity(self) -> None:
        """NT-01: special file stays separate even with ordinary metadata."""
        result = self.resolve(document("MR-001", path=FRAMING[0]))
        self.assertEqual(result.by_path[FRAMING[0]].status, "not-applicable")

    def test_no_path_inference(self) -> None:
        """NT-02: plausible filenames/directories cannot determine nature."""
        result = self.resolve((DEC, "# Only a title\n"), (FR, ""))
        for item in result.resolutions:
            self.assertEqual(item.status, "unresolved")
            self.assertEqual(item.reason, "identity-unresolved")
            self.assertIsNone(item.nature)

    def test_written_identity_beats_path(self) -> None:
        """NT-02: use the effective written ID, not path or inferred category."""
        result = self.resolve(document("DEC-001-SEC", path=MR))
        self.assertEqual(result.by_path[MR].nature, "security")

    def test_invalid_identity(self) -> None:
        """NT-02: missing/invalid identity cannot yield a category rule."""
        cases = ("title: T\n", "id: 123\n", "id: DEC-XYZ-FUN\n",
                 "id: [f\n")
        for fields in cases:
            with self.subTest(fields=fields):
                result = self.resolve((DEC, metadata(fields)))
                self.assertEqual(result.by_path[DEC].reason,
                                 "identity-unresolved")

    def test_duplicate_metadata(self) -> None:
        """NT-02: no first-fence selection for disputed metadata."""
        path, content = document("DEC-001-FUN")
        result = self.resolve((path, content + "\n" + content))
        self.assertEqual(result.by_path[path].reason, "identity-unresolved")

    def test_duplicate_identity_local(self) -> None:
        """NT-02: per-source nature is not global ID resolution."""
        other = "other/DEC-001-FUN.md"
        result = self.resolve(document("DEC-001-FUN"),
                              document("DEC-001-FUN", path=other))
        self.assertEqual(result.by_path[DEC].nature, "functional")
        self.assertEqual(result.by_path[other].nature, "functional")
        self.assertEqual(result.navigation.index.resolve_identifier(
            "DEC-001-FUN").status, "ambiguous")

    def test_missing_parent_field(self) -> None:
        """NT-03/04: without an observed parent no inherited nature exists."""
        result = self.resolve(document("FR-001"))
        item = result.by_path[FR]
        self.assertEqual(item.reason, "parent-not-observed")
        self.assertEqual(item.parent_checks, ())

    def test_nonstring_parent_field(self) -> None:
        """NT-04: do not convert nonstring metadata into a parent reference."""
        result = self.resolve((FR, metadata("id: FR-001\nparent: 42\n")))
        self.assertEqual(result.by_path[FR].reason, "parent-not-observed")

    def test_missing_parent_target(self) -> None:
        """NT-04: a written DEC suffix is not evidence of its existence."""
        result = self.resolve(document("FR-001", "DEC-001-SEC"))
        item = result.by_path[FR]
        self.assertEqual(item.reason, "parent-unusable")
        self.assertIsNone(item.nature)
        self.assertEqual(item.parent_checks[0].reference.status, "missing")
        self.assertIsNone(item.inherited_from)

    def test_partial_parent_target(self) -> None:
        """NT-04/07: unavailable scope must not be reported as absence."""
        result = self.resolve(document("FR-001", "DEC-001-SEC"),
                              scope="partial")
        item = result.by_path[FR]
        self.assertEqual(item.reason, "parent-unusable")
        self.assertEqual(item.parent_checks[0].reference.status,
                         "not-evaluable")

    def test_partial_observed_parent(self) -> None:
        """NT-03/07: usable observed parent can resolve nature in a subset."""
        result = self.resolve(document("FR-001", "DEC-001-FUN"),
                              document("DEC-001-FUN"), scope="partial")
        self.assertEqual(result.by_path[FR].nature, "functional")
        self.assertEqual(result.navigation.resolution.scope, "partial")

    def test_ambiguous_parent(self) -> None:
        """NT-04: same nature on competing parents does not resolve a link."""
        result = self.resolve(document("FR-001", "DEC-001-FUN"),
                              document("DEC-001-FUN"),
                              document("DEC-001-FUN", path="alt/choice.md"))
        item = result.by_path[FR]
        self.assertEqual(item.reason, "parent-unusable")
        self.assertEqual(item.parent_checks[0].reference.status, "ambiguous")

    def test_non_effective_parent(self) -> None:
        """NT-04: one ID occurrence in disputed metadata is not usable."""
        result = self.resolve(document("FR-001", "DEC-001-FUN"),
                              (DEC, metadata("id: DEC-001-FUN\n")
                               + "\n" + metadata("title: Other\n")))
        self.assertEqual(result.by_path[FR].reason, "parent-unusable")
        self.assertEqual(result.by_path[FR].parent_checks[0].reference.status,
                         "non-effective")

    def test_invalid_parent_id(self) -> None:
        """NT-04: an inapplicable written reference is retained, not followed."""
        result = self.resolve(document("FR-001", "not-an-id"))
        self.assertEqual(result.by_path[FR].reason, "parent-unusable")
        self.assertEqual(result.by_path[FR].parent_checks[0].reference.status,
                         "not-applicable")

    def test_incompatible_parent(self) -> None:
        """NT-04: an existing MR is not an allowed direct FR parent."""
        result = self.resolve(document("FR-001", "MR-001"), document("MR-001"))
        item = result.by_path[FR]
        self.assertEqual(item.reason, "parent-unusable")
        self.assertEqual(item.parent_checks[0].parent_category, "nonconform")
        self.assertIsNone(item.inherited_from)

    def test_self_parent(self) -> None:
        """NT-04: existing non-self constraint blocks a recursive self edge."""
        result = self.resolve(document("XX-0001", "XX-0001"),
                              schema=self.recursive)
        item = result.resolutions[0]
        self.assertEqual(item.reason, "parent-unusable")
        self.assertEqual(item.parent_checks[0].self_reference, "nonconform")

    def test_dependency_not_inheritance(self) -> None:
        """NT-03: dependsOn does not provide a missing inherited nature."""
        result = self.resolve(document("FR-001", dependencies=("DEC-001-FUN",)),
                              document("DEC-001-FUN"))
        self.assertEqual(result.by_path[FR].reason, "parent-not-observed")

    def test_missing_optional_parent(self) -> None:
        """NT-04: optional hierarchy does not supply a default nature."""
        block = next(b for b in self.schema.document.fenced_blocks
                     if b.info == "yaml ddta-document-schema"
                     and "category: FR\n" in b.content)
        schema = self.variant(
            block.content,
            block.content.replace("    required: true", "    required: false"),
        )
        result = self.resolve(document("FR-001"), schema=schema)
        self.assertEqual(result.by_path[FR].reason, "parent-not-observed")

    def test_inheritance_chain_and_trace(self) -> None:
        """NT-03/06: chain follows original parent evidence to the local rule."""
        result = self.resolve(
            document("XX-0001", "XX-0002"), document("XX-0002", "MR-001"),
            document("MR-001"), schema=self.recursive,
        )
        trace = result.trace("XX/XX-0001.md")
        self.assertEqual([x.record.identifier for x in trace],
                         ["XX-0001", "XX-0002", "MR-001"])
        self.assertEqual([x.nature for x in trace], ["common"] * 3)
        self.assertIs(trace[0].inherited_from, trace[1].record)
        self.assertIs(trace[0], result.by_path["XX/XX-0001.md"])

    def test_unresolved_parent_nature(self) -> None:
        """NT-04: a usable parent edge is not a resolved nature."""
        result = self.resolve(document("XX-0001", "XX-0002"),
                              document("XX-0002"), schema=self.recursive)
        first, last = result.trace("XX/XX-0001.md")
        self.assertEqual(first.reason, "parent-nature-unresolved")
        self.assertEqual(last.reason, "parent-not-observed")
        self.assertIs(first.inherited_from, last.record)

    def test_cycle_and_prefix(self) -> None:
        """NT-05: mark actual cycle members, not incoming chain prefixes."""
        result = self.resolve(
            document("XX-0001", "XX-0002"), document("XX-0002", "XX-0003"),
            document("XX-0003", "XX-0002"), document("XX-0004", "XX-0001"),
            document("XX-0005", "MR-001"), document("MR-001"),
            schema=self.recursive,
        )
        reasons = {r.record.identifier: r.reason for r in result.resolutions}
        self.assertEqual(reasons["XX-0001"], "parent-nature-unresolved")
        self.assertEqual(reasons["XX-0002"], "inheritance-cycle")
        self.assertEqual(reasons["XX-0003"], "inheritance-cycle")
        self.assertEqual(reasons["XX-0004"], "parent-nature-unresolved")
        self.assertIsNone(reasons["XX-0005"])
        trace = result.trace("XX/XX-0004.md")
        self.assertEqual([r.record.identifier for r in trace],
                         ["XX-0004", "XX-0001", "XX-0002", "XX-0003"])

    def test_long_chain_iterative(self) -> None:
        """NT-05: depth is not limited by Python recursion."""
        sources = [document("MR-001")]
        sources.extend(document(f"XX-{i:04d}", f"XX-{i + 1:04d}")
                       for i in range(1, 1050))
        sources.append(document("XX-1050", "MR-001"))
        result = self.resolve(*sources, schema=self.recursive)
        self.assertEqual(len(result.trace("XX/XX-0001.md")), 1051)
        self.assertTrue(all(r.nature == "common" for r in result.resolutions))

    def test_source_failure(self) -> None:
        """NT-07: inaccessible sources are retained, never fabricated."""
        failure = DocumentSourceFailure(DEC, "io", "Unavailable")
        result = self.resolve(document("FR-001", "DEC-001-FUN"),
                              failures=(failure,))
        self.assertEqual(result.navigation.index.source_failures, (failure,))
        self.assertNotIn(DEC, result.by_path)
        self.assertEqual(result.by_path[FR].parent_checks[0].reference.status,
                         "not-evaluable")

    def test_unmapped_capture_is_error(self) -> None:
        """NT-02: a broken normative mapping is not an unresolved project ID."""
        source = self.schema.document.source.replace(
            "(?P<nature>FUN|SEC)", "(?P<nature>FUN|SEC|ALT)",
        ).replace("(?:FUN|SEC)$", "(?:FUN|SEC|ALT)$")
        schema = load_schema_document(parse_text(source))
        with self.assertRaises(DocumentSchemaError) as caught:
            self.resolve(document("DEC-001-ALT"), schema=schema)
        self.assertEqual(caught.exception.field, "nature.values")

    def test_changed_mapping_is_authoritative(self) -> None:
        """NT-02/03: local and inherited values change with the guide."""
        schema = self.variant("FUN: functional", "FUN: security")
        result = self.resolve(document("DEC-001-FUN"),
                              document("FR-001", "DEC-001-FUN"),
                              schema=schema)
        self.assertEqual(result.by_path[DEC].nature, "security")
        self.assertEqual(result.by_path[FR].nature, "security")

    def test_new_domain_and_category(self) -> None:
        """NT-02: no category or nature names in runtime dispatch."""
        source = self.recursive.document.source.replace("\r\n", "\n")
        source = source.replace("- security\nperspectives:",
                                "- security\n- assurance\nperspectives:", 1)
        self.assertIn("- assurance\n", source)
        source = source.replace("value: common", "value: assurance", 1)
        schema = load_schema_document(parse_text(source))
        result = self.resolve(document("XX-0001", "MR-001"),
                              document("MR-001"), schema=schema)
        self.assertEqual(result.by_path["XX/XX-0001.md"].nature, "assurance")

    def test_fixed_rule_terminates_inheritance(self) -> None:
        """NT-02/05: relation cycles do not override a local nature rule."""
        source = self.recursive.document.source.replace("\r\n", "\n")
        block = next(b for b in self.recursive.document.fenced_blocks
                     if b.info == "yaml ddta-document-schema"
                     and "category: XX\n" in b.content)
        extra = (block.content.replace("category: XX", "category: XY")
                 .replace("^XX-", "^XY-")
                 .replace("directory: XX", "directory: XY")
                 .replace("mode: inheritParent",
                          "mode: fixed\n  value: functional"))
        source = source.replace(block.content, block.content.replace(
            "    - XX\n", "    - XX\n    - XY\n",
        ), 1)
        schema = load_schema_document(parse_text(
            source + "\n```yaml ddta-document-schema\n" + extra + "```\n",
        ))
        result = self.resolve(document("XX-0001", "XY-0001"),
                              document("XY-0001", "XX-0001"), schema=schema)
        self.assertEqual(result.by_path["XX/XX-0001.md"].nature, "functional")
        self.assertEqual(len(result.trace("XX/XX-0001.md")), 2)

    def test_original_evidence_and_no_second_resolution(self) -> None:
        """NT-06: no resolver, validator, walker or acquisition is repeated."""
        nav = build_document_navigation(make_index(
            self.schema, document("FR-001", "DEC-001-FUN"),
            document("DEC-001-FUN"),
        ), scope="complete")
        with patch("ddta_documentation.navigation.resolve_document_references",
                   side_effect=AssertionError), patch(
            "ddta_documentation.navigation.check_reference_constraints",
            side_effect=AssertionError,
        ), patch("ddta_documentation.navigation.walk_documents",
                 side_effect=AssertionError), patch(
            "ddta_documentation.document.acquire_document",
            side_effect=AssertionError,
        ), patch("ddta_documentation.structure.validate_document_structure",
                 side_effect=AssertionError), patch(
            "ddta_documentation.relation_validation.validate_project_relations",
            side_effect=AssertionError,
        ):
            result = resolve_document_natures(nav)
        self.assertIs(result.navigation, nav)
        self.assertIs(result.by_path[FR].record, nav.index.by_path[FR])
        self.assertIs(result.by_path[FR].parent_checks[0], nav.outgoing[FR][0])
        self.assertIs(result.by_path[FR].inherited_from, nav.index.by_path[DEC])

    def test_deterministic_order(self) -> None:
        """NT-01/06: index order, not file or graph traversal order."""
        sources = (document("FR-001", "DEC-001-FUN"),
                   document("DEC-001-FUN"), document("MR-001"))
        a, b = self.resolve(*sources), self.resolve(*reversed(sources))
        self.assertEqual(a.resolutions, b.resolutions)
        self.assertEqual(tuple(a.by_path), tuple(a.navigation.index.by_path))

    def test_immutable(self) -> None:
        """NT-06: no modification of published observations or mapping."""
        result = self.resolve(document("MR-001"))
        with self.assertRaises(FrozenInstanceError):
            result.by_path[MR].nature = "security"
        with self.assertRaises(TypeError):
            result.by_path[MR] = result.by_path[MR]
        with self.assertRaises(FrozenInstanceError):
            result.resolutions = ()

    def test_empty_scope(self) -> None:
        """NT-01/07: empty acquisition is not a synthesized project."""
        result = self.resolve(scope="partial")
        self.assertEqual(result.resolutions, ())
        self.assertEqual(dict(result.by_path), {})

    def test_unknown_trace(self) -> None:
        """NT-06: trace accepts exact logical paths only."""
        result = self.resolve(document("MR-001"))
        for path in ("MR-001", "mr/mr-001.md", "unknown.md"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                result.trace(path)
