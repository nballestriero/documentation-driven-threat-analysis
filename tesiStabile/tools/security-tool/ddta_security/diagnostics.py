"""SE-05A/C: adapt SE-04 results to DG-EVD and DG-CLS, without new reasoning.

Goal evaluations and optionally existing analysis observations become findings.
Scope omissions, noMatch and unknown runtime states are not failures. Source coordinates belong to the
common locator; no source parsing or severity decisions occur here.
"""
from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from collections.abc import Iterator

from rdflib import Graph, URIRef
from ddta_diagnostics import (PolicySource, SemanticEvidence, classify,
                              load_catalog, load_policy, validate_evidence)
from ddta_engine.base import DDTAEngine
from ddta_engine.result import EngineOutput, EngineResult

from .interpreter import Analysis, canonical
from .semantics import validate_payload
from .specialist import S

_DIRECTORY = Path(__file__).parent
_SITUATIONS = {
    'partiallyCovered': ('SEC-GOAL-PARTIAL', 'Ideal coverage is partial.'),
    'notDemonstrated': ('SEC-GOAL-NOT-DEMONSTRATED',
                        'Required ideal coverage is not demonstrated.'),
    'notEvaluated': ('SEC-GOAL-NOT-EVALUATED',
                     'Required ideal coverage could not be evaluated.'),
    'contradicted': ('SEC-GOAL-CONTRADICTED',
                     'The evaluation reports an explicit contradiction.'),
}


# SE-05C: these codes describe observations, not new security conclusions.
_OBSERVATIONS = {
    'ambiguous': 'SEC-ANALYSIS-AMBIGUOUS',
    'unresolved': 'SEC-ANALYSIS-UNRESOLVED',
    'unsupported': 'SEC-ANALYSIS-UNSUPPORTED',
    'access-content-count': 'SEC-ACCESS-CONTENT-COUNT',
    'access-contract-unresolved': 'SEC-ACCESS-CONTRACT-UNRESOLVED',
    'topology': 'SEC-PATH-INCOMPLETE',
    'functional': 'SEC-FUNCTIONAL-LIMITATION',
}
_FUNCTIONAL_LIMITS = {
    'incomplete-or-residual-path', 'non-unique-functional-occurrences',
    'functional-precedence-not-aligned-with-call-order',
}


def _observation(project: Graph, code: str, original: dict, scope: dict,
                 resources: list[str | None]) -> dict:
    """Adapt an existing observation, with asserted project anchors only.

    No anchor is invented when a rule supplies no identifiable resource.
    Classification and source positions remain common-service responsibilities.
    """
    anchors = list(dict.fromkeys(iri for iri in resources
                                if isinstance(iri, str) and any(
                                    project.triples((URIRef(iri), None, None)))))
    subject = anchors[0] if anchors else None
    finding = dict(code=code, source='security-analysis-observation',
                   message=f"Analysis observation ({scope['kind']}): "
                           f"{canonical(original)}. Not a vulnerability finding.",
                   observation=deepcopy(original), evaluationScope=deepcopy(scope),
                   semanticEvidence=[_resource(iri, 'primary' if i == 0 else 'context')
                                     for i, iri in enumerate(anchors)])
    if subject is not None:
        finding['subject'] = subject
    return finding


def _rule_observations(project: Graph, issues: tuple | list,
                       scope: dict) -> Iterator[dict]:
    """Translate interpreter observations without inferring their causes."""
    for issue in issues:
        code = _OBSERVATIONS.get(issue['status'])
        if code is None:
            raise ValueError(f"Unknown interpreter observation: {issue['status']}")
        bindings = issue.get('bindings', {})
        # Prefer the bound operation/resource; other actual project bindings
        # are explanatory context, not independent findings (DG-EVD).
        resources = [bindings.get(key) for key in ('?function', '?resource')]
        resources += [issue.get('function')]
        resources += [bindings[key] for key in sorted(bindings)]
        yield _observation(project, code, issue, scope, resources)


