"""SEC-AN: compose existing services for a single documented linear path.

Review adapter, not a normative general reasoning engine. No specialist IRIs
or hard-coded goals. No data instances, copy vocabulary or source rewrites.
"""
from __future__ import annotations

from rdflib import Graph, RDF, URIRef

from verify import D, P, S, project_path, path_between
from specialist import inverse, reference_paths, target_references, validate_knowledge, validate_project


def resolve_target(project: Graph, knowledge: Graph, view: Graph,
                   function: URIRef, effect: URIRef, compare) -> tuple[set, list]:
    """Bind an effect to its concrete output via the original comparator.

    Preserve the target's granularity. A whole contract is matched only
    when every reference and concrete occurrence is matched unambiguously.
    Nested element matches are returned, but the path tracks roots only.
    """
    target = next(knowledge.objects(effect, S.referenceTarget))
    refs = {ref for kind in view.objects(function, D.hasFunctionType)
            if (kind, S.appliesEffect, effect) in knowledge
            for ref in target_references(knowledge, kind, target)}
    if len(refs) != 1:
        return set(), []
    ref = next(iter(refs))
    native = compare(project, knowledge, function, mode='explicit', reference=ref)
    matches = set()
    for item in native['comparisons']:
        if item['direction'] != 'output' or item['status'] != 'compared':
            continue
        actual = URIRef(item['concrete'])
        paths = reference_paths(knowledge, ref)
        if target == ref:
            expected = {tuple(map(str, p)) for p in paths}
            try:
                concrete = {tuple(map(str, p)) for p in reference_paths(project, actual)}
            except ValueError:
                continue
            pairs = {(tuple(m['referencePath']), tuple(m['concretePath']))
                     for m in item['matches']}
            if (expected and concrete and len(pairs) == len(expected) == len(concrete)
                    and {a for a, _ in pairs} == expected
                    and {b for _, b in pairs} == concrete):
                matches.add((str(actual),))
            continue
        selected_paths = {tuple(map(str, p)) for p in paths if p[-1] == target}
        if len(selected_paths) != 1:
            continue
        for match in item['matches']:
            if tuple(match['referencePath']) in selected_paths:
                matches.add(tuple(match['concretePath']))
    if len(matches) != 1:
        return set(), [native]
    return {URIRef(next(iter(matches))[-1])}, [native]


def contracts_at(view: Graph, operation: URIRef, direction: str,
                 element: URIRef) -> set:
    """Find explicit contract occurrences, not equality from shared elements."""
    def port(op: URIRef, side: str) -> set:
        predicates = ((D.hasOutputContract, P.declaresOutputContract)
                      if side == 'output' else
                      (D.hasInputContract, P.declaresInputContract))
        return {contract for predicate in predicates
                for contract in view.objects(op, predicate)
                if (contract, D.hasContractElement, element) in view}

    if direction in ('input', 'output'):
        return port(operation, direction)
    if direction == 'transit':
        senders = set(view.subjects(D.usesChannelForOutput, operation))
        receivers = set(view.subjects(D.usesChannelForInput, operation))
        if len(senders) == len(receivers) == 1:
            return port(next(iter(senders)), 'output') & port(next(iter(receivers)), 'input')
    return set()


