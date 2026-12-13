"""Resolve document dependencies without changing the source index.

References: VS-CTX-01–03.
"""
from dataclasses import dataclass
from pathlib import Path

from .workspace import ProjectIndex, Snapshot
from .knowledge import KnowledgeContext, KnowledgeService


@dataclass(frozen=True)
class AnalysisContext:
    """Versioned selection with explicit coverage of the model sources."""

    snapshot: Snapshot
    scope: str
    documents: tuple[Path, ...]
    full_model: bool
    knowledge: KnowledgeContext | None = None
    knowledge_error: str | None = None
    catalog_dirty: bool = False  # Coordinator-only freshness, not worker input.


class ContextResolver:
    """Resolve scopes using indexed references, not filesystem scans."""

    def __init__(self, index: ProjectIndex,
                 knowledge: KnowledgeService | None = None) -> None:
        """Bind source indexing and normative knowledge acquisition.

        Args:
            index: Current project source index.
            knowledge: Shared knowledge service, or None to create one.
        Notes:
            VS-CTX-01/03: context selection reuses the index and knowledge
            service instead of rebuilding independent project graphs.
        """
        self.index = index
        self.knowledge = knowledge or KnowledgeService(index.config)

    def resolve(self, scope: str = "project",
                path: Path | None = None) -> AnalysisContext:
        """Select a local, connected, or global context.

        Args:
            scope: local, contextual or project.
            path: Selected model document for non-global scopes.

        Returns:
            Immutable snapshot and selected document paths. Knowledge sources
            are retained in every scope.

        Raises:
            ValueError: Invalid scope or missing model document.

        Notes:
            Connectivity is not proof of semantic completeness. A consumer
            requiring global evidence must explicitly request project scope.
        """
        snapshot = self.index.snapshot()
        model = {doc.path for doc in snapshot.documents if doc.role == "model"}
        if scope == "project":
            selected = model
        elif scope in {"local", "contextual"}:
            if path is None or path.resolve() not in model:
                raise ValueError("A selected model document is required")
            selected = {path.resolve()}
            if scope == "contextual":
                pending = list(selected)
                # Visit each document once, including cycles and reverse links.
                while pending:
                    new = set(self.index.related_documents(pending.pop())) - selected
                    new &= model
                    selected.update(new)
                    pending.extend(new)
        else:
            raise ValueError(f"Unknown scope: {scope}")
        documents = tuple(doc for doc in snapshot.documents
                          if doc.role == "knowledge" or doc.path in selected)
        knowledge = self.knowledge.refresh(snapshot)
        return AnalysisContext(Snapshot(snapshot.revision, documents), scope,
                               tuple(sorted(selected)), selected == model,
                               knowledge, self.knowledge.error)
