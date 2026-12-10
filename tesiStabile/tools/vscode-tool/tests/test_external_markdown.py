"""Regression tests for controlled external assistance and mixed RDF sources."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from time import monotonic, sleep
import unittest
from rdflib import Graph, URIRef

from ddta_workspace.assistance import coordinate, syntax_items
from ddta_workspace.context import ContextResolver
from ddta_workspace.document_regions import region_at, turtle_regions
from ddta_workspace.editing import EditingService, Suggestion, cursor_context
from ddta_workspace.lsp_server import Server
from ddta_workspace.positions import offset, position
from ddta_workspace.workspace import ProjectConfig, ProjectIndex
from ddta_workspace.analysis import EngineManager, EngineRequest

ROOT = Path(__file__).resolve().parents[1]
CORE = 'https://w3id.org/ddta/core#'
PREFIX = f'@prefix d: <{CORE}> .\n@prefix ex: <urn:demo:> .\n'
SCHEMA = PREFIX + '''@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
d:Function a owl:Class . d:Contract a owl:Class . d:ContractElement a owl:Class .
d:hasOutputContract a owl:ObjectProperty ; rdfs:domain d:Function ; rdfs:range d:Contract ; rdfs:comment "contract description" .
d:maxOccurs a owl:DatatypeProperty ; rdfs:domain d:ContractElement .
'''


class MixedTests(unittest.TestCase):
    """Use isolated fixture copies, real DDTA worker and fake external transport."""

    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.project = self.root / 'project'
        shutil.copytree(ROOT / 'examples/contract-project', self.project)
        config = self.project / 'ddta-project.yaml'
        framework = Path(os.environ['DDTA_ONTOLOGY_TOOL']).resolve().parents[1]
        config.write_text(config.read_text().replace('../../../..', json.dumps(str(framework))), encoding='utf-8')
        self.schema = self.project / 'core.ttl'
        self.schema.write_text(SCHEMA, encoding='utf-8')
        with config.open('a', encoding='utf-8') as stream:
            stream.write('\nontologyModules: {core: core.ttl}\nactiveModules: [core]\n')
        self.markdown = self.project / 'model/authoring.md'
        self.functions = self.project / 'model/functions.ttl'

    def mix(self) -> None:
        """Move one contribution to Markdown; never change permanent fixtures."""
        shutil.copy2(ROOT / 'examples/authoring-smoke/authoring.md', self.markdown)
        (self.project / 'model/elements.ttl').unlink()
        config = self.project / 'ddta-project.yaml'
        config.write_text(config.read_text().replace('  - model/*.ttl',
                          '  - model/*.ttl\n  - model/authoring.md'), encoding='utf-8')

    def test_regions(self) -> None:
        """VS-MD-01/02: independent fences, ignored examples, CRLF and UTF-16."""
        text = '# title 😀\r\n\r\n```text\r\n```turtle not-a-block\r\n```\r\n' \
               '```turtle\r\n' + PREFIX.replace('\n', '\r\n') + \
               '# 😀\r\nex:New a d:Function ;\r\n    d:\r\n```\r\n' \
               '~~~turtle\r\n' + PREFIX.replace('\n', '\r\n') + '~~~'
        regions = turtle_regions(self.markdown, text)
        self.assertEqual(len(regions), 2)
        region = regions[0]
        at = region.text.index('    d:') + 6
        self.assertEqual(text[region.original(at) - 2:region.original(at)], 'd:')
        mapped = position(text, region.original(at))
        self.assertEqual(offset(text, mapped), region.original(at))
        self.assertIs(region_at(self.markdown, text, region.original(at), regions), region)
        self.assertIsNone(region_at(self.markdown, text, 2, regions))
        self.assertIsNone(region_at(self.markdown, text, region.end, regions))
        incomplete = turtle_regions(self.markdown, '```turtle\n' + PREFIX)
        self.assertFalse(incomplete[0].closed)
        self.assertIsNotNone(region_at(self.markdown, '```turtle\n' + PREFIX,
                                      len('```turtle\n' + PREFIX), incomplete))
        with self.assertRaises(ValueError):
            turtle_regions(self.markdown, '> ```turtle\n> ' + PREFIX + '> ```\n')

    def test_index_and_contracts(self) -> None:
        """VS-MD-03, VS-RC-01: preserve comparator results across source formats."""
        baseline = ProjectIndex(ProjectConfig.load(self.project))
        baseline.refresh()
        manager = EngineManager()
        req = (EngineRequest('contracts'),)
        before = manager.analyze(ContextResolver(baseline), req)
        self.mix()
        ignored = self.project / 'model/not-selected.md'
        ignored.write_text('```turtle\ninvalid RDF\n```', encoding='utf-8')
        index = ProjectIndex(ProjectConfig.load(self.project))
        index.refresh()
        self.assertTrue(index.snapshot().complete)
        self.assertNotIn(ignored, index.documents)
        self.assertEqual(index.locations(URIRef('urn:demo:Result')), (self.markdown,))
        mixed = manager.analyze(ContextResolver(index), req)
        def measurement(result: dict) -> dict:
            """Select the comparison of the original measurement function."""
            return next(f for f in result['engines'][0]['result']['functions']
                        if f['function'] == 'urn:demo:Measure')
        self.assertEqual(measurement(before), measurement(mixed))
        text = self.markdown.read_text(encoding='utf-8')
        index.update_buffer(self.markdown, text.replace('ex:Pressure', 'ex:Temperature'), 1)
        corrected = manager.analyze(ContextResolver(index), req)
        self.assertFalse(measurement(corrected)['diagnostics'])
        invalid = text.replace('d:maxOccurs 1 .', 'd:maxOccurs 1')
        index.update_buffer(self.markdown, invalid, 2)
        self.assertFalse(index.snapshot().complete)
        self.assertEqual(index.locations(URIRef('urn:demo:Result')), ())
        self.assertEqual(index.locations(URIRef('urn:demo:MarkdownOutput')), (self.markdown,))
        incomplete = manager.analyze(ContextResolver(index), req)
        self.assertEqual(incomplete['engines'][0]['status'], 'incomplete')
        index.close_buffer(self.markdown)
        self.assertTrue(index.snapshot().complete)
        self.assertEqual(self.markdown.read_text(encoding='utf-8'), text)

    def test_iri_filter(self) -> None:
        """VS-EXT-02: alias equivalence, same label/wrong IRI, DDTA-only, no noise."""
        item = Suggestion(CORE+'hasOutputContract', 'd:hasOutputContract', 'predicate', 4, 6, 'desc')
        extra = Suggestion(CORE+'hasInputContract', 'd:hasInputContract', 'predicate', 4, 6, 'desc')
        external = {'items': [{'label': 'alias:hasOutputContract', 'data': {'iri': item.iri}},
                              {'label': item.text, 'data': {'iri': 'urn:wrong'}},
                              {'label': 'true'}, {'label': extra.text}]}
        result = coordinate([item, extra, item], external)
        self.assertEqual(result.suggestions, (item, extra))
        self.assertEqual(result.corroborated, {item.iri})
        self.assertEqual(result.suppressed_count, 3)
        text = PREFIX + 'ex:New a d:Function ; d:'
        self.assertFalse(syntax_items(text, len(text), cursor_context(text, len(text)), external))
        self.assertEqual(syntax_items('@pr', 3, None, [{'label': '@prefix'}]), [('@prefix', 0, 3)])

    def test_editor_bridge(self) -> None:
        """VS-EXT-01/04, VS-MD-02/04: real subprocess, both formats, versioned diagnostics."""
        self.mix()
        ontology = Path(os.environ['DDTA_ONTOLOGY_TOOL']).resolve()
        generated = self.root / 'schema'
        subprocess.run([sys.executable, '-B', str(ontology / 'ontology_from_md.py'),
                        '--source', str(ontology.parents[1] / 'ontologies/core/DDTA_CORE.md'),
                        '--generate', '--output-dir', str(generated)],
                       check=True, capture_output=True, text=True, encoding='utf-8')
        shutil.copy2(generated / 'core.ttl', self.schema)
        command = [sys.executable, '-B', str(ROOT / 'tests/fixture_turtle_lsp.py')]
        server = Server(self.project, self.root/'reports',
                        external_command=command, external_root=self.root/'external')
        self.addCleanup(server.pool.shutdown)
        self.assertEqual(server.external_status, 'ready', server.external_error)
        self.addCleanup(server.external.close)
        messages = []
        server.notify = lambda method, params: messages.append((method, params))
        texts = {p: p.read_text(encoding='utf-8') for p in (self.functions, self.markdown)}
        for path, text in texts.items():
            server.handle('textDocument/didOpen', {'textDocument': {
                'uri': path.as_uri(), 'text': text, 'version': 1}}, None)
        def complete(path: Path, at: int) -> list[dict]:
            """Request completion through the coordinator using original positions."""
            return server.handle('textDocument/completion', {'textDocument': {'uri': path.as_uri()},
                                 'position': position(texts[path], at)}, 1)
        for path, text in texts.items():
            start = text.index('d:hasOutputContract')
            items = complete(path, start + 2)
            self.assertEqual({item['label'] for item in items}, {
                'd:hasFunctionType', 'd:hasInputContract', 'd:hasOutputContract',
                'd:hasSubFunction', 'd:mustPrecede'})
            selected = next(item for item in items if item['label'] == 'd:hasOutputContract')
            self.assertEqual(selected['data']['sources'], ['DDTA', 'external-iri'])
            self.assertEqual(server.last_completion['externalCount'], 5)
            self.assertEqual(server.last_completion['corroborated'], 1)
            actual = selected['textEdit']['range']
            self.assertEqual(text[offset(text, actual['start']):offset(text, actual['end'])], 'd:hasOutputContract')
            objects = complete(path, text.index('ex:Output', start) + 3)
            self.assertTrue({'ex:Output', 'ex:MarkdownOutput'} <= {item['label'] for item in objects})
            hover = server.handle('textDocument/hover', {'textDocument': {'uri': path.as_uri()},
                                  'position': position(text, start + 4)}, 2)
            self.assertIn('contratto', hover['contents']['value'])
        self.assertEqual(complete(self.markdown, 2), [])
        original = texts[self.markdown]
        def edit(text: str, version: int) -> None:
            """Change the in-memory Markdown, without touching disk."""
            server.handle('textDocument/didChange', {'textDocument': {
                'uri': self.markdown.as_uri(), 'version': version},
                'contentChanges': [{'text': text}]}, None)
        def wait(predicate) -> None:
            """Drain the subordinate protocol until the desired state is visible."""
            deadline = monotonic() + 5
            while monotonic() < deadline:
                server.tick()
                if predicate():
                    return
                sleep(.02)
            self.fail('External diagnostic not received')
        edit(original.replace('d:maxOccurs 1 .', 'd:maxOccurs 1'), 2)
        self.assertFalse(server.index.snapshot().complete)
        wait(lambda: bool(server.external.diagnostics(self.markdown, 2)))
        diagnostics = server.external.diagnostics(self.markdown, 2)
        self.assertEqual([d['code'] for d in diagnostics], ['syntax'])
        self.assertEqual(diagnostics[0]['range']['start']['line'],
                         position(original, original.index('@prefix d:'))['line'])
        edit(original, 3)
        wait(lambda: server.external.status(self.markdown, 3)[0]['current']
             and not server.external.diagnostics(self.markdown, 3))
        # A completion round trip drains any late messages queued before its reply.
        complete(self.markdown, original.index('d:hasOutputContract') + 2)
        server.external.poll()
        self.assertEqual(server.external.diagnostics(self.markdown, 3), [])
        status = server.handle('ddta/syntaxStatus', {'uri': self.markdown.as_uri()}, 3)
        self.assertTrue(status['regions'][0]['current'])
        self.assertEqual(status['regions'][0]['syntaxCount'], 0)
        self.assertTrue(server.index.snapshot().complete)
        self.assertEqual(self.markdown.read_text(encoding='utf-8'), original)
        server.handle('textDocument/didClose', {'textDocument': {'uri': self.markdown.as_uri()}}, None)
        self.assertNotIn(self.markdown, server.external.documents)
        server.shutdown = True

    def test_same_region_editing_prefix(self) -> None:
        """VS-MD-02/VS-EDIT-02: incomplete Markdown Turtle remains editable."""
        self.mix()
        index = ProjectIndex(ProjectConfig.load(self.project))
        index.refresh()
        service = EditingService(index, Graph().parse(data=SCHEMA, format='turtle'))
        content = (PREFIX + 'ex:LocalOutput a d:Contract .\n'
                   'ex:New a d:Function ; d:hasOutputContract ex:LocalOut')
        for version, ending in enumerate(('\n```\n', ''), 1):
            text = '# Title 😀\n```turtle\n' + content + ending
            index.update_buffer(self.markdown, text, version)
            doc = index.documents[self.markdown]
            self.assertFalse(index.snapshot().complete)
            self.assertFalse(doc.triples)
            self.assertFalse(doc.occurrences)
            region = doc.regions[0]
            items = service.complete(self.markdown, region.text, len(content))
            self.assertEqual([item.text for item in items], ['ex:LocalOutput'])
            item = items[0]
            self.assertEqual(text[region.original(item.start):region.original(item.end)],
                             'ex:LocalOut')

    def test_external_failure(self) -> None:
        """VS-EXT-04: unavailable external service does not hide parse errors."""
        server = Server(self.project, self.root/'reports',
                        external_command=[str(self.root/'not-an-executable')],
                        external_root=self.root/'external')
        self.addCleanup(server.pool.shutdown)
        self.assertEqual(server.external_status, 'unavailable')
        self.assertIsNone(server.external)
        notifications = []
        server.notify = lambda method, params: notifications.append((method, params))
        original = self.functions.read_text(encoding='utf-8')
        text = original + '\nex:New a d:Function ; d:'
        server.handle('textDocument/didOpen', {'textDocument': {
            'uri': self.functions.as_uri(), 'text': text, 'version': 1}}, None)
        self.assertFalse(server.index.snapshot().complete)
        self.assertTrue(any(d['code'] == 'DDTA-PARSE' for _, params in notifications
                            for d in params.get('diagnostics', [])))
        items = server.handle('textDocument/completion', {'textDocument': {
            'uri': self.functions.as_uri()}, 'position': position(text, len(text))}, 1)
        self.assertIn('d:hasOutputContract', [item['label'] for item in items])
