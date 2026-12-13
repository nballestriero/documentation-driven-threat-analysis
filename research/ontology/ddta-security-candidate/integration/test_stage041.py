"""Acceptance tests for R4.1 stage 04.1; no GUI claims (KC-01–08)."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import tempfile
import unittest
from hashlib import sha256

from prepare import prepare

PREFIX = ('@prefix sec: <https://w3id.org/ddta/security#> .\n'
          '@prefix d: <https://w3id.org/ddta/core#> .\n'
          '@prefix ex: <urn:test:> .\n'
          '@prefix k: <urn:ddta:security:example:> .\n')


class Stage041Tests(unittest.TestCase):
    """Use the real registry, knowledge service, LSP and worker protocol."""

    @classmethod
    def setUpClass(cls) -> None:
        """Prepare one disposable workspace and import its candidate server."""
        cls.directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.directory.cleanup)
        cls.project = prepare(Path(cls.directory.name) / 'candidate')
        cls.framework = cls.project.parent / 'framework/tesiStabile'
        tools = cls.framework / 'tools'
        sys.path[:0] = [str(tools / 'vscode-tool/server'), str(tools / 'common')]
        cls.model = cls.project / 'model/plate.ttl'
        cls.policy = cls.project / 'normative/policies/POLICIES.yaml'
        cls.types = cls.project / 'normative/context-types.ttl'
        cls.owl = cls.project / 'owl/security.ttl'
        cls.long_policy = cls.project / 'normative/policies/LONG_PATH.yaml'
        cls.config_file = cls.project / 'ddta-project.yaml'

    def setUp(self) -> None:
        """Start a fresh LSP server for each check; restore temporary edits."""
        from ddta_workspace.lsp_server import Server

        for path in (self.policy, self.types, self.config_file, self.owl,
                     self.long_policy):
            self.addCleanup(path.write_bytes, path.read_bytes())
        self.server = Server(self.project, self.project.parent / 'reports')
        self.addCleanup(self.server.pool.shutdown)
        # No asynchronous GUI coordinator in the test. The real handlers,
        # indexing, knowledge capture and editing service are still exercised.
        self.server.changed = lambda: None
        self.server.notify = lambda *args: None

    def context(self):
        """Resolve the actual immutable context."""
        from ddta_workspace.context import ContextResolver

        return ContextResolver(self.server.index, self.server.knowledge).resolve()

    def watch(self, path: Path) -> None:
        """Use the real watched-file handler."""
        self.server.handle('workspace/didChangeWatchedFiles', {
            'changes': [{'uri': path.as_uri(), 'type': 2}]}, None)

    def completion(self, suffix: str) -> set[str]:
        """Submit an incomplete buffer and actual LSP completion request."""
        text = PREFIX + suffix
        old = self.server.index.documents[self.model].version or 0
        self.server.handle('textDocument/didOpen', {'textDocument': {
            'uri': self.model.as_uri(), 'text': text, 'version': old + 1}}, None)
        response = self.server.handle('textDocument/completion', {
            'textDocument': {'uri': self.model.as_uri()},
            'position': {'line': len(text.splitlines()) - 1,
                         'character': len(text.splitlines()[-1])}}, 1)
        return {entry['label'] for entry in response}

    def test_acquisition(self) -> None:
        """All five active modules and three policies are captured once."""
        knowledge = self.context().knowledge
        self.assertEqual(set(knowledge.active_modules),
                         {'core', 'process', 'data', 'cryptography', 'security'})
        artifact = knowledge.artifact('security')
        self.assertIsNone(artifact.error)
        self.assertEqual({rule['id'] for rule in artifact.metadata()['policies']},
                         {'ALL-TRANSIT', 'A-TO-B', 'BETWEEN-TRANSFORMATIONS'})
        for source in artifact.metadata()['sources']:
            self.assertEqual(source['sha256'], sha256(Path(source['path']).read_bytes()).hexdigest())
        self.assertIsNone(knowledge.artifact('patterns').error)
        self.assertEqual(len(artifact.graph()), 0)

    def test_immutable_transport(self) -> None:
        """The existing versioned protocol carries SECURITY without modification."""
        from ddta_workspace.worker_protocol import encode_request, decode_request

        before = self.context()
        _, after, _ = decode_request(encode_request('patterns', before, {}))
        self.assertEqual(before.knowledge.revision, after.knowledge.revision)
        self.assertEqual(before.knowledge.artifact('security'),
                         after.knowledge.artifact('security'))
        copy = before.knowledge.artifact('security').metadata()
        copy['policies'].clear()
        self.assertEqual(len(before.knowledge.artifact('security').metadata()['policies']), 3)

    def test_model_edit_does_not_reload_knowledge(self) -> None:
        """Model revisions do not rebuild captured normative sources."""
        first = self.context().knowledge
        self.server.index.update_buffer(self.model, self.model.read_text() + '\n# edit\n', 1)
        second = self.context().knowledge
        self.assertIs(first, second)
        self.assertEqual(self.server.knowledge.registry_loads, 1)

    def test_bad_policy_isolated_and_repaired(self) -> None:
        """A broken policy invalidates SECURITY only, then reloads on repair."""
        original = self.policy.read_bytes()
        first = self.context().knowledge
        self.policy.write_text('invalid: policy\n')
        self.watch(self.policy)
        broken = self.context().knowledge
        self.assertNotEqual(first.revision, broken.revision)
        self.assertIsNotNone(broken.artifact('security').error)
        self.assertIsNone(broken.artifact('patterns').error)
        self.assertIsNone(self.server.knowledge.error)
        self.policy.write_bytes(original)
        self.watch(self.policy)
        repaired = self.context().knowledge
        self.assertIsNone(repaired.artifact('security').error)
        self.assertEqual(first.revision, repaired.revision)

    def test_bad_specialist_isolated(self) -> None:
        """A semantically invalid overlay is not accepted as SECURITY knowledge."""
        self.types.write_text(self.types.read_text() + '\nex:PlainChannel sec:protectsGoal ex:Unknown .\n')
        self.watch(self.types)
        context = self.context().knowledge
        self.assertIn('SEC-EXT-06', context.artifact('security').error)
        self.assertIsNone(context.artifact('patterns').error)

    def test_completion_class(self) -> None:
        self.assertIn('sec:SecurityGoal', self.completion('ex:Probe a sec:'))
        self.assertIn('sec:SecurityEffect', self.completion('ex:Probe a sec:'))

    def test_completion_relation(self) -> None:
        self.assertIn('sec:requiresGoal', self.completion('ex:Probe a d:ContractElement ; sec:'))
        self.assertIn('sec:requiresGoal', self.completion('ex:Probe a d:Contract ; sec:'))
        self.assertNotIn('sec:requiresGoal', self.completion('ex:Probe a sec:SecurityEffect ; sec:'))

    def test_completion_goal(self) -> None:
        values = self.completion('ex:Probe a d:ContractElement ; sec:requiresGoal sec:')
        self.assertEqual(values & {'sec:Confidentiality', 'sec:Integrity', 'sec:Availability'},
                         {'sec:Confidentiality', 'sec:Integrity', 'sec:Availability'})

    def test_completion_contract_goal(self) -> None:
        """The same generic editor suggests goal values on a whole Contract."""
        values = self.completion('ex:Probe a d:Contract ; sec:requiresGoal sec:')
        self.assertTrue({'sec:Confidentiality', 'sec:Integrity', 'sec:Availability'} <= values)

    def test_contract_goal_authoring(self) -> None:
        """SEC-EXT-07 accepts both scopes and rejects non-authoring targets."""
        from rdflib import Graph, Namespace, RDF
        from ddta_security.specialist import validate_project

        d = Namespace('https://w3id.org/ddta/core#')
        s = Namespace('https://w3id.org/ddta/security#')
        ex = Namespace('urn:test:')
        knowledge = Graph()
        knowledge.add((s.Integrity, RDF.type, s.SecurityGoal))
        project = Graph()
        project.add((ex.Contract, RDF.type, d.Contract))
        project.add((ex.Part, RDF.type, d.ContractElement))
        project.add((ex.Contract, d.hasContractElement, ex.Part))
        project.add((ex.Contract, s.requiresGoal, s.Integrity))
        self.assertFalse(validate_project(project, project, knowledge))
        self.assertFalse(list(project.objects(ex.Part, s.requiresGoal)))
        project.add((ex.Part, s.requiresGoal, s.Integrity))
        self.assertFalse(validate_project(project, project, knowledge))
        project.add((ex.Invalid, RDF.type, s.SecurityEffect))
        project.add((ex.Invalid, s.requiresGoal, s.Integrity))
        self.assertTrue(validate_project(project, project, knowledge))

    def test_completion_resource_type(self) -> None:
        values = self.completion('ex:Probe a d:CommunicationChannel ; d:hasResourceType k:')
        self.assertTrue({'k:EncryptedChannel', 'k:PlainChannel', 'k:ProtectedTransit'} <= values)

    def test_new_specialist_term_without_editor_change(self) -> None:
        """A declared new goal and resource type are available after knowledge reload."""
        self.types.write_text(self.types.read_text() + '\nex:NewGoal a sec:SecurityGoal .\n'
                              'ex:NewType a ddta:ResourceType ; sec:protectsGoal ex:NewGoal .\n')
        self.watch(self.types)
        self.assertIsNone(self.context().knowledge.artifact('security').error)
        self.assertIn('k:NewGoal', self.completion('ex:Probe a d:ContractElement ; sec:requiresGoal k:'))
        self.assertIn('k:NewType', self.completion('ex:Probe a d:CommunicationChannel ; d:hasResourceType k:'))

    def test_policy_change_revision(self) -> None:
        """An edited valid policy replaces the old captured version."""
        first = self.context().knowledge
        self.policy.write_text(self.policy.read_text().replace(
            'ALL-TRANSIT', 'ALL-TRANSIT-EDITED'))
        self.watch(self.policy)
        changed = self.context().knowledge
        self.assertNotEqual(first.revision, changed.revision)
        rules = changed.artifact('security').metadata()['policies']
        self.assertIn('ALL-TRANSIT-EDITED', {rule['id'] for rule in rules})
        self.assertNotIn('ALL-TRANSIT', {rule['id'] for rule in rules})
        self.assertEqual(self.server.knowledge.registry_loads, 1)

    def test_duplicate_policy_id(self) -> None:
        """Two different sources cannot declare the same policy identifier."""
        self.long_policy.write_bytes(self.policy.read_bytes())
        self.watch(self.long_policy)
        self.assertIn('Duplicate policy ID', self.context().knowledge
                      .artifact('security').error)

    def test_point_only_configuration(self) -> None:
        """Point requirements do not require a pattern catalog."""
        from ddta_workspace.lsp_server import Server

        config = json.loads(self.config_file.read_text())
        config['security']['policySources'] = []
        del config['patterns']
        self.config_file.write_text(json.dumps(config))
        other = Server(self.project, self.project.parent / 'reports-point')
        self.addCleanup(other.pool.shutdown)
        artifact = other.knowledge.current.artifact('security')
        self.assertIsNone(artifact.error)
        self.assertEqual(artifact.metadata()['policies'], [])
        self.assertIsNone(other.knowledge.current.artifact('patterns'))

    def test_new_class_and_relation(self) -> None:
        """Probe generic OWL completion with a temporary specialist declaration."""
        with self.owl.open('a', encoding='utf-8') as target:
            target.write('\n@prefix probe: <urn:ddta:security:example:> .\n'
                         '@prefix owl: <http://www.w3.org/2002/07/owl#> .\n'
                         '@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .\n'
                         'probe:TestClass a owl:Class .\n'
                         'probe:testRelation a owl:ObjectProperty ;\n'
                         '    rdfs:domain probe:TestClass ;\n'
                         '    rdfs:range probe:TestClass .\n')
        self.watch(self.owl)
        self.assertIn('k:TestClass', self.completion('ex:Probe a k:'))
        self.assertIn('k:testRelation', self.completion('ex:Probe a k:TestClass ; k:'))
        self.assertIsNone(self.context().knowledge.artifact('security').error)

    def test_independent_worker_engines(self) -> None:
        """Existing workers can execute when SECURITY policy knowledge is invalid."""
        from ddta_workspace.analysis import EngineManager, EngineRequest
        from ddta_workspace.context import ContextResolver

        self.policy.write_text('invalid: policy\n')
        self.watch(self.policy)
        resolver = ContextResolver(self.server.index, self.server.knowledge)
        result = EngineManager(framework_root=self.framework).analyze(
            resolver, (EngineRequest('patterns'), EngineRequest('contracts'),
                       EngineRequest('vocabulary', options={'controlledNamespaces': [
                           'https://w3id.org/ddta/core#',
                           'https://w3id.org/ddta/security#']})))
        self.assertEqual([e['status'] for e in result['engines']],
                         ['completed', 'completed', 'completed'], result)

    def test_disabled_security(self) -> None:
        """An existing project can omit SECURITY selection; no forced activation."""
        from ddta_workspace.lsp_server import Server

        config = json.loads(self.config_file.read_text())
        del config['security']
        config['activeModules'].remove('security')
        self.config_file.write_text(json.dumps(config))
        other = Server(self.project, self.project.parent / 'reports-disabled')
        self.addCleanup(other.pool.shutdown)
        self.assertIsNone(other.knowledge.current.artifact('security'))
        self.assertIsNone(other.knowledge.current.artifact('patterns').error)
        self.assertFalse(other.knowledge.current.vocabulary.lookup(
            'https://w3id.org/ddta/security#SecurityGoal'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
