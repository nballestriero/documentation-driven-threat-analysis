"""Public API for DDTA schema, document acquisition and project index."""
from .document import acquire_document, acquire_document_file
from .document_models import DocumentRecord, MetadataBlock, MetadataProblem
from .index import build_document_index, build_document_index_from_files
from .index_models import (
    CategoryEvidence, DocumentIndex, DocumentRelation, DocumentSourceFailure,
    IdentifierOccurrence, IdentifierResolution, RelationKind, ResolutionStatus,
    SourceFailureKind,
)
from .schema import load_schema_document, load_schema_file
from .schema_models import (
    CommonSchema, DocumentSchemaError, DocumentSchemaSnapshot,
    DocumentTypeSchema, IdentitySchema,
    MetadataField, OntologySchema, ParentSchema, ProjectDocumentSchema,
    SchemaOrigin, SectionsSchema, VerificationSchema,
)

__all__ = [
    'DocumentIndex', 'DocumentRelation', 'DocumentSourceFailure',
    'IdentifierOccurrence', 'IdentifierResolution', 'RelationKind',
    'CategoryEvidence', 'ResolutionStatus', 'SourceFailureKind',
    'build_document_index', 'build_document_index_from_files',
    'DocumentRecord', 'MetadataBlock', 'MetadataProblem',
    'acquire_document', 'acquire_document_file',
    'CommonSchema', 'DocumentSchemaError', 'DocumentSchemaSnapshot',
    'DocumentTypeSchema', 'IdentitySchema', 'MetadataField', 'OntologySchema',
    'ParentSchema', 'ProjectDocumentSchema', 'SchemaOrigin', 'SectionsSchema',
    'VerificationSchema', 'load_schema_document', 'load_schema_file',
]
