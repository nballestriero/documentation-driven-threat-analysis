"""Construct unclassified findings and annotate cross-reference coverage."""
from dataclasses import dataclass
from typing import Any

from rdflib.term import Identifier
from ddta_diagnostics import Finding, SemanticEvidence, validate_evidence

from .model import Comparison, CoverageIndex

_MESSAGES = {
    "NO-SEMANTIC-OVERLAP": "Declared content types diverge from this reference: no compatible correspondence is supported.",
    "CONTENT-TYPES-UNDOCUMENTED": "Content types are undocumented. Consult the reference types without assuming assignments.",
    "SHARED-IDENTITY-NOT-PRESERVED": "The same reference element has distinct, uniquely supported concrete identities at its occurrences.",
    "STRUCTURE-DIFFERENCE": "Compatible content is documented at a different structural position.",
    "MISSING": "Required reference element has no supported correspondence at this position.",
    "ADDITIONAL-INPUT": "Input element is additional relative to this reference.",
    "ADDITIONAL-OUTPUT": "Output element is additional relative to this reference.",
    "CARDINALITY": "Concrete cardinality extends the reference interval.",
    "CARDINALITY-UNKNOWN": "At least one cardinality bound is undocumented.",
}


@dataclass
class FindingCollector:
    """Collect findings for one comparison call, without severity assignment."""

    diagnostics: list[Finding]

    def add(
        self, code: str, subject: Identifier | str, *,
        context: Comparison | None = None,
        semantic_evidence: list[SemanticEvidence] | None = None, **evidence: Any,
    ) -> Finding:
        """Append a stable code, evidence and optional comparison context.

        References: RC-API-06, RC-DIAG-01, RC-SEL-07.
        """
        finding: Finding = dict(
            code="DDTA-RC-" + code,
            source="reference-contract-comparison",
            message=_MESSAGES.get(code, code.replace("-", " ").lower()),
            subject=str(subject), evidence=evidence, location=None,
            conditionalOnReference=True, adoptionAsserted=False,
        )
        if context is not None:
            finding.update({
                key: context[key]
                for key in ("direction", "functionType", "reference", "concrete")
            })
        if semantic_evidence is not None:
            finding["semanticEvidence"] = [validate_evidence(item) for item in semantic_evidence]
        self.diagnostics.append(finding)
        return finding


def annotate_coverage(
    diagnostics: list[Finding], comparisons: list[Comparison], coverage: CoverageIndex,
) -> None:
    """Describe additional paths relative to other selected references.

    Adds evidence in place. Does not fuse contracts or suppress findings.
    Reference: RC-COV-01.
    """
    for finding in diagnostics:
        if finding["code"] not in ("DDTA-RC-ADDITIONAL-INPUT", "DDTA-RC-ADDITIONAL-OUTPUT"):
            continue
        path = tuple(finding["evidence"]["path"])
        confirmed = []
        possible = []
        incomplete = []
        for entry in comparisons:
            if entry["direction"] != finding["direction"] or (
                entry["functionType"], entry["reference"]
            ) == (finding["functionType"], finding["reference"]):
                continue
            cov = coverage.get((entry["direction"], entry["functionType"], entry["reference"]))
            descriptor = dict(functionType=entry["functionType"], reference=entry["reference"])
            if cov is None:
                incomplete.append(descriptor)
                continue
            if path in cov.confirmed:
                confirmed.append(descriptor)
            elif any(tuple(map(str, value)) == path for value in cov.used):
                possible.append(descriptor)
        if confirmed:
            status = "covered-elsewhere"
        elif possible:
            status = "possibly-covered-elsewhere"
        elif incomplete:
            status = "undetermined"
        else:
            status = "not-matched-in-selected-references"
        finding["evidence"].update(
            coveredByOtherReferences=confirmed,
            possibleOtherReferences=possible,
            unresolvedOtherReferences=incomplete,
            coverageScope="selected-references",
            coverageStatus=status,
        )
