"""Validate the existing SEC-POL format without file or editor dependencies."""
from rdflib import Graph, RDF, URIRef
from ddta_yaml import load_yaml

from .specialist import S


def parse_policies(text: str, patterns: dict, knowledge: Graph) -> list[dict]:
    """Validate the closed policy format, resolved roles and declared goals."""
    from pattern_engine import iri

    def require(condition: object, detail: str) -> None:
        """Reject a nonconforming SEC-POL declaration with its reason."""
        if not condition:
            raise ValueError(detail)

    records = load_yaml(text, key_policy="string")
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
