"""VS-PROJ-03/04: verify project creation against the real configuration readers."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from ddta_workspace import ProjectConfig
from ddta_workspace.analysis import load_profile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
try:
    import editor_new as starter
finally:
    sys.path.pop(0)


class NewProjectTests(unittest.TestCase):
    """Test actual files; replace only the platform-specific launch preflight."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        repo = base / "source repo"
        (repo / ".git").mkdir(parents=True)
        self.framework = repo / "framework"
        self.install = base / "editor"
        self.install.mkdir()
        self.project = base / "projects" / "new plate gate"
        self.templates = self.framework / "tools/vscode-tool/templates"
        source = Path(__file__).resolve().parents[1] / "templates"
        shutil.copytree(source, self.templates)

    def verify_config(self, framework: Path, install: Path, project: Path,
                      check_only: bool) -> dict:
        """Exercise canonical configuration loading without native VS Code."""
        self.assertEqual(framework, self.framework)
        self.assertEqual(install, self.install)
        self.assertTrue(check_only)
        config = ProjectConfig.load(project)
        self.assertEqual(config.framework_root, framework)
        self.assertEqual(config.documentation_scope, "complete")
        self.assertEqual(config.model_patterns, (
            "PROJECT_FRAMING.md", "MR/*.md", "DEC/*.md", "FR/*.md", "SR/*.md"))
        self.assertFalse(config.active_modules)
        self.assertFalse(config.knowledge_patterns)
        self.assertFalse(load_profile(project / "analysis-profile.yaml"))
        return {}

    def create(self, name: str | None = None) -> Path:
        """Run the real creator and check-only contract with actual readers."""
        with patch.object(starter, "prepare", side_effect=self.verify_config) as mock:
            path = starter.create(self.framework, self.install, self.project, name)
            mock.assert_called_once()
        return path

    def test_create_default(self) -> None:
        """Generate exactly the two initial files even when parents are absent."""
        self.assertEqual(self.create(), self.project)
        self.assertEqual({p.name for p in self.project.iterdir()},
                         {"ddta-project.yaml", "analysis-profile.yaml"})
        config = ProjectConfig.load(self.project)
        self.assertEqual(config.project, "new plate gate")
        reference = Path(os.path.relpath(self.framework, self.project)).as_posix()
        manifest = (self.project / "ddta-project.yaml").read_text(encoding="utf-8")
        self.assertIn(f"frameworkRoot: {json.dumps(reference, ensure_ascii=False)}",
                      manifest)

    def test_explicit_name_and_cross_drive(self) -> None:
        """Preserve YAML-sensitive IDs and support absolute cross-volume paths."""
        name = 'Targhe: "à" # esempio'
        with patch.object(starter.os.path, "relpath", side_effect=ValueError("drives")):
            self.create(name)
        self.assertEqual(ProjectConfig.load(self.project).project, name)
        self.assertIn(json.dumps(self.framework.as_posix(), ensure_ascii=False),
                      (self.project / "ddta-project.yaml").read_text(encoding="utf-8"))

    def test_refuse_existing(self) -> None:
        """Never change even an empty pre-existing destination."""
        self.project.mkdir(parents=True)
        marker = self.project / "keep.md"
        marker.write_bytes(b"keep")
        with self.assertRaises(FileExistsError):
            starter.create(self.framework, self.install, self.project)
        self.assertEqual(marker.read_bytes(), b"keep")
        self.assertEqual(list(self.project.iterdir()), [marker])

    def test_refuse_overlapping_and_empty_name(self) -> None:
        """Reject the enclosing source repo and editor, not just framework."""
        for target in (self.framework / "example", self.framework.parent / "other",
                       self.install / "project", self.install.parent):
            with self.subTest(target=target):
                with self.assertRaisesRegex(ValueError, "outside"):
                    starter.create(self.framework, self.install, target)
        with self.assertRaisesRegex(ValueError, "name"):
            starter.create(self.framework, self.install, self.project, " ")
        self.assertFalse(self.project.exists())

    def test_preflight_failure_and_missing_template(self) -> None:
        """A rejected installation leaves no generated project behind."""
        error = subprocess.CalledProcessError(1, "check")
        with patch.object(starter, "prepare", side_effect=error):
            with self.assertRaises(subprocess.CalledProcessError):
                starter.create(self.framework, self.install, self.project)
        self.assertFalse(self.project.exists())
        (self.templates / "document-project/ddta-project.yaml.in").unlink()
        with self.assertRaises(FileNotFoundError):
            starter.create(self.framework, self.install, self.project)
        self.assertFalse(self.project.exists())

    def test_keep_intervening_user_files(self) -> None:
        """Failure cleanup must not remove user data or changed configurations."""
        def reject(*args, **kwargs):
            (self.project / "ddta-project.yaml").write_bytes(b"edited")
            (self.project / "notes.md").write_bytes(b"notes")
            raise ValueError("invalid installation")

        with patch.object(starter, "prepare", side_effect=reject):
            with self.assertRaises(ValueError):
                starter.create(self.framework, self.install, self.project)
        self.assertEqual((self.project / "ddta-project.yaml").read_bytes(), b"edited")
        self.assertEqual((self.project / "notes.md").read_bytes(), b"notes")
        self.assertFalse((self.project / "analysis-profile.yaml").exists())
