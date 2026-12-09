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

from rdflib import Graph, URIRef

from .analysis import EngineManager, load_profile
from .context import ContextResolver
from .editing import EditingService, cursor_context
from .reports import write_report
from .workspace import ProjectConfig, ProjectIndex


def offset(text: str, position: dict) -> int:
    """Convert a UTF-16 LSP position to a Python offset; reject split characters."""
    lines = text.split('\n')
    line, units = position['line'], position['character']
    if not 0 <= line < len(lines) or units < 0:
        raise ValueError('Invalid position')
    prefix = sum(len(s) + 1 for s in lines[:line])
    for i in range(len(lines[line]) + 1):
        if units == 0:
            return prefix + i
        if i < len(lines[line]):
            units -= len(lines[line][i].encode('utf-16-le')) // 2
        if units < 0:
            break
    raise ValueError('Invalid UTF-16 position')


def position(text: str, index: int) -> dict:
    """Convert a Python character offset to an LSP UTF-16 position."""
    prefix = text[:index]
    return {'line': prefix.count('\n'), 'character': len(
        prefix.rsplit('\n', 1)[-1].encode('utf-16-le')) // 2}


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


def receive(stream):
    """Read one Content-Length framed JSON-RPC message, or EOF."""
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

    def __init__(self, index: ProjectIndex):
        self.index = index
        self.context = ContextResolver(index).resolve('project')

    def resolve(self, scope='project', path=None):
        """Return the immutable context, never reading live document buffers."""
        return self.context


class Server:
    """Single-writer LSP coordinator; analysis runs off the message loop.

    Notes:
        Only one worker job is submitted at a time. Revision and generation
        checks discard outdated results. Diagnostic locations are document-level
        anchors, not inferred triple positions (VS-DIAG-02).
    """

    def __init__(self, project: Path, schema: Path, output: Path, trace: bool = False,
                 external_syntax: bool = False):
        self.config = ProjectConfig.load(project)
        self.index = ProjectIndex(self.config)
        self.index.refresh()
        self.editing = EditingService(self.index, Graph().parse(schema, format='turtle'))
        self.requests = load_profile(project / 'analysis-profile.yaml')
        self.output = output
        self.trace_enabled = trace
        self.external_syntax = external_syntax
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.future = None
        self.manual = None
        self.generation = 0
        self.due = float('inf')
        self.published = set()
        self.shutdown = False
        self.open_uris = {}

    def notify(self, method: str, params: dict) -> None:
        """Send a server notification."""
        send({'method': method, 'params': params})

    def trace(self, event: str, **fields: object) -> None:
        """Log bounded metadata, never entire source buffers (VS-EDIT-03)."""
        if self.trace_enabled:
            self.notify('window/logMessage', {'type': 4, 'message':
                json.dumps({'event': event, **fields}, ensure_ascii=False)})

    def publish(self, results: dict | None = None) -> None:
        """Aggregate parse and engine diagnostics without changing severity."""
        grouped = {p: [] for p in self.index.documents}
        anchor = {'start': {'line': 0, 'character': 0},
                  'end': {'line': 0, 'character': 0}}
        for path, doc in self.index.documents.items():
            if doc.error and not self.external_syntax:
                grouped[path].append({'range': anchor, 'severity': 1,
                    'source': 'DDTA Turtle', 'code': 'DDTA-PARSE',
                    'message': 'Turtle document cannot be parsed; semantic analysis is incomplete.'})
        for engine in (results or {}).get('engines', []):
            if engine['status'] != 'completed':
                continue
            for function in engine.get('result', {}).get('functions', []):
                for finding in function.get('diagnostics', []):
                    paths = self.index.locations(URIRef(finding.get('subject') or function['function']))
                    paths = [p for p in paths if p in grouped and self.index.documents[p].role == 'model']
                    if not paths:
                        paths = [p for p in self.index.locations(URIRef(function['function'])) if p in grouped]
                    for path in paths:
                        grouped[path].append({'range': anchor, 'source': 'DDTA ' + engine['id'],
                            'code': finding['code'], 'severity': {'error': 1, 'warning': 2,
                            'information': 3, 'hint': 4}[finding['severity']],
                            'message': '[Document-level] ' + finding['message'], 'data': finding})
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

    def changed(self) -> None:
        """Invalidate pending semantic output and debounce the next analysis."""
        self.generation += 1
        self.publish()
        self.due = monotonic() + 0.6

    def tick(self) -> None:
        """Process finished jobs and schedule one immutable snapshot at a time."""
        if self.future is not None and self.future.done():
            future, generation, request_id = self.future, self.job_generation, self.job_id
            self.future = None
            try:
                result = future.result()
                if request_id is not None:
                    _, md = write_report(result, self.output, (self.config.root, self.config.framework_root))
                    send({'id': request_id, 'result': md.as_uri()})
                if generation == self.generation:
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
            resolver = FrozenResolver(self.index)
            self.future = self.pool.submit(EngineManager(framework_root=self.config.framework_root).analyze, resolver, self.requests)

    def handle(self, method: str, params: dict, request_id):
        """Dispatch the supported LSP subset and DDTA commands."""
        if method == 'initialize':
            return {'capabilities': {'textDocumentSync': {'openClose': True, 'change': 1}, 'positionEncoding': 'utf-16',
                'completionProvider': {'triggerCharacters': [':', ' ']}, 'hoverProvider': True}}
        if method == 'initialized':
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
                self.index.close_buffer(path)
                self.open_uris.pop(path, None)
            else:
                self.open_uris[path] = doc['uri']
                text = doc['text'] if method.endswith('Open') else params['contentChanges'][-1]['text']
                self.index.update_buffer(path, text, doc['version'])
            self.trace(method, uri=doc['uri'], path=str(path),
                       version=doc.get('version'), indexed=True)
            self.changed()
        elif method == 'workspace/didChangeWatchedFiles':
            if self.index.refresh():
                self.changed()
        elif method in ('textDocument/completion', 'textDocument/hover'):
            path = file_path(params['textDocument']['uri'])
            doc = self.index.documents.get(path)
            self.trace(method, uri=params['textDocument']['uri'], path=str(path),
                       indexed=doc is not None, position=params['position'],
                       version=doc.version if doc else None)
            if doc is None:
                return None
            at = offset(doc.text, params['position'])
            if method.endswith('hover'):
                description = self.editing.hover(doc.text, at)
                self.trace('hover-result', found=bool(description))
                return {'contents': {'kind': 'plaintext', 'value': description}} if description else None
            suggestions = self.editing.complete(path, doc.text, at)
            if self.trace_enabled:
                context = cursor_context(doc.text, at)
                self.trace('completion-result', offset=at, count=len(suggestions),
                           context=context.kind if context else None,
                           candidates=[s.text for s in suggestions[:20]])
            return [{'label': s.text, 'kind': {'class': 7, 'predicate': 10, 'object': 6}[s.kind],
                'detail': s.iri, 'documentation': s.detail, 'sortText': f'{i:08d}',
                'textEdit': {'newText': s.text, 'range': {'start': position(doc.text, s.start),
                'end': position(doc.text, s.end)}}} for i, s in enumerate(suggestions)]
        elif method == 'ddta/health':
            return {'project': self.config.project, 'revision': self.index.revision,
                    'documents': len(self.index.documents),
                    'parseComplete': self.index.snapshot().complete}
        elif method == 'ddta/setContracts':
            self.requests = tuple(replace(r, enabled=params['enabled']) if r.id == 'contracts' else r for r in self.requests)
            self.changed()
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
        def reader():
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
            input_thread.join(timeout=1)


def main() -> None:
    """Start the local server with explicit paths, no writes to project sources."""
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('project', 'schema', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--trace', action='store_true')
    parser.add_argument('--external-syntax', action='store_true',
                        help='Delegate editor syntax diagnostics to an active external provider')
    args = parser.parse_args()
    Server(args.project, args.schema, args.output, args.trace, args.external_syntax).run()


if __name__ == '__main__':
    main()
