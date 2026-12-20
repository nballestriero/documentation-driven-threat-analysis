"""VIS-RULE01–05: isolated tests for catalog acquisition and checking."""
from __future__ import annotations

from collections import Counter
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

import yaml

from ddta_viz.contracts import validate
from ddta_viz.graphic_catalog import GuideSource, choose_style, compile_catalog

BASE = "urn:fixture:base:"
EXT = "urn:fixture:ext:"
PREFIXES = {"base": BASE, "alias": BASE, "ext": EXT}


def fixture_registry() -> Mock:
    """Supply lookup values to isolate checker tests from RDF acquisition.

    The integration audit uses the real DDTA Registry and generated OWL;
    these unit tests do not claim to verify vocabulary extraction.
    """
    declarations = {
        BASE + "Node": SimpleNamespace(module="base", categories=("class",)),
        BASE + "next": SimpleNamespace(module="base", categories=("object-property",)),
        EXT + "Node": SimpleNamespace(module="ext", categories=("class",)),
    }
    registry = Mock()
    registry.documents = {"base": "base.ttl", "ext": "ext.ttl"}
    registry.lookup.side_effect = lambda iri, **kwargs: (
        (declarations[iri],) if iri in declarations else ()
    )
    return registry


def style(module: str, target: str, color: str = "blue") -> dict:
    """Minimal class-style declaration."""
    return {"record": "class-style", "module": module, "target": target,
            "style": {"fill": color}}


def projection(module: str, target: str, identity: str) -> dict:
    """An independent projection referring to a target."""
    return {"record": "projection-rule", "module": module, "target": target,
            "id": identity, "projection": {"renderOnlyDeclaredContracts": True}}


