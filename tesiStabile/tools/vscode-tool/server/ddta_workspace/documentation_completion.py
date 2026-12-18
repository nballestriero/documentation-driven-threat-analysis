"""Conservative metadata completion over the shared documentary capture."""
from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import re
from typing import TYPE_CHECKING

from ddta_yaml import load_yaml
from yaml import YAMLError

from .documentation_candidates import reference_candidates
from .documentation_workspace import DocumentationWorkspace
from .positions import position

if TYPE_CHECKING:
    from .workspace import Snapshot
    from ddta_documentation import DocumentIndex, DocumentRecord, DocumentTypeSchema

_KEY = re.compile(r"[A-Za-z_][A-Za-z0-9_-]*|")
_SCALAR = re.compile(r"([A-Za-z_][A-Za-z0-9_-]*):[ \t]+([A-Za-z0-9_.-]*)")
_LIST = re.compile(r"([ \t]*-[ \t]+)([A-Za-z0-9_.-]*)")


@dataclass(frozen=True)
class _Slot:
    """One verified top-level metadata editing slot."""

    mode: str
    field: str | None
    start: int
    end: int
    prefix: str
    mapping: dict


def _slot(record: DocumentRecord, at: int) -> _Slot | None:
    """Locate a simple editing token, then establish its YAML context.

    The Markdown service identifies the fence. The common YAML loader
    interprets a temporary in-memory marker replacing only the token.
    This is not a YAML recovery parser: complex or ambiguous contexts
    produce no completion, rather than guesses about indentation.
    """
    if record.project_document_name or len(record.metadata_blocks) != 1:
        return None
    fence = record.metadata_blocks[0].fence
    text = record.document.source
    span = fence.content_span
    if (not fence.top_level or not span.start <= at <= span.end
            or (fence.closed and at == span.end)
            or text[fence.opening_span.start] in " \t"):
        return None
    line_start = max(span.start, text.rfind("\n", span.start, at) + 1)
    line_end = text.find("\n", at, span.end)
    if line_end < 0:
        line_end = span.end
    if line_end > line_start and text[line_end - 1] == "\r":
        line_end -= 1
    line = text[line_start:line_end]
    marker = "DDTA_COMPLETION_PROBE"
    while marker in text:
        marker += "_"
    scalar = _SCALAR.fullmatch(line)
    entry = _LIST.fullmatch(line)
    field = None
    if scalar:
        mode, field, start = "scalar", scalar[1], scalar.start(2)
        replacement = line[:start] + marker
    elif entry:
        mode, start = "list", entry.start(2)
        replacement = line[:start] + marker
    elif _KEY.fullmatch(line):
        mode, start = "key", 0
        replacement = marker + ": null"
    else:
        return None
    start += line_start
    if not start <= at <= line_end:
        return None
    # Retain exact physical indentation and line endings around the probe.
    masked = text[span.start:line_start] + replacement + text[line_end:span.end]
    try:
        values = load_yaml(masked, key_policy="string", eager=True)
    except (YAMLError, ValueError, RecursionError, OverflowError,
            LookupError, AttributeError, TypeError):
        return None
    if not isinstance(values, dict):
        return None
    if mode == "key":
        if marker not in values:
            return None
        del values[marker]
    elif mode == "scalar":
        if values.get(field) != marker:
            return None
        del values[field]
    else:
        owners = [name for name, value in values.items()
                  if isinstance(value, list) and marker in value]
        if len(owners) != 1:
            return None
        field = owners[0]
        values[field].remove(marker)
    return _Slot(mode, field, start, line_end, text[start:at], values)


def _contract(
    index: DocumentIndex, record: DocumentRecord, slot: _Slot,
) -> DocumentTypeSchema | None:
    """Use only consistent category observations, including the masked mapping."""
    written = slot.mapping.get("id")
    declared = (index.schema.category_for_id(written)
                if isinstance(written, str) else None)
    candidates = [c for c in (declared, record.declared_type,
                              record.filename_type, record.directory_type) if c is not None]
    if not candidates or any(c.category != candidates[0].category for c in candidates):
        return None
    return candidates[0]


def _yaml_scalar(value: str) -> str:
    """Emit safe string scalars, quoting when the plain form is not equivalent."""
    if re.fullmatch(r"[A-Za-z0-9_.-]+", value):
        try:
            if load_yaml(value) == value:
                return value
        except (YAMLError, ValueError):
            pass
    return json.dumps(value, ensure_ascii=False)


class DocumentationCompletion:
    """Adapt current contract choices to LSP edits without mutating sources."""

    def __init__(self, workspace: DocumentationWorkspace) -> None:
        self.workspace = workspace

    def complete(self, snapshot: Snapshot, path: Path, at: int) -> list[dict]:
        """Offer metadata keys, enumerated strings and observed references.

        Free text and identity creation remain explicit author choices.
        Unsupported YAML contexts are left to ordinary editor assistance.
        """
        captured = self.workspace.capture(snapshot)
        if captured is None:
            return []
        index = captured.index
        logical_path = path.relative_to(self.workspace.config.root).as_posix()
        record = index.by_path.get(logical_path)
        if record is None:
            return []
        slot = _slot(record, at)
        if slot is None:
            return []
        contract = _contract(index, record, slot)
        if contract is None:
            return []
        candidates = []
        if slot.mode == "key":
            candidates = [(name, _yaml_scalar(name) + ": ",
                           "Required metadata" if field.required else "Optional metadata", 10)
                          for name, field in contract.metadata.items()
                          if name not in slot.mapping]
        else:
            field = contract.metadata.get(slot.field)
            if field is None:
                return []
            if slot.mode == "scalar" and field.type == "string":
                candidates = [(value, _yaml_scalar(value), "Declared value", 12)
                              for value in field.allowed_values or ()]
            elif ((slot.mode == "scalar" and field.type == "documentReference")
                  or (slot.mode == "list" and field.type == "documentReferenceList")):
                identifier = slot.mapping.get("id")
                # Require a known current identity to claim self exclusion.
                if (not isinstance(identifier, str)
                        or not contract.identity.pattern.fullmatch(identifier)):
                    return []
                seen = slot.mapping.get(slot.field, []) if slot.mode == "list" else []
                candidates = [(ref["identifier"], _yaml_scalar(ref["identifier"]),
                               ref["projectPath"], 18)
                              for ref in reference_candidates(
                                  index, contract, slot.field, identifier)
                              if not field.unique_items or ref["identifier"] not in seen]
        source = record.document.source
        edit_range = {"start": position(source, slot.start),
                      "end": position(source, slot.end)}
        return [{"label": label, "detail": "DDTA document: " + detail,
                 "kind": kind, "textEdit": {"range": edit_range, "newText": insert}}
                for label, insert, detail, kind in candidates
                if label.startswith(slot.prefix)]
