"""Portable logical path components shared by schema and construction."""
from __future__ import annotations

import ntpath
from pathlib import PureWindowsPath


def is_portable_component(name: str) -> bool:
    """Check a literal component without filesystem I/O.

    Use a conservative 255-unit bound both for UTF-8 bytes and Windows
    UTF-16 code units, reject path separators and Windows reserved names.
    """
    if (not name or name != name.strip() or name in (".", "..")
            or name.endswith(".")
            or any(c in '<>:"/\\|?*' or ord(c) < 32 for c in name)):
        return False
    try:
        if (len(name.encode("utf-8")) > 255
                or len(name.encode("utf-16-le")) // 2 > 255):
            return False
    except UnicodeEncodeError:
        return False
    # ntpath.isreserved is available from Python 3.13; support the
    # declared Python 3.11 minimum without deprecation warnings.
    is_reserved = getattr(ntpath, "isreserved", None)
    reserved = (is_reserved(name) if is_reserved is not None
                else PureWindowsPath(name).is_reserved())
    return not reserved
