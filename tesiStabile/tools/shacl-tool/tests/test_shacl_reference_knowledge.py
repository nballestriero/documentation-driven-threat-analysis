"""Regression cases for WP02-BUG-01 (PM-02, KC-02, SH-INT-04/05).

The fixture is independent of SECURITY. All project sources are temporary;
no normative declaration is copied into the real project or framework.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import tempfile
import unittest

from rdflib import Graph, Namespace, RDF
from rdflib.namespace import SH

from ddta_shacl.adapter import ShaclAdapter
from ddta_workspace import ContextResolver, ProjectConfig, ProjectIndex
from ddta_workspace.analysis import EngineManager, EngineRequest
from ddta_workspace.context import AnalysisContext
from ddta_workspace.source_locator import locate


ROOT = Path(os.environ.get(
    'DDTA_TEST_FRAMEWORK_ROOT', str(Path(__file__).resolve().parents[3])
)).resolve()
EX = Namespace('urn:wp02:')
PREFIX = '@prefix ex: <urn:wp02:> .\n'
OWL = PREFIX + '''
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
ex:Device a owl:Class .
ex:DeviceType a owl:Class .
ex:SpecialType a owl:Class ; rdfs:subClassOf ex:DeviceType .
ex:Other a owl:Class .
ex:hasDeviceType a owl:ObjectProperty ;
    rdfs:domain ex:Device ; rdfs:range ex:DeviceType .
'''
REFERENCES = PREFIX + '''
ex:Optical a ex:DeviceType .
ex:Special a ex:SpecialType .
ex:Wrong a ex:Other .
'''
MODEL = PREFIX + 'ex:Camera a ex:Device ; ex:hasDeviceType ex:Optical .\n'


class ShaclReferenceKnowledgeTests(unittest.TestCase):
    """Exercise the shared index, knowledge capture and actual SHACL worker."""

    def setUp(self) -> None:
        """Create a fresh generic domain with explicit active/inactive sources."""
        directory = tempfile.TemporaryDirectory(prefix='ddta-wp02-bug01-')
        self.addCleanup(directory.cleanup)
        self.project = Path(directory.name).resolve()
        for name in ('owl', 'model', 'normative'):
            (self.project / name).mkdir()
        self.model = self.project / 'model/device.ttl'
        self.references = self.project / 'normative/active.ttl'
        self.inactive = self.project / 'normative/inactive.ttl'
        (self.project / 'owl/device.ttl').write_text(OWL, encoding='utf-8')
        (self.project / 'owl/inactive.ttl').write_text(
            PREFIX + '@prefix owl: <http://www.w3.org/2002/07/owl#> .\n'
            'ex:InactiveClass a owl:Class .\n', encoding='utf-8')
        self.references.write_text(REFERENCES, encoding='utf-8')
        self.inactive.write_text(
            PREFIX + 'ex:InactiveType a ex:DeviceType .\n', encoding='utf-8')
        self.model.write_text(MODEL, encoding='utf-8')
        config = {
            'project': 'wp02-shacl-reference-knowledge',
            'frameworkRoot': str(ROOT),
            'model': ['model/*.ttl'],
            'knowledge': [],
            'ontologyModules': {
                'device': 'owl/device.ttl', 'inactive': 'owl/inactive.ttl',
            },
            'activeModules': ['device'],
            'moduleKnowledge': {
                'device': ['normative/active.ttl'],
                'inactive': ['normative/inactive.ttl'],
            },
            'shacl': {
                'mode': 'candidate', 'generate': True, 'moduleSources': {},
            },
        }
        (self.project / 'ddta-project.yaml').write_text(
            json.dumps(config, indent=2), encoding='utf-8')
        self.manager = EngineManager(framework_root=ROOT)
        self.request = EngineRequest('shacl', timeout=90)

    def resolver(self) -> ContextResolver:
        """Acquire the fixture through DDTA rather than an artificial context.

        Returns:
            Resolver backed by the actual project index and knowledge service.
        """
        index = ProjectIndex(ProjectConfig.load(self.project))
        index.refresh()
        return ContextResolver(index)

    def context(self, resolver: ContextResolver) -> AnalysisContext:
        """Check the analysis prerequisites, independently of conformance.

        Args:
            resolver: Current project resolver.

        Returns:
            A complete context with verified generated rules.
        """
        ctx = resolver.resolve()
        self.assertTrue(ctx.full_model)
        self.assertIsNone(ctx.knowledge_error)
        self.assertIsNotNone(ctx.knowledge)
        self.assertEqual(set(ctx.knowledge.active_modules), {'device'})
        artifact = ctx.knowledge.artifact('shacl')
        self.assertIsNotNone(artifact)
        self.assertIsNone(artifact.error, artifact.error)
        self.assertTrue(artifact.metadata()['generation']['compositionVerified'])
        return ctx

    def run_shacl(self, ctx: AnalysisContext) -> dict:
        """Execute a real worker and require complete native report projection.

        Args:
            ctx: Captured project and knowledge.

        Returns:
            Completed engine result with its native RDF report.
        """
        result = self.manager.run(ctx, self.request)
        self.assertEqual(result['status'], 'completed', result)
        self.assertTrue(result['result']['projectionComplete'], result)
        self.assertEqual(result['result']['knowledgeRevision'],
                         ctx.knowledge.revision)
        return result

    def assert_conforms(self, result: dict) -> None:
        """Require positive native conformance and no projected findings."""
        self.assertTrue(result['result']['nativeConforms'], result['findings'])
        self.assertFalse(result['findings'], result)

    def assert_range_violation(self, result: dict, value: str) -> dict:
        """Require exactly one native class violation and its projected finding.

        Args:
            result: Completed worker result.
            value: Local name of the incompatible object in the fixture.

        Returns:
            Diagnostic for the actual range violation.
        """
        self.assertFalse(result['result']['nativeConforms'], result)
        report = Graph().parse(data=result['result']['nativeReport'],
                               format='turtle')
        nodes = list(report.subjects(RDF.type, SH.ValidationResult))
        self.assertEqual(len(nodes), 1, result)
        node = nodes[0]
        for predicate, expected in (
            (SH.focusNode, EX.Camera),
            (SH.resultPath, EX.hasDeviceType),
            (SH.value, EX[value]),
            (SH.sourceConstraintComponent, SH.ClassConstraintComponent),
        ):
            self.assertEqual(set(report.objects(node, predicate)), {expected})
        self.assertEqual(len(result['findings']), 1, result)
        diagnostic = result['findings'][0]['diagnostic']
        self.assertEqual(diagnostic['code'], 'SHACL-VIOLATION')
        return diagnostic

    def test_t01_t05_active_reference_type(self) -> None:
        """T01/T05: a specialist type needs no project-side duplication."""
        ctx = self.context(self.resolver())
        triple = (EX.Optical, RDF.type, EX.DeviceType)
        self.assertIn(triple, ctx.knowledge.reference_graph())
        self.assertNotIn(triple, ctx.knowledge.ontology_graph())
        self.assertNotIn(triple, ctx.snapshot.graph('model'))
        self.assert_conforms(self.run_shacl(ctx))

    def test_t02_type_declared_in_model(self) -> None:
        """T02: a project-side type declaration remains valid."""
        self.references.write_text(PREFIX, encoding='utf-8')
        self.model.write_text(MODEL + 'ex:Optical a ex:DeviceType .\n',
                              encoding='utf-8')
        ctx = self.context(self.resolver())
        self.assertNotIn((EX.Optical, RDF.type, EX.DeviceType),
                         ctx.knowledge.reference_graph())
        self.assert_conforms(self.run_shacl(ctx))

    def test_t03_t07_wrong_type_and_location(self) -> None:
        """T03/T07: a real violation anchors to the unsaved project object."""
        resolver = self.resolver()
        text = MODEL.replace('ex:Optical', 'ex:Wrong')
        resolver.index.update_buffer(self.model, text, 1)
        ctx = self.context(resolver)
        finding = self.assert_range_violation(self.run_shacl(ctx), 'Wrong')
        locations = locate(resolver.index, finding['semanticEvidence'],
                           revision=ctx.snapshot.revision)
        self.assertEqual(len(locations), 1)
        self.assertEqual(locations[0].path, self.model)
        start, end = locations[0].span
        self.assertEqual(text[start:end], 'ex:Wrong')
        self.assertEqual(self.model.read_text(encoding='utf-8'), MODEL)

    def test_t04_inactive_reference(self) -> None:
        """T04: a file belonging only to an inactive module is not evidence."""
        self.model.write_text(MODEL.replace('ex:Optical', 'ex:InactiveType'),
                              encoding='utf-8')
        ctx = self.context(self.resolver())
        self.assertNotIn((EX.InactiveType, RDF.type, EX.DeviceType),
                         ctx.knowledge.reference_graph())
        self.assert_range_violation(self.run_shacl(ctx), 'InactiveType')

    def test_t06_reference_only_focus(self) -> None:
        """T06: unrelated normative individuals are not project focus nodes.

        The project is valid even without reference knowledge, so baseline
        succeeds. An indiscriminate union of all references fails this case.
        """
        self.model.write_text(MODEL + 'ex:Optical a ex:DeviceType .\n',
                              encoding='utf-8')
        self.references.write_text(
            REFERENCES + 'ex:Ghost a ex:Device ; ex:hasDeviceType ex:Wrong .\n',
            encoding='utf-8')
        ctx = self.context(self.resolver())
        self.assertIn((EX.Ghost, EX.hasDeviceType, EX.Wrong),
                      ctx.knowledge.reference_graph())
        self.assertNotIn(EX.Ghost, set(ctx.snapshot.graph('model').all_nodes()))
        self.assert_conforms(self.run_shacl(ctx))

    def test_t08_reference_subclass(self) -> None:
        """T08: explicit subclass membership satisfies the range."""
        self.model.write_text(MODEL.replace('ex:Optical', 'ex:Special'),
                              encoding='utf-8')
        ctx = self.context(self.resolver())
        self.assertIn((EX.Special, RDF.type, EX.SpecialType),
                      ctx.knowledge.reference_graph())
        self.assert_conforms(self.run_shacl(ctx))

    def test_t09_no_range_inference(self) -> None:
        """T09: a property assertion cannot infer away its own missing type."""
        self.model.write_text(MODEL.replace('ex:Optical', 'ex:Undeclared'),
                              encoding='utf-8')
        ctx = self.context(self.resolver())
        self.assert_range_violation(self.run_shacl(ctx), 'Undeclared')

    def test_t10_input_isolation(self) -> None:
        """T10: direct execution cannot modify captured inputs or revisions."""
        ctx = self.context(self.resolver())
        graphs = (ctx.snapshot.graph('model'), ctx.knowledge.ontology_graph(),
                  ctx.knowledge.reference_graph(),
                  ctx.knowledge.artifact('shacl').graph())
        before = tuple(frozenset(graph) for graph in graphs)
        revision = ctx.knowledge.revision
        ShaclAdapter().run(ctx, {})
        after = (ctx.snapshot.graph('model'), ctx.knowledge.ontology_graph(),
                 ctx.knowledge.reference_graph(),
                 ctx.knowledge.artifact('shacl').graph())
        self.assertEqual(before, tuple(frozenset(graph) for graph in after))
        self.assertEqual(ctx.knowledge.revision, revision)

    def test_t12_reference_revision(self) -> None:
        """T12: saved reference changes produce a new coherent revision."""
        resolver = self.resolver()
        initial = self.context(resolver)
        initial_result = self.run_shacl(initial)
        self.references.write_text(
            REFERENCES.replace('ex:Optical a ex:DeviceType',
                               'ex:Optical a ex:Other'), encoding='utf-8')
        self.assertIn(self.references, resolver.index.refresh())
        changed = self.context(resolver)
        self.assertNotEqual(initial.knowledge.revision, changed.knowledge.revision)
        self.assertEqual(set(initial.knowledge.ontology_graph()),
                         set(changed.knowledge.ontology_graph()))
        self.assert_range_violation(self.run_shacl(changed), 'Optical')
        self.assertIn((EX.Optical, RDF.type, EX.DeviceType),
                      initial.knowledge.reference_graph())
        self.assert_conforms(initial_result)
        self.assert_conforms(self.run_shacl(initial))


if __name__ == '__main__':
    unittest.main(verbosity=2)
