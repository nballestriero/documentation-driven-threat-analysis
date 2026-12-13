"""Bounded stdio client for an external language service (VS-EXT-01).

A reader thread drains stdout; only the owner thread writes protocol messages.
The negotiated UTF-16 synchronization mode is full or incremental replacement.
"""
import json
import os
from pathlib import Path
from queue import Empty, Queue
import subprocess
from threading import Thread
from time import monotonic
from typing import Any, BinaryIO

from .positions import position

Message = dict[str, Any]


def read_message(stream: BinaryIO) -> Message:
    """Read one Content-Length framed UTF-8 JSON-RPC message.

    Raises:
        EOFError: Stream closed or truncated.
        ValueError: Invalid framing or excessive message size.
    """
    headers = {}
    while True:
        line = stream.readline(8192)
        if not line:
            raise EOFError('LSP stream closed')
        if line in (b'\r\n', b'\n'):
            break
        key, value = line.decode('ascii').split(':', 1)
        headers[key.lower()] = value.strip()
    size = int(headers['content-length'])
    if not 0 < size <= 32 * 1024 * 1024:
        raise ValueError('Invalid LSP frame length')
    body = stream.read(size)
    if len(body) != size:
        raise EOFError('Truncated LSP frame')
    return json.loads(body)


def write_message(stream: BinaryIO, message: Message) -> None:
    """Write a complete JSON-RPC frame, measuring bytes rather than characters."""
    body = json.dumps(message, ensure_ascii=False).encode('utf-8')
    stream.write(f'Content-Length: {len(body)}\r\n\r\n'.encode() + body)
    stream.flush()


class ExternalLanguageClient:
    """Own one external process and service requests on a single caller thread.

    Args:
        command: Executable and arguments, without a shell.
        root: Disposable workspace for the external service.
        timeout: Maximum seconds per request or diagnostic wait.
    """

    def __init__(
        self, command: list[str], root: Path, timeout: float = 20,
    ) -> None:
        """Start the external language-server transport (VS-EXT-04).

        Args:
            command: Argument vector used to launch the subprocess.
            root: Workspace directory and location of the stderr log.
            timeout: Default response timeout in seconds.
        Raises:
            OSError: The log or subprocess cannot be opened.
        Notes:
            Owns a subprocess, log stream and reader thread. Use close()
            to release these resources; no DDTA semantic analysis occurs here.
        """
        self.root = root.resolve()
        self.timeout = timeout
        self.inbox: Queue = Queue()
        self.notifications: list[Message] = []
        self.counter = 0
        self.log = (root / 'server-stderr.log').open('wb')
        try:
            self.process = subprocess.Popen(command, cwd=root, stdin=subprocess.PIPE,
                                            stdout=subprocess.PIPE, stderr=self.log)
        except BaseException:
            self.log.close()
            raise
        self.reader = Thread(target=self._read, daemon=True)
        self.reader.start()
        self.initialized = False
        self._closed = False

    def _read(self) -> None:
        """Drain protocol frames until EOF; convey reader failures to caller."""
        try:
            while True:
                self.inbox.put(read_message(self.process.stdout))
        except Exception as exc:
            self.inbox.put(exc)

    def _send(self, message: Message) -> None:
        """Write a request or response from the owner thread."""
        write_message(self.process.stdin, {'jsonrpc': '2.0', **message})

    def notify(self, method: str, params: Message) -> None:
        """Send a notification without expecting a response."""
        self._send({'method': method, 'params': params})

    def _receive(self, deadline: float) -> Message:
        """Handle server-originated requests without deadlocking the probe."""
        while True:
            try:
                item = self.inbox.get(timeout=max(0, deadline - monotonic()))
            except Empty as exc:
                raise TimeoutError('LSP response/notification timeout') from exc
            if isinstance(item, Exception):
                raise RuntimeError('External server stream failed') from item
            if 'method' in item and 'id' in item:
                method = item['method']
                if method == 'workspace/configuration':
                    # No remote imports or specialist checks are requested.
                    result = [None for _ in item.get('params', {}).get('items', [])]
                elif method == 'workspace/workspaceFolders':
                    result = [{'uri': self.root.as_uri(), 'name': 'DDTA syntax service'}]
                elif method == 'window/workDoneProgress/create':
                    result = None
                else:
                    self._send({'id': item['id'], 'error': {'code': -32601,
                                'message': 'Unsupported client request'}})
                    continue
                self._send({'id': item['id'], 'result': result})
                continue
            return item

    def request(self, method: str, params: Any = None) -> Any:
        """Send a request and correlate the response; retain notifications."""
        self.counter += 1
        identifier = self.counter
        self._send({'id': identifier, 'method': method, 'params': params})
        deadline = monotonic() + self.timeout
        while True:
            message = self._receive(deadline)
            if message.get('id') == identifier and 'method' not in message:
                if 'error' in message:
                    raise RuntimeError(f'{method}: {message["error"]}')
                return message.get('result')
            if 'method' in message:
                self.notifications.append(message)

    def drain_notifications(self) -> list[Message]:
        """Process queued requests and return pending push notifications.

        Raises:
            RuntimeError: External process or protocol stream failed.
        """
        while not self.inbox.empty():
            try:
                message = self._receive(monotonic())
            except TimeoutError:
                break
            if 'method' in message:
                self.notifications.append(message)
        pending, self.notifications = self.notifications, []
        return pending

    def initialize(self) -> Message:
        """Negotiate capabilities; reject unsupported synchronization modes."""
        result = self.request('initialize', {
            'processId': os.getpid(), 'rootUri': self.root.as_uri(),
            'workspaceFolders': [{'uri': self.root.as_uri(), 'name': 'DDTA syntax service'}],
            'capabilities': {'general': {'positionEncodings': ['utf-16']},
                             'textDocument': {'publishDiagnostics': {'versionSupport': True}},
                             'workspace': {'configuration': True}},
        })
        caps = result['capabilities']
        if caps.get('positionEncoding', 'utf-16') != 'utf-16':
            raise ValueError('External language client requires UTF-16')
        sync = caps.get('textDocumentSync', 0)
        self.sync = sync.get('change', 0) if isinstance(sync, dict) else sync
        if self.sync not in (1, 2):
            raise ValueError('Server does not advertise document changes')
        self.notify('initialized', {})
        self.initialized = True
        return result

    def open(self, uri: str, text: str) -> None:
        """Open a Turtle document in memory, version one."""
        self.notify('textDocument/didOpen', {'textDocument': {
            'uri': uri, 'languageId': 'turtle', 'version': 1, 'text': text}})

    def change(self, uri: str, old: str, new: str, version: int) -> None:
        """Replace text using the negotiated full or incremental sync mode."""
        change = {'text': new}
        if self.sync == 2:
            change['range'] = {'start': {'line': 0, 'character': 0},
                               'end': position(old, len(old))}
        self.notify('textDocument/didChange', {'textDocument': {'uri': uri,
                    'version': version}, 'contentChanges': [change]})

    def close(self) -> None:
        """Attempt graceful shutdown, then forcibly reap a stuck process."""
        if self._closed:
            return
        self._closed = True
        try:
            if self.initialized and self.process.poll() is None:
                try:
                    self.request('shutdown')
                    self.notify('exit', {})
                    self.process.wait(timeout=5)
                except (RuntimeError, TimeoutError, OSError, subprocess.TimeoutExpired):
                    # Even a failed shutdown must reap the owned process.
                    pass
        finally:
            if self.process.poll() is None:
                self.process.kill()
                self.process.wait()
            self.reader.join(timeout=2)
            self.process.stdin.close()
            self.process.stdout.close()
            self.log.close()
