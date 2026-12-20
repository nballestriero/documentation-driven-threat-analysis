"""Compile existing graphic declarations and report overlapping rule authority.

No projection is applied here: a catalog is a read-only description of the
available declarations, not a mutable style table or a renderer.
"""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Iterable
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path, PureWindowsPath
from typing import Any, TYPE_CHECKING

from .contracts import validate
from .guide_records import GuideRecord, read_guide_records
from .rule_authority import dependency_order, primary_owner

if TYPE_CHECKING:
    from ddta_vocabulary.api import Registry


STYLE_TARGETS = {
    "class-style": ("target", "class"),
    "relation-style": ("target", "property"),
    "grouped-relations-style": ("subjectClass", "class"),
}


@dataclass(frozen=True)
class GuideSource:
    """Guide identity and declaring module supplied by the caller."""

    id: str
    module: str
    path: Path


@dataclass(frozen=True)
class Origin:
    """Stable guide identifier and physical Markdown source interval."""

    guide: str
    start: int
    end: int


@dataclass(frozen=True)
class Asset:
    """Local SVG snapshot, attributed to one rule and declaration field."""

    field: str
    path: str
    sha256: str
    content: str


@dataclass(frozen=True)
class Rule:
    """Retained declaration, without altering the acquired style or projection."""

    id: str
    module: str
    kind: str
    target: str | None
    owner: str | None
    origin: Origin
    body_json: str
    assets: tuple[Asset, ...]

    def body(self) -> dict[str, Any]:
        """Return a fresh JSON mapping rather than mutable shared state."""
        return json.loads(self.body_json)


@dataclass(frozen=True)
class Check:
    """Catalog finding with direct rule and source references (VIS-RULE02/03)."""

    severity: str
    code: str
    message: str
    rules: tuple[str, ...]
    origins: tuple[Origin, ...]
    changed_fields: tuple[str, ...] = ()


@dataclass(frozen=True)
class Catalog:
    """An immutable candidate snapshot of rules, dependencies and findings."""

    rules: tuple[Rule, ...]
    dependencies: tuple[tuple[str, tuple[str, ...]], ...]
    module_order: tuple[str, ...]
    checks: tuple[Check, ...]
    revision: str
    prefixes: tuple[tuple[str, str], ...] = ()

    @property
    def valid(self) -> bool:
        """Only unresolved errors block using this catalog."""
        return not any(check.severity == "error" for check in self.checks)

    def report(self) -> dict[str, Any]:
        """Export a new report including rule payloads and physical origins."""
        rules = []
        for rule in self.rules:
            item = asdict(rule)
            del item["body_json"]
            item["body"] = rule.body()
            rules.append(item)
        report = json.loads(_json({
            "schema": "ddta-graphic-catalog-v2", "revision": self.revision,
            "prefixes": dict(self.prefixes),
            "valid": self.valid, "moduleOrder": list(self.module_order),
            "dependencies": dict(self.dependencies), "rules": rules,
            "checks": [asdict(check) for check in self.checks],
        }))
        validate("catalog", report)
        return report


def _json(data: object) -> str:
    """Canonical JSON for reproducibility of captured values."""
    return json.dumps(data, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False)


def _identifier(value: object, field: str) -> str:
    """Require a meaningful string rather than accepting implicit YAML types."""
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f"{field}: expected nonempty string without padding")
    return value


def _target(
    registry: Registry, value: str, prefixes: Mapping[str, str], category: str,
) -> tuple[str, str]:
    """Resolve the target IRI against the explicit vocabulary, not the model.

    The registry has authority over a declared IRI. The caller supplies
    the guide namespace bindings when the existing guide uses QName.
    """
    prefix, separator, local = value.partition(":")
    if separator and prefix in prefixes and not registry.lookup(
        value, active_only=False
    ):
        value = prefixes[prefix] + local
    return value, primary_owner(registry, value, category)


