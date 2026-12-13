# Pattern strutturali candidati R4

Nucleo del transito indipendente dalle trasformazioni; specializzazione con appartenenze dirette positive a due Boundary distinti. Non inferisce fiducia o esclusivita.

```yaml ddta-pattern
record: pattern
module: core
category: communication
status: proposed
requires:
- core
inference: rdfs-chain
id: PAT-TRANSIT-01
iri: urn:ddta:pattern:transit
definition:
  format: turtle
  file: definitions/TRANSIT.ttl
variables:
  namespace: 'urn:ddta:role:transit:'
distinct:
- - urn:ddta:role:transit:Sender
  - urn:ddta:role:transit:Receiver
```

```yaml ddta-pattern
record: pattern
module: core
category: communication
status: proposed
requires:
- core
inference: rdfs-chain
id: PAT-BOUNDARY-PAIR-01
iri: urn:ddta:pattern:boundary-pair
definition:
  format: turtle
  file: definitions/BOUNDARY_PAIR.ttl
extends: PAT-TRANSIT-01
distinct:
- - urn:ddta:role:transit:FromBoundary
  - urn:ddta:role:transit:ToBoundary
```
