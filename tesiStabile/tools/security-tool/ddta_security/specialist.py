"""SEC-EXT: generic checks for specialist security overlays.

Checks asserted declarations before materialization; no domain-specific IRIs.
The profile deliberately does not prove the truth of specialist knowledge.
"""
from __future__ import annotations

from rdflib import Graph, Namespace, RDF, URIRef
from rdflib.term import Identifier

D = Namespace("https://w3id.org/ddta/core#")
S = Namespace("https://w3id.org/ddta/security#")


def closure(
    graph: Graph, node: Identifier, relation: Identifier,
) -> set[Identifier]:
    """Return the reflexive reachability set for a directed relation.

    Args:
        graph: RDF graph containing the declarations.
        node: Starting resource.
        relation: Directed relation to traverse.

    Returns:
        Reachable resources, including the starting resource.
    """
    found = {node}
    pending = [node]
    while pending:
        for parent in graph.objects(pending.pop(), relation):
            if parent not in found:
                found.add(parent)
                pending.append(parent)
    return found


def output_references(graph: Graph, kind: Identifier) -> set[Identifier]:
    """Return output contracts of the type and its ancestors (SEC-EXT-03).

    Args:
        graph: Asserted knowledge graph.
        kind: FunctionType whose references are requested.

    Returns:
        Distinct output references, including inherited references.
    """
    return {ref for parent in closure(graph, kind, D.specializesFunctionType)
            for ref in graph.objects(parent, D.hasReferenceOutputContract)}


def reference_paths(
    graph: Graph, contract: Identifier,
) -> list[tuple[Identifier, ...]]:
    """Enumerate reference element paths (SEC-EXT-03).

    Args:
        graph: Asserted knowledge graph.
        contract: Reference contract to traverse.

    Returns:
        Element paths, including distinct occurrences of shared elements.

    Raises:
        ValueError: A recursive reference composition is encountered.
    """
    paths = []
    pending = [(root,) for root in graph.objects(contract, D.hasContractElement)]
    while pending:
        path = pending.pop()
        paths.append(path)
        for child in graph.objects(path[-1], D.hasSubContractElement):
            if child in path:
                raise ValueError('cyclic reference contract')
            pending.append(path + (child,))
    return paths


def target_references(
    graph: Graph, kind: Identifier, target: Identifier,
) -> set[Identifier]:
    """Find output references containing the target (SEC-EXT-03).

    Args:
        graph: Asserted knowledge graph.
        kind: Applying FunctionType.
        target: Declared reference contract or element.

    Returns:
        Matching output references; no arbitrary match is selected.

    Raises:
        ValueError: A traversed reference composition is recursive.
    """
    return {ref for ref in output_references(graph, kind)
            if target == ref or any(path[-1] == target
                                    for path in reference_paths(graph, ref))}


def inverse(graph: Graph, left: Identifier, right: Identifier) -> bool:
    """Check declared inverse compatibility (SEC-EXT-05).

    Args:
        graph: Asserted knowledge graph.
        left: First FunctionType.
        right: Second FunctionType.

    Returns:
        Whether a declared inverse relation connects the types or ancestors.

    Notes:
        Type compatibility alone does not establish a concrete inverse call.
    """
    return any((a, D.isInverseFunctionOf, b) in graph or
               (b, D.isInverseFunctionOf, a) in graph
               for a in closure(graph, left, D.specializesFunctionType)
               for b in closure(graph, right, D.specializesFunctionType))


