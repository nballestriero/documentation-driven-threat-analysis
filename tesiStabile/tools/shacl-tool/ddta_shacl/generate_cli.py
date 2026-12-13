"""Standalone CLI for structural generation (GEN-10); no editor dependency."""
import argparse
import json
from pathlib import Path
import sys

from rdflib import Graph
# Direct source-tree invocation shares the same normative YAML service.
if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "common"))

from .structural_generator import OntologySource, generate, load_rules


def main() -> int:
    """Read explicit local Turtle sources and write a separate result directory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ontology', action='append', required=True,
                        metavar='MODULE=TTL')
    parser.add_argument('--rules', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--static-only', action='store_true')
    args = parser.parse_args()
    try:
        sources = []
        for entry in args.ontology:
            module, path = entry.split('=', 1)
            file = Path(path).resolve(strict=True)
            sources.append(OntologySource(module, str(file),
                                          Graph().parse(file, format='turtle')))
        result = generate(sources, load_rules(args.rules), meta=not args.static_only)
        # Never overwrite an existing directory or input file.
        args.output.mkdir(parents=True, exist_ok=False)
        (args.output / 'generated.ttl').write_bytes(result.turtle().encode('utf-8'))
        report = result.report()
        (args.output / 'generation.json').write_text(
            json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + '\n',
            encoding='utf-8')
        print(f"Shapes: {report['shapeCount']}; status: {report['status']}; output: {args.output}")
        return 0 if report['status'] == 'passed' else 2
    except Exception as exc:
        print(f'Generation error: {exc}', file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
