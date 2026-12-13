# DDTA CORE — Caratterizzazione semantica delle risorse

**Scheda CORE aggiuntiva per il consolidamento SECURITY R2.** Scelta progettuale accettata nella discussione; integrazione normativa, grafica e SHACL ancora da verificare. La scheda è separata per non riscrivere il CORE stabile prima della revisione. I fence candidati sono esclusi dal normale generatore.

## RT-01 — ResourceType

Categoria semantica riutilizzabile di una risorsa, analoga a FunctionType e ContentType. Le risorse conservano identità, classe strutturale e relazioni già definite. Le ontologie specialistiche definiscono individui ResourceType, non nuove sottoclassi di Resource per ogni caratterizzazione. La specializzazione strutturale tramite `rdfs:subClassOf` resta valida quando introduce responsabilità o vincoli propri (ad esempio Store e CommunicationChannel).

```yaml ddta-ontology-candidate
record: class
module: core
iri: ddta:ResourceType
status: proposed
label:
  en: Resource Type
  it: Tipologia di risorsa
definition:
  en: A semantic category characterizing a resource.
  it: Categoria semantica che caratterizza una risorsa.
```

## RT-02 — Relazioni di caratterizzazione

```yaml ddta-ontology-candidate
record: object-properties
module: core
owner: ddta:ResourceType
properties:
  - iri: ddta:hasResourceType
    status: proposed
    domain: ddta:Resource
    range: ddta:ResourceType
    propertyChainAxiom:
      - ddta:hasResourceType
      - ddta:specializesResourceType
    label:
      en: has resource type
      it: ha tipologia di risorsa
    definition:
      en: Relates a resource to a declared semantic category.
      it: Collega una risorsa a una categoria semantica dichiarata.
  - iri: ddta:specializesResourceType
    status: proposed
    domain: ddta:ResourceType
    range: ddta:ResourceType
    label:
      en: specializes resource type
      it: specializza tipologia di risorsa
    definition:
      en: Relates a resource type to a directly more general resource type.
      it: Collega una tipologia di risorsa a una tipologia direttamente più generale.
```

### Semantica e vincoli documentali

- `hasResourceType`: 0..*, non funzionale, caratterizzazioni multiple congiuntive. Una risorsa può essere documentata prima della caratterizzazione.
- `specializesResourceType`: 0..*, generalizzazioni dirette, non transitiva; più genitori ammessi, cicli vietati come vincolo documentale. La catena generalizza la caratterizzazione della risorsa, non rende transitiva la relazione fra tipi.
- Non si inferiscono tipi specifici da tipi generali, identità delle risorse, tipologie di contenuto o protezioni dalla sola caratterizzazione CORE. La semantica SECURITY è aggiunta separatamente.
- La relazione è disponibile per tutte le sottoclassi strutturali di Resource. Il tipo non sostituisce la classe: la compatibilità fra una categoria specialistica e una classe strutturale è un vincolo documentale da specificare quando necessario. Il dominio/range OWL non è un controllo di validità.
- I controlli SHACL analoghi a quelli di FunctionType (tipo del soggetto/oggetto, assenza di cicli, corretto uso della caratterizzazione) e la resa grafica sono da consolidare prima dell'installazione; non si dichiarano già disponibili.

## Esempio non legato a SECURITY

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <urn:ddta:resource:example:> .

ex:NetworkLink a ddta:ResourceType .
ex:OpticalLink a ddta:ResourceType ;
    ddta:specializesResourceType ex:NetworkLink .
ex:Link01 a ddta:CommunicationChannel ;
    ddta:hasResourceType ex:OpticalLink .
```

Inferenza attesa: `ex:Link01 ddta:hasResourceType ex:NetworkLink .` Nessun effetto di sicurezza viene introdotto da CORE.

## Collocamento definitivo

Dopo la revisione, integrare nel CORE vicino alle schede di caratterizzazione funzionale e di contenuto, aggiornando indice e guida grafica secondo le regole già adottate. Non aggiungere dipendenze da SECURITY, CRYPTOGRAPHY o NETWORK. La verifica R2 usa questa scheda come sorgente CORE aggiuntiva temporanea, con gli stessi strumenti esistenti.
