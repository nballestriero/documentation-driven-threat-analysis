"""Extract Turtle regions from configured source documents (VS-MD-01/02)."""
from dataclasses import dataclass
from pathlib import Path

from ddta_markdown import parse_text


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
    # Keep the existing LSP line-ending contract; the Markdown service itself
    # also supports standalone CR, which the Workspace does not accept.
    if '\r' in text.replace('\r\n', ''):
        raise ValueError('Standalone CR line endings are not supported')
    document = parse_text(text, source_id=str(path))
    regions = []
    for block in document.find_fenced_blocks(info='turtle'):
        opening = document.extract(block.opening_span)
        if not block.top_level or not opening.startswith(block.delimiter):
            raise ValueError('Turtle fence must be top-level and start at column zero')
        # RDF and editing operate on the original contiguous slice, not the
        # normalized fence content. No normalized-to-original map is needed.
        span = block.content_span
        regions.append(TurtleRegion(document.extract(span), span.start,
                                    span.end, block.closed))
    return tuple(regions)


def region_at(path: Path, text: str, offset: int,
              regions: tuple[TurtleRegion, ...]) -> TurtleRegion | None:
    """Locate a cursor in a semantic region, including Turtle document EOF."""
    if not 0 <= offset <= len(text):
        raise ValueError('Offset outside document')
    if path.suffix.lower() == '.ttl':
        return regions[0] if regions else None
    return next((region for region in regions if region.contains(offset)), None)
