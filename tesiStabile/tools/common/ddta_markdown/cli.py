"""Read-only terminal adapter for the public Markdown API (MD-F13)."""

import argparse
import sys

from ddta_markdown import MarkdownDocument, SourceSpan, parse_file


def _write(text: str) -> None:
    """Write UTF-8 bytes without platform newline translation."""
    sys.stdout.buffer.write(text.encode("utf-8"))


def _span(span: SourceSpan) -> str:
    """Format a half-open source interval for human inspection."""
    return f"[{span.start}, {span.end})"


def _inspect(document: MarkdownDocument) -> str:
    """Present public structural collections without reparsing the source."""
    lines = [f"Source: {document.source_id}",
             f"Characters: {len(document.source)}"]
    lines.append(f"Headings: {len(document.headings)}")
    for i, heading in enumerate(document.headings):
        lines.append(f"  {i}: H{heading.level} {heading.title!r} "
                     f"{_span(heading.span)} context={heading.context}")
    lines.append(f"Sections: {len(document.sections)}")
    for i, section in enumerate(document.sections):
        lines.append(f"  {i}: H{section.level} {section.title!r} "
                     f"{_span(section.span)} parent={section.parent_index}")
    lines.append(f"Fences: {len(document.fenced_blocks)}")
    for i, block in enumerate(document.fenced_blocks):
        lines.append(f"  {i}: {block.info!r} {_span(block.span)} "
                     f"closed={block.closed} context={block.context}")
    lines.append(f"List items: {len(document.list_items)}")
    for i, item in enumerate(document.list_items):
        lines.append(f"  {i}: {item.marker!r} {_span(item.span)} "
                     f"depth={item.depth} parent={item.parent_index}")
    return "\n".join(lines) + "\n"


def _select(count: int, index: int | None) -> int:
    """Resolve an extraction selection without silently choosing a match.

    Args:
        count: Number of matches returned by the public API.
        index: Optional zero-based index within the filtered results.

    Returns:
        Selected index.

    Raises:
        ValueError: If no unique or explicitly valid selection exists.
    """
    if index is None:
        if count != 1:
            raise ValueError(f"Expected one match, found {count}; use --index")
        return 0
    if not 0 <= index < count:
        raise ValueError(f"Index {index} outside {count} matches")
    return index


def _arguments() -> argparse.ArgumentParser:
    """Define the read-only CLI and its selection options."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    inspect = commands.add_parser("inspect", help="Show document structure")
    inspect.add_argument("path")
    fences = commands.add_parser("fences", help="List or extract fences")
    fences.add_argument("path")
    fences.add_argument("--info")
    fences.add_argument("--language")
    fences.add_argument("--top-level", action="store_true")
    fences.add_argument("--extract", action="store_true")
    fences.add_argument("--original", action="store_true",
                        help="Extract original physical content, not normalized")
    fences.add_argument("--index", type=int)
    section = commands.add_parser("section", help="Extract a section")
    section.add_argument("path")
    section.add_argument("--title", required=True)
    section.add_argument("--level", type=int, choices=range(1, 7))
    section.add_argument("--top-level", action="store_true")
    section.add_argument("--index", type=int)
    section.add_argument("--no-heading", action="store_true")
    section.add_argument("--no-subsections", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Execute a terminal request through the public API.

    Args:
        argv: Optional arguments, defaulting to process arguments.

    Returns:
        Zero for success, one for acquisition or selection failure.
        Argument syntax failures are handled by argparse (exit code two).
    """
    parser = _arguments()
    args = parser.parse_args(argv)
    if args.command == "fences" and not args.extract:
        if args.original or args.index is not None:
            parser.error("--original and --index require --extract")
    try:
        document = parse_file(args.path)
        if args.command == "inspect":
            result = _inspect(document)
        elif args.command == "fences":
            blocks = document.find_fenced_blocks(
                info=args.info, language=args.language,
                context=() if args.top_level else None,
            )
            if args.extract:
                block = blocks[_select(len(blocks), args.index)]
                result = (document.extract(block.content_span)
                          if args.original else block.content)
            else:
                result = "".join(
                    f"{i}: {block.info!r} {_span(block.span)} "
                    f"closed={block.closed} context={block.context}\n"
                    for i, block in enumerate(blocks)
                )
        else:
            sections = document.find_sections(
                title=args.title, level=args.level,
                context=() if args.top_level else None,
            )
            section = sections[_select(len(sections), args.index)]
            result = document.extract_section(
                section, include_heading=not args.no_heading,
                include_subsections=not args.no_subsections,
            )
        _write(result)
    except (OSError, ValueError) as error:
        print(f"Input or selection error: {error}", file=sys.stderr)
        return 1
    return 0
