"""SE-04A: evaluate explicit requirements using existing SECURITY evidence.

Adapt the active-effect traversal in review/security_review.py to occurrence
edges and stable SE-03 evidence IDs. No goal-specific semantics, graph edits,
PROCESS path evaluation is introduced here. Pattern scopes reuse evaluate_scope.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

from rdflib import Graph, RDF, URIRef

from .occurrences import (P, path_between, project_path, unique_element_paths,
                          whole_contract_paths)
from .specialist import D, S

_PORTS = ((D.hasInputContract, 'input'), (D.hasOutputContract, 'output'),
          (P.declaresInputContract, 'input'), (P.declaresOutputContract, 'output'))


@dataclass(frozen=True, order=True)
class Point:
    """One documented occurrence; ambiguity is retained, not guessed."""

    operation: URIRef
    direction: str
    target: URIRef
    mode: str
    unresolved: bool = False

    @property
    def node(self) -> tuple:
        """Return the occurrence key used by the shared projection."""
        return self.operation, self.direction, self.target


def _members(graph: Graph, contract: URIRef) -> set:
    """Find declared member identities even when a composition is cyclic."""
    found = set()
    pending = list(graph.objects(contract, D.hasContractElement))
    while pending:
        member = pending.pop()
        if member not in found:
            found.add(member)
            pending.extend(graph.objects(member, D.hasSubContractElement))
    return found


class GoalEvaluator:
    """Match requirements to evidence in the documented occurrence profile.

    Args:
        view: Materialized project graph, not specialist declarations.
        payload: Validated SE-03 result; evidence is not recomputed.
        policy: Selected validated evaluation policy.

    Notes:
        Whole contracts retain their own identity. Aggregate transport is
        limited to a shared single-member contract as in the R3 review.
        A stored point currently evaluates local context only. Unresolved
        binding, unsupported scopes and ambiguous transport are explicit.
    """

    def __init__(self, view: Graph, payload: dict, policy: dict) -> None:
        """Prepare occurrence and evidence indexes for the selected policy.

        Args:
            view: Materialized project graph, treated as read-only.
            payload: Validated descriptive SECURITY payload.
            policy: Validated evaluation policy selected by the caller.
        """
        self.view = view
        self.payload = payload
        self.policy = policy
        self.edges = project_path(view)
        self.nodes = set(self.edges) | {b for bs in self.edges.values() for b in bs}
        self.incoming = defaultdict(set)
        for a, bs in self.edges.items():
            for b in bs:
                self.incoming[b].add(a)
        self.evidence = payload['securityEvidence']
        self.by_id = {row['id']: row for row in self.evidence}

    def _port(self, operation: URIRef, direction: str, target: URIRef) -> bool:
        """Check explicit, unambiguous membership of a contract at a port."""
        return any(whole_contract_paths(self.view, operation, predicate, target)
                   for predicate, side in _PORTS if side == direction)

    def _contract_transit(self, channel: URIRef, target: URIRef) -> URIRef | None:
        """Resolve R3 single-member aggregate transit without equating roles."""
        if (target, RDF.type, D.Contract) not in self.view:
            return None
        members = _members(self.view, target)
        if len(members) != 1:
            return None
        member = next(iter(members))
        node = (channel, 'transit', member)
        sources = self.incoming[node]
        destinations = self.edges.get(node, set())
        if len(sources) != 1 or len(destinations) != 1:
            return None
        source, destination = next(iter(sources)), next(iter(destinations))
        if self._port(source[0], 'output', target) and self._port(destination[0], 'input', target):
            return member
        return None

    def points(self, target: URIRef) -> tuple[Point, ...]:
        """Enumerate explicit requirement occurrences, including unresolved ports."""
        candidates = defaultdict(list)
        for predicate, side in _PORTS:
            for operation, contract in self.view.subject_objects(predicate):
                if target == contract:
                    valid = bool(whole_contract_paths(self.view, operation, predicate, contract))
                elif target in _members(self.view, contract):
                    binding = unique_element_paths(self.view, operation, predicate).get(target)
                    valid = binding is not None and binding[0] == contract
                else:
                    continue
                candidates[(operation, side)].append(valid)
        points = {Point(op, side, target, 'representation', not all(flags) or len(flags) != 1)
                  for (op, side), flags in candidates.items()}
        # A channel associated with a relevant sender or receiver is a point
        # even if its documentary handoff cannot be resolved.
        channels = set()
        for operation, side in candidates:
            relation = D.usesChannelForOutput if side == 'output' else D.usesChannelForInput
            channels.update(self.view.objects(operation, relation))
        is_contract = (target, RDF.type, D.Contract) in self.view
        for channel in channels:
            resolved = (self._contract_transit(channel, target) is not None if is_contract
                        else (channel, 'transit', target) in self.nodes)
            points.add(Point(channel, 'transit', target, 'transit', not resolved))
        for store in self.view.subjects(D.stores, target):
            points.add(Point(store, 'stored', target, 'stored'))
        if (target, RDF.type, D.Resource) in self.view:
            points.add(Point(target, 'resource', target, 'resource'))
        return tuple(sorted(points))

    def _same_path(self, start: tuple, end: tuple, contract: URIRef | None = None) -> bool:
        """Follow only a unique same-identity path, never arbitrary derivation."""
        path = path_between(self.edges, start, end)
        if not path or any(node[2] != start[2] for node in path):
            return False
        if any(self.incoming[b] != {a} for a, b in zip(path, path[1:])):
            return False
        if contract is not None and any(
                not self._port(op, side, contract) for op, side, _ in path
                if side != 'transit'):
            return False
        return True

    def _representation(self, row: dict, point: Point) -> bool:
        """Resolve one direct or derived evidence at a particular occurrence."""
        parent = self.by_id[row['originEvidence']] if row['kind'] == 'derivedCoverage' else row
        origin = URIRef(parent['occurrence']['operation'])
        target = point.target
        if row['target'] != str(target) or point.mode not in {'representation', 'transit'}:
            return False
        if row['kind'] == 'representationProtection' and not parent['binding']['concretePath']:
            if point.node == (origin, 'output', target):
                return True
            members = _members(self.view, target)
            if len(members) != 1:
                return False
            member = next(iter(members))
            return self._same_path((origin, 'output', member),
                                   (point.operation, point.direction, member), target)
        return self._same_path((origin, 'output', target), point.node)

    def _context(self, row: dict, point: Point) -> bool:
        """Retain local context; never transfer it into representation ports."""
        context = row['context']
        if context['kind'] != point.mode or context['resource'] != str(point.operation):
            return False
        if row['target'] == str(point.target):
            return True
        if point.mode == 'transit':
            member = self._contract_transit(point.operation, point.target)
            return member is not None and row['target'] == str(member)
        return False

    def evaluate_point(self, point: Point, goal: URIRef) -> dict:
        """Apply external any-of/all-of criteria to pertinent evidence IDs."""
        matches = []
        if not point.unresolved:
            for row in self.evidence:
                if row['goal'] != str(goal):
                    continue
                if (self._context(row, point) if row['kind'] == 'contextProtection'
                        else self._representation(row, point)):
                    matches.append(row)
        kinds = {'representationProtection' if row['kind'] == 'derivedCoverage' else row['kind']
                 for row in matches}
        criteria = self.policy['pointCriteria'][point.mode]['anyOf']
        covered = any(set(alternative) <= kinds for alternative in criteria)
        # A failed specialist binding at this output is not negative evidence.
        binding_unresolved = any(
            item['goal'] == str(goal) and item['resolutionStatus'] != 'resolved'
            and (str(point.target) in item['candidateTargets'] or
                 (point.direction == 'output' and
                  item['function'] == str(point.operation)))
            for item in self.payload['idealEffects'])
        # Unresolved aggregate continuity is not a negative result.
        aggregate = (point.target, RDF.type, D.Contract) in self.view
        unsupported = (aggregate and len(_members(self.view, point.target)) != 1
                       and point.direction != 'output')
        # Stored representation continuity across a DATA access is not yet
        # qualified. A sufficient local store contribution can still cover it.
        unresolved = point.unresolved or (not covered and (unsupported or binding_unresolved or point.mode == 'stored'))
        if unresolved:
            status, reason = 'notEvaluated', 'unresolved or unsupported occurrence scope'
        elif covered:
            status, reason = 'covered', 'selected policy criterion satisfied'
        else:
            status, reason = 'notDemonstrated', 'selected policy criterion not demonstrated'
        return dict(mode=point.mode, target=str(point.target), operation=str(point.operation),
                    direction=point.direction, status=status, reason=reason,
                    supportingEvidence=sorted(row['id'] for row in matches))

    def evaluate(self, target: URIRef, goal: URIRef) -> dict:
        """Aggregate explicit points according to captured policy outcomes."""
        return self.evaluate_scope(target, goal, self.points(target))

    def evaluate_scope(self, target: URIRef, goal: URIRef,
                       scope: tuple[Point, ...]) -> dict:
        """Aggregate the selected occurrences using the same point evaluator."""
        points = [self.evaluate_point(point, goal) for point in scope]
        statuses = {point['status'] for point in points}
        if not points:
            key = 'noPoints'
        elif 'notEvaluated' in statuses:
            key = 'unresolved'
        elif statuses == {'covered'}:
            key = 'allCovered'
        elif 'covered' in statuses:
            key = 'partialCoverage'
        else:
            key = 'noCoverage'
        ids = sorted({item for point in points for item in point['supportingEvidence']})
        return dict(target=str(target), requiredGoal=str(goal),
                    status=self.policy['outcomes'][key], policy=self.policy['id'],
                    supportingEvidence=ids, contextualEvidence=[item for item in ids
                        if self.by_id[item]['kind'] == 'contextProtection'],
                    points=points, reason=key)


def evaluate_requirements(view: Graph, payload: dict, policy: dict, *,
                          evaluator: GoalEvaluator | None = None) -> list[dict]:
    """Evaluate every explicit goal without interpreting its IRI or class."""
    if evaluator is None:
        evaluator = GoalEvaluator(view, payload, policy)
    return [evaluator.evaluate(target, goal) for target, goal in
            sorted(set(view.subject_objects(S.requiresGoal)))]
