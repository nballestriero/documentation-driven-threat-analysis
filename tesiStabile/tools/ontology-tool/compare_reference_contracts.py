"""Command-line adapter for the public contract-comparison API."""
import argparse
import json
from pathlib import Path
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "common"))

from rdflib import Graph, URIRef
from ddta_ontology.reference_comparison import compare


def main() -> None:
    """Load Turtle inputs, invoke the comparator and emit JSON to stdout.

    References:
        RC-API-04, RC-API-06.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True, nargs="+", help="Project Turtle files")
    parser.add_argument("--knowledge", required=True, nargs="+", help="Generated ontology Turtle files")
    parser.add_argument("--function", required=True, help="Full function IRI")
    parser.add_argument("--reference", help="Optional full reference contract IRI")
    parser.add_argument("--mode", choices=["explore", "explicit"], default="explore")
    parser.add_argument("--limit", type=int, default=10000)
    parser.add_argument("--policy", help="Diagnostic policy YAML (default: DDTA-DESIGN)")
    options = parser.parse_args()
    project, knowledge = Graph(), Graph()
    for path in options.project:
        project.parse(path, format="turtle")
    for path in options.knowledge:
        knowledge.parse(path, format="turtle")
    result = compare(
        project, knowledge, URIRef(options.function), mode=options.mode,
        reference=options.reference, limit=options.limit, policy=options.policy,
    )
    print(json.dumps(result, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
