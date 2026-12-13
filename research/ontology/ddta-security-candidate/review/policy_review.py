"""SEC-POL-01–06: consume pattern bindings without altering the model."""
from collections import defaultdict
from pathlib import Path

from rdflib import Graph, RDF, URIRef
import yaml

from verify import S, project_path, path_between
from security_review import analyze


def load_policies(path: Path, patterns: dict, knowledge: Graph) -> list:
    """Validate the closed policy format, resolved roles and declared goals."""
    from pattern_engine import UniqueLoader, iri

    def require(condition, detail):
        if not condition:
            raise ValueError(detail)

    records = yaml.load(path.read_text(encoding='utf-8'), Loader=UniqueLoader)
    require(isinstance(records, list) and bool(records), 'Expected policy list')
    ids = set()
    for rule in records:
        require(isinstance(rule, dict) and set(rule) ==
                {'id', 'pattern', 'goal', 'where', 'scope'}, 'Invalid rule fields')
        key = rule['id']
        require(isinstance(key, str) and bool(key) and key not in ids, 'Invalid policy ID')
        ids.add(key)
        require(isinstance(rule['pattern'], str) and rule['pattern'] in patterns,
                'Unknown pattern')
        require(iri(rule['goal']) and (URIRef(rule['goal']), RDF.type, S.SecurityGoal)
                in knowledge, 'Unknown goal')
        roles = set(map(str, patterns[rule['pattern']]['roles']))
        where = rule['where']
        require(isinstance(where, dict) and all(k in roles and iri(v)
                for k, v in where.items()), 'Invalid role filter')
        scope = rule['scope']
        require(isinstance(scope, dict) and scope.get('kind') in ('transit', 'path'),
                'Invalid scope kind')
        expected = {'kind', 'start', 'end'} | ({'channel'} if scope['kind'] == 'transit' else set())
        require(set(scope) == expected, 'Invalid scope fields')
        for name, direction in [('start', 'output'), ('end', 'input')]:
            port = scope[name]
            require(isinstance(port, dict) and set(port) == {'operation', 'direction', 'element'}
                    and port['direction'] == direction and port['operation'] in roles
                    and port['element'] in roles, 'Invalid scope port')
        if scope['kind'] == 'transit':
            require(scope['channel'] in roles and scope['start']['element'] ==
                    scope['end']['element'], 'Invalid transit scope')
    return records


def upstream_start(edges: dict, start: tuple) -> tuple | None:
    """Find unique upstream origin; do not select an arbitrary branch."""
    reverse = defaultdict(set)
    for source, targets in edges.items():
        for target in targets:
            reverse[target].add(source)
    seen = set()
    while reverse[start]:
        if start in seen or len(reverse[start]) != 1:
            return None
        seen.add(start)
        start = next(iter(reverse[start]))
    return start


def evaluate(project: Graph, knowledge: Graph, patterns: dict, rules: list) -> dict:
    """Evaluate every selected match with provenance and explicit scope.

    Transit: channel observation only. Path: all points including ports.
    Upstream analysis retains previously acquired effects. No match is not
    successful coverage. Ambiguous or unavailable paths stay unresolved.
    """
    from pattern_engine import materialize, run_pattern

    view = materialize(project, knowledge)
    edges = project_path(view)
    native = {key: run_pattern(patterns[key], project, knowledge, ['core'])
              for key in sorted({rule['pattern'] for rule in rules})}
    results = []
    for rule in rules:
        selected = []
        for match in native[rule['pattern']]['matches']:
            binding = {key: value['value'] for key, value in match['bindings'].items()}
            if any(binding[key] != value for key, value in rule['where'].items()):
                continue
            scope = rule['scope']

            def port(name):
                p = scope[name]
                return (URIRef(binding[p['operation']]), p['direction'], URIRef(binding[p['element']]))

            start, end = port('start'), port('end')
            path = path_between(edges, start, end)
            row = {'matchId': match['id'], 'bindings': binding, 'goal': rule['goal'],
                   'status': 'unresolved', 'points': [], 'evidence': match['evidence']}
            selected.append(row)
            if not path:
                row['reason'] = 'No unique scoped path'
                continue
            origin = upstream_start(edges, start)
            if origin is None or path_between(edges, origin, end)[-len(path):] != path:
                row['reason'] = 'No unique upstream path'
                continue
            result = analyze(project, knowledge, origin, end)
            if result['issues']:
                row['reason'] = result['issues']
                continue
            points = result['rows'][-len(path):]
            if scope['kind'] == 'transit':
                channel = binding[scope['channel']]
                points = [p for p in points if p['operation'] == channel and p['direction'] == 'transit']
                if len(points) != 1:
                    row['reason'] = 'No unique bound channel point'
                    continue
            for point in points:
                goals = {g for effect in point['effects'] for g in effect['goals']} | set(point['context_goals'])
                row['points'].append(dict(point, recognized=rule['goal'] in goals))
            row['status'] = 'recognized' if all(p['recognized'] for p in row['points']) else 'coverage-not-recognized'
        results.append({'id': rule['id'], 'pattern': rule['pattern'], 'matches': selected,
                        'status': 'evaluated' if selected else 'no-match'})
    return {'policies': results, 'patternResults': native}
