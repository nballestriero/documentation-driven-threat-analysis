"""Coordinate ontology candidates and external syntax services (VS-EXT-02/03)."""
from dataclasses import dataclass
import re
from typing import Any

from .editing import CursorContext, Suggestion


@dataclass(frozen=True)
class CompletionResult:
    """Semantic candidates plus provenance; external labels are not identities."""

    suggestions: tuple[Suggestion, ...]
    corroborated: frozenset[str]
    external_count: int
    suppressed_count: int


def external_items(result: Any) -> list[dict]:
    """Normalize LSP CompletionList and CompletionItem[] responses."""
    items = result.get('items', []) if isinstance(result, dict) else result
    return [item for item in items if isinstance(item, dict)] if isinstance(items, list) else []


def coordinate(candidates: list[Suggestion], external: Any) -> CompletionResult:
    """Keep DDTA's contextual set and corroborate external RDF identities.

    Args:
        candidates: Contextual semantic candidates from the existing editor.
        external: Raw external LSP response.

    Returns:
        DDTA candidates, matching IRI provenance and suppression counts.

    Notes:
        `data.iri` is a Turtle server-specific representation, not an LSP
        standard field. An external item without a verified IRI never expands
        the semantic set. DDTA retains its own insertion text and intervals;
        external commands, additional edits and opaque resolve data are not
        forwarded. No property list or prefix is hardcoded in the filter.
    """
    unique: dict[str, Suggestion] = {}
    for candidate in candidates:
        unique.setdefault(candidate.iri, candidate)
    ordered = tuple(unique.values())
    items = external_items(external)
    matches = set()
    accepted = 0
    for item in items:
        data = item.get('data')
        iri = data.get('iri') if isinstance(data, dict) else None
        if isinstance(iri, str) and iri in unique:
            matches.add(iri)
            accepted += 1
    return CompletionResult(ordered, frozenset(matches), len(items), len(items) - accepted)


def syntax_items(text: str, at: int, context: CursorContext | None,
                 external: Any) -> list[tuple[str, int, int]]:
    """Admit a bounded set of external grammar tokens in known positions.

    Returns:
        Plain grammar tokens and safe local replacement offsets.

    Notes:
        Semantic candidates are handled by IRI, never by these keyword rules.
        Do not forward arbitrary external snippets or commands. Unsupported
        grammar contexts intentionally yield no extra suggestions. This first
        integration tests the external parser and only directive keywords and
        `a` completions; it is not a second Turtle grammar.
    """
    allowed: set[str] = set()
    fragment = ''
    start = end = at
    if context is not None and context.kind == 'predicate' and ':' not in context.fragment:
        allowed = {'a'}
        fragment, start, end = context.fragment, context.start, context.end
    elif context is None:
        line_start = text.rfind('\n', 0, at) + 1
        current = text[line_start:at]
        # Only a directive start after a completed statement or at document start.
        match = re.fullmatch(r'[ \t]*(@[A-Za-z]*|[A-Za-z]*)', current)
        before = text[:line_start].rstrip()
        if match and (not before or before.endswith('.')):
            fragment = match.group(1)
            start = at - len(fragment)
            suffix = re.match(r'[A-Za-z]*', text[at:])
            end = at + len(suffix.group()) if suffix else at
            allowed = {'@prefix', '@base', 'PREFIX', 'BASE'}
    result = []
    for item in external_items(external):
        data = item.get('data')
        if isinstance(data, dict) and data.get('iri'):
            continue
        label = item.get('label')
        if isinstance(label, str) and label in allowed and label.startswith(fragment):
            entry = (label, start, end)
            if entry not in result:
                result.append(entry)
    return result