def _asset_fields(body: dict[str, Any]) -> Iterable[tuple[str, object]]:
    """Enumerate the existing guide fields containing local SVG references.

    This finite profile mirrors the concrete graphical guide records. It
    does not treat arbitrary strings, labels or RDF properties as file paths.
    """
    icon = body.get("icon", {})
    if isinstance(icon, dict) and "source" in icon:
        yield "icon.source", icon["source"]
    representation = body.get("representation", {})
    if isinstance(representation, dict) and "symbolSource" in representation:
        yield "representation.symbolSource", representation["symbolSource"]
    presentation = body.get("objectPresentation", {})
    if isinstance(presentation, dict) and "icon" in presentation:
        yield "objectPresentation.icon", presentation["icon"]
    scopes = [("icons", body.get("icons", {}))]
    for index, group in enumerate(body.get("groups", [])):
        if isinstance(group, dict):
            scopes.append((f"groups.{index}.icons", group.get("icons", {})))
    for field, icons in scopes:
        if isinstance(icons, dict):
            for name, value in sorted(icons.items()):
                if isinstance(value, dict) and "svg" in value:
                    yield f"{field}.{name}.svg", value["svg"]


def _read_asset(guide: Path, field: str, value: object) -> Asset:
    """Capture a declared SVG relative to its own guide, never by fallback.

    Raises:
        ValueError: Invalid, escaping, missing or unsupported asset.
    """
    name = _identifier(value, field)
    path = Path(name)
    windows = PureWindowsPath(name)
    if (path.is_absolute() or windows.drive or windows.root
            or ".." in path.parts or ".." in windows.parts
            or "\\" in name or ":" in name or path.suffix.lower() != ".svg"):
        raise ValueError(f"{field}: unsupported local SVG path: {name}")
    root = guide.parent.resolve()
    target = (root / path).resolve()
    if not target.is_relative_to(root) or not target.is_file():
        raise ValueError(f"{field}: SVG missing or outside guide directory: {name}")
    # Normalize only textual line endings, retaining every other character.
    content = target.read_bytes().decode("utf-8").replace("\r\n", "\n")
    return Asset(field, path.as_posix(), sha256(content.encode("utf-8")).hexdigest(),
                 content)


def _compile_rule(
    source: GuideSource, record: GuideRecord, registry: Registry,
    prefixes: Mapping[str, str],
) -> Rule:
    """Determine a scoped rule identity and preserve the original body."""
    body = record.value
    module = _identifier(body["module"], "module")
    if module != source.module:
        raise ValueError(f"Declared module {module} differs from guide module {source.module}")
    if module not in registry.documents:
        raise ValueError(f"Unknown vocabulary module: {module}")
    kind = body["record"]
    if kind not in (*STYLE_TARGETS, "global-label-style", "projection-rule"):
        raise ValueError(f"Unsupported rule kind: {kind}")
    target, owner = None, None
    if kind in STYLE_TARGETS:
        key, category = STYLE_TARGETS[kind]
        target, owner = _target(registry, _identifier(body.get(key), key),
                                prefixes, category)
        identity = target
    elif kind == "projection-rule":
        target, owner = _target(registry, _identifier(body.get("target"), "target"),
                                prefixes, "class")
        identity = _identifier(body.get("id"), "projection-rule id")
    else:
        identity = "global"
    assets = tuple(
        _read_asset(record.source, field, value)
        for field, value in _asset_fields(body)
    )
    return Rule(
        f"{module}/{kind}/{identity}", module, kind, target, owner,
        Origin(source.id, record.span.start, record.span.end), _json(body), assets,
    )


def _difference(left: Any, right: Any, path: str = "") -> set[str]:
    """Return syntactically different YAML field paths, not semantic equivalence."""
    if isinstance(left, dict) and isinstance(right, dict):
        result = set()
        for key in left.keys() | right.keys():
            location = f"{path}.{key}" if path else key
            if key not in left or key not in right:
                result.add(location)
            else:
                result |= _difference(left[key], right[key], location)
        return result
    return {path} if _json(left) != _json(right) else set()


def _style_body(rule: Rule) -> dict[str, Any]:
    """Ignore declaration identity fields when comparing graphical payloads."""
    return {key: value for key, value in rule.body().items()
            if key not in {"module", "record", "id", "target", "subjectClass"}}


