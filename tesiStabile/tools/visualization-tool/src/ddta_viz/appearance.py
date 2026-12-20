"""Resolve declared styles and logical directions before backend serialization."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, TYPE_CHECKING

from .errors import RuleError
from .layout_plan import Item, container_id, iter_items

if TYPE_CHECKING:
    from .catalog import Catalog


@dataclass
class Appearance:
    """Private transitional plan entry; labels and SVG markup are backend work."""

    style: dict[str, Any]
    direction: str


def individual_style(node: Item, rules: Catalog) -> dict[str, Any]:
    """Apply the existing conditional style semantics without emitting syntax."""
    record = rules.classes[node["rdfType"]]
    style = dict(record.get("style", {}))
    if "contextPresentation" in node:
        style = dict(node["contextPresentation"]["spec"])
    elif "compoundStyle" in node:
        style = dict(node["compoundStyle"])
    elif node.get("marker") and not node.get("children"):
        style = dict(node["marker"]["style"])
    for conditional in record.get("conditionalStyles", []):
        when = conditional["when"]
        value = node.get("attributes", {}).get(when["property"])
        match = (
            when["operator"] == "equals" and value == when["value"]
            or when["operator"] == "greater-than"
            and isinstance(value, (int, float)) and value > when["value"]
        )
        if match:
            style.update({key: value for key, value in conditional.items()
                          if key != "when"})
    if node.get("children"):
        corner = record.get("container", {}).get("cornerRadius")
        if corner is not None:
            style["cornerRadius"] = corner
    return style


def group_style(group: Item, rules: Catalog) -> dict[str, Any]:
    """Resolve grouped visual styles using existing rule aliases.

    Raises:
        RuleError: Missing or ambiguous declared style alias.
    """
    reference = group.get("styleRef")
    rule = rules.groups.get(group.get("groupRuleClass"), {})
    if isinstance(reference, dict):
        style = dict(reference)
    elif isinstance(reference, str):
        style = dict(rule.get("styles", {}).get(reference, {}))
        if not style:
            raise RuleError(f'Gruppo {group.get("key")}: style {reference} non dichiarato')
    else:
        style = {}
    if style.get("inheritsFrom"):
        alias = style.pop("inheritsFrom")
        matching = [r for r in rules.classes.values()
                    if r.get("node", {}).get("style") == alias
                    and not r.get("inheritsVisualFormFrom")]
        if len(matching) != 1:
            raise RuleError(
                f"InheritsFrom={alias}: attesa esattamente una class-style con "
                f"node.style corrispondente, trovate {len(matching)}"
            )
        style = dict(matching[0].get("style", {}), **style)
    if not style and (rule.get("inheritFunctionContainerStyle")
                      or rule.get("inheritSubclassContainerStyle")):
        source = rules.classes.get(group.get("groupRuleClass"))
        if source:
            style = dict(source.get("style", {}))
    # A pure layout group has no visible paint; preserve the approved default.
    if not style:
        style = {"fill": "transparent", "stroke": "transparent", "strokeWidth": 0}
    return style


def group_direction(group: Item, rules: Catalog) -> str:
    """Resolve declared visual direction of a grouped relation."""
    if group.get("direction"):
        return group["direction"]
    layout = rules.groups.get(group.get("groupRuleClass"), {}).get("layout", {})
    if (group.get("key") in layout.get("groupOrder", [])
            and layout.get("contractsSideBySide")
            and group.get("key") == layout["groupOrder"][0]):
        return "LR"
    return layout.get("direction", "TB")


def plan_appearance(ir: dict[str, Any], rules: Catalog) -> dict[str, Appearance]:
    """Compute style and direction for every ordinary graphical occurrence.

    Args:
        ir: Existing selected IR.
        rules: Existing compatible rule catalog.

    Returns:
        Fresh appearances by graphical ID, independent of Mermaid syntax.

    Notes:
        Ordinary children of a legacy realization layout are planned here.
        The model builder lowers the wrapper to graphic-only labels, symbols
        and layout constraints before the backend sees the snapshot.
    References:
        VIS-IR01, VIS-ARCH01.
    """
    plan = {}
    for item in iter_items(ir.get("roots", [])):
        kind = item["kind"]
        if kind == "individual":
            record = rules.classes[item["rdfType"]]
            grouped = rules.group_rule(item["rdfType"])
            direction = (item.get("compoundDirection") or (grouped.get("layout", {}).get("direction") if grouped else None)
                         or record.get("container", {}).get("layoutDirection")
                         or record.get("layout", {}).get("childrenDirection", "TB"))
            plan[container_id(item)] = Appearance(individual_style(item, rules), direction)
        elif kind == "group":
            plan[container_id(item)] = Appearance(group_style(item, rules),
                                                  group_direction(item, rules))
    return plan
