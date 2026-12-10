"""Interpret optimal mappings as confirmed matches and reference-relative findings."""
from typing import Any

from .cardinality import CardinalityError, bound, check_cardinality
from .evidence import missing, path_anchor, resource
from .findings import FindingCollector
from .matching import MatchingProblem
from .model import D, ComparisonJob, Coverage, CoverageIndex, Mapping, Mode, Occurrence, Path, text_path
from .structure import ContractGraphs, content_types


def identity_conflicts(
    graphs: ContractGraphs, group: list[ComparisonJob],
    problem: MatchingProblem, solutions: list[Mapping],
) -> tuple[dict[Occurrence, Path], dict[Occurrence, list[dict[str, Any]]]]:
    """Identify repeated reference identities with uniquely supported local candidates.

    A low matching score or ambiguous candidate set alone is not evidence of
    an identity conflict. Reference: RC-IDENT-02.
    """
    local: dict[Occurrence, Path] = {}
    for i, ref in problem.items:
        possible = [
            concrete for concrete in problem.candidates[i, ref]
            if graphs.compatible(ref[-1], concrete[-1]) and (
                len(ref) == 1 or all(mapping.get((i, ref[:-1])) == concrete[:-1] for mapping in solutions)
            )
        ]
        if len(possible) == 1:
            local[i, ref] = possible[0]
    conflicts: dict[Occurrence, list[dict[str, Any]]] = {}
    for node in sorted({ref[-1] for _, ref in local}, key=str):
        occurrences = [(i, ref, c) for (i, ref), c in local.items() if ref[-1] == node]
        if len({c[-1] for _, _, c in occurrences}) > 1:
            evidence = [
                dict(direction=group[i].entry["direction"], reference=group[i].entry["reference"],
                     referencePath=text_path(ref), concretePath=text_path(concrete))
                for i, ref, concrete in occurrences
            ]
            for i, ref, _ in occurrences:
                conflicts[i, ref] = evidence
    return local, conflicts


def _unmatched(
    graphs: ContractGraphs, job: ComparisonJob, i: int, ref: Path,
    solutions: list[Mapping], findings: FindingCollector,
) -> None:
    """Classify unmatched reference paths using parent support and minimum bound.

    References: RC-STRUCT-02, RC-CARD-02, RC-MATCH-06.
    """
    if len(ref) > 1 and not all(mapping.get((i, ref[:-1])) is not None for mapping in solutions):
        return
    try:
        minimum = bound(graphs.knowledge, ref[-1], D.minOccurs, role="knowledge")
    except CardinalityError as error:
        findings.add("INVALID-STRUCTURE", ref[-1], context=job.entry, reason=str(error),
                     semantic_evidence=error.semantic_evidence)
        return
    elsewhere = [
        path for path in job.concrete_paths
        if graphs.compatible(ref[-1], path[-1]) and (
            len(path) != len(ref) or (
                len(ref) > 1 and all(mapping.get((i, ref[:-1])) != path[:-1] for mapping in solutions)
            )
        )
    ]
    if elsewhere:
        findings.add(
            "STRUCTURE-DIFFERENCE", ref[-1], context=job.entry,
            semantic_evidence=[path_anchor(job.concrete_node, path) for path in elsewhere],
            referencePath=text_path(ref), concretePaths=[text_path(path) for path in elsewhere],
            requiredAtReferencePosition=minimum != 0,
        )
    elif minimum != 0:
        if minimum is None:
            anchors = [missing("knowledge", ref[-1], D.minOccurs)]
        else:
            # Parent support was established above. Preserve every possible
            # parent, rather than picking an arbitrary optimum.
            parents = ({job.concrete_node} if len(ref) == 1 else
                       {mapping[i, ref[:-1]][-1] for mapping in solutions})
            relation = D.hasContractElement if len(ref) == 1 else D.hasSubContractElement
            anchors = [missing("project", parent, relation,
                               description="No supported correspondence for the required reference element.")
                       for parent in sorted(parents, key=str) if parent is not None]
        findings.add(
            "MISSING" if minimum is not None else "CARDINALITY-UNKNOWN", ref[-1],
            context=job.entry, referencePath=text_path(ref), semantic_evidence=anchors,
        )


