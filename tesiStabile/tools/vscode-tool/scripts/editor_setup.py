"""Prepare and identify an isolated DDTA editor installation (VS-SETUP-01/02/06/07)."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
from pathlib import Path
import shutil
import subprocess
import sys
import uuid
from collections.abc import Iterator


SCHEMA_VERSION = 1
IGNORED = {".git", "__pycache__", "node_modules", "out", "build", "dist",
           ".pytest_cache", ".mypy_cache", ".venv", "tests", "docs", "examples"}


def overlaps(first: Path, second: Path) -> bool:
    """Return whether either resolved path contains the other."""
    first, second = first.resolve(), second.resolve()
    return first.is_relative_to(second) or second.is_relative_to(first)


def repository_root(framework: Path) -> Path:
    """Protect a containing Git repository as well as a standalone framework."""
    return next((p for p in (framework, *framework.parents)
                 if (p / ".git").exists()), framework)


def ignored(name: str) -> bool:
    """Exclude generated artifacts and non-runtime material from source identity."""
    return (name in IGNORED or name.endswith((".egg-info", ".pyc", ".pyo")))


def source_files(root: Path) -> Iterator[Path]:
    """Enumerate regular runtime files, rejecting redirected source paths."""
    if not root.is_dir():
        raise ValueError(f"Missing source directory: {root}")
    for directory, dirs, files in os.walk(root):
        dirs[:] = sorted(name for name in dirs if not ignored(name))
        for name in dirs + sorted(files):
            if ignored(name):
                continue
            path = Path(directory) / name
            if path.resolve() != path.absolute():
                raise ValueError(f"Redirected source path: {path}")
            if path.is_file():
                yield path


def sha256(path: Path) -> str:
    """Compute an exact file digest without loading the entire file into memory."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path: Path) -> dict:
    """Load a JSON object from a trusted local configuration file."""
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object: {path}")
    return value


def runtime_roots(framework: Path) -> tuple[Path, ...]:
    """Resolve existing worker import roots from the canonical engine registry."""
    tools = framework / "tools"
    vscode = tools / "vscode-tool"
    manifest = vscode / "server" / "engines.json"
    roots = {vscode / "extension", vscode / "server", tools / "common",
             tools / "diagnostic-tool", tools / "vocabulary-tool",
             tools / "documentation-tool"}
    visualization = tools / "visualization-tool/src"
    if visualization.is_dir():
        roots.add(visualization)
    for engine in read_json(manifest)["engines"].values():
        for value in engine.get("importRoots", []):
            root = (manifest.parent / value).resolve()
            if not root.is_relative_to(tools) or root == tools:
                raise ValueError(f"Worker import root outside tools: {root}")
            roots.add(root)
    return tuple(sorted(roots))


def fingerprint(framework: Path) -> str:
    """Identify the installed editor and registered worker software sources.

    Project knowledge, documentation, tests and build outputs are not part of
    this conservative software identity. Changing a runtime source requires an
    explicit update, rather than silently mixing software revisions.
    """
    framework = framework.resolve()
    files = {framework / "tools/vscode-tool/editor-dependencies.json"}
    for root in runtime_roots(framework):
        files.update(source_files(root))
    records = [(p.relative_to(framework).as_posix(), sha256(p))
               for p in sorted(files)]
    return hashlib.sha256(json.dumps(records, separators=(",", ":"),
                                     ensure_ascii=True).encode()).hexdigest()


def copy_sources(source: Path, destination: Path) -> None:
    """Copy the exact runtime file set, never copying existing build outputs."""
    destination.mkdir(parents=True, exist_ok=False)
    for path in source_files(source):
        target = destination / path.relative_to(source)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)


def dependency(framework: Path) -> dict:
    """Select the pinned Windows x64 Turtle dependency, not an arbitrary binary."""
    path = framework / "tools/vscode-tool/editor-dependencies.json"
    entries = read_json(path)["languageServers"]
    matches = [item for item in entries if item.get("id") == "turtle-lsp"
               and item.get("platform") == "win32-x64"]
    if len(matches) != 1:
        raise ValueError("Exactly one Windows x64 Turtle dependency is required")
    item = matches[0]
    if (len(item["sha256"]) != 64 or
            any(c not in "0123456789abcdef" for c in item["sha256"].lower()) or
            Path(item["executable"]).name != item["executable"]):
        raise ValueError("Invalid Turtle dependency manifest")
    return item


