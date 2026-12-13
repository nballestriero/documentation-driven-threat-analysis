"""Validate the versioned transport contract (INT-API-01–04)."""
from functools import lru_cache
import json
from pathlib import Path
from typing import Any, NoReturn

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError


def decode_json(payload: str | bytes) -> Any:
    """Read JSON without ambiguous duplicate object keys or nonfinite numbers.

    Args:
        payload: JSON text or UTF-8 bytes from the local protocol.

    Returns:
        Decoded JSON value.

    Raises:
        ValueError: Invalid or ambiguous JSON.
    """
    def unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        """Build an unambiguous JSON object (INT-API-03).

        Args:
            pairs: Ordered decoded object members, before dictionary construction.
        Returns:
            Dictionary containing each key once.
        Raises:
            ValueError: A key occurs more than once.
        """
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"Duplicate JSON key: {key}")
            result[key] = value
        return result

    def reject_constant(value: str) -> NoReturn:
        """Reject nonfinite JSON constants at the transport boundary.

        Args:
            value: NaN, Infinity or -Infinity supplied by the JSON decoder.
        Raises:
            ValueError: The constant is outside the interoperable JSON contract.
        """
        raise ValueError(f"Nonfinite JSON number: {value}")

    return json.loads(payload, object_pairs_hook=unique_pairs,
                      parse_constant=reject_constant)


@lru_cache(maxsize=3)
def _validator(kind: str) -> Draft202012Validator:
    """Load a bundled, local schema once; never retrieve remote schemas."""
    if kind not in {"request", "result", "manifest"}:
        raise ValueError("Unknown contract kind")
    schema = json.loads((Path(__file__).parent / f"engine-{kind}.schema.json")
                        .read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema)


def validate(kind: str, data: Any) -> None:
    """Check JSON compatibility and the selected transport schema.

    Args:
        kind: request, result or manifest.
        data: JSON-compatible object.

    Raises:
        ValueError: Invalid contract or non-JSON data.
    """
    try:
        json.dumps(data, allow_nan=False)
        _validator(kind).validate(data)
    except (ValidationError, TypeError, ValueError) as exc:
        raise ValueError(f"Invalid engine {kind}: {exc}") from exc


def validate_result(data: dict) -> None:
    """Validate the result and reuse the Diagnostic Tool evidence contract.

    Args:
        data: Result produced by an adapter in the worker.

    Raises:
        ValueError: Malformed result or semantic evidence.
    """
    validate("result", data)
    from ddta_diagnostics.evidence import validate_evidence

    for record in data["findings"]:
        for evidence in record["diagnostic"].get("semanticEvidence", []):
            validate_evidence(evidence)
