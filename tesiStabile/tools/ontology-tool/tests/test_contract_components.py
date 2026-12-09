"""Focused tests of the separable comparator responsibilities (RC-*)."""
import unittest
from rdflib import Graph, Literal, Namespace
from ddta_ontology.reference_comparison import compare, D
from ddta_ontology.contracts.structure import ancestors, contract_paths, ContractGraphs
from ddta_ontology.contracts.cardinality import bound
from ddta_ontology.contracts.matching import build_problem, optimal_mappings
from ddta_ontology.contracts.model import ComparisonJob

E = Namespace("urn:component:")


class ContractComponentTests(unittest.TestCase):
    def test_closure_cycle(self) -> None:
        """RC-SEL-02: closure is reflexive, transitive and cycle-safe."""
        graph = Graph()
        for a, b in [(E.A, E.B), (E.B, E.C), (E.C, E.A)]:
            graph.add((a, D.specializesFunctionType, b))
        self.assertEqual(ancestors(graph, E.A, D.specializesFunctionType), {E.A, E.B, E.C})

    def test_path_order(self) -> None:
        """RC-STRUCT-01, RC-LIMIT-01: preserve parent-first occurrences and guard limits."""
        graph = Graph()
        for t in [(E.R, D.hasContractElement, E.A), (E.R, D.hasContractElement, E.B),
                  (E.A, D.hasSubContractElement, E.C), (E.B, D.hasSubContractElement, E.C)]:
            graph.add(t)
        self.assertEqual(contract_paths(graph, E.R, 4), [(E.A,), (E.A, E.C), (E.B,), (E.B, E.C)])
        with self.assertRaises(ValueError):
            contract_paths(graph, E.R, 3)
        graph.add((E.C, D.hasSubContractElement, E.A))
        with self.assertRaises(ValueError):
            contract_paths(graph, E.R, 100)

    def test_bound_validation(self) -> None:
        """RC-CARD-01: distinguish missing, zero, invalid and multiple bounds."""
        graph = Graph()
        self.assertIsNone(bound(graph, E.A, D.minOccurs))
        graph.add((E.A, D.minOccurs, Literal(0)))
        self.assertEqual(bound(graph, E.A, D.minOccurs), 0)
        graph.add((E.A, D.minOccurs, Literal(1)))
        with self.assertRaises(ValueError):
            bound(graph, E.A, D.minOccurs)
        for value in (Literal(-1), Literal(True), Literal("1")):
            graph.set((E.A, D.minOccurs, value))
            with self.assertRaises(ValueError):
                bound(graph, E.A, D.minOccurs)

    def test_optimal_search(self) -> None:
        """RC-MATCH-04, RC-LIMIT-02: preserve both optima and reject incomplete search."""
        project, knowledge = Graph(), Graph()
        knowledge.add((E.A, D.hasContentType, E.T))
        knowledge.add((E.B, D.hasContentType, E.U))
        project.add((E.X, D.hasContentType, E.T))
        project.add((E.Z, D.hasContentType, E.T))
        project.add((E.Y, D.hasContentType, E.U))
        graphs = ContractGraphs(project, knowledge)
        entry = dict(direction="output", functionType=str(E.Owner), reference=str(E.R), concrete=str(E.C), matches=[], status="available")
        job = ComparisonJob(entry, [(E.A,), (E.B,)], [(E.X,), (E.Y,), (E.Z,)])
        problem = build_problem(graphs, [job])
        solutions = optimal_mappings(graphs, problem, 100)
        self.assertEqual(len(solutions), 2)
        self.assertEqual({m[0, (E.A,)] for m in solutions}, {(E.X,), (E.Z,)})
        self.assertTrue(all(m[0, (E.B,)] == (E.Y,) for m in solutions))
        with self.assertRaises(OverflowError):
            optimal_mappings(graphs, problem, 1)

    def test_incomparable_owners(self) -> None:
        """RC-SEL-05, RC-SEL-08: retain unrelated references without fusion."""
        project, knowledge = Graph(), Graph()
        for owner, reference in [(E.A, E.RA), (E.B, E.RB)]:
            project.add((E.F, D.hasFunctionType, owner))
            knowledge.add((owner, D.hasReferenceOutputContract, reference))
        result = compare(project, knowledge, E.F)
        self.assertEqual({c["reference"] for c in result["comparisons"]}, {str(E.RA), str(E.RB)})
        self.assertEqual(len(result["comparisons"]), 2)

    def test_single_function_scope(self) -> None:
        """RC-API-05: do not analyze other functions in the same graph."""
        project, knowledge = Graph(), Graph()
        project.add((E.OtherFunction, D.hasFunctionType, E.Type))
        knowledge.add((E.Type, D.hasReferenceOutputContract, E.R))
        self.assertEqual(compare(project, knowledge, E.F)["comparisons"], [])
        self.assertEqual(len(compare(project, knowledge, E.OtherFunction)["comparisons"]), 1)