def verified_binary(directory: Path, item: dict) -> Path:
    """Require exactly one binary matching the declared SHA256."""
    matches = [p for p in directory.rglob(item["executable"])
               if p.is_file() and sha256(p).lower() == item["sha256"].lower()]
    if len(matches) != 1:
        raise ValueError(f"Expected one verified Turtle binary, found {len(matches)}")
    return matches[0].resolve()


def publish_json(path: Path, value: dict) -> None:
    """Publish a complete manifest atomically in its own directory."""
    pending = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        pending.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
        os.replace(pending, path)
    finally:
        pending.unlink(missing_ok=True)


def run(command: list[str], cwd: Path, env: dict[str, str] | None = None,
        capture: bool = False) -> str:
    """Run one checked command; Windows batch paths reject shell metacharacters."""
    if Path(command[0]).suffix.lower() in {".cmd", ".bat"}:
        if any(c in value for value in command for c in '%!&|<>^"\r\n'):
            raise ValueError("Unsupported shell metacharacter in Windows batch arguments")
    result = subprocess.run(command, cwd=cwd, env=env, check=True,
                            text=True, stdout=subprocess.PIPE if capture else None)
    return result.stdout or ""


def clean_environment() -> dict[str, str]:
    """Prevent a caller's Python environment from leaking into the installation."""
    result = os.environ.copy()
    for name in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV"):
        result.pop(name, None)
    result["PYTHONDONTWRITEBYTECODE"] = "1"
    result["PYTHONNOUSERSITE"] = "1"
    return result


def require_windows() -> None:
    """Reject unsupported systems before changing an installation root."""
    if (os.name != "nt" or
            platform.machine().lower() not in {"amd64", "x86_64"}):
        raise ValueError("This installer currently supports Windows x64 only")
    if sys.version_info < (3, 11):
        raise ValueError("Python 3.11 or newer is required")


