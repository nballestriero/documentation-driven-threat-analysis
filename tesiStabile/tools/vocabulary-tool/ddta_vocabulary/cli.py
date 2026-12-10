"""Standalone local Turtle vocabulary export (VOC-REG-06)."""
import argparse
import json
from pathlib import Path
import sys

from rdflib import Graph
from rdflib.exceptions import ParserError
from .api import OntologySource, load_vocabulary


def main(argv: list[str] | None = None) -> int:
    """Load local files, select modules and exclusively create a JSON report.

    Args:
        argv: CLI arguments, or None for process arguments.
    Returns:
        Zero on success, two on input or output failure.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ontology', action='append', required=True,
                        metavar='MODULE=FILE')
    parser.add_argument('--active', action='append', default=[])
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        sources = []
        for item in args.ontology:
            module, filename = item.split('=', 1)
            path = Path(filename).resolve(strict=True)
            if not path.is_file():
                raise ValueError('Not a local file: ' + filename)
            graph = Graph().parse(path, format='turtle')
            sources.append(OntologySource(module, str(path), graph))
        registry = load_vocabulary(sources).select_modules(args.active)
        report = registry.report()
        payload = json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2)
        with args.output.open('x', encoding='utf-8', newline='\n') as stream:
            stream.write(payload + '\n')
        print(f"Available: {report['availableCount']}; active: {report['activeCount']}")
        return 0
    except (ValueError, OSError, ParserError, SyntaxError) as error:
        print(f'Vocabulary error: {error}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
