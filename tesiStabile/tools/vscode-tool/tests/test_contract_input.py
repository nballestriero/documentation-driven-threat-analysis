"""Verify distributed graph compatibility with the consolidated comparator."""
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from rdflib import Graph, URIRef
from ddta_workspace import ProjectConfig, ProjectIndex
from ddta_ontology.reference_comparison import compare

EXAMPLE = Path(__file__).resolve().parents[1] / "examples/contract-project"


class ContractInputTests(unittest.TestCase):
    """Use the original example and public API as independent references."""

    def test_equivalent_and_corrected(self):
        """VS-RC-01: distributed graph equals original API input and result."""
        original = Path(os.environ["DDTA_ONTOLOGY_TOOL"]) / "examples/contracts"
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "project"
            shutil.copytree(EXAMPLE, root)
            index = ProjectIndex(ProjectConfig.load(root))
            index.refresh()
            snapshot = index.snapshot()
            knowledge = Graph().parse(original / "knowledge.ttl", format="turtle")
            project = Graph().parse(original / "project.ttl", format="turtle")
            function = URIRef("urn:demo:Measure")
            self.assertEqual(set(snapshot.graph("model")), set(project))
            self.assertEqual(set(snapshot.graph("knowledge")), set(knowledge))
            for mode in ("explore", "explicit"):
                self.assertEqual(compare(snapshot.graph("model"), snapshot.graph("knowledge"), function, mode=mode),
                                 compare(project, knowledge, function, mode=mode))
            path = root / "model/elements.ttl"
            index.update_buffer(path, path.read_text().replace("Pressure", "Temperature"), 1)
            changed = index.snapshot()
            corrected = Graph().parse(original / "project_corrected.ttl", format="turtle")
            self.assertEqual(set(changed.graph("model")), set(corrected))
            self.assertEqual(compare(changed.graph("model"), changed.graph("knowledge"), function),
                             compare(corrected, knowledge, function))
            self.assertNotEqual(compare(snapshot.graph("model"), knowledge, function),
                                compare(changed.graph("model"), knowledge, function))
