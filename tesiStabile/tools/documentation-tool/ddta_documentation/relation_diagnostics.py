"""Adapt immutable relation findings to the common classification service."""
from __future__ import annotations

from collections.abc import Iterable

from ddta_diagnostics import Finding, Policy, classify
from ddta_markdown import SourceSpan

from .relation_models import RelationFinding


def _span_record(span: SourceSpan) -> dict[str, int]:
    """Serialize original half-open fence coordinates."""
    return {"start": span.start, "end": span.end}


def classify_relation_findings(
    findings: Iterable[RelationFinding], policy: Policy,
) -> tuple[Finding, ...]:
    """Classify confirmed relational findings with an explicit policy.

    Args:
        findings: Confirmed unclassified relational violations.
        policy: Policy loaded through the common Diagnostic Service.

    Returns:
        Fresh transport dictionaries retaining all evidence roles and
        normative origins, with common classification metadata.

    Notes:
        No policy is implicitly loaded. Evaluation completeness is not
        converted into an invented finding. The records are not yet LSP
        diagnostics. Mutation of transport records cannot mutate evidence.

    References:
        DV-R07, DV-R08, DV-R11, DG-CLS-01–03.
    """
    result: list[Finding] = []
    for finding in findings:
        data: Finding = {
            "code": finding.code,
            "ruleId": finding.rule_id,
            "message": finding.message,
            "field": finding.field,
            "evidence": [
                {
                    "role": item.role,
                    "projectPath": item.project_path,
                    "sourceId": item.source_id,
                    "span": _span_record(item.span),
                    "identifier": item.identifier,
                    "field": item.field,
                    "blockIndex": item.block_index,
                    "itemIndex": item.item_index,
                    "targetId": item.target_id,
                    "effective": item.effective,
                }
                for item in finding.evidence
            ],
            "normativeOrigins": [
                {"sourceId": item.source_id, "span": _span_record(item.span)}
                for item in finding.normative_origins
            ],
        }
        result.append(classify(data, policy))
    return tuple(result)
