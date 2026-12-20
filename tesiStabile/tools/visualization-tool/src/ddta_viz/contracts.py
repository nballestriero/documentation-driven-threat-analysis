"""Runtime boundary for versioned visualization contracts."""
from __future__ import annotations

from functools import lru_cache
import json
from pathlib import Path
from typing import Any, Literal, TypedDict

from ddta_engine.protocol import decode_json
from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import ValidationError
from referencing import Registry, Resource


class SelectionFilter(TypedDict):
    """Explicit IRI selection; None differs from an empty inclusion."""

    include: list[str] | None
    exclude: list[str]


class ClassFilter(SelectionFilter):
    """Class selection with explicit hierarchy policy."""

    includeSubclasses: bool
    excludeSubclasses: bool


class Focus(TypedDict):
    """Root IRI and optional bound on traversal over selected properties."""

    root: str
    depth: int | None
    properties: list[str] | None


class ResolvedView(TypedDict):
    """Resolved graphical preferences, independent of editor state."""

    schema: Literal["ddta-visualization-view-v2"]
    visibleModules: list[str] | None
    classes: ClassFilter
    properties: SelectionFilter
    individuals: SelectionFilter
    characterizations: SelectionFilter
    focus: Focus | None
    query: str | None
    variants: dict[str, str]
    specializationPolicy: Literal["strict"]
    excludedElementPolicy: Literal["omit"]
    validationPolicy: Literal["report"]
    projectionMode: Literal["association", "functional-flow"]


class TurtleSource(TypedDict):
    """Complete Turtle snapshot and explicitly supplied base IRI."""

    mediaType: Literal["text/turtle"]
    content: str
    revision: str
    baseIri: str | None


class RenderOptions(TypedDict):
    """A requested backend and its validated options."""

    format: str
    options: dict[str, Any]


class VisualizationRequest(TypedDict):
    """Versioned service request; no document hierarchy or paths."""

    schema: Literal["ddta-visualization-request-v2"]
    requestId: str
    source: TurtleSource
    view: ResolvedView
    render: RenderOptions
    highlights: list[dict[str, Any]]


@lru_cache(maxsize=7)
def _validator(kind: str) -> Draft202012Validator:
    """Load only bundled, local schemas with no remote references."""
    if kind not in ("request", "view", "catalog", "model", "result", "render", "preset"):
        raise ValueError(f"Unknown visualization contract: {kind}")
    schema = decode_json(
        Path(__file__).with_name(f"visualization-{kind}.schema.json").read_bytes()
    )
    Draft202012Validator.check_schema(schema)
    registry = Registry()
    for dependency in ("view", "render", "model"):
        if (kind in ("request", "preset") and dependency in ("view", "render")
                or kind == "result" and dependency == "model"):
            resource = decode_json(Path(__file__).with_name(
                f"visualization-{dependency}.schema.json").read_bytes())
            registry = registry.with_resource(resource["$id"], Resource.from_contents(resource))
    return Draft202012Validator(
        schema, format_checker=FormatChecker(), registry=registry,
    )


def validate(kind: Literal["request", "view", "catalog", "model", "result", "render", "preset"], data: object) -> None:
    """Reject invalid JSON envelopes before RDF or graphics processing.

    Args:
        kind: Local schema identifier.
        data: JSON-compatible caller payload.

    Raises:
        ValueError: Wrong version, malformed or unsupported contract.

    Notes:
        Schema validation checks structure only. Availability of
        modules, IRI terms, variants and local CONSTRUCT queries is checked
        by the consuming catalog, renderer and selection service.
        Highlight payloads are reserved until the shared evidence contract
        is connected; nonempty highlights are rejected rather than ignored.
    References:
        VIS-API01, VIS-SEL01/02.
    """
    try:
        json.dumps(data, allow_nan=False)
        _validator(kind).validate(data)
    except (ValidationError, TypeError, ValueError) as exc:
        raise ValueError(f"Invalid visualization {kind}: {exc}") from exc
