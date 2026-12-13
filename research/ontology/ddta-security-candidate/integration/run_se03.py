"""Run descriptive SECURITY evidence analysis in a prepared candidate workspace."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from rdflib import Graph, URIRef


def main() -> None:
    """Analyze one selected TTL fixture and emit JSON without changing sources."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workspace', type=Path, help='Directory created by prepare.py')
    parser.add_argument('model', type=Path, help='Project TTL to analyze')
    parser.add_argument('--policy', help='Optional captured evaluation policy ID')
    parser.add_argument('--process', help='Process IRI for isolated candidate analysis')
    parser.add_argument('--knowledge', type=Path, action='append', default=[],
                        help='Additional explicit specialist TTL (repeatable)')
    args = parser.parse_args()
    root = args.workspace.resolve()
    project = root / 'project'
    tools = root / 'framework/tesiStabile/tools'
    sys.path[:0] = [str(tools / name) for name in (
        'security-tool', 'ontology-tool', 'pattern-tool', 'diagnostic-tool', 'common')]
    from ddta_security.interpreter import analyze
    from ddta_security.semantics import load_semantics

    knowledge = Graph()
    for path in sorted((project / 'owl').glob('*.ttl')):
        knowledge.parse(path)
    for name in ('crypto-security.ttl', 'context-types.ttl'):
        knowledge.parse(project / 'normative' / name)
    for path in args.knowledge:
        knowledge.parse(path)
    snapshot = load_semantics(project / 'normative/security-evaluation/manifest.yaml')
    if args.process:
        from ddta_security.path_analysis import analyze_paths
        result = analyze_paths(Graph().parse(args.model), knowledge, snapshot,
                               URIRef(args.process), policy_id=args.policy)
        print(json.dumps(result, indent=2, ensure_ascii=True))
        return
    result = analyze(Graph().parse(args.model), knowledge, snapshot, policy_id=args.policy)
    print(json.dumps({'payload': result.payload, 'issues': result.issues}, indent=2,
                     ensure_ascii=True))


if __name__ == '__main__':
    main()
