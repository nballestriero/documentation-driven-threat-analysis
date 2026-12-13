"""SE-04C: adapt PROCESS candidate views to the existing goal evaluator.

SEC-POL-01–06 and SEC-R2/R4/R5/R6: a selected model match is a requirement,
not security evidence. A candidate may omit occurrences or operational context.
No global evidence is imported and no new PROCESS traversal is implemented.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Collection
from copy import deepcopy

from rdflib import Graph, RDF, URIRef

from .goal_evaluation import GoalEvaluator, evaluate_requirements
from .pattern_requirements import evaluate_policy_scope
from .semantics import validate_payload
from .specialist import D


def _required_roles(view: Graph, match: dict) -> set[URIRef]:
    """Return matched operational and resource roles needed by the scope.

    Boundary/system and other descriptive bindings retain their model-level
    provenance; they do not supply occurrence evidence in a candidate view.
    """
    roles = {URIRef(match['scope'][end]['operation']) for end in ('start', 'end')}
    if match['scope']['kind'] == 'transit':
        roles.add(URIRef(match['scope']['channel']))
    for value in match['binding'].values():
        node = URIRef(value)
        if any((node, RDF.type, kind) in view for kind in (
                D.Function, D.Process, D.ProcessStep, D.Resource, D.StoredContent)):
            roles.add(node)
    return roles


def evaluate_path_scope(view: Graph, payload: dict, model_view: Graph,
                        model_payload: dict, policy: dict,
                        operations: Collection[str]) -> tuple[dict, dict]:
    """Evaluate an existing isolated view, retaining model match provenance.

    Args:
        view: Isolated, materialized candidate projection already analyzed.
        payload: SE-03 evidence produced for exactly that projection.
        model_view: Validated whole-model view, used only to identify roles.
        model_payload: Whole-model evaluations and native pattern selections.
        policy: Selected external evaluation policy.
        operations: Explicitly selected operation identities in the view.

    Returns:
        A schema-valid local payload and scope metadata. Only local evidence
        can support an evaluation. Omitted requirements/matches are recorded
        outside the payload, never inferred absent, satisfied or violated.
        A partially projected match is unresolved, not a new pattern match.
    """
    result = dict(payload)
    evaluator = GoalEvaluator(view, result, policy)
    explicit = evaluate_requirements(view, result, policy, evaluator=evaluator)
    local_pairs = {(row['target'], row['requiredGoal']) for row in explicit}
    omitted = []
    unprojected = []
    evaluations = list(explicit)
    selected_matches = defaultdict(set)
    selected = {URIRef(value) for value in operations}

    for model_row in model_payload['goalEvaluations']:
        if 'requirementPolicy' not in model_row:
            pair = (model_row['target'], model_row['requiredGoal'])
            if pair not in local_pairs:
                omitted.append(dict(target=pair[0], requiredGoal=pair[1]))
            continue
        scope = model_row['scope']
        ends = {URIRef(scope[name]['operation']) for name in ('start', 'end')}
        identity = dict(requirementPolicy=model_row['requirementPolicy'],
                        matchId=model_row['matchId'], patternId=model_row['patternId'])
        if not ends & selected:
            unprojected.append(dict(**identity, reason='no-selected-scope-endpoint'))
            continue
        goal = URIRef(model_row['requiredGoal'])
        target = URIRef(model_row['target'])
        required = _required_roles(model_view, model_row)
        # A match cannot be credited if a bound operational/resource role is
        # outside this view. In particular the functional hypothesis has no
        # channel or store context, even when both endpoint functions occur.
        missing = {role for role in required if not any(view.triples((role, None, None)))}
        nodes = {(URIRef(scope[name]['operation']), scope[name]['direction'],
                  URIRef(scope[name]['element'])) for name in ('start', 'end')}
        if missing or not ends <= selected or not nodes <= evaluator.nodes:
            row = evaluator.evaluate_scope(target, goal, ())
            row['status'] = policy['outcomes']['unresolved']
            row['reason'] = 'Bound policy scope not fully projected in candidate'
        else:
            row = evaluate_policy_scope(evaluator, scope, goal)
        row.update(**identity, binding=deepcopy(model_row['binding']), scope=deepcopy(scope))
        evaluations.append(row)
        selected_matches[identity['requirementPolicy']].add(identity['matchId'])

    selections = []
    for selection in model_payload['policySelections']:
        ids = selected_matches.get(selection['id'])
        if ids:
            selections.append(dict(selection, matchIds=sorted(ids),
                                   reason='Model match projected to candidate scope'))
    result['goalEvaluations'] = evaluations
    result['policySelections'] = selections
    validate_payload(result)
    metadata = dict(
        basis='candidate-occurrences-only',
        omittedExplicitRequirements=sorted(omitted, key=lambda row: (
            row['target'], row['requiredGoal'])),
        policySelectionBasis='native-model-matches-not-rematched',
        unprojectedPolicyMatches=sorted(unprojected, key=lambda row: (
            row['requirementPolicy'], row['matchId'])),
    )
    return result, metadata
