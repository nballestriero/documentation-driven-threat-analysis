"""Documented occurrence projection, reused from review/verify.py (SEC-R4/R5).

Supports unique documented linear paths over root and nested elements.
Composition is not itself an information-flow edge.
"""
from __future__ import annotations

from collections import defaultdict
from rdflib import Graph, Namespace, RDF
from rdflib.term import Identifier

from .specialist import reference_paths

D = Namespace('https://w3id.org/ddta/core#')
P = Namespace('https://w3id.org/ddta/process#')
T = Namespace('https://w3id.org/ddta/data#')


def elements(
    graph: Graph, operation: Identifier, predicate: Identifier,
) -> set[Identifier]:
    """Return root contract elements for an operation and direction."""
    return {element for contract in graph.objects(operation, predicate)
            for element in graph.objects(contract, D.hasContractElement)}


def unique_element_paths(
    graph: Graph, operation: Identifier, predicate: Identifier,
) -> dict[Identifier, tuple[Identifier, tuple[Identifier, ...]]]:
    """Resolve element identities that designate one path in a port (SEC-R2/R5).

    Args:
        graph: Documented project graph, including supported inferences.
        operation: Function or process step owning the port.
        predicate: Input or output contract relationship.

    Returns:
        Mapping to the owning contract and complete root-to-element path.
        Repeated identities are omitted, not merged. A cyclic composition
        invalidates the port projection; no partial path is invented.
    """
    candidates = defaultdict(set)
    for contract in graph.objects(operation, predicate):
        try:
            paths = reference_paths(graph, contract)
        except ValueError:
            return {}
        for path in paths:
            candidates[path[-1]].add((contract, path))
    return {element: next(iter(paths)) for element, paths in candidates.items()
            if len(paths) == 1}


def access_issues(graph: Graph) -> list:
    """Check DATA-04/05 and the simple DATA-06 access binding profile."""
    issues = []
    for kind, relation, contract in [(T.ReadStep, T.readsFrom, P.declaresOutputContract),
                                     (T.WriteStep, T.writesTo, P.declaresInputContract)]:
        for step in graph.subjects(RDF.type, kind):
            contents = set(graph.objects(step, relation))
            contracts = set(graph.objects(step, contract))
            roots = elements(graph, step, contract)
            if len(contents) != 1:
                issues.append((str(step), 'access-content-count'))
            if len(contracts) != 1 or len(roots) != 1:
                issues.append((str(step), 'access-contract-unresolved'))
    return sorted(issues)


def project_path(graph: Graph) -> dict:
    """Project explicit local handoffs and transformations as occurrence edges.

    Node keys retain operation, direction and element, not just data identity.
    The review's unique one-content, single-channel, explicit-order profile
    is retained. Nested elements require an unambiguous contract path.
    A single-step realization can expose the step output/input.
    No general branching, temporal execution, or preservation inference.
    """
    edges = defaultdict(set)
    ops = set(graph.subjects(D.hasInputContract)) | set(graph.subjects(D.hasOutputContract))
    steps = set(graph.subjects(P.declaresInputContract)) | set(graph.subjects(P.declaresOutputContract))
    ins = {op: set(unique_element_paths(graph, op, D.hasInputContract)) for op in ops}
    outs = {op: set(unique_element_paths(graph, op, D.hasOutputContract)) for op in ops}
    ins.update({op: set(unique_element_paths(graph, op, P.declaresInputContract)) for op in steps})
    outs.update({op: set(unique_element_paths(graph, op, P.declaresOutputContract)) for op in steps})

    def edge(a: tuple, b: tuple) -> None:
        """Record one documented directed occurrence edge (SEC-R4/R5)."""
        edges[a].add(b)

    for op in ops | steps:
        for source in ins.get(op, set()):
            for result in outs.get(op, set()):
                if source == result or (result, D.isDerivedFrom, source) in graph:
                    edge((op, 'input', source), (op, 'output', result))
    # Local, ordered operations with a common element. Require unique origin.
    candidates = defaultdict(set)
    for relation, group, owner in [(D.mustPrecede, ops, [D.hasPrimaryFunction, D.hasSupportFunction]),
                                   (D.hasNextStep, steps, [D.hasStep])]:
        for a,b in graph.subject_objects(relation):
            if a not in group or b not in group:
                continue
            owners_a = {x for p in owner for x in graph.subjects(p, a)}
            owners_b = {x for p in owner for x in graph.subjects(p, b)}
            if not owners_a & owners_b:
                continue
            for element in outs[a] & ins[b]:
                candidates[(b, 'input', element)].add((a, 'output', element))
    for target, sources in candidates.items():
        if len(sources) == 1:
            edge(next(iter(sources)), target)
    for channel in graph.subjects(RDF.type, D.CommunicationChannel):
        senders = set(graph.subjects(D.usesChannelForOutput, channel))
        receivers = set(graph.subjects(D.usesChannelForInput, channel))
        if len(senders) != 1 or len(receivers) != 1:
            continue
        sender, receiver = next(iter(senders)), next(iter(receivers))
        if (len(set(graph.objects(sender, D.usesChannelForOutput))) != 1 or
                len(set(graph.objects(receiver, D.usesChannelForInput))) != 1):
            continue
        if len(set(graph.objects(channel, D.hasSource))) != 1 or len(set(graph.objects(channel, D.hasDestination))) != 1:
            continue
        for element in outs.get(sender, set()) & ins.get(receiver, set()):
            edge((sender, 'output', element), (channel, 'transit', element))
            edge((channel, 'transit', element), (receiver, 'input', element))
    # Read / write: only resolve a single content and single root of one contract.
    invalid = {step for step, _ in access_issues(graph)}
    for step, relation, direction in [(s,T.readsFrom,'output') for s in graph.subjects(RDF.type,T.ReadStep)] + [(s,T.writesTo,'input') for s in graph.subjects(RDF.type,T.WriteStep)]:
        if str(step) in invalid:
            continue
        content = next(graph.objects(step, relation))
        predicate = (P.declaresOutputContract if direction == 'output'
                     else P.declaresInputContract)
        roots = elements(graph, step, predicate)
        if not roots <= set(unique_element_paths(graph, step, predicate)):
            continue
        element = next(iter(roots))
        for store in graph.subjects(D.stores, content):
            stored = (store, 'stored', content)
            port = (step, direction, element)
            edge(stored, port) if direction == 'output' else edge(port, stored)
    # A single-step process can expose the same documented role in its function.
    for process, function in graph.subject_objects(D.realizesFunction):
        members = set(graph.objects(process,D.hasStep))
        if len(members) != 1:
            continue
        step = next(iter(members))
        for element in outs.get(step,set()) & outs.get(function,set()):
            edge((step,'output',element),(function,'output',element))
        for element in ins.get(step,set()) & ins.get(function,set()):
            edge((function,'input',element),(step,'input',element))
    return edges


