"""Console demonstration of ontology-driven editing (VS-EDIT-01–04)."""
import argparse
import json
from dataclasses import asdict
from pathlib import Path

from rdflib import Graph

from .editing import EditingService
from .workspace import ProjectConfig, ProjectIndex


def main() -> int:
    """Print completion and hover examples without editing source files.

    Returns:
        Zero after the demonstration; invalid inputs raise an explicit error.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', required=True, type=Path)
    parser.add_argument('--schema', required=True, type=Path, action='append')
    args = parser.parse_args()
    index = ProjectIndex(ProjectConfig.load(args.project))
    index.refresh()
    schema = Graph()
    for path in args.schema:
        schema.parse(path, format='turtle')
    service = EditingService(index, schema)
    path = args.project / 'model/functions.ttl'
    prefixes = ('@prefix d: <https://w3id.org/ddta/core#> .\n'
                '@prefix ex: <urn:demo:> .\n')
    examples = [
        ('classes', 'ex:New a d:Fun'),
        ('properties', 'ex:New a d:Function ;\n    d:'),
        ('objects', 'ex:New a d:Function ; d:hasOutputContract ex:'),
    ]
    for label, statement in examples:
        text = prefixes + statement
        print(f'\n=== {label} ===\n{statement}')
        print(json.dumps([asdict(item) for item in service.complete(
            path, text, len(text))], ensure_ascii=True, indent=2))
    text = prefixes + 'ex:New a d:Function ; d:hasInputContract ex:'
    print('\n=== hover ===')
    print(json.dumps(service.hover(text, text.index('hasInputContract') + 2),
                     ensure_ascii=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
