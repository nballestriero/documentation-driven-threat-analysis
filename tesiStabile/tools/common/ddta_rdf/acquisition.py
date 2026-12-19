"""Acquire immutable RDF contributions, independent of editor and model roles."""
from pathlib import Path

from ddta_markdown import MarkdownDocument, parse_text

from .models import RdfSource, RegionContribution
from .parser import IncompleteRegion, parse_region
from .regions import TurtleRegion, markdown_regions


def _acquire_region(path: Path, region: TurtleRegion) -> RegionContribution:
    """Adapt the parser result and retain editing data separately (RDF-03)."""
    unclosed = 'missing closing fence' if not region.closed else None
    try:
        graph, locations, location_error = parse_region(path, region)
    except IncompleteRegion as exc:
        errors = ((unclosed,) if unclosed else ()) + (str(exc),)
        return RegionContribution(region, errors=errors,
                                  editing_triples=exc.editing_triples,
                                  parse_issue=exc.issue)
    except Exception as exc:
        errors = ((unclosed,) if unclosed else ()) + (str(exc),)
        return RegionContribution(region, errors=errors)
    if unclosed:
        return RegionContribution(region, errors=(unclosed,),
                                  editing_triples=frozenset(graph))
    bindings = tuple(sorted(
        (str(prefix or ""), str(namespace))
        for prefix, namespace in graph.namespaces()
    ))
    return RegionContribution(region, frozenset(graph), locations,
                              location_error=location_error,
                              namespace_bindings=bindings)


def acquire_source(path: Path, text: str, *,
                   markdown: MarkdownDocument | None = None) -> RdfSource:
    """Acquire RDF from one in-memory source revision (RDF-01 through RDF-05).

    Args:
        path: Original absolute path, used as the RDF base URI.
        text: Original source contents, including unsaved edits.
        markdown: Optional caller-acquired snapshot of this exact text;
            its opaque source identity is preserved unchanged.
    Returns:
        Immutable parse result with independent region contributions.
    Raises:
        ValueError: Relative path or inconsistent supplied Markdown snapshot.
    Notes:
        No filesystem or network reads; prefixes and blank nodes are scoped
        per parse. Structural document contracts are not evaluated.
    """
    if not path.is_absolute():
        raise ValueError('RDF source path must be absolute')
    suffix = path.suffix.lower()
    if markdown is not None and (suffix != '.md' or markdown.source != text):
        raise ValueError('Markdown snapshot does not match RDF source')
    try:
        if suffix == '.md':
            if markdown is None:
                markdown = parse_text(text, source_id=str(path))
            regions = markdown_regions(markdown)
        elif suffix == '.ttl':
            regions = (TurtleRegion(text, 0, len(text)),)
        else:
            raise ValueError(f'Unsupported source: {path}')
    except ValueError as exc:
        return RdfSource(path, text, markdown, (), str(exc))
    return RdfSource(path, text, markdown,
                     tuple(_acquire_region(path, region) for region in regions))