def path_between(edges: dict, start: tuple, end: tuple) -> list:
    """Return a unique simple documented path, or no resolved path."""
    paths = []
    todo = [[start]]
    while todo:
        path = todo.pop()
        if path[-1] == end:
            paths.append(path)
            if len(paths) > 1:
                return []
            continue
        todo.extend(path+[node] for node in edges.get(path[-1],()) if node not in path)
    return paths[0] if paths else []



def whole_contract_paths(graph: Graph, operation: Identifier,
                         predicate: Identifier, contract: Identifier) -> tuple[tuple, ...]:
    """Return all paths of one explicitly attached, unambiguous contract.

    Args:
        graph: Materialized project graph.
        operation: Port owner.
        predicate: Port relationship.
        contract: Explicit contract identity, never inferred from its members.

    Returns:
        Complete paths, or an empty tuple if the contract is not resolvable.
    """
    if (operation, predicate, contract) not in graph:
        return ()
    try:
        paths = reference_paths(graph, contract)
    except ValueError:
        return ()
    unique = unique_element_paths(graph, operation, predicate)
    if not paths or any(unique.get(path[-1]) != (contract, path) for path in paths):
        return ()
    return tuple(sorted(paths, key=lambda path: tuple(map(str, path))))


def whole_contract_handoff(graph: Graph, edges: dict, origin: Identifier,
                           operation: Identifier, contract: Identifier) -> bool:
    """Check one common linear occurrence path for every contract member.

    SEC-R5: equal member sets do not establish contract identity. All port
    occurrences must explicitly refer to the same contract. Channel transit
    nodes are checked by the existing occurrence projection, not by attaching
    contracts to channels. Divergent or ambiguous paths are not combined.
    """
    paths = whole_contract_paths(graph, origin, D.hasOutputContract, contract)
    if not paths or not whole_contract_paths(graph, operation, D.hasInputContract, contract):
        return False
    sequences = set()
    for element_path in paths:
        element = element_path[-1]
        path = path_between(edges, (origin, 'output', element),
                            (operation, 'input', element))
        if not path or any(node[2] != element for node in path):
            return False
        for owner, direction, _ in path:
            if direction == 'transit':
                continue
            predicates = ((D.hasInputContract, P.declaresInputContract)
                          if direction == 'input' else
                          (D.hasOutputContract, P.declaresOutputContract))
            if direction not in {'input', 'output'} or not any(
                    whole_contract_paths(graph, owner, predicate, contract)
                    for predicate in predicates):
                return False
        sequences.add(tuple(node[:2] for node in path))
    return len(sequences) == 1


def complete_contract_derivation(graph: Graph, operation: Identifier,
                                 source: Identifier, target: Identifier) -> bool:
    """Check explicit one-to-one element derivation, preserving composition.

    This is a conservative SEC-R5 evidence profile, not contract equivalence
    or a new RDF relation. Each output member must derive from exactly one
    input member, each input member is used once, and parent paths correspond.
    """
    if source == target:
        return False
    inputs = whole_contract_paths(graph, operation, D.hasInputContract, source)
    outputs = whole_contract_paths(graph, operation, D.hasOutputContract, target)
    if not inputs or len(inputs) != len(outputs):
        return False
    source_paths = {path[-1]: path for path in inputs}
    mapped = {}
    for path in outputs:
        origins = set(graph.objects(path[-1], D.isDerivedFrom))
        if len(origins) != 1:
            return False
        element = next(iter(origins))
        if element not in source_paths or element == path[-1]:
            return False
        mapped[path[-1]] = element
    if set(mapped.values()) != set(source_paths):
        return False
    return all(tuple(mapped[element] for element in path) ==
               source_paths[mapped[path[-1]]] for path in outputs)
