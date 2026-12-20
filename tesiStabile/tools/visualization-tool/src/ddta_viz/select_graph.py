"""CLI adapter for shared, local RDF assertion selection (VIS-SEL02)."""
from __future__ import annotations

import argparse
from pathlib import Path

from ddta_rdf import materialize_graph, select_triples
from rdflib import Graph

from .common import load_graph, write_graph


def select_subgraph(
    ttl_inputs: list[Path], query: Path | None, out: Path,
) -> Graph:
    """Materialize only the assertions selected by a local CONSTRUCT.

    Args:
        ttl_inputs: Turtle files to merge using the existing acquisition.
        query: Explicit local CONSTRUCT file; None preserves the whole graph.
        out: Destination of the selected Turtle.

    Returns:
        The graph that the historical projection stage will consume.

    Raises:
        RdfQueryError: Invalid query or a result outside the input assertions.

    Notes:
        Query evaluation is delegated to the common RDF service. This
        adapter retains namespace bindings for existing graphical labels.
    """
    graph = load_graph(ttl_inputs)
    if query is None:
        selected = graph
    else:
        triples = select_triples(
            frozenset(graph), query.read_text(encoding="utf-8-sig"),
        )
        selected = materialize_graph(triples)
        for prefix, namespace in graph.namespaces():
            selected.bind(prefix, namespace, override=True, replace=True)
    write_graph(selected, out)
    return selected


def build_arg_parser() -> argparse.ArgumentParser:
    """Define the command-line arguments for this pipeline stage."""
    parser = argparse.ArgumentParser(
        description="Seleziona un sottografo con CONSTRUCT SPARQL locale."
    )
    parser.add_argument("--ttl", nargs="+", type=Path, required=True,
                        help="Uno o più file TTL di ingresso")
    parser.add_argument("--query", type=Path,
                        help="Query locale CONSTRUCT; se omessa, tutto il grafo")
    parser.add_argument("--out", type=Path, required=True,
                        help="TTL del sottografo selezionato")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the CLI adapter with the common RDF query service."""
    args = build_arg_parser().parse_args(argv)
    graph = select_subgraph(args.ttl, args.query, args.out)
    print(f"Triple selezionate: {len(graph)} -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
