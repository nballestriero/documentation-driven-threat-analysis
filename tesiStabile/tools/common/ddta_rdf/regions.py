"""Observe semantic Turtle fence shape and extract original source regions."""
from dataclasses import dataclass
from pathlib import Path

from ddta_markdown import FencedBlock, MarkdownDocument, parse_text


@dataclass(frozen=True)
class TurtleRegion:
    """One contiguous Turtle source, mapped by Python character offsets.

    Notes:
        The supported Markdown fences start at column zero and are not nested.
        Text is retained verbatim, including CRLF and non-BMP characters.
        Each region has its own Turtle prefix and blank node scope.
    """

    text: str
    start: int
    end: int
    closed: bool = True

    def original(self, relative: int) -> int:
        """Map a region offset to its original source, rejecting invalid edits."""
        if not 0 <= relative <= len(self.text):
            raise ValueError('Offset outside Turtle region')
        return self.start + relative

    def contains(self, offset: int) -> bool:
        """Recognize content, never the closing Markdown fence."""
        return self.start <= offset < self.end or (
            not self.closed and offset == self.end)



@dataclass(frozen=True)
class FenceShape:
    """Independent observations of a candidate Turtle fence (RDF-01)."""

    exact_info: bool
    root_column_zero: bool
    closed: bool


def inspect_fence(document: MarkdownDocument, block: FencedBlock) -> FenceShape:
    """Describe the fence without deciding document conformity or parsing RDF.

    Args:
        document: Original Markdown snapshot containing the block.
        block: Candidate Turtle fence already observed by Markdown Service.
    Returns:
        Shared syntactic facts; consumers decide which constraints apply.
    """
    opening = document.extract(block.opening_span)
    return FenceShape(block.info == 'turtle',
                      block.top_level and opening.startswith(block.delimiter),
                      block.closed)


def markdown_regions(document: MarkdownDocument) -> tuple[TurtleRegion, ...]:
    """Select exact semantic fences, preserving original text and offsets.

    Raises:
        ValueError: A semantic fence is nested or indented.
    Notes:
        Non-exact info strings are not semantic sources. An open fence is
        returned for explicit incomplete-source handling (RDF-01).
    """
    regions = []
    for block in document.find_fenced_blocks(info='turtle'):
        shape = inspect_fence(document, block)
        if not shape.root_column_zero:
            raise ValueError('Turtle fence must be top-level and start at column zero')
        span = block.content_span
        regions.append(TurtleRegion(document.extract(span), span.start,
                                    span.end, shape.closed))
    return tuple(regions)


def turtle_regions(path: Path, text: str) -> tuple[TurtleRegion, ...]:
    """Acquire regions from a raw buffer without reading the filesystem.

    For callers that already own a Markdown snapshot, use markdown_regions.
    """
    suffix = path.suffix.lower()
    if suffix == '.ttl':
        return (TurtleRegion(text, 0, len(text)),)
    if suffix != '.md':
        raise ValueError(f'Unsupported source: {path}')
    return markdown_regions(parse_text(text, source_id=str(path)))
