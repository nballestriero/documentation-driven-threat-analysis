"""Public acquisition facade (MD-F01 through MD-F03)."""

from pathlib import Path

from .models import MarkdownDocument
from .parser import parse_document


def parse_text(
    source: str, *, source_id: str | None = None
) -> MarkdownDocument:
    """Analyze an in-memory revision without reading the filesystem.

    Args:
        source: Original Markdown text.
        source_id: Optional caller-provided identity, e.g. a buffer URI.

    Returns:
        Immutable snapshot of the supplied text.
    """
    if not isinstance(source, str):
        raise TypeError("Markdown source must be a string")
    if source_id is not None and not isinstance(source_id, str):
        raise TypeError("Source identity must be a string or None")
    return parse_document(source, source_id)


def parse_file(path: str | Path) -> MarkdownDocument:
    """Analyze a UTF-8 file without universal-newline conversion.

    Args:
        path: Path to the Markdown source.

    Returns:
        Immutable snapshot with the absolute file path as source identity.

    Raises:
        OSError: If the file cannot be read.
        UnicodeDecodeError: If the file is not valid UTF-8.
    """
    source_path = Path(path).resolve()
    return parse_text(
        source_path.read_bytes().decode("utf-8"), source_id=str(source_path)
    )
