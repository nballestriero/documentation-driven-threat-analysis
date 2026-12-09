"""Exercise declarative completion against the actual CORE vocabulary."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from rdflib import Graph
from ddta_workspace import ProjectConfig, ProjectIndex
from ddta_workspace.editing import EditingService, cursor_context

PREFIX = '@prefix d: <https://w3id.org/ddta/core#> .\n@prefix ex: <urn:demo:> .\n'
EXAMPLE = Path(__file__).resolve().parents[1] / 'examples/contract-project'


class EditingTests(unittest.TestCase):
    """Use the real ontology generator; keep generated vocabulary temporary."""

    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.temp.cleanup)
        tool = Path(os.environ['DDTA_ONTOLOGY_TOOL'])
        core = tool.parents[1] / 'ontologies/core/DDTA_CORE.md'
        output = Path(cls.temp.name) / 'schema'
        subprocess.run([sys.executable, '-B', str(tool / 'ontology_from_md.py'),
                        '--source', str(core), '--generate', '--output-dir',
                        str(output)], check=True, capture_output=True)
        cls.schema = Graph().parse(output / 'core.ttl')

    def setUp(self):
        self.temp_project = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_project.cleanup)
        self.root = Path(self.temp_project.name) / 'project'
        shutil.copytree(EXAMPLE, self.root)
        self.index = ProjectIndex(ProjectConfig.load(self.root))
        self.index.refresh()
        self.path = self.root / 'model/functions.ttl'
        self.service = EditingService(self.index, self.schema)

    def suggestions(self, statement):
        """Return insertion texts for a partial statement."""
        text = PREFIX + statement
        return [s.text for s in self.service.complete(self.path, text, len(text))]

    def test_classes(self):
        """VS-EDIT-01: declared classes, not domain-specific constants."""
        self.assertIn('d:Function', self.suggestions('ex:New a d:Fun'))
        self.assertNotIn('d:hasInputContract', self.suggestions('ex:New a d:'))

    def test_properties(self):
        """VS-EDIT-01/03: partial statement and declared domain."""
        result = self.suggestions('ex:New a d:Function ;\n d:')
        self.assertIn('d:hasInputContract', result)
        self.assertIn('d:hasOutputContract', result)
        self.assertIn('d:mustPrecede', result)
        self.assertNotIn('d:hasPrimaryFunction', result)
        self.assertIn('d:hasInputContract', self.suggestions('ex:Measure d:hasI'))

    def test_objects_and_buffer(self):
        """VS-EDIT-02: cross-file objects and updated unsaved type."""
        statement = 'ex:New a d:Function ; d:hasOutputContract ex:'
        self.assertIn('ex:Output', self.suggestions(statement))
        self.assertNotIn('ex:Result', self.suggestions(statement))
        target = self.root / 'model/contracts.ttl'
        self.index.update_buffer(target, PREFIX + 'ex:NewOutput a d:Contract .', 1)
        self.assertIn('ex:NewOutput', self.suggestions(statement))
        self.assertNotIn('ex:Output', self.suggestions(statement))
        self.index.update_buffer(target, 'invalid !!!', 2)
        self.assertNotIn('ex:NewOutput', self.suggestions(statement))

    def test_hover_and_cache(self):
        """VS-EDIT-03/04: ontology description without an engine or reparse."""
        text = PREFIX + 'ex:New a d:Function ; d:hasInputContract ex:'
        position = text.index('hasInputContract') + 2
        self.assertIn('ingressi', self.service.hover(text, position))
        parses = self.index.parse_count
        self.service.complete(self.path, text, len(text))
        self.service.complete(self.path, text, len(text))
        self.assertEqual(self.service.view_builds, 1)
        self.assertEqual(self.index.parse_count, parses)

    def test_extension(self):
        """VS-EDIT-01/02: new vocabulary, subclass and union without code edits."""
        schema = Graph()
        for triple in self.schema:
            schema.add(triple)
        schema.parse(data=PREFIX + '''@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
ex:Special a owl:Class ; rdfs:subClassOf d:Function .
ex:extra a owl:ObjectProperty ; rdfs:domain d:Function ; rdfs:range d:Contract .
ex:union a owl:ObjectProperty ; rdfs:domain [ owl:unionOf (d:Function d:System) ] ; rdfs:range d:Contract .
ex:intersection a owl:ObjectProperty ; rdfs:domain d:Function, d:System .
''', format='turtle')
        self.service = EditingService(self.index, schema)
        result = self.suggestions('ex:New a ex:Special ; ')
        self.assertIn('ex:extra', result)
        self.assertIn('ex:union', result)
        self.assertNotIn('ex:intersection', result)
        self.assertIn('ex:Output', self.suggestions('ex:New a ex:Special ; ex:extra ex:'))

    def test_ranges_and_unsupported(self):
        """VS-EDIT-03: replacement interval and conservative lexical limits."""
        text = PREFIX + 'ex:New a d:Function ; d:hasInputContract ex:Output .'
        pos = text.index('ex:Output') + len('ex:Out')
        results = self.service.complete(self.path, text, pos)
        item = next(s for s in results if s.text == 'ex:Output')
        self.assertEqual(text[item.start:item.end], 'ex:Output')
        self.assertIsNone(cursor_context(PREFIX + '# d:Fun', len(PREFIX + '# d:Fun')))
        self.assertEqual(self.suggestions('ex:New a d:Function ; d:hasOutputContract [ '), [])

    def test_local_priority(self):
        """VS-EDIT-02: local identities precede compatible external identities."""
        self.index.update_buffer(self.path, PREFIX +
                                 'ex:ZLocal a d:Contract .', 1)
        candidates = self.suggestions('ex:New a d:Function ; d:hasOutputContract ex:')
        self.assertIn('ex:Output', candidates)
        self.assertEqual(candidates[0], 'ex:ZLocal')
