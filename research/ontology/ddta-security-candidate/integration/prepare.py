"""Prepare a disposable SECURITY integration workspace; no stable installation."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'baseline/tesiStabile'


def copy_framework(framework: Path) -> None:
    """Assemble the current framework from the frozen baseline and overlay.

    Args:
        framework: New directory outside the source package.
    """
    shutil.copytree(BASE, framework,
                    ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    shutil.copytree(ROOT / 'integration/overlay', framework, dirs_exist_ok=True)


def prepare(destination: Path) -> Path:
    """Build a candidate framework and project from the frozen review sources.

    Args:
        destination: New directory outside the review package.
    Returns:
        Path to the example project.
    Raises:
        ValueError: Destination exists or overlaps the package.
    """
    destination = destination.resolve()
    if destination.exists() or destination.is_relative_to(ROOT):
        raise ValueError('Use a new directory outside the review package')
    framework = destination / 'framework/tesiStabile'
    copy_framework(framework)
    project = destination / 'project'
    project.mkdir()
    staging = destination / 'candidate-sheets'
    staging.mkdir()
    sources = []
    for path in sorted((framework / 'ontologies').rglob('*.md')):
        if '```yaml ddta-ontology\n' not in path.read_text(encoding='utf-8'):
            continue
        if path.name == 'DDTA_DATA.md':
            path = ROOT / 'ontologies/data/DDTA_DATA.md'
        sources.extend(['--source', str(path)])
    # The generator uses approved status for included records. These converted
    # copies are experiment inputs, not promotion of the source sheets.
    for name in ('core/DDTA_CORE_RESOURCE_TYPE.md', 'security/DDTA_SECURITY.md'):
        path = staging / Path(name).name
        text = (ROOT / 'ontologies' / name).read_text(encoding='utf-8')
        path.write_text(text.replace('yaml ddta-ontology-candidate', 'yaml ddta-ontology')
                        .replace('status: proposed', 'status: approved'), encoding='utf-8')
        sources.extend(['--source', str(path)])
    subprocess.run([sys.executable, '-B', str(framework / 'tools/ontology-tool/ontology_from_md.py'),
                    *sources, '--generate', '--output-dir', str(project / 'owl')], check=True,
                   capture_output=True, text=True)
    normative = project / 'normative'
    normative.mkdir()
    shutil.copytree(framework / 'ontologies/patterns', normative / 'core-patterns')
    shutil.copytree(ROOT / 'examples/policies', normative / 'policies')
    shutil.copytree(ROOT / 'ontologies/security/evaluation',
                    normative / 'security-evaluation')
    shutil.copyfile(ROOT / 'ontologies/cryptography/CRYPTOGRAPHY_SECURITY.ttl',
                    normative / 'crypto-security.ttl')
    shutil.copyfile(ROOT / 'examples/CONTEXT_TYPES.ttl', normative / 'context-types.ttl')
    model = project / 'model'
    model.mkdir()
    shutil.copyfile(ROOT / 'examples/plate-gate/04_BOTH.ttl', model / 'plate.ttl')
    shutil.copyfile(ROOT / 'examples/policies/BOUNDARIES.ttl', model / 'boundaries.ttl')
    modules = {path.stem: f'owl/{path.name}' for path in sorted((project / 'owl').glob('*.ttl'))}
    config = {
        'project': 'security-integration-candidate',
        'frameworkRoot': str(framework),
        'model': ['model/*.ttl'], 'knowledge': [],
        'ontologyModules': modules, 'activeModules': sorted(modules),
        'moduleKnowledge': {'security': ['normative/crypto-security.ttl',
                                         'normative/context-types.ttl']},
        'patterns': {'experimental': True, 'moduleSources': {'core': [
            'normative/core-patterns/DDTA_COMMUNICATION_PATTERNS.md',
            'normative/policies/DDTA_POLICY_PATTERNS.md']}},
        'security': {'policySources': ['normative/policies/POLICIES.yaml',
                                       'normative/policies/LONG_PATH.yaml'],
                     'semanticsManifest': 'normative/security-evaluation/manifest.yaml'},
    }
    profile = {'engines': [{'id': 'contracts', 'options': {'mode': 'explore'}},
                           {'id': 'patterns', 'options': {'inference': 'rdfs-chain'}},
                           {'id': 'vocabulary', 'options': {'controlledNamespaces': [
                               'https://w3id.org/ddta/core#', 'https://w3id.org/ddta/security#']}}]}
    for name, value in [('ddta-project.yaml', config), ('analysis-profile.yaml', profile)]:
        (project / name).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    return project


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    print(prepare(parser.parse_args().destination))
