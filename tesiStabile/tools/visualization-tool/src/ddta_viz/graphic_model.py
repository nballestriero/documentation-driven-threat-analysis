"""Public graphical snapshot and cross-reference invariants (VIS-IR01/02)."""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
from typing import Any

from jsonschema.exceptions import ValidationError

from .contracts import validate
from .errors import RuleError, UnsupportedShapeError


def _check_topology(data: dict[str, Any]) -> None:
    """Check graph structure beyond the local constraints of JSON Schema."""
    elements = data["elements"]
    assets = data["assets"]
    visited: set[str] = set()
    active: set[str] = set()

    def visit(identifier: str) -> None:
        if identifier in active:
            raise RuleError(f"Graphical containment cycle: {identifier}")
        if identifier in visited:
            raise RuleError(f"Repeated graphical occurrence: {identifier}")
        if identifier not in elements:
            raise RuleError(f"Unresolved graphical element: {identifier}")
        active.add(identifier)
        visited.add(identifier)
        element = elements[identifier]
        if element["children"] and element["kind"] not in ("container", "group"):
            raise RuleError(f"Non-container with children: {identifier}")
        for child in element["children"]:
            visit(child)
        active.remove(identifier)

    for root in data["roots"]:
        visit(root)
    connection_ids: set[str] = set()
    for connection in data["connections"]:
        identifier = connection["id"]
        if identifier in connection_ids or identifier in elements:
            raise RuleError(f"Duplicate graphical identity: {identifier}")
        connection_ids.add(identifier)
        scope = connection["scope"]
        if scope is not None and (
            scope not in visited or elements[scope]["kind"] not in
            ("container", "group")
        ):
            raise RuleError(f"Invalid connection scope: {scope}")
        for decoration in connection["decorations"]:
            if decoration not in elements or elements[decoration]["kind"] not in (
                "label", "symbol"
            ):
                raise RuleError(f"Invalid connection decoration: {decoration}")
            visit(decoration)
    if visited != set(elements):
        raise RuleError("Unattached graphical elements")
    for identifier, element in elements.items():
        kind = element["kind"]
        label = element["label"]
        identity = kind in ("node", "container")
        if identity != (element["individualIri"] is not None):
            raise RuleError(f"Incorrect RDF identity for graphical element: {identifier}")
        if (label["kind"] == "identity") != identity or (
            not identity and element["typeIris"]
        ):
            raise RuleError(f"Incorrect identity label or type: {identifier}")
        if data["iriReferencesResolved"] and identity and (
            not element["typeIris"] or
            any(value["rdfReference"]["predicate"] is None
                for ref in label["references"] for value in ref["values"])
        ):
            raise RuleError(f"Incomplete IRI references: {identifier}")
        if kind in ("container", "group"):
            if element["direction"] is None or element["shape"] is not None:
                raise RuleError(f"Incorrect container layout: {identifier}")
        elif element["direction"] is not None:
            raise RuleError(f"Unexpected direction on leaf: {identifier}")
        if kind == "symbol":
            if element["asset"] is None or element["height"] is None or element["shape"] is not None:
                raise RuleError(f"Incomplete symbol: {identifier}")
        elif element["asset"] is not None or element["height"] is not None:
            raise RuleError(f"Unexpected symbol on element: {identifier}")
        if kind in ("node", "label") and element["shape"] is None:
            raise RuleError(f"Missing leaf shape: {identifier}")
        if (label["asset"] is None) != (label["assetSize"] is None):
            raise RuleError(f"Incomplete label asset: {identifier}")
        for asset in (element["asset"], element["label"].get("asset")):
            if asset is not None and asset not in assets:
                raise RuleError(f"Unresolved asset for {identifier}: {asset}")
    for identifier, asset in assets.items():
        digest = sha256(asset["content"].encode("utf-8")).hexdigest()
        if identifier != digest or asset["sha256"] != digest:
            raise RuleError(f"Asset content mismatch: {identifier}")
    for connection in data["connections"]:
        is_layout = connection["kind"] == "layout"
        if (data["iriReferencesResolved"] and not is_layout
                and connection["rdfReference"] is not None
                and connection["rdfReference"]["predicate"] is None):
            raise RuleError("Incomplete relation IRI reference")
        if is_layout != (connection["rdfReference"] is None):
            raise RuleError("A layout constraint cannot assert a semantic relation")
        if is_layout and (connection["symbol"] or connection["decorations"]
                          or not connection["segments"]
                          or any(segment["directed"] or segment["label"] is not None
                                 or segment["style"] for segment in connection["segments"])):
            raise RuleError("Unexpected visible content of layout constraint")
        for endpoint in [connection["source"], connection["target"]] + [
            end for seg in connection["segments"]
            for end in (seg["source"], seg["target"])
        ]:
            if endpoint not in elements:
                raise RuleError(f"Unresolved connection endpoint: {endpoint}")
        segments = connection["segments"]
        if not segments:
            symbol = connection["symbol"]
            if symbol not in elements or elements[symbol]["kind"] != "symbol":
                raise RuleError("Connection without segments or a resolved symbol")
        elif connection["symbol"] is not None:
            raise RuleError("Segmented connection cannot also use a separate symbol")
        if segments:
            declared = (connection["source"], connection["target"])
            actual = (segments[0]["source"], segments[-1]["target"])
            if actual not in (declared, declared[::-1]):
                raise RuleError("Connection endpoints differ from its visual chain")
            if set(connection["decorations"]) != {
                segment["target"] for segment in segments[:-1]
            }:
                raise RuleError("Connection decorations differ from chain interiors")
        elif connection["decorations"]:
            raise RuleError("Symbol-only connection has detached decorations")
        for first, second in zip(segments, segments[1:]):
            if first["target"] != second["source"]:
                raise RuleError("Discontinuous graphical connection")


