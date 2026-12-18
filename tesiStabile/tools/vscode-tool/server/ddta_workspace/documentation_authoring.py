"""Read-only authoring requests over the current shared documentary index."""
from __future__ import annotations

from typing import Any, TYPE_CHECKING
from uuid import uuid4

from .documentation_workspace import (
    DocumentationSnapshot, DocumentationWorkspace,
)
from .workspace import Snapshot
from .documentation_candidates import reference_candidates

if TYPE_CHECKING:
    from ddta_documentation import DocumentTypeSchema


def _sections(contract: Any) -> dict:
    """Expose declared choices without constructing a separate template."""
    return {
        "requiredSections": list(contract.sections.required),
        "optionalSections": list(contract.sections.optional),
        "additionalSections": contract.sections.additional_sections,
        "turtleAllowed": contract.ontology.allowed,
        "turtleRequired": contract.ontology.required,
    }


def _category(contract: DocumentTypeSchema) -> dict:
    """Project the effective contract, including inherited metadata."""
    return {
        "category": contract.category,
        "directory": contract.identity.directory,
        "filename": contract.identity.filename,
        "identifierPattern": contract.identity.pattern.pattern,
        "fields": [
            {"name": name, "type": field.type, "required": field.required,
             "allowedValues": (list(field.allowed_values)
                               if field.allowed_values is not None else None),
             "uniqueItems": field.unique_items}
            for name, field in contract.metadata.items()
        ],
        "parentCategories": list(contract.parent.categories),
        **_sections(contract),
    }


class DocumentationAuthoring:
    """Expose native authoring services without writing files or reserving IDs.

    Requests are served by the single-writer LSP coordinator. A session
    token identifies one exact documentary capture, not just its numeric
    Workspace revision or normative language version.
    """

    def __init__(self, workspace: DocumentationWorkspace) -> None:
        self.workspace = workspace
        self._capture: DocumentationSnapshot | None = None
        self._token: str | None = None

    def _current(self, snapshot: Snapshot) -> DocumentationSnapshot:
        """Acquire the current revision; invalidate all previous choices on failure."""
        try:
            captured = self.workspace.capture(snapshot)
        except Exception:
            self._capture = None
            self._token = None
            raise
        if captured is None:
            self._capture = None
            self._token = None
            raise ValueError("Document methodology is not enabled for this project.")
        if captured is not self._capture:
            self._capture = captured
            self._token = uuid4().hex
        return captured

    def _require_token(self, params: dict) -> None:
        """Reject choices made against an obsolete source or guide revision."""
        if params.get("token") != self._token:
            raise ValueError("Document authoring context changed; restart selection.")

    def context(self, snapshot: Snapshot) -> dict:
        """Return the category catalogue and special-document contract."""
        captured = self._current(snapshot)
        schema = captured.index.schema
        return {
            "token": self._token, "revision": captured.workspace.revision,
            "schemaVersion": schema.version, "scope": captured.scope,
            "categories": [_category(c) for c in schema.categories.values()],
            "projectDocument": {
                "filename": schema.project_document.filename,
                "observed": any(r.project_document_name
                                for r in captured.index.documents),
                **_sections(schema.project_document),
            },
        }

    def choices(self, snapshot: Snapshot, params: dict) -> dict:
        """Offer native identifier proposals and observed reference choices."""
        captured = self._current(snapshot)
        self._require_token(params)
        if set(params) - {"token", "category", "identifier"}:
            raise ValueError("Unknown authoring choice parameters.")
        from ddta_documentation import suggest_identifiers

        index = captured.index
        contract = index.schema.categories[params["category"]]
        identifier = params.get("identifier")
        if identifier is not None and not isinstance(identifier, str):
            raise ValueError("Expected a written identifier.")
        suggestions = suggest_identifiers(
            index, contract.category, scope=captured.scope,
        )
        return {
            "token": self._token,
            "scope": captured.scope,
            "identifierStatus": suggestions.status,
            "proposals": [
                {"identifier": p.identifier, "variant": p.variant,
                 "projectPath": p.project_path,
                 "incomingReferences": [
                     {"projectPath": r.source.project_path, "kind": r.kind}
                     for r in p.incoming_references
                 ]}
                for p in suggestions.proposals
            ],
            "referenceCandidates": {
                name: reference_candidates(index, contract, name, identifier)
                for name, spec in contract.metadata.items()
                if spec.type in ("documentReference", "documentReferenceList")
            },
        }

    def draft(self, snapshot: Snapshot, params: dict) -> dict:
        """Create an in-memory draft from explicit input and current contract.

        This request does not reserve a proposed identifier, certify the
        relationship graph, discover disk conflicts or create any source.
        A consumer must independently verify physical availability before
        requesting an explicit write.
        """
        captured = self._current(snapshot)
        self._require_token(params)
        from ddta_documentation import (
            generate_document, generate_project_document, suggest_identifiers,
        )

        index = captured.index
        kind = params.get("kind")
        if kind == "ordinary":
            if set(params) - {
                "token", "kind", "category", "metadata", "optionalSections",
                "additionalSections", "includeTurtle",
            }:
                raise ValueError("Unknown ordinary document draft parameters.")
            draft = generate_document(
                index.schema, params["category"], metadata=params["metadata"],
                optional_sections=params.get("optionalSections", ()),
                additional_sections=params.get("additionalSections", ()),
                include_turtle=params.get("includeTurtle"),
            )
        elif kind == "project":
            if set(params) - {"token", "kind", "title", "sections"}:
                raise ValueError("Unknown project document draft parameters.")
            draft = generate_project_document(
                index.schema, title=params["title"],
                sections=params.get("sections", ()),
            )
        else:
            raise ValueError("Expected ordinary or project document kind.")

        # New-document drafts may not compete with observations already
        # acquired. This is a conservative authoring guard, not a validator.
        identifier = draft.identifier
        if identifier is not None:
            contract = index.schema.categories[draft.category]
            key = contract.identity.sequence_key(identifier)
            occupancy = suggest_identifiers(
                index, contract.category, scope=captured.scope,
            ).occupancy
            if (any(i.casefold() == identifier.casefold()
                    for i in index.by_identifier)
                    or index.find_sequence_occurrences(contract.category, key)
                    or any(item.sequence_key == key for item in occupancy)):
                raise ValueError("Identifier or category sequence already observed.")
        if any(path.casefold() == draft.project_path.casefold()
               for path in (*index.by_path, *index.excluded_paths)):
            raise ValueError("Document path already observed.")
        return {
            "token": self._token, "scope": captured.scope,
            "category": draft.category, "identifier": identifier,
            "projectPath": draft.project_path, "markdown": draft.markdown,
            "physicalAvailabilityChecked": False,
        }