def collect_observations(project: Graph, result: Analysis | dict) -> list[dict]:
    """Adapt reported rule, access and path limitations, without new analysis.

    General profile disclaimers, noMatch, and unknown runtime states are not
    observations. Path-specific limitations are kept separate from model ones.
    """
    if isinstance(result, Analysis):
        return sorted(_rule_observations(project, result.issues, {'kind': 'model'}),
                      key=canonical)
    findings = list(_rule_observations(project, result['modelAnalysis']['issues'],
                                      {'kind': 'model'}))
    process = result['process']
    # Topology issues remain process-level; path-specific reasons retain path IDs.
    represented = {p['reason'] + ':' + p['steps'][-1] for p in result['paths']
                   if p['status'] != 'candidate' and p['steps']}
    for issue in result['topologyIssues']:
        if issue not in represented:
            findings.append(_observation(project, _OBSERVATIONS['topology'],
                                         {'reason': issue},
                                         {'kind': 'process-topology', 'process': process},
                                         [process]))
    for path in result['paths']:
        scope = dict(process=process, pathId=path['id'], steps=list(path['steps']),
                     branches=deepcopy(path['branches']), feasibility=path['feasibility'])
        if path['status'] != 'candidate':
            findings.append(_observation(project, _OBSERVATIONS['topology'],
                                         {'reason': path['reason']},
                                         dict(scope, kind='process-topology'),
                                         list(path['steps'][-1:]) or [process]))
        analysis = path.get('analysis')
        if analysis is not None:
            local = dict(scope, kind='local-step-and-access')
            findings.extend(_rule_observations(project, analysis['issues'], local))
            for step, reason in analysis['accessIssues']:
                findings.append(_observation(project, _OBSERVATIONS[reason],
                                             {'step': step, 'reason': reason}, local, [step]))
        use = path.get('functionalUse', {})
        hypothesis = use.get('hypothesis')
        if hypothesis is not None:
            conditional = dict(scope, kind='conditional-functional',
                               assumptions=list(hypothesis['assumptions']),
                               runtimeEffectState='unknown')
            findings.extend(_rule_observations(project, hypothesis['issues'], conditional))
        for reason in use.get('limitations', ()):
            if reason in _FUNCTIONAL_LIMITS:
                findings.append(_observation(project, _OBSERVATIONS['functional'],
                                             {'reason': reason},
                                             dict(scope, kind='functional-profile',
                                                  runtimeEffectState='unknown'),
                                             [call['step'] for call in use['calls']]))
    return sorted(findings, key=canonical)


def _resource(iri: str, role: str) -> SemanticEvidence:
    """Use a semantic resource anchor, never a document coordinate."""
    return validate_evidence(dict(kind='resource', graph='project',
                                  subject=dict(kind='iri', value=iri), role=role))


def _anchors(project: Graph, row: dict, scope: dict) -> list[SemanticEvidence]:
    """Anchor actual project declarations; policy matches are not assertions.

    Inferred requirements are anchored to their resource rather than inventing
    a source triple. Only explicitly present operation resources are context.
    """
    target, goal = row['target'], row['requiredGoal']
    if ('requirementPolicy' not in row and
            (URIRef(target), S.requiresGoal, URIRef(goal)) in project):
        primary = validate_evidence(dict(
            kind='triple', graph='project', subject=dict(kind='iri', value=target),
            predicate=str(S.requiresGoal), object=dict(kind='iri', value=goal),
            focus='predicate', role='primary'))
    else:
        primary = _resource(target, 'primary')
    operations = {point['operation'] for point in row['points']}
    bound = row.get('scope', {})
    operations.update(bound[end]['operation'] for end in ('start', 'end')
                      if end in bound)
    if 'channel' in bound:
        operations.add(bound['channel'])
    operations.update(scope.get('steps', ()))
    return [primary] + [_resource(iri, 'context') for iri in sorted(operations - {target})
                        if any(project.triples((URIRef(iri), None, None)))]


