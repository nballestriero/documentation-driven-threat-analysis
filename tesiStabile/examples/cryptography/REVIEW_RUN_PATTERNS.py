"""Didactic candidate, read-only SPARQL checks on the baseline fixture."""
import argparse
from pathlib import Path
from rdflib import Graph, Namespace

root = Path(__file__).resolve().parents[2]
p = argparse.ArgumentParser(description=__doc__)
p.add_argument("--knowledge", nargs="+", required=True, type=Path)
a = p.parse_args()
project = Graph().parse(root / "examples/cryptography/EXPERIMENT_INVERSE_FUNCTION_TYPES.ttl", format="turtle")
knowledge = Graph()
for path in a.knowledge:
    knowledge.parse(path, format="turtle")
ddta = Namespace("https://w3id.org/ddta/core#")
crypto = Namespace("https://w3id.org/ddta/cryptography#")
ex = Namespace("https://example.org/ddta/inverse-experiment#")
queries = [(root / x).read_text(encoding="utf-8") for x in (
    "ontologies/patterns/PAT_FUN_01.rq", "ontologies/cryptography/PAT_CRYPTO_01.rq")]
expected = {(ex.EncryptA, ex.DecryptA, ex.MessageA, ex.MessageA1, ex.MessageA2)}
def check(label, g, expected_sets):
    for i, query in enumerate(queries):
        actual = {tuple(row) for row in g.query(query)}
        if actual != expected_sets[i]:
            raise AssertionError((label, i, actual, expected_sets[i]))
        print(f"{label}: pattern {i+1}: {len(actual)} result(s) OK")
base = project + knowledge
check("positive", base, (expected, expected))
no_provenance = project + knowledge
no_provenance.remove((ex.MessageA2, ddta.isDerivedFrom, ex.MessageA1))
check("without provenance", no_provenance, (set(), set()))
no_inverse = project + knowledge
no_inverse.remove((crypto.Decryption, ddta.isInverseFunctionOf, crypto.Encryption))
no_inverse.remove((crypto.Encryption, ddta.isInverseFunctionOf, crypto.Decryption))
check("without inverse assertion", no_inverse, (expected, set()))
