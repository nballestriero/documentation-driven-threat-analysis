"""SEC-W-07/08: selected process through the real registered worker."""
from pathlib import Path
import json
import unittest

from rdflib import Graph, Namespace, URIRef
import test_se07a as base
from prepare import ROOT

X = Namespace('urn:ddta:function-use:')
D = Namespace('https://w3id.org/ddta/core#')
S = Namespace('https://w3id.org/ddta/security#')


class ProcessWorkerTests(unittest.TestCase):
    """Use SE-07A's disposable workspace and actual worker transport."""

    setUpClass = classmethod(base.SecurityWorkerTests.setUpClass.__func__)
    setUp = base.SecurityWorkerTests.setUp
    request = base.SecurityWorkerTests.request

    def select(self, filename: str = 'WRONG_BRANCH_FUNCTION_USE', *,
               incomplete: bool = False) -> None:
        """Replace an unsaved model buffer with a documented path fixture."""
        graph = Graph().parse(ROOT / f'examples/security/paths/{filename}.ttl')
        graph.add((X.Ciphertext, S.requiresGoal, S.Confidentiality))
        if incomplete:
            graph.remove((X.S1, D.hasNextStep, None))
        version = self.server.index.documents[self.model].version or 0
        self.server.index.update_buffer(self.model, graph.serialize(format='turtle'),
                                        version + 1)

    def run_path(self, **options: object) -> dict:
        """Request a process and require successful technical execution."""
        response = self.request({'processIri': str(X.P), **options})
        self.assertEqual(response['status'], 'completed', response)
        return response

    @staticmethod
    def branch(result: dict, outcome: str) -> dict:
        """Identify a candidate by the preserved branch outcome."""
        return next(p for p in result['paths']
                    if p['branches'][0]['outcome'] == outcome)

    def test_native_equivalence(self) -> None:
        """SEC-W-07: preserve the entire native envelope and global result."""
        from ddta_security.path_analysis import analyze_paths
        from ddta_security.semantics import restore_semantics
        from pattern_knowledge import restore

        self.select()
        context = self.resolver.resolve()
        knowledge = context.knowledge
        metadata = knowledge.artifact('security').metadata()
        captured = metadata['evaluationSemantics']
        captured.pop('manifestPath')
        component = knowledge.artifact('patterns')
        patterns = {entry['id']: restore(component.graph(), entry)
                    for entry in component.metadata()['patterns']}
        native = analyze_paths(
            context.snapshot.graph('model'), knowledge.comparison_graph(),
            restore_semantics(captured), X.P, evaluate_goals=True,
            patterns=patterns, requirement_policies=metadata['policies'],
            modules=knowledge.active_modules,
        )
        selected = self.run_path()['result']
        self.assertEqual(selected, json.loads(json.dumps(native)))
        global_only = self.request()
        self.assertEqual(global_only['status'], 'completed', global_only)
        self.assertEqual(selected['modelAnalysis'], global_only['result'])
        self.assertNotIn('paths', global_only['result'])

    def test_branch_scopes(self) -> None:
        """SEC-W-08: distinguish global evidence and conditional findings."""
        self.select()
        response = self.run_path()
        result = response['result']
        self.assertTrue(result['modelAnalysis']['payload']['effectRemovals'])
        yes, no = (self.branch(result, outcome) for outcome in ('TRUE', 'FALSE'))
        for path, expected in ((yes, 'covered'), (no, 'notDemonstrated')):
            self.assertEqual(path['feasibility'], 'unknown')
            self.assertEqual(path['functionalUse']['runtimeEffectState'], 'unknown')
            hypothesis = path['functionalUse']['hypothesis']
            self.assertFalse(hypothesis['payload']['effectRemovals'])
            row = next(r for r in hypothesis['payload']['goalEvaluations']
                       if r['target'] == str(X.Ciphertext))
            self.assertEqual(row['status'], expected)
            self.assertFalse(path['analysis']['payload']['goalEvaluations'])
        diagnostics = [r['diagnostic'] for r in response['findings']]
        scoped = [d for d in diagnostics
                  if d.get('evaluationScope', {}).get('kind') == 'conditional-functional'
                  and d['code'] == 'SEC-GOAL-NOT-DEMONSTRATED']
        self.assertTrue(scoped, diagnostics)
        self.assertTrue(all(d['evaluationScope']['pathId'] == no['id']
                            and d['evaluationScope']['process'] == str(X.P)
                            and d['evaluationScope']['runtimeEffectState'] == 'unknown'
                            for d in scoped))

    def test_incomplete_prefix(self) -> None:
        """SEC-W-08: incomplete topology remains explicit, not coverage."""
        self.select('CONDITIONAL_FUNCTION_USE', incomplete=True)
        response = self.run_path()
        result = response['result']
        self.assertFalse(result['topologyComplete'])
        yes = self.branch(result, 'TRUE')
        self.assertIsNone(yes['analysis'])
        self.assertIsNone(yes['functionalUse']['hypothesis'])
        self.assertTrue(any(r['diagnostic']['code'] == 'SEC-PATH-INCOMPLETE'
                            and r['diagnostic']['evaluationScope']['pathId'] == yes['id']
                            for r in response['findings']))

    def test_invalid_selector(self) -> None:
        """SEC-W-07: no guessing a process or silently using global scope."""
        self.select()
        context = self.resolver.resolve()
        for value in (None, [], '', 'P', 'urn:bad space', str(X.F), str(X.Absent)):
            with self.subTest(value=value):
                result = self.request({'processIri': value}, context=context)
                self.assertEqual(result['status'], 'failed', result)
                self.assertIn('error', result)

    def test_classification(self) -> None:
        """SEC-W-04/08: changing severity cannot alter path payloads."""
        self.select()
        design, review = self.run_path(), self.run_path(diagnosticPolicy='review')
        self.assertEqual(design['result'], review['result'])
        left = [f['diagnostic'] for f in design['findings']]
        right = [f['diagnostic'] for f in review['findings']]
        self.assertEqual(len(left), len(right))
        self.assertTrue(left)
        for first, second in zip(left, right):
            self.assertEqual(first['evaluationScope'], second['evaluationScope'])
            self.assertEqual(first['semanticEvidence'], second['semanticEvidence'])
        self.assertTrue(any(a['severity'] != b['severity'] for a, b in zip(left, right)))

    def test_buffer_revision(self) -> None:
        """KC-07: a new buffer changes the selected path, not old snapshots."""
        self.select()
        old = self.resolver.resolve()
        before = self.request({'processIri': str(X.P)}, context=old)
        self.assertEqual(before['status'], 'completed', before)
        self.select('COMMON_ENCRYPTION_FUNCTION_USE')
        after = self.run_path()
        self.assertNotEqual(before['result'], after['result'])
        self.assertEqual(self.request({'processIri': str(X.P)}, context=old), before)
        no = self.branch(after['result'], 'FALSE')
        self.assertEqual(no['functionalUse']['hypothesis']['payload']['goalEvaluations'][0]['status'],
                         'covered')


if __name__ == '__main__':
    unittest.main(verbosity=2)
