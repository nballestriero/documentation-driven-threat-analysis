"""SE-06C3A: strict YAML API and real consumer boundary tests."""
from __future__ import annotations

from io import BytesIO, StringIO
from pathlib import Path
import sys
import tempfile
import unittest

from rdflib import Graph
import yaml

from candidate_test_support import candidate_import_paths

sys.path[:0] = candidate_import_paths()
from ddta_yaml import YAMLKeyError, load_yaml
from ddta_ontology.errors import OntologySourceError
from ddta_ontology.yaml_support import load_yaml as load_ontology_yaml
from ddta_diagnostics import load_catalog
from ddta_shacl.structural_generator import load_rules
from pattern_engine import ConfigError, discover
from ddta_security.policies import parse_policies
from ddta_security.semantics import load_semantics

ROOT = Path(__file__).resolve().parents[1]
TOOLS = Path(candidate_import_paths()[0]).parent


class LoaderTests(unittest.TestCase):
    """Verify the standalone service without domain validation."""

    def test_inputs_and_stream(self) -> None:
        """YAML-01/06: native values and caller-owned streams."""
        expected = {"a": [1, {"b": True}]}
        content = "a: [1, {b: true}]"
        for source in (content, content.encode(), StringIO(content),
                       BytesIO(content.encode())):
            with self.subTest(source=type(source)):
                self.assertEqual(load_yaml(source), expected)
                if hasattr(source, "closed"):
                    self.assertFalse(source.closed)
        self.assertIsNone(load_yaml(""))
        self.assertEqual(load_yaml("[1, 2]"), [1, 2])

    def test_duplicates_and_coordinates(self) -> None:
        """YAML-02: duplicate keys never use the last value silently."""
        for eager in (False, True):
            with self.subTest(eager=eager):
                with self.assertRaises(YAMLKeyError) as cm:
                    load_yaml("a: 1\na: 2\n", eager=eager)
                error = cm.exception
                self.assertEqual((error.reason, error.key, error.line,
                                  error.column), ("duplicate", "a", 2, 1))

    def test_nested_and_normalized_duplicates(self) -> None:
        """YAML-02: detect nested and equivalent constructed keys."""
        for text in ("a: {b: 1, b: 2}", "a: [{b: 1, b: 2}]",
                     "true: 1\n1: 2", 'a: 1\n"a": 2'):
            for eager in (False, True):
                with self.subTest(text=text, eager=eager):
                    with self.assertRaises(YAMLKeyError) as cm:
                        load_yaml(text, eager=eager)
                    self.assertEqual(cm.exception.reason, "duplicate")

    def test_key_policy(self) -> None:
        """YAML-03: preserve explicit string/hashable profiles."""
        self.assertEqual(load_yaml("1: a"), {1: "a"})
        self.assertEqual(load_yaml('"1": a', key_policy="string"),
                         {"1": "a"})
        for text in ("1: a", "a: {true: x}", "a: {null: x}"):
            with self.subTest(text=text):
                with self.assertRaises(YAMLKeyError) as cm:
                    load_yaml(text, key_policy="string")
                self.assertEqual(cm.exception.reason, "non-string")

    def test_unhashable(self) -> None:
        """YAML-03: unhashable keys produce a controlled key error."""
        for eager in (False, True):
            with self.subTest(eager=eager):
                with self.assertRaises(YAMLKeyError) as cm:
                    load_yaml("? [a, b]\n: 1", eager=eager)
                self.assertEqual(cm.exception.reason, "unhashable")

    def test_merge_key(self) -> None:
        """YAML-04: no implicit merge; a quoted spelling is an ordinary key."""
        for eager in (False, True):
            with self.assertRaises(yaml.YAMLError):
                load_yaml("a: &x {b: 1}\nc: {<<: *x}", eager=eager)
        self.assertEqual(load_yaml('"<<": 1'), {"<<": 1})

    def test_aliases_and_construction(self) -> None:
        """YAML-05: aliases are retained and recursion is mode-specific."""
        for eager in (False, True):
            data = load_yaml("a: &x [1, 2]\nb: *x", eager=eager)
            self.assertIs(data["a"], data["b"])
        recursive = load_yaml("a: &x [*x]")
        self.assertIs(recursive["a"][0], recursive["a"])
        with self.assertRaises(yaml.YAMLError):
            load_yaml("a: &x [*x]", eager=True)

    def test_safe_and_single_document(self) -> None:
        """YAML-01: no unsafe Python tag, malformed or multi-document input."""
        for text in ("a: [", "!!python/object:builtins.object {}",
                     "a: 1\n---\na: 2", "a: *missing"):
            with self.subTest(text=text), self.assertRaises(yaml.YAMLError):
                load_yaml(text)

    def test_isolation(self) -> None:
        """YAML-06: no global PyYAML change or shared mutable result."""
        original = yaml.safe_load("a: 1\na: 2")
        self.assertEqual(original, {"a": 2})
        with self.assertRaises(YAMLKeyError):
            load_yaml("a: 1\na: 2")
        self.assertEqual(yaml.safe_load("a: 1\na: 2"), original)
        first = load_yaml("a: [1]")
        first["a"].append(2)
        self.assertEqual(load_yaml("a: [1]"), {"a": [1]})

    def test_options(self) -> None:
        """YAML-06: unknown modes fail instead of selecting a default."""
        with self.assertRaises(ValueError):
            load_yaml("a: 1", key_policy="unknown")
        with self.assertRaises(ValueError):
            load_yaml("a: 1", eager=1)


