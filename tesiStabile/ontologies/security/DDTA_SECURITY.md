# DDTA — SECURITY: schede di revisione — integrazione R2

**Tappa 01: scelte concettuali concordate; vocabolario candidato verificato nella revisione.** Non installare nella baseline. Nessuna classe SecurityRequirement. Il progettista aggiunge facoltativamente solo goal richiesti; il resto si ricava dalla documentazione normale e dalla conoscenza specialistica. Funzioni ideali al livello corrente, diagnostiche di Contracts separate. Non si introduce un concetto di copia in SECURITY.

## SEC-01 — SecurityGoal
Obiettivo riutilizzabile autonomo, estendibile, non categoria STRIDE.

```yaml ddta-ontology-candidate
record: class
module: security
iri: security:SecurityGoal
status: proposed
label:
  en: Security Goal
  it: Obiettivo di sicurezza
definition:
  en: A desired security objective.
  it: Obiettivo di sicurezza.
```

## SEC-02 — Goal richiesti
`requiresGoal` 0..*, direttamente su entità. Per i dati contrattuali sono ammessi Contract (risultato complessivo) e ContractElement (anche composto). Scope iniziale System, Function, ProcessStep, Resource, StoredContent, Contract, ContractElement. Nessuna protezione dedotta dalla sola richiesta. Un goal rimane richiesto se il tipo della risorsa cambia. Non si distribuiscono automaticamente i goal richiesti, né si aggregano quelli degli elementi sul Contract. Gli effetti possono generare coperture derivate esclusivamente secondo SEC-07. Le dichiarazioni possono coesistere. Un requisito aggregato è distinto dalla somma dei requisiti delle parti.

```yaml ddta-ontology-candidate
record: object-properties
module: security
owner: security:SecurityGoal
properties:
- iri: security:requiresGoal
  status: proposed
  domain:
    unionOf:
    - ddta:System
    - ddta:Function
    - ddta:ProcessStep
    - ddta:Resource
    - ddta:StoredContent
    - ddta:Contract
    - ddta:ContractElement
  range: security:SecurityGoal
  label:
    en: requires goal
    it: richiede obiettivo
  definition:
    en: Declares a required goal on an explicit entity.
    it: Dichiara un goal richiesto su un’entità.
```

## SEC-03 — SecurityEffect
Conoscenza specialistica, non istanza dichiarata dal progettista. Identifica un effetto distinguibile da altri effetti sullo stesso goal.

```yaml ddta-ontology-candidate
record: class
module: security
iri: security:SecurityEffect
status: proposed
label:
  en: Security Effect
  it: Effetto di sicurezza
definition:
  en: A reusable ideal effect on a representation.
  it: Effetto ideale riutilizzabile sulla rappresentazione.
```

```yaml ddta-ontology-candidate
record: object-properties
module: security
owner: security:SecurityEffect
properties:
- iri: security:hasGoal
  status: proposed
  domain: security:SecurityEffect
  range: security:SecurityGoal
  label:
    en: has goal
    it: ha obiettivo
  definition:
    en: Identifies the goal of the effect.
    it: Identifica il goal dell’effetto.
- iri: security:referenceTarget
  status: proposed
  domain: security:SecurityEffect
  range:
    unionOf:
    - ddta:Contract
    - ddta:ContractElement
  label:
    en: reference target
    it: elemento di riferimento
  definition:
    en: Identifies the reference output contract or element affected.
    it: Identifica il contratto di output di riferimento o il suo elemento interessato.
```

Il target esplicito può essere l'intero contratto di output di riferimento o un suo elemento, anche composto. Per un contratto intero la garanzia riguarda il risultato complessivo, non ogni parte isolatamente. Per una firma il target è la rappresentazione sottoscritta, non la firma isolata. La corrispondenza concreta è risolta da Contracts o dalla struttura documentata; nessun target indovinato.

## SEC-04 — Applicazione e rimozione
Dichiarazioni sul tipo funzionale, ereditate dalla funzione concreta attraverso una catena OWL. `removesEffect` indica l'effetto specifico, non cancella un goal o tutte le protezioni che lo riguardano. L'inferenza OWL acquisisce la dichiarazione, non identifica automaticamente l'istanza da terminare.

```yaml ddta-ontology-candidate
record: object-properties
module: security
owner: security:SecurityEffect
properties:
- iri: security:appliesEffect
  status: proposed
  domain:
    unionOf:
    - ddta:FunctionType
    - ddta:Function
  range: security:SecurityEffect
  label:
    en: applies effect
    it: applica effetto
  definition:
    en: appliesEffect on the resulting representation.
    it: Applica l’effetto alla rappresentazione risultante.
  propertyChainAxiom:
  - ddta:hasFunctionType
  - security:appliesEffect
```

```yaml ddta-ontology-candidate
record: object-properties
module: security
owner: security:SecurityEffect
properties:
- iri: security:removesEffect
  status: proposed
  domain:
    unionOf:
    - ddta:FunctionType
    - ddta:Function
  range: security:SecurityEffect
  label:
    en: removes effect
    it: rimuove effetto
  definition:
    en: removesEffect on the resulting representation.
    it: Rimuove l’effetto pertinente dalla rappresentazione risultante.
  propertyChainAxiom:
  - ddta:hasFunctionType
  - security:removesEffect
```