def validate_knowledge(graph: Graph) -> list[dict[str, str]]:
    """Return deterministic diagnostics for the SEC-EXT declaration profile.

    Args:
        graph: Asserted ontologies plus activated specialist overlays, excluding
            project data and inferred statements.

    Returns:
        Diagnostics with rule identifiers, subject and detail. Empty means
        conformity to this profile, not correctness of security claims.
    """
    issues = []

    def issue(code: str, subject: Identifier, detail: str) -> None:
        """Append a declaration violation before deterministic sorting.

        Args:
            code: Specification rule identifier.
            subject: RDF resource involved in the violation.
            detail: Explanation of the violated constraint.
        """
        issues.append(dict(code=code, subject=str(subject), detail=detail))

    effects = set(graph.subjects(RDF.type, S.SecurityEffect))
    goals = set(graph.subjects(RDF.type, S.SecurityGoal))
    for effect in effects:
        if not isinstance(effect, URIRef):
            issue('SEC-EXT-01', effect, 'Effect must have a stable IRI')
        linked_goals = set(graph.objects(effect, S.hasGoal))
        if len(linked_goals) != 1 or not linked_goals <= goals:
            issue('SEC-EXT-02', effect, 'Exactly one declared SecurityGoal required')
        targets = set(graph.objects(effect, S.referenceTarget))
        if len(targets) != 1 or any(not ((t, RDF.type, D.Contract) in graph or
                                        (t, RDF.type, D.ContractElement) in graph)
                                    for t in targets):
            issue('SEC-EXT-03', effect, 'Exactly one declared reference target required')
        if not list(graph.subjects(S.appliesEffect, effect)):
            issue('SEC-EXT-04', effect, 'No applying FunctionType')
    # SEC-EXT-09: optional, single, declared specialist coverage mode.
    modes = set(graph.subjects(RDF.type, S.CoverageSemantics))
    for effect in effects:
        declared = set(graph.objects(effect, S.hasCoverageSemantics))
        if len(declared) > 1 or not declared <= modes:
            issue('SEC-EXT-09', effect, 'At most one declared CoverageSemantics required')
    for mode in modes:
        if not isinstance(mode, URIRef):
            issue('SEC-EXT-09', mode, 'Coverage semantics must have a stable IRI')
    # SEC-EXT-01: reject undeclared relations rather than accepting typos.
    known = {S.requiresGoal, S.hasGoal, S.referenceTarget, S.appliesEffect,
             S.removesEffect, S.protectsGoal, S.hasCoverageSemantics}
    for subject, predicate, _ in graph:
        if str(predicate).startswith(str(S)) and predicate not in known:
            issue('SEC-EXT-01', subject, f'Unknown SECURITY relation: {predicate}')
    for predicate in (S.hasGoal, S.referenceTarget, S.hasCoverageSemantics):
        for subject in set(graph.subjects(predicate, None)) - effects:
            issue('SEC-EXT-01', subject, 'Effect field used outside SecurityEffect')
    for predicate in (S.appliesEffect, S.removesEffect):
        for kind, effect in graph.subject_objects(predicate):
            if (kind, RDF.type, D.FunctionType) not in graph or effect not in effects:
                issue('SEC-EXT-04', kind, f'Invalid FunctionType or effect: {effect}')
                continue
            # SEC-EXT-03/05: validate application and inverse declarations
            # independently; neither establishes a concrete runtime effect.
            if predicate == S.appliesEffect:
                targets = set(graph.objects(effect, S.referenceTarget))
                try:
                    if len(targets) != 1:
                        issue('SEC-EXT-03', kind, f'Target must be unique: {effect}')
                        continue
                    target = next(iter(targets))
                    refs = target_references(graph, kind, target)
                    if len(refs) != 1:
                        issue('SEC-EXT-03', kind, f'Target must resolve to one reference output: {effect}')
                        continue
                    ref = next(iter(refs))
                    paths = reference_paths(graph, ref)
                    if target != ref and sum(path[-1] == target for path in paths) != 1:
                        issue('SEC-EXT-03', kind, f'Ambiguous target occurrence: {effect}')
                except ValueError as exc:
                    issue('SEC-EXT-03', kind, str(exc))
            elif not any(inverse(graph, kind, origin)
                         for origin in graph.subjects(S.appliesEffect, effect)):
                issue('SEC-EXT-05', kind, f'No declared inverse for effect: {effect}')
    for kind, goal in graph.subject_objects(S.protectsGoal):
        if (kind, RDF.type, D.ResourceType) not in graph or goal not in goals:
            issue('SEC-EXT-06', kind, f'Invalid ResourceType or goal: {goal}')
    for goal in goals:
        if not isinstance(goal, URIRef):
            issue('SEC-EXT-02', goal, 'Goal must have a stable IRI')
    return sorted(issues, key=lambda x: (x['code'], x['subject'], x['detail']))


def validate_project(project: Graph, view: Graph, knowledge: Graph) -> list[dict[str, str]]:
    """Enforce the project authoring profile (SEC-EXT-07).

    Args:
        project: Asserted project graph.
        view: Materialized view used to check subject types.
        knowledge: Knowledge graph declaring valid goals.

    Returns:
        Deterministically sorted declaration violations.

    Notes:
        The asserted project is checked separately so inferred specialist
        contributions are not mistaken for forbidden author assertions.
    """
    allowed = (D.System, D.Function, D.ProcessStep, D.Resource,
               D.StoredContent, D.Contract, D.ContractElement)
    issues = []
    for subject, goal in project.subject_objects(S.requiresGoal):
        if ((goal, RDF.type, S.SecurityGoal) not in knowledge or
                not any((subject, RDF.type, kind) in view for kind in allowed)):
            issues.append(dict(code='SEC-EXT-07', subject=str(subject),
                               detail='Invalid requirement target or undeclared goal'))
    for predicate in (S.appliesEffect, S.removesEffect, S.protectsGoal,
                      S.hasGoal, S.referenceTarget, S.hasCoverageSemantics):
        for subject in set(project.subjects(predicate, None)):
            issues.append(dict(code='SEC-EXT-07', subject=str(subject),
                               detail='Specialist declarations belong in knowledge'))
    known = {S.requiresGoal, S.hasGoal, S.referenceTarget, S.appliesEffect,
             S.removesEffect, S.protectsGoal, S.hasCoverageSemantics}
    for subject, predicate, _ in project:
        if str(predicate).startswith(str(S)) and predicate not in known:
            issues.append(dict(code='SEC-EXT-07', subject=str(subject),
                               detail=f'Unknown SECURITY relation: {predicate}'))
    for subject in set(project.subjects(RDF.type, S.CoverageSemantics)):
        issues.append(dict(code='SEC-EXT-07', subject=str(subject),
                           detail='Coverage semantics belong in knowledge'))
    for subject in set(project.subjects(RDF.type, S.SecurityEffect)):
        issues.append(dict(code='SEC-EXT-07', subject=str(subject),
                           detail='Do not instantiate SecurityEffect in the project'))
    return sorted(issues, key=lambda x: (x['code'], x['subject'], x['detail']))