class ConsumerTests(unittest.TestCase):
    """Exercise the migrated entry points and their domain exceptions."""

    def setUp(self) -> None:
        """Create a temporary source directory for negative declarations."""
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    def write(self, name: str, text: str) -> Path:
        """Write a temporary UTF-8 test input and return its path."""
        path = self.directory / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_ontology_adapter(self) -> None:
        """Ontology's public parsing error and eager behavior are preserved."""
        self.assertEqual(load_ontology_yaml("1: a", "fixture"), {1: "a"})
        for text in ("a: 1\na: 2", "? [a, b]\n: 1", "a: &x [*x]"):
            with self.subTest(text=text), self.assertRaises(OntologySourceError):
                load_ontology_yaml(text, "fixture")

    def test_pattern_adapter(self) -> None:
        """Patterns rejects duplicate and non-string card keys as ConfigError."""
        for text in ("id: A\nid: B", "id: A\n1: B"):
            path = self.write("pattern.md", "```yaml ddta-pattern\n" + text
                              + "\n```\n")
            with self.assertRaisesRegex(ConfigError, "Duplicate or invalid YAML"):
                discover([path])

    def test_shacl_adapter(self) -> None:
        """GEN-02 retains a valid rule profile and refuses duplicate fields."""
        original = TOOLS / "shacl-tool/standard/owl_to_shacl.yaml"
        self.assertTrue(load_rules(original))
        path = self.write("rules.yaml", "version: 1\nversion: 1\nrules: []\n")
        with self.assertRaisesRegex(ValueError, "Duplicate YAML key"):
            load_rules(path)
        path = self.write("rules.yaml", "? [a, b]\n: 1")
        with self.assertRaises(YAMLKeyError):
            load_rules(path)

    def test_diagnostic_adapter(self) -> None:
        """DG-CFG-03 preserves classification's public duplicate error."""
        path = self.write("catalog.yaml", "codes: [A]\n")
        self.assertEqual(load_catalog(path), frozenset({"A"}))
        path = self.write("catalog.yaml", "codes: [A]\ncodes: [B]\n")
        with self.assertRaisesRegex(ValueError, "Duplicate policy key"):
            load_catalog(path)
        path = self.write("catalog.yaml", "? [a, b]\n: 1")
        with self.assertRaises(YAMLKeyError):
            load_catalog(path)

    def test_security_adapter(self) -> None:
        """SEC-POL/SE-L04 use the common parser and reject ambiguous keys."""
        manifest = ROOT / "ontologies/security/evaluation/manifest.yaml"
        self.assertIsNotNone(load_semantics(manifest))
        with self.assertRaises(YAMLKeyError):
            parse_policies("- id: A\n  id: B\n", {}, Graph())
        with self.assertRaises(YAMLKeyError):
            parse_policies("- id: A\n  1: B\n", {}, Graph())


if __name__ == "__main__":
    unittest.main(verbosity=2)
