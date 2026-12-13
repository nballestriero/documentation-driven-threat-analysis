"""SE-02 acceptance: declarations, validation, RDF queries and capture.

The resolver signatures are not implementations; no coverage result is
claimed by these tests. The original review verifiers remain separate.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

from rdflib import Graph, Namespace, RDF
import yaml

from prepare import prepare

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'baseline/tesiStabile/tools'
OVERLAY = ROOT / 'integration/overlay/tools'
CATALOG = ROOT / 'ontologies/security/evaluation'
sys.path[:0] = [str(OVERLAY / 'security-tool'), str(BASE / 'pattern-tool')]

from ddta_security.semantics import load_semantics, validate_payload
from ddta_security.query_context import query_dataset

D = Namespace('https://w3id.org/ddta/core#')
S = Namespace('https://w3id.org/ddta/security#')
EX = Namespace('urn:ddta:se02:test:')


def write_yaml(path: Path, data: dict) -> None:
    """Write a temporary edited declaration without modifying the source."""
    path.write_text(yaml.safe_dump(data, sort_keys=False), encoding='utf-8')


def read_yaml(path: Path) -> dict:
    """Read a known valid fixture for targeted negative tests."""
    return yaml.safe_load(path.read_text(encoding='utf-8'))


class LoaderTests(unittest.TestCase):
    """Exercise the local rule standard independently of editor and ontology."""

    def setUp(self) -> None:
        """Copy the candidate declarations before any fixture mutation."""
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name) / 'evaluation'
        shutil.copytree(CATALOG, self.root)
        self.manifest = self.root / 'manifest.yaml'
        self.rule = self.root / 'rules/SEC-R2.yaml'
        self.query = self.root / 'queries/function-effect.rq'
        self.policy = self.root / 'policies/ideal-coverage.yaml'

    def test_catalog(self) -> None:
        """SE-L01: all and only explicit files are loaded; R3 is retired."""
        (self.root / 'ignored.yaml').write_text('malformed: [')
        data = load_semantics(self.manifest).metadata()
        self.assertEqual(len(data['rules']), 7)
        self.assertEqual(len(data['queries']), 7)
        self.assertEqual(len(data['policies']), 2)
        self.assertEqual(len(data['sources']), 17)
        self.assertNotIn('SEC-R3', {x['declaration']['id'] for x in data['rules']})
        for source in data['sources']:
            self.assertEqual(source['sha256'], sha256((self.root / source['path'])
                                                     .read_bytes()).hexdigest())

    def test_immutable_snapshot(self) -> None:
        """SE-L02: snapshot data are independent of later edits or copies."""
        first = load_semantics(self.manifest)
        self.assertEqual(first, load_semantics(self.manifest))
        captured = first.metadata()
        copy = first.metadata()
        copy['rules'].clear()
        copy['queries'].clear()
        self.assertEqual(first.metadata(), captured)
        self.query.write_text(self.query.read_text() + '\n# changed\n')
        self.assertEqual(first.metadata(), captured)
        self.assertNotEqual(first.metadata()['digest'],
                            load_semantics(self.manifest).metadata()['digest'])
        self.query.unlink()
        self.assertEqual(first.metadata(), captured)

    def test_policy_selection(self) -> None:
        """SE-L03: same loader selects two different external criteria."""
        snapshot = load_semantics(self.manifest)
        default = snapshot.policy()
        alternate = snapshot.policy('DDTA-DUAL-TRANSIT-EXPERIMENTAL')
        self.assertEqual(default['pointCriteria']['transit']['anyOf'],
                         [['representationProtection'], ['contextProtection']])
        self.assertEqual(alternate['pointCriteria']['transit']['anyOf'],
                         [['representationProtection', 'contextProtection']])
        with self.assertRaisesRegex(ValueError, 'Unknown evaluation policy'):
            snapshot.policy('MISSING')

    def test_alternate_default(self) -> None:
        """SE-L03: changing the manifest selects the other policy."""
        record = read_yaml(self.manifest)
        record['defaultPolicy'] = 'DDTA-DUAL-TRANSIT-EXPERIMENTAL'
        write_yaml(self.manifest, record)
        self.assertEqual(load_semantics(self.manifest).policy()['id'],
                         record['defaultPolicy'])

    def test_bad_default(self) -> None:
        """SE-L04: a non-existent default cannot silently fall back."""
        record = read_yaml(self.manifest)
        record['defaultPolicy'] = 'MISSING'
        write_yaml(self.manifest, record)
        with self.assertRaisesRegex(ValueError, 'Unknown default'):
            load_semantics(self.manifest)

    def test_schema_version(self) -> None:
        """SE-L04: a different schema version is rejected."""
        record = read_yaml(self.manifest)
        record['schemaVersion'] = '2.0'
        write_yaml(self.manifest, record)
        with self.assertRaisesRegex(ValueError, 'invalid manifest'):
            load_semantics(self.manifest)

    def test_duplicate_yaml_keys(self) -> None:
        """SE-L04: duplicate keys are rejected by the reused strict loader."""
        self.manifest.write_text(self.manifest.read_text() + '\nid: DUPLICATE\n')
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            load_semantics(self.manifest)

    def test_duplicate_rule_id(self) -> None:
        """SE-L04: different files cannot declare the same rule identity."""
        record = read_yaml(self.manifest)
        shutil.copyfile(self.rule, self.root / 'rules/duplicate.yaml')
        record['rules'].append('rules/duplicate.yaml')
        write_yaml(self.manifest, record)
        with self.assertRaisesRegex(ValueError, 'Duplicate rule ID'):
            load_semantics(self.manifest)

    def test_duplicate_policy_id(self) -> None:
        """SE-L04: evaluation policy identities are also unique."""
        record = read_yaml(self.manifest)
        shutil.copyfile(self.policy, self.root / 'policies/duplicate.yaml')
        record['policies'].append('policies/duplicate.yaml')
        write_yaml(self.manifest, record)
        with self.assertRaisesRegex(ValueError, 'Duplicate evaluation policy ID'):
            load_semantics(self.manifest)

    def test_unknown_operator(self) -> None:
        """SE-L04: no unsupported operator, including retired preserve."""
        rule = read_yaml(self.rule)
        rule['preserve'] = True
        write_yaml(self.rule, rule)
        with self.assertRaisesRegex(ValueError, 'invalid rule'):
            load_semantics(self.manifest)

    def test_missing_query(self) -> None:
        """SE-L05: a missing source invalidates the catalog."""
        self.query.unlink()
        with self.assertRaises(OSError):
            load_semantics(self.manifest)

    def test_external_paths(self) -> None:
        """SE-L05: traversal, URLs and Windows absolute paths are rejected."""
        rule = read_yaml(self.rule)
        for name in ('../outside.rq', 'https://example.org/a.rq',
                     'C:/outside.rq', '/tmp/outside.rq', r'..\outside.rq'):
            with self.subTest(path=name):
                rule['match']['query'] = name
                write_yaml(self.rule, rule)
                with self.assertRaisesRegex(ValueError, 'local catalog-relative'):
                    load_semantics(self.manifest)

    def test_canonical_duplicate_path(self) -> None:
        """SE-L05: aliases of the same selected YAML file are not distinct."""
        record = read_yaml(self.manifest)
        record['rules'].append('rules/./SEC-R2.yaml')
        write_yaml(self.manifest, record)
        with self.assertRaisesRegex(ValueError, 'Duplicate catalog resource'):
            load_semantics(self.manifest)

    def test_invalid_queries(self) -> None:
        """SE-L06: invalid, remote, mutation and nondeterministic queries fail."""
        for query in ('SELECT invalid', 'ASK {?s ?p ?o}',
                      'DELETE WHERE {?s ?p ?o}',
                      'SELECT ?s FROM <urn:remote> WHERE {?s ?p ?o}',
                      'SELECT ?s WHERE {SERVICE <https://example.org> {?s ?p ?o}}',
                      'SELECT (RAND() AS ?s) WHERE {?s ?p ?o}',
                      'SELECT ?s WHERE {?s ?p ?o} LIMIT 1',
                      'SELECT ?s WHERE {GRAPH <urn:other> {?s ?p ?o}}',
                      'SELECT ?s WHERE {GRAPH ?graph {?s ?p ?o}}'):
            with self.subTest(query=query):
                self.query.write_text(query)
                with self.assertRaises(ValueError):
                    load_semantics(self.manifest)

    def test_unknown_resolver(self) -> None:
        """SE-L07: resolver identifiers are registered contracts, not imports."""
        rule = read_yaml(self.rule)
        rule['resolve']['service'] = 'unknown-resolver'
        write_yaml(self.rule, rule)
        with self.assertRaisesRegex(ValueError, 'unknown resolver signature'):
            load_semantics(self.manifest)

    def test_bad_resolver_input(self) -> None:
        """SE-L07: inputs must use declared signature and projected variables."""
        rule = read_yaml(self.rule)
        rule['resolve']['inputs']['function'] = '?unknown'
        write_yaml(self.rule, rule)
        with self.assertRaisesRegex(ValueError, 'unprojected resolver input'):
            load_semantics(self.manifest)
        del rule['resolve']['inputs']['function']
        write_yaml(self.rule, rule)
        with self.assertRaisesRegex(ValueError, 'invalid resolver inputs'):
            load_semantics(self.manifest)

    def test_resolver_output_collision(self) -> None:
        """SE-L07: a resolver cannot silently overwrite a captured variable."""
        rule = read_yaml(self.rule)
        rule['resolve']['outputs']['target'] = '?effect'
        write_yaml(self.rule, rule)
        with self.assertRaisesRegex(ValueError, 'variables collide'):
            load_semantics(self.manifest)

    def test_unprojected_output(self) -> None:
        """SE-L07: produce must refer to a query or resolution output."""
        rule = read_yaml(self.rule)
        rule['produce']['goal'] = '?unknown'
        write_yaml(self.rule, rule)
        with self.assertRaisesRegex(ValueError, 'unbound output variable'):
            load_semantics(self.manifest)

    def test_phase_and_resolution(self) -> None:
        """SE-L07: a removal is distinct, and functional binding needs resolution."""
        rule = read_yaml(self.rule)
        rule['phase'] = 'effect-removal'
        write_yaml(self.rule, rule)
        with self.assertRaisesRegex(ValueError, 'incompatible with phase'):
            load_semantics(self.manifest)
        rule['phase'] = 'effect-resolution'
        del rule['resolve']
        write_yaml(self.rule, rule)
        with self.assertRaisesRegex(ValueError, 'requires a concrete resolution'):
            load_semantics(self.manifest)

    def test_invalid_policy(self) -> None:
        """SE-L08: payload protection is not proof of channel protection."""
        policy = read_yaml(self.policy)
        policy['pointCriteria']['resource']['anyOf'] = [['representationProtection']]
        write_yaml(self.policy, policy)
        with self.assertRaisesRegex(ValueError, 'incompatible protection kind'):
            load_semantics(self.manifest)

    def test_add_rule_without_python_change(self) -> None:
        """SE-L09: a new conforming rule and query require no Python branch."""
        import ddta_security.semantics as implementation

        source = Path(implementation.__file__)
        original = sha256(source.read_bytes()).hexdigest()
        path = self.root / 'queries/extra-resource.rq'
        path.write_text('SELECT DISTINCT ?resource ?goal WHERE { '
                        'GRAPH <urn:ddta:security:project> { '
                        '?resource <urn:ddta:example:extraProtection> ?goal . } }')
        rule = read_yaml(self.root / 'rules/SEC-R4-RESOURCE.yaml')
        rule['id'] = 'EXPERIMENTAL-RESOURCE'
        rule['match']['query'] = 'queries/extra-resource.rq'
        write_yaml(self.root / 'rules/extra.yaml', rule)
        manifest = read_yaml(self.manifest)
        manifest['rules'].append('rules/extra.yaml')
        write_yaml(self.manifest, manifest)
        data = load_semantics(self.manifest).metadata()
        self.assertIn(rule['id'], {x['declaration']['id'] for x in data['rules']})
        self.assertEqual(sha256(source.read_bytes()).hexdigest(), original)
        graph = Graph()
        graph.add((EX.Resource, Namespace('urn:ddta:example:').extraProtection, EX.Goal))
        self.assertEqual(list(query_dataset(graph, Graph()).query(
            data['queries'][rule['match']['query']]))[0][1],
                         EX.Goal)


class PayloadTests(unittest.TestCase):
    """Check the specialist output contract, not the reasoning algorithm."""

    def setUp(self) -> None:
        """Construct an example with two independent, scoped contributions."""
        self.evidence = [
            {'id': 'E1', 'kind': 'representationProtection', 'goal': str(S.Confidentiality),
             'effect': str(EX.Effect), 'target': str(EX.Data),
             'origin': {'entity': str(EX.Function)},
             'occurrence': {'operation': str(EX.Function), 'direction': 'output'},
             'binding': {'referenceContract': str(EX.Ref), 'concreteContract': str(EX.Contract),
                         'referencePath': [str(EX.RefElement)], 'concretePath': [str(EX.Data)]},
             'derivation': {'rules': ['SEC-R2']}},
            {'id': 'E2', 'kind': 'contextProtection', 'goal': str(S.Confidentiality),
             'target': str(EX.Data), 'origin': {'entity': str(EX.Channel)},
             'context': {'kind': 'transit', 'resource': str(EX.Channel),
                         'sender': str(EX.Sender), 'receiver': str(EX.Receiver)},
             'derivation': {'rules': ['SEC-R4-CHANNEL']}},
        ]
        self.payload = {'schemaVersion': '1.0', 'idealEffects': [],
                        'securityEvidence': self.evidence, 'effectRemovals': [],
                        'goalEvaluations': [], 'policySelections': [],
                        'analysisMetadata': {
                            'catalogId': 'DDTA-SECURITY-SEMANTICS', 'catalogVersion': '1.0',
                            'catalogDigest': 'a' * 64, 'evaluationPolicy': 'DDTA-IDEAL-COVERAGE',
                            'evaluationPolicyVersion': '1.0'}}

    def test_independent_evidence(self) -> None:
        """SE-L10: both kinds are legal with no required goals."""
        validate_payload(self.payload)

    def test_no_invented_context_effect(self) -> None:
        """SE-L10: context uses a goal, not a fictional SecurityEffect IRI."""
        self.evidence[1]['effect'] = str(EX.FictionalEffect)
        with self.assertRaisesRegex(ValueError, 'invalid payload'):
            validate_payload(self.payload)

    def test_duplicate_evidence(self) -> None:
        """SE-L10: IDs must uniquely identify evidence records."""
        self.evidence[1]['id'] = 'E1'
        with self.assertRaisesRegex(ValueError, 'duplicate evidence'):
            validate_payload(self.payload)

    def test_dangling_evidence(self) -> None:
        """SE-L10: evaluations may refer only to existing protection evidence."""
        self.payload['goalEvaluations'].append({
            'target': str(EX.Data), 'requiredGoal': str(S.Confidentiality),
            'status': 'notDemonstrated', 'supportingEvidence': ['missing'],
            'contextualEvidence': [], 'policy': 'DDTA-IDEAL-COVERAGE',
            'points': [], 'reason': 'fixture'})
        with self.assertRaisesRegex(ValueError, 'unknown supporting evidence'):
            validate_payload(self.payload)


    def test_covered_requires_points(self) -> None:
        """SE-L10: no points cannot be considered ideal coverage."""
        self.payload['goalEvaluations'].append({
            'target': str(EX.Data), 'requiredGoal': str(S.Confidentiality),
            'status': 'covered', 'supportingEvidence': ['E1'],
            'contextualEvidence': [], 'policy': 'DDTA-IDEAL-COVERAGE',
            'points': [], 'reason': 'fixture'})
        with self.assertRaisesRegex(ValueError, 'invalid payload'):
            validate_payload(self.payload)

    def test_no_match_without_fictitious_target(self) -> None:
        """SE-L10: no match is distinct from a successful goal evaluation."""
        self.payload['policySelections'].append({
            'id': 'ALL-TRANSIT', 'pattern': 'PAT-COMM-01',
            'requiredGoal': str(S.Confidentiality), 'status': 'noMatch',
            'matchIds': [], 'reason': 'No match in the analyzed scope'})
        validate_payload(self.payload)
        self.payload['policySelections'][0]['status'] = 'matched'
        with self.assertRaisesRegex(ValueError, 'invalid payload'):
            validate_payload(self.payload)

    def test_distinct_policy_match_metadata(self) -> None:
        """SE-L10: pattern provenance is distinct from evaluation policy."""
        self.payload['policySelections'].append({
            'id': 'ALL-TRANSIT', 'pattern': 'PAT-COMM-01',
            'requiredGoal': str(S.Confidentiality), 'status': 'matched',
            'matchIds': ['M1'], 'reason': 'Matched'})
        result = {
            'target': str(EX.Data), 'requiredGoal': str(S.Confidentiality),
            'status': 'covered', 'supportingEvidence': ['E2'],
            'contextualEvidence': ['E2'], 'policy': 'DDTA-IDEAL-COVERAGE',
            'points': [{'mode': 'transit', 'operation': str(EX.Channel),
                        'direction': 'transit', 'target': str(EX.Data),
                        'status': 'covered', 'supportingEvidence': ['E2']}],
            'reason': 'Schema fixture only', 'requirementPolicy': 'ALL-TRANSIT',
            'matchId': 'M1', 'patternId': 'PAT-COMM-01',
            'binding': {str(EX.Role): str(EX.Data)},
            'scope': {'kind': 'transit', 'channel': str(EX.Channel),
                      'start': {'operation': str(EX.Sender),
                                'direction': 'output', 'element': str(EX.Data)},
                      'end': {'operation': str(EX.Receiver),
                              'direction': 'input', 'element': str(EX.Data)}}}
        self.payload['goalEvaluations'].append(result)
        validate_payload(self.payload)
        result['matchId'] = 'missing'
        with self.assertRaisesRegex(ValueError, 'unknown requirement policy match'):
            validate_payload(self.payload)


class IntegrationTests(unittest.TestCase):
    """Exercise the real prepared workspace and materialized RDF graph."""

    @classmethod
    def setUpClass(cls) -> None:
        """Build a disposable candidate, preserving the original baseline."""
        directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cls.project = prepare(Path(directory.name) / 'candidate')
        tools = cls.project.parent / 'framework/tesiStabile/tools'
        sys.path[:0] = [str(tools / 'vscode-tool/server'), str(tools / 'common')]
        cls.catalog = cls.project / 'normative/security-evaluation'

    def setUp(self) -> None:
        """Use actual LSP acquisition and restore modified fixture sources."""
        from ddta_workspace.lsp_server import Server

        self.query = self.catalog / 'queries/channel-goal.rq'
        self.config = self.project / 'ddta-project.yaml'
        for path in (self.query, self.config):
            self.addCleanup(path.write_bytes, path.read_bytes())
        self.server = Server(self.project, self.project.parent / 'reports')
        self.addCleanup(self.server.pool.shutdown)
        self.server.changed = lambda: None
        self.server.notify = lambda *args: None

    def watch(self, path: Path) -> None:
        """Simulate the existing saved-file LSP notification."""
        self.server.handle('workspace/didChangeWatchedFiles', {
            'changes': [{'uri': path.as_uri(), 'type': 2}]}, None)

    def test_context_transport(self) -> None:
        """SE-L11: semantics and the three requirement policies coexist."""
        from ddta_workspace.context import ContextResolver
        from ddta_workspace.worker_protocol import encode_request, decode_request

        before = ContextResolver(self.server.index, self.server.knowledge).resolve()
        artifact = before.knowledge.artifact('security')
        self.assertIsNone(artifact.error)
        data = artifact.metadata()
        self.assertEqual(len(data['policies']), 3)
        self.assertEqual(len(data['evaluationSemantics']['policies']), 2)
        self.assertEqual(len(data['evaluationSemantics']['rules']), 7)
        _, after, _ = decode_request(encode_request('patterns', before, {}))
        self.assertEqual(artifact, after.knowledge.artifact('security'))
        self.assertEqual(before.knowledge.revision, after.knowledge.revision)

    def test_query_change_isolated_and_repaired(self) -> None:
        """SE-L12: invalid saved SPARQL invalidates only SECURITY."""
        old = self.server.knowledge.current
        content = self.query.read_text()
        self.query.write_text('SELECT invalid')
        self.watch(self.query)
        broken = self.server.knowledge.current
        self.assertIsNotNone(broken.artifact('security').error)
        self.assertIsNone(broken.artifact('patterns').error)
        self.assertIsNone(self.server.knowledge.error)
        self.query.write_text(content + '\n# changed\n')
        self.watch(self.query)
        new = self.server.knowledge.current
        self.assertIsNone(new.artifact('security').error)
        self.assertNotEqual(old.revision, new.revision)
        self.assertNotEqual(old.artifact('security').metadata()['evaluationSemantics']['digest'],
                            new.artifact('security').metadata()['evaluationSemantics']['digest'])
        self.assertEqual(self.server.knowledge.registry_loads, 1)

    def test_legacy_config_without_catalog(self) -> None:
        """SE-L11: selecting only existing SEC-POL sources remains possible."""
        from ddta_workspace.lsp_server import Server

        config = json.loads(self.config.read_text())
        del config['security']['semanticsManifest']
        self.config.write_text(json.dumps(config))
        server = Server(self.project, self.project.parent / 'reports-no-catalog')
        self.addCleanup(server.pool.shutdown)
        artifact = server.knowledge.current.artifact('security')
        self.assertIsNone(artifact.error)
        self.assertNotIn('evaluationSemantics', artifact.metadata())

    def test_actual_rdf_queries(self) -> None:
        """SE-L13: run SELECTs on the four original, materialized variants."""
        from pattern_engine import materialize

        knowledge = self.server.knowledge.current.comparison_graph()
        catalog = self.server.knowledge.current.artifact('security').metadata()['evaluationSemantics']
        for name, effect_count, channel_count in (
            ('01_PLAIN', 0, 0), ('02_ENCRYPTED', 1, 0),
            ('03_TUNNEL', 0, 1), ('04_BOTH', 1, 1),
        ):
            with self.subTest(case=name):
                model = Graph().parse(ROOT / 'examples/plate-gate' / f'{name}.ttl')
                view = materialize(model, knowledge)
                dataset = query_dataset(view, knowledge)
                result = {key: list(dataset.query(query))
                          for key, query in catalog['queries'].items()}
                self.assertEqual(len(result['queries/function-effect.rq']), effect_count)
                self.assertEqual(len(result['queries/removal-effect.rq']), effect_count)
                self.assertEqual(len(result['queries/channel-goal.rq']), channel_count)
                self.assertEqual(len(result['queries/store-content.rq']), 0)

    def test_new_specialist_without_cryptography(self) -> None:
        """SE-L13: the existing synthetic specialist is recognized by SELECT."""
        from pattern_engine import materialize
        from ddta_security.specialist import validate_knowledge

        knowledge = Graph()
        for name in ('core', 'process', 'data', 'security'):
            knowledge.parse(self.project / 'owl' / f'{name}.ttl')
        knowledge.parse(ROOT / 'examples/extension/OTHER_KNOWLEDGE.ttl')
        knowledge.parse(ROOT / 'examples/CONTEXT_TYPES.ttl')
        self.assertEqual(validate_knowledge(knowledge), [])
        model = Graph().parse(ROOT / 'examples/extension/OTHER_PROJECT.ttl')
        view = materialize(model, knowledge)
        queries = load_semantics(self.catalog / 'manifest.yaml').metadata()['queries']
        rows = list(query_dataset(view, knowledge).query(
            queries['queries/function-effect.rq']))
        self.assertEqual(len(rows), 1)
        self.assertEqual(str(rows[0].goal), 'urn:ddta:review:other:Goal')

    def test_project_and_knowledge_roles(self) -> None:
        """SE-L13: knowledge-only occurrences are not project evidence."""
        project = Graph()
        knowledge = Graph()
        knowledge.add((EX.ReferenceFunction, RDF.type, D.Function))
        knowledge.add((EX.ReferenceFunction, S.appliesEffect, EX.Effect))
        knowledge.add((EX.Effect, RDF.type, S.SecurityEffect))
        knowledge.add((EX.Effect, S.hasGoal, EX.Goal))
        knowledge.add((EX.Effect, S.referenceTarget, EX.ReferenceTarget))
        query = load_semantics(self.catalog / 'manifest.yaml').metadata()[
            'queries']['queries/function-effect.rq']
        self.assertEqual(list(query_dataset(project, knowledge).query(query)), [])
        project.add((EX.Function, RDF.type, D.Function))
        project.add((EX.Function, S.appliesEffect, EX.Effect))
        before = set(project), set(knowledge)
        rows = list(query_dataset(project, knowledge).query(query))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].function, EX.Function)
        self.assertEqual((set(project), set(knowledge)), before)

    def test_store_goal_query(self) -> None:
        """SE-L13: only an explicit store contribution covers stored content."""
        from pattern_engine import materialize

        knowledge = self.server.knowledge.current.comparison_graph()
        knowledge.add((EX.StoreType, RDF.type, D.ResourceType))
        knowledge.add((EX.StoreType, S.protectsGoal, S.Integrity))
        model = Graph()
        model.add((EX.Store, RDF.type, D.Store))
        model.add((EX.Store, D.hasResourceType, EX.StoreType))
        model.add((EX.Store, D.stores, EX.Content))
        model.add((EX.Content, RDF.type, D.StoredContent))
        model.add((EX.Unrelated, RDF.type, D.StoredContent))
        query = load_semantics(self.catalog / 'manifest.yaml').metadata()['queries']['queries/store-content.rq']
        rows = list(query_dataset(materialize(model, knowledge), knowledge).query(query))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].target, EX.Content)
        self.assertEqual(rows[0].goal, S.Integrity)


if __name__ == '__main__':
    unittest.main(verbosity=2)
