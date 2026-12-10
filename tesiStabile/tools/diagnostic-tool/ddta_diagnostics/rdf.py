"""Optional RDFLib bridge for common semantic evidence (DG-EVD-01/02)."""
from rdflib import BNode, Literal, URIRef
from rdflib.term import Identifier

from .evidence import RdfTerm


def rdf_term(term: Identifier) -> RdfTerm:
    """Serialize an RDFLib identifier without string-based IRI inference.

    Args:
        term: The captured URIRef, BNode or Literal from an RDF graph.

    Returns:
        The common term record preserving kind, value and literal metadata.

    Raises:
        ValueError: Unsupported RDFLib term.

    References:
        DG-EVD-01/02, KC-03/04.
    """
    if isinstance(term, URIRef):
        return {"kind": "iri", "value": str(term)}
    if isinstance(term, BNode):
        return {"kind": "blank", "value": str(term)}
    if isinstance(term, Literal):
        return {"kind": "literal", "value": str(term), "language": term.language,
                "datatype": str(term.datatype) if term.datatype is not None else None}
    raise ValueError("Unsupported RDF evidence term")
