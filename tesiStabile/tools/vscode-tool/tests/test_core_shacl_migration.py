"""Verify the normative CORE OWL and constraint expectations."""
import json
from collections import Counter
from hashlib import sha256
from importlib.util import find_spec
from pathlib import Path
import unittest

from rdflib import BNode, Graph, Namespace, RDF, URIRef
from rdflib.compare import isomorphic

from ddta_ontology.config import load_config_file
from ddta_ontology.workflow import generate_turtle, validate_sources
from ddta_shacl import Source, extract, inspect
from ddta_shacl.adapter import project_findings
from ddta_shacl.knowledge import acquire
from ddta_shacl.runtime import execute_native, native_results
from ddta_shacl.standard_validator import CONSTRAINTS, SH, TARGETS
from ddta_shacl.structural_generator import OntologySource, generate, load_rules
from ddta_diagnostics import load_catalog, load_policy
from ddta_vocabulary.api import OntologySource as VocabularySource, load_vocabulary

ROOT = Path(__file__).resolve().parents[3]
GUIDE = ROOT / 'ontologies/core/DDTA_CORE.md'
RULES = ROOT / 'tools/shacl-tool/standard/owl_to_shacl.yaml'
EXPECTATIONS = Path(__file__).parent / 'fixtures/core_constraint_expectations.json'
D = Namespace('https://w3id.org/ddta/core#')
PREFIX = '@prefix d: <https://w3id.org/ddta/core#> .\n'


def signatures(graph: Graph) -> Counter:
    """Normalize targets, paths, constraint values and native severity.

    Rule identity and bilingual text are checked by the profile validator.
    This oracle is limited to the constraint forms used by CORE.
    """
    result = Counter()
    targets = {shape for p in TARGETS for shape in graph.subjects(p, None)}
    for shape in targets:
        target = tuple(sorted((str(p), v.n3()) for p in TARGETS
                              for v in graph.objects(shape, p)))
        for part in [shape, *graph.objects(shape, SH.property)]:
            path = graph.value(part, SH.path)
            if isinstance(path, BNode):
                path = ('inverse', graph.value(path, SH.inversePath).n3())
            else:
                path = path.n3() if path is not None else None
            severity = str(graph.value(part, SH.severity) or SH.Violation)
            for pred in CONSTRAINTS:
                for value in graph.objects(part, pred):
                    parameter = (' '.join(str(graph.value(value, SH.select)).split())
                                 if pred == SH.sparql else value.n3())
                    result[(target, path, str(pred), parameter, severity)] += 1
    return result


