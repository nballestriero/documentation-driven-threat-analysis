"""Canonical revision identities shared by the visualization boundaries."""
from __future__ import annotations

from hashlib import sha256
import json


def canonical_json(value: object) -> str:
    """Serialize JSON data without timestamps, whitespace or key-order noise."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False)


def revision(value: object) -> str:
    """Return a SHA256 identity for the canonical UTF-8 data (VIS-API02)."""
    return sha256(canonical_json(value).encode("utf-8")).hexdigest()
