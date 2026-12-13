"""Capture the external SECURITY evaluation standard (SE-02, KC-07/08).

The loader validates declarations, not the scientific validity of an effect.
Resolver signatures are interface contracts for SE-03, not executable services.
The existing SEC-POL policies remain the source of pattern-based requirements.
"""
from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath, PureWindowsPath
from types import MappingProxyType
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError
from rdflib import URIRef
from rdflib.plugins.sparql import prepareQuery
from rdflib.plugins.sparql.parserutils import CompValue
import yaml
from ddta_yaml import load_yaml


@dataclass(frozen=True)
class ResolverSignature:
    """Names accepted and produced by an explicitly registered resolver."""

    inputs: frozenset[str]
    outputs: frozenset[str]
    optional_outputs: frozenset[str] = frozenset()


# These are proposed stable interface signatures for the existing comparison
# and path services, not specialist knowledge or a dispatch to Python imports.
RESOLVER_SIGNATURES = MappingProxyType({
    'reference-target': ResolverSignature(
        frozenset({'function', 'effect', 'referenceTarget'}),
        frozenset({'target', 'referenceContract', 'concreteContract',
                   'referencePath', 'concretePath'}),
    ),
    'transit-occurrences': ResolverSignature(
        frozenset({'resource'}), frozenset({'target', 'sender', 'receiver'}),
    ),
    'included-descendants': ResolverSignature(
        frozenset({'function', 'effect'}),
        frozenset({'target', 'originEvidence', 'concretePath'}),
    ),
    'target-only': ResolverSignature(
        frozenset({'function', 'effect'}),
        frozenset({'target', 'originEvidence', 'concretePath'}),
    ),
    'inverse-removal': ResolverSignature(
        frozenset({'function', 'effect'}),
        frozenset({'target', 'inputTarget', 'origin', 'originEvidence'}),
    ),
})

# A bounded, local SELECT profile is sufficient for the initial rules. Reject
# unsupported SPARQL operations rather than silently accepting remote SERVICE,
# dataset loading, arbitrary functions, nondeterministic sampling or updates.
PROJECT_GRAPH = URIRef('urn:ddta:security:project')
KNOWLEDGE_GRAPH = URIRef('urn:ddta:security:knowledge')

_LOCAL_ALGEBRA = frozenset({
    'SelectQuery', 'Project', 'Distinct', 'BGP', 'Join', 'LeftJoin', 'Graph',
    'Union', 'Minus', 'Filter', 'RelationalExpression', 'ConditionalAndExpression',
    'ConditionalOrExpression', 'UnaryNot', 'Builtin_BOUND', 'Builtin_isIRI',
    'Builtin_isURI', 'Builtin_isLITERAL', 'Builtin_isBLANK', 'Builtin_sameTerm',
    'TrueFilter',
})


@lru_cache(maxsize=4)
def _validator(kind: str) -> Draft202012Validator:
    """Return a validated local schema, with no external schema retrieval."""
    if kind not in {'manifest', 'rule', 'evaluation-policy', 'payload'}:
        raise ValueError(f'Unknown SECURITY schema: {kind}')
    schema = json.loads((Path(__file__).parent / 'schemas' /
                         f'{kind}.schema.json').read_text(encoding='utf-8'))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def _validate(kind: str, data: Any, source: str) -> None:
    """Reject non-JSON values and structures incompatible with the schema."""
    try:
        json.dumps(data, allow_nan=False)
        _validator(kind).validate(data)
    except (ValidationError, TypeError, ValueError, RecursionError) as exc:
        raise ValueError(f'{source}: invalid {kind}: {exc}') from exc


