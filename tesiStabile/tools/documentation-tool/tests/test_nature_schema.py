"""Declared nature strategies and perspectives in language v3 (DS-11–14)."""
from __future__ import annotations

from dataclasses import FrozenInstanceError
import unittest

from ddta_documentation import (
    DocumentSchemaError, DocumentSchemaSnapshot, load_schema_document,
    load_schema_file,
)
from ddta_markdown import parse_text

from test_schema import GUIDE, INFO, fence


class NatureSchemaTests(unittest.TestCase):
    """Use the real guide and deliberate variants of its declarations."""

    @classmethod
    def setUpClass(cls) -> None:
        """Acquire the normative revision, not a second schema fixture."""
        cls.schema = load_schema_file(GUIDE)
        cls.source = cls.schema.document.source.replace("\r\n", "\n")
        cls.blocks = cls.schema.document.find_fenced_blocks(info=INFO)
        cls.common = next(b.content for b in cls.blocks
                          if "record: common\n" in b.content)
        cls.mr = next(b.content for b in cls.blocks
                      if "category: MR\n" in b.content)
        cls.fr = next(b.content for b in cls.blocks
                      if "category: FR\n" in b.content)

    def load(self, source: str) -> DocumentSchemaSnapshot:
        """Load a hypothetical language-v3 guide in memory."""
        return load_schema_document(
            parse_text(source, source_id="nature:test"),
        )

    def replace_one(self, old: str, new: str) -> str:
        """Replace an exact expected declaration in the canonical guide."""
        self.assertIn(old, self.source)
        return self.source.replace(old, new, 1)

    def reject(self, old: str, new: str, field: str) -> None:
        """Assert the precise normative failure, not a project diagnostic."""
        with self.assertRaises(DocumentSchemaError) as caught:
            self.load(self.replace_one(old, new))
        self.assertEqual(caught.exception.field, field)
        self.assertEqual(caught.exception.origin.source_id, "nature:test")

    def test_domain_and_rules(self) -> None:
        """DS-11: the actual guide declares three nature strategies."""
        self.assertEqual(self.schema.version, 3)
        self.assertEqual(
            self.schema.common.natures, ("common", "functional", "security"),
        )
        self.assertEqual(self.schema.categories["MR"].nature.mode, "fixed")
        self.assertEqual(
            self.schema.categories["DEC"].nature.mode, "identityGroup",
        )
        self.assertEqual(
            self.schema.categories["FR"].nature.mode, "inheritParent",
        )
        self.assertEqual(self.schema.categories["SR"].nature.mode, "fixed")

    def test_local_nature(self) -> None:
        """DS-13: fixed/captured natures, inheritance explicitly deferred."""
        cases = {
            "MR-001": "common",
            "DEC-041-FUN": "functional",
            "DEC-041-SEC": "security",
            "FR-001": None,
            "SR-001": "security",
        }
        for identifier, expected in cases.items():
            with self.subTest(identifier=identifier):
                contract = self.schema.category_for_id(identifier)
                self.assertIsNotNone(contract)
                self.assertEqual(contract.local_nature(identifier), expected)

    def test_local_nature_invalid_id(self) -> None:
        """DS-13: no local nature guessed for a nonmatching identifier."""
        contract = self.schema.categories["DEC"]
        with self.assertRaises(ValueError):
            contract.local_nature("DEC-003")

    def test_perspectives(self) -> None:
        """DS-12: current primary domains and context policies are declared."""
        profiles = self.schema.common.perspectives
        self.assertEqual(
            set(profiles), {"functional", "security", "integrated"},
        )
        self.assertEqual(profiles["functional"].primary_natures,
                         ("common", "functional"))
        self.assertFalse(profiles["functional"].ancestor_context)
        self.assertFalse(profiles["functional"].include_unresolved)
        self.assertEqual(profiles["security"].primary_natures, ("security",))
        self.assertTrue(profiles["security"].ancestor_context)
        self.assertFalse(profiles["security"].include_unresolved)
        self.assertIsNone(profiles["integrated"].primary_natures)
        self.assertTrue(profiles["integrated"].include_unresolved)
        self.assertFalse(profiles["integrated"].ancestor_context)

    def test_framing_has_no_ordinary_nature(self) -> None:
        """DS-11: the distinct project document has no nature declaration."""
        self.assertFalse(hasattr(self.schema.project_document, "nature"))

    def test_order_independent_nature_contracts(self) -> None:
        """DS-11/12: common can follow categories without changing rules."""
        reversed_source = "\n".join(fence(b.content)
                                    for b in reversed(self.blocks))
        schema = self.load(reversed_source)
        for name, item in schema.categories.items():
            self.assertEqual(item.nature, self.schema.categories[name].nature)
        self.assertEqual(schema.common.natures, self.schema.common.natures)
        for name, policy in schema.common.perspectives.items():
            original = self.schema.common.perspectives[name]
            self.assertEqual(policy.primary_natures, original.primary_natures)
            self.assertEqual(
                policy.ancestor_context, original.ancestor_context,
            )
            self.assertEqual(policy.include_unresolved,
                             original.include_unresolved)

    def test_immutable_new_models(self) -> None:
        """DS-07/11/12: no mutable domain, profiles or mapping values."""
        common = self.schema.common
        with self.assertRaises(TypeError):
            common.perspectives["new"] = common.perspectives["security"]
        with self.assertRaises(FrozenInstanceError):
            common.natures = ()
        with self.assertRaises(FrozenInstanceError):
            common.perspectives["security"].ancestor_context = False
        with self.assertRaises(TypeError):
            self.schema.categories["DEC"].nature.values["FUN"] = "security"
        with self.assertRaises(FrozenInstanceError):
            self.schema.categories["MR"].nature.value = "security"

    def test_origins(self) -> None:
        """DS-06/11/12: provenance points to exact normative blocks."""
        contract = self.schema.categories["DEC"]
        self.assertIn("mode: identityGroup",
                      self.schema.document.extract(contract.origin.span))
        policy = self.schema.common.perspectives["security"]
        self.assertIs(policy.origin, self.schema.common.origin)
        self.assertIn("ancestorContext: true",
                      self.schema.document.extract(policy.origin.span))

    def test_old_version_without_new_fields(self) -> None:
        """DS-09: old common record fails explicitly on language version."""
        old = (
            "record: common\nversion: 1\nmetadata:\n"
            + self.common.split("metadata:\n", 1)[1]
        )
        self.reject(self.common, old, "version")

    def test_future_version(self) -> None:
        """DS-09: unknown future language does not fall back."""
        self.reject("version: 3", "version: 4", "version")

    def test_missing_domain(self) -> None:
        """DS-11: missing nature domain is not a default to current names."""
        self.reject("natures:\n- common\n- functional\n- security\n",
                    "", "common")

    def test_empty_domain(self) -> None:
        """DS-11: nature domain must be nonempty."""
        self.reject("natures:\n- common\n- functional\n- security",
                    "natures: []", "natures")

    def test_duplicate_nature(self) -> None:
        """DS-11: duplicate names in the domain are invalid."""
        self.reject("natures:\n- common", "natures:\n- common\n- common",
                    "natures")

    def test_nonstring_nature(self) -> None:
        """DS-11: domain names are strings, without YAML coercion."""
        self.reject("natures:\n- common", "natures:\n- true", "natures")

    def test_missing_nature_rule(self) -> None:
        """DS-11: a category must state its own supported strategy."""
        self.reject("nature:\n  mode: fixed\n  value: common\n", "",
                    "documentType")

    def test_unknown_mode(self) -> None:
        """DS-11: reject unsupported strategy instead of guessing."""
        self.reject("  mode: fixed", "  mode: guess", "nature.mode")

    def test_fixed_value_must_be_declared(self) -> None:
        """DS-11: fixed nature belongs to the common domain."""
        self.reject("  value: common", "  value: unknown", "nature.value")

    def test_fixed_requires_value(self) -> None:
        """DS-11: fixed declaration cannot omit its value."""
        self.reject(
            "  mode: fixed\n  value: common", "  mode: fixed", "nature",
        )

    def test_fixed_cannot_mix_strategies(self) -> None:
        """DS-11: reject irrelevant keys from another mode."""
        self.reject("  value: common",
                    "  value: common\n  group: nature", "nature")

    def test_missing_named_group(self) -> None:
        """DS-11: group must exist in the existing identity pattern."""
        self.reject("  group: nature", "  group: invented", "nature.group")

    def test_nonstring_group(self) -> None:
        """DS-11: numeric capture indices are not named group declarations."""
        self.reject("  group: nature", "  group: 1", "nature.group")

    def test_empty_mapping(self) -> None:
        """DS-11: group mapping must state at least one captured value."""
        self.reject("  values:\n    FUN: functional\n    SEC: security",
                    "  values: {}", "nature.values")

    def test_mapped_nature_must_exist(self) -> None:
        """DS-11: mapped names belong to the common domain."""
        self.reject("    FUN: functional", "    FUN: unknown",
                    "nature.values.FUN")

    def test_invalid_capture_mapping_value(self) -> None:
        """DS-11: mapping values are not automatically stringified."""
        self.reject("    FUN: functional", "    FUN: true",
                    "nature.values.FUN")

    def test_unmapped_actual_capture(self) -> None:
        """DS-13: a valid identity with unmapped capture is normative error."""
        schema = self.load(self.replace_one("(?P<nature>FUN|SEC)",
                                             "(?P<nature>FUN|SEC|ALT)"))
        contract = schema.category_for_id("DEC-003-ALT")
        with self.assertRaises(DocumentSchemaError) as caught:
            contract.local_nature("DEC-003-ALT")
        self.assertEqual(caught.exception.field, "nature.values")
        self.assertIs(caught.exception.origin, contract.origin)

    def test_optional_capture_not_present(self) -> None:
        """DS-13: an absent named group value is not a default nature."""
        schema = self.load(self.replace_one("(?P<nature>FUN|SEC)",
                                             "(?P<nature>FUN|SEC)?"))
        contract = schema.category_for_id("DEC-003-")
        with self.assertRaises(DocumentSchemaError):
            contract.local_nature("DEC-003-")

    def test_named_group_not_hardcoded(self) -> None:
        """DS-13: renaming the declared group needs no Python changes."""
        text = self.source.replace("?P<nature>", "?P<kind>")
        text = text.replace("  group: nature", "  group: kind")
        contract = self.load(text).categories["DEC"]
        self.assertEqual(contract.local_nature("DEC-003-FUN"), "functional")

    def test_mapping_is_authoritative(self) -> None:
        """DS-13: no interpretation of the suffix beyond its mapped value."""
        text = self.replace_one("    FUN: functional", "    FUN: security")
        contract = self.load(text).categories["DEC"]
        self.assertEqual(contract.local_nature("DEC-003-FUN"), "security")

    def test_inheritance_forbidden_parent(self) -> None:
        """DS-11: inheritance requires an admissible parent field."""
        self.reject("nature:\n  mode: fixed\n  value: common",
                    "nature:\n  mode: inheritParent", "nature.mode")

    def test_inheritance_no_local_value(self) -> None:
        """DS-11: inheritance cannot supply a competing fixed fallback."""
        self.reject("  mode: inheritParent",
                    "  mode: inheritParent\n  value: common", "nature")

    def test_optional_parent_possible_local_source(self) -> None:
        """DS-11: optional parent may supply a nature; not guaranteed."""
        old = self.fr
        new = old.replace("    required: true", "    required: false")
        schema = self.load(self.replace_one(old, new))
        self.assertFalse(schema.categories["FR"].parent.required)
        self.assertIsNone(schema.categories["FR"].local_nature("FR-001"))

    def test_impossible_inheritance_chain(self) -> None:
        """DS-11: reject even an optional parent cycle with no local source."""
        old = self.fr
        new = old.replace("    required: true", "    required: false")
        new = new.replace("    - DEC\n", "    - FR\n")
        self.reject(old, new, "nature.mode")

    def test_recursive_inheritance_possible(self) -> None:
        """DS-11: a recursive category with a local alternative is allowed."""
        new = self.fr.replace("category: FR", "category: XX")
        new = new.replace("^FR-", "^XX-").replace(
            "directory: FR", "directory: XX",
        )
        new = new.replace("    - DEC\n", "    - XX\n    - MR\n")
        schema = self.load(self.source + fence(new))
        self.assertEqual(schema.categories["XX"].nature.mode, "inheritParent")

    def test_empty_profiles(self) -> None:
        """DS-12: a guide must declare at least one perspective."""
        prefix = self.common.split("perspectives:\n", 1)[1].split(
            "metadata:\n", 1,
        )[0]
        self.reject("perspectives:\n" + prefix, "perspectives: {}\n",
                    "perspectives")

    def test_unknown_profile_nature(self) -> None:
        """DS-12: perspective uses the declared domain only."""
        self.reject("    - functional\n    ancestorContext:",
                    "    - unknown\n    ancestorContext:",
                    "perspectives.functional.primaryNatures")

    def test_duplicate_profile_nature(self) -> None:
        """DS-12: no duplicate names in a perspective's primary list."""
        self.reject("    - functional\n    ancestorContext:",
                    "    - common\n    ancestorContext:",
                    "perspectives.functional.primaryNatures")

    def test_nonall_scalar_primary(self) -> None:
        """DS-12: only all is a supported scalar primary selector."""
        self.reject("primaryNatures: all", "primaryNatures: security",
                    "perspectives.integrated.primaryNatures")

    def test_empty_primary_natures(self) -> None:
        """DS-12: explicit primary lists must be nonempty."""
        self.reject("primaryNatures:\n    - common\n    - functional",
                    "primaryNatures: []",
                    "perspectives.functional.primaryNatures")

    def test_profile_boolean_type(self) -> None:
        """DS-12: ancestor context cannot use truthiness of a string."""
        self.reject("ancestorContext: true", 'ancestorContext: "true"',
                    "perspectives.security.ancestorContext")

    def test_unresolved_boolean_type(self) -> None:
        """DS-12: inclusion of unresolved candidates is strictly boolean."""
        self.reject("includeUnresolved: true", "includeUnresolved: 1",
                    "perspectives.integrated.includeUnresolved")

    def test_unknown_profile_key(self) -> None:
        """DS-12: unsupported implicit expansion options are rejected."""
        self.reject("ancestorContext: false",
                    "ancestorContext: false\n    siblings: true",
                    "perspectives.functional")

    def test_missing_profile_key(self) -> None:
        """DS-12: no silent default for unresolved or context policy."""
        self.reject("    includeUnresolved: false\n", "",
                    "perspectives.functional")

    def test_extension_domain_category_and_profile(self) -> None:
        """DS-14: new nature, category and profile without source changes."""
        text = self.replace_one(
            "natures:\n- common\n- functional\n- security",
            "natures:\n- common\n- functional\n- security\n- assurance",
        )
        text = text.replace(
            "perspectives:\n",
            "perspectives:\n  assurance:\n"
            "    primaryNatures: [assurance]\n"
            "    ancestorContext: true\n"
            "    includeUnresolved: false\n", 1,
        )
        extra = self.mr.replace("category: MR", "category: XX")
        extra = extra.replace("^MR-", "^XX-").replace(
            "directory: MR", "directory: XX",
        )
        extra = extra.replace("value: common", "value: assurance")
        schema = self.load(text + fence(extra))
        self.assertEqual(schema.categories["XX"].local_nature("XX-001"),
                         "assurance")
        profiles = schema.common.perspectives
        self.assertEqual(profiles["assurance"].primary_natures, ("assurance",))
        self.assertIsNone(profiles["integrated"].primary_natures)


    def test_project_metadata_contract_unchanged(self) -> None:
        """DS-11: nature and perspective belong to the guide."""
        self.assertEqual(
            set(self.schema.common.metadata),
            {"id", "title", "status", "parent", "dependsOn"},
        )
        for contract in self.schema.categories.values():
            self.assertNotIn("nature", contract.metadata)
            self.assertNotIn("perspective", contract.metadata)
