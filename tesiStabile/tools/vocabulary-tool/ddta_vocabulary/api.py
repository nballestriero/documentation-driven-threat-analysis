"""Public ontology vocabulary API; no editor or SHACL dependency."""
from .ontology.registry import OntologySource, Registry, Term, load_vocabulary

__all__ = ['OntologySource', 'Registry', 'Term', 'load_vocabulary']
