"""Minimal stdio LSP transport for DDTA services (VS-ARCH-02, VS-DOC-01–03)."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
import json
import re
from pathlib import Path
from queue import Queue, Empty
import sys
from threading import Thread
from time import monotonic
from urllib.parse import urlparse
from urllib.request import url2pathname
from typing import Any, BinaryIO
from uuid import uuid4

from rdflib import Graph, URIRef

from .analysis import EngineManager, EngineRequest, load_profile
from .assistance import coordinate, syntax_items
from .context import AnalysisContext, ContextResolver
from .knowledge import KnowledgeService
from .editing import EditingService, cursor_context
from .reports import write_report
from .document_regions import region_at
from .positions import offset, position
from .syntax_adapter import SyntaxAdapter
from .source_locator import locate
from .visualization import WorkspaceVisualization
from .workspace import ProjectConfig, ProjectIndex
from .documentation_workspace import DocumentationWorkspace, DocumentationWorkspaceError
from .documentation_diagnostics import DocumentationDiagnostics, publication_messages
from .diagnostic_projection import lsp_severity
from .documentation_authoring import DocumentationAuthoring
from .documentation_completion import DocumentationCompletion
from .documentation_views import DocumentationViews
from .document_creation import DocumentCreation


def file_path(uri: str) -> Path:
    """Resolve a local file URI, including Windows drive letters."""
    parsed = urlparse(uri)
    if parsed.scheme != 'file' or parsed.netloc not in ('', 'localhost'):
        raise ValueError('Only local file URIs are supported')
    # VS Code serializes a drive colon as %3A. Older Windows URL decoders
    # recognize a drive only before percent-decoding the path. Normalize just
    # that delimiter, not the entire path (which may contain literal % escapes).
    uri_path = re.sub(r'^/([A-Za-z])%3[aA](?=/)', r'/\1:', parsed.path)
    return Path(url2pathname(uri_path)).resolve()


def receive(stream: BinaryIO) -> Any:
    """Read one Content-Length framed JSON-RPC value, or EOF.

    Args:
        stream: Binary protocol input, owned by the caller.
    Returns:
        Decoded JSON value, or None when no frame header is available.
    Raises:
        ValueError: Invalid framing, size or JSON.
        KeyError: Required Content-Length header is missing.
    Notes:
        The framing layer does not validate JSON-RPC method semantics.
    """
    headers = {}
    while True:
        line = stream.readline()
        if not line:
            return None
        if line == b'\r\n':
            break
        name, value = line.decode('ascii').split(':', 1)
        headers[name.lower()] = value.strip()
    size = int(headers['content-length'])
    if not 0 <= size <= 32 * 1024 * 1024:
        raise ValueError('Invalid message size')
    return json.loads(stream.read(size))


def send(message: dict) -> None:
    """Write protocol messages exclusively from the coordinator thread."""
    data = json.dumps({'jsonrpc': '2.0', **message}, ensure_ascii=False).encode('utf-8')
    sys.stdout.buffer.write(f'Content-Length: {len(data)}\r\n\r\n'.encode() + data)
    sys.stdout.buffer.flush()


class FrozenResolver:
    """Expose a captured context to the existing synchronous EngineManager."""

    def __init__(self, index: ProjectIndex, knowledge: KnowledgeService,
                 *, catalog_dirty: bool = False) -> None:
        """Capture the context for an analysis job before it is dispatched.

        Args:
            index: Project index at the coordinator's current revision.
            knowledge: Shared normative knowledge service.
            catalog_dirty: Whether inactive catalog sources changed.
        Notes:
            Subsequent resolve() calls return this captured context, not a
            new snapshot of buffers edited while the job runs.
        """
        self.index = index
        self.context = replace(
            ContextResolver(index, knowledge).resolve('project'),
            catalog_dirty=catalog_dirty)

    def resolve(self, scope: str = 'project',
                path: Path | None = None) -> AnalysisContext:
        """Return the captured context without reading live buffers.

        Args:
            scope: Accepted for compatibility with the resolver interface.
            path: Accepted for compatibility with the resolver interface.
        Returns:
            The context captured at construction; scope and path do not
            trigger a second selection.
        """
        return self.context


class Server:
    """Single-writer LSP coordinator; analysis runs off the message loop.

    Notes:
        Only one worker job is submitted at a time. Revision and generation
        checks discard outdated results. Semantic evidence is located against
        the current source index, with explicit document-level fallback.
    """

    def __init__(self, project: Path, output: Path,
                 trace: bool = False,
                 external_command: list[str] | None = None,
                 external_root: Path | None = None) -> None:
        """Initialize the project coordinator and its editing services.

        Args:
            project: Directory containing the DDTA project configuration.
            output: Destination used for analysis reports.
            trace: Enable diagnostic tracing of the coordinator.
            external_command: Optional external Turtle server argument vector.
            external_root: Dedicated external-server workspace when enabled.
        Raises:
            ValueError: Invalid configuration or missing external workspace.
        Notes:
            Establish initial source and knowledge revisions before handling
            requests. The coordinator owns worker scheduling and publication,
            not specialist recognition algorithms (VS-ARCH-02).
        """
        self.config = ProjectConfig.load(project)
        self.index = ProjectIndex(self.config)
        self.index.refresh()
        self.knowledge = KnowledgeService(self.config)
        self.visualization = WorkspaceVisualization(self.config.framework_root)
        self.knowledge.refresh(self.index.snapshot())
        self.documentation = DocumentationWorkspace(self.config)
        self.documentation_diagnostics = DocumentationDiagnostics(self.documentation)
        self.documentation_authoring = DocumentationAuthoring(self.documentation)
        self.documentation_completion = DocumentationCompletion(self.documentation)
        self.documentation_views = DocumentationViews(self.documentation)
        self.document_creation = DocumentCreation(self.documentation_authoring)
        self._documentation_messages = set()
        self.editing = EditingService(self.index, Graph())
        self.editing.set_knowledge(self.knowledge.current)
        self.catalog_dirty = False
        self.requests = load_profile(project / 'analysis-profile.yaml')
        self.output = output
        self.trace_enabled = trace
        self.external: SyntaxAdapter | None = None
        self.external_status = 'not-configured'
        self.external_error = None
        self.last_results: dict | None = None
        self.last_completion: dict | None = None
        self.external_command = external_command
        self.external_root = external_root.resolve() if external_root else None
        if external_command is not None:
            if self.external_root is None:
                raise ValueError('External workspace path required')
            if any(self.external_root.is_relative_to(root) for root in (
                self.config.root, self.config.framework_root
            )):
                raise ValueError('External workspace must be outside source trees')
            self._start_external()
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.future = None
        self.manual = None
        self.generation = 0
        self.due = float('inf')
        self.published = set()
        self.shutdown = False
        self.open_uris = {}

    def _start_external(self) -> None:
        """Supply the subordinate editor with the captured active OWL graph."""
        if self.external_command is None:
            return
        context = self.knowledge.current
        if context is None:
            self.external_status = 'unavailable'
            self.external_error = 'No valid ontology context'
            return
        try:
            self.external = SyntaxAdapter(
                self.external_command, self.external_root / ('server-' + uuid4().hex),
                context.ontology_graph())
            self.external_status = 'ready'
            self.external_error = None
        except Exception as exc:
            self.external = None
            self.external_status = 'unavailable'
            self.external_error = str(exc)

    def _refresh_knowledge(self, *, reload_ontology: bool = False,
                           reload_shapes: bool = False,
                           reload_patterns: bool = False,
                           reload_security: bool = False) -> bool:
        """Publish an atomic knowledge change, never reparsing on model edits.

        Returns:
            True if the version or error state changed (KC-02, KC-05).
        """
        before, old_error = self.knowledge.current, self.knowledge.error
        current = self.knowledge.refresh(self.index.snapshot(),
                                         reload_ontology=reload_ontology,
                                         reload_shapes=reload_shapes,
                                         reload_patterns=reload_patterns,
                                         reload_security=reload_security)
        changed = ((before.revision if before else None)
                   != (current.revision if current else None))
        if reload_ontology and self.knowledge.error is None:
            self.catalog_dirty = False
        if changed:
            self.editing.set_knowledge(current)
            if (self.external_command is not None and current is not None
                    and (before is None or before.vocabulary != current.vocabulary)):
                if self.external is not None:
                    try:
                        self.external.close()
                    except Exception as exc:
                        self.trace('external-close-error', error=str(exc))
                    self.external = None
                self._start_external()
                for path in self.open_uris:
                    self._sync_external(path)
        if self.knowledge.error != old_error and self.knowledge.error is not None:
            self.notify('window/logMessage', {'type': 1, 'message':
                'DDTA knowledge incomplete; last valid view retained: ' + self.knowledge.error})
        return changed or self.knowledge.error != old_error

    def notify(self, method: str, params: dict) -> None:
        """Send a server notification."""
        send({'method': method, 'params': params})

    def trace(self, event: str, **fields: object) -> None:
        """Log bounded metadata, never entire source buffers (VS-EDIT-03)."""
        if self.trace_enabled:
            self.notify('window/logMessage', {'type': 4, 'message':
                json.dumps({'event': event, **fields}, ensure_ascii=False)})

    def _external_failed(self, exc: Exception) -> None:
        """Expose failure and preserve internal parsing and semantic assistance."""
        adapter, self.external = self.external, None
        self.external_status = 'unavailable'
        self.external_error = str(exc)
        self.notify('window/logMessage', {'type': 1, 'message':
                    'External Turtle service unavailable: ' + self.external_error})
        if adapter is not None:
            try:
                adapter.close()
            except Exception as shutdown_error:
                self.trace('external-close-error', error=str(shutdown_error))

    def _sync_external(self, path: Path, closing: bool = False) -> None:
        """Synchronize only selected, open sources and their extracted regions."""
        if self.external is None:
            return
        try:
            if closing:
                self.external.close_document(path)
            else:
                doc = self.index.documents[path]
                if doc.version is not None:
                    self.external.sync(path, doc.text, doc.version, doc.regions)
        except Exception as exc:
            self._external_failed(exc)

    def publish(self, results: dict | None = None) -> None:
        """Aggregate parse and engine diagnostics without changing severity."""
        grouped = {p: [] for p in self.index.documents}
        anchor = {'start': {'line': 0, 'character': 0},
                  'end': {'line': 0, 'character': 0}}
        for path, doc in self.index.documents.items():
            syntax = self.external.diagnostics(path, doc.version) if self.external else []
            grouped[path].extend(syntax)
            if doc.error and not any(item.get('severity', 1) == 1 for item in syntax):
                # VS-DOC-03 / VS-EDIT-03: use only the parser location
                # captured with this document revision; preserve fallback.
                interval = anchor
                message = 'Turtle document cannot be parsed; semantic analysis is incomplete.'
                issue = doc.parse_issue
                if issue is not None:
                    start, end = issue.span
                    if 0 <= start <= end <= len(doc.text):
                        interval = {'start': position(doc.text, start),
                                    'end': position(doc.text, end)}
                        message += ' ' + issue.reason
                grouped[path].append({'range': interval, 'severity': 1,
                    'source': 'DDTA Turtle', 'code': 'DDTA-PARSE',
                    'message': message})
        # Do not resolve old engine evidence against a new source revision.
        if results is not None:
            current = self.knowledge.current
            if (results.get('revision') != self.index.revision
                    or self.knowledge.error is not None or current is None
                    or results.get('knowledgeRevision') != current.revision):
                results = None
        for engine in (results or {}).get('engines', []):
            if engine['status'] != 'completed':
                continue
            for record in engine.get('findings', []):
                finding = record['diagnostic']
                context_resource = record.get('contextResource')
                context_paths_for_finding = (self.index.locations(URIRef(context_resource))
                                             if context_resource else ())
                base = {'source': 'DDTA ' + engine['id'], 'code': finding['code'],
                        'severity': lsp_severity(finding['severity']),
                        'data': finding}
                evidence = finding.get('semanticEvidence')
                locations = (locate(self.index, evidence, revision=results["revision"])
                             if isinstance(evidence, list) else [])
                primary = [loc for loc in locations if loc.role == 'primary']
                emitted = set()
                for loc in primary:
                    key = (loc.path, loc.span)
                    if key in emitted:
                        continue
                    emitted.add(key)
                    related = []
                    seen = {key}
                    for other in locations:
                        other_key = (other.path, other.span)
                        if other_key in seen:
                            continue
                        seen.add(other_key)
                        related.append({'location': {'uri': self.open_uris.get(other.path, other.path.as_uri()),
                                                     'range': other.range(self.index)},
                                        'message': other.description or
                                        ('Reference context' if other.role == 'context' else 'Related evidence')})
                    message = finding['message']
                    if loc.description:
                        message += ': ' + loc.description
                    if loc.precision == 'document':
                        message = '[Document-level] ' + message
                    grouped[loc.path].append({**base, 'range': loc.range(self.index),
                                              'message': message, 'relatedInformation': related})
                if primary:
                    continue
                # Explicit evidence that cannot be located must not be
                # silently attributed to an unrelated project declaration.
                # The analysis report still contains the original finding.
                if evidence:
                    self.trace('semantic-location-unresolved', code=finding['code'])
                    context_paths = context_paths_for_finding
                    for path in context_paths:
                        if path in grouped and self.index.documents[path].role == 'model':
                            grouped[path].append({**base, 'range': anchor,
                                'message': '[Unlocated evidence; analysis context] ' + finding['message']})
                    continue
                subject = finding.get('subject')
                paths = (self.index.locations(URIRef(subject))
                         if isinstance(subject, str) and subject else context_paths_for_finding)
                paths = [p for p in paths if p in grouped and self.index.documents[p].role == 'model']
                if not paths:
                    paths = [p for p in context_paths_for_finding if p in grouped]
                if not paths:
                    self.trace('semantic-location-unresolved', code=finding['code'])
                for path in paths:
                    grouped[path].append({**base, 'range': anchor,
                        'message': '[Document-level] ' + finding['message']})
        # Documentary validation is independent of semantic RDF completeness
        # and shares the same versioned publication mechanism.
        documentary = getattr(self, 'documentation_diagnostics', None)
        if documentary is not None:
            projected, status = documentary.collect(
                self.index.snapshot(), self.open_uris)
            for path, items in projected.items():
                grouped[path].extend(items)
            messages = publication_messages(status)
            for level, message in dict.fromkeys(messages):
                if (level, message) not in self._documentation_messages:
                    self.notify('window/logMessage', {
                        'type': level, 'message': message})
            self._documentation_messages = set(messages)
        current = set()
        for path, diagnostics in grouped.items():
            uri = self.open_uris.get(path, path.as_uri())
            if diagnostics:
                current.add(uri)
            if diagnostics or uri in self.published:
                params = {'uri': uri, 'diagnostics': diagnostics}
                version = self.index.documents[path].version
                if version is not None:
                    params['version'] = version
                self.notify('textDocument/publishDiagnostics', params)
        for uri in self.published - current - {self.open_uris.get(p, p.as_uri()) for p in grouped}:
            self.notify('textDocument/publishDiagnostics', {'uri': uri, 'diagnostics': []})
        self.published = current

    def engine_states(self) -> list[dict[str, Any]]:
        """List registered and configured engines without importing workers.

        The project profile is the initial selection; omitted engines are
        inactive. Unavailable configured IDs remain visible (VS-MOD-01/04).
        """
        registry = EngineManager(
            framework_root=self.config.framework_root).registry
        configured = {request.id: request for request in self.requests}
        return [
            {'id': name, 'registered': name in registry,
             'enabled': configured[name].enabled if name in configured else False,
             'configured': name in configured}
            for name in sorted(registry.keys() | configured.keys())
        ]

    def set_engine_enabled(self, params: dict) -> list[dict[str, Any]]:
        """Change one engine's session state, preserving other engine options.

        Args:
            params: Engine ID and strictly Boolean enabled flag.
        Returns:
            Updated engine states.
        Raises:
            ValueError: Invalid parameters, unknown ID or unavailable engine
                selected for activation.
        Notes:
            VS-MOD-04: invalidate pending jobs and retain current peer findings.
            An explicitly selected, registered but unconfigured engine receives
            EngineRequest defaults. Never rewrite the project profile.
        """
        if (not isinstance(params, dict) or set(params) != {'id', 'enabled'}
                or not isinstance(params['id'], str)
                or type(params['enabled']) is not bool):
            raise ValueError('Expected engine id and Boolean enabled')
        name, enabled = params['id'], params['enabled']
        states = self.engine_states()
        state = next((item for item in states if item['id'] == name), None)
        if state is None or (enabled and not state['registered']):
            raise ValueError(f'Engine is not registered: {name}')
        if state['enabled'] == enabled:
            return states
        if state['configured']:
            self.requests = tuple(
                replace(request, enabled=enabled) if request.id == name
                else request for request in self.requests)
        else:
            self.requests += (EngineRequest(name, enabled=enabled),)
        # Unlike a document edit, an activation change does not invalidate
        # the source revision of completed findings from unaffected peers.
        self.generation += 1
        if self.last_results is not None:
            self.last_results = {
                **self.last_results,
                'engines': [item for item in self.last_results['engines']
                            if item['id'] != name],
            }
        self.publish(self.last_results)
        self.due = monotonic() + 0.6
        return self.engine_states()

    def changed(self) -> None:
        """Invalidate pending semantic output and debounce the next analysis."""
        self._refresh_knowledge()
        self.generation += 1
        self.last_results = None
        self.publish()
        self.due = monotonic() + 0.6

    def tick(self) -> None:
        """Process finished jobs and schedule one immutable snapshot at a time."""
        if self.external is not None:
            try:
                if self.external.poll():
                    self.publish(self.last_results)
            except Exception as exc:
                self._external_failed(exc)
                self.publish(self.last_results)
        if self.future is not None and self.future.done():
            future, generation, request_id = self.future, self.job_generation, self.job_id
            self.future = None
            try:
                result = future.result()
                if request_id is not None:
                    # Historical manual reports remain inspectable but never
                    # masquerade as the current analysis (INT-CTX-02).
                    result["obsolete"] = generation != self.generation
                    _, md = write_report(result, self.output, (self.config.root, self.config.framework_root))
                    send({'id': request_id, 'result': md.as_uri()})
                if generation == self.generation:
                    self.last_results = result
                    self.publish(result)
                    for engine in result['engines']:
                        if engine['status'] not in ('completed', 'disabled', 'incomplete'):
                            self.notify('window/logMessage', {'type': 2, 'message': str(engine)})
            except Exception as exc:
                if request_id is not None:
                    send({'id': request_id, 'error': {'code': -32603, 'message': str(exc)}})
                else:
                    self.notify('window/logMessage', {'type': 1, 'message': str(exc)})
        if self.future is None and not self.shutdown and (self.manual is not None or monotonic() >= self.due):
            self.job_id, self.manual = self.manual, None
            self.job_generation = self.generation
            self.due = float('inf')
            resolver = FrozenResolver(self.index, self.knowledge,
                                      catalog_dirty=self.catalog_dirty)
            self.future = self.pool.submit(EngineManager(framework_root=self.config.framework_root).analyze, resolver, self.requests)

    def _knowledge_status(self) -> dict:
        """Expose the active revision and stale/inactive-catalog status."""
        current = self.knowledge.current
        return {'knowledgeRevision': current.revision if current else None,
                'activeModules': list(current.active_modules) if current else [],
                'knowledgeError': self.knowledge.error,
                'knowledgeStale': self.knowledge.error is not None,
                'catalogDirty': self.catalog_dirty,
                'knowledgeComponents': {item.name: item.error
                    for item in current.artifacts} if current else {}}

    def _refresh_authoring(self) -> None:
        """Check saved configuration and acquire latest sources before authoring."""
        if ProjectConfig.load(self.config.root) != self.config:
            raise ValueError("Project configuration changed; reopen the session.")
        if self.index.refresh():
            self.changed()

    def handle(self, method: str, params: dict,
               request_id: str | int | None) -> dict | list | None:
        """Dispatch the supported LSP subset and DDTA commands.

        Args:
            method: Protocol method name.
            params: Decoded method-specific parameters.
            request_id: JSON-RPC identifier, or None for a notification.
        Returns:
            Immediate result, or None for notifications and queued analysis.
        Raises:
            NotImplementedError: Unknown method of an identified request.
            ValueError: An analysis request is already queued.
        Notes:
            Document edits advance the indexed revision. The coordinator
            checks freshness before publishing worker results; it does not
            perform specialist recognition here (VS-MOD-03/04).
        """
        if method == 'initialize':
            return {'capabilities': {'textDocumentSync': {'openClose': True, 'change': 1}, 'positionEncoding': 'utf-16',
                'completionProvider': {'triggerCharacters': [':', ' ', '@']}, 'hoverProvider': True}}
        if method == 'initialized':
            self.trace('external-initialize', status=self.external_status,
                       info=self.external.info if self.external else None,
                       error=self.external_error)
            if self.knowledge.error:
                self.notify('window/logMessage', {'type': 1, 'message':
                    'DDTA knowledge incomplete: ' + self.knowledge.error})
            if self.external_error:
                self.notify('window/logMessage', {'type': 1, 'message':
                            'External Turtle service unavailable: ' + self.external_error})
            self.changed()
        elif method == 'shutdown':
            self.shutdown = True
        elif method in ('textDocument/didOpen', 'textDocument/didChange', 'textDocument/didClose'):
            doc = params['textDocument']
            path = file_path(doc['uri'])
            if method == 'textDocument/didOpen' and path not in self.index.documents:
                self.index.refresh()
            if path not in self.index.documents:
                self.trace(method, uri=doc['uri'], path=str(path), indexed=False)
                return None
            if method == 'textDocument/didClose':
                self._sync_external(path, closing=True)
                self.index.close_buffer(path)
                self.open_uris.pop(path, None)
            else:
                self.open_uris[path] = doc['uri']
                text = doc['text'] if method.endswith('Open') else params['contentChanges'][-1]['text']
                self.index.update_buffer(path, text, doc['version'])
                self._sync_external(path)
            self.trace(method, uri=doc['uri'], path=str(path),
                       version=doc.get('version'), indexed=True)
            self.changed()
        elif method == 'workspace/didChangeWatchedFiles':
            paths = {file_path(event['uri']) for event in params.get('changes', [])
                     if event['uri'].startswith('file:')}
            active = self.knowledge.ontology_paths()
            inactive = self.knowledge.ontology_paths(active_only=False) - active
            was_dirty = self.catalog_dirty
            if paths & inactive:
                self.catalog_dirty = True
            updated = self.index.refresh()
            reload = bool(paths & active)
            knowledge_changed = self._refresh_knowledge(
                reload_ontology=reload,
                reload_shapes=bool(paths & self.knowledge.shape_paths()),
                reload_patterns=bool(paths & self.knowledge.pattern_paths()),
                reload_security=self.knowledge.security_sources_changed(paths))
            if updated or knowledge_changed or was_dirty != self.catalog_dirty:
                self.changed()
        elif method == 'ddta/reloadKnowledge':
            self.visualization.reload()
            self.index.refresh()
            self._refresh_knowledge(reload_ontology=True)
            self.changed()
            return self._knowledge_status()
        elif method in ('textDocument/completion', 'textDocument/hover'):
            path = file_path(params['textDocument']['uri'])
            doc = self.index.documents.get(path)
            self.trace(method, uri=params['textDocument']['uri'], path=str(path),
                       indexed=doc is not None, position=params['position'],
                       version=doc.version if doc else None)
            if doc is None:
                return None
            at = offset(doc.text, params['position'])
            region = region_at(path, doc.text, at, doc.regions)
            if region is None:
                # Only documentary metadata has additional DDTA assistance.
                if not method.endswith('completion'):
                    return None
                if doc.role != 'model' or path.suffix.lower() != '.md':
                    return []
                try:
                    return self.documentation_completion.complete(
                        self.index.snapshot(), path, at)
                except DocumentationWorkspaceError:
                    return []
            local = at - region.start
            if method.endswith('hover'):
                description = self.editing.hover(region.text, local)
                self.trace('hover-result', found=bool(description))
                return {'contents': {'kind': 'plaintext', 'value': description}} if description else None
            suggestions = self.editing.complete(path, region.text, local)
            context = cursor_context(region.text, local)
            external = None
            if self.external is not None:
                try:
                    external = self.external.complete(path, region, local)
                except Exception as exc:
                    self._external_failed(exc)
                    self.publish(self.last_results)
            result = coordinate(suggestions, external)
            keywords = syntax_items(region.text, local, context, external)
            self.last_completion = {
                'uri': params['textDocument']['uri'], 'version': doc.version,
                'position': params['position'], 'count': len(result.suggestions) + len(keywords),
                'context': context.kind if context else None,
                'externalCount': result.external_count,
                'corroborated': len(result.corroborated),
                'externalNotMatchedByIri': result.suppressed_count,
                'syntaxCount': len(keywords),
            }
            self.trace('completion-result', **self.last_completion,
                       candidates=[s.text for s in result.suggestions[:20]])

            def source_range(start: int, end: int) -> dict:
                """Map a local candidate to the original UTF-16 document."""
                return {'start': position(doc.text, region.original(start)),
                        'end': position(doc.text, region.original(end))}

            items = [{'label': s.text,
                      'kind': {'class': 7, 'predicate': 10, 'object': 6}[s.kind],
                      'detail': s.iri, 'documentation': s.detail, 'sortText': f'{i:08d}',
                      'data': {'iri': s.iri, 'sources': ['DDTA', 'external-iri']
                               if s.iri in result.corroborated else ['DDTA']},
                      'textEdit': {'newText': s.text, 'range': source_range(s.start, s.end)}}
                     for i, s in enumerate(result.suggestions)]
            semantic_count = len(items)
            items.extend({'label': label, 'kind': 14, 'detail': 'Turtle syntax',
                          'sortText': f'{semantic_count + i:08d}',
                          'textEdit': {'newText': label, 'range': source_range(start, end)}}
                         for i, (label, start, end) in enumerate(keywords))
            return items
        elif method == 'ddta/health':
            return {'project': self.config.project, 'revision': self.index.revision,
                    **self._knowledge_status(),
                    'documents': len(self.index.documents),
                    'parseComplete': self.index.snapshot().complete,
                    'locationAdapterErrors': sum(len(doc.location_errors) for doc in self.index.documents.values()),
                    'unlocatedTriples': sum(len(doc.triples - {occ.triple for occ in doc.occurrences})
                                            for doc in self.index.documents.values()),
                    'externalStatus': self.external_status,
                    'externalVersion': self.external.info.get('version') if self.external else None,
                    'lastCompletion': self.last_completion}
        elif method == 'ddta/documentationStatus':
            _, status = self.documentation_diagnostics.collect(
                self.index.snapshot(), self.open_uris)
            return status
        elif method in ('ddta/visualizationViews', 'ddta/visualize'):
            current = self.knowledge.current
            if current is None or self.knowledge.error is not None or self.catalog_dirty:
                raise ValueError('Current Vocabulary Registry unavailable or stale; reload knowledge')
            if method == 'ddta/visualizationViews':
                return self.visualization.views(params, current.vocabulary)
            return self.visualization.render(params, current.vocabulary)
        elif method == 'ddta/documentationViewContext':
            self._refresh_authoring()
            return self.documentation_views.context(self.index.snapshot(), params)
        elif method == 'ddta/documentationSelection':
            self._refresh_authoring()
            return self.documentation_views.selection(self.index.snapshot(), params)
        elif method == 'ddta/documentationTextComposition':
            self._refresh_authoring()
            return self.documentation_views.text_composition(self.index.snapshot(), params)
        elif method == 'ddta/documentationComposition':
            self._refresh_authoring()
            return self.documentation_views.composition(self.index.snapshot(), params)
        elif method == 'ddta/documentationAuthoringContext':
            if params:
                raise ValueError('Expected empty authoring context parameters')
            self._refresh_authoring()
            return self.documentation_authoring.context(self.index.snapshot())
        elif method == 'ddta/documentationAuthoringChoices':
            self._refresh_authoring()
            return self.documentation_authoring.choices(self.index.snapshot(), params)
        elif method == 'ddta/documentationDraft':
            self._refresh_authoring()
            return self.documentation_authoring.draft(self.index.snapshot(), params)
        elif method == 'ddta/documentationCreate':
            self._refresh_authoring()
            result = self.document_creation.create(self.index.snapshot(), params)
            try:
                self.index.refresh()
                self.changed()
                result["indexed"] = (file_path(result["uri"]) in self.index.documents)
                if not result["indexed"]:
                    result["warning"] = "Created file is not selected by current model."
            except Exception as exc:
                # The file already exists; report the acquisition failure
                # without implying that creation was rolled back.
                result["indexed"] = False
                result["warning"] = str(exc)
            return result
        elif method == 'ddta/syntaxStatus':
            path = file_path(params['uri'])
            doc = self.index.documents.get(path)
            return {'externalStatus': self.external_status,
                    'regions': self.external.status(path, doc.version)
                    if self.external is not None and doc is not None else []}
        elif method == 'ddta/listEngines':
            return self.engine_states()
        elif method == 'ddta/setEngineEnabled':
            return self.set_engine_enabled(params)
        elif method == 'ddta/analyze':
            if self.manual is not None:
                raise ValueError('An analysis is already queued')
            self.manual = request_id
        elif request_id is not None:
            raise NotImplementedError(method)
        return None

    def run(self) -> None:
        """Read messages independently of engine execution and serialize updates."""
        messages = Queue()
        def reader() -> None:
            """Queue framed input and signal the end of the reader stream.

            Notes:
                This thread only receives input. Dispatch, revision checks and
                publication remain with the coordinator. Always enqueue the end
                marker even when input reception raises an exception.
            """
            try:
                while (message := receive(sys.stdin.buffer)) is not None:
                    messages.put(message)
                    if message.get('method') == 'exit':
                        break
            finally:
                messages.put(None)
        input_thread = Thread(target=reader, daemon=True)
        input_thread.start()
        try:
            while True:
                self.tick()
                try:
                    message = messages.get(timeout=0.05)
                except Empty:
                    continue
                if message is None or message.get('method') == 'exit':
                    break
                request_id = message.get('id')
                try:
                    result = self.handle(message['method'], message.get('params') or {}, request_id)
                    if request_id is not None and message['method'] != 'ddta/analyze':
                        send({'id': request_id, 'result': result})
                except Exception as exc:
                    if request_id is not None:
                        send({'id': request_id, 'error': {'code': -32601 if isinstance(exc, NotImplementedError) else -32603, 'message': str(exc)}})
                    else:
                        self.notify('window/logMessage', {'type': 1, 'message': str(exc)})
        finally:
            self.pool.shutdown(wait=True, cancel_futures=True)
            if self.external is not None:
                self.external.close()
            input_thread.join(timeout=1)


def main() -> None:
    """Start the local server with explicit paths and confirmed draft creation."""
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('project', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--trace', action='store_true')
    parser.add_argument('--external-server', type=Path,
                        help='Standalone Turtle Language Server executable')
    parser.add_argument('--external-root', type=Path,
                        help='New disposable external workspace')
    args = parser.parse_args()
    command = [str(args.external_server.resolve())] if args.external_server else None
    Server(args.project, args.output, args.trace, command,
           args.external_root).run()


if __name__ == '__main__':
    main()
