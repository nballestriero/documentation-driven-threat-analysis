"""SEC-POL-01–06: adapt R4 pattern selections to the SE-04A evaluator."""
from __future__ import annotations

from collections.abc import Mapping, Sequence

from rdflib import Graph, URIRef

from .goal_evaluation import GoalEvaluator, Point
from .occurrences import path_between


def _upstream_path(evaluator: GoalEvaluator, start: tuple, end: tuple,
                   path: list) -> bool:
    """Retain R4's unique upstream profile without reevaluating effects."""
    if not path:
        return False
    origin = start
    visited = set()
    while evaluator.incoming.get(origin):
        parents = evaluator.incoming[origin]
        if origin in visited or len(parents) != 1:
            return False
        visited.add(origin)
        origin = next(iter(parents))
    return path_between(evaluator.edges, origin, end)[-len(path):] == path


def evaluate_policy_scope(evaluator: GoalEvaluator, scope: dict, goal: URIRef) -> dict:
    """Evaluate one bound SEC-POL scope using the existing point evaluator.

    The native pattern match and bound scope are inputs, not evidence. R4's
    unique upstream and transit profiles are unchanged by this extraction.
    """
    start, end = ((URIRef(scope[name]['operation']), scope[name]['direction'],
                   URIRef(scope[name]['element'])) for name in ('start', 'end'))
    path = path_between(evaluator.edges, start, end)
    if not _upstream_path(evaluator, start, end, path):
        path = []
    if scope['kind'] == 'transit':
        channel_node = (URIRef(scope['channel']), 'transit', start[2])
        # SEC-POL-03: exactly the bound sender/channel/receiver handoff.
        path = [channel_node] if path == [start, channel_node, end] else []
    points = tuple(Point(op, side, element,
                         {'transit': 'transit', 'stored': 'stored'}.get(
                             side, 'representation')) for op, side, element in path)
    row = evaluator.evaluate_scope(start[2], goal, points)
    if not points:
        row['status'] = evaluator.policy['outcomes']['unresolved']
        row['reason'] = 'No unique scoped or upstream path'
    return row


def evaluate_policies(project: Graph, knowledge: Graph, evaluator: GoalEvaluator,
                      patterns: Mapping[str, dict], rules: Sequence[dict],
                      modules: Sequence[str]) -> tuple[list[dict], list[dict]]:
    """Consume validated SEC-POL rules and resolved Pattern Engine definitions.

    Return evaluations and selections. Pattern recognition is performed once
    per selected pattern. No project triples or evidence records are changed.
    Invalid configuration raises; missing/ambiguous scoped paths are unresolved.
    """
    from pattern_engine import run_pattern

    if len({rule['id'] for rule in rules}) != len(rules):
        raise ValueError('Duplicate requirement policy ID')
    native = {key: run_pattern(patterns[key], project, knowledge, modules)
              for key in sorted({rule['pattern'] for rule in rules})}
    evaluations, selections = [], []
    for rule in sorted(rules, key=lambda row: row['id']):
        pattern = rule['pattern']
        goal = URIRef(rule['goal'])
        ids = []
        for match in native[pattern]['matches']:
            binding = {key: value['value'] for key, value in match['bindings'].items()}
            if any(binding[key] != value for key, value in rule['where'].items()):
                continue
            ids.append(match['id'])
            declared = rule['scope']
            scope = {'kind': declared['kind']}
            for name in ('start', 'end'):
                port = declared[name]
                scope[name] = dict(operation=binding[port['operation']],
                                   direction=port['direction'], element=binding[port['element']])
            if scope['kind'] == 'transit':
                scope['channel'] = binding[declared['channel']]
            row = evaluate_policy_scope(evaluator, scope, goal)
            row.update(requirementPolicy=rule['id'], matchId=match['id'],
                       patternId=pattern, binding=binding, scope=scope)
            evaluations.append(row)
        selections.append(dict(id=rule['id'], pattern=pattern, requiredGoal=str(goal),
                               status='matched' if ids else 'noMatch', matchIds=sorted(ids),
                               reason='Selected pattern bindings' if ids else 'No selected binding'))
    return evaluations, selections
