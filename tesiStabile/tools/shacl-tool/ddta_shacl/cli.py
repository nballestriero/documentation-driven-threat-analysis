"""Command line for independent extraction and verification."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

from rdflib import Graph
from rdflib.compare import to_canonical_graph

from .extractor import Source, extract
from .rule_tester import load_cases, run_cases
from .standard_validator import SH, inspect
from .runtime import execute_native, native_results


def main(argv: list[str] | None = None) -> int:
    """Run an explicit read-only source selection; write only requested report.

    Args:
        argv: CLI arguments, or None for process arguments.
    Returns:
        0 on success, 1 on nonconformity/incomplete verification, 2 on input error.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("extract", "check", "test", "export", "validate"))
    parser.add_argument("--source", action="append", required=True, metavar="MODULE=PATH")
    parser.add_argument("--vocabulary", action="append", default=[], type=Path)
    parser.add_argument("--static-only", action="store_true", help="Partial audit: omit Meta-SHACL; cannot certify rules")
    parser.add_argument("--cases", type=Path)
    parser.add_argument("--data", action="append", default=[], type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        sources = []
        for value in args.source:
            module, path = value.split("=", 1)
            sources.append(Source(module, Path(path)))
        if args.mode in {"export", "validate"}:
            if not args.vocabulary or args.static_only or not args.output:
                raise ValueError("export/validate require --vocabulary, --output and full verification")
            if (args.mode == "validate") != bool(args.data):
                raise ValueError("Only validate requires --data")
        elif args.data:
            raise ValueError("--data is only valid for validate")
        blocks = extract(sources)
        payload = {"schemaVersion": 1, "sources": [{"module": s.module, "path": str(s.path.resolve())} for s in sources], "blocks": [{**asdict(b), "sourceType": "legacy-validation-rule" if b.info == "yaml ontology-validation" else "validation-rule"} for b in blocks]}
        code = 0
        if args.mode != "extract":
            vocabulary = Graph() if args.vocabulary else None
            for path in args.vocabulary:
                vocabulary.parse(path, format="turtle")
            inspection = inspect(blocks, vocabulary, meta=not args.static_only)
            payload.update(rules=[{"iri": r.iri, "constraint": r.constraint,
                                  "module": r.block.module, "document": r.block.document,
                                  "startLine": r.block.start_line, "endLine": r.block.end_line,
                                  "blockDigest": r.block.digest, "targets": r.targets,
                                  "paths": r.paths, "messages": r.messages, "severity": r.severity,
                                  "queries": r.queries, "sourceType": "validation-rule"} for r in inspection.rules],
                           issues=[asdict(i) for i in inspection.issues],
                           metaStatus=inspection.meta_status, vocabularyStatus=inspection.vocabulary_status,
                           status="passed" if inspection.ok else "nonconformant" if inspection.issues else "incomplete")
            code = 0 if inspection.ok else 1
            if args.mode in {"export", "validate"} and inspection.ok:
                destination = args.output.resolve()
                protected = [Path(b.document).resolve() for b in blocks]
                protected.extend(p.resolve() for p in [*args.vocabulary, *args.data])
                if (destination.suffix.lower() != ".ttl" or destination.exists()
                        or destination in protected or any(
                            source.path.is_dir() and destination.is_relative_to(source.path.resolve())
                            for source in sources)):
                    raise ValueError("RDF output must be a new separate .ttl file")
                graph = inspection.graph
                if args.mode == "validate":
                    project = Graph()
                    for path in args.data:
                        project.parse(path, format="turtle")
                    conforms, graph = execute_native(project, vocabulary, graph)
                    # Standalone native report: warnings remain visible but non-blocking.
                    blocking = any(graph.value(node, SH.resultSeverity) not in
                                   (SH.Warning, SH.Info) for node in native_results(graph))
                    code = int(blocking)
                    print(f"Native SHACL conforms={conforms}; blocking={blocking}")
                # Canonical N-Triples is a valid Turtle subset; no blank-node collisions.
                text = "".join(sorted(" ".join(term.n3() for term in triple) + " .\n"
                                      for triple in to_canonical_graph(graph)))
                destination.parent.mkdir(parents=True, exist_ok=True)
                with destination.open("x", encoding="utf-8", newline="\n") as stream:
                    stream.write(text)
                print(f"RDF output: {destination}")
                return code
            if args.mode in {"export", "validate"}:
                print(json.dumps(payload, indent=2, ensure_ascii=False))
                return 1
            if args.mode == "test":
                if args.cases is None or vocabulary is None:
                    raise ValueError("test requires --cases and --vocabulary")
                if inspection.ok:
                    tested = run_cases(inspection, vocabulary, load_cases(args.cases))
                    payload["dynamic"] = tested
                    code = 0 if tested["status"] == "passed" else 1
                else:
                    payload["dynamic"] = {"status": "not-run", "reason": "Static verification incomplete or failed"}
        data = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
        if args.output:
            destination = args.output.resolve()
            protected = [Path(b.document).resolve() for b in blocks] + [p.resolve() for p in args.vocabulary]
            if args.cases:
                protected.append(args.cases.resolve())
            if destination.suffix.lower() != ".json" or destination in protected:
                raise ValueError("Report must be a separate .json file")
            for source in sources:
                location = source.path.resolve()
                if location.is_dir() and destination.is_relative_to(location):
                    raise ValueError("Report cannot be written in a source directory")
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(data, encoding="utf-8")
            print(f"Report: {destination}; blocks={len(blocks)}; status={payload.get('status', 'extracted')}")
        else:
            print(data, end="")
        return code
    except (OSError, ValueError) as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
