"""Adapter from one Workspace revision to documentary services (VS-DOCS-01–05)."""
from __future__ import annotations

from dataclasses import dataclass
import sys
from types import MappingProxyType
from typing import TYPE_CHECKING, Mapping

from ddta_rdf import RdfSource
from .workspace import ProjectConfig, Snapshot

if TYPE_CHECKING:
    from ddta_documentation import DocumentIndex, DocumentSchemaSnapshot
    from ddta_documentation import ReferenceScope


class DocumentationWorkspaceError(ValueError):
    """The documentary service cannot provide a current coherent capture."""


@dataclass(frozen=True, slots=True)
class DocumentationSnapshot:
    """One documentary index and its original shared RDF/source revision."""

    workspace: Snapshot
    index: DocumentIndex
    scope: ReferenceScope
    rdf_sources: Mapping[str, RdfSource]
    unavailable_rdf_paths: tuple[str, ...]


class DocumentationWorkspace:
    """Single-writer, explicitly enabled documentary adapter for the server.

    This adapter neither discovers project documents nor validates them.
    The project source index owns acquisition; the documentation service
    owns contracts, categories and identity resolution. The caller retains
    one immutable result for each operation or job.
    """

    def __init__(self, config: ProjectConfig) -> None:
        """Retain configuration without loading a guide or specialist package."""
        if config.documentation_scope not in (None, "complete", "partial"):
            raise ValueError("Invalid documentary scope")
        self.config = config
        self.guide = (config.framework_root / "tools/documentation-tool/docs"
                      / "DDTA_DOCUMENTATION.md")
        self._schema_bytes: bytes | None = None
        self._schema: DocumentSchemaSnapshot | None = None
        self._snapshot: DocumentationSnapshot | None = None

    @property
    def enabled(self) -> bool:
        """Report explicit activation independently of acquisition success."""
        return self.config.documentation_scope is not None

    def _schema_for_capture(self) -> DocumentSchemaSnapshot:
        """Read the canonical guide and reuse only its exact verified revision.

        Import roots follow the existing configured-framework convention.
        The server runs one project/framework per process. No specialist
        package is imported for projects that do not activate documentation.
        """
        for name in ("diagnostic-tool", "documentation-tool"):
            root = self.config.framework_root / "tools" / name
            if not root.is_dir():
                raise DocumentationWorkspaceError(
                    f"Missing documentation runtime root: {root}"
                )
            if str(root) not in sys.path:
                sys.path.insert(0, str(root))
        from ddta_documentation import load_schema_document
        from ddta_markdown import parse_text

        data = self.guide.read_bytes()
        if self._schema is not None and data == self._schema_bytes:
            return self._schema
        schema = load_schema_document(
            parse_text(data.decode("utf-8"), source_id=str(self.guide))
        )
        self._schema, self._schema_bytes = schema, data
        return schema

    def capture(self, snapshot: Snapshot) -> DocumentationSnapshot | None:
        """Build a documentary index from already acquired model Markdown.

        Args:
            snapshot: The exact immutable Workspace source revision.
        Returns:
            None if disabled, otherwise a current documentary capture.
        Raises:
            DocumentationWorkspaceError: Current guide or shared acquisition
                cannot be used; no last-known-good index is substituted.
        Notes:
            Captured RDF includes non-documentary model TTL/Markdown so that
            future composition can select the desired mode. Knowledge sources
            never enter the documentary index or project RDF map.
            A Turtle syntax error does not invalidate its Markdown snapshot.
        """
        if not self.enabled:
            return None
        try:
            schema = self._schema_for_capture()
            previous = self._snapshot
            if (previous is not None and previous.index.schema is schema
                    and previous.workspace.revision == snapshot.revision
                    and len(previous.workspace.documents) == len(snapshot.documents)
                    and all(a is b for a, b in zip(previous.workspace.documents,
                                                   snapshot.documents))):
                return previous
            from ddta_documentation import build_document_index

            markdown = []
            rdf_sources = {}
            unavailable = []
            seen = set()
            for item in snapshot.documents:
                if item.role != "model":
                    continue
                logical = item.path.relative_to(self.config.root).as_posix()
                if logical in seen:
                    raise DocumentationWorkspaceError(
                        f"Duplicate shared source path: {logical}"
                    )
                seen.add(logical)
                rdf = item.rdf_source
                if rdf is not None:
                    if rdf.path != item.path or rdf.text != item.text:
                        raise DocumentationWorkspaceError(
                            f"Inconsistent shared RDF source: {logical}"
                        )
                    rdf_sources[logical] = rdf
                else:
                    unavailable.append(logical)
                if item.path.suffix.lower() == ".md":
                    if rdf is None or rdf.markdown is None:
                        # Missing Markdown is not a nonexistent document or
                        # a known I/O failure. Refuse rather than invent evidence.
                        raise DocumentationWorkspaceError(
                            f"Shared Markdown snapshot unavailable: {logical}"
                        )
                    if rdf.markdown.source != item.text:
                        raise DocumentationWorkspaceError(
                            f"Inconsistent shared Markdown source: {logical}"
                        )
                    markdown.append((logical, rdf.markdown))
            index = build_document_index(schema, markdown)
            scope = self.config.documentation_scope
            assert scope is not None
            result = DocumentationSnapshot(
                snapshot, index, scope, MappingProxyType(rdf_sources),
                tuple(sorted(unavailable)),
            )
        except (OSError, ValueError, ImportError) as exc:
            self._snapshot = None
            raise DocumentationWorkspaceError(str(exc)) from exc
        self._snapshot = result
        return result

    def status(self, snapshot: Snapshot) -> dict[str, object]:
        """Project status without leaking stale index or changing engines."""
        try:
            captured = self.capture(snapshot)
        except DocumentationWorkspaceError as exc:
            return {"enabled": True, "status": "unavailable",
                    "revision": snapshot.revision, "error": str(exc)}
        if captured is None:
            return {"enabled": False, "status": "disabled",
                    "revision": snapshot.revision}
        return self.describe(captured)

    @staticmethod
    def describe(captured: DocumentationSnapshot) -> dict[str, object]:
        """Describe exactly one capture without rereading the guide."""
        return {
            "enabled": True, "status": "ready",
            "revision": captured.workspace.revision,
            "scope": captured.scope,
            "schemaVersion": captured.index.schema.version,
            "documents": len(captured.index.documents),
            "excluded": len(captured.index.excluded_paths),
            "unavailableRdfPaths": list(captured.unavailable_rdf_paths),
            "incompleteRdfPaths": sorted(
                path for path, source in captured.rdf_sources.items()
                if not source.complete
            ),
        }
