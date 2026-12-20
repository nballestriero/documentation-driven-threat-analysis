"""Translate a validated Graphic Model into Mermaid syntax (VIS-ARCH01).

The migration facade still accepts the existing projected IR and compiled
rules. The renderer proper receives only graphical primitives and explicit
backend presentation settings, never an RDF graph or a rule catalog.
"""
from __future__ import annotations

import argparse
import base64
from collections import defaultdict
from collections.abc import Mapping
from dataclasses import dataclass
import hashlib
import html
import json
from pathlib import Path
from typing import Any

from .catalog import Catalog
from .errors import RuleError, UnsupportedShapeError
from .graphic_model import GraphicModel
from .layout_plan import group_id as _group_id, id_for
from .model_builder import build_graphic_model


def css(style: dict[str, Any]) -> str:
    """Map resolved logical paint to the established CSS declarations."""
    if not isinstance(style, dict):
        return ""
    result = []
    for field in ("fill", "stroke", "color"):
        if style.get(field) is not None:
            result.append(f"{field}:{style[field]}")
    if style.get("strokeWidth") is not None:
        result.append(f'stroke-width:{style["strokeWidth"]}px')
    if style.get("strokePattern") == "dashed":
        result.append(f'stroke-dasharray:{style.get("dashArray", "5 4")}')
    if style.get("cornerRadius") is not None:
        result.extend([f'rx:{style["cornerRadius"]}px', f'ry:{style["cornerRadius"]}px'])
    return ",".join(result)


def q(value: object) -> str:
    """Quote one Mermaid label without altering the established encoding."""
    return json.dumps(str(value), ensure_ascii=False)


def _shape_error(item_type: object) -> RuleError:
    """Preserve the established Mermaid diagnostic at its backend boundary."""
    return RuleError(f"Forma Mermaid non supportata dallo standard: {item_type}")


def shape(item_type: str) -> tuple[str, str]:
    """Translate a supported logical shape, failing rather than guessing."""
    shapes = {"rectangle": ("[", "]"), "rounded": ("(", ")"),
              "capsule": ("([", "])"), "diamond": ("{", "}"),
              "circle": ("((", "))")}
    try:
        return shapes[item_type]
    except KeyError as exc:
        raise _shape_error(item_type) from exc


@dataclass(frozen=True)
class MermaidPresentation:
    """Backend settings acquired separately from the public Graphic Model."""

    label_template: str
    html_labels: bool = True

    @classmethod
    def from_catalog(cls, rules: Catalog) -> MermaidPresentation:
        """Read the approved backend-specific formatting configuration."""
        return cls.from_settings(rules.global_label["mermaid"])

    @classmethod
    def from_settings(cls, settings: Mapping[str, Any]) -> MermaidPresentation:
        """Acquire only the backend presentation declaration."""
        template = settings.get("labelTemplate")
        html = settings.get("htmlLabels", True)
        if not isinstance(template, str) or not template or type(html) is not bool:
            raise RuleError("Invalid Mermaid presentation declaration")
        return cls(template, html)


