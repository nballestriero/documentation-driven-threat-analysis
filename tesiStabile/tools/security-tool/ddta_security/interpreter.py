"""Execute captured SECURITY declarations (SE-03, SE-D01/04, SE-E01–08)."""
from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from hashlib import sha256
import json
from typing import Any

from rdflib import Graph, URIRef

from .query_context import query_dataset
from .resolvers import Resolution, Resolvers
from .semantics import SemanticsSnapshot, validate_payload
from .specialist import S, validate_knowledge, validate_project


def canonical(value: object) -> str:
    """Return deterministic JSON for record identity and ordering."""
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False)


def substitute(template: object, bindings: dict) -> object:
    """Resolve declared variables; fail explicitly on unbound values."""
    if isinstance(template, str) and template.startswith('?'):
        return bindings[template]
    if isinstance(template, dict):
        return {key: substitute(value, bindings) for key, value in template.items()}
    if isinstance(template, list):
        return [substitute(value, bindings) for value in template]
    return template


@dataclass(frozen=True)
class Analysis:
    """Specialist payload and unresolved rule observations (SEC-R2/R4/R5).

    The frozen record prevents reassignment of fields, not mutation of nested
    dictionaries. The diagnostic adapter consumes this result without changing
    it and copies the payload when publishing common findings.
    """

    payload: dict
    issues: tuple[dict, ...]


def interpret(snapshot: SemanticsSnapshot, project_view: Graph, knowledge: Graph,
              registry: Mapping[str, Callable], policy_id: str | None = None) -> Analysis:
    """Execute local SELECT, registered resolve and produce declarations.

    Args:
        snapshot: Validated captured catalog, including exact query text.
        project_view: Materialized project graph.
        knowledge: Reference knowledge, distinct from project assertions.
        registry: Explicit resolver adapters supplied by the caller.
        policy_id: Selected policy identity; this function records metadata
            without evaluating goal requirements.

    Returns:
        Validated payload and observations for unresolved rule occurrences.
    """
    catalog = snapshot.metadata()
    policy = snapshot.policy(policy_id)
    dataset = query_dataset(project_view, knowledge)
    evidence, removals, ideals, issues = {}, {}, {}, []
    handled_modes = set()
    for phase in ('effect-resolution', 'effect-removal', 'effect-coverage'):
        for entry in catalog['rules']:
            rule = entry['declaration']
            if rule['phase'] != phase:
                continue
            key = rule['id']
            result = dataset.query(catalog['queries'][rule['match']['query']])
            for row in result:
                if any(not isinstance(value, URIRef) for value in row.asdict().values()):
                    issues.append(dict(rule=key, status='unresolved', reason='Non-IRI binding'))
                    continue
                bindings = {'?' + k: str(v) for k, v in row.asdict().items()}
                if phase == 'effect-coverage':
                    handled_modes.add((bindings.get('?function'), bindings.get('?effect'),
                                       bindings.get('?coverageSemantics')))
                spec = rule.get('resolve')
                resolution = Resolution('resolved', ({},))
                try:
                    if spec:
                        resolver = registry.get(spec['service'])
                        resolution = (resolver(substitute(spec['inputs'], bindings),
                                               list(evidence.values())) if resolver else
                                      Resolution('unsupported'))
                    if rule['produce']['kind'] == 'representationProtection':
                        ideal = {k: bindings['?' + k] for k in
                                 ('function', 'effect', 'goal', 'referenceTarget')}
                        ideal.update(resolutionStatus=resolution.status,
                                     candidateTargets=list(resolution.candidates))
                        ideals[canonical(ideal)] = ideal
                    if resolution.status != 'resolved':
                        issues.append(dict(rule=key, status=resolution.status,
                                           bindings=bindings))
                        continue
                    for resolved in resolution.rows:
                        variables = dict(bindings)
                        if spec:
                            variables.update({v: resolved[k] for k, v in spec['outputs'].items()})
                        record = substitute(rule['produce'], variables)
                        identity = canonical(record)
                        records = removals if phase == 'effect-removal' else evidence
                        if identity not in records:
                            record['id'] = 'SEC-' + sha256(identity.encode()).hexdigest()
                            record['derivation'] = {'rules': []}
                            records[identity] = record
                        rules = records[identity]['derivation']['rules']
                        if key not in rules:
                            rules.append(key)
                except KeyError as exc:
                    issues.append(dict(rule=key, status='unresolved',
                                       reason=f'Missing binding {exc}', bindings=bindings))
    for item in evidence.values():
        if item['kind'] != 'representationProtection':
            continue
        for mode in knowledge.objects(URIRef(item['effect']), S.hasCoverageSemantics):
            key = (item['origin']['entity'], item['effect'], str(mode))
            if key not in handled_modes:
                issues.append(dict(rule='SEC-07', status='unsupported',
                                   reason='No coverage rule for declared mode',
                                   function=key[0], effect=key[1], coverageSemantics=key[2]))
    payload = dict(schemaVersion='1.0', idealEffects=[ideals[k] for k in sorted(ideals)],
                   securityEvidence=[evidence[k] for k in sorted(evidence)],
                   effectRemovals=[removals[k] for k in sorted(removals)],
                   goalEvaluations=[], policySelections=[],
                   analysisMetadata=dict(catalogId=catalog['id'], catalogVersion=catalog['version'],
                       catalogDigest=catalog['digest'], evaluationPolicy=policy['id'],
                       evaluationPolicyVersion=policy['version']))
    validate_payload(payload)
    return Analysis(payload, tuple(sorted(issues, key=canonical)))