def _canonical(value: Any) -> str:
    """Serialize captured JSON deterministically without shared mutable data."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(',', ':'), allow_nan=False)


@dataclass(frozen=True)
class SemanticsSnapshot:
    """Immutable, JSON-transportable declaration and query snapshot.

    Args:
        metadata_json: Canonical JSON, created by load_semantics.
    """

    metadata_json: str

    def metadata(self) -> dict:
        """Return an independent copy for KnowledgeContext or the consumer."""
        return json.loads(self.metadata_json)

    def policy(self, policy_id: str | None = None) -> dict:
        """Select an explicit evaluation policy, or the declared default.

        Raises:
            ValueError: The requested policy is not in this captured catalog.
        """
        data = self.metadata()
        selected = data['defaultPolicy'] if policy_id is None else policy_id
        for policy in data['policies']:
            if policy['id'] == selected:
                return policy
        raise ValueError(f'Unknown evaluation policy: {selected}')


def restore_semantics(metadata: Mapping[str, Any]) -> SemanticsSnapshot:
    """Restore an already acquired catalog without reading normative files.

    Args:
        metadata: Captured metadata from load_semantics().metadata().

    Returns:
        Independent immutable snapshot with the same catalog digest.

    Raises:
        ValueError: Missing or inconsistent catalog digest or version.

    Notes:
        KC-07/08, INT-API-03: the trusted local worker transport preserves
        validated acquisition results. A digest is an integrity check, not
        authentication or validation of arbitrary external catalogs.
    """
    record = dict(metadata)
    expected = record.pop('digest', None)
    if (record.get('schemaVersion') != '1.0'
            or not isinstance(expected, str)
            or sha256(_canonical(record).encode('utf-8')).hexdigest()
            != expected):
        raise ValueError('Invalid captured SECURITY catalog version or digest')
    record['digest'] = expected
    return SemanticsSnapshot(_canonical(record))


class _Sources:
    """Read only explicitly named resources and retain the bytes used."""

    def __init__(self, root: Path) -> None:
        """Bind the catalog root and initialize its per-capture byte cache.

        Args:
            root: Directory containing the explicitly selected catalog.
        """
        self.root = root.resolve()
        self._raw: dict[Path, bytes] = {}

    def path(self, relative: str, suffixes: frozenset[str]) -> Path:
        """Resolve a portable, catalog-relative path within the catalog root."""
        if (not relative or '\\' in relative or ':' in relative
                or PurePosixPath(relative).is_absolute()
                or PureWindowsPath(relative).drive
                or '..' in PurePosixPath(relative).parts):
            raise ValueError(f'Expected local catalog-relative path: {relative}')
        path = (self.root / relative).resolve()
        if not path.is_relative_to(self.root) or path.suffix.lower() not in suffixes:
            raise ValueError(f'Invalid catalog resource: {relative}')
        return path

    def text(self, path: Path) -> str:
        """Read each selected source once; repeated references reuse its bytes."""
        if path not in self._raw:
            self._raw[path] = path.read_bytes()
        return self._raw[path].decode('utf-8-sig')

    def yaml(self, path: Path, kind: str) -> dict:
        """Load unique string keys and validate the local SECURITY schema."""

        try:
            value = load_yaml(self.text(path), key_policy="string")
        except (yaml.YAMLError, ValueError, RecursionError) as exc:
            raise ValueError(f'{path}: invalid YAML: {exc}') from exc
        _validate(kind, value, str(path))
        return value

    def provenance(self) -> list[dict[str, str]]:
        """Check consistency during capture; hash exactly the acquired bytes."""
        result = []
        for path, raw in sorted(self._raw.items()):
            if path.read_bytes() != raw:
                raise ValueError(f'Catalog resource changed during capture: {path}')
            result.append({'path': path.relative_to(self.root).as_posix(),
                           'sha256': sha256(raw).hexdigest()})
        return result


def _algebra_nodes(value: Any) -> Iterator[CompValue]:
    """Walk translated SPARQL algebra, including nested expressions."""
    if isinstance(value, CompValue):
        yield value
        for child in value.values():
            yield from _algebra_nodes(child)
    elif isinstance(value, (tuple, list, set)):
        for child in value:
            yield from _algebra_nodes(child)


def _query_variables(text: str, source: str) -> frozenset[str]:
    """Validate the bounded local SELECT profile and projected variables.

    Notes:
        Projection is not a guarantee of runtime binding (e.g. OPTIONAL).
        The future interpreter must reject or report missing binding values.
    """
    try:
        algebra = prepareQuery(text).algebra
    except Exception as exc:
        raise ValueError(f'{source}: invalid SPARQL query: {exc}') from exc
    if algebra.name != 'SelectQuery' or algebra['datasetClause']:
        raise ValueError(f'{source}: only local SELECT queries are supported')
    nodes = tuple(_algebra_nodes(algebra))
    invalid = {node.name for node in nodes} - _LOCAL_ALGEBRA
    if invalid:
        raise ValueError(f'{source}: unsupported SPARQL algebra: {sorted(invalid)}')
    graph_names = {node['term'] for node in nodes if node.name == 'Graph'}
    if graph_names - {PROJECT_GRAPH, KNOWLEDGE_GRAPH}:
        raise ValueError(f'{source}: unknown or variable query graph')
    if PROJECT_GRAPH not in graph_names:
        raise ValueError(f'{source}: query must select a project graph occurrence')
    return frozenset(f'?{variable}' for variable in algebra['PV'])


def _variables(value: Any) -> Iterator[str]:
    """Yield variable references from a validated output template."""
    if isinstance(value, str) and value.startswith('?'):
        yield value
    elif isinstance(value, dict):
        for child in value.values():
            yield from _variables(child)
    elif isinstance(value, list):
        for child in value:
            yield from _variables(child)


def _check_rule(rule: dict, variables: frozenset[str],
                signatures: Mapping[str, ResolverSignature]) -> None:
    """Validate phase, resolver contract and template variable references."""
    key = rule['id']
    available = set(variables)
    resolver = rule.get('resolve')
    if resolver is not None:
        signature = signatures.get(resolver['service'])
        if signature is None:
            raise ValueError(f'{key}: unknown resolver signature: {resolver["service"]}')
        if (set(resolver['inputs']) != signature.inputs
                or not signature.outputs <= set(resolver['outputs']) <=
                signature.outputs | signature.optional_outputs):
            raise ValueError(f'{key}: invalid resolver inputs or outputs')
        unknown = set(resolver['inputs'].values()) - available
        if unknown:
            raise ValueError(f'{key}: unprojected resolver input: {sorted(unknown)}')
        outputs = list(resolver['outputs'].values())
        if len(set(outputs)) != len(outputs) or set(outputs) & available:
            raise ValueError(f'{key}: resolver output variables collide')
        available.update(outputs)
    kind = rule['produce']['kind']
    if (kind == 'effectRemoval') != (rule['phase'] == 'effect-removal'):
        raise ValueError(f'{key}: output kind incompatible with phase')
    if (kind == 'derivedCoverage') != (rule['phase'] == 'effect-coverage'):
        raise ValueError(f'{key}: output kind incompatible with phase')
    if kind in {'representationProtection', 'effectRemoval', 'derivedCoverage'} and resolver is None:
        raise ValueError(f'{key}: output requires a concrete resolution service')
    unknown = set(_variables(rule['produce'])) - available
    if unknown:
        raise ValueError(f'{key}: unbound output variable: {sorted(unknown)}')


def _check_policy(policy: dict) -> None:
    """Keep protection families consistent with the evaluated point mode.

    Context evidence must not satisfy an intrinsic representation point, nor
    may a protected payload satisfy a goal required of its resource. Other
    criteria remain external and can require either or both evidence kinds.
    """
    for mode, allowed in (
        ('representation', {'representationProtection'}),
        ('resource', {'contextProtection'}),
    ):
        if any(set(alternative) - allowed
               for alternative in policy['pointCriteria'][mode]['anyOf']):
            raise ValueError(f'{policy["id"]}: incompatible protection kind at {mode}')


def load_semantics(
    manifest: Path,
    signatures: Mapping[str, ResolverSignature] = RESOLVER_SIGNATURES,
) -> SemanticsSnapshot:
    """Load and validate a selected catalog and freeze its declarations.

    Args:
        manifest: Explicit local YAML manifest. All references are relative to
            its directory, never discovered by scanning unrelated files.
        signatures: Injected registry of recognized resolver interfaces. This
            stage checks signatures only; it does not invoke resolver services.

    Returns:
        Immutable snapshot containing rules, policy records, exact query text,
        rule source paths, SHA-256 provenance, and a deterministic digest.

    Raises:
        ValueError: Invalid or incompatible catalog, query, binding or policy.
        OSError: A required local source cannot be read.

    References:
        SE-D04/05, SE-E02/07/08; SW-REPO-01; KC-07/08.
    """
    manifest = manifest.resolve()
    sources = _Sources(manifest.parent)
    yaml_suffixes = frozenset({'.yaml', '.yml'})
    if manifest.suffix.lower() not in yaml_suffixes:
        raise ValueError('Expected YAML semantics manifest')
    record = sources.yaml(manifest, 'manifest')
    rules, policies, queries = [], [], {}
    used_paths = {manifest}
    rule_ids, policy_ids = set(), set()
    for relative in record['rules']:
        path = sources.path(relative, yaml_suffixes)
        if path in used_paths:
            raise ValueError(f'Duplicate catalog resource: {relative}')
        used_paths.add(path)
        rule = sources.yaml(path, 'rule')
        if rule['id'] in rule_ids:
            raise ValueError(f'Duplicate rule ID: {rule["id"]}')
        rule_ids.add(rule['id'])
        query_path = sources.path(rule['match']['query'], frozenset({'.rq'}))
        query_name = query_path.relative_to(sources.root).as_posix()
        query = sources.text(query_path)
        variables = _query_variables(query, query_name)
        _check_rule(rule, variables, signatures)
        # Canonical relative paths avoid differing lookup keys on Windows.
        rule['match']['query'] = query_name
        queries[query_name] = query
        rules.append({'source': path.relative_to(sources.root).as_posix(),
                      'declaration': rule})
    for relative in record['policies']:
        path = sources.path(relative, yaml_suffixes)
        if path in used_paths:
            raise ValueError(f'Duplicate catalog resource: {relative}')
        used_paths.add(path)
        policy = sources.yaml(path, 'evaluation-policy')
        if policy['id'] in policy_ids:
            raise ValueError(f'Duplicate evaluation policy ID: {policy["id"]}')
        policy_ids.add(policy['id'])
        _check_policy(policy)
        policies.append(policy)
    if record['defaultPolicy'] not in policy_ids:
        raise ValueError(f'Unknown default evaluation policy: {record["defaultPolicy"]}')
    metadata = {'schemaVersion': record['schemaVersion'], 'id': record['id'],
                'version': record['version'], 'defaultPolicy': record['defaultPolicy'],
                'rules': sorted(rules, key=lambda row: row['declaration']['id']),
                'policies': sorted(policies, key=lambda row: row['id']),
                'queries': queries, 'sources': sources.provenance()}
    metadata['digest'] = sha256(_canonical(metadata).encode('utf-8')).hexdigest()
    return SemanticsSnapshot(_canonical(metadata))


def validate_payload(payload: dict) -> None:
    """Validate the specialist payload, without replacing EngineResult v1.

    Args:
        payload: JSON-compatible SECURITY result (not the common envelope).

    Raises:
        ValueError: Invalid schema, duplicate evidence IDs or dangling links.

    Notes:
        This does not certify resolution, coverage or occurrence completeness.
        Those semantic obligations belong to the subsequent reasoning stages.
    """
    _validate('payload', payload, 'SECURITY payload')
    evidence = payload['securityEvidence']
    records = evidence + payload['effectRemovals']
    if len({item['id'] for item in records}) != len(records):
        raise ValueError('SECURITY payload: duplicate evidence or removal ID')
    by_id = {item['id']: item for item in evidence}
    for item in evidence:
        if item['kind'] != 'derivedCoverage':
            continue
        parent = by_id.get(item['originEvidence'])
        if not parent or parent['kind'] != 'representationProtection':
            raise ValueError('SECURITY payload: invalid coverage origin')
        root = parent['binding']['concretePath']
        path = item['concretePath']
        if (len(path) <= len(root) or path[:len(root)] != root
                or path[-1] != item['target']
                or item['goal'] != parent['goal']
                or item['effect'] != parent['effect']):
            raise ValueError('SECURITY payload: inconsistent derived coverage')
    for item in payload['effectRemovals']:
        # SEC-R5 / INT-API-05: the origin link is mandatory at the boundary.
        parent = by_id.get(item['originEvidence'])
        if (not parent or parent['kind'] != 'representationProtection'
                or parent['target'] != item['inputTarget']
                or parent['effect'] != item['effect']
                or parent['goal'] != item['goal']
                or parent['origin'] != item['origin']):
            raise ValueError('SECURITY payload: inconsistent removal origin')
    ids = set(by_id)
    selections = {item['id']: item for item in payload['policySelections']}
    if len(selections) != len(payload['policySelections']):
        raise ValueError('SECURITY payload: duplicate requirement policy selection')
    for evaluation in payload['goalEvaluations']:
        links = set(evaluation['supportingEvidence']) | set(evaluation['contextualEvidence'])
        for point in evaluation['points']:
            links.update(point['supportingEvidence'])
        if links - ids:
            raise ValueError('SECURITY payload: unknown supporting evidence ID')
        if 'requirementPolicy' in evaluation:
            selection = selections.get(evaluation['requirementPolicy'])
            if (selection is None
                    or evaluation['matchId'] not in selection['matchIds']
                    or evaluation['patternId'] != selection['pattern']
                    or evaluation['requiredGoal'] != selection['requiredGoal']):
                raise ValueError('SECURITY payload: unknown requirement policy match')