class _Renderer:
    """Per-invocation serializer; no reusable mutable rendering state."""

    def __init__(self, model: GraphicModel, options: MermaidPresentation) -> None:
        data = model.to_dict()
        self.elements = data["elements"]
        self.assets = data["assets"]
        self.roots = data["roots"]
        self.options = options
        self.buckets: dict[str | None, list[dict[str, Any]]] = defaultdict(list)
        for connection in data["connections"]:
            self.buckets[connection["scope"]].append(connection)
        init = {"htmlLabels": options.html_labels, "theme": "base", "layout": "elk"}
        self.lines = [
            "%%{init: " + json.dumps(init, ensure_ascii=False, separators=(",", ":")) + "}%%",
            f'flowchart {data["direction"]}',
        ]
        self.styles: dict[str, str] = {}
        self.edge_styles: list[tuple[str, str]] = []
        self.link_index = 0

    def svg(self, identifier: str) -> str:
        """Encode a resolved asset; no filesystem or network access."""
        content = self.assets[identifier]["content"].encode("utf-8")
        return "data:image/svg+xml;base64," + base64.b64encode(content).decode("ascii")

    def label(self, element: dict[str, Any]) -> str:
        """Serialize already-selected text, role, inline hints and icon."""
        spec = element["label"]
        esc = lambda value: html.escape(str(value), quote=True)
        if spec["kind"] == "text":
            text = spec["text"]
            # The legacy rectangle captions were HTML-escaped. Other
            # plain text labels have exactly the original quoted syntax.
            label = esc(text) if element["kind"] == "label" and element["shape"] == "rectangle" else text
        elif "displayText" in spec:
            label = esc(spec["displayText"])
        else:
            stroke = element["style"].get("stroke", "#374151")
            label = self.options.label_template.format(
                stroke=esc(stroke), name=esc(spec["name"]),
                rdfType=esc(spec["typeText"]),
            )
            extra = []
            if spec["role"]:
                trailer = "</span></div>"
                if label.endswith(trailer):
                    label = label[:-len(trailer)] + " · " + esc(spec["role"]) + trailer
                else:
                    extra.append(spec["role"])
            extra.extend(spec["details"])
            if extra:
                additional = "".join(
                    "<span style='display:block;text-align:center;font-size:12px'>"
                    + esc(value) + "</span>" for value in extra
                )
                label = (label[:-6] + additional + "</div>" if label.endswith("</div>")
                         else label + "<br/>" + additional)
            for reference in spec["references"]:
                style = reference["style"]
                header = (
                    "<span style='display:block;border-top:1px solid " + esc(style["stroke"])
                    + ";margin-top:5px;padding-top:4px;font-size:12px;color:"
                    + esc(reference["labelColor"]) + "'>" + esc(reference["text"]) + "</span>"
                )
                values = "".join(
                    "<span style='display:block;margin:3px;padding:3px 8px;border:1px solid "
                    + esc(style["stroke"]) + ";border-radius:" + esc(style["cornerRadius"])
                    + "px;background:" + esc(style["fill"]) + ";color:" + esc(style["color"])
                    + ";font-size:12px'>" + esc(item["text"]) + "</span>"
                    for item in reference["values"]
                )
                label = (label[:-6] + header + values + "</div>" if label.endswith("</div>")
                         else label + header + values)
        if spec["asset"]:
            size = spec["assetSize"]
            label = f"<img src='{self.svg(spec['asset'])}' width='{size}' height='{size}'/>" + label
        return label

    def emit_element(self, identifier: str, depth: int) -> None:
        """Serialize a generic element and its ordered children."""
        value = self.elements[identifier]
        prefix = "    " * depth
        kind = value["kind"]
        if kind in ("container", "group"):
            self.lines.append(f"{prefix}subgraph {identifier}[{q(self.label(value))}]")
            self.lines.append(f'{prefix}    direction {value["direction"]}')
            for child in value["children"]:
                self.emit_element(child, depth + 1)
            self.emit_scope(identifier, depth + 1)
            self.lines.append(f"{prefix}end")
        elif kind == "symbol":
            self.lines.append(
                f'{prefix}{identifier}@{{ img: {q(self.svg(value["asset"]))}, '
                f'h: {value["height"]}, constraint: "on" }}'
            )
        else:
            opening, closing = shape(value["shape"])
            self.lines.append(f"{prefix}{identifier}{opening}{q(self.label(value))}{closing}")
        declaration = css(value["style"])
        if declaration:
            self.styles[identifier] = declaration

    def emit_connection(self, value: dict[str, Any], depth: int) -> None:
        """Serialize generic segments, preserving precise linkStyle indices."""
        if value["kind"] == "layout":
            for segment in value["segments"]:
                self.lines.append(
                    "    " * depth + f'{segment["source"]} ~~~ {segment["target"]}'
                )
                self.edge_styles.append(
                    (str(self.link_index), "stroke:transparent,stroke-width:0px,opacity:0")
                )
                self.link_index += 1
            return
        if not value["segments"]:
            # The logical relation is materialized by an already emitted
            # symbol in the containment tree, without an extra visible edge.
            return
        # The previous serializer deliberately emits semantic edges at one
        # indentation level, even inside a subgraph. Preserve exact text.
        for decoration in value["decorations"]:
            self.emit_element(decoration, 1)
        segments = value["segments"]
        line = "    " + segments[0]["source"]
        indices_by_style: dict[str, list[str]] = {}
        for segment in segments:
            arrow = "-->" if segment["directed"] else "---"
            text = segment["label"]
            arrow += f"|{text}|" if text else ""
            line += f' {arrow} {segment["target"]}'
            declaration = css(segment["style"])
            if declaration:
                indices_by_style.setdefault(declaration, []).append(str(self.link_index))
            self.link_index += 1
        self.lines.append(line)
        for declaration, indices in indices_by_style.items():
            self.edge_styles.append((",".join(indices), declaration))

    def emit_scope(self, scope: str | None, depth: int) -> None:
        """Emit connections after the containing graphical region's children."""
        for connection in self.buckets.pop(scope, []):
            self.emit_connection(connection, depth)

    def finish(self) -> str:
        """Render all primitives and finish deterministic Mermaid classes."""
        for root in self.roots:
            self.emit_element(root, 1)
        self.emit_scope(None, 1)
        if self.buckets:
            raise RuleError("Unresolved Mermaid connection scope")
        by_css: dict[str, set[str]] = defaultdict(set)
        for identifier, declaration in self.styles.items():
            by_css[declaration].add(identifier)
        for declaration, ids in sorted(by_css.items()):
            cls = "DDTA_C_" + hashlib.sha256(declaration.encode("utf-8")).hexdigest()[:12]
            self.lines.append(f"    classDef {cls} {declaration}")
            self.lines.append(f'    class {",".join(sorted(ids))} {cls}')
        for index, declaration in self.edge_styles:
            self.lines.append(f"    linkStyle {index} {declaration}")
        return "\n".join(self.lines) + "\n"


