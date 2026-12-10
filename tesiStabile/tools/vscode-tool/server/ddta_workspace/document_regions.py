"""Extract Turtle regions from configured source documents (VS-MD-01/02)."""
from dataclasses import dataclass
from pathlib import Path
import re

from markdown_it import MarkdownIt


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


_MARKDOWN = MarkdownIt('commonmark')


def turtle_regions(path: Path, text: str) -> tuple[TurtleRegion, ...]:
    """Return the Turtle content of a selected source.

    Args:
        path: Source path; caller must select it through project configuration.
        text: Original document contents, possibly an unsaved buffer.

    Returns:
        Contiguous regions in document order. For Markdown only top-level
        unindented fences with info string `turtle` are semantic sources.

    Raises:
        ValueError: Unsupported document format or indented/nested Turtle fence.

    Notes:
        CommonMark tokenization distinguishes real fences from examples in
        other fenced languages. An unfinished fence is retained for editing,
        but does not constitute a complete semantic document.
    """
    suffix = path.suffix.lower()
    if suffix == '.ttl':
        return (TurtleRegion(text, 0, len(text)),)
    if suffix != '.md':
        raise ValueError(f'Unsupported source: {path}')
    # Split on LF only: Python splitlines also splits Unicode separators that
    # CommonMark does not treat as newlines. CRLF remains in original offsets.
    if '\r' in text.replace('\r\n', ''):
        raise ValueError('Standalone CR line endings are not supported')
    lines = text.split('\n')
    lines = [line + '\n' for line in lines[:-1]] + lines[-1:]
    starts = [0]
    for line in lines:
        starts.append(starts[-1] + len(line))
    regions = []
    for token in _MARKDOWN.parse(text):
        if token.type != 'fence' or token.info.strip() != 'turtle':
            continue
        first, after = token.map
        opening = lines[first]
        if token.level != 0 or not opening.startswith(token.markup):
            raise ValueError('Turtle fence must be top-level and start at column zero')
        marker = re.escape(token.markup[0])
        closing = rf' {{0,3}}{marker}{{{len(token.markup)},}}[ \t]*'
        closed = after > first + 1 and bool(re.fullmatch(
            closing, lines[after - 1].rstrip('\r\n')))
        start = starts[first + 1]
        end = starts[after - 1 if closed else after]
        regions.append(TurtleRegion(text[start:end], start, end, closed))
    return tuple(regions)


def region_at(path: Path, text: str, offset: int,
              regions: tuple[TurtleRegion, ...]) -> TurtleRegion | None:
    """Locate a cursor in a semantic region, including Turtle document EOF."""
    if not 0 <= offset <= len(text):
        raise ValueError('Offset outside document')
    if path.suffix.lower() == '.ttl':
        return regions[0] if regions else None
    return next((region for region in regions if region.contains(offset)), None)
