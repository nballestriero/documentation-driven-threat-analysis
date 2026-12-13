"""Versioned virtual Turtle documents for a subordinate LSP (VS-EXT-01/04)."""
from dataclasses import dataclass, field
from pathlib import Path
import shutil
from typing import Any
from uuid import uuid4

from rdflib import Graph

from .document_regions import TurtleRegion
from .external_client import ExternalLanguageClient
from .positions import offset, position


@dataclass
class VirtualDocument:
    """External URI and its current mapping to an original document snapshot."""

    path: Path
    uri: str
    region: TurtleRegion
    original: str
    source_version: int
    version: int = 1
    reported_version: int | None = None
    diagnostics: list[dict] = field(default_factory=list)

    def map_range(self, value: dict) -> dict:
        """Convert a virtual LSP range to the original source's UTF-16 range."""
        start = offset(self.region.text, value['start'])
        end = offset(self.region.text, value['end'])
        if end < start:
            raise ValueError('Reversed external range')
        return {'start': position(self.original, self.region.original(start)),
                'end': position(self.original, self.region.original(end))}


class SyntaxAdapter:
    """Own one local Turtle server, with no direct registration in the editor.

    Args:
        command: Standalone server executable and optional arguments.
        root: New disposable external workspace, outside all source trees.
        schema: Captured active OWL graph, or explicit standalone source path.
        timeout: Bounded external request wait in seconds.

    Notes:
        Only selected, open documents are mirrored. Each Markdown region has
        a distinct virtual URI. Versioned push diagnostics are accepted only
        for that exact virtual revision; no semantic diagnostic or command
        is forwarded from the external service. References and inference are
        still governed by the DDTA index, not by the virtual workspace.
    """

    def __init__(self, command: list[str], root: Path, schema: Path | Graph,
                 timeout: float = 3.0) -> None:
        """Prepare the isolated external Turtle service workspace.

        Args:
            command: External language-server argument vector.
            root: New directory for its virtual documents and schema.
            schema: Graph or Turtle file supplied to the external service.
            timeout: Request timeout in seconds after initialization.
        Raises:
            OSError: Workspace creation, schema copy or process startup fails.
            ValueError: Unsupported server identity or missing capability.
        Notes:
            VS-EXT-01/04: validate the supported external server and close
            its client on initialization failure. DDTA retains semantic
            authority independently of external syntax assistance.
        """
        root.mkdir(parents=True, exist_ok=False)
        self.root = root.resolve()
        if isinstance(schema, Graph):
            schema.serialize(destination=root / 'core.ttl', format='turtle')
        else:
            shutil.copy2(schema, root / 'core.ttl')
        self.client = ExternalLanguageClient(command, root, timeout=20.0)
        self.documents: dict[Path, list[VirtualDocument]] = {}
        self.by_uri: dict[str, VirtualDocument] = {}
        try:
            result = self.client.initialize()
            self.client.timeout = timeout
            self.info = result.get('serverInfo', {})
            if self.info.get('name') != 'turtle-lsp' or self.info.get('version') != '0.24.0':
                raise ValueError(f'Unexpected Turtle server: {self.info}')
            if 'completionProvider' not in result['capabilities']:
                raise ValueError('External completion capability absent')
        except BaseException:
            self.client.close()
            raise

    def sync(self, path: Path, text: str, version: int,
             regions: tuple[TurtleRegion, ...]) -> None:
        """Mirror one source revision, preserving stable active block identities.

        Notes:
            A removed block's URI is retired, so late notifications cannot
            be confused with a newly inserted block of the same ordinal.
        """
        current = self.documents.setdefault(path, [])
        while len(current) > len(regions):
            self._retire(current.pop())
        for number, region in enumerate(regions):
            if number >= len(current):
                uri = (self.root / (uuid4().hex + '.ttl')).as_uri()
                document = VirtualDocument(path, uri, region, text, version)
                self.client.open(uri, region.text)
                current.append(document)
                self.by_uri[uri] = document
            else:
                document = current[number]
                if document.source_version == version and document.original == text:
                    continue
                if document.region.text != region.text:
                    document.version += 1
                    self.client.change(document.uri, document.region.text,
                                       region.text, document.version)
                    document.diagnostics = []
                    document.reported_version = None
                document.region = region
                document.original = text
                document.source_version = version

    def _retire(self, document: VirtualDocument) -> None:
        """Discard all state for a closed virtual document."""
        self.by_uri.pop(document.uri, None)
        self.client.notify('textDocument/didClose', {'textDocument': {'uri': document.uri}})

    def close_document(self, path: Path) -> None:
        """Close all virtual regions of the original source."""
        for document in self.documents.pop(path, []):
            self._retire(document)

    def complete(self, path: Path, region: TurtleRegion, at: int) -> Any:
        """Ask the external service for candidates in the current virtual region."""
        document = next((doc for doc in self.documents.get(path, [])
                         if doc.region == region), None)
        if document is None:
            return None
        return self.client.request('textDocument/completion', {
            'textDocument': {'uri': document.uri},
            'position': position(region.text, at),
            'context': {'triggerKind': 1}})

    def poll(self) -> bool:
        """Consume versioned syntax diagnostics and report whether state changed."""
        changed = False
        for message in self.client.drain_notifications():
            if message.get('method') != 'textDocument/publishDiagnostics':
                continue
            params = message.get('params', {})
            document = self.by_uri.get(params.get('uri'))
            if document is None or params.get('version') != document.version:
                # No version is not evidence that the finding is current.
                continue
            diagnostics = []
            for item in params.get('diagnostics', []):
                if item.get('code') != 'syntax' or item.get('source') != 'turtle':
                    continue
                try:
                    document.map_range(item['range'])
                except (KeyError, TypeError, ValueError):
                    continue
                diagnostics.append({key: item[key] for key in (
                    'range', 'severity', 'code', 'message', 'source') if key in item})
            if (document.diagnostics != diagnostics or
                    document.reported_version != document.version):
                document.diagnostics = diagnostics
                document.reported_version = document.version
                changed = True
        return changed

    def diagnostics(self, path: Path, version: int | None) -> list[dict]:
        """Map only current syntax findings to the original document."""
        return [{**item, 'range': doc.map_range(item['range'])}
                for doc in self.documents.get(path, []) if doc.source_version == version
                for item in doc.diagnostics]

    def status(self, path: Path, version: int | None) -> list[dict]:
        """Expose acknowledgment of each source revision, including empty results."""
        return [{'sourceVersion': doc.source_version,
                 'virtualVersion': doc.version,
                 'reportedVersion': doc.reported_version,
                 'current': doc.source_version == version and doc.reported_version == doc.version,
                 'syntaxCount': len(doc.diagnostics)}
                for doc in self.documents.get(path, [])]

    def close(self) -> None:
        """Reap the subordinate process and discard its virtual documents."""
        self.client.close()
        self.documents.clear()
        self.by_uri.clear()
