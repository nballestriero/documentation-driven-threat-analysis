"""Validate the distributed example used in the manual VS Code session."""
from importlib.util import find_spec
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from ddta_workspace import ContextResolver, ProjectConfig, ProjectIndex
from ddta_workspace.analysis import EngineManager, load_profile

ROOT = Path(__file__).resolve().parents[3]


class AuthoringProjectTests(unittest.TestCase):
    """VS-PROJ-02/PAT-INT-06: use the same prepared project as the editor."""

    def test_prepared_project(self) -> None:
        """Verify current inputs, independent engines and expected initial matches."""
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp) / "project"
            subprocess.run([sys.executable, "-B", str(ROOT / "tools/vscode-tool/examples/authoring-project/prepare.py"), str(project)], check=True, capture_output=True)
            config = ProjectConfig.load(project)
            index = ProjectIndex(config)
            index.refresh()
            resolver = ContextResolver(index)
            result = EngineManager(framework_root=ROOT).analyze(
                resolver, load_profile(project / "analysis-profile.yaml"))
            self.assertTrue(result["parseComplete"])
            self.assertEqual(result["activeModules"], ["core", "cryptography"])
            self.assertIsNone(result["knowledgeError"])
            engines = {engine["id"]: engine for engine in result["engines"]}
            for name in ("contracts", "vocabulary", "patterns"):
                self.assertEqual(engines[name]["status"], "completed", engines[name])
            self.assertEqual(engines["vocabulary"]["findings"], [])
            self.assertTrue(any(f["diagnostic"]["code"] == "DDTA-RC-MISSING" for f in engines["contracts"]["findings"]))
            self.assertEqual({row["id"]: row["native"]["matchCount"] for row in engines["patterns"]["result"]["patterns"]},
                             {"PAT-COMM-01": 1, "PAT-CRYPTO-TRANSMISSION-01": 1})
            if find_spec("pyshacl"):
                self.assertEqual(engines["shacl"]["status"], "completed", engines["shacl"])
                self.assertTrue(engines["shacl"]["result"]["projectionComplete"], engines["shacl"]["result"]["projectionErrors"])
            else:
                self.assertEqual(engines["shacl"]["status"], "incomplete")
                self.assertIn("meta=unavailable", engines["shacl"]["error"])
