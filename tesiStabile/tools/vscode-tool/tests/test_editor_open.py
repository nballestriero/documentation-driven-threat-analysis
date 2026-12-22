"""Functional launcher filesystem tests; external process calls are simulated."""
import hashlib
import json
import shutil
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
try:
    import editor_open as launcher
    import editor_new as starter
    import editor_setup as setup
finally:
    sys.path.pop(0)


class EditorOpenTests(unittest.TestCase):
    """Use actual manifests, paths, settings and file digests."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        base = Path(temporary.name).resolve()
        self.framework, self.root, self.project = (base / x for x in
                                                  ("framework", "editor", "project"))
        vscode = self.framework / "tools/vscode-tool"
        for path in ("vscode-tool/extension", "vscode-tool/server", "common",
                     "diagnostic-tool", "vocabulary-tool", "documentation-tool"):
            (self.framework / "tools" / path).mkdir(parents=True)
        (vscode / "server/engines.json").write_text('{"engines": {}}')
        binary = b"verified fixture"
        digest = hashlib.sha256(binary).hexdigest()
        manifest = {"languageServers": [{"id": "turtle-lsp", "platform": "win32-x64",
                    "executable": "turtle-lsp.exe", "sha256": digest,
                    "extensionId": "example.turtle"}]}
        setup.publish_json(vscode / "editor-dependencies.json", manifest)
        release = self.root / "releases/current"
        for path in ("extension/out/extension.js", "python/Scripts/python.exe",
                     "server/ddta_workspace/lsp_server.py", "common/ddta_engine/__init__.py",
                     "dependencies/turtle-lsp.exe", "code.exe"):
            target = release / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.touch()
        (release / "dependencies/turtle-lsp.exe").write_bytes(binary)
        setup.publish_json(release / "editor-dependencies.json", manifest)
        self.record = {"schemaVersion": 1, "frameworkRoot": str(self.framework),
                       "frameworkFingerprint": setup.fingerprint(self.framework),
                       "release": str(release), "externalSha256": digest}
        for key, value in {"python": "python/Scripts/python.exe", "extension": "extension",
                           "externalServer": "dependencies/turtle-lsp.exe", "code": "code.exe"}.items():
            self.record[key] = str(release / value)
        for key, value in {"editorProfile": "editor-profile", "editorExtensions": "editor-extensions",
                           "reportsRoot": "reports", "workspacesRoot": "workspaces"}.items():
            path = self.root / value
            path.mkdir()
            self.record[key] = str(path)
        setup.publish_json(self.root / "editor-root.json", {"schemaVersion": 1, "kind": "ddta-editor-root"})
        setup.publish_json(self.root / "installation.json", self.record)
        self.project.mkdir()
        self.settings = self.project / ".vscode/settings.json"
        self.calls = []
        self.run_mock = patch.object(launcher, "run", side_effect=self.fake_run)
        self.run_mock.start()
        self.addCleanup(self.run_mock.stop)

    def fake_run(self, command, *args):
        self.calls.append(command)
        return ""

    def prepare(self, check=False):
        return launcher.prepare(self.framework, self.root, self.project, check)

    def test_new_project_uses_existing_preflight(self) -> None:
        """VS-PROJ-03/04: real launcher checks with simulated native commands."""
        source = Path(__file__).resolve().parents[1] / "templates"
        destination = self.framework / "tools/vscode-tool/templates"
        shutil.copytree(source, destination)
        new_project = self.project.with_name("new project")
        starter.create(self.framework, self.root, new_project)
        self.assertEqual({p.name for p in new_project.iterdir()},
                         {"ddta-project.yaml", "analysis-profile.yaml"})
        self.assertEqual(len(self.calls), 2)
        self.assertFalse((new_project / ".vscode").exists())
        self.assertEqual(list((self.root / "reports").iterdir()), [])

    def test_check_only(self):
        """VS-SETUP-03/05: validate without project or output writes."""
        result = self.prepare(True)
        self.assertTrue(result["settingsChangeRequired"])
        self.assertEqual(result["settings"]["markdown.preview.openMarkdownLinks"],
                         "inEditor")
        self.assertFalse(self.settings.exists())
        self.assertEqual(list((self.root / "reports").iterdir()), [])
        self.assertEqual(len(self.calls), 2)

    def test_open_reopen(self):
        """VS-SETUP-03/04/07: preserve settings, no rebuild or second write."""
        self.settings.parent.mkdir()
        setup.publish_json(self.settings, {"editor.fontSize": 17, "ddta.python": "old"})
        first = self.prepare()
        self.assertEqual(setup.read_json(self.settings)["editor.fontSize"], 17)
        self.assertEqual(setup.read_json(self.settings)["ddta.python"], self.record["python"])
        self.assertEqual(setup.read_json(self.settings)["markdown.preview.openMarkdownLinks"],
                         "inEditor")
        before = self.settings.stat().st_mtime_ns
        self.assertFalse(self.prepare()["settingsChangeRequired"])
        self.assertEqual(before, self.settings.stat().st_mtime_ns)
        self.assertIn("--new-window", first["command"])
        self.assertEqual(len(self.calls), 6)
        self.assertTrue(all("--install-extension" not in call for call in self.calls))

    def test_managed_markdown_navigation(self) -> None:
        """VS-DOCS-44: configure local tabs, preserving other native settings."""
        self.settings.parent.mkdir()
        original = {"markdown.preview.openMarkdownLinks": "inPreview",
                    "markdown.preview.fontSize": 19}
        setup.publish_json(self.settings, original)
        before = self.settings.read_bytes()
        result = self.prepare(True)
        self.assertTrue(result["settingsChangeRequired"])
        self.assertEqual(self.settings.read_bytes(), before)
        self.prepare()
        configured = setup.read_json(self.settings)
        self.assertEqual(configured["markdown.preview.openMarkdownLinks"],
                         "inEditor")
        self.assertEqual(configured["markdown.preview.fontSize"], 19)
        self.assertFalse((Path(self.record["editorProfile"]) /
                          "User/settings.json").exists())
        previous = self.settings.stat().st_mtime_ns
        self.assertFalse(self.prepare()["settingsChangeRequired"])
        self.assertEqual(self.settings.stat().st_mtime_ns, previous)

    def test_invalid_settings(self):
        """VS-SETUP-05/07: unsupported JSONC and duplicates remain untouched."""
        self.settings.parent.mkdir()
        for value in ('{// comment\n}', '{"x":1,"x":2}'):
            self.settings.write_text(value)
            with self.assertRaises(ValueError):
                self.prepare()
            self.assertEqual(self.settings.read_text(), value)

    def test_stale_and_binary(self):
        """VS-SETUP-02/06: refuse stale runtime or altered dependency."""
        path = self.framework / "tools/common/new.py"
        path.touch()
        with self.assertRaisesRegex(ValueError, "incompatible"):
            self.prepare()
        path.unlink()
        Path(self.record["externalServer"]).write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "binary"):
            self.prepare()
        self.assertFalse(self.settings.exists())

    def test_invalid_project_and_overlap(self):
        """VS-SETUP-05/07: canonical validation failure prevents changes."""
        with patch.object(launcher, "validate_project", side_effect=ValueError("invalid project")):
            with self.assertRaisesRegex(ValueError, "invalid project"):
                self.prepare()
        with self.assertRaisesRegex(ValueError, "outside"):
            launcher.prepare(self.framework, self.root, self.root, False)
        self.assertFalse(self.settings.exists())

    def test_competing_extension(self):
        """VS-SETUP-05: do not open a conflicting editor profile."""
        with patch.object(launcher, "run", side_effect=["", "example.turtle\n"]):
            with self.assertRaisesRegex(ValueError, "Competing"):
                self.prepare()
        self.assertFalse(self.settings.exists())
