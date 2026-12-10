"""Catalogo di regole DDTA: nessun nome di classe o proprietà CORE codificato."""
from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from .common import load_yaml

KINDS = {"class-style", "relation-style", "grouped-relations-style", "global-label-style", "projection-rule"}
OPERATIONS = {"containment", "directed-edge", "semantic-relation-with-visual-symbol", "inline-reference"}


class RuleError(ValueError):
    """Invalid or ambiguous graphical declaration."""


class Catalog:
    """Index graphical rules and retain their local asset provenance."""

    def __init__(self, paths: Iterable[str | Path]) -> None:
        """Load selected rule catalogs and reject conflicting or missing global rules."""
        self.paths = [Path(p) for p in paths]
        self.records = []
        self.sources = {}
        self.classes = {}
        self.relations = {}
        self.groups = {}
        self.projections = {}
        self.global_label = None
        for path in self.paths:
            data = load_yaml(path)
            if not isinstance(data, dict) or not isinstance(data.get('records'), list):
                raise RuleError(f"{path}: mancano records YAML")
            for r in data['records']:
                self._add(r, path)
        if not self.global_label:
            raise RuleError('global-label-style assente')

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
        while cls:
            if cls in result: raise RuleError(f"Ciclo ereditarietà grafica: {result + [cls]}")
            result.append(cls)
            rec = self.classes.get(cls)
            cls = (rec.get('specializesVisualClass') or rec.get('inheritsVisualFormFrom')) if rec else None
        return result

    def matches(self, individual_types: Iterable[str], expected: str) -> bool:
        """Check whether any graphical type has the requested declared base."""
        return any(expected in self.lineage(typ) for typ in individual_types if typ in self.classes)

    def preferred_class(self, individual_types: Iterable[str]) -> str:
        """Select the unique most-specific graphical class or reject ambiguity."""
        candidates = sorted(set(individual_types) & self.classes.keys())
        if not candidates:
            raise RuleError(f"Individuo privo di class-style: {sorted(individual_types)}")
        leaves = [c for c in candidates if not any(c in self.lineage(o)[1:] for o in candidates if o != c)]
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
