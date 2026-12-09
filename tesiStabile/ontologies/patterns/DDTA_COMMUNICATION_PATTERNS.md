# DDTA — Pattern comunicativi

## PAT-COMM-01 — Trasferimento informativo

Quattro funzioni distinte, tre elementi informativi distinti, contratti locali e identità del contenuto intermedio condivisa. La provenienza è diretta. Il canale ha endpoint di tipo Resource, non funzioni. Non si presume contenuto in chiaro; non si impone l’esclusività del percorso.

```yaml ddta-pattern
record: pattern
id: PAT-COMM-01
iri: https://w3id.org/ddta/patterns#PAT-COMM-01
module: core
category: communication
status: proposed
requires: [core]
definition:
  format: turtle
  file: definitions/PAT_COMM_01.ttl
variables:
  namespace: https://example.org/ddta/pattern/comm01#
inference: none
distinct:
  - [https://example.org/ddta/pattern/comm01#FunA, https://example.org/ddta/pattern/comm01#FunTA, https://example.org/ddta/pattern/comm01#FunRB, https://example.org/ddta/pattern/comm01#FunB]
  - [https://example.org/ddta/pattern/comm01#SourceData, https://example.org/ddta/pattern/comm01#TransmittedData, https://example.org/ddta/pattern/comm01#DestinationData]
```

### Lettura del pattern

Le funzioni `FunA` e `FunB` sono trasformazioni generiche: il contenuto intermedio deriva da SourceData e DestinationData deriva dal contenuto intermedio. Il medesimo IRI `TransmittedData` è usato da sei contratti, documentando la continuità logica. I contratti possono essere individui diversi; il pattern non impone che tutti gli IRI dei contratti siano differenti. I ruoli delle quattro funzioni e dei tre dati sono invece distinti a livello di termini RDF. Le due estremità del canale sono Resource, non una funzione o una relazione automatica di realizzazione. Il pattern non associa direttamente ogni elemento a un singolo canale quando la funzione ne usa più di uno.

- [TTL dichiarato](definitions/PAT_COMM_01.ttl)
- [TTL risolto](../../examples/patterns/transmission/generated/runs/01_GENERIC/none/PAT-COMM-01/resolved.ttl)
- [SPARQL generato](../../examples/patterns/transmission/generated/runs/01_GENERIC/none/PAT-COMM-01/query.rq)
- [Mermaid generato dal visualization-tool](../../examples/patterns/transmission/generated/graphs/PAT-COMM-01/05_graph.md)
- [JSON di riconoscimento su progetto generico](../../examples/patterns/transmission/generated/runs/01_GENERIC/none/PAT-COMM-01/result.json)

Leggere l'[esperimento completo](../../examples/patterns/transmission/README.md) per riprodurre le prove. Il riconoscimento riguarda un percorso informativo documentato, non un evento di comunicazione avvenuto o una verifica SHACL.
