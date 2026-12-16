"""Immutable public Markdown representations (MD-F07, MD-F11)."""

from dataclasses import dataclass

from .source_map import SourceMap, SourceSpan


@dataclass(frozen=True, slots=True)
class Heading:
    """Heading with its original source interval and container context.

    Attributes:
        title: Inline Markdown content, not rendered HTML or plain text.
        level: CommonMark heading level (1 through 6).
        span: Complete source lines occupied by the heading, including EOL.
        context: Container opening offsets, outermost first; empty at root.
    """

    title: str
    level: int
    span: SourceSpan
    context: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class Section:
    """Heading-delimited source region in one structural context.

    Attributes:
        heading: Heading introducing this section.
        span: Complete section, including heading and descendants.
        content_span: Complete content, excluding the heading.
        direct_content_span: Content before the first same-context child.
        parent_index: Index in document.sections, or None for a context root.
    """

    heading: Heading
    span: SourceSpan
    content_span: SourceSpan
    direct_content_span: SourceSpan
    parent_index: int | None

    @property
    def title(self) -> str:
        """Return the inline Markdown title."""
        return self.heading.title

    @property
    def level(self) -> int:
        """Return the heading level."""
        return self.heading.level

    @property
    def context(self) -> tuple[int, ...]:
        """Return the structural container identity."""
        return self.heading.context


@dataclass(frozen=True, slots=True)
class FencedBlock:
    """CommonMark fence and its original source regions (MD-F05).

    Attributes:
        info: Complete, trimmed parser info string.
        raw_info: Parser info string before trimming.
        language: First whitespace-separated word of info, or empty string.
        content: Parser-normalized content, not the original source slice.
        delimiter: Opening marker run, including its length.
        span: Complete physical source lines occupied by the fence.
        opening_span: Physical opening line, including its terminator.
        content_span: Original physical lines between the delimiters.
        closing_span: Physical closing line, or None if unclosed.
        context: Container opening offsets, empty at document root.
        source_map: Mapping from normalized content to original source.
    """

    info: str
    raw_info: str
    language: str
    content: str
    delimiter: str
    span: SourceSpan
    opening_span: SourceSpan
    content_span: SourceSpan
    closing_span: SourceSpan | None
    context: tuple[int, ...]
    source_map: SourceMap

    @property
    def closed(self) -> bool:
        """Return whether the parser consumed a closing delimiter."""
        return self.closing_span is not None

    @property
    def top_level(self) -> bool:
        """Return whether the block is outside structural containers."""
        return not self.context


@dataclass(frozen=True, slots=True)
class ListItem:
    """List entry with its original physical source interval (MD-F12).

    Attributes:
        span: Complete item, including nested content and line terminators.
        marker: Literal marker, including the written number if ordered.
        number: Written integer, or None for a bullet.
        ordinal: Rendered sequence number, or None for a bullet.
        depth: List nesting depth, starting at one.
        parent_index: Index of enclosing item in document.list_items.
        context: Container offsets including the containing list, but not
            this item's own opening offset.
    """

    span: SourceSpan
    marker: str
    number: int | None
    ordinal: int | None
    depth: int
    parent_index: int | None
    context: tuple[int, ...]

    @property
    def ordered(self) -> bool:
        """Return whether the containing list is ordered."""
        return self.number is not None


