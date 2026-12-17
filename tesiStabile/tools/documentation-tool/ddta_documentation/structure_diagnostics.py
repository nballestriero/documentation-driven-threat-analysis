"""Adapt immutable structure findings to the common classification service."""
from __future__ import annotations

from typing import Iterable

from ddta_diagnostics import Finding, Policy, classify
from ddta_markdown import SourceSpan

from .structure_models import StructureFinding


def _span_record(span: SourceSpan | None) -> dict[str, int] | None:
    """Serialize a half-open span without fabricating coordinates."""
    return None if span is None else {"start": span.start, "end": span.end}


def classify_structure_findings(
    findings: Iterable[StructureFinding], policy: Policy,
) -> tuple[Finding, ...]:
    """Classify detached diagnostic dictionaries using the selected policy.

    Args:
        findings: Confirmed local or global structural findings.
        policy: Policy explicitly loaded using the common Diagnostic
            Service and Documentation Tool catalog.

    Returns:
        Fresh caller-owned dictionaries with evidence, normative origins
        and classification metadata. Missing classifications use the
        common service's configuration-error contract.

    Notes:
        Does not classify unobserved conditions or change any logical
        validation outcome. No policy is implicitly loaded. The records
        are domain findings, not LSP diagnostics or RDF evidence.

    References:
        DV-S11–12, DG-CLS-01–03.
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
                    "projectPath": item.project_path,
                    "sourceId": item.source_id,
                    "span": _span_record(item.span),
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
