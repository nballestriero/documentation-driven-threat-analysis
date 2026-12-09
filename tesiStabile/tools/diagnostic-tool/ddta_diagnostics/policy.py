"""Validate external catalogs and policies, then classify findings in place.

No ontology, recognition algorithm or engine-specific default is required.
Specification: docs/DIAGNOSTIC_CLASSIFICATION.md (DG-*).
"""
from pathlib import Path
from typing import Any, Literal, TypedDict, cast

import yaml

Severity = Literal["hint", "information", "warning", "error"]
LEVELS = frozenset(("hint", "information", "warning", "error"))
Finding = dict[str, Any]


class Policy(TypedDict):
    """Validated policy with identifier, revision metadata and code mapping."""

    record: Literal["diagnostic-policy"]
    id: str
    version: int
    severity: dict[str, Severity]


PolicySource = str | Path | dict[str, Any]


class _UniqueLoader(yaml.SafeLoader):
    """Safe YAML loader that rejects duplicate mapping keys (DG-CFG-03)."""


def _mapping(loader: _UniqueLoader, node: yaml.MappingNode) -> dict[Any, Any]:
    """Construct a mapping without silently overwriting a previous entry."""
    result: dict[Any, Any] = {}
    for key, value in node.value:
        name = loader.construct_object(key)
        if name in result:
            raise ValueError(f"Duplicate policy key: {name}")
        result[name] = loader.construct_object(value)
    return result


_UniqueLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping,
)


def _read(source: PolicySource) -> Any:
    """Read a YAML file or use an already supplied dictionary."""
    if isinstance(source, (str, Path)):
        with Path(source).open(encoding="utf-8") as stream:
            return yaml.load(stream, Loader=_UniqueLoader)
    return source


def load_catalog(source: PolicySource) -> frozenset[str]:
    """Load a catalog containing a list of unique diagnostic codes.

    Args:
        source: YAML path or dictionary with a single ``codes`` list.

    Returns:
        Immutable set of registered codes.

    Raises:
        ValueError: Invalid shape, duplicate keys or invalid codes.
        OSError: Catalog file cannot be read.
        yaml.YAMLError: Invalid YAML syntax.

    References:
        DG-CFG-01, DG-CFG-03.
    """
    data = _read(source)
    if not isinstance(data, dict) or set(data) != {"codes"}:
        raise ValueError("Invalid diagnostic catalog structure")
    codes = data["codes"]
    if not isinstance(codes, list) or not all(
        isinstance(code, str) and code.strip() for code in codes
    ):
        raise ValueError("Invalid diagnostic catalog codes")
    if len(set(codes)) != len(codes):
        raise ValueError("Duplicate diagnostic catalog code")
    return frozenset(codes)


def load_policy(source: PolicySource, *, catalog: set[str] | frozenset[str]) -> Policy:
    """Validate a policy against a caller-supplied catalog.

    Args:
        source: YAML path or in-memory policy dictionary.
        catalog: Codes accepted by the calling engine.

    Returns:
        Validated policy (a dictionary supplied in memory is not copied).

    Raises:
        ValueError: Invalid structure, unknown code, duplicate key or severity.
        OSError: File cannot be read.
        yaml.YAMLError: Invalid YAML syntax.

    Notes:
        Missing classifications are allowed at load time and handled when the
        corresponding finding is encountered. No default file is assumed.

    References:
        DG-CFG-02, DG-CFG-03, DG-CLS-02.
    """
    policy = _read(source)
    if (
        not isinstance(policy, dict)
        or set(policy) != {"record", "id", "version", "severity"}
        or policy["record"] != "diagnostic-policy"
        or not isinstance(policy["id"], str)
        or not policy["id"].strip()
        or type(policy["version"]) is not int
        or policy["version"] < 1
        or not isinstance(policy["severity"], dict)
    ):
        raise ValueError("Invalid diagnostic policy structure")
    for code, level in policy["severity"].items():
        if code not in catalog:
            raise ValueError(f"Unknown diagnostic code in policy: {code}")
        if not isinstance(level, str) or level not in LEVELS:
            raise ValueError(f"Invalid severity for {code}: {level}")
    return cast(Policy, policy)


def classify(finding: Finding, policy: Policy) -> Finding:
    """Assign severity to a recognized finding using a validated policy.

    Args:
        finding: Dictionary with a stable ``code`` and caller-owned evidence.
        policy: Policy returned by :func:`load_policy`.

    Returns:
        The same dictionary, with classification metadata added or updated.

    Notes:
        Mutates classification fields only; the engine's evidence is retained.
        Absence of the code in the mapping is an error of configuration, not
        a new semantic finding. The caller decides operational consequences.

    References:
        DG-CLS-01, DG-CLS-02, DG-CLS-03.
    """
    code = finding["code"]
    finding["policy"] = policy["id"]
    if code in policy["severity"]:
        finding.update(
            severity=policy["severity"][code], classificationStatus="classified",
        )
        # Classification may be reapplied to the same finding after a repair.
        finding.pop("configurationError", None)
    else:
        finding.update(
            severity="error",
            classificationStatus="missing",
            configurationError={
                "code": "DDTA-DIAG-MISSING-CLASSIFICATION",
                "message": f"Add a severity classification for {code} to {policy['id']}.",
            },
        )
    return finding
