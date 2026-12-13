"""Run the existing VS Code Tool tests in a disposable candidate framework."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from prepare import prepare


def main() -> int:
    """Set the same explicit import paths expected by the original suite."""
    with tempfile.TemporaryDirectory() as directory:
        project = prepare(Path(directory) / 'candidate')
        tools = project.parent / 'framework/tesiStabile/tools'
        paths = ('vscode-tool/server', 'common', 'vocabulary-tool',
                 'diagnostic-tool', 'ontology-tool', 'pattern-tool',
                 'shacl-tool', 'security-tool')
        env = os.environ.copy()
        env['PYTHONPATH'] = os.pathsep.join(str(tools / path) for path in paths)
        env['DDTA_ONTOLOGY_TOOL'] = str(tools / 'ontology-tool')
        return subprocess.run([sys.executable, '-m', 'unittest', 'discover',
                               '-s', 'tests', '-v'], cwd=tools / 'vscode-tool',
                              env=env, check=False).returncode


if __name__ == '__main__':
    raise SystemExit(main())
