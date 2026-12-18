"""Functional filesystem checks for the editor installer (no external downloads)."""

from collections.abc import Callable
from pathlib import Path
import hashlib
import importlib.util
import json
import subprocess
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/editor_setup.py"
SPEC = importlib.util.spec_from_file_location("ddta_editor_setup", SCRIPT)
assert SPEC and SPEC.loader
setup = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(setup)


class EditorSetupTests(unittest.TestCase):
    """Exercise the filesystem contract independently of Windows CLI tools."""

    def setUp(self) -> None:
        """Create a minimal framework with one declared worker and dependency."""
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.framework = self.base / "framework"
        self.root = self.base / "editor"
        self.binary = b"verified binary fixture"
        self.vscode = self.framework / "tools/vscode-tool"
        for path in ("vscode-tool/extension", "vscode-tool/server", "common",
                     "diagnostic-tool", "vocabulary-tool", "documentation-tool", "worker"):
            (self.framework / "tools" / path).mkdir(parents=True)
        (self.vscode / "extension/package.json").write_text("{}")
        (self.vscode / "server/engines.json").write_text(json.dumps({
            "engines": {"worker": {"module": "worker",
                                   "importRoots": ["../../worker"]}}}))
        (self.vscode / "editor-dependencies.json").write_text(json.dumps({
            "languageServers": [{"id": "turtle-lsp", "platform": "win32-x64",
                                 "extensionId": "example.turtle", "version": "1",
                                 "executable": "turtle-lsp.exe",
                                 "sha256": hashlib.sha256(self.binary).hexdigest()}]}))
        self.worker = self.framework / "tools/worker/worker.py"
        self.worker.write_text("# version one\n")

    def fake_run(self, command: list[str], cwd: Path,
                 env: dict[str, str] | None = None,
                 capture: bool = False) -> str:
        """Simulate tool outputs; the installer still performs real file checks."""
        if command[1:3] == ["run", "compile"]:
            (cwd / "out").mkdir()
            (cwd / "out/extension.js").write_text("// compiled\n")
        if "--install-extension" in command:
            directory = Path(command[command.index("--extensions-dir") + 1])
            (directory / "turtle-lsp.exe").write_bytes(self.binary)
        return ""

    def install(self, root: Path | None = None, update: bool = False,
                runner: Callable[..., str] | None = None) -> dict:
        """Use actual installer logic with only OS/tool execution simulated."""
        with patch.object(setup, "require_windows"), patch.object(
                setup.shutil, "which", side_effect=lambda name: name), patch.object(
                setup, "run", side_effect=runner or self.fake_run):
            return setup.install(self.framework, root or self.root, update)

    def test_identity_changes_only_for_runtime(self) -> None:
        """VS-SETUP-06: detect worker changes, ignore generated output."""
        before = setup.fingerprint(self.framework)
        output = self.vscode / "extension/out"
        output.mkdir()
        (output / "extension.js").write_text("generated")
        self.assertEqual(before, setup.fingerprint(self.framework))
        document_module = self.framework / "tools/documentation-tool/document.py"
        document_module.write_text("# document runtime\n")
        self.assertNotEqual(before, setup.fingerprint(self.framework))
        document_module.unlink()
        self.assertEqual(before, setup.fingerprint(self.framework))
        self.worker.write_text("# version two\n")
        self.assertNotEqual(before, setup.fingerprint(self.framework))

    def test_binary_verification(self) -> None:
        """VS-SETUP-02: reject missing, wrong and ambiguous binaries."""
        destination = self.base / "binaries"
        destination.mkdir()
        item = setup.dependency(self.framework)
        with self.assertRaises(ValueError):
            setup.verified_binary(destination, item)
        first = destination / item["executable"]
        first.write_bytes(b"incorrect")
        with self.assertRaises(ValueError):
            setup.verified_binary(destination, item)
        first.write_bytes(self.binary)
        self.assertEqual(first, setup.verified_binary(destination, item))
        (destination / "duplicate").mkdir()
        (destination / "duplicate" / item["executable"]).write_bytes(self.binary)
        with self.assertRaises(ValueError):
            setup.verified_binary(destination, item)

    def test_install_and_update(self) -> None:
        """VS-SETUP-01/06/07: publish only complete releases, preserve profile."""
        before = setup.fingerprint(self.framework)
        first = self.install()
        self.assertEqual(first, setup.read_json(self.root / "installation.json"))
        profile = Path(first["editorProfile"]) / "user-file"
        profile.write_text("preserve")
        self.assertEqual(before, setup.fingerprint(self.framework))
        self.assertFalse((self.vscode / "extension/out").exists())
        with self.assertRaises(ValueError):
            self.install()
        second = self.install(update=True)
        self.assertNotEqual(first["release"], second["release"])
        self.assertEqual(second, setup.read_json(self.root / "installation.json"))
        self.assertEqual(profile.read_text(), "preserve")

    def test_failed_update_preserves_active(self) -> None:
        """VS-SETUP-06: a build failure cannot publish an incomplete update."""
        original = self.install()

        def fail(command: list[str], cwd: Path,
                 env: dict[str, str] | None = None,
                 capture: bool = False) -> str:
            if command[1:3] == ["run", "compile"]:
                raise subprocess.CalledProcessError(1, command)
            return self.fake_run(command, cwd, env, capture)

        with self.assertRaises(subprocess.CalledProcessError):
            self.install(update=True, runner=fail)
        self.assertEqual(original, setup.read_json(self.root / "installation.json"))
        self.assertFalse((self.root / ".install.lock").exists())

    def test_unsafe_destination(self) -> None:
        """VS-SETUP-07: reject source overlap and foreign nonempty directories."""
        with self.assertRaises(ValueError):
            self.install(root=self.framework / "editor")
        foreign = self.base / "foreign"
        foreign.mkdir()
        original = foreign / "existing.txt"
        original.write_text("unchanged")
        with self.assertRaises(ValueError):
            self.install(root=foreign)
        self.assertEqual(original.read_text(), "unchanged")
        self.assertEqual(list(foreign.iterdir()), [original])


if __name__ == "__main__":
    unittest.main()
