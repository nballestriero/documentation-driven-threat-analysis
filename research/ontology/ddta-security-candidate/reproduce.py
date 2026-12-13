"""Reconstruct the validated candidate outside the repository.

The baseline and the common overlay are recovered without storing a second
copy in Git. See reproduction_manifest.json and FUNCTIONAL_PATHS_README.md.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parent


def digest(data: bytes) -> str:
    """Return the SHA-256 digest of exact bytes."""
    return hashlib.sha256(data).hexdigest()


def git(repo: Path, *args: str) -> bytes:
    """Execute a read-only Git command and return its stdout."""
    result = subprocess.run(
        ['git', '-C', str(repo), *args], check=True, capture_output=True
    )
    return result.stdout


def validate_repo(repo: Path) -> Path:
    """Require the actual root of the local TESI repository."""
    repo = repo.resolve()
    actual = Path(git(repo, 'rev-parse', '--show-toplevel').decode().strip())
    if actual.resolve() != repo:
        raise ValueError(f'Use repository root: {actual}')
    return repo


def exact_bytes(data: bytes, expected: str, name: str) -> bytes:
    """Recover exact verified bytes, allowing only provable EOL conversion.

    Git archives and Windows checkouts may use different line endings. A
    conversion is accepted only if its SHA-256 equals the frozen source.
    No whitespace or semantic normalization is performed.
    """
    if digest(data) == expected:
        return data
    try:
        text = data.decode('utf-8')
    except UnicodeDecodeError as exc:
        raise ValueError(f'Hash mismatch: {name}') from exc
    if '\x00' not in text:
        lf = text.replace('\r\n', '\n')
        for variant in (lf, lf.replace('\n', '\r\n')):
            candidate = variant.encode('utf-8')
            if digest(candidate) == expected:
                return candidate
    raise ValueError(f'Hash mismatch: {name}')


def load_manifest(root: Path = ROOT) -> dict:
    """Read the versioned reproduction manifest."""
    return json.loads((root / 'reproduction_manifest.json').read_text('utf-8'))


def restore_baseline_file(
    data: bytes, expected: str, name: str, repairs: dict[str, str]
) -> bytes:
    """Recover verified source bytes, including three documented EOF repairs.

    A repair is permitted only for a named baseline file with the exact
    observed Git blob SHA-256. The reconstructed bytes must also match
    the original frozen baseline SHA-256. No checkout file is modified.
    """
    try:
        return exact_bytes(data, expected, name)
    except ValueError:
        if name not in repairs:
            raise
        # Git archive may apply checkout EOL attributes. Recover the
        # exact recorded Git blob before applying the EOF repair.
        data = exact_bytes(data, repairs[name], name)
        if not data.endswith(b"\n"):
            raise ValueError(f"Missing expected final newline: {name}")
        lf = data.replace(b"\r\n", b"\n") + b"\n"
        for candidate in (lf, lf.replace(b"\n", b"\r\n")):
            if digest(candidate) == expected:
                return candidate
        raise ValueError(f"EOF repair hash mismatch: {name}")


def read_baseline(repo: Path, manifest: dict) -> dict[str, bytes]:
    """Recover the pinned baseline and check all paths and SHA-256 hashes."""
    ref = manifest['baselineCommit']
    commit = git(repo, 'rev-parse', '--verify', f'{ref}^{{commit}}').decode().strip()
    expected = manifest['baselineFiles']
    archive = git(repo, 'archive', '--format=zip', commit, '--', 'tesiStabile')
    with zipfile.ZipFile(io.BytesIO(archive)) as source:
        names = {entry.filename for entry in source.infolist() if not entry.is_dir()}
        missing = sorted(set(expected) - names)
        extra = sorted(names - set(expected))
        if missing or extra:
            raise ValueError(
                f'Baseline tree differs at {commit}: missing={missing}, extra={extra}'
            )
        restored: dict[str, bytes] = {}
        errors: list[str] = []
        for name, sha in expected.items():
            try:
                restored[name] = restore_baseline_file(
                    source.read(name), sha, name,
                    manifest.get("baselineTrailingBlankLineRepairs", {}),
                )
            except ValueError as exc:
                errors.append(str(exc))
        if errors:
            raise ValueError('\n'.join(errors))
    print(f'BASELINE OK: {len(restored)} exact SHA-256 matches ({commit})', flush=True)
    return restored


def read_common(repo: Path, manifest: dict, ref: str | None = None) -> dict[str, bytes]:
    """Recover the common overlay from the worktree or a selected Git ref."""
    restored = {}
    for name, expected in manifest['commonOverlayFiles'].items():
        path = f'tesiStabile/{name}'
        data = git(repo, 'show', f'{ref}:{path}') if ref else (repo / path).read_bytes()
        restored[name] = exact_bytes(data, expected, path)
    print(f'COMMON OK: {len(restored)} exact SHA-256 matches', flush=True)
    return restored


def copy_historical_sources(destination: Path, source_zip: Path, manifest: dict) -> None:
    """Recover optional external/reference files from the exact original ZIP."""
    if digest(source_zip.read_bytes()) != manifest['sourceSha256']:
        raise ValueError('Historical source ZIP SHA-256 does not match R1')
    prefix = 'DDTA_FUNCTIONAL_PATHS_R1/'
    with zipfile.ZipFile(source_zip) as archive:
        for entry in archive.infolist():
            if entry.is_dir() or not entry.filename.startswith(prefix):
                continue
            name = entry.filename[len(prefix):]
            if not name.startswith(('external/', 'reference/')):
                continue
            path = destination / name
            if not path.resolve().is_relative_to(destination):
                raise ValueError(f'Invalid historical source path: {name}')
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(archive.read(entry))


def materialize(
    repo: Path,
    destination: Path,
    common_ref: str | None = None,
    source_zip: Path | None = None,
) -> Path:
    """Build the original test layout outside TESI, leaving it untouched.

    Args:
        repo: Local TESI repository root.
        destination: New directory outside TESI and the candidate sources.
        common_ref: Optional commit containing the frozen common files.
        source_zip: Optional original ZIP for historical external reviews.
    Returns:
        The reconstructed candidate directory.
    Raises:
        ValueError: A path or verification precondition fails.
    """
    repo = validate_repo(repo)
    destination = destination.resolve()
    if destination.exists() or destination.is_relative_to(repo) or destination.is_relative_to(ROOT):
        raise ValueError('Use a new destination outside TESI and candidate sources')
    manifest = load_manifest()
    baseline = read_baseline(repo, manifest)
    common = read_common(repo, manifest, common_ref)
    shutil.copytree(
        ROOT, destination,
        ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '.git'),
    )
    for prefix, files in ((destination / 'baseline', baseline),
                          (destination / 'integration/overlay', common)):
        for name, data in files.items():
            path = prefix / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    if source_zip is not None:
        copy_historical_sources(destination, source_zip, manifest)
    print(f'RECONSTRUCTED: {destination}', flush=True)
    return destination


def run_tests(destination: Path) -> int:
    """Execute integration suites separately, retaining the original tests."""
    count = 0
    suites = sorted((destination / 'integration').glob('test_*.py'))
    for suite in suites:
        print(f'\n=== {suite.name} ===', flush=True)
        result = subprocess.run(
            [sys.executable, '-B', str(suite)], cwd=destination,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
            encoding='utf-8', errors='replace', check=False,
        )
        print(result.stdout, end='', flush=True)
        if result.returncode:
            return result.returncode
        match = re.search(r'Ran (\d+) tests? in ', result.stdout)
        if match is None:
            raise ValueError(f'Test count unavailable: {suite.name}')
        count += int(match.group(1))
    print(f'TOTAL: {count} tests passed in {len(suites)} suites', flush=True)
    return 0


def main() -> int:
    """Parse command line and reconstruct or test the candidate."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo-root', required=True, type=Path)
    parser.add_argument('--destination', required=True, type=Path)
    parser.add_argument('--common-ref')
    parser.add_argument('--source-zip', type=Path)
    parser.add_argument('--run-tests', action='store_true')
    args = parser.parse_args()
    try:
        dest = materialize(args.repo_root, args.destination, args.common_ref, args.source_zip)
        return run_tests(dest) if args.run_tests else 0
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f'ERROR: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
