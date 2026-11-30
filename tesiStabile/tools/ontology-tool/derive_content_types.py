"""DDTA pilot: domain-independent derivation of direct output content types.
The authored graph is read-only. The vocabulary and system are separate inputs.
No security assessment or recursive coverage is inferred here.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
from rdflib import Graph, Namespace, RDF, RDFS, URIRef
from rdflib.compare import to_canonical_graph

D = Namespace('https://w3id.org/ddta/core#')
RULE = 'R-CORE-FUNCTION-OUTPUT-01'


def derive(source: Graph, vocabulary: Graph):
    """Return (projection-ready system graph, new facts, evidence)."""
    def typed(graph, resource, expected):
        if not isinstance(resource, URIRef):
            return False
        todo = list(graph.objects(resource, RDF.type)); seen = set()
        while todo:
            kind = todo.pop()
            if kind == expected:
                return True
            if kind not in seen:
                seen.add(kind)
                todo.extend(vocabulary.objects(kind, RDFS.subClassOf))
                todo.extend(source.objects(kind, RDFS.subClassOf))
        return False

    result, facts = Graph(), Graph()
    for graph in (result, facts):
        for prefix, namespace in list(vocabulary.namespaces()) + list(source.namespaces()):
            graph.bind(prefix, namespace)
    for triple in source:
        result.add(triple)
    evidence = []
    for f, ft in sorted(source.subject_objects(D.hasFunctionType), key=lambda v: tuple(map(str, v))):
        if not typed(source, f, D.Function):
            raise ValueError(f'Invalid Function subject: {f}')
        if not typed(vocabulary, ft, D.FunctionType):
            raise ValueError(f'FunctionType not declared in selected vocabulary: {ft}')
        result.add((ft, RDF.type, D.FunctionType))
        for ct in sorted(vocabulary.objects(ft, D.producesContentType), key=str):
            if not typed(vocabulary, ct, D.ContentType):
                raise ValueError(f'Invalid ContentType in vocabulary: {ct}')
            for contract in sorted(source.objects(f, D.hasOutputContract), key=str):
                if not typed(source, contract, D.Contract):
                    raise ValueError(f'Invalid output Contract: {contract}')
                for e in sorted(source.objects(contract, D.hasContractElement), key=str):
                    if not typed(source, e, D.ContractElement):
                        raise ValueError(f'Invalid direct ContractElement: {e}')
                    triple = (e, D.hasContentType, ct)
                    result.add((ct, RDF.type, D.ContentType))
                    result.add(triple)
                    if triple not in source:
                        facts.add(triple)
                    evidence.append({'rule': RULE, 'function': str(f), 'functionType': str(ft),
                                     'contract': str(contract), 'element': str(e),
                                     'contentType': str(ct), 'alreadyDeclared': triple in source})
    # Resolve explicitly authored ContentType references as well, without including
    # the complete schema or unused vocabulary individuals in the system view.
    for ct in set(source.objects(None, D.hasContentType)):
        if typed(vocabulary, ct, D.ContentType):
            result.add((ct, RDF.type, D.ContentType))
    return result, facts, evidence


def stable_ttl(graph):
    # Prefix-free, canonical Turtle-compatible N-Triples body. Prefix declarations
    # retained for QName display by the existing renderer when reloading the file.
    iris = {str(t) for triple in graph for t in triple if isinstance(t, URIRef)}
    prefixes = sorted((p, str(n)) for p, n in graph.namespaces() if p is not None and any(t.startswith(str(n)) for t in iris))
    body = to_canonical_graph(graph).serialize(format='nt')
    return ''.join(f'@prefix {p}: <{n}> .\n' for p,n in prefixes if p is not None) + '\n' + '\n'.join(sorted(x for x in body.splitlines() if x.strip())) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path)
    parser.add_argument('--vocabulary', required=True, action='append', type=Path)
    parser.add_argument('--out-dir', required=True, type=Path)
    args = parser.parse_args(argv)
    source = Graph().parse(args.source, format='turtle')
    vocabulary = Graph()
    for path in args.vocabulary:
        vocabulary.parse(path, format='turtle')
    result, facts, evidence = derive(source, vocabulary)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    files = {'system_enriched.ttl': stable_ttl(result), 'derived_content_types.ttl': stable_ttl(facts),
             'derivation.json': json.dumps({'rule': RULE, 'newFacts': len(facts), 'evidence': evidence}, indent=2, ensure_ascii=False)+'\n'}
    inputs = {p.resolve() for p in [args.source, *args.vocabulary]}
    if any((args.out_dir / name).resolve() in inputs for name in files):
        parser.error('Output must not overwrite an input file')
    for name, text in files.items():
        (args.out_dir / name).write_text(text, encoding='utf-8')
    print(f'DERIVATION OK: {len(facts)} new facts; {len(evidence)} evidence paths')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
