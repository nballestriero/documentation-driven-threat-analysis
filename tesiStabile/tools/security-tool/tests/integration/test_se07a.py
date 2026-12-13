"""Exercise the registered SECURITY worker via the actual local protocol."""
from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
import sys
import tempfile
import unittest
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ddta_workspace import AnalysisContext

from prepare import ROOT, prepare


class SecurityWorkerTests(unittest.TestCase):
    """Use isolated distributions, captured sources and real subprocesses."""

    @classmethod
    def setUpClass(cls) -> None:
        """Prepare one disposable candidate and select its import roots."""
        directory = tempfile.TemporaryDirectory(prefix='ddta-se07a-')
        cls.addClassCleanup(directory.cleanup)
        cls.project = prepare(Path(directory.name) / 'candidate')
        cls.framework = cls.project.parent / 'framework/tesiStabile'
        tools = cls.framework / 'tools'
        sys.path[:0] = [str(tools / name) for name in (
            'vscode-tool/server', 'common', 'security-tool',
            'ontology-tool', 'pattern-tool', 'diagnostic-tool',
            'vocabulary-tool',
        )]
        cls.model = cls.project / 'model/plate.ttl'
        cls.config_file = cls.project / 'ddta-project.yaml'
        cls.manifest = (cls.project /
                        'normative/security-evaluation/manifest.yaml')
        cls.requirements = cls.project / 'normative/policies/POLICIES.yaml'

    def setUp(self) -> None:
        """Create a fresh context and restore any modified disk sources."""
        from ddta_workspace.analysis import EngineManager
        from ddta_workspace.context import ContextResolver
        from ddta_workspace.lsp_server import Server

        for path in (self.config_file, self.manifest, self.requirements):
            self.addCleanup(path.write_bytes, path.read_bytes())
        self.server = Server(self.project, self.project.parent / 'reports')
        self.addCleanup(self.server.pool.shutdown)
        self.server.changed = lambda: None
        self.server.notify = lambda *args: None
        self.resolver = ContextResolver(self.server.index,
                                        self.server.knowledge)
        self.manager = EngineManager(framework_root=self.framework)

    def request(self, options: dict | None = None, *,
                context: AnalysisContext | None = None,
                enabled: bool = True) -> dict:
        """Execute a real registered worker, optionally on an older snapshot."""
        from ddta_workspace.analysis import EngineRequest

        if context is None:
            context = self.resolver.resolve()
        return self.manager.run(context, EngineRequest(
            'security', enabled=enabled, timeout=60, options=options or {}))

    def variant(self, filename: str) -> None:
        """Replace only the indexed buffer, not the saved model file."""
        text = (ROOT / 'examples/security/plate-gate' / filename).read_text(
            encoding='utf-8')
        version = self.server.index.documents[self.model].version or 0
        self.server.index.update_buffer(self.model, text, version + 1)

    def test_registration(self) -> None:
        """VS-MOD/INT-API: registered adapter uses the existing template."""
        from ddta_engine.base import DDTAEngine
        from ddta_security.adapter import SecurityAdapter

        spec = self.manager.registry['security']
        self.assertEqual(spec.module, 'ddta_security.adapter')
        self.assertEqual(spec.required_knowledge, ('security',))
        self.assertTrue(spec.requires_full_model)
        self.assertTrue(spec.requires_fresh_catalog)
        self.assertTrue(issubclass(SecurityAdapter, DDTAEngine))
        self.assertIs(SecurityAdapter.run, DDTAEngine.run)
        self.assertEqual({root.name for root in spec.import_roots},
                         {'security-tool', 'ontology-tool', 'pattern-tool'})
        self.assertFalse(any(request.id == 'security'
                             for request in self.server.requests))

    def test_native_result(self) -> None:
        """The worker preserves the native result of all captured policies."""
        from ddta_security.interpreter import analyze_goals
        from ddta_security.semantics import restore_semantics
        from pattern_knowledge import restore

        context = self.resolver.resolve()
        knowledge = context.knowledge
        metadata = knowledge.artifact('security').metadata()
        captured = metadata['evaluationSemantics']
        captured.pop('manifestPath')
        snapshot = restore_semantics(captured)
        component = knowledge.artifact('patterns')
        patterns = {entry['id']: restore(component.graph(), entry)
                    for entry in component.metadata()['patterns']}
        native = analyze_goals(
            context.snapshot.graph('model'), knowledge.comparison_graph(),
            snapshot, patterns=patterns,
            requirement_policies=metadata['policies'],
            modules=knowledge.active_modules)
        response = self.request(context=context)
        self.assertEqual(response['status'], 'completed', response)
        self.assertEqual(response['protocolVersion'], 1)
        self.assertEqual(response['result']['payload'], native.payload)
        self.assertEqual(response['result']['issues'], list(native.issues))
        rows = response['result']['payload']['goalEvaluations']
        self.assertEqual(len(rows), 4)
        self.assertEqual({row['status'] for row in rows}, {'covered'})
        self.assertEqual(response['findings'], [])

    def test_classification_independent(self) -> None:
        """DG-CLS: change classification without changing semantic evidence."""
        self.variant('01_PLAIN.ttl')
        context = self.resolver.resolve()
        design = self.request(context=context)
        review = self.request({'diagnosticPolicy': 'review'}, context=context)
        for response in (design, review):
            self.assertEqual(response['status'], 'completed', response)
        self.assertEqual(design['result'], review['result'])
        self.assertTrue(design['findings'])
        self.assertEqual(len(design['findings']), len(review['findings']))
        self.assertEqual({row['diagnostic']['severity']
                          for row in design['findings']}, {'warning'})
        self.assertEqual({row['diagnostic']['severity']
                          for row in review['findings']}, {'error'})
        for left, right in zip(design['findings'], review['findings']):
            self.assertEqual(left['diagnostic']['semanticEvidence'],
                             right['diagnostic']['semanticEvidence'])
            self.assertEqual(left['diagnostic']['evaluation'],
                             right['diagnostic']['evaluation'])
        self.assertTrue(any(
            evidence['kind'] == 'triple'
            and evidence['predicate'].endswith('#requiresGoal')
            for row in design['findings']
            for evidence in row['diagnostic']['semanticEvidence']))

    def test_evaluation_policy(self) -> None:
        """SE-E: changing evaluation policy preserves recognized evidence."""
        self.variant('02_ENCRYPTED.ttl')
        context = self.resolver.resolve()
        standard = self.request(context=context)
        experimental = self.request({
            'evaluationPolicy': 'DDTA-DUAL-TRANSIT-EXPERIMENTAL',
        }, context=context)
        for response in (standard, experimental):
            self.assertEqual(response['status'], 'completed', response)
        first = standard['result']['payload']
        second = experimental['result']['payload']
        self.assertEqual(first['securityEvidence'], second['securityEvidence'])
        self.assertEqual(first['effectRemovals'], second['effectRemovals'])
        self.assertEqual(first['analysisMetadata']['evaluationPolicy'],
                         'DDTA-IDEAL-COVERAGE')
        self.assertEqual(second['analysisMetadata']['evaluationPolicy'],
                         'DDTA-DUAL-TRANSIT-EXPERIMENTAL')
        def explicit(payload: dict) -> dict:
            """Select the explicit goal, not a pattern-derived requirement."""
            return next(row for row in payload['goalEvaluations']
                        if 'requirementPolicy' not in row)

        self.assertEqual(explicit(first)['status'], 'covered')
        self.assertEqual(explicit(second)['status'], 'partiallyCovered')

    def test_captured_sources(self) -> None:
        """KC-07: worker does not reopen saved rule or requirement files."""
        context = self.resolver.resolve()
        before = self.request(context=context)
        self.assertEqual(before['status'], 'completed', before)
        self.manifest.write_text('invalid: changed\n', encoding='utf-8')
        self.requirements.write_text('invalid: changed\n', encoding='utf-8')
        after = self.request(context=context)
        self.assertEqual(after, before)
        # Reload is the responsibility of the acquisition service.
        self.server.knowledge.refresh(self.server.index.snapshot(),
                                      reload_security=True)
        self.assertEqual(self.request()['status'], 'incomplete')

    def test_invalid_options(self) -> None:
        """Unknown options and policy IDs fail without silently falling back."""
        context = self.resolver.resolve()
        for options in ({'unexpected': True}, {'diagnosticPolicy': 'missing'},
                        {'evaluationPolicy': 'missing'},
                        {'evaluationPolicy': None}, {'diagnosticPolicy': []}):
            with self.subTest(options=options):
                result = self.request(options, context=context)
                self.assertEqual(result['status'], 'failed', result)
                self.assertIn('error', result)

    def test_incomplete_and_disabled(self) -> None:
        """Common coordinator rejects partial, stale or disabled requests."""
        context = self.resolver.resolve()
        self.assertEqual(self.request(enabled=False, context=context),
                         {'status': 'disabled'})
        self.assertEqual(self.request(context=replace(
            context, full_model=False))['status'], 'incomplete')
        self.assertEqual(self.request(context=replace(
            context, catalog_dirty=True))['status'], 'incomplete')
        version = self.server.index.documents[self.model].version or 0
        self.server.index.update_buffer(self.model, '@prefix broken', version + 1)
        self.assertEqual(self.request()['status'], 'incomplete')

    def test_peer_isolation(self) -> None:
        """A broken SECURITY catalog does not block Patterns or Vocabulary."""
        from ddta_workspace.analysis import EngineRequest

        self.requirements.write_text('invalid: policy\n', encoding='utf-8')
        self.server.knowledge.refresh(self.server.index.snapshot(),
                                      reload_security=True)
        report = self.manager.analyze(self.resolver, (
            EngineRequest('security'), EngineRequest('patterns'),
            EngineRequest('vocabulary', options={'controlledNamespaces': [
                'https://w3id.org/ddta/core#',
                'https://w3id.org/ddta/security#']}),
        ))
        self.assertEqual([entry['status'] for entry in report['engines']],
                         ['incomplete', 'completed', 'completed'], report)

    def test_point_only(self) -> None:
        """Explicit point requirements do not require pattern acquisition."""
        from ddta_workspace.context import ContextResolver
        from ddta_workspace.lsp_server import Server

        config = json.loads(self.config_file.read_text(encoding='utf-8'))
        config['security']['policySources'] = []
        del config['patterns']
        self.config_file.write_text(json.dumps(config), encoding='utf-8')
        server = Server(self.project, self.project.parent / 'point-only')
        self.addCleanup(server.pool.shutdown)
        context = ContextResolver(server.index, server.knowledge).resolve()
        self.assertIsNone(context.knowledge.artifact('patterns'))
        result = self.request(context=context)
        self.assertEqual(result['status'], 'completed', result)
        payload = result['result']['payload']
        self.assertEqual(payload['policySelections'], [])
        self.assertEqual(len(payload['goalEvaluations']), 1)
        self.assertEqual(payload['goalEvaluations'][0]['status'], 'covered')

    def test_catalog_restore(self) -> None:
        """Reject a modified catalog and preserve its immutable metadata."""
        from ddta_security.semantics import restore_semantics

        artifact = self.resolver.resolve().knowledge.artifact('security')
        metadata = artifact.metadata()['evaluationSemantics']
        metadata.pop('manifestPath')
        snapshot = restore_semantics(metadata)
        self.assertEqual(snapshot.metadata(), metadata)
        metadata['queries'].clear()
        self.assertTrue(snapshot.metadata()['queries'])
        with self.assertRaisesRegex(ValueError, 'digest'):
            restore_semantics(metadata)


if __name__ == '__main__':
    unittest.main(verbosity=2)
