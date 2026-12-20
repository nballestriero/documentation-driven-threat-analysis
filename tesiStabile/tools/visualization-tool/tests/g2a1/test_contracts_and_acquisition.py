"""VIS-API01, VIS-SEL01/02, VIS-ARCH01 and VIS-RULE01/04."""
from __future__ import annotations

import copy
from pathlib import Path
import tempfile
import unittest

from ddta_viz.contracts import validate
from ddta_viz.guide_records import read_guide_records
from ddta_viz.rule_authority import dependency_order


def view() -> dict:
    """Return a valid independent resolved view for each test."""
    def unrestricted() -> dict:
        return {"include": None, "exclude": []}

    return {
        "schema": "ddta-visualization-view-v2", "visibleModules": None,
        "classes": {**unrestricted(), "includeSubclasses": False,
                    "excludeSubclasses": True},
        "properties": unrestricted(), "individuals": unrestricted(),
        "characterizations": unrestricted(), "focus": None, "query": None,
        "variants": {}, "specializationPolicy": "strict",
        "excludedElementPolicy": "omit", "validationPolicy": "report", "projectionMode": "association",
    }


def request() -> dict:
    """Return a valid empty Turtle request."""
    return {
        "schema": "ddta-visualization-request-v2", "requestId": "fixture",
        "source": {"mediaType": "text/turtle", "content": "", "revision": "r1",
                   "baseIri": None},
        "view": view(), "render": {"format": "mermaid", "options": {}},
        "highlights": [],
    }


class ContractTests(unittest.TestCase):
    """Exercise exact schema boundaries, without rendering."""

    def test_valid_view_and_request_are_not_mutated(self) -> None:
        data = request()
        before = copy.deepcopy(data)
        validate("request", data)
        validate("view", data["view"])
        self.assertEqual(data, before)

    def test_null_and_empty_are_distinct_valid_values(self) -> None:
        for modules in (None, [], ["core", "crypto"]):
            current = view()
            current["visibleModules"] = modules
            current["classes"]["include"] = []
            validate("view", current)
            self.assertEqual(current["visibleModules"], modules)

    def test_wrong_version_rejected(self) -> None:
        for version in ("ddta-visualization-view-v0", 1, None):
            data = view()
            data["schema"] = version
            with self.subTest(version=version), self.assertRaises(ValueError):
                validate("view", data)

    def test_nested_view_validation(self) -> None:
        data = request()
        data["view"]["documentIds"] = ["MR-001"]
        with self.assertRaises(ValueError):
            validate("request", data)

    def test_source_has_no_document_or_file_fields(self) -> None:
        data = request()
        data["source"]["path"] = "D:/project/model.ttl"
        with self.assertRaises(ValueError):
            validate("request", data)

    def test_renderer_format_is_a_structural_identifier(self) -> None:
        data = request()
        data["render"]["format"] = "svg"
        validate("request", data)  # runtime registry must reject unavailable formats
        data["render"]["format"] = "../svg"
        with self.assertRaises(ValueError):
            validate("request", data)

    def test_options_are_backend_validated_and_highlights_reserved(self) -> None:
        data = request()
        data["render"]["options"] = {"unrecognized": True}
        validate("request", data)  # backend validates its own options
        data["highlights"] = [{"iri": "urn:fixture:Function"}]
        with self.assertRaises(ValueError):
            validate("request", data)

    def test_bad_filter_shapes_and_duplicates(self) -> None:
        for value in ("urn:x", [1], ["relative"], ["urn:x", "urn:x"]):
            data = view()
            data["properties"]["include"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate("view", data)

    def test_focus_depth(self) -> None:
        data = view()
        data["focus"] = {"root": "urn:x", "depth": 0, "properties": []}
        validate("view", data)
        data["focus"]["depth"] = -1
        with self.assertRaises(ValueError):
            validate("view", data)

    def test_explicit_base(self) -> None:
        data = request()
        data["source"]["baseIri"] = "https://example.org/model/"
        validate("request", data)
        data["source"]["baseIri"] = "./relative"
        with self.assertRaises(ValueError):
            validate("request", data)

    def test_no_nonfinite_optional_values(self) -> None:
        data = request()
        data["view"]["focus"] = {"root": "urn:x", "depth": float("inf"),
                                 "properties": None}
        with self.assertRaises(ValueError):
            validate("request", data)


class AcquisitionTests(unittest.TestCase):
    """Verify common Markdown/YAML parsing and normative boundaries."""

    def acquire(self, text: str):
        """Read a disposable guide, preserving the supplied line endings."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "guide.md"
            path.write_bytes(text.encode("utf-8"))
            before = path.read_bytes()
            result = read_guide_records(path)
            self.assertEqual(path.read_bytes(), before)
            return result

    def test_exact_fence_and_source_span(self) -> None:
        text = ("# Guide\r\n\r\n"
                "```yaml ddta-visualization\r\n"
                "record: class-style\r\nmodule: fixture\r\n"
                "target: urn:fixture:Node\r\n```\r\n")
        records = self.acquire(text)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0].value["target"], "urn:fixture:Node")
        self.assertTrue(text[records[0].span.start:records[0].span.end]
                        .startswith("```yaml ddta-visualization"))

    def test_nested_example_not_normative(self) -> None:
        self.assertEqual(self.acquire(
            "````markdown\n```yaml ddta-visualization\n"
            "record: class-style\nmodule: sample\n```\n````\n"
        ), ())

    def test_proposed_guide_without_rules(self) -> None:
        self.assertEqual(self.acquire("# Draft only\n"), ())

    def test_duplicate_keys_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self.acquire("```yaml ddta-visualization\nrecord: class-style\n"
                         "module: first\nmodule: second\n```\n")

    def test_unclosed_fence_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "unclosed"):
            self.acquire("```yaml ddta-visualization\nrecord: class-style\n"
                         "module: first\n")

    def test_non_mapping_rejected(self) -> None:
        with self.assertRaises(ValueError):
            self.acquire("```yaml ddta-visualization\n- first\n```\n")

    def test_malformed_yaml_rejected_with_source(self) -> None:
        with self.assertRaisesRegex(ValueError, "guide.md"):
            self.acquire("```yaml ddta-visualization\nmodule: [\n```\n")


class DependencyTests(unittest.TestCase):
    """Verify generic ordering without domain dispatch."""

    def test_dependency_order_deterministic(self) -> None:
        graph = {"b": ["a"], "c": [], "a": []}
        self.assertEqual(dependency_order(graph), ("a", "c", "b"))
        self.assertEqual(dependency_order(dict(reversed(list(graph.items())))),
                         ("a", "c", "b"))

    def test_missing_dependency(self) -> None:
        with self.assertRaisesRegex(ValueError, "missing"):
            dependency_order({"child": ["absent"]})

    def test_cycle(self) -> None:
        with self.assertRaisesRegex(ValueError, "cycle"):
            dependency_order({"a": ["b"], "b": ["a"]})

    def test_independent_specialization(self) -> None:
        self.assertEqual(dependency_order({"new": ["base"], "base": []}),
                         ("base", "new"))


if __name__ == "__main__":
    unittest.main()
