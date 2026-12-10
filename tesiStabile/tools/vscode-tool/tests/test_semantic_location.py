"""Exercise semantic evidence and positions through the integrated pipeline."""
import json
from hashlib import sha256
import os
from pathlib import Path
import shutil
import tempfile
from time import monotonic, sleep
import unittest
from unittest.mock import patch

from rdflib import Graph, URIRef
from rdflib.compare import isomorphic
from ddta_workspace.lsp_server import Server
from ddta_workspace.positions import offset
from ddta_workspace.source_locator import locate
from ddta_workspace.workspace import TurtleExtractor
from ddta_workspace.analysis import EngineManager, EngineRequest
from ddta_workspace.context import ContextResolver
from ddta_workspace.reports import write_report

ROOT = Path(__file__).resolve().parents[1]
PREFIX = '@prefix d: <https://w3id.org/ddta/core#> .\n@prefix ex: <urn:demo:> .\n'
INVALID = 'DDTA-RC-INVALID-STRUCTURE'
RESULT = URIRef('urn:demo:Result')


class LocationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.project = self.root / 'project'
        shutil.copytree(ROOT / 'examples/contract-project', self.project)
        config = self.project / 'ddta-project.yaml'
        framework = Path(os.environ['DDTA_ONTOLOGY_TOOL']).resolve().parents[1]
        config.write_text(config.read_text().replace('../../../..', json.dumps(str(framework)))
                          .replace('  - model/*.ttl', '  - model/*.ttl\n  - model/authoring.md'), encoding='utf-8')
        self.md = self.project / 'model/authoring.md'
        self.ttl = self.project / 'model/elements.ttl'
        self.knowledge = self.project / 'knowledge/measurement.ttl'
        self.text = '# Test 😀\n\n```turtle\n' + PREFIX + (
            '@prefix alt: <urn:demo:> .\n'
            '# ex:Pressure is not an assertion.\n'
            'ex:Other a d:ContractElement ; d:hasContentType ex:Pressure .\n'
            'ex:Result a d:ContractElement ;\n'
            '    d:hasContentType ex:Temperature ;\n'
            '    d:minOccurs 1 ;\n'
            '    d:maxOccurs alt:Pressure .\n```\n')
        self.md.write_text(self.text, encoding='utf-8')
        self.ttl.unlink()
        schema = self.project / 'schema.ttl'
        schema.write_text(PREFIX, encoding='utf-8')
        with config.open('a', encoding='utf-8') as stream:
            stream.write('\nontologyModules: {core: schema.ttl}\nactiveModules: [core]\n')
        self.server = Server(self.project, self.root/'reports')
        self.addCleanup(self.server.pool.shutdown)
        self.notifications = {}
        self.server.notify = self.notify
        self.versions = {}

    def notify(self, method: str, params: dict) -> None:
        """Record current notifications for the fake editor client."""
        if method == 'textDocument/publishDiagnostics':
            self.notifications[params['uri']] = params

    def edit(self, path: Path, text: str) -> None:
        """Send normal unsaved editor changes with increasing versions."""
        version = self.versions.get(path, 0) + 1
        self.versions[path] = version
        doc = {'uri': path.as_uri(), 'version': version}
        if version == 1:
            self.server.handle('textDocument/didOpen', {'textDocument': dict(doc, text=text)}, None)
        else:
            self.server.handle('textDocument/didChange', {'textDocument': doc,
                'contentChanges': [{'text': text}]}, None)

    def analyze(self) -> dict:
        """Call the genuine subprocess worker and publish current results."""
        result = EngineManager(framework_root=self.server.config.framework_root).analyze(
            ContextResolver(self.server.index, self.server.knowledge), (EngineRequest('contracts'),))
        if self.server.index.snapshot().complete:
            self.assertEqual(result['engines'][0]['status'], 'completed', result)
        self.server.publish(result)
        return result

    def diagnostics(self, path: Path, code: str = INVALID) -> list[dict]:
        """Read the most recent notifications for the selected source."""
        return [d for d in self.notifications.get(path.as_uri(), {}).get('diagnostics', [])
                if d['code'] == code]

    def highlighted(self, path: Path, code: str = INVALID) -> list[str]:
        """Decode the LSP ranges to prove they identify the intended source."""
        text = self.server.index.documents[path].text
        return [text[offset(text, d['range']['start']):offset(text, d['range']['end'])]
                for d in self.diagnostics(path, code)]

    def test_independent_native_diagnostics(self) -> None:
        """INT-API-01–04: registered independent worker, exact spans and clearing."""
        self.edit(self.md, self.text)
        central = [ROOT / "server/ddta_workspace" / name for name in
                   ("analysis.py", "engine_worker.py", "engine_results.py",
                    "lsp_server.py", "source_locator.py")]
        before = {path: sha256(path.read_bytes()).hexdigest() for path in central}
        plugin_dir = self.root / "plugins"
        plugin_dir.mkdir()
        shutil.copyfile(ROOT / "tests/fixture_findings.py", plugin_dir / "new_engine.py")
        manifest = self.root / 'engines.json'
        manifest.write_text(json.dumps({'protocolVersion': 1, 'engines': {
            'contracts': {'module': 'ddta_ontology.contracts_adapter',
                          'importRoots': [str(ROOT.parent / 'ontology-tool')]},
            'native-test': {'module': 'new_engine', 'importRoots': ['plugins']}}}), encoding='utf-8')
        manager = EngineManager(framework_root=self.server.config.framework_root,
                                manifest=manifest)
        resolver = ContextResolver(self.server.index, self.server.knowledge)
        requests = (EngineRequest('contracts'), EngineRequest('native-test'))
        result = manager.analyze(resolver, requests)
        self.assertEqual([e['status'] for e in result['engines']],
                         ['completed', 'completed'], result)
        self.assertEqual(result['engines'][1]['result'],
                         {'kind': 'synthetic'})
        self.server.publish(result)
        self.assertEqual(self.highlighted(self.md), ['alt:Pressure'])
        self.assertEqual(self.highlighted(self.md, 'TEST-NATIVE'), ['d:maxOccurs'])
        self.assertEqual(self.diagnostics(self.md, 'TEST-NATIVE')[0]['severity'], 2)
        report_json, report_md = write_report(result, self.root / 'reports',
                                              (self.project,))
        self.assertEqual(json.loads(report_json.read_text(encoding='utf-8')), result)
        self.assertIn('TEST-NATIVE', report_md.read_text(encoding='utf-8'))
        disabled = manager.analyze(resolver, (requests[0],
                                            EngineRequest('native-test', False)))
        self.server.publish(disabled)
        self.assertFalse(self.diagnostics(self.md, 'TEST-NATIVE'))
        self.assertEqual(self.highlighted(self.md), ['alt:Pressure'])
        failed = manager.analyze(resolver, (requests[0], EngineRequest(
            'native-test', options={'malformed': True})))
        self.assertEqual([e['status'] for e in failed['engines']],
                         ['completed', 'failed'])
        self.assertIn('result', failed['engines'][1])
        self.server.publish(failed)
        self.assertFalse(self.diagnostics(self.md, 'TEST-NATIVE'))
        self.assertEqual(self.highlighted(self.md), ['alt:Pressure'])
        self.edit(self.md, self.text.replace('alt:Pressure .', '1 .'))
        self.server.publish(result)
        self.assertFalse(self.diagnostics(self.md, 'TEST-NATIVE'))
        current = manager.analyze(resolver, requests)
        self.server.publish(current)
        self.assertFalse(self.diagnostics(self.md, 'TEST-NATIVE'))
        self.assertFalse(self.diagnostics(self.md))
        self.assertEqual(before, {path: sha256(path.read_bytes()).hexdigest()
                                  for path in central})

    def test_unsaved_whitespace_and_alias(self) -> None:
        """VS-LOC-01/02/03/04/05: actual worker, exact alias and relocation."""
        self.edit(self.md, self.text)
        before = self.analyze()
        self.assertEqual(self.highlighted(self.md), ['alt:Pressure'])
        old = self.diagnostics(self.md)[0]['range']
        initial = self.server.index.documents[self.md]
        peer = self.server.index.documents[self.knowledge]
        changed = self.text.replace('    d:maxOccurs alt:Pressure', '        d:maxOccurs\n            alt:Pressure')
        self.edit(self.md, changed)
        self.server.publish(before)
        self.assertFalse(self.diagnostics(self.md))
        self.assertEqual(self.server.index.documents[self.md].triples, initial.triples)
        self.assertIs(self.server.index.documents[self.knowledge], peer)
        self.analyze()
        self.assertEqual(self.highlighted(self.md), ['alt:Pressure'])
        self.assertNotEqual(self.diagnostics(self.md)[0]['range'], old)
        self.assertEqual(self.notifications[self.md.as_uri()]['version'], 2)
        self.edit(self.md, changed.replace('alt:Pressure .', '1 .'))
        self.analyze()
        self.assertFalse(self.diagnostics(self.md))
        self.assertEqual(self.md.read_text(encoding='utf-8'), self.text)

    def test_inverted_and_split(self) -> None:
        """VS-LOC-06/07: two conflicting declarations across Markdown and TTL."""
        self.ttl.write_text(PREFIX + 'ex:Result d:maxOccurs 1 .\n', encoding='utf-8')
        self.server.index.refresh()
        self.edit(self.md, self.text.replace('    d:minOccurs 1 ;\n    d:maxOccurs alt:Pressure .',
                                             '    d:minOccurs 3 .'))
        self.analyze()
        self.assertEqual(self.highlighted(self.md), ['3'])
        self.assertEqual(self.highlighted(self.ttl), ['1'])
        for path, other in ((self.md, self.ttl), (self.ttl, self.md)):
            diagnostic = self.diagnostics(path)[0]
            self.assertTrue(any(x['location']['uri'] == other.as_uri()
                                for x in diagnostic['relatedInformation']))
            self.assertIn('exceeds', diagnostic['message'])

    def test_reference_not_project(self) -> None:
        """DG-EVD-03: malformed reference value cannot be blamed on project."""
        self.edit(self.md, self.text.replace('alt:Pressure .', '1 .'))
        text = self.knowledge.read_text(encoding='utf-8').replace('d:maxOccurs 1 .', 'd:maxOccurs ex:Pressure .')
        self.edit(self.knowledge, text)
        self.analyze()
        self.assertEqual(self.highlighted(self.knowledge), ['ex:Pressure'])
        self.assertFalse(self.diagnostics(self.md))
        self.assertEqual(self.diagnostics(self.knowledge)[0]['data']['semanticEvidence'][0]['graph'], 'knowledge')

    def test_divergence_reference_context(self) -> None:
        """VS-LOC-06/07: reference evidence links, not a second primary error."""
        self.edit(self.md, self.text.replace('alt:Pressure .', '3 .'))
        self.analyze()
        self.assertEqual(self.highlighted(self.md, 'DDTA-RC-CARDINALITY'), ['3'])
        self.assertFalse(self.diagnostics(self.knowledge, 'DDTA-RC-CARDINALITY'))
        related = self.diagnostics(self.md, 'DDTA-RC-CARDINALITY')[0]['relatedInformation']
        self.assertTrue(any(x['location']['uri'] == self.knowledge.as_uri() for x in related))

    def test_missing_parent(self) -> None:
        """DG-EVD-05: anchor the absent reference correspondence at actual parent."""
        self.edit(self.md, self.text.replace('alt:Pressure .', '1 .'))
        text = self.knowledge.read_text(encoding='utf-8') + (
            '\nex:Expected d:hasSubContractElement ex:Required .\n'
            'ex:Required a d:ContractElement ; d:hasContentType ex:Pressure ; d:minOccurs 1 ; d:maxOccurs 1 .\n')
        self.edit(self.knowledge, text)
        self.analyze()
        self.assertEqual(self.highlighted(self.md, 'DDTA-RC-MISSING'), ['ex:Result'])
        self.assertFalse(self.diagnostics(self.knowledge, 'DDTA-RC-MISSING'))
        evidence = self.diagnostics(self.md, 'DDTA-RC-MISSING')[0]['data']['semanticEvidence'][0]
        self.assertEqual(evidence['kind'], 'missing')
        self.assertTrue(evidence['predicate'].endswith('#hasSubContractElement'))

    def test_duplicates_and_move(self) -> None:
        """VS-LOC-02/04: all duplicate assertions and removal of old positions."""
        self.ttl.write_text(PREFIX + 'ex:Result d:maxOccurs ex:Pressure .\n', encoding='utf-8')
        self.server.index.refresh()
        self.analyze()
        self.assertEqual(self.highlighted(self.md), ['alt:Pressure'])
        self.assertEqual(self.highlighted(self.ttl), ['ex:Pressure'])
        self.edit(self.md, self.text.replace('    d:minOccurs 1 ;\n    d:maxOccurs alt:Pressure .', '    d:minOccurs 1 .'))
        self.analyze()
        self.assertFalse(self.diagnostics(self.md))
        self.assertEqual(self.highlighted(self.ttl), ['ex:Pressure'])

    def test_live_debounce(self) -> None:
        """VS-LOC-05: coordinator runs real worker after unsaved edit."""
        self.edit(self.md, self.text)
        def wait_for(expected: bool) -> None:
            deadline = monotonic() + 10
            while monotonic() < deadline:
                self.server.tick()
                if self.server.last_results is not None and bool(self.diagnostics(self.md)) == expected:
                    return
                sleep(.02)
            self.fail('Current live diagnostic not received')
        wait_for(True)
        self.assertEqual(self.highlighted(self.md), ['alt:Pressure'])
        self.edit(self.md, self.text.replace('alt:Pressure .', '1 .'))
        wait_for(False)

    def test_incomplete_and_fallback(self) -> None:
        """VS-LOC-08: incomplete text invalidates spans; unsupported complex syntax stays RDF-valid."""
        before = self.analyze()
        self.edit(self.md, self.text.replace('alt:Pressure .', ''))
        self.assertFalse(self.server.index.snapshot().complete)
        self.assertFalse(self.server.index.documents[self.md].occurrences)
        self.server.publish(before)
        self.assertFalse(self.diagnostics(self.md))
        complex_text = PREFIX + 'ex:Result d:maxOccurs [ a d:ContractElement ] .\n'
        doc = TurtleExtractor().extract(self.md.with_suffix('.ttl'), 'model', complex_text, 1)
        self.assertIsNone(doc.error)
        self.assertTrue(doc.triples)
        self.assertFalse(doc.occurrences)
        with patch('ddta_workspace.source_index.LocatedParser', side_effect=RuntimeError('API changed')):
            doc = TurtleExtractor().extract(self.ttl, 'model', PREFIX + 'ex:A a d:Contract .', 1)
            self.assertIsNone(doc.error)
            self.assertTrue(doc.triples)
            self.assertTrue(doc.location_errors)
            self.assertFalse(doc.occurrences)

    def test_parser_equivalence_and_literals(self) -> None:
        """VS-LOC-01/03/04: actual RDFLib graph with relative IRIs, lists and Unicode."""
        source = ('@base <https://example.test/base/> .\r\n' + PREFIX.replace('\n', '\r\n') +
            '# 😀\r\nex:A ex:p "01"^^<http://www.w3.org/2001/XMLSchema#integer>, "é"@it ; '
            'ex:q <relative> .\r\n_:shared ex:p ex:A .\r\n'
            'ex:B ex:p _:shared .\r\nex:C ex:p (ex:A ex:B) .\r\n')
        path = self.ttl
        doc = TurtleExtractor().extract(path, 'model', source, 1)
        self.assertIsNone(doc.error, doc.error)
        self.assertFalse(doc.location_errors, doc.location_errors)
        actual = Graph()
        for triple in doc.triples:
            actual.add(triple)
        expected = Graph().parse(data=source, format='turtle', publicID=path.as_uri())
        self.assertTrue(isomorphic(actual, expected))
        values = [source[o.object[0]:o.object[1]] for o in doc.occurrences]
        self.assertIn('"01"^^<http://www.w3.org/2001/XMLSchema#integer>', values)
        self.assertIn('"é"@it', values)
        self.assertIn('<relative>', values)
