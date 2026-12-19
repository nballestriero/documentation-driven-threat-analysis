"""Open an existing DDTA project without rebuilding the editor (VS-SETUP-03/04/05/07)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from editor_setup import (SCHEMA_VERSION, clean_environment, dependency,
                          fingerprint, overlaps, publish_json, read_json,
                          repository_root, run, sha256)


def unique_object(pairs: list[tuple[str, object]]) -> dict:
    """Reject duplicate JSON keys rather than silently dropping settings."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def reject_constant(value: str) -> object:
    """Reject non-standard JSON numeric constants."""
    raise ValueError(f"Invalid JSON constant: {value}")


def settings_object(path: Path) -> dict:
    """Read strict JSON; never rewrite unsupported JSONC or duplicate keys."""
    if not path.exists():
        return {}
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"),
                           object_pairs_hook=unique_object,
                           parse_constant=reject_constant)
    except ValueError as exc:
        raise ValueError(f"Settings must be strict JSON; unchanged: {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"Expected settings object: {path}")
    return value


def validate_project(project: Path, framework: Path, record: dict) -> None:
    """Use the installed project's canonical configuration readers."""
    release = Path(record["release"])
    env = clean_environment()
    env["PYTHONPATH"] = os.pathsep.join(map(str, (release / "server", release / "common")))
    run([record["python"], "-B", "-c",
         "from pathlib import Path; import sys; "
         "from ddta_workspace import ProjectConfig; "
         "from ddta_workspace.analysis import load_profile; "
         "p=Path(sys.argv[1]); c=ProjectConfig.load(p); "
         "sys.exit('Project frameworkRoot differs from installation') if c.framework_root != Path(sys.argv[2]) else None; "
         "load_profile(p/'analysis-profile.yaml')", str(project), str(framework)],
        release, env)


def prepare(framework: Path, root: Path, project: Path, check_only: bool) -> dict:
    """Validate installed paths and project, then optionally configure and launch.

    Check-only does not write project settings or create output directories.
    Only managed workspace settings are updated; unsupported JSONC fails closed.
    """
    framework, root, project = (p.resolve() for p in (framework, root, project))
    if (overlaps(repository_root(framework), root) or overlaps(root, project)
            or overlaps(repository_root(framework), project)):
        raise ValueError("Project and installation must be outside source trees and separate")
    if not project.is_dir():
        raise ValueError(f"Project directory not found: {project}")
    if (root / ".install.lock").exists():
        raise ValueError("Installation in progress; close installer first")
    if read_json(root / "editor-root.json") != {"schemaVersion": SCHEMA_VERSION,
                                               "kind": "ddta-editor-root"}:
        raise ValueError("Unrecognized editor root")
    record = read_json(root / "installation.json")
    if (record.get("schemaVersion") != SCHEMA_VERSION or
            Path(record["frameworkRoot"]).resolve() != framework or
            record["frameworkFingerprint"] != fingerprint(framework)):
        raise ValueError("Installation incompatible with framework; run Install-DDTAEditor.ps1 -Update")
    release = Path(record["release"]).resolve()
    if release.parent != (root / "releases").resolve():
        raise ValueError("Invalid installed release path")
    expected = {"python": release / "python/Scripts/python.exe",
                "extension": release / "extension",
                "editorProfile": root / "editor-profile",
                "editorExtensions": root / "editor-extensions",
                "reportsRoot": root / "reports", "workspacesRoot": root / "workspaces"}
    for key, path in expected.items():
        if Path(record[key]).resolve() != path or path.resolve() != path or not path.exists():
            raise ValueError(f"Invalid installation path: {key}")
    binary = Path(record["externalServer"]).resolve()
    item = dependency(framework)
    if (not binary.is_relative_to(release / "dependencies") or
            binary.name != item["executable"] or not binary.is_file() or
            sha256(binary).lower() != item["sha256"].lower() or
            record["externalSha256"].lower() != item["sha256"].lower()):
        raise ValueError("Installed Turtle binary does not match manifest")
    for path in (release / "extension/out/extension.js", release / "editor-dependencies.json",
                 release / "server/ddta_workspace/lsp_server.py", release / "common/ddta_engine/__init__.py",
                 Path(record["code"])):
        if not path.is_file():
            raise ValueError(f"Missing installed component: {path}")
    if read_json(release / "editor-dependencies.json") != read_json(
            framework / "tools/vscode-tool/editor-dependencies.json"):
        raise ValueError("Installed dependency manifest differs from framework")
    validate_project(project, framework, record)
    command = [record["code"], "--user-data-dir", record["editorProfile"],
               "--extensions-dir", record["editorExtensions"]]
    installed = run(command + ["--list-extensions"], release, clean_environment(), True)
    if item["extensionId"].lower() in installed.lower().splitlines():
        raise ValueError("Competing Turtle extension present in isolated profile")
    identity = hashlib.sha256(str(project).casefold().encode("utf-8")).hexdigest()
    reports = expected["reportsRoot"] / identity
    workspaces = expected["workspacesRoot"] / identity
    for path in (reports, workspaces):
        if path.resolve() != path or overlaps(path, project) or overlaps(path, framework):
            raise ValueError(f"Unsafe output path: {path}")
    settings_path = project / ".vscode/settings.json"
    if settings_path.resolve() != settings_path:
        raise ValueError("Redirected project settings path")
    existing = settings_object(settings_path)
    managed = {"ddta.python": record["python"], "ddta.externalServer": str(binary),
               "ddta.externalRoot": str(workspaces), "ddta.reportRoot": str(reports),
               "ddta.startupCheck": False,
               # VS-DOCS-44: open source tabs without replacing composed preview.
               "markdown.preview.openMarkdownLinks": "inEditor"}
    desired = existing | managed
    launch = command + ["--new-window", "--extensionDevelopmentPath=" + record["extension"], str(project)]
    result = {"project": str(project), "release": str(release), "settings": managed,
              "settingsChangeRequired": desired != existing, "command": launch}
    if not check_only:
        for path in (reports, workspaces):
            path.mkdir(exist_ok=True)
        if desired != existing:
            settings_path.parent.mkdir(exist_ok=True)
            publish_json(settings_path, desired)
        run(launch, release, clean_environment())
    return result


def main() -> int:
    """Expose the launcher contract to the PowerShell wrapper."""
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("framework-root", "install-root", "project-root"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    try:
        result = prepare(args.framework_root, args.install_root, args.project_root, args.check_only)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        print(f"DDTA PROJECT OPEN FAILED: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    print("DDTA PROJECT CHECK: PASS" if args.check_only else "DDTA PROJECT LAUNCH: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
