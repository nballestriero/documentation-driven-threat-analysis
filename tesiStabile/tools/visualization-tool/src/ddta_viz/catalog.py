"""Catalogo di regole DDTA: nessun nome di classe o proprietà CORE codificato."""
from __future__ import annotations

from collections.abc import Iterable, Mapping
from copy import deepcopy
from pathlib import Path
from typing import TYPE_CHECKING

from rdflib import Graph, RDFS, URIRef

if TYPE_CHECKING:
    from .graphic_catalog import Rule
from .common import load_yaml
from .errors import RuleError

KINDS = {"class-style", "relation-style", "grouped-relations-style", "global-label-style", "projection-rule"}
OPERATIONS = {"containment", "directed-edge", "semantic-relation-with-visual-symbol",
              "inline-reference", "directed-edge-via-label-node",
              "derived-start-marker", "nested-contract-reference"}


class Catalog:
    """Index graphical rules and retain their local asset provenance."""

    def __init__(self, paths: Iterable[str | Path]) -> None:
        """Load selected rule catalogs and reject conflicting or missing global rules."""
        self._initialize()
        self.paths = [Path(p) for p in paths]
        for path in self.paths:
            data = load_yaml(path)
            if not isinstance(data, dict) or not isinstance(data.get("records"), list):
                raise RuleError(f"{path}: mancano records YAML")
            for record in data["records"]:
                self._add(record, path)
        self._require_global()

    def _initialize(self) -> None:
        """Initialize the common projection indexes; never acquire rules here."""
        self.paths = []
        self._prefixes: dict[str, str] | None = None
        self._term_names: dict[str, str] = {}
        self._semantic_bases: dict[str, frozenset[str]] = {}
        self._assets: dict[tuple[str, str, str, str], str] = {}
        self.records = []
        self.sources = {}
        self.classes = {}
        self.relations = {}
        self.groups = {}
        self.projections = {}
        self.global_label = None

    def _require_global(self) -> None:
        """Reject a missing backend presentation declaration."""
        if not self.global_label:
            raise RuleError("global-label-style assente")

    @classmethod
    def from_rules(
        cls, records: Iterable[Rule], prefixes: Mapping[str, str],
    ) -> Catalog:
        """Index selected compiled declarations without reading YAML or SVG.

        This is the existing projection index, not a second rule authority.
        Only the modular catalog supplies the declarations and captured assets.
        References: VIS-RULE01, VIS-ARCH01, VIS-SEL01.
        """
        instance = cls.__new__(cls)
        instance._initialize()
        instance._prefixes = dict(prefixes)
        selected = tuple(records)
        for rule in selected:
            body = rule.body()
            if rule.kind in {"class-style", "relation-style"}:
                if rule.target is None:
                    raise RuleError(f"Missing IRI target: {rule.id}")
                instance._term_names[rule.target] = body["target"]
        for rule in selected:
            body = rule.body()
            if rule.kind == "grouped-relations-style":
                body["subjectClass"] = instance.declared_name(body["subjectClass"])
            instance._add(body, Path(rule.origin.guide))
            for asset in rule.assets:
                key = (*instance._record_key(body), asset.path)
                previous = instance._assets.setdefault(key, asset.content)
                if previous != asset.content:
                    raise RuleError(f"Conflicting captured asset: {key}")
        instance._require_global()
        instance._resolve_inherited_forms()
        return instance

    def _resolve_inherited_forms(self) -> None:
        """Resolve only explicitly inherited graphical forms, not OWL inference.

        The declaring class remains the identity and the asset provenance
        remains with the source declaration. A local overlay is never written
        back into the modular catalog (VIS-RULE01/03).
        """
        resolved: set[str] = set()
        active: set[str] = set()

        def resolve(name: str) -> None:
            if name in resolved:
                return
            if name in active:
                raise RuleError(f"Cyclic inherited visual form: {name}")
            active.add(name)
            record = self.classes[name]
            parent = record.get("inheritsVisualFormFrom")
            if parent:
                parent = self.declared_name(parent)
                if parent not in self.classes:
                    raise RuleError(f"Missing inherited visual form: {parent}")
                resolve(parent)
                ancestor = self.classes[parent]
                # Whole-form inheritance, with the explicitly declared local
                # fields taking precedence. Do not copy ontology identity.
                merged = deepcopy(ancestor)
                for key in ("inheritsVisualFormFrom", "specializesVisualClass"):
                    merged.pop(key, None)
                merged.update(deepcopy(record))
                if "displayType" not in record:
                    merged.pop("displayType", None)
                record.clear()
                record.update(merged)
            active.remove(name)
            resolved.add(name)

        for name in sorted(self.classes):
            resolve(name)

    @staticmethod
    def _record_key(record: dict) -> tuple[str, str, str]:
        """Identify the exact declaring rule, not just an asset filename."""
        return (record["module"], record["record"], record.get("id")
                or record.get("target") or record.get("subjectClass") or "global")

    def asset_content(self, record: dict, path: str) -> str:
        """Get SVG from its captured declaration or the historical file input."""
        if self._prefixes is not None:
            key = (*self._record_key(record), path)
            if key in self._assets:
                return self._assets[key]
            if record.get("record") == "class-style":
                for base in self.lineage(record["target"])[1:]:
                    ancestor = self.classes.get(base)
                    if ancestor and ancestor.get("icon", {}).get("source") == path:
                        inherited = (*self._record_key(ancestor), path)
                        if inherited in self._assets:
                            return self._assets[inherited]
            raise RuleError(f"Asset not captured for declaring rule: {key}")
        file = self.icon_path(record.get("module"), path)
        if file is None:
            raise RuleError(f"Declared SVG asset not found: {path}")
        return file.read_bytes().decode("utf-8").replace("\r\n", "\n")

    def asset_module(self, record: dict, path: str) -> str:
        """Return the module which declared a captured (possibly inherited) asset."""
        if self._prefixes is not None and record.get("record") == "class-style":
            if (*self._record_key(record), path) not in self._assets:
                for base in self.lineage(record["target"])[1:]:
                    ancestor = self.classes.get(base)
                    if ancestor and (*self._record_key(ancestor), path) in self._assets:
                        return ancestor["module"]
        return record["module"]

    def declared_name(self, reference: str) -> str:
        """Resolve a declared class/property alias to its effective rule key."""
        if self._prefixes is None:
            return reference
        prefix, separator, local = reference.partition(":")
        resolved = (self._prefixes[prefix] + local
                    if separator and prefix in self._prefixes else reference)
        return self._term_names.get(resolved, reference)

    def term_name(self, graph: Graph, value: URIRef) -> str:
        """Use declared identifiers for projection keys; otherwise a QName."""
        known = self._term_names.get(str(value))
        if known is not None:
            return known
        return graph.namespace_manager.qname(value)

    def term_iri(self, graph: Graph, value: str) -> URIRef:
        """Resolve guide references using captured bindings, not source aliases."""
        if self._prefixes is not None:
            prefix, separator, local = value.partition(":")
            if separator and prefix in self._prefixes:
                return URIRef(self._prefixes[prefix] + local)
            if value in self._term_names:
                return URIRef(value)
            if value.startswith(("http://", "https://", "urn:")):
                return URIRef(value)
            raise ValueError(f"Guide reference has no captured prefix: {value}")
        return graph.namespace_manager.expand_curie(value)

    @staticmethod
    def _put(target: dict, key: str, rule: dict) -> None:
        """Insert one rule without silently replacing a duplicate identity."""
        if key in target:
            raise RuleError(f"Regole duplicate: {key}")
        target[key] = rule

    def _add(self, r: dict, path: Path) -> None:
        """Validate a rule kind and index it with its declaring source directory."""
        kind = r.get('record')
        if kind not in KINDS:
            raise RuleError(f"{path}: tipo di regola non supportato: {kind}")
        if not r.get('module'):
            raise RuleError(f"{path}: module mancante")
        self.sources[id(r)] = path.parent
        self.records.append(r)
        if kind == 'class-style':
            self._put(self.classes, r['target'], r)
        elif kind == 'relation-style':
            op = r.get('representation', {}).get('type')
            if op not in OPERATIONS:
                raise RuleError(f"{path}: relazione {r.get('target')} usa primitiva sconosciuta {op}")
            if op == 'inline-reference':
                spec = r['representation']
                required = {'label','labelColor','fill','stroke','color','cornerRadius','order','display','drawEdge'}
                if not required.issubset(spec) or spec['order'] != 'iri' or spec['display'] != 'qname-or-iri' or spec['drawEdge'] is not False:
                    raise RuleError(f"{path}: inline-reference richiede stile, order: iri, display: qname-or-iri e drawEdge: false")
            self._put(self.relations, r['target'], r)
        elif kind == 'grouped-relations-style':
            self._put(self.groups, r['subjectClass'], r)
        elif kind == 'projection-rule':
            self._put(self.projections, r.get('id') or r.get('target'), r)
        elif kind == 'global-label-style':
            if self.global_label:
                raise RuleError('Più regole global-label-style: conflitto')
            self.global_label = r

    def lineage(self, cls: str) -> list[str]:
        """Restituisce classe e basi grafiche dichiarate, senza inferire gerarchie OWL."""
        result = []
        cls = self.declared_name(cls)
        while cls:
            if cls in result: raise RuleError(f"Ciclo ereditarietà grafica: {result + [cls]}")
            result.append(cls)
            rec = self.classes.get(cls)
            base = (rec.get('specializesVisualClass') or rec.get('inheritsVisualFormFrom')) if rec else None
            cls = self.declared_name(base) if base else None
        return result

    def matches(self, individual_types: Iterable[str], expected: str) -> bool:
        """Check whether any graphical type has the requested declared base."""
        return any(self.declared_name(expected) in self.lineage(typ)
                   for typ in individual_types if typ in self.classes)

    def semantic_matches(self, individual_types: Iterable[str], expected: str) -> bool:
        """Check declared roles against explicit types and Registry hierarchy."""
        base = self.declared_name(expected)
        return self.matches(individual_types, base) or any(
            base in self._semantic_bases.get(typ, ()) for typ in individual_types
        )

    def set_semantic_hierarchy(self, vocabulary: Graph) -> None:
        """Resolve ties between explicitly asserted class styles using Registry.

        This does not promote an unasserted superclass or inherit its style.
        Graphic inheritance remains governed by the explicit class-style rule.
        """
        for iri, name in self._term_names.items():
            if name in self.classes:
                bases = vocabulary.transitive_objects(URIRef(iri), RDFS.subClassOf)
                self._semantic_bases[name] = frozenset(
                    self._term_names[str(base)] for base in bases
                    if str(base) != iri and str(base) in self._term_names
                )

    def preferred_class(self, individual_types: Iterable[str]) -> str:
        """Select the unique most-specific graphical class or reject ambiguity."""
        candidates = sorted(set(individual_types) & self.classes.keys())
        if not candidates:
            raise RuleError(f"Individuo privo di class-style: {sorted(individual_types)}")
        leaves = [c for c in candidates if not any(
            c in self.lineage(other)[1:] or c in self._semantic_bases.get(other, ())
            for other in candidates if other != c)]
        if len(leaves) != 1:
            raise RuleError(f"Classi grafiche ambigue: {leaves}")
        return leaves[0]

    def group_rule(self, cls: str) -> dict | None:
        """Return the first grouping rule in the declared graphical lineage."""
        for key in self.lineage(cls):
            if key in self.groups:
                return self.groups[key]
        return None

    def icon_path(self, module: str, rel_path: str) -> Path | None:
        """Risoluzione di file locali della guida: mai congetture su contenuto SVG."""
        relative = Path(rel_path)
        if relative.is_absolute() or '..' in relative.parts:
            raise RuleError(f"Percorso icona non consentito: {rel_path}")
        for path in self.paths:
            candidate = path.parent / relative
            if candidate.is_file():
                return candidate
        return None

    def source_directory(self, record: dict) -> Path:
        """Return the recorded declaring directory for this exact rule object."""
        return self.sources[id(record)]
