"""Python types for the common wire envelope; JSON Schema remains authoritative."""
from typing import NotRequired, TypedDict


class FindingRecord(TypedDict):
    """Diagnostic Tool finding and optional explicit fallback resource IRI."""

    diagnostic: dict
    contextResource: NotRequired[str]


class EngineOutput(TypedDict):
    """Specialist hook result before the transport version is attached."""

    findings: list[FindingRecord]
    payload: dict


class EngineResult(EngineOutput):
    """Mandatory versioned envelope, including an opaque specialist payload."""

    protocolVersion: int
