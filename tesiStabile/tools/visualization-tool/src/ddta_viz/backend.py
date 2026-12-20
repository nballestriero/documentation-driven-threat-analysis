"""Renderer Strategy: a backend consumes a detached Graphic Model only."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Protocol

from .graphic_model import GraphicModel
from .render_mermaid import MermaidPresentation, render_model


class RendererBackend(Protocol):
    """Textual renderer capability; no RDF, ontology or project files."""

    format: str
    media_type: str
    revision: str

    def validate_options(self, options: Mapping[str, Any]) -> None:
        """Reject unsupported backend-specific options."""

    def render(self, model: GraphicModel, settings: Mapping[str, Any],
               options: Mapping[str, Any]) -> str:
        """Generate one textual artifact from the detached model."""


class MermaidBackend:
    """Adapter over the already qualified Mermaid serializer."""

    format = "mermaid"
    media_type = "text/vnd.mermaid"
    revision = "ddta-mermaid-backend-v2"

    def validate_options(self, options: Mapping[str, Any]) -> None:
        """No user-specific renderer options are supported yet."""
        if options:
            raise ValueError("Unsupported Mermaid rendering options")

    def render(self, model: GraphicModel, settings: Mapping[str, Any],
               options: Mapping[str, Any]) -> str:
        """Reuse the existing Mermaid presentation and rendering code."""
        self.validate_options(options)
        return render_model(model, MermaidPresentation.from_settings(settings))
