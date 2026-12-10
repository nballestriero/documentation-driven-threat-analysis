"""Typed internal records and the JSON-compatible public result model."""
from dataclasses import dataclass
from typing import Literal, TypedDict

from rdflib import Namespace
from rdflib.term import Identifier

from ddta_diagnostics import Finding

D = Namespace("https://w3id.org/ddta/core#")
Direction = Literal["input", "output"]
Mode = Literal["explore", "explicit"]
Path = tuple[Identifier, ...]
Occurrence = tuple[int, Path]
Mapping = dict[Occurrence, Path]


class Match(TypedDict):
    """A confirmed semantic correspondence between two occurrence paths."""

    referencePath: list[str]
    concretePath: list[str]
    evidence: str


class Comparison(TypedDict):
    """One selected reference and its comparison status."""

    direction: Direction
    functionType: str
    reference: str
    concrete: str | None
    matches: list[Match]
    status: str


class PolicyIdentity(TypedDict):
    """Metadata identifying the diagnostic policy applied to a result."""

    id: str
    version: int


class ComparisonResult(TypedDict):
    """Structured public result; no entries are RDF assertions."""

    function: str
    mode: Mode
    comparisons: list[Comparison]
    diagnostics: list[Finding]
    diagnosticPolicy: PolicyIdentity


@dataclass(frozen=True)
class ComparisonJob:
    """Eligible comparison with paths in deterministic traversal order."""

    entry: Comparison
    reference_paths: list[Path]
    concrete_paths: list[Path]
    reference_node: Identifier | None = None
    concrete_node: Identifier | None = None


@dataclass(frozen=True)
class Coverage:
    """Possible and confirmed concrete paths for a selected reference."""

    used: set[Path]
    confirmed: set[tuple[str, ...]]


CoverageIndex = dict[tuple[str, str, str], Coverage]


def text_path(path: Path) -> list[str]:
    """Convert an occurrence path to JSON-compatible identifiers."""
    return [str(node) for node in path]