def _scopes(result: Analysis | dict) -> Iterator[tuple[dict, dict]]:
    """Yield the existing isolated payloads and their descriptive scopes."""
    if isinstance(result, Analysis):
        yield result.payload, {'kind': 'model'}
        return
    yield result['modelAnalysis']['payload'], {'kind': 'model'}
    for path in result['paths']:
        context = dict(process=result['process'], pathId=path['id'],
                       steps=list(path['steps']), branches=deepcopy(path['branches']),
                       feasibility=path['feasibility'])
        if path.get('analysis') is not None:
            yield path['analysis']['payload'], dict(context, kind='local-step-and-access')
        hypothesis = path.get('functionalUse', {}).get('hypothesis')
        if hypothesis is not None:
            yield hypothesis['payload'], dict(context, kind='conditional-functional',
                                             assumptions=list(hypothesis['assumptions']),
                                             runtimeEffectState='unknown')


def collect_findings(project: Graph, result: Analysis | dict) -> list[dict]:
    """Translate existing aggregate evaluations into unclassified findings.

    Args:
        project: Asserted project RDF for semantic anchors, not a materialized view.
        result: SE-04 Analysis or analyze_paths envelope for that project.

    Returns:
        Deterministically ordered findings with original evaluations and scope.
        No mutation, deduced vulnerability, or cross-scope evidence merging.
    """
    findings = []
    for payload, scope in _scopes(result):
        validate_payload(payload)
        for row in payload['goalEvaluations']:
            if row['status'] == 'covered':
                continue
            code, message = _SITUATIONS[row['status']]
            finding = dict(code=code, source='security-goal-evaluation',
                           message=f"{message} Target: {row['target']}; "
                                   f"goal: {row['requiredGoal']}; scope: {scope['kind']}.",
                           subject=row['target'], evaluation=deepcopy(row),
                           evaluationScope=deepcopy(scope),
                           semanticEvidence=_anchors(project, row, scope))
            findings.append(finding)
    return sorted(findings, key=canonical)


class SecurityDiagnosticAdapter(DDTAEngine[tuple[Graph, Analysis | dict]]):
    """Reuse the common Template Method and classification service (DG-CLS)."""

    def __init__(self, policy_source: PolicySource) -> None:
        """Capture a validated external policy; no engine-specific fallback."""
        catalog = load_catalog(_DIRECTORY / 'diagnostic-catalog.yaml')
        if catalog != ({entry[0] for entry in _SITUATIONS.values()}
                       | set(_OBSERVATIONS.values())):
            raise ValueError('SECURITY diagnostic catalog differs from adapter codes')
        self._policy = deepcopy(load_policy(policy_source, catalog=catalog))

    def analyze(self, context: tuple[Graph, Analysis | dict],
                options: dict) -> EngineOutput:
        """Classify findings, preserving semantic results and scope metadata."""
        if set(options) - {'include_analysis_issues'} or not isinstance(
                options.get('include_analysis_issues', False), bool):
            raise ValueError('Invalid diagnostic adapter options')
        project, result = context
        rows = collect_findings(project, result)
        if options.get('include_analysis_issues', False):
            rows.extend(collect_observations(project, result))
        findings = [dict(diagnostic=classify(finding, self._policy),
                         **({'contextResource': finding['subject']}
                            if 'subject' in finding else {}))
                    for finding in sorted(rows, key=canonical)]
        payload = (dict(payload=result.payload, issues=result.issues)
                   if isinstance(result, Analysis) else result)
        return dict(findings=findings, payload=deepcopy(payload))


def diagnose(project: Graph, result: Analysis | dict, *,
             policy_source: PolicySource,
             include_analysis_issues: bool = False) -> EngineResult:
    """Return common EngineResult v1 for an already evaluated SECURITY result.

    Args:
        project: Asserted project graph used for semantic anchors.
        result: Existing model or path analysis result.
        policy_source: External DG-CLS policy.
        include_analysis_issues: Also adapt SE-05C analysis observations.
            Defaults to False for compatibility with the SE-05A API.

    Returns:
        Classified findings and the unchanged specialist payload.
    """
    return SecurityDiagnosticAdapter(policy_source).run(
        (project, result), {'include_analysis_issues': include_analysis_issues})
