"""CommonMark adapter: the only module that knows parser tokens."""

import re

from markdown_it import MarkdownIt
from markdown_it.rules_block import fence
from markdown_it.rules_block.state_block import StateBlock

from .models import FencedBlock, Heading, ListItem, MarkdownDocument, Section
from .source_map import SourceMap, SourceSpan


def _line_offsets(source: str) -> tuple[int, ...]:
    """Map CommonMark line boundaries to original Unicode offsets."""
    offsets = [0]
    offsets.extend(match.end() for match in re.finditer(r"\r\n|\r|\n", source))
    if offsets[-1] != len(source):
        offsets.append(len(source))
    return tuple(offsets)


def _capture_fence(
    state: StateBlock, start_line: int, end_line: int, silent: bool,
) -> bool:
    """Record closure while the parser's container context is active.

    The native rule decides all syntax. Its content excludes the closing
    line if one was consumed. Compare against the parser's own extraction
    including the last consumed line; no independent fence grammar is used.
    """
    matched = fence(state, start_line, end_line, silent)
    if matched and not silent:
        token = state.tokens[-1]
        if token.map is None:
            raise ValueError("Parser omitted fence source interval")
        start, end = token.map
        indent = state.sCount[start]
        complete = state.getLines(start + 1, end, indent, True)
        closed = complete != token.content
        if closed and (
            end <= start + 1
            or state.getLines(start + 1, end - 1, indent, True)
            != token.content
        ):
            raise ValueError("Inconsistent parser fence content")
        token.meta["ddta_closed"] = closed
        # Native extraction is a suffix of each physical line, possibly
        # preceded by synthetic spaces from a partially consumed tab.
        rows: list[tuple[str, int]] = []
        for line in range(start + 1, end - int(closed)):
            extracted = state.getLines(line, line + 1, indent, True)
            physical = state.src[state.bMarks[line]:state.eMarks[line] + 1]
            suffix = 0
            for a, b in zip(reversed(extracted), reversed(physical)):
                if a != b:
                    break
                suffix += 1
            if extracted[:len(extracted) - suffix].strip(" "):
                raise ValueError("Unexpected native fence normalization")
            rows.append((extracted, suffix))
        if "".join(row[0] for row in rows) != token.content:
            raise ValueError("Inconsistent native fence mapping")
        token.meta["ddta_rows"] = rows
    return matched


def parse_document(source: str, source_id: str | None) -> MarkdownDocument:
    """Parse once and project headings, fences and list items into immutable DDTA types.

    Args:
        source: Original Markdown text.
        source_id: Optional source identity.

    Returns:
        Snapshot with headings, sections, fences and lists (MD-F12).
    """
    parser = MarkdownIt("commonmark")
    parser.block.ruler.at(
        "fence", _capture_fence,
        {"alt": ["paragraph", "reference", "blockquote", "list"]},
    )
    tokens = parser.parse(source)
    offsets = _line_offsets(source)
    headings: list[Heading] = []
    blocks: list[FencedBlock] = []
    items: list[ListItem] = []
    active_items: list[int] = []
    list_ordinals: list[int | None] = []
    containers: list[int] = []
    context_ends: dict[tuple[int, ...], int] = {(): len(source)}
    container_types = {
        "blockquote", "bullet_list", "ordered_list", "list_item",
    }
    for index, token in enumerate(tokens):
        if token.type.endswith("_open") and token.type[:-5] in container_types:
            if token.map is None:
                raise ValueError("Parser omitted container source interval")
            if token.type == "ordered_list_open":
                start_number = token.attrGet("start")
                list_ordinals.append(
                    1 if start_number is None else int(start_number)
                )
            elif token.type == "bullet_list_open":
                list_ordinals.append(None)
            elif token.type == "list_item_open":
                start, end = token.map
                ordinal = list_ordinals[-1]
                number = int(token.info) if ordinal is not None else None
                marker = (token.info + token.markup if number is not None
                          else token.markup)
                items.append(ListItem(
                    span=SourceSpan(offsets[start], offsets[end]),
                    marker=marker,
                    number=number,
                    ordinal=ordinal,
                    depth=len(list_ordinals),
                    parent_index=active_items[-1] if active_items else None,
                    context=tuple(containers),
                ))
                active_items.append(len(items) - 1)
                if ordinal is not None:
                    list_ordinals[-1] = ordinal + 1
            containers.append(offsets[token.map[0]])
            context_ends[tuple(containers)] = offsets[token.map[1]]
        elif (
            token.type.endswith("_close")
            and token.type[:-6] in container_types
        ):
            containers.pop()
            if token.type == "list_item_close":
                active_items.pop()
            elif token.type in {"ordered_list_close", "bullet_list_close"}:
                list_ordinals.pop()
        elif token.type == "fence":
            if token.map is None:
                raise ValueError("Parser omitted fence source interval")
            start, end = token.map
            closed = token.meta["ddta_closed"]
            content_end = end - 1 if closed else end
            info = token.info.strip()
            blocks.append(FencedBlock(
                info=info,
                raw_info=token.info,
                language=info.split()[0] if info else "",
                content=token.content,
                delimiter=token.markup,
                span=SourceSpan(offsets[start], offsets[end]),
                opening_span=SourceSpan(offsets[start], offsets[start + 1]),
                content_span=SourceSpan(
                    offsets[start + 1], offsets[content_end],
                ),
                closing_span=(SourceSpan(offsets[end - 1], offsets[end])
                              if closed else None),
                context=tuple(containers),
                source_map=_build_source_map(
                    source, offsets, start + 1, content_end,
                    token.meta["ddta_rows"],
                ),
            ))
        elif token.type == "heading_open":
            if token.map is None or tokens[index + 1].type != "inline":
                raise ValueError("Parser omitted heading source information")
            start, end = token.map
            headings.append(Heading(
                title=tokens[index + 1].content,
                level=int(token.tag[1:]),
                span=SourceSpan(offsets[start], offsets[end]),
                context=tuple(containers),
            ))
    sections = _build_sections(headings, context_ends)
    return MarkdownDocument(
        source, source_id, tuple(headings), sections, tuple(blocks), tuple(items),
    )