def render_model(model: GraphicModel, options: MermaidPresentation) -> str:
    """Render a detached, validated model without RDF, rules or asset files."""
    return _Renderer(model, options).finish()


def render(ir: dict[str, Any], rules: Catalog) -> str:
    """Temporary bridge for existing pipeline/guide/script consumers."""
    try:
        model = build_graphic_model(ir, rules)
    except UnsupportedShapeError as exc:
        # Keep the existing Mermaid public diagnostic during migration.
        # The model accepts no backend-specific error wording.
        raise _shape_error(exc.shape) from exc
    return render_model(model, MermaidPresentation.from_catalog(rules))


def main(argv: list[str] | None = None) -> int:
    """Render the existing projected IR via the common model builder."""
    ap = argparse.ArgumentParser(description="Renderizza IR JSON tramite Graphic Model.")
    ap.add_argument("--projection", type=Path, required=True, help="IR JSON")
    ap.add_argument("--rules", type=Path, nargs="+", required=True, help="YAML compilati")
    ap.add_argument("--out-dir", type=Path, required=True, help="Cartella per graph.mmd e graph.md")
    args = ap.parse_args(argv)
    ir = json.loads(args.projection.read_text(encoding="utf-8"))
    mmd = render(ir, Catalog(args.rules))
    args.out_dir.mkdir(parents=True, exist_ok=True)
    (args.out_dir / "graph.mmd").write_text(mmd, encoding="utf-8", newline="\n")
    (args.out_dir / "graph.md").write_text(
        "```mermaid\n" + mmd + "```\n", encoding="utf-8", newline="\n"
    )
    print(f"Grafico Mermaid -> {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
