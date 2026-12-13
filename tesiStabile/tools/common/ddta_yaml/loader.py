"""Load YAML safely with explicit mapping-key constraints (YAML-01–06)."""
from __future__ import annotations

from typing import Any, IO, Literal

import yaml
from yaml.nodes import MappingNode

KeyPolicy = Literal["hashable", "string"]
KeyErrorReason = Literal["duplicate", "non-string", "unhashable"]


class YAMLKeyError(ValueError):
    """Report a mapping-key violation without embedding domain diagnostics."""

    def __init__(
        self, reason: KeyErrorReason, key: object, line: int, column: int,
    ) -> None:
        """Capture the offending key and one-based source coordinates.

        Args:
            reason: Violated key constraint.
            key: Constructed Python key.
            line: Source line of the offending key.
            column: Source column of the offending key.
        """
        self.reason = reason
        self.key = key
        self.line = line
        self.column = column
        super().__init__(
            f"{reason.capitalize()} YAML key: {key!r} (line {line}, column {column})"
        )


class _StrictLoader(yaml.SafeLoader):
    """Keep construction options local to one SafeLoader instance."""

    def __init__(
        self, source: str | bytes | IO[str] | IO[bytes],
        key_policy: KeyPolicy, eager: bool,
    ) -> None:
        """Initialize an isolated loader using caller-selected constraints.

        Args:
            source: YAML text, bytes or an open readable stream.
            key_policy: Permitted mapping-key type.
            eager: Construct nested values immediately if true.
        """
        super().__init__(source)
        self.key_policy = key_policy
        self.eager = eager


def _mapping(loader: _StrictLoader, node: MappingNode) -> dict[Any, Any]:
    """Construct an unambiguous mapping without silently merging keys.

    Args:
        loader: Isolated safe loader with explicit options.
        node: Mapping node produced by the YAML parser.

    Returns:
        Mapping containing all declared entries in source order.

    Raises:
        YAMLKeyError: Non-string, unhashable or duplicate key.
        yaml.YAMLError: Unsupported tag or invalid construction.

    References:
        YAML-02, YAML-03, YAML-04, YAML-05.
    """
    result: dict[Any, Any] = {}
    # Do not flatten YAML merge keys: the normative profiles require explicit
    # entries, so inherited values must not silently override declarations.
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=loader.eager)
        line = key_node.start_mark.line + 1
        column = key_node.start_mark.column + 1
        if loader.key_policy == "string" and not isinstance(key, str):
            raise YAMLKeyError("non-string", key, line, column)
        try:
            repeated = key in result
        except TypeError as exc:
            raise YAMLKeyError("unhashable", key, line, column) from exc
        if repeated:
            raise YAMLKeyError("duplicate", key, line, column)
        result[key] = loader.construct_object(value_node, deep=loader.eager)
    return result


# SafeLoader itself is not modified; this constructor belongs to DDTA only.
_StrictLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mapping,
)


def load_yaml(
    source: str | bytes | IO[str] | IO[bytes], *,
    key_policy: KeyPolicy = "hashable", eager: bool = False,
) -> Any:
    """Parse one YAML document using safe construction and unique keys.

    Args:
        source: YAML text, bytes or an already open readable stream. Strings
            represent content, never filenames.
        key_policy: ``hashable`` accepts hashable Python keys; ``string``
            restricts keys to strings, including in nested mappings.
        eager: Use immediate nested construction instead of deferred
            construction. Both modes use the same key checks.

    Returns:
        The native Python value, or None for an empty document. The caller
        owns the returned value and is responsible for schema validation.

    Raises:
        ValueError: Invalid option or mapping-key constraint violation.
        yaml.YAMLError: Malformed YAML or unsupported construction.

    Notes:
        The stream remains caller-owned. No files are opened and no ontology
        or diagnostic policy is consulted. Safe construction is not a bound
        on resource consumption; callers must select appropriate inputs.

    References:
        YAML-01–06; DDTA_SOFTWARE_DEVELOPMENT.md §§1, 3, 4.
    """
    if key_policy not in ("hashable", "string"):
        raise ValueError(f"Unknown YAML key policy: {key_policy!r}")
    if type(eager) is not bool:
        raise ValueError("eager must be a bool")
    loader = _StrictLoader(source, key_policy, eager)
    try:
        return loader.get_single_data()
    finally:
        loader.dispose()