def _build_sections(
    headings: list[Heading], context_ends: dict[tuple[int, ...], int],
) -> tuple[Section, ...]:
    """Derive same-context section hierarchy from recognized headings.

    Args:
        headings: Headings in source order.
        context_ends: Exclusive source end of each structural container.

    Returns:
        Sections in source order (MD-F04, MD-F06, MD-LOC-03).
    """
    stacks: dict[tuple[int, ...], list[int]] = {}
    ends = [context_ends[h.context] for h in headings]
    first_children: dict[int, int] = {}
    parents: list[int | None] = []
    for index, heading in enumerate(headings):
        stack = stacks.setdefault(heading.context, [])
        # Equal or higher headings close the active sections in this context.
        while stack and headings[stack[-1]].level >= heading.level:
            ends[stack.pop()] = heading.span.start
        parent = stack[-1] if stack else None
        parents.append(parent)
        if parent is not None:
            first_children.setdefault(parent, heading.span.start)
        stack.append(index)
    return tuple(
        Section(
            heading=heading,
            span=SourceSpan(heading.span.start, ends[index]),
            content_span=SourceSpan(heading.span.end, ends[index]),
            direct_content_span=SourceSpan(
                heading.span.end, first_children.get(index, ends[index]),
            ),
            parent_index=parents[index],
        )
        for index, heading in enumerate(headings)
    )


def _build_source_map(
    source: str, offsets: tuple[int, ...], start: int, end: int,
    rows: list[tuple[str, int]],
) -> SourceMap:
    """Project native line suffixes to original Unicode intervals (MD-LOC-05).

    CRLF is one normalized newline with a two-character source interval.
    Synthetic tab expansion is not assigned a fictitious character offset.
    """
    if len(rows) != end - start:
        raise ValueError("Inconsistent fence line count")
    characters: list[SourceSpan | None] = []
    for line, (extracted, suffix) in enumerate(rows, start):
        begin, finish = offsets[line], offsets[line + 1]
        spans: list[SourceSpan] = []
        for match in re.finditer(r"\r\n|[\s\S]", source[begin:finish]):
            spans.append(
                SourceSpan(begin + match.start(), begin + match.end()),
            )
        characters.extend([None] * (len(extracted) - suffix))
        if suffix:
            if suffix > len(spans):
                raise ValueError("Fence suffix exceeds original line")
            mapped = spans[-suffix:]
            original = source[mapped[0].start:mapped[-1].end]
            normalized = original.replace("\r\n", "\n").replace(
                "\r", "\n",
            )
            normalized = normalized.replace("\x00", "\ufffd")
            if normalized != extracted[-suffix:]:
                raise ValueError("Fence suffix differs from original source")
            characters.extend(mapped)
    return SourceMap(tuple(characters), offsets[end])