@dataclass(frozen=True, slots=True)
class MarkdownDocument:
    """Snapshot of one source revision, independent of the parser library.

    Attributes:
        source: Unmodified input text.
        source_id: Optional identity supplied by the caller.
        headings: Recognized headings in original source order.
        sections: Heading-delimited regions in original source order.
        fenced_blocks: Delimited code blocks in original source order.
        list_items: List entries in source order, parents before children.
    """

    source: str
    source_id: str | None
    headings: tuple[Heading, ...]
    sections: tuple[Section, ...]
    fenced_blocks: tuple[FencedBlock, ...]
    list_items: tuple[ListItem, ...]

    def extract(self, span: SourceSpan) -> str:
        """Extract verbatim text (MD-F07, MD-LOC-01).

        Args:
            span: Interval in this document's original source.

        Returns:
            Exact substring, including any original line terminators.

        Raises:
            ValueError: If the interval exceeds the source length.
        """
        if span.end > len(self.source):
            raise ValueError("Source interval exceeds document length")
        return self.source[span.start:span.end]

    def find_headings(
        self, *, title: str | None = None, level: int | None = None
    ) -> tuple[Heading, ...]:
        """Find headings by exact title and/or level in source order.

        Args:
            title: Exact inline Markdown title, or no title filter.
            level: Heading level, or no level filter.

        Returns:
            All matching headings, including duplicates.
        """
        return tuple(
            heading for heading in self.headings
            if (title is None or heading.title == title)
            and (level is None or heading.level == level)
        )

    def find_sections(
        self, *, title: str | None = None, level: int | None = None,
        context: tuple[int, ...] | None = None,
    ) -> tuple[Section, ...]:
        """Find sections using exact filters (MD-F04).

        Args:
            title: Inline Markdown title, or no title filter.
            level: Heading level, or no level filter.
            context: Container identity; empty tuple selects root sections.

        Returns:
            All matching sections in source order, including duplicates.
        """
        return tuple(
            section for section in self.sections
            if (title is None or section.title == title)
            and (level is None or section.level == level)
            and (context is None or section.context == context)
        )

    def extract_section(
        self, section: Section, *, include_heading: bool = True,
        include_subsections: bool = True,
    ) -> str:
        """Extract exact source text from a section (MD-F06, MD-LOC-03).

        Args:
            section: Section belonging to this snapshot.
            include_heading: Include the introducing heading.
            include_subsections: Include same-context descendant sections.

        Returns:
            Original text, including whitespace and line terminators.

        Raises:
            ValueError: If section is not owned by this snapshot.
        """
        if not any(item is section for item in self.sections):
            raise ValueError("Section does not belong to this snapshot")
        start = (section.span.start if include_heading
                 else section.content_span.start)
        end = (section.content_span.end if include_subsections
               else section.direct_content_span.end)
        return self.extract(SourceSpan(start, end))

    def find_fenced_blocks(
        self, *, info: str | None = None, language: str | None = None,
        context: tuple[int, ...] | None = None,
    ) -> tuple[FencedBlock, ...]:
        """Find fences using exact, case-sensitive filters (MD-F05).

        Args:
            info: Complete trimmed info string, or no filter.
            language: First info word, or no filter.
            context: Container identity; empty tuple selects root blocks.

        Returns:
            All matching blocks, including duplicates and unclosed blocks.
        """
        return tuple(
            block for block in self.fenced_blocks
            if (info is None or block.info == info)
            and (language is None or block.language == language)
            and (context is None or block.context == context)
        )

    def find_list_items(
        self, *, section: Section | None = None,
        include_subsections: bool = True, ordered: bool | None = None,
        depth: int | None = None, context: tuple[int, ...] | None = None,
    ) -> tuple[ListItem, ...]:
        """Select items in source order without parsing again (MD-F12).

        Args:
            section: Optional section belonging to this snapshot.
            include_subsections: Include descendant section content.
            ordered: Filter by ordered or unordered list type.
            depth: Exact absolute list nesting depth, starting at one.
            context: Exact containing-list context, or no context filter.

        Returns:
            Matching items fully contained in the selected source region.

        Raises:
            ValueError: If section belongs to another snapshot.
        """
        region = SourceSpan(0, len(self.source))
        if section is not None:
            if not any(item is section for item in self.sections):
                raise ValueError("Section does not belong to this snapshot")
            region = (section.content_span if include_subsections
                      else section.direct_content_span)
        return tuple(
            item for item in self.list_items
            if region.start <= item.span.start and item.span.end <= region.end
            and (ordered is None or item.ordered == ordered)
            and (depth is None or item.depth == depth)
            and (context is None or item.context == context)
        )