def analyze(project: Graph, knowledge: Graph, start: tuple, end: tuple) -> dict:
    """Return security evidence at each occurrence of a unique R2 path.

    Effects are assumed according to ideal functional semantics. Context
    coverage is local. For a changed representation no preservation is
    invented; only an unambiguous declared inverse removal is reported as
    such. Multiple/ambiguous paths are not guessed. Each source effect is
    distinguished by origin function. Resource and element requirements are
    evaluated along the selected path. Aggregate effects have separate
    contract observations; a partial path or unresolved binding never proves
    aggregate coverage. This adapter does not prove aggregate inverse removal.
    """
    from pattern_engine import materialize
    from ddta_ontology.reference_comparison import compare

    issues = validate_knowledge(knowledge)
    if issues:
        return {'issues': issues, 'rows': [], 'comparisons': []}
    view = materialize(project, knowledge)
    issues = validate_project(project, view, knowledge)
    if issues:
        return {'issues': issues, 'rows': [], 'comparisons': []}
    path = path_between(project_path(view), start, end)
    if not path:
        return {'issues': [{'code': 'SEC-AN-PATH', 'detail': 'No unique documented path'}],
                'rows': [], 'comparisons': []}
    rows = []
    comparisons = []
    active = set()
    aggregate = set()
    seen_contracts = set()
    previous = None
    for operation, direction, element in path:
        acquired, removed, unresolved = [], [], []
        contracts = contracts_at(view, operation, direction, element)
        seen_contracts.update(contracts)
        # Only the same explicitly shared single-root contract can be followed
        # in this linear adapter. No reconstruction from a partial path.
        followable = {c for c in contracts
                      if set(view.objects(c, D.hasContractElement)) == {element}}
        retained = {entry for entry in aggregate
                    if len(contracts) == 1 and entry[0] in followable}
        contract_unresolved = [dict(contract=str(c), effect=str(e), origin=str(o),
                                    reason='Aggregate continuity not established')
                               for c, e, o in sorted(aggregate - retained)]
        aggregate = retained
        if previous is not None and element != previous[2]:
            # Stored content/contract boundary uses the unique R2 access binding;
            # an operation transformation is different from this binding.
            access = (previous[1] == 'stored' and direction == 'output' or
                      previous[1] == 'input' and direction == 'stored')
            if not access:
                for effect, origin in sorted(active):
                    matches = [p for p in active if p[0] == effect]
                    compatible = any(inverse(knowledge, a, b)
                                     for a in view.objects(operation, D.hasFunctionType)
                                     for b in view.objects(origin, D.hasFunctionType))
                    if ((operation, S.removesEffect, effect) in view and
                            len(matches) == 1 and compatible and
                            previous[0] == operation and previous[1] == 'input' and
                            direction == 'output' and
                            (element, D.isDerivedFrom, previous[2]) in view):
                        removed.append([str(effect), str(origin)])
                    else:
                        unresolved.append([str(effect), str(origin)])
                active.clear()
        if direction == 'output':
            for effect in sorted(view.objects(operation, S.appliesEffect)):
                targets, evidence = resolve_target(project, knowledge, view,
                                                   operation, effect, compare)
                comparisons.extend(evidence)
                target = next(knowledge.objects(effect, S.referenceTarget))
                if (target, RDF.type, D.Contract) in knowledge:
                    for contract in targets & contracts:
                        aggregate.add((contract, effect, operation))
                    if not targets:
                        unresolved.append([str(effect), str(operation)])
                elif element in targets:
                    active.add((effect, operation))
                    acquired.append(str(effect))
                elif not targets:
                    unresolved.append([str(effect), str(operation)])
        context = (set(view.objects(operation, S.protectsGoal))
                   if direction in ('transit', 'stored') else set())
        representation_goals = {goal for effect, _ in active
                                for goal in knowledge.objects(effect, S.hasGoal)}
        requirements = []
        for target, recognized in ((element, representation_goals | context),
                                   (operation, context if direction in ('transit', 'stored') else set())):
            if target == operation and direction not in ('transit', 'stored'):
                continue
            for goal in sorted(view.objects(target, S.requiresGoal)):
                requirements.append({'target': str(target), 'goal': str(goal),
                                     'recognized': goal in recognized})
        # No promotion of an element effect to the aggregate, or vice versa.
        contract_observations = []
        for contract in sorted(contracts):
            contributions = [(effect, origin) for c, effect, origin in sorted(aggregate)
                             if c == contract]
            goals = {g for effect, _ in contributions
                     for g in knowledge.objects(effect, S.hasGoal)}
            scoped_context = context if contract in followable and len(contracts) == 1 else set()
            requirements_for_contract = []
            complete_scope = (contract in followable and len(contracts) == 1
                              and not unresolved and not contract_unresolved)
            for goal in sorted(project.objects(contract, S.requiresGoal)):
                if goal in goals | scoped_context:
                    status, recognized = 'recognized', True
                elif complete_scope:
                    status, recognized = 'coverage-not-recognized', False
                else:
                    status, recognized = 'unresolved', None
                requirements_for_contract.append(dict(target=str(contract), goal=str(goal),
                                                      status=status, recognized=recognized))
            contract_observations.append(dict(
                contract=str(contract),
                effects=[dict(effect=str(e), origin=str(o),
                              goals=sorted(map(str, knowledge.objects(e, S.hasGoal))))
                         for e, o in contributions],
                context_goals=sorted(map(str, scoped_context)),
                requirements=requirements_for_contract))
        rows.append(dict(operation=str(operation), direction=direction,
                         element=str(element),
                         effects=[{'effect': str(effect), 'origin': str(origin),
                                   'goals': sorted(map(str, knowledge.objects(effect, S.hasGoal)))}
                                  for effect, origin in sorted(active)],
                         context_goals=sorted(map(str, context)),
                         acquired=acquired, removed=removed, unresolved=unresolved,
                         requirements=requirements,
                         contract_observations=contract_observations,
                         contract_unresolved=contract_unresolved))
        previous = (operation, direction, element)
    pending = [dict(target=str(c), goal=str(g), status='unresolved', recognized=None)
               for c, g in sorted(project.subject_objects(S.requiresGoal))
               if (c, RDF.type, D.Contract) in view and c not in seen_contracts]
    return {'issues': [], 'rows': rows, 'comparisons': comparisons,
            'pending_contract_requirements': pending}