## SEC-05 — Protezione del contesto
Una tipologia di risorsa dichiara il goal protetto. L’inferenza lo associa alla risorsa, non al dato in output. Canale: transito; store: permanenza, solo se la risorsa fornisce davvero una propria protezione dichiarata. Uno store che contiene blob cifrati non è per questo un provider crittografico.

```yaml ddta-ontology-candidate
record: object-properties
module: security
owner: security:SecurityGoal
properties:
- iri: security:protectsGoal
  status: proposed
  domain:
    unionOf:
    - ddta:ResourceType
    - ddta:Resource
  range: security:SecurityGoal
  label:
    en: protects goal
    it: protegge obiettivo
  definition:
    en: Declares a goal protected in the resource context.
    it: Dichiara un goal protetto nel contesto della risorsa.
  propertyChainAxiom:
  - ddta:hasResourceType
  - security:protectsGoal
```

## SEC-06 — Goal iniziali

```yaml ddta-ontology-candidate
record: named-individuals
module: security
status: proposed
class: security:SecurityGoal
individuals:
- iri: security:Confidentiality
  label:
    en: Confidentiality
    it: Confidenzialità
- iri: security:Integrity
  label:
    en: Integrity
    it: Integrità
- iri: security:Availability
  label:
    en: Availability
    it: Disponibilità
```

## Analisi
Seguire il percorso informativo ricavato da CORE/PROCESS/DATA. L'identità condivisa di ContractElement descrive la medesima rappresentazione prevista quando la provenienza è univoca; isDerivedFrom indica trasformazione, non preservazione. Il goal richiesto è indipendente dai contributi riconosciuti. Conservare origine e ambito delle protezioni. Consultare i mapping esterni già disponibili per candidati, senza dedurre automaticamente minacce o efficacia reale. Vedere DDTA_SECURITY_ANALYSIS.md.

## Standard specialistico
Le dichiarazioni devono rispettare [DDTA_SECURITY_SPECIALIST_STANDARD.md](DDTA_SECURITY_SPECIALIST_STANDARD.md), SEC-EXT-01–08. SEC-07 estende le schede R2 con il vocabolario della copertura dichiarata.

## Politiche associate a pattern (R4)
Oltre alle dichiarazioni puntuali, una politica dichiarativa può richiedere un goal sulle occorrenze riconosciute di un pattern, con un ambito esplicito. Vedere [DDTA_SECURITY_POLICIES.md](DDTA_SECURITY_POLICIES.md). Nessuna nuova classe o relazione OWL.


## SEC-07 — Semantica della copertura delle strutture composte (candidata)

L’esperto dichiara la semantica sul singolo SecurityEffect. `TargetOnly` limita la
copertura al target; `IncludedDescendants` comprende ricorsivamente gli elementi
inclusi nella rappresentazione protetta. L'assenza di dichiarazione non autorizza
coperture derivate. La composizione deve descrivere la rappresentazione protetta,
non una semplice associazione logica. L'esperto deve scegliere un target più
ristretto se solo una parte è protetta. Nessuna propagazione verso antenati,
fratelli o rappresentazioni trasformate. Una copertura derivata mantiene
l'identità della protezione originaria e il percorso di inclusione, non è un
nuovo meccanismo. La firma rende verificabile l'integrità della struttura
sottoscritta, non la rende immutabile né firma autonomamente ciascuna parte.
Il vocabolario è estendibile; un nuovo individuo non implica automaticamente
un nuovo algoritmo supportato. Cardinalità documentale: 0..1 semantica per effetto.
Le protezioni contestuali `protectsGoal` e i requisiti `requiresGoal` restano invariati.

```yaml ddta-ontology-candidate
record: class
module: security
iri: security:CoverageSemantics
status: proposed
label:
  en: Coverage Semantics
  it: Semantica di copertura
definition:
  en: A declared interpretation of the structural coverage of an effect.
  it: Interpretazione dichiarata della copertura strutturale di un effetto.
```

```yaml ddta-ontology-candidate
record: object-properties
module: security
owner: security:SecurityEffect
properties:
- iri: security:hasCoverageSemantics
  status: proposed
  domain: security:SecurityEffect
  range: security:CoverageSemantics
  label:
    en: has coverage semantics
    it: ha semantica di copertura
  definition:
    en: Identifies the declared structural coverage of the effect.
    it: Identifica la copertura strutturale dichiarata dell’effetto.
```

```yaml ddta-ontology-candidate
record: named-individuals
module: security
status: proposed
class: security:CoverageSemantics
individuals:
- iri: security:TargetOnly
  label:
    en: Target only
    it: Solo target
- iri: security:IncludedDescendants
  label:
    en: Included descendants
    it: Discendenti inclusi
```

In questa consegna è validato il vocabolario e l'authoring; l'esecuzione delle
coperture derivate è ancora da integrare nel motore. Non è introdotta una catena
OWL che distribuisca effetti indiscriminatamente.
