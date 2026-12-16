"""Extract normative Markdown fences without interpreting SHACL (SH-EXT-01/03)."""
from bisect import bisect_right
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import re

from ddta_markdown import parse_text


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

    blocks: list[Block] = []
    for file, module in sorted(owners.items(), key=lambda p: (p[1], str(p[0]))):
        # Preserve the UTF-8 BOM policy; keep original line endings for mapping.
        document = parse_text(
            file.read_bytes().decode("utf-8-sig"), source_id=str(file)
        )
        line_starts = [0]
        line_starts.extend(
            match.end() for match in re.finditer(r"\r\n|\r|\n", document.source)
        )
        for fence in document.fenced_blocks:
            info = fence.info
            if not {"ddta-shacl", "ontology-validation"} & set(info.split()):
                continue
            # Convert half-open source intervals to the SHACL line contract.
            start = bisect_right(line_starts, fence.span.start)
            end = bisect_right(line_starts, fence.span.end - 1)
            blocks.append(Block(
                module, str(file), start, end, start + 1, info,
                fence.content, sha256(fence.content.encode("utf-8")).hexdigest(),
                fence.closed, fence.top_level,
            ))
    return tuple(blocks)
