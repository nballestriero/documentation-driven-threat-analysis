"""Verify lossless transfer of RDF terms and source metadata to workers."""
from pathlib import Path
import unittest

from rdflib import BNode, Literal, URIRef
from rdflib.namespace import XSD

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
        snapshot = Snapshot(5, (doc, doc))
        module, restored, options = decode_request(
            encode_request('fixture_engine', snapshot, {'mode': 'explore'}))
        self.assertEqual(restored, snapshot)
        self.assertEqual(module, 'fixture_engine')
        self.assertEqual(options, {'mode': 'explore'})
        self.assertIn('01', {str(o) for _, _, o in restored.documents[0].triples})
