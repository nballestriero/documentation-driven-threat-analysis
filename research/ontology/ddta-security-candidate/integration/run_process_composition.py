"""CLI for independent structural PROCESS analysis of an asserted TTL file."""
from argparse import ArgumentParser
from dataclasses import asdict
import json
from pathlib import Path
import sys

from rdflib import Graph, URIRef

sys.path.insert(0, str(Path(__file__).resolve().parent / 'overlay/tools/common'))
from ddta_process_paths import enumerate_composition, resolve_function_uses


def main() -> None:
    """Print the immutable result as JSON without modifying the model."""
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('model', type=Path)
    parser.add_argument('--process', required=True)
    parser.add_argument('--function-uses', action='store_true',
                        help='Include declared function interfaces at each call site')
    args = parser.parse_args()
    graph = Graph().parse(args.model, format='turtle')
    result = enumerate_composition(graph, URIRef(args.process))
    output = asdict(result)
    if args.function_uses:
        for analysis, record in zip(result.processes, output['processes']):
            for path, path_record in zip(analysis.paths, record['paths']):
                path_record['functionUses'] = [asdict(use) for use in
                                              resolve_function_uses(graph, path)]
    print(json.dumps(output, ensure_ascii=True, indent=2))


if __name__ == '__main__':
    main()
