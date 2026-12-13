"""SE-03.5d: finite cycle summaries, without assumed termination."""
import unittest
from rdflib import RDF
from test_se033 import D, P, X, enumerate_paths
import test_se033 as fixtures
from ddta_process_paths import enumerate_composition


class CycleTests(unittest.TestCase):
    """Exercise qualified exits, self loops and independent regions."""

    def fixture(self):
        """A enters B; C decides whether to repeat B or leave for Z."""
        g = fixtures.PathTests().fixture('ABCZ')
        fixtures.PathTests.control(g, X.C, 'XOR_SPLIT')
        for a,b in [(X.A,X.B),(X.B,X.C)]:
            g.add((a,D.hasNextStep,b))
        g.add((X.C,P.hasTrueNextStep,X.B))
        g.add((X.C,P.hasFalseNextStep,X.Z))
        g.add((X.C,P.evaluatesCondition,X.Repeat))
        return g

    def test_region(self):
        g = self.fixture()
        r = enumerate_paths(g,X.Process)
        self.assertFalse(r.complete)
        c, = r.cycles
        self.assertEqual(c.members, tuple(map(str,(X.B,X.C))))
        self.assertEqual(c.entries[0].source,str(X.A))
        self.assertEqual(c.exits[0].target,str(X.Z))
        self.assertEqual(c.exits[0].outcome,'FALSE')
        self.assertEqual(c.exits[0].condition,str(X.Repeat))
        self.assertEqual(c.iteration_count,'unknown')
        self.assertEqual(len(c.internal),2)
        self.assertEqual(len(c.witness_paths),1)
        self.assertEqual({p.status for p in r.paths},{'candidate','incomplete'})

    def test_self_loop(self):
        g = fixtures.PathTests().fixture('AZ')
        g.add((X.A,D.hasNextStep,X.A))
        c, = enumerate_paths(g,X.Process).cycles
        self.assertTrue(c.contains_initial_step)
        self.assertFalse(c.exits)
        self.assertEqual(c.members,(str(X.A),))

    def test_determinism(self):
        g = self.fixture()
        before = set(g)
        r = enumerate_paths(g,X.Process)
        self.assertEqual(r,enumerate_paths(g,X.Process))
        self.assertEqual(before,set(g))
        for a,b in list(g.subject_objects(P.hasTrueNextStep))+list(g.subject_objects(P.hasFalseNextStep)):
            g.add((a,D.hasNextStep,b))
        self.assertEqual(r,enumerate_paths(g,X.Process))

    def test_composition(self):
        r = enumerate_composition(self.fixture(),X.Process)
        self.assertFalse(r.complete)
        self.assertEqual(len(r.processes[0].cycles),1)

    def test_acyclic(self):
        g = fixtures.PathTests().fixture('AZ')
        g.add((X.A,D.hasNextStep,X.Z))
        self.assertFalse(enumerate_paths(g,X.Process).cycles)

    def test_two_regions(self):
        g = self.fixture()
        g.remove((X.C,P.hasFalseNextStep,X.Z))
        g.add((X.Process,D.hasStep,X.E))
        g.add((X.E, RDF.type,D.ProcessStep))
        fixtures.PathTests.control(g,X.E,'XOR_SPLIT')
        g.add((X.C,P.hasFalseNextStep,X.E))
        g.add((X.E,P.hasTrueNextStep,X.E))
        g.add((X.E,P.hasFalseNextStep,X.Z))
        r = enumerate_paths(g,X.Process)
        self.assertEqual(len(r.cycles),2)
        self.assertEqual(r.cycles[1].members,(str(X.E),))


if __name__ == '__main__':
    unittest.main()
