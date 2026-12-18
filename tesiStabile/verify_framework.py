"""Verify the current DDTA distribution without historical archives."""
from __future__ import annotations

import argparse
import importlib.util
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
TOOLS = ROOT / 'tools'
SUITES = (
    ('common', 'ddta_markdown/tests/functional'),
    ('common', 'ddta_rdf/tests'),
    ('documentation-tool', 'tests'),
    ('diagnostic-tool', 'tests'),
    ('ontology-tool', 'tests'),
    ('vocabulary-tool', 'tests'),
    ('shacl-tool', 'tests'),
    ('pattern-tool', 'tests'),
    ('vscode-tool', 'tests'),
    ('visualization-tool', 'tests'),
    ('visualization-tool', 'tests/process'),
    ('security-tool', 'tests/integration'),
)
# These tests use distinct temporary frameworks and module import caches.
FILE_ISOLATED_SUITES = frozenset({('security-tool', 'tests/integration')})
IMPORT_ROOTS = (
    'vscode-tool/server', 'common', 'ontology-tool', 'diagnostic-tool',
    'documentation-tool',
    'vocabulary-tool', 'shacl-tool', 'pattern-tool', 'visualization-tool/src',
    'security-tool',
)
DEPENDENCIES = ('rdflib', 'yaml', 'markdown_it', 'pyparsing', 'jsonschema',
                'pyshacl', 'owlrl')


def environment() -> dict[str, str]:
    """Use only this distribution's module paths for test subprocesses."""
    env = os.environ.copy()
    env['PYTHONPATH'] = os.pathsep.join(str(TOOLS / name) for name in IMPORT_ROOTS)
    env['DDTA_ONTOLOGY_TOOL'] = str(TOOLS / 'ontology-tool')
    env['PYTHONDONTWRITEBYTECODE'] = '1'
    return env


def main() -> int:
    """Check dependencies and run all current unit/integration suites.

    Returns:
        Zero when all selected suites pass with required dependencies; one
        on failures; two on an incomplete local check.
    References:
        SW-REPO-01, INT-API-05.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--allow-missing', action='store_true',
                        help='Run an explicitly incomplete local check')
    args = parser.parse_args()
    missing = [name for name in DEPENDENCIES if importlib.util.find_spec(name) is None]
    if missing:
        print('Missing dependencies: ' + ', '.join(missing), flush=True)
        if not args.allow_missing:
            return 2
    failures = []
    env = environment()
    for component, directory in SUITES:
        path = TOOLS / component / directory
        print(f'=== {component}/{directory} ===', flush=True)
        if (component, directory) in FILE_ISOLATED_SUITES:
            files = sorted(path.glob('test_*.py'))
            if not files:
                failures.append(f'{component}/{directory}: no test files')
            for file in files:
                print(f'--- {file.name} ---', flush=True)
                result = subprocess.run(
                    [sys.executable, '-B', str(file), '-v'], cwd=ROOT,
                    env=env, check=False)
                if result.returncode:
                    failures.append(f'{component}/{directory}/{file.name}')
        else:
            result = subprocess.run(
                [sys.executable, '-B', '-m', 'unittest', 'discover',
                 '-s', str(path), '-v'], cwd=TOOLS / component,
                env=env, check=False)
            if result.returncode:
                failures.append(f'{component}/{directory}')
    if failures:
        print('FAILED: ' + ', '.join(failures), flush=True)
        return 1
    if missing:
        print('INCOMPLETE: required dependencies missing', flush=True)
        return 2
    print('PASS: standalone automated framework suites (not GUI qualification)',
          flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
