"""Source intervals for Markdown snapshots (MD-LOC-01)."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class SourceSpan:
    """Half-open interval in Python Unicode code points.

    Attributes:
        start: Inclusive source offset.
        end: Exclusive source offset.
    """

    start: int
    end: int

    def __post_init__(self) -> None:
        """Reject invalid intervals before they can identify source text."""
        if type(self.start) is not int or type(self.end) is not int:
            raise TypeError("Source offsets must be integers")
        if not 0 <= self.start <= self.end:
            raise ValueError("Invalid source interval")


@dataclass(frozen=True, slots=True)
class SourceMap:
    """Map normalized fence characters to original source (MD-F09).

    Attributes:
        _characters: Internal source intervals; not part of the public API.
        end_offset: Source position of the end of the extracted content.
    """

    _characters: tuple[SourceSpan | None, ...]
    end_offset: int

    def to_source(self, offset: int) -> int | None:
        """Return the original character start, or None for synthetic text.

        Args:
            offset: Relative Unicode offset, including end of input.

        Returns:
            Original offset, or None if no exact character exists.

        Raises:
            ValueError: If offset is outside the domain or not an integer.
        """
        if type(offset) is not int or not 0 <= offset <= len(self._characters):
            raise ValueError("Offset outside mapped content")
        if offset == len(self._characters):
            return self.end_offset
        character = self._characters[offset]
        return None if character is None else character.start

    def to_source_span(self, span: SourceSpan) -> SourceSpan | None:
        """Map a relative interval to its original enclosing source interval.

        Removed indentation inside a multiline interval is included in the
        enclosing interval. Synthetic characters make the result unavailable.
        Empty intervals use the point conversion convention.

        Args:
            span: Half-open relative interval.

        Returns:
            Original enclosing interval, or None for synthetic content.

        Raises:
            ValueError: If span exceeds the mapped content.
        """
        if span.end > len(self._characters):
            raise ValueError("Interval outside mapped content")
        if span.start == span.end:
            point = self.to_source(span.start)
            return None if point is None else SourceSpan(point, point)
        selected = self._characters[span.start:span.end]
        if any(character is None for character in selected):
            return None
        first, last = selected[0], selected[-1]
        assert first is not None and last is not None
        return SourceSpan(first.start, last.end)
