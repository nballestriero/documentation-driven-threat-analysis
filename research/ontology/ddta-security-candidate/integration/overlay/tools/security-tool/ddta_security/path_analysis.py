"""SE-03.4: isolated SECURITY analyses of structural PROCESS candidates.

CORE §§15.2 and PROCESS §9.2 distinguish functions from steps. A function
contract is not proof of an effect at a particular step. This adapter does
not assign functional effects to steps or assume invocation timing.
"""
from __future__ import annotations

from dataclasses import asdict

from rdflib import Graph, RDF, URIRef

from ddta_process_paths import Path, enumerate_paths

from .functional_paths import analyze_functional_path
from .interpreter import canonical, interpret
from .occurrences import D, P, T, access_issues, project_path
from .resolvers import Resolvers
from .semantics import SemanticsSnapshot
from .specialist import validate_knowledge, validate_project


def _scoped_view(view: Graph, process: URIRef, path: Path) -> Graph:
    """Project a candidate without inventing functional or information edges.

    Args:
        view: Materialized and validated complete project.
        process: Selected process identity.
        path: Complete candidate returned by the common path service.

    Returns:
        A private graph containing selected steps, selected control edges,
        their referenced descriptions and explicitly accessed store contexts.
        No other process, function, or step is imported as an occurrence.
    """
    steps = {URIRef(step) for step in path.steps}
    edges = set(zip(map(URIRef, path.steps), map(URIRef, path.steps[1:])))
    # The group continuation is declared on the control, not on its last
    # participant. Preserve it without turning the chosen order into RDF.
    for completion in path.completions:
        start = path.steps.index(completion.control)
        end = start + len(completion.eligible) + 1
        if end < len(path.steps):
            edges.add((URIRef(completion.control), URIRef(path.steps[end])))
    partial_controls = {URIRef(c.control) for c in path.completions
                        if c.undetermined}
    qualified = {(URIRef(b.step), P.hasTrueNextStep if b.outcome == 'TRUE'
                  else P.hasFalseNextStep, URIRef(b.target))
                 for b in path.branches if b.outcome in {'TRUE', 'FALSE'}}
    operations = {node for kind in (D.Function, D.Process, D.ProcessStep)
                  for node in view.subjects(RDF.type, kind)}
    # Membership is an additional guard for malformed/untyped external steps.
    operations.update(view.objects(None, D.hasStep))
    operations.update(view.subjects(D.hasStep, None))
    functions = set(view.subjects(RDF.type, D.Function))
    blocked = (operations - steps - {process}) | functions
    contents = {content for step in steps for kind, relation in
                ((T.ReadStep, T.readsFrom), (T.WriteStep, T.writesTo))
                if (step, RDF.type, kind) in view
                for content in view.objects(step, relation)}
    stores = {store for content in contents for store in view.subjects(D.stores, content)
              if (store, RDF.type, D.Store) in view}
    resources = set(view.subjects(RDF.type, D.Resource))
    blocked.update(resources - stores)
    selected = Graph()
    visited = set()
    pending = list(steps | {process} | stores | contents)
    while pending:
        subject = pending.pop()
        if subject in visited or subject in blocked:
            continue
        visited.add(subject)
        for predicate, value in view.predicate_objects(subject):
            # A local evidence projection is not a rewritten group definition.
            # Keep the original threshold/membership in Path.completions only
            # when participants are omitted from this projection.
            if subject in partial_controls and predicate in (
                    P.hasParticipantStep, P.joinPolicy, P.requiredCount,
                    P.completionCriterion):
                continue
            if predicate == P.invokesProcess:
                continue  # Call sites are metadata, not imported occurrences.
            if value in blocked:
                continue
            if predicate == D.hasStep and value not in steps:
                continue
            if predicate == D.hasNextStep and (subject, value) not in edges:
                continue
            if predicate in (P.hasTrueNextStep, P.hasFalseNextStep):
                if (subject, predicate, value) not in qualified:
                    continue
            if predicate == D.stores and value not in contents:
                continue
            selected.add((subject, predicate, value))
            if (value, None, None) in view:
                pending.append(value)
    return selected


def analyze_paths(project: Graph, knowledge: Graph, snapshot: SemanticsSnapshot,
                  process: URIRef, *, materialize=None, compare=None,
                  policy_id: str | None = None) -> dict:
    """Analyze each complete sequence/XOR candidate independently.

    Args:
        project: Asserted project RDF; never edited.
        knowledge: Captured ontology and specialist reference RDF.
        snapshot: Validated semantic catalog.
        process: Explicit process IRI.
        materialize: Optional existing materialization service.
        compare: Optional existing Contracts comparison service.
        policy_id: Optional evaluation policy selection (metadata only).

    Returns:
        JSON-compatible path envelope. Model-wide descriptive evidence is
        separate from path-local payloads. Incomplete paths have no payload.
        Evidence IDs are local to a payload; no cross-path union is performed.

    Raises:
        ValueError: Invalid specialist/project declarations.
        TypeError: Process identifier is not an IRI.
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
    topology = enumerate_paths(view, process)
    # Keep the existing model analysis independent of candidate executions.
    model = interpret(snapshot, view, knowledge,
                      Resolvers(project, knowledge, view, compare).registry(), policy_id)
    records = []
    for path in topology.paths:
        record = asdict(path)
        record['feasibility'] = 'unknown'
        record['analysis'] = None
        if any(c.undetermined for c in path.completions):
            record['analysisScope'] = 'eligible-participants-and-continuation-only'
            record['residualParticipantState'] = 'unknown'
        if path.invocations:
            record['invokedProcessEffects'] = 'unknown'
            record['functionalUse'] = analyze_functional_path(
                project, view, knowledge, snapshot, path, model.payload,
                compare, policy_id)
        else:
            record.pop('invocations')
        if path.status == 'candidate':
            scoped = _scoped_view(view, process, path)
            # Never materialize the sliced graph again: a discarded branch
            # must not reappear through inference. Contracts are not rewritten.
            result = interpret(snapshot, scoped, knowledge,
                               Resolvers(scoped, knowledge, scoped, compare).registry(),
                               policy_id)
            handoffs = project_path(scoped)
            record['analysis'] = {
                'payload': result.payload, 'issues': result.issues,
                'occurrenceEdges': sorted([
                    [list(map(str, source)), list(map(str, target))]
                    for source, targets in handoffs.items() for target in targets]),
                'accessIssues': access_issues(scoped),
            }
        records.append(record)
    return {'schemaVersion': '1.0', 'process': topology.process,
            'topologyComplete': topology.complete, 'topologyIssues': topology.issues,
            'scope': 'local-step-and-access-context',
            'limitations': ['conditions-not-evaluated',
                            'no-step-to-function-effect-attribution',
                            'no-goal-evaluation',
                            'occurrence-edges-are-documentary',
                            'partial-completion-residual-effects-unknown'] +
                           (['invoked-process-effects-not-attributed']
                            if any(p.invocations for p in topology.paths) else []),
            'modelAnalysis': {'payload': model.payload, 'issues': model.issues},
            **({'cycles': [asdict(c) for c in topology.cycles]}
               if topology.cycles else {}),
            'paths': records}
