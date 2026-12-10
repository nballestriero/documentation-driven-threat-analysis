"""Deterministic external LSP fixture, never a substitute for the real server."""
import sys

from ddta_workspace.external_client import read_message, write_message

CORE = 'https://w3id.org/ddta/core#'


def main() -> None:
    """Publish controlled syntax and non-syntax messages over real stdio."""
    previous: dict[str, int] = {}
    while True:
        message = read_message(sys.stdin.buffer)
        method = message.get('method')
        params = message.get('params') or {}
        if method == 'exit':
            return
        if method == 'initialize':
            result = {'serverInfo': {'name': 'turtle-lsp', 'version': '0.24.0'},
                      'capabilities': {'positionEncoding': 'utf-16',
                                       'textDocumentSync': 2, 'completionProvider': {}}}
        elif method == 'textDocument/completion':
            result = {'isIncomplete': False, 'items': [
                {'label': 'foreign:hasOutputContract',
                 'data': {'iri': CORE + 'hasOutputContract'}},
                {'label': 'd:hasOutputContract', 'data': {'iri': 'urn:other:property'}},
                {'label': 'd:maxOccurs', 'data': {'iri': CORE + 'maxOccurs'}},
                {'label': 'true', 'kind': 14},
                {'label': '@prefix', 'kind': 14},
            ]}
        elif method in ('textDocument/didOpen', 'textDocument/didChange'):
            doc = params['textDocument']
            text = doc.get('text') if method.endswith('Open') else params['contentChanges'][0]['text']
            uri, version = doc['uri'], doc['version']
            point = {'start': {'line': 0, 'character': 0},
                     'end': {'line': 0, 'character': min(1, len(text.split('\n')[0]))}}
            error = {'severity': 1, 'source': 'turtle', 'code': 'syntax',
                     'message': 'Expected dot', 'range': point}
            diagnostics = [] if text.rstrip().endswith('.') or not text.strip() else [error]
            # Late and unversioned results must not clear current state or
            # contaminate newer editor versions. Non-syntax findings are ignored.
            if uri in previous:
                write_message(sys.stdout.buffer, {'jsonrpc': '2.0',
                    'method': 'textDocument/publishDiagnostics',
                    'params': {'uri': uri, 'version': previous[uri], 'diagnostics': [error]}})
            previous[uri] = version
            for payload in ({'uri': uri, 'diagnostics': [error]},
                            {'uri': uri, 'version': version, 'diagnostics': [
                                *diagnostics, {**error, 'code': 'shacl'}]}):
                write_message(sys.stdout.buffer, {'jsonrpc': '2.0',
                    'method': 'textDocument/publishDiagnostics', 'params': payload})
            continue
        elif method == 'shutdown':
            result = None
        else:
            continue
        write_message(sys.stdout.buffer, {'jsonrpc': '2.0', 'id': message['id'], 'result': result})


if __name__ == '__main__':
    main()
