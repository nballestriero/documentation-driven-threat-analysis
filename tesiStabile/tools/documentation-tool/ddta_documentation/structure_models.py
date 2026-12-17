"""Immutable structural validation results (DV-S01, DV-S11–12)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from ddta_markdown import SourceSpan

from .document_models import DocumentRecord
from .index_models import DocumentSourceFailure
from .schema_models import SchemaOrigin

StructureStatus = Literal["conform", "nonconform", "not-evaluable"]
StructureScope = Literal["complete", "partial"]


@dataclass(frozen=True, slots=True)
class StructureEvidence:
    """Identify a project source and an available original interval.

    None for the span means path-level evidence, not an invented text
    location. Offsets follow the shared Markdown Service convention.
    """

    project_path: str
    source_id: str | None
    span: SourceSpan | None


@dataclass(frozen=True, slots=True)
class StructureFinding:
    """An observed violation, independent of diagnostic classification."""

    code: str
    rule_id: str
    message: str
    evidence: tuple[StructureEvidence, ...]
    normative_origins: tuple[SchemaOrigin, ...]
    field: str | None = None


@dataclass(frozen=True, slots=True)
class StructureCheckResult:
    """Observations and any unevaluable part of an applicable control.

    Findings and an incomplete reason may coexist. Incompleteness does
    not conceal a demonstrated violation or invent another finding.
    """

    rule_id: str
    findings: tuple[StructureFinding, ...] = ()
    incomplete_reason: str | None = None

    @property
    def status(self) -> StructureStatus:
        """Return the logical state, not a severity level."""
        if self.findings:
            return "nonconform"
        if self.incomplete_reason is not None:
            return "not-evaluable"
        return "conform"

    @property
    def complete(self) -> bool:
        """Return whether this applicable control could be evaluated."""
        return self.incomplete_reason is None


@dataclass(frozen=True, slots=True)
class StructureValidationResult:
    """One bounded validation result.

    The profile identifies the controls available in the increment.
    Completeness is relative to the returned applicable controls only;
    it is not a declaration of full document or project conformance.
    """

    project_path: str
    checks: tuple[StructureCheckResult, ...]
    source_failure: DocumentSourceFailure | None = None
    profile: str = "local-structure"

    @property
    def findings(self) -> tuple[StructureFinding, ...]:
        """Return all observed violations in deterministic check order."""
        return tuple(finding for check in self.checks
                     for finding in check.findings)

    @property
    def complete(self) -> bool:
        """Report evaluation completeness within this result's profile."""
        return self.source_failure is None and all(
            check.complete for check in self.checks
        )

    @property
    def status(self) -> StructureStatus:
        """Combine logical outcomes without discarding incompleteness."""
        if self.findings:
            return "nonconform"
        return "conform" if self.complete else "not-evaluable"


@dataclass(frozen=True, slots=True)
class ProjectStructureResult:
    """Aggregate local results and global checks over a declared scope.

    Coverage is an explicit caller assertion; completeness additionally
    requires acquisition and all applicable controls to be evaluable.
    Source failures are preserved without fabricated text evidence.
    """

    scope: StructureScope
    documents: tuple[StructureValidationResult, ...]
    checks: tuple[StructureCheckResult, ...]
    source_failures: tuple[DocumentSourceFailure, ...]
    profile: str = "project-structure"

    @property
    def findings(self) -> tuple[StructureFinding, ...]:
        """Return local findings then global findings in canonical order."""
        return tuple(
            finding for document in self.documents
            for finding in document.findings
        ) + tuple(
            finding for check in self.checks for finding in check.findings
        )

    @property
    def complete(self) -> bool:
        """Require complete declared coverage, acquisition and evaluation."""
        return (
            self.scope == "complete"
            and not self.source_failures
            and all(document.complete for document in self.documents)
            and all(check.complete for check in self.checks)
        )

    @property
    def status(self) -> StructureStatus:
        """Never lose demonstrated violations because coverage is partial."""
        if self.findings:
            return "nonconform"
        return "conform" if self.complete else "not-evaluable"


def _evidence(
    record: DocumentRecord, span: SourceSpan | None,
) -> StructureEvidence:
    """Use the original revision's coordinates without re-parsing."""
    return StructureEvidence(
        record.project_path, record.document.source_id, span,
    )


def _finding(
    rule: str, code: str, message: str,
    evidence: tuple[StructureEvidence, ...],
    origins: tuple[SchemaOrigin, ...], *, field: str | None = None,
) -> StructureFinding:
    """Construct an unclassified violation with stable semantic identity."""
    return StructureFinding(
        f"DDTA-DOC-{code}", rule, message, evidence, origins, field,
    )


def _document_evidence(record: DocumentRecord) -> StructureEvidence:
    """Anchor a missing declaration to the original document interval."""
    return _evidence(record, SourceSpan(0, len(record.document.source)))
