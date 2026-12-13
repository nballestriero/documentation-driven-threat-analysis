"""SE-03.4: isolated candidate analysis, without execution assumptions."""
from pathlib import Path
import sys
import tempfile
import unittest

from rdflib import Graph, Namespace
from prepare import prepare

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'baseline/tesiStabile/tools'
sys.path[:0] = [str(ROOT / 'integration/overlay/tools' / name)
                for name in ('security-tool', 'common')] + [
    str(BASE / name) for name in ('ontology-tool', 'diagnostic-tool', 'pattern-tool')]
from ddta_security.path_analysis import analyze_paths, _scoped_view
from ddta_security.semantics import load_semantics
from ddta_security.occurrences import D, P
from ddta_process_paths import enumerate_paths
from pattern_engine import materialize

X = Namespace('urn:ddta:se034:')
EX = Namespace('https://example.org/ddta/plate-gate#')


class CandidateTests(unittest.TestCase):
    """Exercise the real catalog and the common path service together."""

    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        project = prepare(Path(tmp.name) / 'candidate')
        cls.knowledge = Graph()
        for path in (project / 'owl').glob('*.ttl'):
            cls.knowledge.parse(path)
        for name in ('crypto-security.ttl', 'context-types.ttl'):
            cls.knowledge.parse(project / 'normative' / name)
        cls.knowledge.parse(ROOT / 'examples/paths/ISOLATED_ALTERNATIVES_KNOWLEDGE.ttl')
        cls.snapshot = load_semantics(ROOT / 'ontologies/security/evaluation/manifest.yaml')

    def fixture(self):
        graph = Graph().parse(ROOT / 'examples/paths/ISOLATED_ALTERNATIVES.ttl')
        # An unrelated functional protection must remain model-wide only.
        graph += Graph().parse(ROOT / 'examples/plate-gate/02_ENCRYPTED.ttl')
        return graph

    def run_paths(self, graph):
        return analyze_paths(graph, self.knowledge, self.snapshot, X.Process)

    def test_isolation(self):
        """Each candidate sees only its accessed store and content."""
        result = self.run_paths(self.fixture())
        self.assertTrue(result['topologyComplete'])
        self.assertEqual(len(result['paths']), 2)
        for path in result['paths']:
            records = path['analysis']['payload']['securityEvidence']
            suffix = 'B' if path['branches'][0]['outcome'] == 'TRUE' else 'C'
            self.assertEqual({row['target'] for row in records},
                             {str(X['Store'+suffix]), str(X['Content'+suffix])})
            self.assertEqual(path['feasibility'], 'unknown')

    def test_function_not_step(self):
        """Global functional protection is not assigned to a branch."""
        result = self.run_paths(self.fixture())
        self.assertTrue(result['modelAnalysis']['payload']['effectRemovals'])
        for path in result['paths']:
            payload = path['analysis']['payload']
            self.assertFalse(payload['idealEffects'])
            self.assertFalse(payload['effectRemovals'])
            self.assertFalse(payload['goalEvaluations'])

    def test_handoffs(self):
        """Selected branch alone contributes its explicit access and port edges."""
        result = self.run_paths(self.fixture())
        for path in result['paths']:
            edges = path['analysis']['occurrenceEdges']
            suffix = 'B' if path['branches'][0]['outcome'] == 'TRUE' else 'C'
            self.assertIn([[str(X['Store'+suffix]), 'stored', str(X['Content'+suffix])],
                           [str(X[suffix]), 'output', str(X['Value'+suffix])]], edges)
            other = 'C' if suffix == 'B' else 'B'
            self.assertFalse(any(str(X[other]) in node for edge in edges for node in edge))

    def test_incomplete(self):
        """Incomplete prefixes never receive a complete-path payload."""
        graph = self.fixture()
        graph.remove((X.B, D.hasNextStep, X.Z))
        result = self.run_paths(graph)
        self.assertFalse(result['topologyComplete'])
        self.assertIsNone(result['paths'][0]['analysis'])
        self.assertIsNotNone(result['paths'][1]['analysis'])

    def test_missing_entry(self):
        """No entry means no candidate; global descriptive evidence survives."""
        graph = self.fixture()
        graph.remove((X.Process, P.hasInitialStep, None))
        result = self.run_paths(graph)
        self.assertFalse(result['topologyComplete'])
        self.assertFalse(result['paths'])
        self.assertTrue(result['modelAnalysis']['payload']['securityEvidence'])

    def test_same_destination(self):
        """Identical step sequences with distinct conditions remain distinct."""
        graph = self.fixture()
        graph.set((X.A, P.hasFalseNextStep, X.B))
        result = self.run_paths(graph)
        a, b = result['paths']
        self.assertNotEqual(a['id'], b['id'])
        self.assertEqual(a['steps'], b['steps'])
        self.assertEqual(a['analysis'], b['analysis'])
        view = materialize(graph, self.knowledge)
        paths = enumerate_paths(view, X.Process).paths
        scoped = _scoped_view(view, X.Process, paths[0])
        self.assertIn((X.A, P.hasTrueNextStep, X.B), scoped)
        self.assertNotIn((X.A, P.hasFalseNextStep, X.B), scoped)

    def test_no_invented_handoff(self):
        """Control traversal never becomes a data edge without contracts."""
        graph = self.fixture()
        graph.remove((X.B, P.declaresOutputContract, None))
        result = self.run_paths(graph)
        analysis = result['paths'][0]['analysis']
        self.assertFalse(analysis['occurrenceEdges'])
        self.assertIn((str(X.B), 'access-contract-unresolved'), analysis['accessIssues'])

    def test_determinism(self):
        """The two source graphs are unchanged and output is stable."""
        graph = self.fixture()
        before = set(graph), set(self.knowledge)
        self.assertEqual(self.run_paths(graph), self.run_paths(graph))
        self.assertEqual(before, (set(graph), set(self.knowledge)))

    def test_realizes_not_occurrence(self):
        """A process realizes a function without assigning it to either branch."""
        graph = self.fixture()
        graph.add((X.Process, D.realizesFunction, EX.EncryptPlateImage))
        result = self.run_paths(graph)
        self.assertTrue(result['modelAnalysis']['payload']['idealEffects'])
        self.assertTrue(all(not p['analysis']['payload']['idealEffects'] for p in result['paths']))


if __name__ == '__main__':
    unittest.main(verbosity=2)