def _evaluate_occurrence(
    graphs: ContractGraphs, job: ComparisonJob, i: int, ref: Path,
    solutions: list[Mapping], local: dict[Occurrence, Path],
    conflicts: dict[Occurrence, list[dict[str, Any]]], used: set[Path],
    findings: FindingCollector,
) -> None:
    """Retain confirmed matches, ambiguity and evidence for one occurrence.

    References: RC-MATCH-05, RC-MATCH-06, RC-IDENT-02, RC-CARD-03.
    """
    entry = job.entry
    choices = {mapping.get((i, ref)) for mapping in solutions}
    used.update(c for c in choices if c is not None)
    if (i, ref) in conflicts:
        findings.add(
            "SHARED-IDENTITY-NOT-PRESERVED", ref[-1], context=entry,
            semantic_evidence=[resource("project", node) for node in sorted(
                {value[-1] for key, value in local.items()
                 if key in conflicts and key[1][-1] == ref[-1]}, key=str)],
            occurrences=conflicts[i, ref], referencePath=text_path(ref),
        )
        used.add(local[i, ref])
        return
    if len(choices) > 1:
        findings.add(
            "AMBIGUOUS", ref[-1], context=entry,
            semantic_evidence=[path_anchor(job.concrete_node, path)
                               for path in sorted((p for p in choices if p is not None), key=text_path)],
            candidates=sorted({str(c[-1]) for c in choices if c is not None}),
            candidatePaths=sorted([text_path(c) for c in choices if c is not None]),
            referencePath=text_path(ref), unmatchedPossible=None in choices,
        )
        return
    concrete = next(iter(choices))
    if concrete is None:
        _unmatched(graphs, job, i, ref, solutions, findings)
        return
    if graphs.compatible(ref[-1], concrete[-1]):
        entry["matches"].append(dict(
            referencePath=text_path(ref), concretePath=text_path(concrete),
            evidence="compatibleContentType",
        ))
        try:
            check_cardinality(graphs, ref, concrete, entry, findings)
        except CardinalityError as error:
            findings.add("INVALID-STRUCTURE", concrete[-1], context=entry, reason=str(error),
                         semantic_evidence=error.semantic_evidence)
    elif (
        content_types(graphs.knowledge, ref[-1])
        and not content_types(graphs.project, concrete[-1])
        and all(any(
            graphs.compatible(q[-1], value[-1]) for (j, q), value in mapping.items() if j == i
        ) for mapping in solutions)
    ):
        findings.add(
            "CONTENT-TYPE-SUGGESTION", concrete[-1], context=entry,
            semantic_evidence=[missing("project", concrete[-1], D.hasContentType)],
            reference=str(ref[-1]), types=sorted(map(str, content_types(graphs.knowledge, ref[-1]))),
        )


def evaluate_group(
    graphs: ContractGraphs, group: list[ComparisonJob], problem: MatchingProblem,
    solutions: list[Mapping], mode: Mode, coverage: CoverageIndex,
    findings: FindingCollector,
) -> None:
    """Evaluate one reference owner jointly across its eligible directions.

    Mutates only result records, coverage and findings, not source graphs.
    References: RC-MATCH-05, RC-MATCH-06, RC-STRUCT-02, RC-IDENT-02, RC-COV-01.
    """
    local, conflicts = identity_conflicts(graphs, group, problem, solutions)
    for i, job in enumerate(group):
        entry = job.entry
        entry["status"] = "compared" if mode == "explicit" else "explored"
        used: set[Path] = set()
        for ref in job.reference_paths:
            _evaluate_occurrence(graphs, job, i, ref, solutions, local, conflicts, used, findings)
        coverage[(entry["direction"], entry["functionType"], entry["reference"])] = Coverage(
            used=used, confirmed={tuple(match["concretePath"]) for match in entry["matches"]},
        )
        for concrete in job.concrete_paths:
            if concrete not in used:
                linked = [
                    d["evidence"]["referencePath"] for d in findings.diagnostics
                    if d["code"] == "DDTA-RC-STRUCTURE-DIFFERENCE"
                    and d.get("reference") == entry["reference"]
                    and d.get("functionType") == entry["functionType"]
                    and d.get("direction") == entry["direction"]
                    and text_path(concrete) in d["evidence"]["concretePaths"]
                ]
                findings.add(
                    "ADDITIONAL-" + entry["direction"].upper(), concrete[-1], context=entry,
                    semantic_evidence=[path_anchor(job.concrete_node, concrete)],
                    path=text_path(concrete), relatedStructuralReferencePaths=linked,
                )