def _overlap_checks(rules: tuple[Rule, ...]) -> list[Check]:
    """Recognize duplicate identities and competing primary representations.

    Projections that refer to the same target are not automatically
    incompatible: their actual effects are evaluated by projection planning.
    """
    by_id: dict[str, list[Rule]] = defaultdict(list)
    by_target: dict[tuple[str, str | None], list[Rule]] = defaultdict(list)
    findings = []
    for rule in rules:
        by_id[rule.id].append(rule)
        if rule.kind != "projection-rule":
            by_target[(rule.kind, rule.target)].append(rule)
        elif rule.owner != rule.module:
            findings.append(Check(
                "info", "VIZ-CROSS-OWNER-PROJECTION",
                f"{rule.module} describes a projection on {rule.owner}'s term; "
                "projection effects not evaluated by the catalog",
                (rule.id,), (rule.origin,),
            ))
    for identity, entries in sorted(by_id.items()):
        if len(entries) > 1:
            findings.append(Check(
                "error", "VIZ-DUPLICATE-RULE", f"Duplicate rule identity: {identity}",
                tuple(r.id for r in entries), tuple(r.origin for r in entries),
            ))
    for entries in by_target.values():
        modules = {r.module for r in entries}
        if len(modules) > 1:
            differences = set()
            first = _style_body(entries[0])
            first_assets = {a.field: a.sha256 for a in entries[0].assets}
            for entry in entries[1:]:
                differences |= _difference(first, _style_body(entry))
                other_assets = {a.field: a.sha256 for a in entry.assets}
                differences |= {
                    field for field in first_assets.keys() | other_assets.keys()
                    if first_assets.get(field) != other_assets.get(field)
                }
            findings.append(Check(
                "warning", "VIZ-STYLE-OVERLAP",
                f"Multiple modules declare {entries[0].kind} for "
                f"{entries[0].target or 'global styling'}; no implicit overwrite",
                tuple(r.id for r in entries), tuple(r.origin for r in entries),
                tuple(sorted(differences)),
            ))
        else:
            for rule in entries:
                if rule.owner is not None and rule.owner != rule.module:
                    findings.append(Check(
                        "warning", "VIZ-FOREIGN-STYLE",
                        f"{rule.module} declares a style for {rule.owner}'s term",
                        (rule.id,), (rule.origin,),
                    ))
    return findings


def compile_catalog(
    registry: Registry, guides: Iterable[GuideSource], *,
    prefixes: Mapping[str, str], dependencies: Mapping[str, Iterable[str]],
) -> Catalog:
    """Acquire and compare declarative rules without modifying sources.

    Args:
        registry: Explicit Vocabulary Registry, including inactive terms.
        guides: Caller-selected, attributed graphics guides.
        prefixes: Explicit guide namespace bindings (not inferred from names).
        dependencies: Declared graphic prerequisites of all selected modules.

    Returns:
        Read-only catalog, including blocking errors and overlap warnings.

    Raises:
        ValueError: Invalid dependency graph, guide identity or malformed
            acquisition. Rule-level problems are recorded as blocking checks.

    References:
        VIS-RULE01–05, VIS-ARCH01. No renderer/ontology-specific dispatch.
    """
    sources = sorted(guides, key=lambda source: (source.module, source.id))
    for source in sources:
        identifier = _identifier(source.id, "guide id")
        if Path(identifier).is_absolute() or PureWindowsPath(identifier).drive:
            raise ValueError("Guide ID must be stable, not an absolute path")
    if len({s.id for s in sources}) != len(sources):
        raise ValueError("Duplicate guide identity")
    prereqs = {module: tuple(sorted(set(required)))
               for module, required in dependencies.items()}
    if set(prereqs) != {source.module for source in sources}:
        raise ValueError("Dependencies must describe exactly the supplied guide modules")
    order = dependency_order(prereqs)
    entries, checks = [], []
    for source in sources:
        for record in read_guide_records(source.path):
            try:
                entries.append(_compile_rule(source, record, registry, prefixes))
            except (ValueError, TypeError, OSError) as exc:
                checks.append(Check(
                    "error", "VIZ-INVALID-RULE", str(exc), (),
                    (Origin(source.id, record.span.start, record.span.end),),
                ))
    rules = tuple(sorted(entries, key=lambda r: (r.id, r.origin.guide, r.origin.start)))
    checks.extend(_overlap_checks(rules))
    # Physical source offsets are revision-specific diagnostics, but line
    # ending conversion in Markdown should not change semantic catalog identity.
    identity = {
        "dependencies": prereqs,
        "prefixes": dict(prefixes),
        "rules": [
            (r.id, r.origin.guide, r.owner, r.target, r.body_json,
             [(a.field, a.path, a.sha256) for a in r.assets])
            for r in rules
        ],
    }
    return Catalog(rules, tuple(sorted(prereqs.items())), order, tuple(checks),
                   sha256(_json(identity).encode("utf-8")).hexdigest(),
                   tuple(sorted(prefixes.items())))


