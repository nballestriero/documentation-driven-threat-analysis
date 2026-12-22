"""Initialize a document project using the existing launcher (VS-PROJ-03/04)."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from string import Template
import subprocess
import sys

from editor_open import prepare
from editor_setup import overlaps, repository_root


def initial_files(framework: Path, project: Path, name: str) -> dict[str, bytes]:
    """Render the distributed template and reference the installed framework.

    Args:
        framework: Resolved framework root.
        project: Resolved new project root.
        name: Nonempty project identifier.

    Returns:
        Initial UTF-8 configuration files, not project documents.

    Notes:
        JSON string literals are valid YAML strings. A relative framework
        reference is used when possible; different Windows drives require
        an absolute reference.
    """
    template_root = framework / "tools/vscode-tool/templates/document-project"
    try:
        reference = Path(os.path.relpath(framework, start=project)).as_posix()
    except ValueError:
        reference = framework.as_posix()
    template = Template((template_root / "ddta-project.yaml.in").read_text(
        encoding="utf-8"))
    manifest = template.substitute(
        project=json.dumps(name, ensure_ascii=False),
        framework_root=json.dumps(reference, ensure_ascii=False),
    )
    return {
        "ddta-project.yaml": manifest.encode("utf-8"),
        "analysis-profile.yaml": (template_root / "analysis-profile.yaml").read_bytes(),
    }


def create(framework: Path, install: Path, project: Path,
           name: str | None = None) -> Path:
    """Create an independent project and run the canonical open preflight.

    Args:
        framework: Selected DDTA distribution.
        install: Existing editor installation.
        project: New directory, outside the framework and installation.
        name: Optional project ID; defaults to the directory name.

    Returns:
        Resolved project directory, after successful preflight.

    Raises:
        ValueError: Invalid path, identifier or installation configuration.
        OSError: Destination exists or could not be created.
        subprocess.CalledProcessError: Existing preflight fails.

    Notes:
        No document or editor settings are created. On a normal failure,
        remove only files created by this invocation that remain unchanged;
        never recursively remove a project or a pre-existing directory.
    """
    if project.is_symlink():
        raise ValueError("Project destination must not be a symbolic link")
    framework, install, project = (p.resolve() for p in (framework, install, project))
    source = repository_root(framework)
    if (overlaps(source, project) or overlaps(install, project)
            or overlaps(source, install)):
        raise ValueError(
            "Project and installation must be outside source trees and separate"
        )
    if project.exists():
        raise FileExistsError(f"Project destination already exists: {project}")
    identifier = project.name if name is None else name
    if not identifier.strip():
        raise ValueError("Project name must not be empty")

    files = initial_files(framework, project, identifier)
    project.mkdir(parents=True, exist_ok=False)
    created: dict[Path, bytes] = {}
    try:
        for filename, content in files.items():
            path = project / filename
            with path.open("xb") as stream:
                created[path] = content
                stream.write(content)
        prepare(framework, install, project, check_only=True)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError):
        # Do not remove any intervening user's files or edits.
        for path, content in created.items():
            try:
                if not path.is_symlink() and path.read_bytes() == content:
                    path.unlink()
            except OSError:
                pass
        try:
            project.rmdir()
        except OSError:
            pass
        raise
    return project


def main() -> int:
    """Expose the explicit command-line contract to the PowerShell wrapper."""
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("framework-root", "install-root", "project-root"):
        parser.add_argument("--" + argument, required=True, type=Path)
    parser.add_argument("--project-name")
    args = parser.parse_args()
    try:
        project = create(args.framework_root, args.install_root,
                         args.project_root, args.project_name)
    except (OSError, ValueError, KeyError, TypeError,
            subprocess.CalledProcessError) as exc:
        print(f"DDTA PROJECT CREATE FAILED: {exc}", file=sys.stderr)
        return 1
    print(f"Project: {project}")
    print("DDTA PROJECT CREATE: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
