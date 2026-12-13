"""Adapt the common YAML service to ontology source errors."""
from typing import Any

import yaml
from ddta_yaml import YAMLKeyError, load_yaml as load_strict_yaml

from .errors import OntologySourceError


def load_yaml(text: str, context: str) -> Any:
    """Parse ontology YAML using the shared unique-key contract.

    Args:
        text: Selected YAML source text.
        context: Source description for syntax and construction errors.

    Returns:
        Parsed value for subsequent ontology schema validation.

    Raises:
        OntologySourceError: Invalid YAML or mapping-key constraint.

    References:
        YAML-02–05; DDTA_SOFTWARE_DEVELOPMENT.md §1.
    """
    try:
        return load_strict_yaml(text, key_policy="hashable", eager=True)
    except YAMLKeyError as exc:
        label = "Duplicate" if exc.reason == "duplicate" else "Unhashable"
        raise OntologySourceError(f"{label} YAML key: {exc.key!r}") from exc
    except yaml.YAMLError as exc:
        raise OntologySourceError(f"{context}: invalid YAML: {exc}") from exc