def choose_style(
    catalog: Catalog, kind: str, target: str | None, *,
    visible_modules: Iterable[str] | None = None,
    preferred_rule: str | None = None,
) -> tuple[Rule | None, tuple[Check, ...]]:
    """Choose one style for a view without implicit cross-module replacement.

    Args:
        catalog: Valid compiled snapshot.
        kind: Primary graphical style category, not a projection rule.
        target: Full IRI, or None for global styling.
        visible_modules: Explicit allowed module set; None means all.
        preferred_rule: Exact rule ID selected by the view, if any.

    Returns:
        Selected rule and warning if a non-owner style is selected;
        None if no style is available for the selected scope.

    Raises:
        ValueError: Invalid catalog, unknown choice or unresolved conflict.

    Notes:
        Used by selection and projection. It never mutates the owner's
        declaration; explicit choices remain local to the requested view.
    References:
        VIS-RULE02/03.
    """
    if not catalog.valid:
        raise ValueError("Cannot choose styles from invalid catalog")
    if kind not in (*STYLE_TARGETS, "global-label-style"):
        raise ValueError(f"Not a primary style: {kind}")
    known = set(catalog.module_order)
    visible = known if visible_modules is None else set(visible_modules)
    if visible - known:
        raise ValueError(f"Unknown visible modules: {sorted(visible - known)}")
    choices = tuple(r for r in catalog.rules if r.kind == kind
                    and r.target == target and r.module in visible)
    if preferred_rule is not None:
        chosen = next((r for r in choices if r.id == preferred_rule), None)
        if chosen is None:
            raise ValueError(f"Selected style not available: {preferred_rule}")
    elif not choices:
        return None, ()
    elif target is None and len(choices) == 1:
        chosen = choices[0]
    else:
        primary = tuple(r for r in choices if r.module == r.owner)
        if len(primary) != 1:
            raise ValueError(f"Unresolved style conflict for {kind}: {target}")
        chosen = primary[0]
    if chosen.owner is not None and chosen.module != chosen.owner:
        return chosen, (Check(
            "warning", "VIZ-NON-OWNER-STYLE-SELECTED",
            f"View selects {chosen.module}'s style for {chosen.owner}'s term",
            (chosen.id,), (chosen.origin,),
        ),)
    return chosen, ()

def style_slot(kind: str, target: str | None) -> str:
    """Stable view key for a primary style, independent of textual prefixes."""
    return f"{kind}/{target if target is not None else 'global'}"


def resolve_variant_choices(
    catalog: Catalog, variants: Mapping[str, str], *,
    available_modules: Iterable[str] | None = None,
) -> dict[tuple[str, str | None], str]:
    """Validate explicit rule identities and their exact primary style slots.

    An unavailable or mismatched explicit choice is a configuration error,
    never an implicit fallback. No authorization language is introduced.
    References: VIS-SEL01/02, VIS-RULE02/03.
    """
    identities = {rule.id: rule for rule in catalog.rules}
    modules = (None if available_modules is None
               else frozenset(available_modules))
    choices = {}
    for key, identity in sorted(variants.items()):
        rule = identities.get(identity)
        if (rule is None or rule.kind == "projection-rule"
                or key != style_slot(rule.kind, rule.target)):
            raise ValueError(f"Unknown or mismatched graphical variant: {key}: {identity}")
        if modules is not None and rule.module not in modules:
            raise ValueError(f"Graphical variant is outside the available projection scope: {identity}")
        choices[(rule.kind, rule.target)] = identity
    return choices