def rule_examples() -> dict[str, tuple[str, str]]:
    """Return positive and negative cases that explicitly exercise all 38 targets.

    Each snippet uses d:Focus for the tested focus and d:A/d:B for other
    resources. The test renames these identities per case before composition.
    """
    examples = {
        'SystemShape': ('d:Focus a d:System ; d:hasPrimaryFunction d:A .', 'd:Focus a d:System .'),
        'FunctionDecompositionCycleShape': ('d:Focus a d:Function ; d:hasSubFunction d:A .', 'd:Focus a d:Function ; d:hasSubFunction d:Focus .'),
        'FunctionPrecedenceCycleShape': ('d:Focus a d:Function ; d:mustPrecede d:A .', 'd:Focus a d:Function ; d:mustPrecede d:Focus .'),
        'EnvironmentShape': ('d:Focus a d:Environment ; d:makesAvailable d:A . d:A a d:Resource .', 'd:Focus a d:Environment ; d:makesAvailable d:A .'),
        'ContractCompletenessShape': ('d:Focus a d:Contract ; d:hasContractElement d:A .', 'd:Focus a d:Contract .'),
        'ContractElementOccursIntervalShape': ('d:Focus a d:ContractElement ; d:minOccurs 0 ; d:maxOccurs 1 .', 'd:Focus a d:ContractElement ; d:minOccurs 2 ; d:maxOccurs 1 .'),
        'ContractElementDecompositionCycleShape': ('d:Focus a d:ContractElement ; d:hasSubContractElement d:A .', 'd:Focus a d:ContractElement ; d:hasSubContractElement d:Focus .'),
        'ContractElementMinOccursNonNegativeShape': ('d:Focus d:minOccurs 0 .', 'd:Focus d:minOccurs -1 .'),
        'ContractElementMaxOccursNonNegativeShape': ('d:Focus d:maxOccurs 1 .', 'd:Focus d:maxOccurs -1 .'),
        'StoreContainmentShape': ('d:Focus d:stores d:A .', 'd:Focus d:stores d:Focus .'),
        'BoundaryContainmentShape': ('d:Focus d:encloses d:A .', 'd:Focus d:encloses d:Focus .'),
        'ExplicitCommunicationFunctionShape': ('d:Focus a d:CommunicationFunction ; d:usesChannel d:A .', 'd:Focus a d:Function ; d:usesChannel d:A .'),
        'ProcessStepOwnershipShape': ('d:A d:hasStep d:Focus .', 'd:A d:hasStep d:Focus . d:B d:hasStep d:Focus .'),
        'ProcessStepSuccessorShape': ('d:A d:hasStep d:Focus,d:B . d:Focus d:hasNextStep d:B .', 'd:A d:hasStep d:Focus . d:B d:hasStep d:C . d:Focus d:hasNextStep d:C .'),
        'ResourceTypeAssignmentSubjectShape': ('d:Focus a d:Resource ; d:hasResourceType d:A .', 'd:Focus a d:Function ; d:hasResourceType d:A .'),
        'ResourceTypeAssignmentObjectShape': ('d:Focus a d:Resource ; d:hasResourceType d:A . d:A a d:ResourceType .', 'd:Focus a d:Resource ; d:hasResourceType d:A .'),
        'FunctionTypeReferenceShape': ('d:Focus a d:FunctionType ; d:hasReferenceInputContract d:A .', 'd:Focus d:hasReferenceInputContract d:A .'),
    }
    for parent, prop, name in (
        ('Function', 'hasInputContract', 'FunctionInputContract'),
        ('Function', 'hasOutputContract', 'FunctionOutputContract'),
        ('FunctionType', 'hasReferenceInputContract', 'FunctionTypeInputReference'),
        ('FunctionType', 'hasReferenceOutputContract', 'FunctionTypeOutputReference'),
    ):
        one = f'd:Focus a d:{parent} ; d:{prop} d:A .'
        examples[name + 'ClassShape'] = (one + ' d:A a d:Contract .', one)
        examples[name + 'MaximumShape'] = (one, f'd:Focus a d:{parent} ; d:{prop} d:A,d:B .')
    for end in ('Source', 'Destination'):
        base = 'd:Focus a d:CommunicationChannel'
        one = base + f' ; d:has{end} d:A .'
        examples[f'CommunicationChannel{end}MinimumShape'] = (one, base + ' .')
        examples[f'CommunicationChannel{end}MaximumShape'] = (one, base + f' ; d:has{end} d:A,d:B .')
    for cls in ('ContentType', 'FunctionType', 'ResourceType'):
        prop = 'specializes' + cls
        one = f'd:Focus a d:{cls} ; d:{prop} d:A .'
        examples[cls + 'SpecializationSubjectShape'] = (one, f'd:Focus d:{prop} d:A .')
        examples[cls + 'SpecializationObjectShape'] = (one + f' d:A a d:{cls} .', one)
        examples[cls + 'SpecializationShape'] = (one, f'd:Focus a d:{cls} ; d:{prop} d:Focus .')
    return examples


