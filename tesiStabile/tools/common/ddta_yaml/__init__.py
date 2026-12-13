"""Public API for strict, domain-independent YAML loading."""

from .loader import KeyPolicy, YAMLKeyError, load_yaml

__all__ = ["KeyPolicy", "YAMLKeyError", "load_yaml"]
