"""Expose a uniform result without inspecting specialist payloads."""
from ddta_engine.protocol import validate


def project_findings(result: dict) -> list[dict]:
    """Validate the wire envelope and return its common findings.

    Args:
        result: Versioned result of an independent worker.

    Returns:
        Findings, unchanged and in original order.

    Raises:
        ValueError: Incompatible or malformed transport.
    """
    validate("result", result)
    return list(result["findings"])
