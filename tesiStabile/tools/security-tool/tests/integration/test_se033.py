"""SE-03.3: general PROCESS path enumeration acceptance tests."""
from pathlib import Path
import sys
import unittest
from dataclasses import FrozenInstanceError

from rdflib import Graph, Literal, Namespace, RDF

sys.path.insert(0, str(Path(__file__).resolve().parent / 'overlay/tools/common'))
from ddta_process_paths import enumerate_paths
from ddta_process_paths.paths import D, P

X = Namespace('urn:ddta:path:')


class PathTests(unittest.TestCase):
    """Check topology, provenance and explicit boundaries of the service."""

    def fixture(self, names='ABZ') -> Graph:
        """Create a documented process with an explicit entry and exit."""
        graph = Graph()
        graph.add((X.Process, RDF.type, D.Process))
        graph.add((X.Process, P.hasInitialStep, X.A))
        for name in names:
            graph.add((X.Process, D.hasStep, X[name]))
            graph.add((X[name], RDF.type, D.ProcessStep))
        self.control(graph, X.Z, 'END_PROCESS')
        return graph

    @staticmethod
    def control(graph, node, kind):
        """Declare a control node with its documented kind."""
        graph.add((node, RDF.type, P.ControlNode))
        graph.set((node, P.controlKind, Literal(kind)))

    @staticmethod
    def edge(graph, source, target):
        """Declare a direct sequence, not a data transfer."""
        graph.add((source, D.hasNextStep, target))

    def xor(self):
        """Two independent decision occurrences, with an explicit merge."""
        graph = self.fixture('ABCDEFGZ')
        for node in (X.A, X.D):
            self.control(graph, node, 'XOR_SPLIT')
        self.control(graph, X.G, 'XOR_MERGE')
        for node, a, b in ((X.A, X.B, X.C), (X.D, X.E, X.F)):
            graph.add((node, P.hasTrueNextStep, a))
            graph.add((node, P.hasFalseNextStep, b))
            graph.add((node, P.evaluatesCondition, X.Criterion))
        for a,b in ((X.B,X.D),(X.C,X.D),(X.E,X.G),(X.F,X.G),(X.G,X.Z)):
            self.edge(graph,a,b)
        return graph

    def test_linear(self):
        """A documented sequence produces one complete candidate."""
        graph = self.fixture()
        self.edge(graph,X.A,X.B)
        self.edge(graph,X.B,X.Z)
        result = enumerate_paths(graph,X.Process)
        self.assertTrue(result.complete)
        self.assertEqual(result.paths[0].steps, tuple(map(str,(X.A,X.B,X.Z))))

    def test_xor(self):
        """Each decision occurrence retains its branch and criterion."""
        result = enumerate_paths(self.xor(),X.Process)
        self.assertTrue(result.complete)
        self.assertEqual(len(result.paths),4)
        self.assertEqual(len({p.id for p in result.paths}),4)
        self.assertEqual({tuple(b.outcome for b in p.branches) for p in result.paths},
                         {('TRUE','TRUE'),('TRUE','FALSE'),('FALSE','TRUE'),('FALSE','FALSE')})
        self.assertTrue(all(b.condition==str(X.Criterion) for p in result.paths for b in p.branches))

    def test_materialized(self):
        """Inferred superproperties do not duplicate qualified branches."""
        graph = self.xor()
        expected = enumerate_paths(graph,X.Process)
        for prop in (P.hasTrueNextStep,P.hasFalseNextStep):
            for a,b in list(graph.subject_objects(prop)):
                self.edge(graph,a,b)
        self.assertEqual(expected,enumerate_paths(graph,X.Process))

    def test_same_destination(self):
        """Different outcomes may lead to the same step, not the same path."""
        graph = self.fixture('AZ')
        self.control(graph,X.A,'XOR_SPLIT')
        for prop in (P.hasTrueNextStep,P.hasFalseNextStep):
            graph.add((X.A,prop,X.Z))
        paths = enumerate_paths(graph,X.Process).paths
        self.assertEqual(len(paths),2)
        self.assertEqual(paths[0].steps,paths[1].steps)
        self.assertNotEqual(paths[0].id,paths[1].id)

    def test_unqualified(self):
        """An XOR without binary labels retains unqualified alternatives."""
        graph = self.fixture()
        self.control(graph,X.A,'XOR_SPLIT')
        self.edge(graph,X.A,X.B)
        self.edge(graph,X.A,X.Z)
        self.edge(graph,X.B,X.Z)
        result=enumerate_paths(graph,X.Process)
        self.assertTrue(result.complete)
        self.assertEqual({b.outcome for p in result.paths for b in p.branches},{'UNQUALIFIED'})

    def test_missing_entry(self):
        """No inferred entry from graph topology."""
        graph=self.fixture()
        graph.remove((X.Process,P.hasInitialStep,None))
        self.assertEqual(enumerate_paths(graph,X.Process).issues,('missing-initial-step',))

    def test_multiple_entries(self):
        """Independent starts are not fabricated XOR branches."""
        graph=self.fixture()
        graph.add((X.Process,P.hasInitialStep,X.B))
        self.assertFalse(enumerate_paths(graph,X.Process).complete)
        self.assertFalse(enumerate_paths(graph,X.Process).paths)

    def test_cycle(self):
        """A cycle terminates enumeration with an incomplete prefix."""
        graph=self.fixture()
        self.edge(graph,X.A,X.B)
        self.edge(graph,X.B,X.A)
        result=enumerate_paths(graph,X.Process)
        self.assertFalse(result.complete)
        self.assertEqual(result.paths[0].reason,'cycle-unsupported')

    def test_concurrent(self):
        """Concurrency cannot masquerade as an alternative."""
        graph=self.fixture()
        self.control(graph,X.A,'CONCURRENT_SPLIT')
        graph.add((X.A,P.hasParticipantStep,X.B))
        self.edge(graph,X.A,X.Z)
        self.assertEqual(enumerate_paths(graph,X.Process).paths[0].reason,'concurrent-control-unsupported')

    def test_invocation(self):
        """An invocation is not silently treated as a plain step."""
        graph=self.fixture()
        graph.add((X.A,P.invokesProcess,X.Other))
        self.assertEqual(enumerate_paths(graph,X.Process).paths[0].reason,'invalid-invocation')

    def test_invalid_binary(self):
        """A missing polarity cannot be silently ignored."""
        graph=self.xor()
        graph.remove((X.A,P.hasFalseNextStep,None))
        self.assertEqual(enumerate_paths(graph,X.Process).paths[0].reason,'invalid-binary-branches')

    def test_outside(self):
        """Cross-process succession is not a local execution path."""
        graph=self.fixture()
        self.edge(graph,X.A,X.Other)
        self.assertEqual(enumerate_paths(graph,X.Process).paths[0].reason,'successor-outside-process')

    def test_ordinary_fork(self):
        """An ordinary step with two successors has no declared XOR."""
        graph=self.fixture()
        self.edge(graph,X.A,X.B)
        self.edge(graph,X.A,X.Z)
        self.assertEqual(enumerate_paths(graph,X.Process).paths[0].reason,'ambiguous-successors')

    def test_leaf(self):
        """An undocumented exit is not an explicit END_PROCESS."""
        graph=self.fixture()
        self.assertEqual(enumerate_paths(graph,X.Process).paths[0].reason,'missing-declared-exit')

    def test_plate_fixture(self):
        """The caller continues; the unelaborated callee is a separate analysis."""
        root = Path(__file__).resolve().parents[1]
        fixture = (root / "baseline/tesiStabile/tools/visualization-tool/tests/"
                   "fixtures/process/examples/PLATE_GATE_PROCESS_TEST.ttl")
        graph = Graph().parse(fixture)
        plate = Namespace("https://example.org/ddta/plate-gate#")
        result = enumerate_paths(graph, plate.RecognizePlateNumberProcess)
        self.assertTrue(result.complete)
        self.assertEqual(len(result.paths), 6)
        self.assertTrue(all(p.status == "candidate" for p in result.paths))
        self.assertEqual(sum(bool(p.invocations) for p in result.paths), 2)
        self.assertEqual({p.steps[2:4] for p in result.paths}, {
            (str(plate.ExtractPlateNumberStep), str(plate.VerifyPlateNumberStep)),
            (str(plate.VerifyPlateNumberStep), str(plate.ExtractPlateNumberStep))})

    def test_immutable(self):
        """Input is unchanged and the result is stable and frozen."""
        graph=self.xor()
        before=set(graph)
        result=enumerate_paths(graph,X.Process)
        self.assertEqual(before,set(graph))
        self.assertEqual(result,enumerate_paths(graph,X.Process))
        with self.assertRaises(FrozenInstanceError):
            result.paths[0].status='changed'


if __name__ == '__main__':
    unittest.main(verbosity=2)
