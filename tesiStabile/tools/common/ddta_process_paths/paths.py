"""Enumerate local logical order candidates and documented call sites.

Implements DDTA_PROCESS.md §§7.2–7.4 and 9.1–9.2. The caller supplies RDF;
this service neither parses files nor depends on a specialist engine.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from hashlib import sha256
from itertools import permutations
import json
from typing import Optional

from rdflib import Graph, Literal, Namespace, RDF, URIRef

from .cycles import CycleRegion, Transition, summarize_cycles

D = Namespace('https://w3id.org/ddta/core#')
P = Namespace('https://w3id.org/ddta/process#')

# PROCESS §7.2: these declarations require a compound-control profile.
_GROUP_PROPERTIES = (P.hasParticipantStep, P.joinPolicy, P.requiredCount,
                     P.completionCriterion)


@dataclass(frozen=True)
class Branch:
    """Record one decision occurrence; no assertion of runtime truth."""

    step: str
    target: str
    outcome: str
    condition: Optional[str]


@dataclass(frozen=True)
class Completion:
    """Required eligibility of participants, not observed runtime outcomes."""

    control: str
    participants: tuple[str, ...]
    policy: str
    criterion: str
    minimum: int
    eligible: tuple[str, ...] = ()
    undetermined: tuple[str, ...] = ()


@dataclass(frozen=True)
class Invocation:
    """Documented call site, without an assertion of completion or timing."""

    step: str
    process: str


@dataclass(frozen=True)
class Path:
    """Immutable candidate path or explicitly incomplete prefix."""

    id: str
    steps: tuple[str, ...]
    branches: tuple[Branch, ...]
    status: str
    reason: str
    completions: tuple[Completion, ...] = ()
    invocations: tuple[Invocation, ...] = ()


@dataclass(frozen=True)
class PathAnalysis:
    """Enumeration result; complete refers only to the supported topology."""

    process: str
    paths: tuple[Path, ...]
    issues: tuple[str, ...]
    complete: bool
    cycles: tuple[CycleRegion, ...] = ()


def _completion_group(graph: Graph, node: URIRef, members: set,
                entries: set) -> tuple[Completion | None, str]:
    """Recognize an isolated completion block (PROCESS §7.2).

    Args:
        graph: Captured project triples.
        node: Compound control under analysis.
        members: Direct process members.
        entries: Declared process entries.

    Returns:
        Completion requirement or an explicit unsupported-profile reason.
        Participants with separate control-flow links are not interpreted as
        simple precedence constraints: hasNextStep means direct succession.
    """
    participants = set(graph.objects(node, P.hasParticipantStep))
    policies = set(graph.objects(node, P.joinPolicy))
    criteria = set(graph.objects(node, P.completionCriterion))
    counts = set(graph.objects(node, P.requiredCount))
    if (not participants or len(policies) != 1 or len(criteria) != 1 or
            any(not isinstance(v, Literal) for v in policies | criteria)):
        return None, 'concurrent-control-unsupported'
    policy, criterion = str(next(iter(policies))), str(next(iter(criteria)))
    if criterion not in {'SUCCESS', 'TERMINATED'}:
        return None, 'invalid-completion-criterion'
    if policy == 'N_OF_M':
        if len(counts) != 1:
            return None, 'invalid-completion-count'
        count = next(iter(counts))
        value = count.toPython() if isinstance(count, Literal) else None
        if type(value) is not int or not 1 <= value <= len(participants):
            return None, 'invalid-completion-count'
        minimum = value
    elif policy in {'ALL', 'ANY'}:
        if counts:
            return None, 'invalid-completion-count'
        minimum = 1 if policy == 'ANY' else len(participants)
    else:
        return None, 'invalid-completion-policy'
    if (not participants <= members or node in participants or
            participants & entries):
        return None, 'invalid-participant-membership'
    for member in participants:
        if (not isinstance(member, URIRef) or
                (member, RDF.type, D.ProcessStep) not in graph or
                (member, RDF.type, P.ControlNode) in graph or
                (member, P.controlKind, None) in graph or
                (member, P.invokesProcess, None) in graph or
                any((member, relation, None) in graph for relation in
                    (*_GROUP_PROPERTIES, P.evaluatesCondition)) or
                set(graph.subjects(P.hasParticipantStep, member)) != {node} or
                set(graph.subjects(D.hasStep, member)) !=
                set(graph.subjects(D.hasStep, node))):
            return None, 'complex-participant-unsupported'
        for relation in (D.hasNextStep, P.hasTrueNextStep, P.hasFalseNextStep):
            if (member, relation, None) in graph or (None, relation, member) in graph:
                return None, 'participant-control-links-unsupported'
    return Completion(str(node), tuple(sorted(map(str, participants))),
                      policy, criterion, minimum), ''


def enumerate_paths(graph: Graph, process: URIRef) -> PathAnalysis:
    """Enumerate sequence/XOR and isolated threshold-completion candidates.

    Args:
        graph: Read-only project RDF graph (asserted or materialized).
        process: IRI of the process to inspect.

    Returns:
        Immutable, deterministic paths and limitations. A leaf without an
        explicit END_PROCESS is an incomplete prefix, not a proven exit.

    Raises:
        TypeError: The process identifier is not an IRI.
    """
    if not isinstance(process, URIRef):
        raise TypeError('process must be an IRI')
    # Capture relevant triples once; never change the caller's graph.
    snapshot = Graph()
    for triple in graph:
        snapshot.add(triple)
    members = set(snapshot.objects(process, D.hasStep))
    entries = set(snapshot.objects(process, P.hasInitialStep))
    issues: set[str] = set()
    paths: list[Path] = []
    transitions: set[Transition] = set()
    witnesses: dict[str, str] = {}

    def result() -> PathAnalysis:
        """Freeze a stable result without treating prefixes as complete."""
        return PathAnalysis(str(process), tuple(paths), tuple(sorted(issues)),
                            bool(paths) and not issues and all(
                                p.status == 'candidate' for p in paths),
                            summarize_cycles(transitions, str(next(iter(entries)))
                                             if len(entries) == 1 else '', witnesses))

    def emit(steps: tuple[str, ...], branches: tuple[Branch, ...],
             status: str, reason: str,
             completions: tuple[Completion, ...] = ()) -> None:
        """Record the path identity and any reason for incomplete analysis."""
        identity = [str(process), steps, [
            [b.step, b.target, b.outcome, b.condition] for b in branches],
            status, reason]
        if completions:
            identity.append([[c.control, c.participants, c.policy, c.criterion]
                             for c in completions])
            # Keep full-completion IDs stable; partial profiles include the
            # threshold and the specific eligibility assumptions.
            if any(c.minimum < len(c.participants) for c in completions):
                identity.append([[c.minimum, c.eligible, c.undetermined]
                                 for c in completions])
        calls_list = []
        for step in dict.fromkeys(steps):
            site = URIRef(step)
            targets = set(snapshot.objects(site, P.invokesProcess))
            if (len(targets) == 1 and (site, RDF.type, D.ProcessStep) in snapshot
                    and (site, RDF.type, P.ControlNode) not in snapshot):
                target = next(iter(targets))
                if (isinstance(target, URIRef) and
                        (target, RDF.type, D.Process) in snapshot):
                    calls_list.append(Invocation(step, str(target)))
        calls = tuple(calls_list)
        if calls:
            identity.append([[call.step, call.process] for call in calls])
        key = json.dumps(identity, ensure_ascii=False, separators=(',', ':'))
        paths.append(Path('PATH-' + sha256(key.encode()).hexdigest(),
                          steps, branches, status, reason, completions, calls))
        if reason == 'cycle-unsupported':
            witnesses[paths[-1].id] = steps[-1]
        if status != 'candidate':
            issues.add(reason + ':' + steps[-1])

    if (process, RDF.type, D.Process) not in snapshot:
        issues.add('process-not-typed')
        return result()
    if not entries:
        issues.add('missing-initial-step')
        return result()
    if not entries <= members or any(not isinstance(m, URIRef) for m in members):
        issues.add('invalid-process-membership')
        return result()
    # Multiple declared entries can be independent activations, not XOR.
    if len(entries) != 1:
        issues.add('multiple-independent-entries-unsupported')
        return result()
    # Iterative DFS avoids a Python recursion limit on long sequences.
    stack = [(next(iter(entries)), (), (), ())]
    reached = set()
    while stack:
        node, prefix, branches, completions = stack.pop()
        steps = prefix + (str(node),)
        reached.add(node)
        if str(node) in prefix:
            emit(steps, branches, 'incomplete', 'cycle-unsupported', completions)
            continue
        kinds = set(snapshot.objects(node, P.controlKind))
        control = (node, RDF.type, P.ControlNode) in snapshot
        if (control and len(kinds) != 1) or (kinds and not control):
            emit(steps, branches, 'incomplete', 'invalid-control-kind', completions)
            continue
        kind = str(next(iter(kinds))) if kinds else ''
        if any(not isinstance(k, Literal) for k in kinds):
            emit(steps, branches, 'incomplete', 'invalid-control-kind', completions)
            continue
        if (not control and (node, RDF.type, D.ProcessStep) not in snapshot):
            emit(steps, branches, 'incomplete', 'step-not-typed', completions)
            continue
        targets = set(snapshot.objects(node, P.invokesProcess))
        if targets and control:
            emit(steps, branches, 'incomplete', 'control-invocation-unsupported', completions)
            continue
        if targets and (len(targets) != 1 or any(
                not isinstance(target, URIRef) or
                (target, RDF.type, D.Process) not in snapshot
                for target in targets)):
            emit(steps, branches, 'incomplete', 'invalid-invocation', completions)
            continue
        # PROCESS §9.1: calling does not imply waiting. Keep the local
        # successor; the callee is analyzed separately by composition.py.
        # PROCESS §7.2: neither waiting nor ending a branch establishes
        # process termination or an unconditional continuation.
        if kind in {'WAIT', 'END_BRANCH'}:
            reason = ('wait-continuation-unsupported' if kind == 'WAIT'
                      else 'branch-termination-unsupported')
            emit(steps, branches, 'incomplete', reason, completions)
            continue
        if kind != 'CONCURRENT_SPLIT' and any(
                (node, relation, None) in snapshot
                for relation in _GROUP_PROPERTIES):
            emit(steps, branches, 'incomplete',
                 'completion-context-unsupported', completions)
            continue
        ordinary = set(snapshot.objects(node, D.hasNextStep))
        true = set(snapshot.objects(node, P.hasTrueNextStep))
        false = set(snapshot.objects(node, P.hasFalseNextStep))
        successors = ordinary | true | false
        if not successors <= members:
            emit(steps, branches, 'incomplete', 'successor-outside-process', completions)
            continue
        conditions = set(snapshot.objects(node, P.evaluatesCondition))
        if len(conditions) > 1 or any(not isinstance(c, URIRef) for c in conditions):
            emit(steps, branches, 'incomplete', 'invalid-condition', completions)
            continue
        condition = str(next(iter(conditions))) if conditions else None
        # A criterion outside a supported decision must not be discarded.
        if conditions and kind != 'XOR_SPLIT':
            emit(steps, branches, 'incomplete',
                 'condition-context-unsupported', completions)
            continue
        if kind == 'END_PROCESS' and successors:
            emit(steps, branches, 'incomplete',
                 'end-process-with-successor-unsupported', completions)
            continue
        if kind == 'CONCURRENT_SPLIT':
            group, reason = _completion_group(snapshot, node, members, entries)
            if group is None:
                emit(steps, branches, 'incomplete', reason, completions)
                continue
            if true or false or len(successors) != 1:
                emit(steps, branches, 'incomplete',
                     'invalid-group-continuation', completions)
                continue
            if set(group.participants) & set(steps):
                emit(steps, branches, 'incomplete',
                     'repeated-participant-unsupported', completions)
                continue
            transitions.add(Transition(str(node), str(next(iter(successors)))))
            reached.update(map(URIRef, group.participants))
            # All sizes at or above the minimum are structurally possible.
            # An omitted participant is undetermined, never cancelled.
            for size in range(len(group.participants), group.minimum - 1, -1):
                for order in reversed(list(permutations(group.participants, size))):
                    eligible = tuple(sorted(order))
                    completion = replace(
                        group, eligible=eligible,
                        undetermined=tuple(sorted(set(group.participants) - set(order))))
                    stack.append((next(iter(successors)), steps + order, branches,
                                  completions + (completion,)))
            continue
        if kind == 'END_PROCESS' and not successors:
            emit(steps, branches, 'candidate', 'declared-end-process', completions)
            continue
        if kind not in {'', 'XOR_SPLIT', 'XOR_MERGE'}:
            emit(steps, branches, 'incomplete', 'unsupported-or-invalid-control', completions)
            continue
        if kind != 'XOR_SPLIT' and (true or false or len(successors) > 1):
            emit(steps, branches, 'incomplete', 'ambiguous-successors', completions)
            continue
        if not successors:
            emit(steps, branches, 'incomplete', 'missing-declared-exit', completions)
            continue
        if kind == 'XOR_SPLIT':
            if true or false:
                # Explicit branch edges take precedence over their inferred
                # CORE superproperty. Mixed unqualified edges are ambiguous.
                if len(true) != 1 or len(false) != 1 or ordinary - (true | false):
                    emit(steps, branches, 'incomplete', 'invalid-binary-branches', completions)
                    continue
                choices = [(next(iter(true)), 'TRUE'), (next(iter(false)), 'FALSE')]
            else:
                if len(ordinary) < 2:
                    emit(steps, branches, 'incomplete', 'incomplete-xor', completions)
                    continue
                choices = [(target, 'UNQUALIFIED') for target in sorted(ordinary, key=str)]
            for target, outcome in reversed(choices):
                transitions.add(Transition(str(node), str(target), outcome, condition))
                branch = Branch(str(node), str(target), outcome, condition)
                stack.append((target, steps, branches + (branch,), completions))
        else:
            transitions.add(Transition(str(node), str(next(iter(successors)))))
            stack.append((next(iter(successors)), steps, branches, completions))
    if members - reached:
        issues.add('unreached-declared-steps')
    return result()
