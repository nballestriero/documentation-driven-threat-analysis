"""Contract-specific policy adapter for the independent Diagnostic Tool.

Keep the default policy, catalog and public imports used by contract callers.
The generic library does not import this module.
"""
from pathlib import Path

from ddta_diagnostics import LEVELS, Policy, PolicySource, classify, load_catalog
from ddta_diagnostics import load_policy as _load_policy

HERE = Path(__file__).resolve().parent
__all__ = ["LEVELS", "HERE", "classify", "load_policy"]


def load_policy(
    source: PolicySource | None = None,
    *,
    catalog: set[str] | frozenset[str] | None = None,
) -> Policy:
    """Load the selected contract policy or the bundled design default.

    Args:
        source: Optional policy path or dictionary.
        catalog: Optional override of the registered code set.

    Returns:
        Validated policy suitable for the generic classifier.

    References:
        RC-DIAG-01; DG-CFG-01, DG-CFG-02.
    """
    if catalog is None:
        catalog = load_catalog(HERE / "diagnostic_catalog.yaml")
    if source is None:
        source = HERE / "diagnostic_default.yaml"
    return _load_policy(source, catalog=catalog)
