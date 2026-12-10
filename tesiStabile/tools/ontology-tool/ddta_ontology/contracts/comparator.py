"""Orchestrate one read-only contract comparison with a stable public signature."""
from rdflib import Graph, URIRef
from ddta_diagnostics import PolicySource, classify

from ..diagnostic_policy import load_policy
from .evidence import resource
from .evaluation import evaluate_group
from .findings import FindingCollector, annotate_coverage
from .matching import build_problem, optimal_mappings
from .model import ComparisonResult, CoverageIndex, Mode
from .selection import select_jobs
from .structure import ContractGraphs


def compare(
    project: Graph, knowledge: Graph, function: URIRef, *,
    mode: Mode = "explore", reference: URIRef | str | None = None,
    limit: int = 10000, policy: PolicySource | None = None,
) -> ComparisonResult:
    """Compare one documented function with selected reference contracts.

    Args:
        project: RDF graph containing project declarations.
        knowledge: RDF graph containing CORE and selected reference knowledge.
        function: Full RDF identifier of the function to analyze.
        mode: Interactive exploration or explicit comparison.
        reference: Optional full IRI of an available reference.
        limit: Positive maximum path count and search states per reference owner.
        policy: YAML path or policy dictionary; None uses the bundled default.

    Returns:
        JSON-compatible comparisons, diagnostics and applied policy metadata.

    Raises:
        ValueError: Invalid options or diagnostic configuration.
        OSError: A requested policy or catalog file cannot be read.

    Notes:
        Graphs are not modified; reference selection does not assert adoption.
        This API does not parse source files, establish security properties or
        manage editor state. Search exhaustion is returned as a finding.

    References:
        RC-API-01 through RC-API-07, RC-LIMIT-02, RC-DIAG-01.
    """
    if mode not in ("explore", "explicit") or limit < 1:
        raise ValueError("invalid comparison options")
    selected_policy = load_policy(policy)
    result: ComparisonResult = dict(
        function=str(function), mode=mode, comparisons=[], diagnostics=[],
        diagnosticPolicy=dict(id=selected_policy["id"], version=selected_policy["version"]),
    )
    graphs = ContractGraphs(project, knowledge)
    findings = FindingCollector(result["diagnostics"])
    jobs = select_jobs(graphs, function, reference, limit, result["comparisons"], findings)
    coverage: CoverageIndex = {}
    for family in sorted({job.entry["functionType"] for job in jobs}):
        group = [job for job in jobs if job.entry["functionType"] == family]
        problem = build_problem(graphs, group)
        try:
            solutions = optimal_mappings(graphs, problem, limit)
        except (OverflowError, RecursionError):
            # RC-LIMIT-02: never present a partial search optimum as confirmed.
            for job in group:
                job.entry["status"] = "unresolved"
                findings.add("MATCH-LIMIT", job.entry["reference"], context=job.entry,
                             semantic_evidence=[resource("project", function)])
            continue
        evaluate_group(graphs, group, problem, solutions, mode, coverage, findings)
    annotate_coverage(result["diagnostics"], result["comparisons"], coverage)
    for finding in result["diagnostics"]:
        classify(finding, selected_policy)
    return result