@dataclass(frozen=True)
class GraphicModel:
    """Immutable, validated JSON snapshot independent of the renderer.

    Use :meth:`from_dict` at a transport boundary and :meth:`to_dict` to
    publish a fresh JSON-compatible copy. No caller-owned dictionary is
    retained. Element IDs are occurrence IDs, never synthetic RDF IRIs.
    """

    _json: str

    def __post_init__(self) -> None:
        """Reject invalid snapshots, including direct constructor calls."""
        from ddta_engine.protocol import decode_json

        # VIS-IR01/02: translate structural/transport validation failures
        # at the graphical boundary. Callers of the projection/renderer
        # have always handled invalid graphical declarations as RuleError.
        # The shared schema validator keeps its general ValueError contract.
        try:
            data = decode_json(self._json)
            validate("model", data)
        except (TypeError, ValueError) as exc:
            # The common validator keeps the structured ValidationError
            # as its cause. Classify by schema location, not by text or by
            # a duplicate list of allowed shapes (VIS-IR01/02).
            cause = exc.__cause__
            if isinstance(cause, ValidationError):
                path = list(cause.absolute_path)
                if len(path) == 3 and path[0] == "elements" and path[2] == "shape":
                    raise UnsupportedShapeError(cause.instance) from exc
            raise RuleError(str(exc)) from exc
        _check_topology(data)
        object.__setattr__(self, "_json", json.dumps(
            data, sort_keys=True, ensure_ascii=False, allow_nan=False,
            separators=(",", ":"),
        ))

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GraphicModel:
        """Validate and own an independent immutable snapshot."""
        try:
            payload = json.dumps(data, ensure_ascii=False, allow_nan=False)
        except (TypeError, ValueError) as exc:
            raise RuleError(f"Invalid graphical JSON payload: {exc}") from exc
        return cls(payload)

    def to_dict(self) -> dict[str, Any]:
        """Return a fresh mutable copy for transport, never internal state."""
        return json.loads(self._json)

    @property
    def revision(self) -> str:
        """Hash canonical UTF-8 data, excluding any renderer or request ID."""
        return sha256(self._json.encode("utf-8")).hexdigest()
