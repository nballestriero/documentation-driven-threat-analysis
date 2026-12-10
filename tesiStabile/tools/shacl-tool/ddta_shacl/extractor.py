"""Extract normative Markdown fences without interpreting SHACL (SH-EXT-01/03)."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import re

from markdown_it import MarkdownIt


@dataclass(frozen=True)
class Source:
    """Explicit association between a module and a Markdown document or directory."""

    module: str
    path: Path


@dataclass(frozen=True)
class Block:
    """A source occurrence, including malformed and legacy declarations.

    Line numbers are one-based; end_line is inclusive. Content is the fence
    payload interpreted by the Markdown parser. No RDF semantics are assumed.
    """

    module: str
    document: str
    start_line: int
    end_line: int
    content_start_line: int
    info: str
    content: str
    digest: str
    closed: bool
    top_level: bool


def extract(sources: list[Source]) -> tuple[Block, ...]:
    """Collect blocks from explicitly owned sources in deterministic order.

    Args:
        sources: Module/file or module/directory associations.
    Returns:
        All recognized normative and legacy blocks, including invalid ones.
    Raises:
        ValueError: Invalid ownership or inconsistent duplicate source.
        OSError: An input cannot be read.
    Notes:
        Ordinary examples are not normative. No filename or target determines
        module ownership. Directories are explicit selections, not imports.
    """
    owners: dict[Path, str] = {}
    for source in sources:
        if not re.fullmatch(r"[a-z][a-z0-9_-]*", source.module):
            raise ValueError(f"Invalid module: {source.module}")
        path = source.path.resolve(strict=True)
        files = sorted(path.rglob("*.md")) if path.is_dir() else [path]
        if not files:
            raise ValueError(f"No Markdown sources: {path}")
        for file in files:
            file = file.resolve(strict=True)
            if file.suffix.lower() != ".md":
                raise ValueError(f"Expected Markdown: {file}")
            if file in owners and owners[file] != source.module:
                raise ValueError(f"Ambiguous ownership: {file}")
            owners[file] = source.module

    parser = MarkdownIt("commonmark")
    blocks = []
    for file, module in sorted(owners.items(), key=lambda p: (p[1], str(p[0]))):
        source_text = file.read_text(encoding="utf-8-sig")
        lines = source_text.splitlines()
        for token in parser.parse(source_text):
            if token.type != "fence" or token.map is None:
                continue
            info = token.info.strip()
            if not {"ddta-shacl", "ontology-validation"} & set(info.split()):
                continue
            start, end = token.map
            # Markdown accepts unclosed fences; normative DDTA does not.
            closing = (r" {0,3}" + re.escape(token.markup[0]) + "{" +
                       str(len(token.markup)) + r",}[ \t]*")
            closed = end > start + 1 and bool(
                re.fullmatch(closing, lines[end - 1])
            )
            blocks.append(Block(
                module, str(file), start + 1, end, start + 2, info,
                token.content, sha256(token.content.encode("utf-8")).hexdigest(),
                closed, token.level == 0,
            ))
    return tuple(blocks)
