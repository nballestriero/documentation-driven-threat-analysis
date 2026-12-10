"""Select references and determine whether each comparison is eligible."""
from rdflib.term import Identifier

from ddta_diagnostics import GraphRole

from .evidence import assertions, missing, resource, triple
from .findings import FindingCollector
from .model import D, Comparison, ComparisonJob, Direction, text_path
from .structure import (ContractGraphs, ContractStructureError, ancestors, objects,
                        content_types, contract_paths)


def _less_specific(
    graphs: ContractGraphs, owner: Identifier, owners: dict[Identifier, list[Identifier]],
) -> bool:
    """Determine strict specialization; mutually reachable types are retained."""
    return any(
        owner != other
        and owner in ancestors(graphs.knowledge, other, D.specializesFunctionType)
        and other not in ancestors(graphs.knowledge, owner, D.specializesFunctionType)
        for other in owners
    )


def _eligible_job(
    graphs: ContractGraphs, entry: Comparison, reference: Identifier,
    concrete: Identifier | None, limit: int, function: Identifier,
    findings: FindingCollector,
) -> ComparisonJob | None:
    """Return structural paths or record a non-comparable status.

    References: RC-ELIG-01 through RC-ELIG-03, RC-LIMIT-01.
    """
    if concrete is None:
        findings.add(
            "REFERENCE-AVAILABLE", function, context=entry,
            semantic_evidence=[missing("project", function,
                                       D.hasInputContract if entry["direction"] == "input" else D.hasOutputContract),
                               resource("knowledge", reference, role="context")],
            direction=entry["direction"], reference=str(reference),
        )
        return None
    graph_role: GraphRole = "knowledge"
    root = reference
    try:
        reference_paths = contract_paths(graphs.knowledge, reference, limit)
        graph_role, root = "project", concrete
        concrete_paths = contract_paths(graphs.project, concrete, limit)
    except (ValueError, RecursionError) as error:
        anchors = [resource(graph_role, root)]
        if isinstance(error, ContractStructureError) and error.edge is not None:
            anchors = [triple(graph_role, *error.edge)]
        findings.add("INVALID-STRUCTURE", concrete, context=entry, reason=str(error),
                     semantic_evidence=anchors)
        entry["status"] = "unresolved"
        return None
    if not any(content_types(graphs.project, path[-1]) for path in concrete_paths):
        entry["status"] = "not-adopted"
        findings.add(
            "CONTENT-TYPES-UNDOCUMENTED", concrete, context=entry,
            semantic_evidence=[resource("project", concrete)] + [
                missing("project", element, D.hasContentType)
                for element in sorted({path[-1] for path in concrete_paths}, key=str)
            ],
            referenceElements=[
                dict(path=text_path(path), types=sorted(map(str, content_types(graphs.knowledge, path[-1]))))
                for path in reference_paths
            ],
        )
        return None
    if not any(
        graphs.compatible(r[-1], c[-1]) for r in reference_paths for c in concrete_paths
    ):
        entry["status"] = "no-evidence"
        findings.add(
            "NO-SEMANTIC-OVERLAP", concrete, context=entry,
            semantic_evidence=[anchor
                for element in sorted({path[-1] for path in concrete_paths}, key=str)
                for anchor in assertions(graphs.project, "project", element, D.hasContentType)
            ],
            referenceTypes=sorted({str(t) for r in reference_paths for t in content_types(graphs.knowledge, r[-1])}),
            concreteTypes=sorted({str(t) for c in concrete_paths for t in content_types(graphs.project, c[-1])}),
        )
        return None
    return ComparisonJob(entry, reference_paths, concrete_paths, reference, concrete)


def select_jobs(
    graphs: ContractGraphs, function: Identifier, reference: Identifier | str | None,
    limit: int, comparisons: list[Comparison], findings: FindingCollector,
) -> list[ComparisonJob]:
    """Identify the most-specific available reference separately by direction.

    Args:
        graphs: Separate project and knowledge graphs.
        function: Function being analyzed.
        reference: Optional explicit reference IRI.
        limit: Maximum path count for one contract.
        comparisons: Output list to receive all selected references.
        findings: Collector for selection and eligibility findings.

    Returns:
        Eligible jobs; incomparable owners are kept separate.

    References:
        RC-SEL-01 through RC-SEL-08, RC-ELIG-01 through RC-ELIG-03.
    """
    declared = objects(graphs.project, function, D.hasFunctionType)
    all_types = set().union(*(
        ancestors(graphs.knowledge, node, D.specializesFunctionType) for node in declared
    ))
    jobs: list[ComparisonJob] = []
    directions: tuple[tuple[Direction, Identifier, Identifier], ...] = (
        ("input", D.hasReferenceInputContract, D.hasInputContract),
        ("output", D.hasReferenceOutputContract, D.hasOutputContract),
    )
    for direction, ref_property, concrete_property in directions:
        owners = {
            node: objects(graphs.knowledge, node, ref_property)
            for node in all_types if objects(graphs.knowledge, node, ref_property)
        }
        actual = objects(graphs.project, function, concrete_property)
        if len(actual) > 1:
            findings.add("INVALID-STRUCTURE", function, reason="multiple concrete contracts", direction=direction,
                         semantic_evidence=assertions(graphs.project, "project", function, concrete_property))
            continue
        for owner in sorted(owners, key=str):
            if reference is None and _less_specific(graphs, owner, owners):
                continue
            if len(owners[owner]) != 1:
                findings.add("INVALID-STRUCTURE", owner, reason="multiple reference contracts",
                             semantic_evidence=assertions(graphs.knowledge, "knowledge", owner, ref_property))
                continue
            ref = owners[owner][0]
            if reference is not None and str(ref) != str(reference):
                continue
            entry: Comparison = dict(
                direction=direction, functionType=str(owner), reference=str(ref),
                concrete=str(actual[0]) if actual else None, matches=[], status="available",
            )
            comparisons.append(entry)
            job = _eligible_job(
                graphs, entry, ref, actual[0] if actual else None, limit, function, findings,
            )
            if job is not None:
                jobs.append(job)
    if reference is not None and not comparisons:
        findings.add("REFERENCE-NOT-AVAILABLE", function, reference=str(reference),
                     semantic_evidence=[resource("project", function)])
    return jobs