class CatalogTests(unittest.TestCase):
    """Cover minimal behavior without relying on hardcoded DDTA module names."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.registry = fixture_registry()

    def guide(self, mod: str, records: list[dict], name: str = "guide",
              crlf: bool = False) -> GuideSource:
        """Write a disposable Markdown guide and return its explicit identity."""
        path = self.root / mod / (name + ".md")
        path.parent.mkdir(parents=True, exist_ok=True)
        text = "".join("```yaml ddta-visualization\n" + yaml.safe_dump(r) +
                       "```\n\n" for r in records)
        path.write_bytes((text.replace("\n", "\r\n") if crlf else text).encode())
        return GuideSource(f"{mod}/{name}.md", mod, path)

    def compile(self, *sources: GuideSource):
        """Compile explicit fixture dependencies."""
        dependencies = {s.module: (["base"] if s.module == "ext"
                                    and any(x.module == "base" for x in sources) else [])
                        for s in sources}
        return compile_catalog(self.registry, sources, prefixes=PREFIXES,
                               dependencies=dependencies)

    def pair(self):
        """Two graphical declarations for one base class with alias prefix."""
        return (self.guide("base", [style("base", "base:Node")]),
                self.guide("ext", [style("ext", "alias:Node", "red")]))

    def test_owner_and_competing_style_retained(self) -> None:
        catalog = self.compile(*self.pair())
        self.assertTrue(catalog.valid)
        self.assertEqual(len(catalog.rules), 2)
        warning, = catalog.checks
        self.assertEqual(warning.code, "VIZ-STYLE-OVERLAP")
        self.assertEqual(warning.changed_fields, ("style.fill",))
        self.assertEqual({o.guide for o in warning.origins},
                         {"base/guide.md", "ext/guide.md"})

    def test_default_base_unaffected_by_added_module(self) -> None:
        base, ext = self.pair()
        original, _ = choose_style(self.compile(base), "class-style", BASE + "Node")
        chosen, warnings = choose_style(self.compile(base, ext), "class-style",
                                        BASE + "Node")
        self.assertEqual(original, chosen)
        self.assertEqual(warnings, ())

    def test_explicit_foreign_selection_warns_and_does_not_mutate(self) -> None:
        catalog = self.compile(*self.pair())
        before = catalog.report()
        rule, warnings = choose_style(
            catalog, "class-style", BASE + "Node",
            preferred_rule=f"ext/class-style/{BASE}Node")
        self.assertEqual(rule.body()["style"]["fill"], "red")
        self.assertEqual(warnings[0].code, "VIZ-NON-OWNER-STYLE-SELECTED")
        rule.body()["style"]["fill"] = "mutated"
        self.assertEqual(catalog.report(), before)

    def test_visible_core_cannot_select_hidden_extension(self) -> None:
        catalog = self.compile(*self.pair())
        with self.assertRaisesRegex(ValueError, "not available"):
            choose_style(catalog, "class-style", BASE + "Node",
                         visible_modules=["base"],
                         preferred_rule=f"ext/class-style/{BASE}Node")

    def test_lone_foreign_style_requires_explicit_choice(self) -> None:
        catalog = self.compile(self.guide("ext", [style("ext", "base:Node")]))
        self.assertEqual(catalog.checks[0].code, "VIZ-FOREIGN-STYLE")
        with self.assertRaisesRegex(ValueError, "Unresolved"):
            choose_style(catalog, "class-style", BASE + "Node")

    def test_same_target_different_projection_ids_not_style_conflict(self) -> None:
        base = self.guide("base", [style("base", "base:Node")])
        ext = self.guide("ext", [projection("ext", "base:Node", "a"),
                                 projection("ext", "base:Node", "b")])
        catalog = self.compile(base, ext)
        self.assertTrue(catalog.valid)
        self.assertEqual(Counter(c.code for c in catalog.checks),
                         {"VIZ-CROSS-OWNER-PROJECTION": 2})

    def test_new_specialized_term_needs_no_owner_override(self) -> None:
        catalog = self.compile(self.guide("ext", [style("ext", "ext:Node")]))
        self.assertTrue(catalog.valid)
        self.assertFalse(catalog.checks)

    def test_duplicate_identity_is_error_even_if_equal(self) -> None:
        item = style("base", "base:Node")
        catalog = self.compile(self.guide("base", [item, item]))
        self.assertFalse(catalog.valid)
        self.assertEqual(catalog.checks[0].code, "VIZ-DUPLICATE-RULE")
        with self.assertRaisesRegex(ValueError, "invalid catalog"):
            choose_style(catalog, "class-style", BASE + "Node")

    def test_unknown_iri_and_declaring_module_mismatch(self) -> None:
        for record in (style("base", "base:Missing"), style("ext", "ext:Node")):
            with self.subTest(record=record):
                catalog = self.compile(self.guide("base", [record]))
                self.assertFalse(catalog.valid)
                self.assertEqual(catalog.checks[0].code, "VIZ-INVALID-RULE")

    def test_wrong_category(self) -> None:
        catalog = self.compile(self.guide("base", [style("base", "base:next")]))
        self.assertFalse(catalog.valid)

    def test_input_order_and_offsets_independent_revision(self) -> None:
        base, ext = self.pair()
        first = self.compile(base, ext)
        second = self.compile(ext, base)
        self.assertEqual(first.report(), second.report())
        ext.path.write_bytes(ext.path.read_bytes().replace(b"\n", b"\r\n"))
        third = self.compile(ext, base)
        self.assertEqual(first.revision, third.revision)

    def test_asset_is_attributed_to_declaring_guide_and_hashed(self) -> None:
        item = style("base", "base:Node")
        item["icon"] = {"source": "icons/node.svg"}
        base = self.guide("base", [item])
        asset = base.path.parent / "icons/node.svg"
        asset.parent.mkdir()
        asset.write_bytes(b"<svg>\r\n</svg>\r\n")
        first = self.compile(base)
        self.assertTrue(first.valid)
        self.assertEqual(first.rules[0].assets[0].content, "<svg>\n</svg>\n")
        asset.write_bytes(b"<svg>\n</svg>\n")
        self.assertEqual(first.revision, self.compile(base).revision)
        asset.write_bytes(b"<svg><g/></svg>\n")
        self.assertNotEqual(first.revision, self.compile(base).revision)

    def test_missing_asset_cannot_fallback_to_other_module(self) -> None:
        base = self.guide("base", [style("base", "base:Node")])
        (base.path.parent / "node.svg").write_bytes(b"<svg/>")
        item = style("ext", "ext:Node")
        item["icon"] = {"source": "node.svg"}
        catalog = self.compile(base, self.guide("ext", [item]))
        self.assertFalse(catalog.valid)
        self.assertIn("missing", catalog.checks[0].message)

    def test_asset_paths_reject_remote_absolute_and_escape(self) -> None:
        for path in ("../escape.svg", "/outside.svg", "https://host/x.svg", "C:/x.svg"):
            with self.subTest(path=path):
                item = style("base", "base:Node")
                item["icon"] = {"source": path}
                self.assertFalse(self.compile(self.guide("base", [item])).valid)

    def test_global_conflict_requires_selection(self) -> None:
        sources = [self.guide(mod, [{"record": "global-label-style", "module": mod,
                                     "template": mod}]) for mod in ("base", "ext")]
        catalog = self.compile(*sources)
        self.assertTrue(catalog.valid)
        with self.assertRaisesRegex(ValueError, "Unresolved"):
            choose_style(catalog, "global-label-style", None)
        chosen, _ = choose_style(catalog, "global-label-style", None,
                                 preferred_rule="base/global-label-style/global")
        self.assertEqual(chosen.module, "base")

    def test_missing_dependency_rejected(self) -> None:
        base = self.guide("base", [style("base", "base:Node")])
        with self.assertRaisesRegex(ValueError, "missing dependencies"):
            compile_catalog(self.registry, [base], prefixes=PREFIXES,
                            dependencies={"base": ["ext"]})

    def test_versioned_catalog_contract(self) -> None:
        report = self.compile(*self.pair()).report()
        validate("catalog", report)
        report["schema"] = "ddta-graphic-catalog-v0"
        with self.assertRaises(ValueError):
            validate("catalog", report)

    def test_guide_has_no_mutation(self) -> None:
        base, ext = self.pair()
        before = (base.path.read_bytes(), ext.path.read_bytes())
        self.compile(base, ext)
        self.assertEqual(before, (base.path.read_bytes(), ext.path.read_bytes()))


if __name__ == "__main__":
    unittest.main()
