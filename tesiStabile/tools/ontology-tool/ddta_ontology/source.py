"""Discover Markdown sources and extract normative YAML using existing parsers.

The shared Markdown service identifies fenced blocks; the YAML service reads their contents.
Non-normative Markdown files and non-ontology fenced blocks are ignored.
"""
from __future__ import annotations

import re
from bisect import bisect_right
from pathlib import Path

from ddta_markdown import MarkdownDocument, parse_text

from .config import ModuleSpec, RECORD_TYPES, make_spec
from .errors import require
from .models import Record
from .yaml_support import load_yaml


def discover_documents(
    files: list[Path], directories: list[Path],
) -> list[MarkdownDocument]:
    """Discover and acquire Markdown snapshots for reuse (MD-08A).

    Explicit Markdown without a normative fence is rejected at validation;
    recursively discovered files without normative fences are skipped.

    Args:
        files: Explicit Markdown paths.
        directories: Directories to search recursively.

    Returns:
        Selected snapshots ordered by source path.
    """
    selected: set[Path] = set()
    for file in files:
        path = Path(file).resolve()
        require(path.is_file() and path.suffix.lower() == ".md",
                f"Markdown file not found: {path}")
        selected.add(path)
    for directory in directories:
        directory = Path(directory).resolve()
        require(directory.is_dir(), f"Source directory not found: {directory}")
        selected.update(
            path.resolve() for path in directory.rglob("*")
            if path.is_file() and path.suffix.lower() == ".md"
        )
    require(bool(selected), "No Markdown sources found")
    result: list[MarkdownDocument] = []
    explicit = {Path(path).resolve() for path in files}
    for path in sorted(selected, key=lambda p: p.as_posix()):
        document = acquire_document(path)
        has_records = any(
            block.raw_info == "yaml ddta-ontology"
            for block in document.fenced_blocks
        )
        if has_records or path in explicit:
            result.append(document)
    require(bool(result), "No Markdown contains a 'yaml ddta-ontology' block")
    return result


def acquire_document(path: Path) -> MarkdownDocument:
    """Acquire an ontology source, retaining its UTF-8 BOM policy.

    Args:
        path: Markdown source path.

    Returns:
        Shared immutable snapshot of the decoded document.
    """
    path = Path(path).resolve()
    return parse_text(path.read_bytes().decode("utf-8-sig"), source_id=str(path))


def discover_sources(files: list[Path], directories: list[Path]) -> list[Path]:
    """Return selected paths for callers that require only source discovery."""
    return [document_path(doc) for doc in discover_documents(files, directories)]


def document_path(document: MarkdownDocument) -> Path:
    """Resolve the filesystem identity required by ontology records."""
    require(document.source_id is not None, "Missing ontology source identity")
    return Path(document.source_id).resolve()


def load_document(document: MarkdownDocument) -> tuple[list[Record], list[ModuleSpec]]:
    """Interpret normative ontology and namespace fences without reparsing Markdown.

    `yaml ddta-namespace` is optional for modules already defined in the YAML
    configuration file. Multiple source files may contribute to the same module.

    Args:
        document: Previously acquired Markdown snapshot.

    Returns:
        Normative records and inline namespace declarations.
    """
    path = document_path(document)
    records: list[Record] = []
    specs: list[ModuleSpec] = []
    ordinal = 0
    line_starts = [0]
    line_starts.extend(
        match.end() for match in re.finditer(r"\r\n|\r|\n", document.source)
    )
    for block in document.fenced_blocks:
        if block.raw_info not in ("yaml ddta-ontology", "yaml ddta-namespace"):
            continue
        line = bisect_right(line_starts, block.span.start)
        context = f"{path}:{line} ({block.raw_info})"
        body = load_yaml(block.content, context)
        require(isinstance(body, dict), f"{context}: expected YAML mapping")
        if block.raw_info == "yaml ddta-namespace":
            require({"module", "prefix", "namespace"} <= set(body) and
                    set(body) <= {"module", "prefix", "namespace", "ontologyIRI"},
                    f"{context}: invalid namespace fields")
            specs.append(make_spec(body["module"], body["prefix"], body["namespace"],
                                   body.get("ontologyIRI")))
        else:
            ordinal += 1
            require(body.get("record") in RECORD_TYPES,
                    f"{context}: unsupported record type {body.get('record')!r}")
            module = body.get("module")
            require(isinstance(module, str) and bool(module),
                    f"{context}: missing module declaration")
            records.append(Record(module, path, ordinal, line, body))
    require(bool(records), f"{path}: no 'yaml ddta-ontology' blocks")
    return records, specs