class CoreMigrationTests(unittest.TestCase):
    """Check every migrated constraint and the actual generated CORE vocabulary."""

    @classmethod
    def setUpClass(cls) -> None:
        """Generate OWL using the existing normative tool, without writing files."""
        config = load_config_file(ROOT / 'tools/ontology-tool/ontology-tool.yaml')
        cls.owl = generate_turtle(validate_sources([GUIDE], config)).turtle['core']
        cls.vocabulary = Graph().parse(data=cls.owl, format='turtle')
        cls.registry = load_vocabulary([
            VocabularySource('core', str(GUIDE), cls.vocabulary)
        ]).select_modules(['core'])
        cls.blocks = extract([Source('core', GUIDE)])
        cls.inspection = inspect(cls.blocks, cls.vocabulary, meta=False)

    def test_exact_constraints_and_current_owl(self) -> None:
        """SH-INT-08: check original and additional constraints and current OWL output bytes."""
        self.assertEqual(sha256(self.owl.encode()).hexdigest(),
                         '637e9615674677081c2d49c1ed59bd7c9ce1d0c33069553382b1de630516ee90')
        self.assertFalse(self.inspection.issues)
        self.assertEqual(self.inspection.vocabulary_status, 'passed')
        self.assertEqual(len(self.inspection.rules), 38)
        actual = sorted(json.dumps([key, count], ensure_ascii=False, sort_keys=True)
                        for key, count in signatures(self.inspection.graph).items())
        self.assertEqual(actual, json.loads(EXPECTATIONS.read_text(encoding='utf-8')))
        self.assertEqual(set(rule_examples()), {r.iri.rsplit('#', 1)[1]
                                               for r in self.inspection.rules})

    def test_static_composition(self) -> None:
        """SH-INT-08/GEN-08: compose actual CORE without synthetic vocabulary."""
        self.assertEqual(self.registry.active_modules, ('core',))
        self.assertTrue(isomorphic(self.registry.graph(), self.vocabulary))
        generated = generate([OntologySource('core', str(GUIDE), self.vocabulary)],
                             load_rules(RULES), meta=False)
        self.assertFalse(generated.inspection.issues)
        self.assertEqual(len(generated.catalog), 110)
        composed = inspect(self.blocks + tuple(dict.fromkeys(
            rule.block for rule in generated.inspection.rules)), self.vocabulary,
            meta=False)
        self.assertFalse(composed.issues)
        self.assertEqual(len(composed.rules), 148)
        self.assertFalse(composed.ok)  # No Meta-SHACL = no certification.

    @unittest.skipUnless(find_spec('pyshacl'), 'Actual pySHACL required')
    def test_real_core_composition_and_all_explicit_targets(self) -> None:
        """SH-INT-08: run positive and negative targets in a real composition."""
        shapes, metadata = acquire(self.registry, (('core', GUIDE),), RULES,
                                   mode='candidate')
        self.assertEqual(len(metadata['rules']), 148)
        project = Graph()
        expected = []
        # Distinct instance IRIs keep cases independent. Test all targets in a
        # single run instead of repeating 148 controls 76 times.
        for number, (name, pair) in enumerate(sorted(rule_examples().items())):
            for negative, snippet in enumerate(pair):
                instance_prefix = f'<urn:ddta:case:{number}:{negative}:'
                for local in ('Focus', 'A', 'B', 'C'):
                    import re
                    snippet = re.sub(rf'\bd:{local}\b', instance_prefix + local + '>', snippet)
                project.parse(data=PREFIX + snippet, format='turtle')
                expected.append((D[name], URIRef(instance_prefix[1:] + 'Focus'), bool(negative)))
        conforms, report = execute_native(project, self.vocabulary, shapes)
        self.assertFalse(conforms)
        actual = {(report.value(result, SH.sourceShape), report.value(result, SH.focusNode))
                  for result in native_results(report)}
        for shape, focus, should_fail in expected:
            with self.subTest(shape=shape, focus=focus):
                self.assertEqual((shape, focus) in actual, should_fail)
        policy_root = ROOT / 'tools/shacl-tool/ddta_shacl'
        policy = load_policy(policy_root / 'diagnostic-policy.yaml',
                             catalog=load_catalog(policy_root / 'diagnostic-catalog.yaml'))
        before = set(report)
        findings, errors = project_findings(project, shapes, report, metadata,
                                            policy, 'it')
        self.assertFalse(errors, errors)
        self.assertEqual(set(report), before)
        self.assertEqual(len(findings), len(native_results(report)))
        self.assertTrue(any(f['diagnostic']['severity'] == 'warning'
                            and f['diagnostic']['ruleId'] == str(D.ContractCompletenessShape)
                            for f in findings))
