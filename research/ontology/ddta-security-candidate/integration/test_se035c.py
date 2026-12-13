"""SE-03.5c: independent process invocation topology, PROCESS §9."""
from dataclasses import FrozenInstanceError
from pathlib import Path
import unittest

from rdflib import Graph, Literal, Namespace, RDF
from test_se033 import D, P, X, enumerate_paths
from ddta_process_paths import enumerate_composition


def process(graph: Graph, name: str):
    """Add a two-step process with an explicitly declared termination."""
    owner, start, end = (X[name], X[name + 'Start'], X[name + 'End'])
    graph.add((owner, RDF.type, D.Process))
    graph.add((owner, P.hasInitialStep, start))
    for step in (start, end):
        graph.add((owner, D.hasStep, step))
        graph.add((step, RDF.type, D.ProcessStep))
    graph.add((start, D.hasNextStep, end))
    graph.add((end, RDF.type, P.ControlNode))
    graph.add((end, P.controlKind, Literal('END_PROCESS')))
    return owner, start, end


def fixture():
    """Return caller and callee with a call but no containment relation."""
    graph = Graph()
    root, start, _ = process(graph, 'Root')
    child, _, _ = process(graph, 'Child')
    graph.add((start, P.invokesProcess, child))
    return graph, root, child


class InvocationTests(unittest.TestCase):
    """Verify local continuation and independent invocation references."""

    def test_local(self):
        graph, root, child = fixture()
        local = enumerate_paths(graph, root)
        self.assertTrue(local.complete)
        path = local.paths[0]
        self.assertEqual(path.steps, (str(X.RootStart), str(X.RootEnd)))
        self.assertEqual(path.invocations[0].process, str(child))
        self.assertNotIn(str(X.ChildStart), path.steps)

    def test_composition(self):
        graph, root, child = fixture()
        result = enumerate_composition(graph, root)
        self.assertTrue(result.complete)
        self.assertEqual({p.process for p in result.processes}, {str(root), str(child)})
        self.assertEqual(len(result.calls), 1)
        self.assertEqual(result.calls[0].path, enumerate_paths(graph, root).paths[0].id)
        self.assertFalse(result.calls[0].recursive)

    def test_containment_not_call(self):
        graph, root, child = fixture()
        graph.remove((None, P.invokesProcess, None))
        graph.add((root, P.hasSubProcess, child))
        result = enumerate_composition(graph, root)
        self.assertEqual(len(result.processes), 1)
        self.assertFalse(result.calls)

    def test_nested(self):
        graph, root, child = fixture()
        grandchild, _, _ = process(graph, 'Grandchild')
        graph.add((X.ChildStart, P.invokesProcess, grandchild))
        result = enumerate_composition(graph, root)
        self.assertTrue(result.complete)
        self.assertEqual(len(result.processes), 3)
        self.assertEqual(len(result.calls), 2)

    def test_missing_child_entry(self):
        graph, root, child = fixture()
        graph.remove((child, P.hasInitialStep, None))
        result = enumerate_composition(graph, root)
        self.assertTrue(enumerate_paths(graph, root).complete)
        self.assertFalse(result.complete)
        self.assertIn(f'{child}:missing-initial-step', result.issues)

    def test_invalid_call(self):
        graph, root, child = fixture()
        graph.add((X.RootStart, P.invokesProcess, root))
        result = enumerate_composition(graph, root)
        self.assertFalse(result.complete)
        self.assertFalse(result.calls)
        self.assertEqual(len(result.processes), 1)
        self.assertEqual(result.processes[0].paths[0].reason, 'invalid-invocation')

    def test_recursive(self):
        graph, root, child = fixture()
        graph.add((X.ChildStart, P.invokesProcess, root))
        result = enumerate_composition(graph, root)
        self.assertFalse(result.complete)
        self.assertEqual(len(result.processes), 2)
        self.assertTrue(all(call.recursive for call in result.calls))

    def test_self_call(self):
        graph, root, child = fixture()
        graph.set((X.RootStart, P.invokesProcess, root))
        result = enumerate_composition(graph, root)
        self.assertFalse(result.complete)
        self.assertTrue(result.calls[0].recursive)
        self.assertEqual(len(result.processes), 1)

    def test_branch_specific(self):
        graph, root, child = fixture()
        graph.remove((X.RootStart, D.hasNextStep, X.RootEnd))
        graph.add((X.RootStart, RDF.type, P.ControlNode))
        graph.add((X.RootStart, P.controlKind, Literal('XOR_SPLIT')))
        graph.remove((X.RootStart, P.invokesProcess, child))
        graph.add((root, D.hasStep, X.Call))
        graph.add((X.Call, RDF.type, D.ProcessStep))
        graph.add((X.Call, P.invokesProcess, child))
        graph.add((X.Call, D.hasNextStep, X.RootEnd))
        graph.add((X.RootStart, P.hasTrueNextStep, X.Call))
        graph.add((X.RootStart, P.hasFalseNextStep, X.RootEnd))
        result = enumerate_composition(graph, root)
        local = enumerate_paths(graph, root)
        self.assertTrue(result.complete)
        self.assertEqual(len(result.calls), 1)
        self.assertEqual(result.calls[0].path, local.paths[0].id)
        self.assertFalse(local.paths[1].invocations)

    def test_reused_callee(self):
        graph, root, child = fixture()
        graph.add((root, D.hasStep, X.CallAgain))
        graph.add((X.CallAgain, RDF.type, D.ProcessStep))
        graph.set((X.RootStart, D.hasNextStep, X.CallAgain))
        graph.add((X.CallAgain, D.hasNextStep, X.RootEnd))
        graph.add((X.CallAgain, P.invokesProcess, child))
        result = enumerate_composition(graph, root)
        self.assertEqual(len(result.processes), 2)
        self.assertEqual(len(result.calls), 2)
        self.assertEqual({c.step for c in result.calls}, {str(X.RootStart), str(X.CallAgain)})

    def test_determinism(self):
        graph, root, child = fixture()
        before = set(graph)
        result = enumerate_composition(graph, root)
        self.assertEqual(result, enumerate_composition(graph, root))
        self.assertEqual(before, set(graph))
        with self.assertRaises(FrozenInstanceError):
            result.complete = False
        previous = result.calls[0].path
        graph.set((X.RootStart, P.invokesProcess, root))
        self.assertNotEqual(previous, enumerate_paths(graph, root).paths[0].id)

    def test_plate(self):
        root = Path(__file__).resolve().parents[1]
        graph = Graph().parse(root / 'baseline/tesiStabile/tools/visualization-tool/tests/fixtures/process/examples/PLATE_GATE_PROCESS_TEST.ttl')
        plate = Namespace('https://example.org/ddta/plate-gate#')
        result = enumerate_composition(graph, plate.RecognizePlateNumberProcess)
        self.assertFalse(result.complete)
        self.assertEqual(len(result.calls), 2)
        self.assertTrue(enumerate_paths(graph, plate.RecognizePlateNumberProcess).complete)
        self.assertIn(f'{plate.PlateRetrainingProcess}:missing-initial-step', result.issues)

    def test_security_projection(self):
        from test_se034 import _scoped_view
        graph, root, child = fixture()
        path = enumerate_paths(graph, root).paths[0]
        scoped = _scoped_view(graph, root, path)
        self.assertNotIn((X.RootStart, P.invokesProcess, child), scoped)
        self.assertFalse(list(scoped.triples((X.ChildStart, None, None))))
        self.assertEqual(set(scoped.triples((None, D.hasNextStep, None))),
                         {(X.RootStart, D.hasNextStep, X.RootEnd)})


if __name__ == '__main__':
    unittest.main(verbosity=2)
