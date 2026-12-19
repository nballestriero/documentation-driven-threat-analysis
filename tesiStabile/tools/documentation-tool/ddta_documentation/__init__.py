"""Public API for DDTA documentation contracts, index and validation."""
from .document import acquire_document, acquire_document_file
from .document_models import DocumentRecord, MetadataBlock, MetadataProblem
from .index import build_document_index, build_document_index_from_files
from .index_models import (
    CategoryEvidence, DocumentIndex, DocumentRelation, DocumentSourceFailure,
    IdentifierOccurrence, IdentifierResolution, RelationKind, ResolutionStatus,
    SourceFailureKind,
)
from .schema import generation_domain, load_schema_document, load_schema_file
from .schema_models import (
    CommonSchema, DocumentSchemaError, DocumentSchemaSnapshot,
    DocumentTypeSchema, GeneratedIdentity, IdentityGenerationGroup,
    IdentityGenerationSchema, IdentitySchema,
    MetadataField, NatureMode, NatureSchema, OntologySchema, ParentSchema,
    PerspectiveSchema, ProjectDocumentSchema,
    SchemaOrigin, SectionsSchema, VerificationSchema,
)

from .structure import validate_document_structure
from .structure_project import validate_project_structure
from .structure_diagnostics import classify_structure_findings
from .structure_models import (
    ProjectStructureResult, StructureScope, StructureCheckResult,
    StructureEvidence, StructureFinding,
    StructureStatus, StructureValidationResult,
)

from .relations import (
    check_reference_constraints, resolve_document_references,
)
from .relation_cycles import find_hierarchy_cycles
from .relation_validation import validate_project_relations
from .relation_diagnostics import classify_relation_findings
from .relation_models import (
    HierarchyCycle, ProjectRelationsResult, RelationEvidence,
    RelationEvidenceRole, RelationFinding, RelationValidationStatus,
    ReferenceResolution, ReferenceResolutionResult, ReferenceScope,
    ReferenceStatus, ReferenceConstraintCheck, RelationConstraintStatus,
)

from .navigation import build_document_navigation, walk_documents
from .navigation_models import (
    DocumentNavigation, NavigationDirection, NavigationResult, NavigationVisit,
)

from .selection import select_documents
from .selection_models import (
    DocumentSelection, DocumentSelectionItem, SelectionContribution,
    SelectionExclusion,
)

from .nature import resolve_document_natures
from .nature_models import (
    DocumentNatureSnapshot, NatureResolution, NatureStatus,
    NatureUnresolvedReason,
)

from .perspective import apply_document_perspective
from .perspective_models import (
    ContextContribution, DocumentPerspective, PerspectiveExclusion,
    PerspectiveItem, PerspectiveRole,
)

from .identifiers import suggest_identifiers
from .identifier_models import (
    IdentifierOccupancy, IdentifierProposal, IdentifierSuggestion,
    OccupancyKind, SuggestionScope, SuggestionStatus,
)

from .generation import generate_document, generate_project_document
from .generation_models import DocumentDraft, DocumentGenerationError
from .metadata_rules import MetadataViolation

from .turtle_context import compose_document_context, compose_project_context
from .turtle_context_models import (
    ContextRole, ContextSource, ContextStatus, TripleOrigin, TurtleContext,
)

from .turtle_view import TurtleView, export_turtle_view, select_turtle_view

__all__ = [
    "TurtleView", "select_turtle_view", "export_turtle_view",
    "compose_document_context", "compose_project_context", "TurtleContext",
    "ContextRole", "ContextSource", "ContextStatus", "TripleOrigin",
    "generate_document", "generate_project_document", "DocumentDraft",
    "DocumentGenerationError", "MetadataViolation",
    "suggest_identifiers", "IdentifierOccupancy", "IdentifierProposal",
    "IdentifierSuggestion", "OccupancyKind", "SuggestionScope",
    "SuggestionStatus",
    "generation_domain", "GeneratedIdentity", "IdentityGenerationGroup",
    "IdentityGenerationSchema",
    "apply_document_perspective", "ContextContribution", "DocumentPerspective",
    "PerspectiveExclusion", "PerspectiveItem", "PerspectiveRole",
    "resolve_document_natures", "DocumentNatureSnapshot", "NatureResolution",
    "NatureStatus", "NatureUnresolvedReason",
    "NatureMode", "NatureSchema", "PerspectiveSchema",
    "select_documents", "DocumentSelection", "DocumentSelectionItem",
    "SelectionContribution", "SelectionExclusion",
    "build_document_navigation", "walk_documents", "DocumentNavigation",
    "NavigationDirection", "NavigationResult", "NavigationVisit",
    "find_hierarchy_cycles", "HierarchyCycle", "validate_project_relations",
    "ProjectRelationsResult", "RelationValidationStatus", "RelationFinding",
    "RelationEvidence", "RelationEvidenceRole", "classify_relation_findings",
    "check_reference_constraints", "ReferenceConstraintCheck",
    "RelationConstraintStatus",
    "resolve_document_references", "ReferenceResolution",
    "ReferenceResolutionResult", "ReferenceScope", "ReferenceStatus",
    "validate_document_structure", "StructureCheckResult",
    "validate_project_structure", "ProjectStructureResult",
    "StructureScope", "classify_structure_findings",
    "StructureEvidence", "StructureFinding", "StructureStatus",
    "StructureValidationResult",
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

from .context_selection import (
    ContextSelection, ContextStatus, DocumentTree, DocumentTreeNode, TreeStatus,
    build_document_tree, select_default_context, select_tree_documents,
)

__all__ += [
    "ContextSelection", "ContextStatus", "DocumentTree", "DocumentTreeNode",
    "TreeStatus", "build_document_tree", "select_default_context",
    "select_tree_documents",
]

from .text_view import TextDocument, TextSection, compose_document_text

__all__ += ["TextDocument", "TextSection", "compose_document_text"]
