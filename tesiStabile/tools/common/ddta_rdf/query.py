"""Local SPARQL graph selection, not inference or arbitrary query execution."""
from collections.abc import Iterable, Mapping
from typing import Any

from rdflib.plugins.sparql import prepareQuery
from rdflib.plugins.sparql.parserutils import CompValue

from .models import materialize_graph
from .parser import Triple


class RdfQueryError(ValueError):
    """Invalid, unsupported or non-subset graph selection."""


# Adapter boundary to RDFLib's translated algebra. Deny unknown operators
# rather than attempting to recognize SPARQL through textual keywords.
_LOCAL_OPERATORS = frozenset({
    "ConstructQuery", "Project", "BGP", "Join", "LeftJoin", "Union",
    "Minus", "Filter", "Slice", "Distinct", "Reduced", "OrderBy",
    "OrderCondition", "Extend", "ToMultiSet", "values", "TrueFilter",
    "RelationalExpression", "ConditionalAndExpression",
    "ConditionalOrExpression", "UnaryNot",
    "Builtin_BOUND", "Builtin_isIRI", "Builtin_isURI", "Builtin_isBLANK",
    "Builtin_isLITERAL", "Builtin_isNUMERIC", "Builtin_STR",
    "Builtin_LANG", "Builtin_DATATYPE", "Builtin_LANGMATCHES",
    "Builtin_sameTerm", "Builtin_REGEX", "Builtin_CONTAINS",
    "Builtin_STRSTARTS", "Builtin_STRENDS",
})


def _check_algebra(value: Any) -> None:
    """Reject dataset loading, federation, custom calls and unknown operators.

    Walk all nested algebra values, including expressions and subqueries.
    RDFLib owns parsing and evaluation; this check is a supported-capability
    boundary, not an alternative SPARQL grammar (RDF-Q01).
    """
    if isinstance(value, CompValue) and value.name not in _LOCAL_OPERATORS:
        raise RdfQueryError(f"Unsupported SPARQL operator: {value.name}")
    if isinstance(value, Mapping):
        for item in value.values():
            _check_algebra(item)
    elif isinstance(value, (tuple, list, set, frozenset)):
        for item in value:
            _check_algebra(item)


def select_triples(triples: Iterable[Triple], query: str) -> frozenset[Triple]:
    """Evaluate an explicitly local CONSTRUCT over supplied RDF triples.

    Args:
        triples: Original local assertions; no knowledge is loaded.
        query: SPARQL CONSTRUCT in the supported local fragment.
    Returns:
        Immutable subset of the input assertions, retaining RDF term identity.
    Raises:
        RdfQueryError: Invalid syntax, unsupported algebra, failed evaluation,
            or a constructed triple not present in the input.
    Notes:
        SELECT/ASK/DESCRIBE/UPDATE, SERVICE, FROM, GRAPH, custom functions
        and operators outside the declared fragment are not accepted.
        The input is not modified and no reasoning is performed.
    """
    if not isinstance(query, str) or not query.strip():
        raise RdfQueryError("Expected a non-empty local CONSTRUCT query")
    try:
        prepared = prepareQuery(query)
    except Exception as exc:
        raise RdfQueryError(f"Invalid SPARQL query: {exc}") from exc
    algebra = prepared.algebra
    if algebra.name != "ConstructQuery":
        raise RdfQueryError("Only CONSTRUCT graph queries are supported")
    if algebra.get("datasetClause"):
        raise RdfQueryError("External dataset clauses are not supported")
    _check_algebra(algebra)
    original = frozenset(triples)
    try:
        result = materialize_graph(original).query(
            prepared, use_store_provided=False,
        )
        if result.type != "CONSTRUCT" or result.graph is None:
            raise RdfQueryError("Expected a constructed RDF graph")
        selected = frozenset(result.graph)
    except RdfQueryError:
        raise
    except Exception as exc:
        raise RdfQueryError(f"Local RDF query failed: {exc}") from exc
    if not selected <= original:
        raise RdfQueryError("CONSTRUCT generated triples outside the input graph")
    return selected
