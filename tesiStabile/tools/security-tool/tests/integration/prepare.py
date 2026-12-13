"""Prepare isolated SECURITY integration tests from the current framework."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

# The integration directory is tools/security-tool/tests/integration.
ROOT = Path(__file__).resolve().parents[4]


def copy_framework(framework: Path) -> None:
    """Copy the current framework for tests that edit configuration or sources.

    Args:
        framework: New directory outside the current framework.
    Raises:
        ValueError: Destination exists or is within the source framework.
    Notes:
        SW-REPO-01: no historical implementation or repository is read.
    """
    framework = framework.resolve()
    if framework.exists() or framework.is_relative_to(ROOT):
        raise ValueError('Use a new directory outside the framework')
    shutil.copytree(
        ROOT, framework,
        ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '.git',
                                      'node_modules', '.pytest_cache'))


def prepare(destination: Path) -> Path:
    """Build an isolated framework and project from the current distribution.

    Args:
        destination: New directory outside the framework.
    Returns:
        Path to the example project.
    Raises:
        ValueError: Destination exists or overlaps the framework.
    """
    destination = destination.resolve()
    if destination.exists() or destination.is_relative_to(ROOT):
        raise ValueError('Use a new directory outside the framework')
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
        sources.extend(['--source', str(path)])
    # The generator uses approved status for included records. These converted
    # copies are experiment inputs, not promotion of the source sheets.
    for name in ('core/DDTA_CORE_RESOURCE_TYPE.md', 'security/DDTA_SECURITY.md'):
        path = staging / Path(name).name
        text = (framework / 'ontologies' / name).read_text(encoding='utf-8')
        path.write_text(text.replace('yaml ddta-ontology-candidate', 'yaml ddta-ontology')
                        .replace('status: proposed', 'status: approved'), encoding='utf-8')
        sources.extend(['--source', str(path)])
    subprocess.run([sys.executable, '-B', str(framework / 'tools/ontology-tool/ontology_from_md.py'),
                    *sources, '--generate', '--output-dir', str(project / 'owl')], check=True,
                   capture_output=True, text=True)
    examples = framework / 'examples/security'
    normative = project / 'normative'
    normative.mkdir()
    shutil.copytree(framework / 'ontologies/patterns', normative / 'core-patterns')
    shutil.copytree(examples / 'policies', normative / 'policies')
    shutil.copytree(framework / 'ontologies/security/evaluation',
                    normative / 'security-evaluation')
    shutil.copyfile(framework / 'ontologies/cryptography/CRYPTOGRAPHY_SECURITY.ttl',
                    normative / 'crypto-security.ttl')
    shutil.copyfile(examples / 'CONTEXT_TYPES.ttl',
                    normative / 'context-types.ttl')
    model = project / 'model'
    model.mkdir()
    shutil.copyfile(examples / 'plate-gate/04_BOTH.ttl', model / 'plate.ttl')
    shutil.copyfile(examples / 'policies/BOUNDARIES.ttl', model / 'boundaries.ttl')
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
