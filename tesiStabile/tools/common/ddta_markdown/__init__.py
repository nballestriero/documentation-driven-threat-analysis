"""Public DDTA Markdown acquisition API."""

from .api import parse_file, parse_text
from .models import FencedBlock, Heading, ListItem, MarkdownDocument, Section
from .source_map import SourceMap, SourceSpan

__all__ = [
    "FencedBlock", "Heading", "ListItem", "MarkdownDocument", "Section",
    "SourceMap", "SourceSpan",
    "parse_file", "parse_text",
]
