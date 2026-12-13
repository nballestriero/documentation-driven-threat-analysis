"""Prepare a disposable final integration trial using the existing framework."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys

from prepare import ROOT, prepare


def configure_trial(project: Path, framework: Path, *, protected: bool = False) -> None:
    """Select all registered DDTA engines and isolated demonstration shapes.

    Args:
        project: Disposable project produced by prepare(), not a source tree.
        framework: Isolated framework produced by the same preparation.
        protected: Start with the protected plate model rather than plaintext.

    Notes:
        Uses existing profile and SHACL configuration contracts (SH-INT-01,
        INT-API-04). The SHACL demo is not normative CORE qualification.
        The intentionally invalid measurement is independent of SECURITY.
    """
    config_path = project / 'ddta-project.yaml'
    profile_path = project / 'analysis-profile.yaml'
    config = json.loads(config_path.read_text(encoding='utf-8'))
    demo = framework / 'tools/shacl-tool/examples/demo'
    shutil.copyfile(demo / 'vocabulary.ttl', project / 'owl/demo.ttl')
    shutil.copyfile(demo / 'DEMO.md', project / 'normative/DEMO.md')
    config['ontologyModules']['demo'] = 'owl/demo.ttl'
    config['activeModules'].append('demo')
    config['shacl'] = {'mode': 'candidate', 'generate': False,
                       'moduleSources': {'demo': ['normative/DEMO.md']}}
    config_path.write_text(json.dumps(config, indent=2) + '\n', encoding='utf-8')
    profile = json.loads(profile_path.read_text(encoding='utf-8'))
    profile['engines'].extend([{'id': 'security', 'enabled': True, 'timeout': 60},
                               {'id': 'shacl', 'enabled': True, 'timeout': 90}])
    for row in profile['engines']:
        row.setdefault('timeout', 60)
        row.setdefault('enabled', True)
    profile_path.write_text(json.dumps(profile, indent=2) + '\n', encoding='utf-8')
    model = project / 'model'
    (model / 'shacl-probe.ttl').write_text(
        '@prefix demo: <urn:demo:> .\n'
        'demo:InvalidMeasurement a demo:Measurement ; demo:amount -1 .\n',
        encoding='utf-8')
    fixtures = ROOT / 'examples/security/plate-gate'
    shutil.copyfile(fixtures / ('04_BOTH.ttl' if protected else '01_PLAIN.ttl'),
                    model / 'plate.ttl')
    # These are reference texts outside the project's model glob. They are
    # not imported into the assertive model during the editor trial.
    reference = project.parent / 'trial-reference'
    reference.mkdir(exist_ok=True)
    shutil.copyfile(fixtures / '01_PLAIN.ttl', reference / '01_PLAIN.ttl')
    shutil.copyfile(fixtures / '04_BOTH.ttl', reference / '04_BOTH.ttl')


def main() -> None:
    """Build a clean test project and print paths for the VS Code collaudo."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path)
    project = prepare(parser.parse_args().destination)
    framework = project.parent / 'framework/tesiStabile'
    configure_trial(project, framework)
    settings = project / '.vscode'
    settings.mkdir()
    (settings / 'settings.json').write_text(json.dumps({
        'ddta.reportRoot': str(project.parent / 'editor-reports'),
        'ddta.python': sys.executable,
        'ddta.startupCheck': False,
    }, indent=2) + '\n', encoding='utf-8')
    print(f'PROJECT: {project}')
    print(f'EXTENSION: {framework / "tools/vscode-tool/extension"}')
    print(f'REFERENCE: {project.parent / "trial-reference"}')
    print(f'REPORTS: {project.parent / "editor-reports"}')


if __name__ == '__main__':
    main()
