"""Verify lossless transfer of RDF terms and source metadata to workers."""
import json
from pathlib import Path
import unittest

from rdflib import BNode, Literal, URIRef
from rdflib.namespace import XSD

from ddta_workspace.context import AnalysisContext
from ddta_workspace.knowledge import KnowledgeContext
from ddta_vocabulary.api import OntologySource, load_vocabulary
from rdflib import Graph
from ddta_workspace.worker_protocol import decode_request, encode_request
from ddta_workspace.workspace import ExtractedDocument, Snapshot


class WorkerProtocolTests(unittest.TestCase):
    """Check the JSON boundary independently of the subprocess transport."""

    def test_roundtrip(self) -> None:
        """VS-MOD-03, VS-RC-01: preserve literal lexical form and shared identity."""
        subject = BNode('shared')
        predicate = URIRef('urn:example:p')
        triples = frozenset({
            (subject, predicate, Literal('01', datatype=XSD.integer, normalize=False)),
            (subject, predicate, Literal('temperatura è', lang='it')),
            (URIRef('urn:example:s'), predicate, subject),
        })
        doc = ExtractedDocument(Path('model/example.ttl'), 'model', '# è😀', 3, triples)
        snapshot = Snapshot(5, (doc,))
        knowledge = KnowledgeContext.capture(load_vocabulary([
            OntologySource('demo', 'demo.ttl', Graph())]).select_modules(['demo']), snapshot)
        context = AnalysisContext(snapshot, 'project', (doc.path,), True, knowledge)
        wire = encode_request('fixture_engine', context, {'mode': 'explore'})
        request = json.loads(wire)
        self.assertEqual(request['protocolVersion'], 3)
        self.assertEqual(request['knowledge']['artifacts'], [])
        module, restored, options = decode_request(wire)
        self.assertEqual(restored.snapshot, snapshot)
        self.assertEqual(restored.knowledge.revision, knowledge.revision)
        self.assertEqual(module, 'fixture_engine')
        self.assertEqual(options, {'mode': 'explore'})
        self.assertIn('01', {str(o) for _, _, o in restored.snapshot.documents[0].triples})

    def test_invalid_request(self) -> None:
        """INT-API-03: reject unsupported versions and malformed RDF triples."""
        doc = ExtractedDocument(Path("model.ttl"), "model", "", 1, frozenset())
        snapshot = Snapshot(1, (doc,))
        knowledge = KnowledgeContext.capture(load_vocabulary([
            OntologySource('demo', 'demo.ttl', Graph())]), snapshot)
        encoded = encode_request("fixture_engine", AnalysisContext(
            snapshot, 'project', (doc.path,), True, knowledge), {})
        original = json.loads(encoded)
        no_artifacts = dict(original, knowledge=dict(original['knowledge']))
        del no_artifacts['knowledge']['artifacts']
        for bad in (dict(original, protocolVersion=1),
                    dict(original, protocolVersion=2),
                    dict(original, protocolVersion=4),
                    no_artifacts,
                    dict(original, documents=[dict(original["documents"][0],
                                                   triples=[[{"kind": "iri", "value": "urn:s"}]])])):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                decode_request(json.dumps(bad).encode())
