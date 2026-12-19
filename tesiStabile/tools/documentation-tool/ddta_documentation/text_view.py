"""Read-only text composition over captured document selections (DOC05-F09)."""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from ddta_markdown import MarkdownDocument, SourceSpan

if TYPE_CHECKING:
    from .context_selection import DocumentTree
    from .document_models import DocumentRecord
    from .selection_models import DocumentSelection


@dataclass(frozen=True, slots=True)
class TextSection:
    """One observed heading/introductory region and its original interval."""

    title: str | None
    span: SourceSpan
    text: str
    closing_fence: str | None = None


@dataclass(frozen=True, slots=True)
class TextDocument:
    """Textual projection of a selected record, without interpretation."""

    record: DocumentRecord
    sections: tuple[TextSection, ...]


def _without_technical_fences(
    document: MarkdownDocument, span: SourceSpan,
) -> str:
    """Extract prose and other code, omitting recognized DDTA technical fences."""
    cursor = span.start
    parts: list[str] = []
    for fence in document.fenced_blocks:
        if fence.info != "yaml ddta-document" and fence.language != "turtle":
            continue
        if fence.span.end <= cursor or fence.span.start >= span.end:
            continue
        start = max(cursor, fence.span.start)
        parts.append(document.extract(SourceSpan(cursor, start)))
        # Preserve a block boundary when a technical fence is removed.
        parts.append("\n")
        cursor = min(span.end, fence.span.end)
    parts.append(document.extract(SourceSpan(cursor, span.end)))
    return "".join(parts)


def _sections(record: DocumentRecord) -> tuple[TextSection, ...]:
    """Partition root H1/H2 regions using the shared Markdown observations.

    The first H1 labels the document; additional H1 headings are retained.
    H3–H6, nested headings, lists and nontechnical fences stay in their
    observed region. Text before or between H1/H2 headings is retained.
    """
    document = record.document
    headings = tuple(h for h in document.headings
                     if not h.context and h.level <= 2)
    result: list[TextSection] = []
    start = 0
    title: str | None = None
    first_h1 = True
    for heading in (*headings, None):
        end = heading.span.start if heading is not None else len(document.source)
        span = SourceSpan(start, end)
        body = _without_technical_fences(document, span)
        if title is not None or body.strip():
            closing_fence = next((
                f.delimiter for f in document.fenced_blocks
                if f.top_level and not f.closed
                and f.info != "yaml ddta-document" and f.language != "turtle"
                and span.start <= f.span.start < span.end
            ), None)
            result.append(TextSection(title, span, body, closing_fence))
        if heading is not None:
            start = heading.span.end
            if heading.level == 1 and first_h1:
                title = None
                first_h1 = False
            else:
                title = heading.title
    return tuple(result)


def compose_document_text(
    selection: DocumentSelection, tree: DocumentTree,
) -> tuple[TextDocument, ...]:
    """Project exactly selected texts in logical forest preorder.

    Args:
        selection: Captured native document selection; no implicit expansion.
        tree: Existing logical forest of the same captured navigation.

    Returns:
        Selected records in deterministic parent-before-child order, with
        observed sections in physical source order. Detached nodes retain
        their forest position.

    Raises:
        ValueError: If selection and tree do not share the same snapshot.

    Notes:
        No file I/O, parsing, RDF or validation. Technical fences are omitted
        by their parsed spans, not regular expressions or regenerated text.
    """
    if selection.navigation is not tree.navigation:
        raise ValueError("Text selection and tree must share one navigation snapshot")
    selected = {record.project_path for record in selection.documents}
    stack = [node.record.project_path for node in reversed(tree.roots)]
    result: list[TextDocument] = []
    while stack:
        path = stack.pop()
        node = tree.by_path[path]
        if path in selected:
            result.append(TextDocument(node.record, _sections(node.record)))
        stack.extend(reversed(tree.children.get(path, ())))
    return tuple(result)
