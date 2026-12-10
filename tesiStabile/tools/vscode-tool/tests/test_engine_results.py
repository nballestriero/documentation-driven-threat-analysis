"""Contract conformance without engine-specific dispatch."""
import unittest
from ddta_engine.base import DDTAEngine
from ddta_engine.protocol import decode_json, validate, validate_result
from ddta_workspace.engine_results import project_findings


class EngineResultTests(unittest.TestCase):
    """Verify mandatory format, template and evidence validation."""

    def setUp(self) -> None:
        self.finding = {"code": "TEST", "severity": "warning", "message": "Keep"}
        self.result = {"protocolVersion": 1, "findings": [{"diagnostic": self.finding}],
                       "payload": {"arbitrary": 2}}

    def test_native_projection(self) -> None:
        """INT-API-01/02: independent payload and preserved findings."""
        self.assertEqual(project_findings(self.result), self.result["findings"])
        self.assertEqual(project_findings(dict(self.result, findings=[])), [])

    def test_invalid_result(self) -> None:
        """INT-API-03: reject unsupported versions and malformed transport."""
        for bad in ({}, dict(self.result, protocolVersion=2),
                    dict(self.result, findings=[{}]), dict(self.result, payload=[]),
                    dict(self.result, extra=1),
                    dict(self.result, findings=[{"diagnostic": dict(self.finding, severity="other")}])):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                project_findings(bad)

    def test_template(self) -> None:
        """INT-API-04: template calls only the specialist hook and validates result."""
        result = self.result
        class Demo(DDTAEngine):
            def analyze(self, context, options):
                return {"findings": result["findings"],
                        "payload": {"context": context, **options}}
        envelope = Demo().run(7, {"x": 1})
        self.assertEqual(envelope["payload"], {"context": 7, "x": 1})
        self.assertEqual(envelope["protocolVersion"], 1)
        with self.assertRaises(TypeError):
            DDTAEngine()
        class Invalid(DDTAEngine):
            def analyze(self, context, options):
                return {}
        with self.assertRaises(ValueError):
            Invalid().run(None, {})

    def test_evidence(self) -> None:
        """INT-API-03: reuse the existing evidence validator, not a second schema."""
        invalid = dict(self.result, findings=[{"diagnostic": dict(
            self.finding, semanticEvidence=[{"kind": "triple"}])}])
        with self.assertRaises(ValueError):
            validate_result(invalid)

    def test_manifest(self) -> None:
        """INT-API-04: accept arbitrary registered module names, reject invalid fields."""
        validate("manifest", {"protocolVersion": 1, "engines": {"new": {"module": "new.adapter"}}})
        with self.assertRaises(ValueError):
            validate("manifest", {"protocolVersion": 1, "engines": {"new": {"module": "new.adapter", "resultFormat": "special"}}})

    def test_current_manifest_adapters(self) -> None:
        """INT-API-04: current registered adapters use the shared template.

        Check the real manifest and delegation, not a copied entry point.
        A static import check covers direct dependencies on editor services;
        functional tests separately verify semantic evidence and isolation.
        """
        import ast
        import importlib
        from pathlib import Path
        from unittest.mock import patch

        from ddta_workspace.analysis import load_registry

        tools = Path(__file__).resolve().parents[2]
        specs = load_registry(tools / 'vscode-tool/server/engines.json')
        expected = {
            'contracts': ('ontology-tool', 'ContractsAdapter'),
            'vocabulary': ('vocabulary-tool', 'VocabularyAdapter'),
            'shacl': ('shacl-tool', 'ShaclAdapter'),
            'patterns': ('pattern-tool', 'PatternAdapter'),
        }
        for name, (directory, adapter_name) in expected.items():
            with self.subTest(engine=name):
                spec = specs[name]
                module = importlib.import_module(spec.module)
                path = Path(module.__file__).resolve()
                self.assertTrue(path.is_relative_to(tools / directory))
                self.assertIn(tools / directory, spec.import_roots)
                adapter = getattr(module, adapter_name)
                self.assertTrue(issubclass(adapter, DDTAEngine))
                self.assertIs(adapter.run, DDTAEngine.run)
                context, options = object(), {'test': True}
                with patch.object(DDTAEngine, 'run', autospec=True,
                                  return_value=self.result) as run:
                    self.assertIs(module.analyze(context, options), self.result)
                    run.assert_called_once()
                    instance, supplied_context, supplied_options = run.call_args.args
                    self.assertIsInstance(instance, adapter)
                    self.assertIs(supplied_context, context)
                    self.assertIs(supplied_options, options)

                class RuntimeImports(ast.NodeVisitor):
                    """Ignore type-only imports; collect executable imports."""

                    def __init__(self) -> None:
                        self.names: list[str] = []

                    def visit_If(self, node: ast.If) -> None:
                        if isinstance(node.test, ast.Name) and node.test.id == 'TYPE_CHECKING':
                            for statement in node.orelse:
                                self.visit(statement)
                        else:
                            self.generic_visit(node)

                    def visit_Import(self, node: ast.Import) -> None:
                        self.names.extend(alias.name for alias in node.names)

                    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
                        if node.module:
                            self.names.append(node.module)

                imports = RuntimeImports()
                imports.visit(ast.parse(path.read_text(encoding='utf-8')))
                self.assertFalse(any(value == 'ddta_workspace' or
                                     value.startswith('ddta_workspace.')
                                     for value in imports.names), imports.names)

    def test_strict_json(self) -> None:
        """INT-API-03: reject ambiguous or nonfinite JSON at the boundary."""
        for value in ('{"x": 1, "x": 2}', '{"x": NaN}', '{"x": Infinity}'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                decode_json(value)


class GuideExampleTests(unittest.TestCase):
    """Execute the current documented engine example, not a copied implementation."""

    def test_documented_adapter(self) -> None:
        """INT-API-04: run the development guide's executable Python example."""
        from pathlib import Path
        from rdflib import Graph, URIRef
        from ddta_workspace import AnalysisContext, KnowledgeContext, Snapshot
        from ddta_workspace.workspace import ExtractedDocument
        from ddta_vocabulary.api import OntologySource, load_vocabulary

        root = Path(__file__).resolve().parents[3]
        guide = root / 'tools/common/docs/DDTA_ENGINE_DEVELOPMENT.md'
        code = guide.read_text(encoding='utf-8').split('```python\n', 1)[1].split('```', 1)[0]
        namespace = {}
        exec(compile(code, str(guide), 'exec'), namespace)
        triples = frozenset((URIRef(f'urn:s{i}'), URIRef('urn:p'), URIRef('urn:o'))
                            for i in range(3))
        doc = ExtractedDocument(Path('model.ttl'), 'model', '', 1, triples)
        snapshot = Snapshot(1, (doc,))
        vocabulary = load_vocabulary([OntologySource('demo', 'demo.ttl', Graph())])
        knowledge = KnowledgeContext.capture(vocabulary, snapshot)
        context = AnalysisContext(snapshot, 'project', (doc.path,), True, knowledge)
        self.assertEqual(namespace['analyze'](context, {}),
                         {'protocolVersion': 1, 'findings': [], 'payload': {'triples': 3}})
