"""Run the native DDTA regression inventory in a disposable candidate (SE-06C.1)."""
from __future__ import annotations

import argparse
import importlib.metadata
import importlib.util
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys

from prepare import prepare


def main() -> int:
    """Record each native suite separately using the existing verifier contract.

    Returns:
        Zero for a complete passing run without skips, one for failures,
        or two for incomplete verification.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--allow-missing', action='store_true')
    args = parser.parse_args()
    project = prepare(args.destination)
    framework = project.parent / 'framework/tesiStabile'
    verifier = runpy.run_path(str(framework / 'verify_framework.py'))
    tools = framework / 'tools'
    missing = [name for name in verifier['DEPENDENCIES']
               if importlib.util.find_spec(name) is None]
    versions = {}
    for name in ('rdflib', 'PyYAML', 'markdown-it-py', 'pyparsing',
                 'jsonschema', 'pyshacl', 'owlrl'):
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            versions[name] = None
    report = {'python': sys.version, 'dependencies': versions,
              'missing': missing, 'suites': [],
              'scope': 'native Python suites; not GUI or extension build'}
    log_dir = project.parent / 'regression-logs'
    log_dir.mkdir()
    if not missing or args.allow_missing:
        env = verifier['environment']()
        for component, directory in verifier['SUITES']:
            name = f'{component}/{directory}'
            print(f'=== {name} ===', flush=True)
            result = subprocess.run(
                [sys.executable, '-B', '-m', 'unittest', 'discover',
                 '-s', str(tools / component / directory), '-v'],
                cwd=tools / component, env=env, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, encoding='utf-8',
                errors='replace', check=False,
            )
            log = log_dir / (name.replace('/', '-') + '.txt')
            log.write_text(result.stdout, encoding='utf-8')
            print(result.stdout, end='', flush=True)
            counts = re.findall(r'^Ran (\d+) tests? in ', result.stdout, re.M)
            skips = re.findall(r'^OK \(.*skipped=(\d+).*\)$', result.stdout, re.M)
            expected = 'expected failures=' in result.stdout
            report['suites'].append({
                'name': name, 'returncode': result.returncode,
                'ran': int(counts[-1]) if counts else None,
                'skipped': int(skips[-1]) if skips else 0,
                'expectedFailures': expected, 'log': log.name,
            })
    failed = any(row['returncode'] for row in report['suites'])
    incomplete = (bool(missing) or len(report['suites']) != len(verifier['SUITES'])
                  or any(not row['ran'] or row['skipped'] or row['expectedFailures']
                         for row in report['suites']))
    report['status'] = 'failed' if failed else 'incomplete' if incomplete else 'passed'
    (log_dir / 'summary.json').write_text(
        json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2), flush=True)
    return 1 if failed else 2 if incomplete else 0


if __name__ == '__main__':
    raise SystemExit(main())
