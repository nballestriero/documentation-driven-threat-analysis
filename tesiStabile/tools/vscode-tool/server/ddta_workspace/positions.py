"""Shared LSP UTF-16 position conversion (VS-EDIT-03, VS-MD-02)."""


def offset(text: str, point: dict) -> int:
    """Convert a valid LSP position to Python offset; reject split surrogates."""
    lines = text.split('\n')
    line, units = point['line'], point['character']
    if not 0 <= line < len(lines) or units < 0:
        raise ValueError('Invalid position')
    prefix = sum(len(s) + 1 for s in lines[:line])
    content = lines[line]
    if line < len(lines) - 1 and content.endswith('\r'):
        content = content[:-1]
    for i, character in enumerate(content):
        if units == 0:
            return prefix + i
        units -= len(character.encode('utf-16-le')) // 2
        if units < 0:
            break
    else:
        if units == 0:
            return prefix + len(content)
    raise ValueError('Invalid UTF-16 position')


def position(text: str, index: int) -> dict:
    """Convert a Python offset to a UTF-16 line and character position."""
    if not 0 <= index <= len(text):
        raise ValueError('Offset outside text')
    prefix = text[:index]
    return {'line': prefix.count('\n'), 'character': len(
        prefix.rsplit('\n', 1)[-1].encode('utf-16-le')) // 2}
