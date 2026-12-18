"""Editor-specific Turtle region policy and cursor mapping."""
from pathlib import Path

from ddta_rdf.regions import TurtleRegion, turtle_regions as extract_regions


def check_line_endings(path: Path, text: str) -> None:
    """Preserve the Workspace Markdown line-ending contract (VS-MD-01)."""
    if path.suffix.lower() == '.md' and '\r' in text.replace('\r\n', ''):
        raise ValueError('Standalone CR line endings are not supported')


def turtle_regions(path: Path, text: str) -> tuple[TurtleRegion, ...]:
    """Apply Workspace line-ending policy, then delegate region acquisition."""
    check_line_endings(path, text)
    return extract_regions(path, text)


def region_at(path: Path, text: str, offset: int,
              regions: tuple[TurtleRegion, ...]) -> TurtleRegion | None:
    """Locate a cursor in a semantic region, including Turtle document EOF."""
    if not 0 <= offset <= len(text):
        raise ValueError('Offset outside document')
    if path.suffix.lower() == '.ttl':
        return regions[0] if regions else None
    return next((region for region in regions if region.contains(offset)), None)