def analyze(project: Graph, knowledge: Graph, snapshot: SemanticsSnapshot,
            *, materialize: Callable[[Graph, Graph], Graph] | None = None,
            compare: Callable[..., Mapping[str, Any]] | None = None,
            policy_id: str | None = None,
            evaluate_goals: bool = False, patterns: Mapping[str, dict] | None = None,
            requirement_policies: Sequence[dict] = (), modules: Sequence[str] = ()) -> Analysis:
    """Compose existing materialization, validation and comparison services.

    Args:
        project: Asserted project RDF.
        knowledge: Captured ontology and specialist reference RDF.
        snapshot: Validated semantics and evaluation policy catalog.
        materialize: Optional callable receiving asserted project and
            knowledge graphs and returning a materialized project view.
            Defaults to the existing Patterns service.
        compare: Optional callable implementing the Contracts public API.
            The resolver supplies project, knowledge, function, mode and
            reference; the result exposes comparisons and diagnostics.
        policy_id: Explicit evaluation policy identity or None for default.
        evaluate_goals: Evaluate requirements in addition to recognition.
        patterns: Resolved native pattern definitions, when selected.
        requirement_policies: Explicit selected SEC-POL declarations.
        modules: Active ontology modules for native pattern recognition.

    Returns:
        Analysis with documentary evidence and, if requested, goal results.

    Raises:
        ValueError: Invalid declarations or incompatible policy options.

    Notes:
        Does not register a worker or modify either RDF input. SEC-POL rules
        are revalidated before native pattern matching.
    """
    if materialize is None:
        from pattern_engine import materialize
    if compare is None:
        from ddta_ontology.reference_comparison import compare
    issues = validate_knowledge(knowledge)
    if issues:
        raise ValueError(canonical(issues))
    view = materialize(project, knowledge)
    issues = validate_project(project, view, knowledge)
    if issues:
        raise ValueError(canonical(issues))
    registry = Resolvers(project, knowledge, view, compare).registry()
    result = interpret(snapshot, view, knowledge, registry, policy_id)
    if not evaluate_goals:
        if requirement_policies:
            raise ValueError("Requirement policies need goal evaluation")
        return result
    return evaluate_analysis(project, view, knowledge, snapshot, result,
                             policy_id=policy_id, patterns=patterns,
                             requirement_policies=requirement_policies, modules=modules)


def evaluate_analysis(project: Graph, view: Graph, knowledge: Graph,
                      snapshot: SemanticsSnapshot, result: Analysis, *,
                      policy_id: str | None = None,
                      patterns: Mapping[str, dict] | None = None,
                      requirement_policies: Sequence[dict] = (),
                      modules: Sequence[str] = ()) -> Analysis:
    """Evaluate an existing SE-03 result on its validated materialized view.

    Args:
        project: Asserted model used for native pattern recognition.
        view: The same materialized view used to recognize the evidence.
        knowledge: Captured ontology and specialist graph.
        snapshot: Validated semantics and evaluation policy catalog.
        result: Descriptive analysis belonging to this view.
        policy_id: Optional evaluation policy identity.
        patterns: Explicitly resolved native pattern definitions.
        requirement_policies: Selected SEC-POL declarations.
        modules: Active ontology modules for the Pattern Engine.

    Returns:
        Analysis with evaluated requirements and original evidence IDs.
        No repeated recognition, materialization, or graph modification.
    """
    from .goal_evaluation import GoalEvaluator, evaluate_requirements
    payload = dict(result.payload)
    evaluator = GoalEvaluator(view, payload, snapshot.policy(policy_id))
    payload['goalEvaluations'] = evaluate_requirements(
        view, payload, snapshot.policy(policy_id), evaluator=evaluator)
    if requirement_policies:
        from .pattern_requirements import evaluate_policies
        from .policies import parse_policies
        import yaml

        if patterns is None:
            raise ValueError('Requirement policies need resolved patterns')
        rules = parse_policies(yaml.safe_dump(list(requirement_policies)), patterns, knowledge)
        evaluations, selections = evaluate_policies(project, knowledge, evaluator,
                                                     patterns, rules, modules)
        payload['goalEvaluations'].extend(evaluations)
        payload['policySelections'] = selections
    validate_payload(payload)
    return Analysis(payload, result.issues)


def analyze_goals(project: Graph, knowledge: Graph, snapshot: SemanticsSnapshot,
                  *, materialize: Callable[[Graph, Graph], Graph] | None = None,
                  compare: Callable[..., Mapping[str, Any]] | None = None,
                  policy_id: str | None = None,
                  patterns: Mapping[str, dict] | None = None,
                  requirement_policies: Sequence[dict] = (), modules: Sequence[str] = ()) -> Analysis:
    """SE-04A/B: evaluate explicit and optional pattern requirements.

    Args:
        project: Asserted project RDF.
        knowledge: Captured ontology and specialist reference RDF.
        snapshot: Validated semantics and evaluation policy catalog.
        materialize: Optional materialization callable, as in analyze().
        compare: Optional Contracts comparison callable, as in analyze().
        policy_id: Explicit evaluation policy identity or None for default.
        patterns: Resolved native pattern definitions, when selected.
        requirement_policies: Explicit selected SEC-POL declarations.
        modules: Active ontology modules for native pattern recognition.

    Returns:
        Model-level analysis with evaluated requirements.

    Raises:
        ValueError: Invalid declarations or incompatible policy options.

    Notes:
        Candidate path evaluation uses path_analysis.analyze_paths.
    """
    return analyze(project, knowledge, snapshot, materialize=materialize,
                   compare=compare, policy_id=policy_id, evaluate_goals=True, patterns=patterns,
                   requirement_policies=requirement_policies, modules=modules)
