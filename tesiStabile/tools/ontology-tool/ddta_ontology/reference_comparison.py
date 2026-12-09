"""Public API for read-only reference contract comparison.

The implementation is separated by responsibility in ``contracts``.
Existing callers retain the same import and function signature.
See docs/REFERENCE_CONTRACT_COMPARISON_USAGE.md for public integration.
"""
from .contracts.comparator import compare
from .contracts.model import D, ComparisonResult

__all__ = ["compare", "D", "ComparisonResult"]
