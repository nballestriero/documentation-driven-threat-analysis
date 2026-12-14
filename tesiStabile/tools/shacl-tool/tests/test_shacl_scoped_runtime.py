"""Native target-scope regressions for WP02-BUG-01 / SH-INT-04."""
from __future__ import annotations

import unittest

from rdflib import BNode, Graph, Literal, Namespace, RDF
from rdflib.compare import isomorphic
from rdflib.namespace import SH

from ddta_shacl.runtime import execute_native, native_results

EX = Namespace('urn:wp02:scope:')
PREFIX = ('@prefix ex: <urn:wp02:scope:> .\n'
          '@prefix sh: <http://www.w3.org/ns/shacl#> .\n'
          '@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .\n'
          '@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .\n')


def graph(text: str = '') -> Graph:
    """Parse an isolated local fixture, preserving RDF term kinds."""
    return Graph().parse(data=PREFIX + text, format='turtle')


class ScopedRuntimeTests(unittest.TestCase):
    """Exercise native focus selection, nested validation and report identity."""

    def run_scoped(self, project: Graph, shapes: Graph, refs: Graph,
                   vocabulary: Graph | None = None) -> tuple[bool, Graph]:
        """Execute on independent inputs and prove all originals are unchanged."""
        owl = graph() if vocabulary is None else vocabulary
        inputs = (project, owl, shapes, refs)
        before = tuple(frozenset(item) for item in inputs)
        result = execute_native(project, owl, shapes, references=refs)
        self.assertEqual(before, tuple(frozenset(item) for item in inputs))
        return result

    def focus_nodes(self, report: Graph, shape: str) -> set:
        """Read focus nodes of primary results from the native RDF report."""
        return {focus for node in native_results(report)
                if (node, SH.sourceShape, EX[shape]) in report
                for focus in report.objects(node, SH.focusNode)}

    def test_t13_class_targets_from_reference(self) -> None:
        """New class targets apply to described nodes, not reference-only objects."""
        model = graph('ex:Camera ex:label "model" ; ex:uses ex:Optical .')
        refs = graph('ex:Camera a ex:Device . ex:Ghost a ex:Device . '
                     'ex:Optical a ex:Device .')
        shapes = graph('ex:Required a sh:PropertyShape ; '
                       'sh:targetClass ex:Device ; sh:path ex:required ; '
                       'sh:minCount 1 .')
        conforms, report = self.run_scoped(model, shapes, refs)
        self.assertFalse(conforms)
        self.assertEqual(self.focus_nodes(report, 'Required'), {EX.Camera})

    def test_t14_property_targets_preserve_literals_and_blank_nodes(self) -> None:
        """Subjects/objects of asserted model predicates retain RDF identity."""
        model = graph('[] ex:uses "value" .')
        subject = next(model.subjects(EX.uses, None))
        self.assertIsInstance(subject, BNode)
        refs = graph('ex:Ghost ex:uses "unrelated" .')
        shapes = graph('ex:Subject a sh:NodeShape ; sh:targetSubjectsOf ex:uses ; '
                       'sh:class ex:Device . '
                       'ex:Object a sh:NodeShape ; sh:targetObjectsOf ex:uses ; '
                       'sh:nodeKind sh:IRI .')
        conforms, report = self.run_scoped(model, shapes, refs)
        self.assertFalse(conforms)
        self.assertEqual(self.focus_nodes(report, 'Subject'), {subject})
        self.assertEqual(self.focus_nodes(report, 'Object'), {Literal('value')})
        self.assertEqual(len(native_results(report)), 2)

    def test_t15_nested_values_are_not_filtered(self) -> None:
        """An invalid normative value still fails a nested project constraint."""
        model = graph('[] ex:uses ex:Wrong .')
        subject = next(model.subjects(EX.uses, None))
        refs = graph('ex:Wrong a ex:Other . ex:Right a ex:DeviceType .')
        shapes = graph('ex:Range a sh:PropertyShape ; '
                       'sh:targetSubjectsOf ex:uses ; sh:path ex:uses ; '
                       'sh:or ( [ sh:class ex:DeviceType ] '
                       '[ sh:class ex:Alternative ] ) .')
        conforms, report = self.run_scoped(model, shapes, refs)
        self.assertFalse(conforms)
        self.assertEqual(self.focus_nodes(report, 'Range'), {subject})
        results = native_results(report)
        self.assertEqual(len(results), 1)
        self.assertIn((results[0], SH.value, EX.Wrong), report)
        corrected = graph('[] ex:uses ex:Right .')
        conforms, report = self.run_scoped(corrected, shapes, refs)
        self.assertTrue(conforms)
        self.assertFalse(native_results(report))

    def test_t16_explicit_absent_target_remains_effective(self) -> None:
        """Explicit targetNode is intentional, including absent IRI targets."""
        model = graph('ex:Camera ex:label "model" .')
        refs = graph('ex:Ghost a ex:Device .')
        shapes = graph('ex:Required a sh:PropertyShape ; '
                       'sh:targetNode ex:Absent ; sh:path ex:required ; '
                       'sh:minCount 1 .')
        conforms, report = self.run_scoped(model, shapes, refs)
        self.assertFalse(conforms)
        self.assertEqual(self.focus_nodes(report, 'Required'), {EX.Absent})

    def test_t17_sparql_can_read_reference_facts(self) -> None:
        """SPARQL sees reference assertions but only pertinent root targets."""
        model = graph('ex:Camera ex:uses ex:Optical .')
        refs = graph('ex:Optical ex:approved true . ex:Ghost ex:uses ex:Unknown .')
        shapes = graph('''
ex:Check a sh:NodeShape ; sh:targetSubjectsOf ex:uses ;
    sh:sparql [ sh:select """
        PREFIX ex: <urn:wp02:scope:>
        SELECT $this ?value WHERE {
            $this ex:uses ?value .
            FILTER NOT EXISTS { ?value ex:approved true }
        }
    """ ] .
''')
        conforms, report = self.run_scoped(model, shapes, refs)
        self.assertTrue(conforms)
        self.assertFalse(native_results(report))
        conforms, report = self.run_scoped(
            model, shapes, graph('ex:Ghost ex:uses ex:Unknown .'))
        self.assertFalse(conforms)
        self.assertEqual(self.focus_nodes(report, 'Check'), {EX.Camera})

    def test_t18_native_equivalence_without_relevant_references(self) -> None:
        """Scoped and legacy native reports are isomorphic for unchanged targets."""
        model = graph('ex:Camera a ex:Device ; ex:uses ex:Unknown .')
        refs = graph('ex:Ghost ex:label "unrelated" .')
        owl = graph('ex:OwlNode a ex:Device .')
        shapes = graph('ex:Range a sh:PropertyShape ; sh:targetClass ex:Device ; '
                       'sh:path ex:uses ; sh:minCount 2 .')
        expected, report = execute_native(model, owl, shapes)
        actual, scoped = self.run_scoped(model, shapes, refs, owl)
        self.assertEqual(expected, actual)
        self.assertFalse(actual)
        self.assertEqual(self.focus_nodes(scoped, 'Range'),
                         {EX.Camera, EX.OwlNode})
        self.assertTrue(isomorphic(report, scoped))

    def test_t19_no_automatic_targets_from_unrelated_references(self) -> None:
        """An empty target set cannot turn into an unrestricted validation."""
        model = graph('ex:Camera ex:label "model" .')
        refs = graph('ex:Ghost a ex:Device ; ex:uses ex:Wrong .')
        shapes = graph('ex:Range a sh:PropertyShape ; '
                       'sh:targetSubjectsOf ex:uses ; sh:path ex:uses ; '
                       'sh:class ex:DeviceType .')
        conforms, report = self.run_scoped(model, shapes, refs)
        self.assertTrue(conforms)
        self.assertFalse(native_results(report))


if __name__ == '__main__':
    unittest.main(verbosity=2)
