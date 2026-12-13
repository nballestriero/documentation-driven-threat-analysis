"""SE-05B: verify SECURITY findings through the existing VS-LOC pipeline.

The specialist adapter is not a source parser. Tests use actual evaluated
models, the common RDF index, the locator and the generic LSP publisher.
Worker registration and editor activation remain SE-07 responsibilities.
"""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

from rdflib import Graph, RDFS, URIRef

import test_se05a as a
from ddta_security.interpreter import Analysis, analyze_goals
from ddta_security.diagnostics import diagnose


class SourceLocationTests(unittest.TestCase):
    """Exercise semantic anchors without a SECURITY-specific locator."""

    @classmethod
    def setUpClass(cls) -> None:
        """Use the original candidate knowledge and prepared framework."""
        a.DiagnosticTests.setUpClass()
        cls.addClassCleanup(a.DiagnosticTests.doClassCleanups)
        a.CandidateTests.setUpClass()
        cls.addClassCleanup(a.CandidateTests.doClassCleanups)
        cls.helper = a.DiagnosticTests()
        cls.prepared = a.b.baseline.InterpreterTests.project
        cls.framework = cls.prepared.parent / 'framework/tesiStabile'
        tools = cls.framework / 'tools'
        sys.path[:0] = [str(tools / name) for name in (
            'vscode-tool/server', 'vocabulary-tool', 'common')]

    def setUp(self) -> None:
        """Create an isolated source project with actual Turtle and Markdown."""
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.md = self.root / 'model.md'
        self.ttl = self.root / 'extra.ttl'
        self.reference = self.root / 'reference.ttl'
        self.text = (a.b.ROOT / 'examples/security/plate-gate/01_PLAIN.ttl').read_text(
            encoding='utf-8')
        self.write_markdown(self.text)
        self.ttl.write_text('# additional model\n', encoding='utf-8')
        self.reference.write_text('# knowledge\n', encoding='utf-8')
        shutil.copytree(self.prepared / 'owl', self.root / 'owl')
        for name in ('crypto-security.ttl', 'context-types.ttl'):
            shutil.copyfile(self.prepared / 'normative' / name, self.root / name)
        modules = {path.stem: f'owl/{path.name}'
                   for path in sorted((self.root / 'owl').glob('*.ttl'))}
        config = dict(project='security-location-test', frameworkRoot=str(self.framework),
                      model=['model.md', 'extra.ttl'],
                      knowledge=['reference.ttl', 'crypto-security.ttl', 'context-types.ttl'],
                      ontologyModules=modules, activeModules=sorted(modules))
        (self.root / 'ddta-project.yaml').write_text(json.dumps(config), encoding='utf-8')
        (self.root / 'analysis-profile.yaml').write_text('{"engines": []}', encoding='utf-8')
        from ddta_workspace.lsp_server import Server
        self.server = Server(self.root, self.root / 'reports')
        self.addCleanup(self.server.pool.shutdown)
        self.assertIsNone(self.server.knowledge.error)
        self.assertIsNotNone(self.server.knowledge.current)
        self.notifications = {}
        self.server.notify = self.notify

    def write_markdown(self, text: str) -> None:
        """Store the Turtle in a fenced block, not a synthetic flat document."""
        self.md.write_text('# Security 😀\n\n```turtle\n' + text + '\n```\n',
                           encoding='utf-8')

    def notify(self, method: str, params: dict) -> None:
        """Collect actual generic publisher notifications."""
        if method == 'textDocument/publishDiagnostics':
            self.notifications[params['uri']] = params['diagnostics']

    def graph(self) -> Graph:
        """Analyze exactly the asserted model contributions in the index."""
        return self.server.index.snapshot().graph('model')

    def output(self, policy=a.DEFAULT) -> dict:
        """Run actual evaluation and common diagnostic classification."""
        graph = self.graph()
        result = analyze_goals(graph, self.server.knowledge.current.comparison_graph(),
                               self.helper.snapshot)
        return diagnose(graph, result, policy_source=policy)

    def envelope(self, output: dict) -> dict:
        """Wrap an already completed engine result for the generic publisher."""
        from ddta_workspace.engine_results import project_findings
        return dict(revision=self.server.index.revision,
                    knowledgeRevision=self.server.knowledge.current.revision,
                    engines=[dict(id='security', status='completed',
                                  protocolVersion=output['protocolVersion'],
                                  findings=project_findings(output), result=output['payload'])])

    def findings(self, path: Path) -> list[dict]:
        """Return only SECURITY diagnostics published for a document."""
        return [row for row in self.notifications.get(path.as_uri(), [])
                if row['code'].startswith('SEC-GOAL-')]

    def highlighted(self, path: Path, span: dict) -> str:
        """Decode the LSP range using the production UTF-16 converter."""
        from ddta_workspace.positions import offset
        text = self.server.index.documents[path].text
        return text[offset(text, span['start']):offset(text, span['end'])]

    def test_exact_markdown_and_related(self) -> None:
        """VS-LOC: locate an actual requirement predicate and related entities."""
        output = self.output()
        original = deepcopy(output)
        self.server.publish(self.envelope(output))
        rows = self.findings(self.md)
        self.assertEqual(len(rows), 1)
        self.assertEqual(self.highlighted(self.md, rows[0]['range']), 'sec:requiresGoal')
        self.assertTrue(rows[0]['relatedInformation'])
        self.assertIn('ex:SendPlateImage', [self.highlighted(
            self.md, rel['location']['range']) for rel in rows[0]['relatedInformation']])
        self.assertEqual(output, original)

    def test_policy_independent_position(self) -> None:
        """Changing severity must not alter source location or semantics."""
        first, second = self.output(), self.output(a.REVIEW)
        self.server.publish(self.envelope(first))
        before = self.findings(self.md)[0]
        self.server.publish(self.envelope(second))
        after = self.findings(self.md)[0]
        self.assertEqual((before['severity'], after['severity']), (2, 1))
        self.assertEqual(before['range'], after['range'])
        self.assertEqual(before['relatedInformation'], after['relatedInformation'])
        self.assertEqual(first['payload'], second['payload'])

    def test_duplicate_and_knowledge_isolation(self) -> None:
        """Exact duplicates in model files remain; knowledge is not a model."""
        triple = (f'<{a.EX.PlateTransitPayload}> <{a.S.requiresGoal}> '
                  f'<{a.S.Confidentiality}> .\n')
        self.ttl.write_text(triple, encoding='utf-8')
        self.reference.write_text(triple, encoding='utf-8')
        self.server.index.refresh()
        self.server.knowledge.refresh(self.server.index.snapshot())
        self.server.publish(self.envelope(self.output()))
        self.assertEqual(len(self.findings(self.md)), 1)
        self.assertEqual(len(self.findings(self.ttl)), 1)
        self.assertEqual(self.highlighted(self.ttl, self.findings(self.ttl)[0]['range']),
                         f'<{a.S.requiresGoal}>')
        self.assertFalse(self.findings(self.reference))

    def test_revision_and_relocation(self) -> None:
        """Reject stale results and recalculate after unsaved source edits."""
        from ddta_workspace.source_locator import locate
        output = self.output()
        old = self.envelope(output)
        self.server.publish(old)
        before = self.findings(self.md)[0]['range']['start']['line']
        evidence = output['findings'][0]['diagnostic']['semanticEvidence']
        locations = locate(self.server.index, evidence, revision=old['revision'])
        text = self.server.index.documents[self.md].text
        self.server.index.update_buffer(self.md, '\n\n' + text, 1)
        with self.assertRaises(ValueError):
            locate(self.server.index, evidence, revision=old['revision'])
        with self.assertRaises(ValueError):
            locations[0].range(self.server.index)
        self.server.publish(old)
        self.assertFalse(self.findings(self.md))
        self.server.publish(self.envelope(self.output()))
        row = self.findings(self.md)[0]
        self.assertEqual(row['range']['start']['line'], before + 2)
        self.assertEqual(self.highlighted(self.md, row['range']), 'sec:requiresGoal')

    def test_pattern_anchors(self) -> None:
        """Pattern-derived requirements have actual resource anchors only."""
        helper = a.b.PatternGoalTests()
        graph = helper.model('01_PLAIN')
        self.write_markdown(graph.serialize(format='turtle'))
        self.server.index.refresh()
        graph = self.graph()
        helper.knowledge = self.server.knowledge.current.comparison_graph()
        output = diagnose(graph, Analysis(helper.evaluate(graph), ()), policy_source=a.DEFAULT)
        self.server.publish(self.envelope(output))
        rows = self.findings(self.md)
        self.assertTrue(rows)
        for row in rows:
            self.assertIn('matchId', row['data']['evaluation'])
            self.assertIn('requirementPolicy', row['data']['evaluation'])
            self.assertEqual(row['data']['semanticEvidence'][0]['kind'], 'resource')
            self.assertNotIn('requiresGoal', self.highlighted(self.md, row['range']))

    def test_path_scope_and_context(self) -> None:
        """A false alternative retains its path provenance and context anchors."""
        helper = a.c.PathGoalTests()
        graph = helper.fixture()
        graph.set((a.c.X.FA, a.D.hasInputContract, a.c.X.Cipher))
        graph.set((a.c.X.FA, a.D.hasOutputContract, a.c.X.Cipher))
        graph.set((a.c.X.FB, a.D.hasInputContract, a.c.X.Cipher))
        self.write_markdown(graph.serialize(format='turtle'))
        self.server.index.refresh()
        graph = self.graph()
        helper.knowledge = self.server.knowledge.current.comparison_graph()
        result = helper.evaluate(graph)
        output = diagnose(graph, result, policy_source=a.DEFAULT)
        self.server.publish(self.envelope(output))
        rows = [r for r in self.findings(self.md)
                if r['data']['evaluationScope']['kind'] == 'conditional-functional']
        self.assertEqual(len(rows), 1)
        scope = rows[0]['data']['evaluationScope']
        self.assertEqual(scope['pathId'], helper.branch(result, 'FALSE')['id'])
        self.assertEqual(scope['runtimeEffectState'], 'unknown')
        self.assertTrue(rows[0]['relatedInformation'])
        self.assertIn('requiresGoal', self.highlighted(self.md, rows[0]['range']))
        from ddta_workspace.source_locator import locate
        evidence = rows[0]['data']['semanticEvidence']
        context = {item['subject']['value'] for item in evidence
                   if item['role'] == 'context'}
        self.assertTrue({str(a.c.X.SA), str(a.c.X.SB)} <= context)
        self.assertFalse({str(a.c.X.SC), str(a.c.X.S1)} & context)
        locations = locate(self.server.index, evidence, revision=self.server.index.revision)
        self.assertTrue(any(loc.role == 'context' and self.highlighted(
            loc.path, loc.range(self.server.index)).endswith(':SA') for loc in locations))

    def test_inferred_requirement(self) -> None:
        """Existing RDFS materialization supplies a goal; no invented triple."""
        predicate = URIRef('urn:location-test:requiresConfidentiality')
        self.write_markdown(self.text.replace(
            'sec:requiresGoal sec:Confidentiality',
            f'<{predicate}> sec:Confidentiality'))
        self.reference.write_text(
            f'<{predicate}> <{RDFS.subPropertyOf}> <{a.S.requiresGoal}> .\n',
            encoding='utf-8')
        self.server.index.refresh()
        self.server.knowledge.refresh(self.server.index.snapshot())
        asserted = self.graph()
        knowledge = self.server.knowledge.current.comparison_graph()
        self.assertNotIn((a.EX.PlateTransitPayload, a.S.requiresGoal,
                          a.S.Confidentiality), asserted)
        result = analyze_goals(asserted, knowledge, self.helper.snapshot)
        self.assertTrue(result.payload['goalEvaluations'])
        output = diagnose(asserted, result, policy_source=a.DEFAULT)
        self.server.publish(self.envelope(output))
        rows = self.findings(self.md)
        self.assertTrue(rows)
        for row in rows:
            self.assertEqual(row['data']['semanticEvidence'][0]['kind'], 'resource')
            self.assertEqual(self.highlighted(self.md, row['range']), 'ex:PlateTransitPayload')

    def test_document_level_fallback(self) -> None:
        """A parser location failure keeps the graph and marks coarse precision."""
        text = self.server.index.documents[self.md].text
        with patch('ddta_workspace.source_index.LocatedParser',
                   side_effect=RuntimeError('test location failure')):
            self.server.index.update_buffer(self.md, '\n' + text, 1)
        doc = self.server.index.documents[self.md]
        self.assertIsNone(doc.error)
        self.assertTrue(doc.triples)
        self.assertFalse(doc.occurrences)
        output = self.output()
        self.server.publish(self.envelope(output))
        rows = self.findings(self.md)
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]['message'].startswith('[Document-level]'))
        self.assertEqual(rows[0]['range']['start'], {'line': 0, 'character': 0})

    def test_unlocated_evidence_preserved(self) -> None:
        """Boundary probe: a valid finding without a source stays in reports.

        The missing index contribution is deliberate fault injection, not
        a claim that the original result belongs to a later edited revision.
        """
        output = self.output()
        self.write_markdown('# No model declarations')
        self.server.index.refresh()
        # Retain the already valid semantic output, while exercising the
        # generic publisher with no corresponding source contribution.
        before = deepcopy(output)
        self.server.publish(self.envelope(output))
        self.assertFalse(self.findings(self.md))
        self.assertFalse(self.findings(self.ttl))
        self.assertTrue(output['findings'])
        self.assertEqual(output, before)
        from ddta_workspace.reports import write_report
        report = dict(self.envelope(output), project='security-location-test',
                      scope='project', fullModel=True, parseComplete=True, documents=[])
        report_dir = tempfile.TemporaryDirectory()
        self.addCleanup(report_dir.cleanup)
        json_path, _ = write_report(report, Path(report_dir.name),
                                    (self.root, self.framework))
        saved = json.loads(json_path.read_text(encoding='utf-8'))
        self.assertEqual(saved['engines'][0]['findings'], output['findings'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
