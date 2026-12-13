"""Functional hypotheses on PROCESS call sites, not runtime effect states.

CORE Process/Contract sheets and PROCESS §9.3: a realization link is not
proof of conformity; invocation does not guarantee completion. SEC-R2/R5/R6
are reused unchanged on a restricted documentary functional view.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import asdict
from typing import Any

from rdflib import Graph, RDF, URIRef

from ddta_process_paths import Path, resolve_function_uses

from .interpreter import interpret
from .occurrences import D, P, project_path
from .path_goals import evaluate_path_scope
from .resolvers import Resolvers
from .semantics import SemanticsSnapshot


def _functional_view(view: Graph, functions: tuple[str, ...]) -> Graph:
    """Keep selected functions and documentary precedence, not step edges.

    No new triple or channel handoff is introduced. Channel and storage
    contexts are deliberately outside this direct functional hypothesis.
    """
    selected = {URIRef(value) for value in functions}
    excluded = set(view.subjects(RDF.type, D.Function)) - selected
    excluded.update(view.subjects(RDF.type, D.Process))
    excluded.update(view.subjects(RDF.type, D.ProcessStep))
    excluded.update(view.subjects(RDF.type, D.Resource))
    excluded.update(view.objects(None, D.hasStep))
    excluded.update(view.subjects(D.hasStep, None))
    projected = Graph()
    pending = list(selected)
    visited = set()
    while pending:
        subject = pending.pop()
        if subject in visited or subject in excluded:
            continue
        visited.add(subject)
        for predicate, obj in view.predicate_objects(subject):
            if obj in excluded:
                continue
            if predicate in (D.usesChannelForInput, D.usesChannelForOutput,
                             D.usesChannel, D.hasNextStep, P.invokesProcess):
                continue
            projected.add((subject, predicate, obj))
            if (obj, None, None) in view:
                pending.append(obj)
    # SEC-R5's existing functional handoff service uses common system owners.
    # Retain exactly the original membership statements, not other functions.
    for function in selected:
        for relation in (D.hasPrimaryFunction, D.hasSupportFunction):
            for owner in view.subjects(relation, function):
                if owner in excluded:
                    continue
                projected.add((owner, relation, function))
                for kind in view.objects(owner, RDF.type):
                    projected.add((owner, RDF.type, kind))
    return projected


def analyze_functional_path(project: Graph, view: Graph, knowledge: Graph,
                            snapshot: SemanticsSnapshot, path: Path,
                            model_payload: dict,
                            compare: Callable[..., Mapping[str, Any]],
                            policy_id: str | None = None, *,
                            evaluate_goals: bool = False) -> dict:
    """Associate expected effects with direct calls and test a bounded chain.

    Args:
        project: Original asserted project, for the existing comparator.
        view: Materialized validated project graph.
        knowledge: Captured specialist knowledge.
        snapshot: External SECURITY rule catalog.
        path: Local PROCESS candidate or prefix.
        model_payload: Existing whole-model descriptive analysis.
        compare: Existing Contracts comparison service.
        policy_id: Optional evaluation policy selection.
        evaluate_goals: Opt in to the existing evaluator on the isolated view.

    Returns:
        Call-site expectations and, where supported, a conditional functional
        hypothesis. Optional ideal goal evaluation is limited to that view.
        No runtime completion or effect state at any step is inferred.
        Reused functions remain distinct call sites; repeated identities
        are excluded from chain resolution.
    """
    uses = resolve_function_uses(view, path)
    direct_ids: dict[str, set[str]] = {}
    for item in model_payload['securityEvidence']:
        if item['kind'] == 'representationProtection':
            direct_ids.setdefault(item['origin']['entity'], set()).add(item['id'])
    calls = []
    for use in uses:
        record = asdict(use)
        record['completion'] = 'unknown'
        record['expectationBasis'] = 'model-declarations-if-conforming-completion'
        record['interfaces'] = [dict(
            function=function,
            inputs=sorted(map(str, view.objects(URIRef(function), D.hasInputContract))),
            outputs=sorted(map(str, view.objects(URIRef(function), D.hasOutputContract))),
            idealEffects=[item for item in model_payload['idealEffects']
                          if item['function'] == function],
            expectedEvidenceIds=[item['id'] for item in model_payload['securityEvidence']
                                 if (item['kind'] == 'representationProtection' and
                                     item['origin']['entity'] == function) or
                                 (item['kind'] == 'derivedCoverage' and
                                  item['originEvidence'] in direct_ids.get(function, set()))])
            for function in use.functions if use.status != 'invalid-target']
        calls.append(record)
    result = dict(scope='direct-invocations-only', calls=calls,
                  runtimeEffectState='unknown', hypothesis=None,
                  limitations=['no-invocation-completion-inference',
                               'no-step-effect-attribution',
                               'no-nested-call-flattening',
                               'other-step-effects-not-characterized',
                               'no-goal-evaluation'])
    functions = tuple(use.functions[0] for use in uses if use.status == 'single')
    if path.status != 'candidate' or any(c.undetermined for c in path.completions):
        result['limitations'].append('incomplete-or-residual-path')
        return result
    if len(functions) != len(uses) or len(set(functions)) != len(functions):
        result['limitations'].append('non-unique-functional-occurrences')
        return result
    if not functions:
        return result
    scoped = _functional_view(view, functions)
    positions = {URIRef(value): i for i, value in enumerate(functions)}
    # Do not force alignment by dropping a documented precedence.
    # This is a profile limitation, not proof of a runtime contradiction.
    if any(a in positions and b in positions and positions[a] >= positions[b]
           for a, b in scoped.subject_objects(D.mustPrecede)):
        result['limitations'].append('functional-precedence-not-aligned-with-call-order')
        return result
    analysis = interpret(snapshot, scoped, knowledge,
                         Resolvers(project, knowledge, scoped, compare).registry(), policy_id)
    result['hypothesis'] = dict(
        assumptions=['selected-functions-complete-conformingly',
                     'declared-functional-precedences-are-respected',
                     'documented-data-correspondence-holds'],
        scope='selected-functional-contracts-no-channel-or-store-context',
        payload=analysis.payload, issues=analysis.issues,
        occurrenceEdges=sorted([[list(map(str, a)), list(map(str, b))]
                                for a, targets in project_path(scoped).items()
                                for b in targets]))
    if evaluate_goals:
        payload, scope = evaluate_path_scope(
            scoped, analysis.payload, view, model_payload,
            snapshot.policy(policy_id), functions)
        result['hypothesis']['payload'] = payload
        result['hypothesis']['goalEvaluationScope'] = scope
        result['limitations'].remove('no-goal-evaluation')
        result['limitations'].append('goal-evaluations-conditional-functional-scope-only')
    return result
