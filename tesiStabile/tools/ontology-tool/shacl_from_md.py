"""Extract native SHACL declarations; validate asserted RDF without entailment."""
import argparse
from pathlib import Path
import re
from rdflib import Graph, Namespace, RDF

SH = Namespace("http://www.w3.org/ns/shacl#")

def extract(sources):
    blocks = []
    graph = Graph()
    for source in sources:
        text = Path(source).read_text(encoding="utf-8-sig")
        # Respect fenced blocks: an example containing a marker is not normative.
        fence = None
        payload = []
        normative = False
        for line in text.splitlines():
            if fence is None:
                match = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
                if match:
                    fence = match[1]
                    normative = match[2].strip() == "turtle ddta-shacl"
                    payload = []
            elif re.fullmatch(r" {0,3}" + re.escape(fence[0]) + "{" + str(len(fence)) + r",}\s*", line):
                if normative:
                    block = "\n".join(payload) + "\n"
                    part = Graph().parse(data=block, format="turtle")
                    # No named blank-node labels: independent blocks must not alias.
                    if re.search(r"(?<![\w])_:[A-Za-z0-9]", block):
                        raise ValueError("Use anonymous blank nodes in SHACL blocks")
                    graph += part
                    blocks.append(block)
                fence = None
            elif normative:
                payload.append(line)
        if fence is not None and normative:
            raise ValueError(f"Unclosed SHACL fence: {source}")
    if not blocks:
        raise ValueError("No native SHACL blocks found")
    # Preserve deterministic source ordering and validate the exported graph.
    output = "\n".join(blocks)
    merged = Graph().parse(data=output, format="turtle")
    from rdflib.compare import isomorphic
    if not isomorphic(graph, merged):
        raise ValueError("SHACL block composition changed meaning")
    return output, merged

def validate(data_paths, ontology_paths, shapes):
    from pyshacl import validate as run
    data = Graph()
    for path in [*data_paths, *ontology_paths]:
        data.parse(path, format="turtle")
    conforms, report, _ = run(data, shacl_graph=shapes, inference="none", advanced=False, meta_shacl=True)
    if not isinstance(report, Graph):
        raise RuntimeError(str(report))
    # Keep the standard report unchanged; apply DDTA severity policy separately.
    blocking = [result for result in report.subjects(RDF.type, SH.ValidationResult)
                if report.value(result, SH.resultSeverity) not in (SH.Warning, SH.Info)]
    return conforms, not blocking, report

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source", action="append", required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--data", action="append", default=[])
    p.add_argument("--ontology", action="append", default=[])
    p.add_argument("--report", type=Path)
    args = p.parse_args()
    if args.data and not args.report:
        p.error("--report required with --data")
    text, shapes = extract(args.source)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(text.encode("utf-8"))
    print(f"SHACL exported: {args.output}; {len(shapes)} triples")
    if args.data:
        conforms, ok, report = validate(args.data, args.ontology, shapes)
        args.report.parent.mkdir(parents=True, exist_ok=True)
        report.serialize(destination=str(args.report), format="turtle")
        print(f"SHACL conforms={conforms}; DDTA accepted={ok}")
        return 0 if ok else 1
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
