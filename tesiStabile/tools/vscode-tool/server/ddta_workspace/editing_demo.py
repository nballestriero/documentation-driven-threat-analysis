"""Console demonstration of ontology-driven editing (VS-EDIT-01–04)."""
import argparse
import json
from dataclasses import asdict
from pathlib import Path

from .editing import EditingService
from .workspace import ProjectConfig, ProjectIndex
from .context import ContextResolver
from rdflib import Graph


def main() -> int:
    """Print completion and hover examples without editing source files.

    Returns:
        Zero after the demonstration; invalid inputs raise an explicit error.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--project', required=True, type=Path)
    args = parser.parse_args()
    index = ProjectIndex(ProjectConfig.load(args.project))
    index.refresh()
    context = ContextResolver(index).resolve()
    if context.knowledge is None or context.knowledge_error is not None:
        raise ValueError(context.knowledge_error or 'Missing knowledge context')
    service = EditingService(index, Graph())
    service.set_knowledge(context.knowledge)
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