def install(framework: Path, root: Path, update: bool) -> dict:
    """Build a new release and publish it only after successful verification.

    Previous releases and the user's profile are not overwritten.
    Windows x64 and explicit update mode are required.
    """
    require_windows()
    framework, root = framework.resolve(), root.resolve()
    if overlaps(repository_root(framework), root):
        raise ValueError("Installation must be outside the framework repository")
    initial_digest = fingerprint(framework)
    item = dependency(framework)
    npm, code, node = (shutil.which(name) for name in ("npm", "code", "node"))
    if not all((npm, code, node)):
        raise ValueError("Node.js, npm and the VS Code CLI must be on PATH")
    assert npm and code and node
    for command in (node, npm, code):
        run([command, "--version"], framework)

    # Refuse arbitrary nonempty destinations. The ownership marker also permits
    # a retry after an interrupted first installation without deleting data.
    root.mkdir(parents=True, exist_ok=True)
    marker, active = root / "editor-root.json", root / "installation.json"
    lock = root / ".install.lock"
    with lock.open("x", encoding="utf-8") as handle:
        handle.write(str(os.getpid()))
    try:
        if not marker.exists():
            if any(p != lock for p in root.iterdir()):
                raise ValueError("Installation root is not empty or owned by DDTA")
            publish_json(marker, {"schemaVersion": SCHEMA_VERSION,
                                  "kind": "ddta-editor-root"})
        elif read_json(marker) != {"schemaVersion": SCHEMA_VERSION,
                                    "kind": "ddta-editor-root"}:
            raise ValueError("Unrecognized installation root")
        if active.exists() != update:
            raise ValueError("Use -Update for an installed environment; omit it for first install")
        if update:
            previous = read_json(active)
            if (previous.get("schemaVersion") != SCHEMA_VERSION or
                    Path(previous["frameworkRoot"]).resolve() != framework):
                raise ValueError("Existing installation belongs to a different framework or contract")

        release = root / "releases" / uuid.uuid4().hex
        release.mkdir(parents=True, exist_ok=False)
        vscode = framework / "tools/vscode-tool"
        for source, name in ((vscode / "extension", "extension"),
                             (vscode / "server", "server"),
                             (framework / "tools/common", "common")):
            copy_sources(source, release / name)
        shutil.copyfile(vscode / "editor-dependencies.json",
                        release / "editor-dependencies.json")
        profile, extensions = root / "editor-profile", root / "editor-extensions"
        for directory in (profile, extensions, root / "reports", root / "workspaces"):
            directory.mkdir(exist_ok=True)
        env = clean_environment()
        run([sys.executable, "-B", "-m", "venv", str(release / "python")], release, env)
        python = release / "python/Scripts/python.exe"
        # All Python package builds are outside source trees. Worker imports
        # continue to use their existing explicit framework paths.
        requirements = {p / "requirements.txt" for p in runtime_roots(framework)
                        if (p / "requirements.txt").is_file()}
        command = [str(python), "-B", "-m", "pip", "install", str(release / "common")]
        for requirement in sorted(requirements):
            command.extend(["-r", str(requirement)])
        run(command, release, env)
        run([str(python), "-B", "-m", "pip", "check"], release, env)
        check_env = env | {"PYTHONPATH": os.pathsep.join(map(str, (
            release / "server", release / "common", *runtime_roots(framework))))}
        run([str(python), "-B", "-c",
             "import rdflib,yaml,markdown_it,jsonschema,pyparsing,pyshacl,owlrl; "
             "import ddta_documentation; "
             "from ddta_workspace.analysis import load_registry; "
             "from pathlib import Path; import importlib,sys; "
             "[importlib.import_module(s.module) for s in "
             "load_registry(Path(sys.argv[1])).values()]",
             str(vscode / "server/engines.json")], release, check_env)
        (release / "python-freeze.txt").write_text(run(
            [str(python), "-B", "-m", "pip", "freeze"], release, env, True),
            encoding="utf-8")
        extension = release / "extension"
        npm_action = ("ci" if (extension / "package-lock.json").exists()
                      else "install")
        run([npm, npm_action], extension, env)
        run([npm, "run", "compile"], extension, env)
        if not (extension / "out/extension.js").is_file():
            raise ValueError("Compiled extension not found")
        # Install the vendor extension only into a separate acquisition directory.
        # Never activate it in the DDTA editor profile.
        downloads = release / "dependencies"
        downloads.mkdir()
        acquisition_profile = release / "acquisition-profile"
        requested = f'{item["extensionId"]}@{item["version"]}'
        run([code, "--user-data-dir", str(acquisition_profile), "--extensions-dir",
             str(downloads), "--install-extension", requested], release, env)
        binary = verified_binary(downloads, item)
        installed = run([code, "--user-data-dir", str(profile), "--extensions-dir",
                         str(extensions), "--list-extensions"], release, env, True)
        if item["extensionId"].lower() in installed.lower().splitlines():
            raise ValueError("Competing Turtle extension present in DDTA profile")
        if fingerprint(framework) != initial_digest:
            raise ValueError("Framework changed during installation; retry explicitly")
        record = {
            "schemaVersion": SCHEMA_VERSION, "frameworkRoot": str(framework),
            "frameworkFingerprint": initial_digest, "release": str(release),
            "python": str(python), "extension": str(extension),
            "externalServer": str(binary), "externalSha256": item["sha256"],
            "editorProfile": str(profile), "editorExtensions": str(extensions),
            "reportsRoot": str(root / "reports"), "workspacesRoot": str(root / "workspaces"),
            "code": code,
        }
        publish_json(active, record)
        return record
    finally:
        lock.unlink(missing_ok=True)


def main() -> int:
    """Provide the Windows PowerShell wrapper with an explicit exit status."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--framework-root", required=True, type=Path)
    parser.add_argument("--install-root", required=True, type=Path)
    parser.add_argument("--update", action="store_true")
    args = parser.parse_args()
    try:
        record = install(args.framework_root, args.install_root, args.update)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        print(f"DDTA EDITOR INSTALLATION FAILED: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(record, indent=2))
    print("DDTA EDITOR INSTALLATION: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
