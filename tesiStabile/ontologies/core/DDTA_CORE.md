# DDTA — Ontologia CORE: architettura concettuale e classi fondamentali

Questo documento costituisce la **guida di definizione del DDTA CORE**. Il vocabolario autorevole è dichiarato nelle schede mediante blocchi `yaml ddta-ontology`; i vincoli documentali sono dichiarati direttamente in SHACL nei blocchi `turtle ddta-shacl`. I due grafi normativi sono esportati separatamente. Le query SPARQL, i grafici Mermaid e gli esempi illustrativi non confluiscono nel vocabolario OWL né nel grafo degli Shape.

<a id="ddta-core-index"></a>

## Indice navigabile

- [Parte I — Fondamenti e obiettivi](#ddta-core-part-i)
  - [1. Architettura concettuale](#ddta-core-01)

- [Parte II — Definizione del vocabolario](#ddta-core-part-ii)
  - [2. Scheda ontologica — System](#ddta-core-02)
  - [3. Scheda ontologica — Function](#ddta-core-03)
  - [4. Scheda ontologica — Environment](#ddta-core-04)
  - [5. Scheda ontologica — Resource](#ddta-core-05)
  - [6. Espansione del micro-CORE](#ddta-core-06)
  - [7. Scheda ontologica — Contract](#ddta-core-07)
  - [8. Scheda ontologica — ContractElement](#ddta-core-08)
  - [9. Scheda ontologica — Store](#ddta-core-09)
  - [10. Scheda ontologica — StoredContent](#ddta-core-10)
  - [11. Scheda ontologica — Boundary](#ddta-core-11)
  - [12. Scheda ontologica — CommunicationFunction](#ddta-core-12)
  - [13. Scheda ontologica — CommunicationChannel](#ddta-core-13)
  - [14. Scheda ontologica — Process](#ddta-core-14)
  - [15. Scheda ontologica — ProcessStep](#ddta-core-15)

- [Parte III — Caratterizzazione semantica ed estendibilità](#ddta-core-part-iii)
  - [16. Caratterizzazione semantica dei contenuti](#ddta-core-19)
  - [17. Caratterizzazione funzionale e contratti di riferimento](#ddta-core-20)
  - [18. Provenienza informativa e tipologie funzionali inverse](#ddta-core-21)
  - [Caratterizzazione semantica delle risorse](#ddta-core-resource-type)

- [Parte IV — Esempi integrativi](#ddta-core-part-iv)
  - [19. Esempi integrativi del modello CORE](#ddta-core-16)
  - [20. Esempi di estensione e analisi di sicurezza](#ddta-core-17)

- [Parte V — Generazione ed interoperabilità](#ddta-core-part-v)
  - [21. Generazione del vocabolario OWL/Turtle](#ddta-core-18)

In VS Code è possibile usare anche la vista Outline. Le ancore sono identificatori stabili per i collegamenti interni; in una futura conversione per la tesi dovranno essere mantenute o tradotte in riferimenti LaTeX.

**Lettura e riproducibilità.** Il documento è parte integrante della documentazione metodologica. Gli esempi ontologici dotati di grafico sono delimitati da marcatori `DDTA-STUDY-EXAMPLE`; ciascuno contiene un Turtle autonomo e il Mermaid generato dal Visualization Tool secondo la guida grafica. I frammenti di ragionamento, gli Shape, le query e gli esempi negativi possono non avere un diagramma. Le spiegazioni architetturali e le ipotesi specialistiche non formalizzate sono presentate come testo, tabelle o figure statiche esplicitamente identificate; non vengono simulate con relazioni RDF inesistenti.

<a id="ddta-core-part-i"></a>

## Parte I — Fondamenti e obiettivi

<a id="ddta-core-01"></a>

### 1. Architettura concettuale

[Torna all’indice](#ddta-core-index)

DDTA distingue due livelli complementari:

- **Logico — COSA:** capacità, requisiti, contratti, interazioni previste, risorse e confini logici.
- **Realizzativo — COME:** processi e attività attraverso i quali le capacità possono essere realizzate.

Questa distinzione riguarda il contenuto semantico, non l'ordine di documenti MR, Decision e FR. Una descrizione può contenere informazioni appartenenti a entrambi i livelli.

| Livello | Costrutti |
|---|---|
| Logico (COSA) | System, Function, Contract; Environment, Resource, Store, StoredContent; Boundary, CommunicationFunction, CommunicationChannel |
| Operativo (COME) | Process, ProcessStep; `realizesFunction` collega la specifica operativa alla funzione |

Schema concettuale dell’architettura: i nomi in tabella sono classi, non individui del progetto.

#### 1.1 Modello funzionale

Un `System` offre funzioni tramite `providesFunction`, con ruoli specificabili attraverso `hasPrimaryFunction` e `hasSupportFunction`. L'associazione `hasOperationalEnvironment` indica il contesto operativo previsto. `Environment` rende disponibili `Resource` mediante `makesAvailable`, senza implicare che un sistema le utilizzi, che esse siano operative o che appartengano automaticamente a un suo confine.

Una `Function` identifica una capacità o responsabilità, indipendentemente dal processo che la realizza. Può essere decomposta mediante `hasSubFunction`; i vincoli di precedenza tra funzioni sono espressi da `mustPrecede`, anche quando le funzioni appartengono a sistemi distinti. I contratti di ingresso e uscita sono associati mediante `hasInputContract` e `hasOutputContract`. La caratterizzazione tramite `FunctionType` consente di associare alle funzioni conoscenza semantica riutilizzabile, eventualmente specialistica e indipendente dallo specifico sistema progettato, comprese le associazioni tra tipi funzionali inversi (`isInverseFunctionOf`, scheda 18), senza asserire l'inversione delle singole funzioni del sistema.

#### 1.2 Contratti, contenuti e memorizzazione

`Contract` specifica requisiti relativi agli ingressi o alle uscite attese di una `Function`; i suoi `ContractElement` possono descrivere elementi richiesti o facoltativi tramite `minOccurs` e `maxOccurs`. Un contratto non coincide con il contenuto concretamente scambiato, con una codifica o con un protocollo. I contratti non sono associati direttamente al canale.

`ContractElement` e `StoredContent` possono avere zero o più caratterizzazioni semantiche mediante `hasContentType` ([scheda 16](#ddta-core-19)). Le categorie `ContentType` sono estendibili da moduli specialistici e non implicano garanzie di sicurezza. La provenienza informativa diretta tra elementi di contratto può essere documentata tramite `isDerivedFrom` ([scheda 18](#ddta-core-21)), senza attribuire al risultato le caratterizzazioni della sorgente.

`Store` è una sottoclasse di `Resource` e rappresenta un deposito logico, indipendentemente da persistenza, tecnologia o supporto fisico. La proprietà `stores` collega uno `Store` sia a un altro `Store` sia a uno `StoredContent`. `StoredContent` identifica un contenuto e non è una sottoclasse di `Store`. `stores` non è transitiva.

Le risorse, inclusi depositi e canali, possono avere caratterizzazioni semantiche facoltative mediante `hasResourceType`, estendibili da moduli specialistici senza alterarne l’identità strutturale ([caratterizzazione delle risorse](#ddta-core-resource-type)).

#### 1.3 Comunicazione e confini

`CommunicationFunction` è una specializzazione di `Function` e descrive la capacità di comunicare. `CommunicationChannel` è una specializzazione di `Resource` e rappresenta un collegamento direzionale previsto. Una `CommunicationFunction` può essere associata a un canale mediante `usesChannel`, senza specificarne il ruolo, oppure dichiararne l’utilizzo mediante `usesChannelForInput` (ricezione) o `usesChannelForOutput` (trasmissione). `hasSource` e `hasDestination` identificano rispettivamente la risorsa sorgente e quella destinataria del canale. Un canale A→B non implica l’esistenza del canale B→A; nessuna di queste relazioni rappresenta una comunicazione già avvenuta. I contratti di input e output restano indipendenti dalla dichiarazione dei canali.

`Boundary` è un confine logico associato a un `System` mediante `hasBoundary`. La relazione `encloses` identifica le `Resource` e gli altri `Boundary` direttamente racchiusi nel confine; i confini possono sovrapporsi o essere annidati esplicitamente, senza cicli. Il contenimento indiretto può essere ricostruito mediante interrogazioni, senza rendere la proprietà transitiva. L'appartenenza a un `Boundary` non si propaga automaticamente attraverso `stores` e non garantisce proprietà crittografiche o altre misure di sicurezza. Per l'analisi dei confini si può applicare la convenzione locale di completezza definita nella scheda 11, distinta dalla semantica OWL Open World.

#### 1.4 Modello dei processi

Un `Process` descrive l'organizzazione operativa prevista e non una singola esecuzione. `realizesFunction` indica quale funzione è destinato a realizzare, senza dimostrare conformità ai contratti. `hasStep` collega il processo ai suoi `ProcessStep`; `hasNextStep` descrive possibili successioni dirette. La struttura degli Step non è necessariamente uno-a-uno con la decomposizione delle funzioni.

Il CORE **non definisce** le guardie, la semantica di alternative o parallelismo, la sincronizzazione di rami, l'attivazione dei processi o un modello di esecuzione. Queste informazioni potranno essere aggiunte da un'ontologia specializzata che riutilizzi gli stessi processi e Step. Riferimenti al codice e alle implementazioni concrete richiedono ulteriore modellazione, senza presupporre una proprietà `implementedBy` nel vocabolario corrente.

#### 1.5 Principi di interpretazione

- Le identità logiche di funzioni, processi, risorse e contenuti rimangono distinte.
- Una relazione documentata non prova l'esecuzione o la conformità operativa.
- Dominio e range OWL consentono inferenze di appartenenza di classe; i controlli SHACL verificano soltanto gli obblighi documentali esplicitamente dichiarati.
- L'assenza di una tripla RDF non dimostra in generale la falsità dell'affermazione; eventuali convenzioni locali di completezza devono essere dichiarate.
- Ogni proprietà viene definita in una sola scheda. Le altre schede possono citarla e interrogarla senza ridefinirla.

#### 1.6 Interoperabilità e validazione dichiarativa

Il Markdown è la sorgente di authoring; OWL/RDF, SHACL e SPARQL sono i linguaggi standard di interscambio. Le definizioni ontologiche YAML sono esportate in OWL/Turtle. I controlli SHACL sono scritti direttamente in Turtle ed estratti senza traduzione semantica; le query di ricerca sono espresse in SPARQL. Le convenzioni grafiche YAML rimangono specifiche del Visualization Tool.

I vincoli di authoring CORE sono valutati sul grafo documentale originale, composto con le dichiarazioni ontologiche necessarie a riconoscere le sottoclassi, senza materializzazione delle inferenze di dominio e range. Il grafo degli Shape è separato. I risultati riportano la severità SHACL; `sh:Violation` blocca la validazione DDTA, `sh:Warning` e `sh:Info` sono riportati senza bloccarla. Per riprodurre i risultati su strumenti esterni occorre usare gli stessi grafi, lo stesso regime di inferenza e un motore compatibile con SHACL Core e SHACL-SPARQL.

#### Estensione semantica del nucleo fondante — percorso di lettura

CORE, PROCESS e DATA forniscono punti di estensione riutilizzabili. Un modulo specialistico aggiunge conoscenza alle identità del progetto mediante classi, proprietà o tipologie, secondo il significato che occorre rappresentare; non deve necessariamente ridefinire le entità né dipendere da tutte le altre specializzazioni. Il fatto che un contratto di riferimento sia disponibile non lo rende obbligatorio per una funzione concreta. Un pattern riconosce una configurazione documentata, mentre una regola di analisi ne valuta condizioni ulteriori: nessuno dei due va confuso con una nuova classe OWL.

Per il percorso concettuale si leggano le sezioni 16–18 e 20.5–20.6. La [guida di documentazione](../../DDTA_DOCUMENTATION_GUIDE.md) espone il procedimento riutilizzabile; [CRYPTOGRAPHY](../cryptography/DDTA_CRYPTOGRAPHY.md) ne costituisce il primo caso specialistico sperimentale, con contratti di riferimento e query di riconoscimento. La generalizzazione di questo procedimento ai processi non presuppone che esistano già un tipo di processo, un contratto operativo di riferimento o un motore generale di pattern.

#### 1.7 Il micro-CORE

<!-- DDTA-STUDY-EXAMPLE-MICRO-CORE view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/study#> .
ex:ExampleSystem a ddta:System ; ddta:providesFunction ex:ExampleFunction ; ddta:hasOperationalEnvironment ex:ExampleEnvironment .
ex:ExampleFunction a ddta:Function .
ex:ExampleEnvironment a ddta:Environment ; ddta:makesAvailable ex:ExampleResource .
ex:ExampleResource a ddta:Resource .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_6c26947f76763e["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#45845B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#45845B'>ExampleEnvironment</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#45845B'>ddta:Environment</span></div>"]
        direction TB
        subgraph G_2f7bcd397043ae["Associated Systems"]
            direction TB
            subgraph O_6b1c0af213b6c9["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#2563EB'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#2563EB'>ExampleSystem</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#2563EB'>ddta:System</span></div>"]
                direction LR
                subgraph G_bb848ad25223b0["Not Yet Defined"]
                    direction LR
                    O_be1f393ddb8fdf("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>ExampleFunction</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span></div>")
                end
            end
        end
        subgraph G_a08fd7f7746a6c["Available Resources"]
            direction TB
            subgraph G_d28de7ab5cc667[" "]
                direction TB
                O_571519b9588730["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#111827'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#111827'>ExampleResource</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#111827'>ddta:Resource</span></div>"]
                G_b60bead86e06f7["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IiM0NTg0NUIiIHN0cm9rZS13aWR0aD0iMS43NSIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48cmVjdCB4PSIzIiB5PSIyLjUiIHdpZHRoPSIxOCIgaGVpZ2h0PSI4IiByeD0iMS41Ii8+PHJlY3QgeD0iMyIgeT0iMTMuNSIgd2lkdGg9IjE4IiBoZWlnaHQ9IjgiIHJ4PSIxLjUiLz48Y2lyY2xlIGN4PSI2LjUiIGN5PSI2LjUiIHI9Ii42IiBmaWxsPSIjNDU4NDVCIiBzdHJva2U9Im5vbmUiLz48Y2lyY2xlIGN4PSI2LjUiIGN5PSIxNy41IiByPSIuNiIgZmlsbD0iIzQ1ODQ1QiIgc3Ryb2tlPSJub25lIi8+PHBhdGggZD0iTTEwIDYuNWg3TTEwIDE3LjVoNyIvPjwvc3ZnPg==' width='32' height='32'/>Other Resources"]
                O_571519b9588730 ~~~ G_b60bead86e06f7
            end
        end
    end
    classDef DDTA_C_ec3c1934ce4a fill:#E8F1FF,stroke:#2563EB,color:#2563EB,stroke-width:1.5px
    class O_6b1c0af213b6c9 DDTA_C_ec3c1934ce4a
    classDef DDTA_C_764b3983e628 fill:#E8F1FF,stroke:#2563EB,color:#2563EB,stroke-width:1.5px,stroke-dasharray:5 4
    class G_bb848ad25223b0 DDTA_C_764b3983e628
    classDef DDTA_C_47a0c203a3c4 fill:#EAF5EC,stroke:#45845B,color:#45845B,stroke-width:1.5px
    class G_2f7bcd397043ae,G_a08fd7f7746a6c,O_6c26947f76763e DDTA_C_47a0c203a3c4
    classDef DDTA_C_f87c22e49ae1 fill:#EAF5EC,stroke:#45845B,color:#45845B,stroke-width:1.5px,stroke-dasharray:5 4
    class G_d28de7ab5cc667 DDTA_C_f87c22e49ae1
    classDef DDTA_C_069d7d57acd8 fill:#FFFFFF,stroke:#111827,color:#111827,stroke-width:1.5px
    class O_571519b9588730 DDTA_C_069d7d57acd8
    classDef DDTA_C_1a97e3c85c24 fill:#FFFFFF,stroke:#374151,color:#374151,stroke-width:1.5px
    class O_be1f393ddb8fdf DDTA_C_1a97e3c85c24
    classDef DDTA_C_dd44c4d967c8 fill:transparent,stroke:transparent,stroke-width:0px
    class G_b60bead86e06f7 DDTA_C_dd44c4d967c8
    linkStyle 0 stroke:transparent,stroke-width:0px,opacity:0
```

<!-- /DDTA-STUDY-EXAMPLE -->

L’esempio rende concreti i tre collegamenti; il ruolo primario o di supporto non è ancora specificato (proiezione Not Yet Defined).

| Soggetto | Relazione | Oggetto |
|---|---|---|
| `System` | `providesFunction` | `Function` |
| `System` | `hasOperationalEnvironment` | `Environment` |
| `Environment` | `makesAvailable` | `Resource` |

Il diagramma del micro-CORE evidenzia tre collegamenti fondamentali, senza esaurire le proprietà delle schede 2–5.

---

<a id="ddta-core-part-ii"></a>

## Parte II — Definizione del vocabolario

<a id="ddta-core-02"></a>

### 2. Scheda ontologica — `System`

[Torna all’indice](#ddta-core-index)

#### 2.1 Identificazione e definizione

```yaml ddta-ontology
record: class
module: core
iri: ddta:System
status: approved
label:
  en: System
  it: Sistema
definition:
  en: >-
    An identifiable set of organized elements that provides
    or supports capabilities. A system is distinct from the
    environment in which it operates.
  it: >-
    Un insieme identificabile di elementi organizzati per
    offrire o supportare capacità. Il sistema è distinto
    dall'ambiente nel quale opera.
```

#### 2.2 Relazioni

```yaml ddta-ontology
record: object-properties
module: core
owner: ddta:System
properties:
  - iri: ddta:providesFunction
    status: approved
    domain: ddta:System
    range: ddta:Function
    label:
      en: provides function
      it: offre una funzione
    definition:
      en: >-
        Relates a system to a capability it provides.
      it: >-
        Collega un sistema a una capacità che esso offre.

  - iri: ddta:hasPrimaryFunction
    status: approved
    subPropertyOf: ddta:providesFunction
    domain: ddta:System
    range: ddta:Function
    label:
      en: has primary function
      it: ha una funzione primaria
    definition:
      en: >-
        Relates a system to a function that has a primary role
        for that system.
      it: >-
        Collega un sistema a una funzione che svolge un ruolo
        primario rispetto a quel sistema.

  - iri: ddta:hasSupportFunction
    status: approved
    subPropertyOf: ddta:providesFunction
    domain: ddta:System
    range: ddta:Function
    label:
      en: has support function
      it: ha una funzione di supporto
    definition:
      en: >-
        Relates a system to a function that has a supporting
        role for that system.
      it: >-
        Collega un sistema a una funzione che svolge un ruolo
        di supporto rispetto a quel sistema.

  - iri: ddta:hasOperationalEnvironment
    status: approved
    domain: ddta:System
    range: ddta:Environment
    label:
      en: has operational environment
      it: ha un ambiente operativo
    definition:
      en: >-
        Relates a system to an environment in which it is
        intended to operate, without asserting actual execution.
      it: >-
        Collega un sistema a un ambiente nel quale è previsto
        che operi, senza affermare un'esecuzione effettiva.
```

**Lettura delle relazioni.** `providesFunction` rappresenta la relazione generale attraverso cui un `System` offre una `Function`. `hasPrimaryFunction` e `hasSupportFunction` specializzano questa relazione mediante `rdfs:subPropertyOf`, distinguendo rispettivamente le funzioni primarie e quelle di supporto. Entrambe implicano `providesFunction` secondo la semantica RDFS.

I ruoli *primario* e *di supporto* sono relativi alla relazione tra `System` e `Function`, non costituiscono caratteristiche intrinseche della funzione. La stessa `Function` può quindi assumere ruoli differenti rispetto a sistemi diversi, senza richiedere classi separate `PrimaryFunction` e `SupportFunction`.

`hasOperationalEnvironment` associa un `System` all'`Environment` nel quale è previsto il suo funzionamento. Questa relazione non implica contenimento, proprietà delle risorse, disponibilità operativa effettiva o avvenuta esecuzione del sistema.

#### 2.3 Interrogazioni SPARQL

Le interrogazioni SPARQL recuperano le relazioni funzionali e ambientali dichiarate per un individuo della classe `System`.

Le query utilizzano il prefisso `ddta:` e l'individuo `ex:ExampleSystem` come soggetto di esempio. L'IRI di quest'ultimo viene sostituito con quello del sistema interrogato.

##### Q-SYS-01 — Funzioni offerte dal sistema

**Scopo:** recuperare tutte le funzioni offerte dal sistema, comprese quelle dichiarate come primarie o di supporto.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?function
WHERE {
    ex:ExampleSystem
        (ddta:providesFunction|
         ddta:hasPrimaryFunction|
         ddta:hasSupportFunction) ?function .
}
```

La query utilizza un *property path* SPARQL che considera esplicitamente le tre proprietà. Il risultato non dipende dalla materializzazione delle inferenze `rdfs:subPropertyOf`.

##### Q-SYS-02 — Funzioni primarie

**Scopo:** recuperare le funzioni dichiarate come primarie rispetto al sistema.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?function
WHERE {
    ex:ExampleSystem ddta:hasPrimaryFunction ?function .
}
```

##### Q-SYS-03 — Funzioni di supporto

**Scopo:** recuperare le funzioni dichiarate come funzioni di supporto rispetto al sistema.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?function
WHERE {
    ex:ExampleSystem ddta:hasSupportFunction ?function .
}
```

##### Q-SYS-04 — Ambienti operativi

**Scopo:** recuperare gli ambienti operativi associati al sistema.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?environment
WHERE {
    ex:ExampleSystem
        ddta:hasOperationalEnvironment ?environment .
}
```

##### Interpretazione dei risultati

Le query restituiscono i collegamenti presenti nel grafo RDF interrogato. I risultati possono comprendere anche relazioni inferite quando il motore SPARQL opera su un grafo che contiene tali inferenze o utilizza un regime di entailment appropriato. Per *entailment* (conseguenza logica) si intende l’insieme delle conseguenze riconosciute secondo una semantica dichiarata. Ad esempio, se `CommunicationFunction` è sottoclasse di `Function`, una funzione comunicativa è anche una `Function` secondo RDFS. Una ricerca senza inferenze RDFS non ricava necessariamente questo tipo aggiuntivo; RDFS riconosce gerarchie, domini e range, mentre i regimi OWL considerano gli assiomi OWL secondo la semantica adottata. I fatti dichiarati e quelli inferiti vanno distinti.

L'assenza di risultati non dimostra l'inesistenza delle relazioni nel sistema reale. Indica che le corrispondenti informazioni non sono disponibili nel grafo interrogato, secondo la semantica adottata.

Le interrogazioni sono parte della documentazione verificabile dell'ontologia. I blocchi `sparql` sono distinti dalle dichiarazioni ontologiche e non contribuiscono alla generazione del Turtle.

#### 2.4 Vincoli di completezza documentale

| Controllo | Cardinalità | Stato |
|---|---|---|
| Funzioni primarie di `System` | `1..*` | Obbligatorio |
| Funzioni di supporto di `System` | `0..*` | Facoltativo |
| Ambienti operativi associati | Non definita | Nessun vincolo di presenza |

La presenza di almeno una funzione primaria soddisfa anche il requisito di almeno una funzione offerta, poiché `hasPrimaryFunction` è sottoproprietà di `providesFunction`.

##### Controllo SHACL

Il vincolo obbligatorio è identificato da `SYS-PRIMARY-01` e verifica che ogni individuo di `System` dichiari almeno una relazione `hasPrimaryFunction`.

##### Dichiarazione normativa SHACL

```turtle ddta-shacl
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .

ddta:SystemShape a sh:PropertyShape ;
    sh:targetClass ddta:System ;
    sh:path ddta:hasPrimaryFunction ;
    sh:minCount 1 ;
    sh:severity sh:Violation ;
    sh:message "SYS-PRIMARY-01: Il sistema deve dichiarare almeno una funzione primaria."@it ;
    sh:message "SYS-PRIMARY-01: System must declare at least one primary function."@en .
```

Il controllo è soddisfatto quando il grafo documentale contiene almeno una relazione `hasPrimaryFunction` per ciascun individuo di `System`. Non è necessaria la materializzazione delle inferenze RDFS.

#### 2.5 Esempio illustrativo (escluso dal TTL generato)

L'esempio rappresenta `DermaTriage` come individuo di `System`, associandolo alla funzione primaria `DermatologicalTriageEvaluation` e all'ambiente operativo `DermaTriageEnvironment`.

<!-- DDTA-STUDY-EXAMPLE-SHEET-02 view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix derma: <https://example.org/dermatriage#> .

derma:DermaTriage a ddta:System ;
    ddta:hasPrimaryFunction derma:DermatologicalTriageEvaluation ;
    ddta:hasOperationalEnvironment derma:DermaTriageEnvironment .

derma:DermatologicalTriageEvaluation a ddta:Function .
derma:DermaTriageEnvironment a ddta:Environment .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_519a4d4948931c["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#45845B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#45845B'>DermaTriageEnvironment</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#45845B'>ddta:Environment</span></div>"]
        direction TB
        subgraph G_b63cdac8f4b504["Associated Systems"]
            direction TB
            subgraph O_4e4fb84b4f576f["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#2563EB'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#2563EB'>DermaTriage</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#2563EB'>ddta:System</span></div>"]
                direction LR
                subgraph G_de5e082583e645["Primary Functions"]
                    direction LR
                    O_6fad5bb73e816b("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>DermatologicalTriageEvaluation</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span></div>")
                end
            end
        end
    end
    classDef DDTA_C_ec3c1934ce4a fill:#E8F1FF,stroke:#2563EB,color:#2563EB,stroke-width:1.5px
    class O_4e4fb84b4f576f DDTA_C_ec3c1934ce4a
    classDef DDTA_C_764b3983e628 fill:#E8F1FF,stroke:#2563EB,color:#2563EB,stroke-width:1.5px,stroke-dasharray:5 4
    class G_de5e082583e645 DDTA_C_764b3983e628
    classDef DDTA_C_47a0c203a3c4 fill:#EAF5EC,stroke:#45845B,color:#45845B,stroke-width:1.5px
    class G_b63cdac8f4b504,O_519a4d4948931c DDTA_C_47a0c203a3c4
    classDef DDTA_C_1a97e3c85c24 fill:#FFFFFF,stroke:#374151,color:#374151,stroke-width:1.5px
    class O_6fad5bb73e816b DDTA_C_1a97e3c85c24
```

<!-- /DDTA-STUDY-EXAMPLE -->

Dalla relazione `hasPrimaryFunction` e dall'assioma `rdfs:subPropertyOf` si ricava:

```turtle
derma:DermaTriage
    ddta:providesFunction derma:DermatologicalTriageEvaluation .
```

L'associazione all'ambiente operativo non implica che DermaTriage sia effettivamente in esecuzione.

Le dichiarazioni dell'esempio sono separate da quelle dell'ontologia CORE e non vengono incluse nel `core.ttl` generato.


---

<a id="ddta-core-03"></a>

### 3. Scheda ontologica — `Function`

[Torna all’indice](#ddta-core-index)

#### 3.1 Identificazione e definizione

```yaml ddta-ontology
record: class
module: core
iri: ddta:Function
status: approved
label:
  en: Function
  it: Funzione
definition:
  en: >-
    An identifiable capability or responsibility defined
    in terms of expected behavior or outcome, independently
    of the processes and technical components used to
    realize it. A function may be recursively decomposed
    into other functions and may participate in functional
    precedence constraints.
  it: >-
    Una capacità o responsabilità identificabile, definita
    in termini di comportamento o risultato atteso,
    indipendentemente dai processi e dai componenti tecnici
    utilizzati per realizzarla. Una funzione può essere
    decomposta ricorsivamente in altre funzioni e
    partecipare a vincoli di precedenza funzionale.
```

Una `Function` rappresenta una capacità logica del sistema, indipendente dalla particolare modalità utilizzata per realizzarla.

La stessa funzione può essere realizzata da processi differenti, mantenendo la propria identità funzionale purché rimangano invariati il significato della capacità e i requisiti che la definiscono.

Le funzioni possono essere primarie o di supporto rispetto a un `System`. Tali ruoli sono rappresentati dalle relazioni `hasPrimaryFunction` e `hasSupportFunction`, definite nella scheda `System`, e non costituiscono sottoclassi di `Function`.

#### 3.2 Relazioni

```yaml ddta-ontology
record: object-properties
module: core
owner: ddta:Function
properties:
  - iri: ddta:hasSubFunction
    status: approved
    domain: ddta:Function
    range: ddta:Function
    label:
      en: has subfunction
      it: ha una sottofunzione
    definition:
      en: >-
        Relates a function to one of its direct
        constituent functions within a functional
        decomposition.
      it: >-
        Collega una funzione a una delle funzioni
        che costituiscono direttamente la sua
        decomposizione funzionale.

  - iri: ddta:mustPrecede
    status: approved
    domain: ddta:Function
    range: ddta:Function
    label:
      en: must precede
      it: deve precedere
    definition:
      en: >-
        Specifies a mandatory functional precedence between two functions, independently of their system membership
        or participation in the same functional decomposition.
      it: >-
        Specifica una precedenza funzionale obbligatoria tra due funzioni, indipendentemente
        dalla loro appartenenza allo stesso sistema o alla stessa decomposizione funzionale.

  - iri: ddta:hasInputContract
    status: approved
    domain: ddta:Function
    range: ddta:Contract
    label:
      en: has input contract
      it: ha un contratto di ingresso
    definition:
      en: >-
        Relates a function to a contract specifying
        requirements and constraints on its inputs.
      it: >-
        Collega una funzione a un contratto che
        specifica requisiti e vincoli relativi
        ai suoi ingressi.

  - iri: ddta:hasOutputContract
    status: approved
    domain: ddta:Function
    range: ddta:Contract
    label:
      en: has output contract
      it: ha un contratto di uscita
    definition:
      en: >-
        Relates a function to a contract specifying
        requirements and constraints on its
        expected outputs.
      it: >-
        Collega una funzione a un contratto che
        specifica requisiti e vincoli relativi
        alle sue uscite attese.
```


**Lettura delle relazioni.**

`hasSubFunction` rappresenta la decomposizione diretta di una `Function` in altre funzioni. La decomposizione può essere ricorsiva: una sottofunzione può essere a sua volta decomposta.

La proprietà non è transitiva. Se `A` contiene direttamente `B` e `B` contiene direttamente `C`, non viene inferito `A hasSubFunction C`. Questa scelta preserva la distinzione tra i livelli della decomposizione. L'insieme delle sottofunzioni dirette e indirette può essere recuperato mediante percorsi SPARQL.

`mustPrecede` rappresenta un vincolo di precedenza funzionale obbligatorio tra due funzioni, anche se appartengono a sistemi differenti o a decomposizioni diverse. Non rappresenta la sequenza operativa degli Step di un `Process`, né descrive un'esecuzione effettivamente avvenuta. La precedenza non implica che la funzione successiva debba essere sempre attivata.

La proprietà non è transitiva. I vincoli documentali verificano l’assenza di cicli, senza richiedere una funzione composta comune.

La relazione `mustPrecede` collega direttamente le identità delle funzioni, senza richiedere una decomposizione funzionale comune. Il vincolo si interpreta nel contesto dell'attività alla quale partecipano entrambe le funzioni: la tripla RDF, da sola, non descrive una specifica esecuzione, un contesto di attivazione o un trasferimento di dati. Eventuali vincoli differenti secondo il contesto devono essere documentati separatamente.

`hasInputContract` e `hasOutputContract` collegano una `Function` ai contratti che specificano rispettivamente i requisiti sugli ingressi e sulle uscite attese.

Una funzione può dichiarare al massimo un contratto di ingresso e uno di uscita. Ciascuno descrive l’intera specifica informativa della propria direzione; elementi obbligatori, facoltativi e ripetibili sono espressi mediante ContractElement. L’assenza del contratto è ammessa durante la documentazione progressiva. La cardinalità non limita il numero di sorgenti, canali o funzioni che condividono un contratto.

I contratti appartengono alla specifica funzionale e definiscono gli elementi obbligatori, quelli facoltativi e gli eventuali vincoli applicabili. Non rappresentano i dati concretamente elaborati durante un'esecuzione.

Gli ingressi e le uscite operative dei processi sono distinti dai contratti della funzione, ma devono essere compatibili con essi affinché la realizzazione sia conforme.

La relazione `realizesFunction`, definita nella scheda `Process`, collega un processo alla funzione che è destinato a realizzare. La navigazione inversa permette di recuperare i processi associati a una funzione senza introdurre una proprietà inversa aggiuntiva.

La stessa `Function` può essere realizzata da processi differenti, che adottano modalità operative, algoritmi e implementazioni tecniche diverse, mantenendo invariati i requisiti funzionali definiti dai contratti.

Ogni `Process` che realizza una `Function` deve rispettarne i contratti di ingresso e di uscita per costituire una realizzazione conforme.

I processi possono differire negli ingressi effettivamente utilizzati e nelle uscite prodotte, purché tali differenze siano ammesse dai rispettivi contratti. Un processo può, ad esempio, non utilizzare un elemento facoltativo del contratto di ingresso oppure omettere un elemento facoltativo del contratto di uscita, a condizione che siano rispettati tutti i vincoli applicabili, comprese le eventuali condizioni associate alla presenza degli elementi facoltativi.

La dichiarazione `realizesFunction` identifica la funzione che il processo è destinato a realizzare, ma non costituisce, da sola, una prova di conformità. La conformità deve essere verificata rispetto ai contratti applicabili.

Processi conformi alla stessa `Function` possono comunque presentare caratteristiche differenti di prestazione, robustezza e sicurezza. La conformità funzionale non implica quindi equivalenza delle implementazioni né equivalenza delle loro proprietà non funzionali.



#### 3.3 Interrogazioni SPARQL

Le interrogazioni SPARQL recuperano la decomposizione funzionale, le precedenze, i contratti e i processi associati a una funzione.

Le query utilizzano il prefisso `ddta:` e l'individuo `ex:ExampleFunction` come soggetto di esempio. L'IRI viene sostituito con quello della funzione interrogata.

##### Q-FUN-01 — Sottofunzioni dirette

**Scopo:** recuperare le sottofunzioni direttamente associate alla funzione.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?subFunction
WHERE {
    ex:ExampleFunction
        ddta:hasSubFunction ?subFunction .
}
```

##### Q-FUN-02 — Decomposizione funzionale completa

**Scopo:** recuperare tutte le sottofunzioni raggiungibili attraverso uno o più livelli di decomposizione.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?subFunction
WHERE {
    ex:ExampleFunction
        ddta:hasSubFunction+ ?subFunction .
}
```

Il property path `hasSubFunction+` percorre ricorsivamente la decomposizione senza richiedere la transitività della proprietà OWL.

##### Q-FUN-03 — Precedenze funzionali

**Scopo:** recuperare le funzioni che devono precedere o seguire direttamente la funzione interrogata.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?relation ?function
WHERE {
    {
        ex:ExampleFunction
            ddta:mustPrecede ?function .
        BIND("successor" AS ?relation)
    }
    UNION
    {
        ?function
            ddta:mustPrecede ex:ExampleFunction .
        BIND("predecessor" AS ?relation)
    }
}
```

La query restituisce le precedenze esplicitamente rappresentate. Non calcola automaticamente la chiusura transitiva della relazione.

##### Q-FUN-04 — Contratti di ingresso

**Scopo:** recuperare i contratti che specificano gli ingressi della funzione.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?contract
WHERE {
    ex:ExampleFunction
        ddta:hasInputContract ?contract .
}
```

##### Q-FUN-05 — Contratti di uscita

**Scopo:** recuperare i contratti che specificano le uscite attese della funzione.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?contract
WHERE {
    ex:ExampleFunction
        ddta:hasOutputContract ?contract .
}
```

##### Q-FUN-06 — Processi che realizzano la funzione

**Scopo:** recuperare i processi che dichiarano di realizzare la funzione.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?process
WHERE {
    ?process
        ddta:realizesFunction ex:ExampleFunction .
}
```

##### Interpretazione dei risultati

Le query restituiscono le relazioni disponibili nel grafo RDF interrogato, comprese eventuali inferenze rese disponibili dal sistema di interrogazione.

La decomposizione funzionale e le precedenze rappresentano relazioni logiche, non attività concretamente eseguite.

La presenza di un contratto non dimostra che un processo lo rispetti.

La presenza di `realizesFunction` documenta l'associazione fra processo e funzione, ma non dimostra l'avvenuta esecuzione o la conformità dell'implementazione.

#### 3.4 Vincoli di completezza e coerenza documentale

##### Cardinalità

| Relazione | Cardinalità | Stato |
|---|---|---|
| Sottofunzioni dirette | `0..*` | Facoltativo |
| Contratti di ingresso | `0..1` | Facoltativo |
| Contratti di uscita | `0..1` | Facoltativo |
| Precedenze funzionali | `0..*` | Facoltativo |
| Processi realizzativi | `0..*` | Nessun vincolo di presenza |

Non sono imposte cardinalità minime universali per queste relazioni.

Una funzione può essere elementare, non richiedere ingressi informativi, non produrre uscite informative e non avere ancora un processo realizzativo dichiarato.

##### Controlli SHACL

| ID | Controllo |
|---|---|
| `FUN-02` | La decomposizione `hasSubFunction` non contiene cicli diretti o indiretti |
| `FUN-04` | Le precedenze `mustPrecede` non contengono cicli diretti o indiretti |
| `FUN-06` | `hasInputContract` e `hasOutputContract` collegano individui della classe `Contract` |
| `FUN-07` | Al massimo un contratto per ciascuna direzione |

I controlli sui cicli comprendono anche i collegamenti di una funzione verso sé stessa.

##### Dichiarazione normativa SHACL

```turtle ddta-shacl
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .

ddta:FunctionDecompositionCycleShape a sh:NodeShape ;
    sh:targetClass ddta:Function ;
    sh:targetSubjectsOf ddta:hasInputContract, ddta:hasOutputContract ;
    sh:severity sh:Violation ;
    sh:sparql [
        sh:message "FUN-02: La decomposizione funzionale contiene un ciclo."@it ;
        sh:message "FUN-02: Functional decomposition contains a cycle."@en ;
        sh:select """
            PREFIX ddta: <https://w3id.org/ddta/core#>
            SELECT $this WHERE { $this ddta:hasSubFunction+ $this . }
        """
    ] .

ddta:FunctionPrecedenceCycleShape a sh:NodeShape ;
    sh:targetClass ddta:Function ;
    sh:targetSubjectsOf ddta:hasInputContract, ddta:hasOutputContract ;
    sh:severity sh:Violation ;
    sh:sparql [
        sh:message "FUN-04: La precedenza funzionale contiene un ciclo."@it ;
        sh:message "FUN-04: Functional precedence contains a cycle."@en ;
        sh:select """
            PREFIX ddta: <https://w3id.org/ddta/core#>
            SELECT $this WHERE { $this ddta:mustPrecede+ $this . }
        """
    ] .

ddta:FunctionInputContractClassShape a sh:PropertyShape ;
    sh:targetClass ddta:Function ;
    sh:targetSubjectsOf ddta:hasInputContract, ddta:hasOutputContract ;
    sh:path ddta:hasInputContract ;
    sh:class ddta:Contract ;
    sh:severity sh:Violation ;
    sh:message "FUN-06: Il contratto di ingresso deve appartenere alla classe Contract."@it ;
    sh:message "FUN-06: The input contract must be a Contract."@en .

ddta:FunctionInputContractMaximumShape a sh:PropertyShape ;
    sh:targetClass ddta:Function ;
    sh:targetSubjectsOf ddta:hasInputContract, ddta:hasOutputContract ;
    sh:path ddta:hasInputContract ;
    sh:maxCount 1 ;
    sh:severity sh:Violation ;
    sh:message "FUN-07: È ammesso al massimo un contratto di ingresso."@it ;
    sh:message "FUN-07: At most one input contract is allowed."@en .

ddta:FunctionOutputContractClassShape a sh:PropertyShape ;
    sh:targetClass ddta:Function ;
    sh:targetSubjectsOf ddta:hasInputContract, ddta:hasOutputContract ;
    sh:path ddta:hasOutputContract ;
    sh:class ddta:Contract ;
    sh:severity sh:Violation ;
    sh:message "FUN-06: Il contratto di uscita deve appartenere alla classe Contract."@it ;
    sh:message "FUN-06: The output contract must be a Contract."@en .

ddta:FunctionOutputContractMaximumShape a sh:PropertyShape ;
    sh:targetClass ddta:Function ;
    sh:targetSubjectsOf ddta:hasInputContract, ddta:hasOutputContract ;
    sh:path ddta:hasOutputContract ;
    sh:maxCount 1 ;
    sh:severity sh:Violation ;
    sh:message "FUN-07: È ammesso al massimo un contratto di uscita."@it ;
    sh:message "FUN-07: At most one output contract is allowed."@en .
```

I controlli `FUN-02` e `FUN-04` individuano percorsi circolari nelle rispettive relazioni.

`FUN-06` verifica che i contratti collegati siano classificati come individui di `Contract` nel grafo documentale originale (anche attraverso sottoclassi dichiarate). Il range OWL `Contract` non equivale a questo controllo: se `hasInputContract` collega una funzione a un individuo dichiarato soltanto `StoredContent`, RDFS può inferire anche il tipo `Contract`. SHACL, prima di tale inferenza, segnala il tipo contrattuale non documentato. Un assioma di disgiunzione potrebbe rilevare un’inconsistenza tra tipi incompatibili, ma non sostituisce la verifica della documentazione mancante.

Gli Shape SHACL non vengono inclusi nel `core.ttl` dell'ontologia OWL, ma nel grafo separato destinato alla validazione.

#### 3.5 Esempio illustrativo (escluso dal TTL generato)

L'esempio rappresenta `ImagePreparation` come funzione composta dalle seguenti sottofunzioni:

- `ImageCropping`: ritaglio dell'immagine.
- `GrayscaleConversion`: conversione in scala di grigi.
- `ImageVectorization`: vettorizzazione dell'immagine.

La vettorizzazione deve essere preceduta sia dal ritaglio sia dalla conversione in scala di grigi. Non viene imposto un ordine reciproco fra queste ultime due funzioni.

**Rappresentazione Turtle:**

<!-- DDTA-STUDY-EXAMPLE-SHEET-03 view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/test#> .

ex:ImagePreparation
    a ddta:Function ;
    ddta:hasSubFunction
        ex:ImageCropping,
        ex:GrayscaleConversion,
        ex:ImageVectorization .

ex:ImageCropping
    a ddta:Function ;
    ddta:mustPrecede ex:ImageVectorization .

ex:GrayscaleConversion
    a ddta:Function ;
    ddta:mustPrecede ex:ImageVectorization .

ex:ImageVectorization
    a ddta:Function .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_733d04a6a4f9c0["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>ImagePreparation</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span></div>"]
        direction TB
        subgraph G_05c0bff19ff6d1["Subfunctions"]
            direction TB
            O_5fc020787163b0("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>GrayscaleConversion</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span></div>")
            O_5858bab1b0ce8a("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>ImageCropping</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span></div>")
            O_a687de218799de("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>ImageVectorization</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span></div>")
    G_23f61b9f9ae701(["mustPrecede"])
    O_5fc020787163b0 --- G_23f61b9f9ae701 --> O_a687de218799de
    G_c2a6177e0aa0a9(["mustPrecede"])
    O_5858bab1b0ce8a --- G_c2a6177e0aa0a9 --> O_a687de218799de
        end
    end
    classDef DDTA_C_e3db535a2f49 fill:#F3F4F6,stroke:#374151,color:#374151,rx:12px,ry:12px
    class G_23f61b9f9ae701,G_c2a6177e0aa0a9 DDTA_C_e3db535a2f49
    classDef DDTA_C_1a97e3c85c24 fill:#FFFFFF,stroke:#374151,color:#374151,stroke-width:1.5px
    class G_05c0bff19ff6d1,O_5858bab1b0ce8a,O_5fc020787163b0,O_a687de218799de DDTA_C_1a97e3c85c24
    classDef DDTA_C_bfb810e84373 fill:#FFFFFF,stroke:#374151,color:#374151,stroke-width:1.5px,rx:14px,ry:14px
    class O_733d04a6a4f9c0 DDTA_C_bfb810e84373
    linkStyle 0,1 stroke:#374151,stroke-width:1.8px,stroke-dasharray:6 4
    linkStyle 2,3 stroke:#374151,stroke-width:1.8px,stroke-dasharray:6 4
```

<!-- /DDTA-STUDY-EXAMPLE -->

L'esempio soddisfa i controlli `FUN-02` e `FUN-04`: non presenta cicli di decomposizione o precedenza. L'appartenenza delle funzioni a `ImagePreparation` costituisce la decomposizione dell'esempio, ma non è una condizione necessaria per usare `mustPrecede`.

Un processo che realizza `ImagePreparation` può adottare l'ordine operativo:

`ImageCropping → GrayscaleConversion → ImageVectorization`

Anche l'ordine:

`GrayscaleConversion → ImageCropping → ImageVectorization`

rispetta i vincoli funzionali dichiarati.

La decomposizione delle funzioni non impone che il processo contenga un numero corrispondente di Step.

La verifica che tutti i percorsi del processo rispettino le precedenze richiede un controllo del flusso operativo distinto dai vincoli SHACL sulla struttura funzionale.

Le dichiarazioni dell'esempio sono separate dall'ontologia CORE e non contribuiscono alla generazione del `core.ttl`.

---

<a id="ddta-core-04"></a>

### 4. Scheda ontologica — `Environment`

[Torna all’indice](#ddta-core-index)

#### 4.1 Identificazione e definizione

```yaml ddta-ontology
record: class
module: core
iri: ddta:Environment
status: approved
label:
  en: Environment
  it: Ambiente operativo
definition:
  en: >-
    An identifiable operational context that makes
    resources available to one or more systems.
    An environment is distinct from the systems
    associated with it and from their logical
    boundaries. Resource availability does not
    imply actual use or operational readiness.
  it: >-
    Un contesto operativo identificabile che rende
    disponibili risorse a uno o più sistemi.
    Un ambiente è distinto dai sistemi a esso
    associati e dai relativi confini logici.
    La disponibilità delle risorse non implica
    il loro utilizzo effettivo o la loro
    disponibilità operativa verificata.
```

Un `Environment` rappresenta il contesto operativo nel quale uno o più sistemi sono destinati a funzionare. Il medesimo ambiente può essere associato a sistemi differenti e un sistema può essere associato a più ambienti.

L'identità dell'ambiente è indipendente dall'identità dei sistemi che vi operano. Un ambiente può essere descritto senza affermare che i sistemi associati siano stati avviati o siano effettivamente in esecuzione.

#### 4.2 Relazioni

```yaml ddta-ontology
record: object-properties
module: core
owner: ddta:Environment
properties:
  - iri: ddta:makesAvailable
    status: approved
    domain: ddta:Environment
    range: ddta:Resource
    label:
      en: makes available
      it: rende disponibile
    definition:
      en: >-
        Relates an environment to a resource
        made available within its operational
        context, without asserting actual use,
        ownership or operational readiness.
      it: >-
        Collega un ambiente a una risorsa resa
        disponibile nel suo contesto operativo,
        senza affermarne l'utilizzo effettivo,
        la proprietà o la disponibilità
        operativa verificata.
```

**Lettura delle relazioni.**

`makesAvailable` collega un `Environment` alle risorse che esso rende disponibili. La relazione esprime la disponibilità nel contesto operativo, senza implicare che un particolare `System` utilizzi effettivamente tali risorse.

La disponibilità non implica proprietà, installazione, contenimento fisico o funzionamento verificato. Una stessa `Resource` può essere resa disponibile da più ambienti, purché rappresenti la medesima entità logica. Risorse o installazioni differenti sono rappresentate mediante individui distinti.

La relazione `hasOperationalEnvironment`, definita nella scheda `System`, associa un sistema al proprio ambiente operativo. La navigazione inversa permette di individuare i sistemi associati a un ambiente senza introdurre una proprietà inversa aggiuntiva.

`Environment` e `Boundary` rappresentano concetti distinti. L'ambiente descrive il contesto operativo e la disponibilità delle risorse, mentre il `Boundary` identifica il confine logico che racchiude un sistema. La condivisione dello stesso ambiente non determina automaticamente l'appartenenza allo stesso confine.


#### 4.3 Interrogazioni SPARQL

Le interrogazioni SPARQL recuperano le risorse rese disponibili da un ambiente e i sistemi a esso associati.

Le query utilizzano `ex:ExampleEnvironment` come individuo di esempio.

##### Q-ENV-01 — Risorse disponibili

**Scopo:** recuperare le risorse rese disponibili dall'ambiente.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?resource
WHERE {
    ex:ExampleEnvironment
        ddta:makesAvailable ?resource .
}
```

##### Q-ENV-02 — Sistemi associati all'ambiente

**Scopo:** recuperare i sistemi che dichiarano l'ambiente come proprio contesto operativo.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?system
WHERE {
    ?system
        ddta:hasOperationalEnvironment
        ex:ExampleEnvironment .
}
```

##### Q-ENV-03 — Risorse e ambienti che le rendono disponibili

**Scopo:** recuperare, per ciascuna risorsa dell'ambiente interrogato, gli altri ambienti che rendono disponibile la stessa risorsa.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?resource ?environment
WHERE {
    ex:ExampleEnvironment
        ddta:makesAvailable ?resource .

    ?environment
        ddta:makesAvailable ?resource .
}
```

Il risultato comprende anche l'ambiente interrogato. L'identità della risorsa è determinata dall'individuo RDF utilizzato, senza dedurre automaticamente che risorse con nomi uguali siano identiche.

##### Interpretazione dei risultati

Le query restituiscono le relazioni disponibili nel grafo RDF interrogato.

Una risorsa restituita tramite `makesAvailable` è dichiarata disponibile nell'ambiente, ma il risultato non dimostra che un sistema la utilizzi o che essa sia operativamente pronta.

La presenza di più sistemi associati allo stesso ambiente non implica che condividano tutte le risorse, che comunichino tra loro o che appartengano allo stesso `Boundary`.

#### 4.4 Vincoli di completezza e coerenza documentale

##### Cardinalità

| Relazione | Cardinalità | Stato |
|---|---|---|
| Risorse rese disponibili tramite `makesAvailable` | `0..*` | Facoltativo |
| Sistemi associati all'ambiente | `0..*` | Nessun vincolo di presenza |

Un ambiente può essere dichiarato anche senza specificare risorse disponibili o sistemi associati.

##### Controllo SHACL

| ID | Controllo |
|---|---|
| `ENV-01` | Gli oggetti collegati mediante `makesAvailable` appartengono alla classe `Resource` |

##### Dichiarazione normativa SHACL

```turtle ddta-shacl
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .

ddta:EnvironmentShape a sh:PropertyShape ;
    sh:targetClass ddta:Environment ;
    sh:path ddta:makesAvailable ;
    sh:class ddta:Resource ;
    sh:severity sh:Violation ;
    sh:message "ENV-01: Le risorse rese disponibili da un ambiente devono appartenere alla classe Resource."@it ;
    sh:message "ENV-01: Resources made available by an environment must be classified as Resource."@en .
```

Il controllo `ENV-01` verifica il tipo delle entità collegate mediante `makesAvailable`. Non impone la presenza di almeno una risorsa.

La validazione è effettuata sul grafo documentale originale con le gerarchie di classe dichiarate, senza materializzare tipi da dominio o range.

#### 4.5 Esempio illustrativo (escluso dal TTL generato)

L'esempio rappresenta due sistemi associati allo stesso ambiente operativo. L'ambiente rende disponibile una risorsa, senza implicare che entrambi i sistemi la utilizzino.

**Rappresentazione Turtle:**

<!-- DDTA-STUDY-EXAMPLE-SHEET-04 view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/test#> .

ex:SystemA
    a ddta:System ;
    ddta:hasOperationalEnvironment
        ex:EnvironmentE .

ex:SystemB
    a ddta:System ;
    ddta:hasOperationalEnvironment
        ex:EnvironmentE .

ex:EnvironmentE
    a ddta:Environment ;
    ddta:makesAvailable ex:ResourceR .

ex:ResourceR
    a ddta:Resource .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_32c12ede7dad03["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#45845B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#45845B'>EnvironmentE</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#45845B'>ddta:Environment</span></div>"]
        direction TB
        subgraph G_e0981a5fc3629f["Associated Systems"]
            direction TB
            O_3e21d5bd3a663a["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#2563EB'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#2563EB'>SystemA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#2563EB'>ddta:System</span></div>"]
            O_12f50e6df94ca1["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#2563EB'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#2563EB'>SystemB</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#2563EB'>ddta:System</span></div>"]
        end
        subgraph G_e59ac2deff9b74["Available Resources"]
            direction TB
            subgraph G_37dfe6ddf32d93[" "]
                direction TB
                O_62322675d96fec["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#111827'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#111827'>ResourceR</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#111827'>ddta:Resource</span></div>"]
                G_2e27bafe1c7711["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IiM0NTg0NUIiIHN0cm9rZS13aWR0aD0iMS43NSIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48cmVjdCB4PSIzIiB5PSIyLjUiIHdpZHRoPSIxOCIgaGVpZ2h0PSI4IiByeD0iMS41Ii8+PHJlY3QgeD0iMyIgeT0iMTMuNSIgd2lkdGg9IjE4IiBoZWlnaHQ9IjgiIHJ4PSIxLjUiLz48Y2lyY2xlIGN4PSI2LjUiIGN5PSI2LjUiIHI9Ii42IiBmaWxsPSIjNDU4NDVCIiBzdHJva2U9Im5vbmUiLz48Y2lyY2xlIGN4PSI2LjUiIGN5PSIxNy41IiByPSIuNiIgZmlsbD0iIzQ1ODQ1QiIgc3Ryb2tlPSJub25lIi8+PHBhdGggZD0iTTEwIDYuNWg3TTEwIDE3LjVoNyIvPjwvc3ZnPg==' width='32' height='32'/>Other Resources"]
                O_62322675d96fec ~~~ G_2e27bafe1c7711
            end
        end
    end
    classDef DDTA_C_ec3c1934ce4a fill:#E8F1FF,stroke:#2563EB,color:#2563EB,stroke-width:1.5px
    class O_12f50e6df94ca1,O_3e21d5bd3a663a DDTA_C_ec3c1934ce4a
    classDef DDTA_C_47a0c203a3c4 fill:#EAF5EC,stroke:#45845B,color:#45845B,stroke-width:1.5px
    class G_e0981a5fc3629f,G_e59ac2deff9b74,O_32c12ede7dad03 DDTA_C_47a0c203a3c4
    classDef DDTA_C_f87c22e49ae1 fill:#EAF5EC,stroke:#45845B,color:#45845B,stroke-width:1.5px,stroke-dasharray:5 4
    class G_37dfe6ddf32d93 DDTA_C_f87c22e49ae1
    classDef DDTA_C_069d7d57acd8 fill:#FFFFFF,stroke:#111827,color:#111827,stroke-width:1.5px
    class O_62322675d96fec DDTA_C_069d7d57acd8
    classDef DDTA_C_dd44c4d967c8 fill:transparent,stroke:transparent,stroke-width:0px
    class G_2e27bafe1c7711 DDTA_C_dd44c4d967c8
    linkStyle 0 stroke:transparent,stroke-width:0px,opacity:0
```

<!-- /DDTA-STUDY-EXAMPLE -->

L'esempio soddisfa il controllo `ENV-01`, poiché l'entità collegata mediante `makesAvailable` è dichiarata come individuo di `Resource`.

La disponibilità di `ResourceR` non implica che `SystemA` e `SystemB` utilizzino entrambi la risorsa. Non vengono inoltre dichiarate relazioni di proprietà, contenimento o appartenenza a un `Boundary`.

Le dichiarazioni dell'esempio sono separate da quelle dell'ontologia CORE e non contribuiscono alla generazione del `core.ttl`.

---

<a id="ddta-core-05"></a>

### 5. Scheda ontologica — `Resource`

[Torna all’indice](#ddta-core-index)

#### 5.1 Identificazione e definizione

```yaml ddta-ontology
record: class
module: core
iri: ddta:Resource
status: approved
label:
  en: Resource
  it: Risorsa
definition:
  en: >-
    An identifiable entity that can be made available
    by an environment to support the functions and
    realizations of one or more systems. A resource
    is not necessarily a physical or software component,
    and its availability does not imply actual use,
    ownership or operational readiness.
  it: >-
    Un'entità identificabile che può essere resa
    disponibile da un ambiente per supportare le
    funzioni e le realizzazioni di uno o più sistemi.
    Una risorsa non è necessariamente un componente
    fisico o software e la sua disponibilità non
    implica utilizzo effettivo, proprietà o
    funzionamento verificato.
```

Una `Resource` rappresenta un'entità utilizzabile nell'ambito di un contesto operativo. La classe comprende risorse fisiche, software, informative e logiche, senza imporre una specifica classificazione tecnologica.

L'identità di una risorsa è distinta dall'identità dell'ambiente che la rende disponibile. La stessa risorsa può essere associata a più ambienti quando si tratta della medesima entità identificabile. Copie o installazioni distinte sono rappresentate mediante individui distinti.

`Store` è una specializzazione di `Resource`, formalizzata mediante `rdfs:subClassOf` nella relativa scheda ontologica.

#### 5.2 Relazioni

`Resource` non introduce Object Properties proprie.

La disponibilità delle risorse è rappresentata mediante la proprietà `makesAvailable`, definita nella scheda `Environment`:

`Environment → makesAvailable → Resource`

La navigazione inversa permette di individuare gli ambienti che rendono disponibile una risorsa senza introdurre una seconda proprietà OWL.

**Lettura delle relazioni.**

La presenza di `makesAvailable` indica che la risorsa è dichiarata disponibile nel contesto dell'ambiente associato.

La relazione non implica che uno specifico `System` utilizzi la risorsa, che ne sia proprietario o che la risorsa sia effettivamente operativa.

L'appartenenza alla classe `Resource` non richiede che la risorsa sia già collegata a un `Environment`.

La specializzazione `Store rdfs:subClassOf Resource` consente di classificare ogni individuo di `Store` anche come `Resource`.

##### Scelta progettuale ed estendibilità delle risorse

Il CORE distingue la disponibilità di una risorsa dal suo utilizzo previsto a livello funzionale e operativo. Non introduce una relazione generica `usesResource`: la semantica dell'utilizzo dipende dalla natura della risorsa e dalle esigenze del dominio. Un modulo specialistico può dichiarare nuove associazioni tra classi del nucleo fondante o tra queste e classi specialistiche, senza modificare il CORE.

**Esempio illustrativo — Risorse computazionali.** Una funzione di analisi delle immagini ML può prevedere un'allocazione GPU di 16 GB, indipendentemente dal processo scelto. Un'estensione ipotetica può specializzare `Resource` con `ComputeResource` e introdurre `requiresComputeResource` con dominio `Function` e range `ComputeResource`, oltre a proprietà quantitative specifiche. L'allocazione logica è distinta dalla capacità totale del dispositivo fisico. Due processi alternativi che richiedono rispettivamente 12 e 24 GB possono essere confrontati con il limite progettuale di 16 GB, assumendo la stessa risorsa e condizioni di misura compatibili. Il primo rispetta il limite, il secondo lo supera. Le regole quantitative appartengono alla specializzazione; la descrizione dell'utilizzo operativo può essere approfondita in PROCESS.

L'esempio è non normativo e illustra l'estendibilità, non una specifica di un nuovo modulo da implementare.

![Esempio di estensione delle risorse computazionali](figures/resource-extension.svg)

*Figura — Schema ontologico e applicativo illustrativo; non è una proiezione RDF del Visualization Tool. Fonte: ontologia DDTA ed elaborazione grafica con assistenza di ChatGPT (Graphviz).*

#### 5.3 Interrogazioni SPARQL

Le interrogazioni SPARQL recuperano gli ambienti che rendono disponibile una risorsa e le eventuali classificazioni ontologiche associate.

Le query utilizzano `ex:ExampleResource` come individuo di esempio.

##### Q-RES-01 — Ambienti che rendono disponibile la risorsa

**Scopo:** recuperare gli ambienti che dichiarano disponibile la risorsa.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?environment
WHERE {
    ?environment
        ddta:makesAvailable ex:ExampleResource .
}
```

##### Q-RES-02 — Classificazioni della risorsa

**Scopo:** recuperare i tipi RDF dichiarati per la risorsa.

```sparql
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?type
WHERE {
    ex:ExampleResource rdf:type ?type .
}
```

Il risultato comprende i tipi esplicitamente dichiarati e gli eventuali tipi inferiti disponibili nel grafo interrogato.

##### Q-RES-03 — Risorse classificate come Store

**Scopo:** recuperare le risorse classificate come `Store`.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>

SELECT DISTINCT ?resource
WHERE {
    ?resource a ddta:Store .
}
```

In presenza dell'assioma `Store rdfs:subClassOf Resource`, ogni individuo di `Store` appartiene anche alla classe `Resource`. La query recupera gli individui classificati come `Store` nel grafo interrogato.

##### Interpretazione dei risultati

Le query restituiscono le informazioni disponibili nel grafo RDF.

L'assenza di ambienti associati non implica che la risorsa non possa essere utilizzata, ma indica che non è presente una corrispondente relazione `makesAvailable` nel grafo interrogato.

Le classificazioni RDF descrivono l'identità ontologica della risorsa e non costituiscono una verifica della sua disponibilità operativa.

#### 5.4 Vincoli di completezza e coerenza documentale

##### Cardinalità

| Controllo | Cardinalità | Stato |
|---|---|---|
| Ambienti che rendono disponibile la risorsa | `0..*` | Facoltativo |
| Specializzazioni ontologiche della risorsa | `0..*` | Facoltativo |
| Sistemi che utilizzano la risorsa | Non definita | Nessun vincolo di presenza |

Una `Resource` può essere dichiarata senza specificare un ambiente che la renda disponibile, senza associarla a un sistema e senza attribuirle una sottoclasse specializzata.

##### Controlli SHACL

Non sono definiti controlli SHACL specifici per la classe `Resource`.

Il controllo sul tipo degli oggetti di `makesAvailable` è definito nella scheda `Environment` mediante `ENV-01`.

Non viene generato uno `sh:NodeShape` specifico per `Resource`.

#### 5.5 Esempio illustrativo (escluso dal TTL generato)

L'esempio rappresenta una risorsa di archiviazione resa disponibile da un ambiente operativo.

**Rappresentazione Turtle:**

<!-- DDTA-STUDY-EXAMPLE-SHEET-05 view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/test#> .

ex:EnvironmentE
    a ddta:Environment ;
    ddta:makesAvailable ex:ResultsStore .

ex:ResultsStore
    a ddta:Store .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_32c12ede7dad03["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#45845B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#45845B'>EnvironmentE</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#45845B'>ddta:Environment</span></div>"]
        direction TB
        subgraph G_384a724b1e4217["Available Resources"]
            direction TB
            subgraph G_c029943255aa7c[" "]
                direction TB
                O_8872b7b1e26c39("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>ResultsStore</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>")
                G_ca379d606ca9f1["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IiM0NTg0NUIiIHN0cm9rZS13aWR0aD0iMS43NSIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48ZWxsaXBzZSBjeD0iMTIiIGN5PSI1IiByeD0iOSIgcnk9IjMiLz48cGF0aCBkPSJNMyA1djE0YzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTNWNSIvPjxwYXRoIGQ9Ik0zIDEyYzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTMiLz48L3N2Zz4=' width='32' height='32'/>Stores"]
                O_8872b7b1e26c39 ~~~ G_ca379d606ca9f1
            end
        end
    end
    classDef DDTA_C_47a0c203a3c4 fill:#EAF5EC,stroke:#45845B,color:#45845B,stroke-width:1.5px
    class G_384a724b1e4217,O_32c12ede7dad03 DDTA_C_47a0c203a3c4
    classDef DDTA_C_f87c22e49ae1 fill:#EAF5EC,stroke:#45845B,color:#45845B,stroke-width:1.5px,stroke-dasharray:5 4
    class G_c029943255aa7c DDTA_C_f87c22e49ae1
    classDef DDTA_C_2c6e0269ee60 fill:#F1F5F9,stroke:#64748B,color:#64748B,stroke-width:1.5px
    class O_8872b7b1e26c39 DDTA_C_2c6e0269ee60
    classDef DDTA_C_dd44c4d967c8 fill:transparent,stroke:transparent,stroke-width:0px
    class G_ca379d606ca9f1 DDTA_C_dd44c4d967c8
    linkStyle 0 stroke:transparent,stroke-width:0px,opacity:0
```

<!-- /DDTA-STUDY-EXAMPLE -->

Poiché `Store` è sottoclasse di `Resource`, un reasoner può inferire:

```turtle
ex:ResultsStore a ddta:Resource .
```

L'esempio non dichiara quali sistemi utilizzino `ResultsStore`, né specifica la tecnologia di archiviazione, la persistenza dei dati o la disponibilità operativa verificata.

Le dichiarazioni dell'esempio sono separate dall'ontologia CORE e non contribuiscono alla generazione del `core.ttl`.


---

<a id="ddta-core-06"></a>

### 6. Espansione del micro-CORE

[Torna all’indice](#ddta-core-index)

Il micro-CORE DDTA comprende quattro classi fondamentali: `System`, `Function`, `Environment` e `Resource`. Le schede 2–5 ne definiscono identità, relazioni e vincoli.

L'espansione introduce i contratti funzionali, la rappresentazione logica della memorizzazione, i confini, la comunicazione e i processi. **Le definizioni normative sono i blocchi `yaml ddta-ontology` delle singole schede.** Le query SPARQL, gli Shape SHACL normativi e gli esempi Turtle/Mermaid non introducono ulteriori dichiarazioni nell'ontologia CORE.

#### 6.1 Classi dell'espansione

![Schema delle classi e relazioni](figures/class-expansion.svg)

*Figura — Schema a livello di classi OWL, non di individui. Fonte: ontologia DDTA ed elaborazione grafica con assistenza di ChatGPT (Graphviz).*

| Sezione | Classe | Relazione con il modello |
|---|---|---|
| 7 | `Contract` | Vincoli su ingressi e uscite di `Function` |
| 8 | `ContractElement` | Elementi descrittivi del `Contract` |
| 9 | `Store` | Sottoclasse di `Resource`; memorizzazione logica |
| 10 | `StoredContent` | Contenuto identificabile, distinto da `Store` |
| 11 | `Boundary` | Confine associato a un `System`, che racchiude `Resource` e altri `Boundary` |
| 12 | `CommunicationFunction` | Sottoclasse di `Function` |
| 13 | `CommunicationChannel` | Sottoclasse di `Resource`; collegamento direzionale |
| 14 | `Process` | Organizzazione operativa che realizza `Function` |
| 15 | `ProcessStep` | Attività del flusso appartenente a un `Process` |

#### 6.2 Rappresentazione delle relazioni principali

![Schema delle classi e relazioni](figures/main-relations.svg)

*Figura — Schema a livello di classi OWL, non di individui. Fonte: ontologia DDTA ed elaborazione grafica con assistenza di ChatGPT (Graphviz).*

| Soggetto (classe) | Relazione | Oggetto (classe) |
|---|---|---|
| System | providesFunction | Function |
| System | hasOperationalEnvironment | Environment |
| Environment | makesAvailable | Resource |
| System | hasBoundary | Boundary |
| Boundary | encloses | Resource o Boundary |
| Function | hasInputContract / hasOutputContract | Contract |
| Contract | hasContractElement | ContractElement |
| Store | stores | Store o StoredContent |
| CommunicationFunction | usesChannel / usesChannelForInput / usesChannelForOutput | CommunicationChannel |
| CommunicationChannel | hasSource / hasDestination | Resource |
| Process | realizesFunction | Function |
| Process | hasStep | ProcessStep |
| ProcessStep | hasNextStep | ProcessStep |
| Store | rdfs:subClassOf | Resource |
| CommunicationFunction | rdfs:subClassOf | Function |
| CommunicationChannel | rdfs:subClassOf | Resource |

La tabella è una vista di sintesi delle relazioni, non un sostituto delle definizioni delle singole schede. Per chiarezza non mostra tutte le proprietà, incluse `hasPrimaryFunction`, `hasSupportFunction`, `hasSubFunction`, `mustPrecede`, `minOccurs` e `maxOccurs`. La riga tra `CommunicationFunction` e `CommunicationChannel` riassume tre proprietà distinte: la relazione generica e i due ruoli direzionali; la tabella non implica che siano dichiarate contemporaneamente.

#### 6.3 Estensibilità e limiti deliberati

Il CORE definisce identità e relazioni generali. Le ontologie specializzate possono importarlo e arricchire le **medesime entità**, senza richiederne la duplicazione.

Un'ontologia dei processi potrà specificare guardie, condizioni di attivazione, alternative, parallelismo e sincronizzazione. Il CORE rappresenta gli Step e i collegamenti `hasNextStep`, ma **non stabilisce** se due rami vadano eseguiti alternativamente o in parallelo, né definisce la semantica delle attese o delle condizioni di avvio.

Ontologie dedicate allo storage, all'AI e alla sicurezza potranno descrivere proprietà specialistiche, vincoli e verifiche. Il CORE non deduce automaticamente requisiti di sicurezza dall'appartenenza a un `Boundary` o dalla realizzazione di una `Function`.

#### 6.4 Organizzazione delle schede

Le sezioni 7–13 completano il livello logico; le sezioni 14–15 descrivono il livello operativo di base. Gli esempi integrativi nelle sezioni successive mostrano come utilizzare le definizioni senza introdurre ulteriori classi o proprietà del CORE.

---

<a id="ddta-core-07"></a>

### 7. Scheda ontologica — `Contract`

[Torna all’indice](#ddta-core-index)

#### 7.1 Identificazione e definizione

```yaml ddta-ontology
record: class
module: core
iri: ddta:Contract
status: approved
label:
  en: Contract
  it: Contratto
definition:
  en: >-
    An identifiable specification of requirements
    and constraints applicable to the inputs or
    expected outputs of a Function. A contract
    defines the conditions that a conforming
    realization of the function must satisfy,
    independently of the processes and technologies
    used to realize it.
  it: >-
    Una specifica identificabile di requisiti e
    vincoli applicabili agli ingressi o alle uscite
    attese di una Function. Un contratto definisce
    le condizioni che una realizzazione conforme
    della funzione deve rispettare, indipendentemente
    dai processi e dalle tecnologie utilizzati
    per realizzarla.
```

Un `Contract` specifica i requisiti e i vincoli relativi agli ingressi o alle uscite attese di una `Function`.

I contratti di ingresso e di uscita sono collegati alla funzione rispettivamente mediante `hasInputContract` e `hasOutputContract` (0..1 per direzione). Il medesimo vocabolario Contract e ContractElement è utilizzato anche per le specifiche di riferimento associate ai FunctionType (scheda 17).

Un contratto può specificare la struttura informativa, le caratterizzazioni semantiche e le cardinalità degli elementi di ingresso o uscita.

Il contratto appartiene alla specifica logica della funzione e non descrive i dati concretamente elaborati, il formato di serializzazione o il protocollo utilizzato.

Processi differenti possono realizzare la stessa funzione, purché rispettino i contratti applicabili. La dichiarazione `realizesFunction` non costituisce, da sola, una prova di conformità.

La stessa istanza di `Contract` può essere utilizzata da più funzioni quando queste condividono i medesimi requisiti contrattuali.

`Contract` non è una sottoclasse di `Resource`: la specifica dei requisiti è distinta dalle risorse utilizzate per rappresentarla o conservarla.

#### 7.2 Relazioni

```yaml ddta-ontology
record: object-properties
module: core
owner: ddta:Contract
properties:
  - iri: ddta:hasContractElement
    status: approved
    domain: ddta:Contract
    range: ddta:ContractElement
    label:
      en: has contract element
      it: ha un elemento contrattuale
    definition:
      en: >-
        Relates a contract to an identifiable
        element specifying a requirement or
        constraint of that contract.
      it: >-
        Collega un contratto a un elemento
        identificabile che specifica un requisito
        o vincolo del contratto.
```

**Lettura delle relazioni.**

`hasContractElement` rappresenta la composizione di un `Contract` mediante elementi contrattuali identificabili.

Un `ContractElement` specifica un requisito o vincolo relativo agli ingressi o alle uscite descritti dal contratto. Può definire elementi obbligatori, facoltativi o ripetibili, secondo le cardinalità e le condizioni applicabili.

La presenza di `hasContractElement` non implica che il relativo elemento sia stato concretamente ricevuto, elaborato o prodotto.

Un contratto può essere identificato prima di averne definito gli elementi informativi. La composizione è facoltativa per consentire la documentazione progressiva.

Le relazioni `hasInputContract` e `hasOutputContract`, definite nella scheda `Function`, collegano una funzione ai contratti che specificano rispettivamente i requisiti sugli ingressi e sulle uscite attese.

La stessa istanza di `Contract` può essere associata a più funzioni mediante tali relazioni.

La composizione diretta del contratto è rappresentata mediante `hasContractElement`; la decomposizione dei suoi elementi mediante `hasSubContractElement`.

#### 7.3 Interrogazioni SPARQL

Le interrogazioni SPARQL recuperano gli elementi che compongono un contratto e le funzioni alle quali esso è associato, distinguendo i contratti di ingresso da quelli di uscita.

Le query utilizzano `ex:ExampleContract` come individuo di esempio.

##### Q-CON-01 — Elementi del contratto

**Scopo:** recuperare gli elementi direttamente associati al contratto.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?element
WHERE {
    ex:ExampleContract
        ddta:hasContractElement ?element .
}
```

##### Q-CON-02 — Funzioni associate al contratto in ingresso

**Scopo:** recuperare le funzioni per le quali il contratto specifica i requisiti di ingresso.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?function
WHERE {
    ?function
        ddta:hasInputContract ex:ExampleContract .
}
```

##### Q-CON-03 — Funzioni associate al contratto in uscita

**Scopo:** recuperare le funzioni per le quali il contratto specifica i requisiti delle uscite attese.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?function
WHERE {
    ?function
        ddta:hasOutputContract ex:ExampleContract .
}
```

##### Interpretazione dei risultati

Le query restituiscono le relazioni disponibili nel grafo RDF interrogato, comprese eventuali inferenze rese disponibili dal sistema di interrogazione.

`Q-CON-01` recupera gli elementi della specifica contrattuale, non le loro occorrenze nei dati concretamente elaborati.

`Q-CON-02` e `Q-CON-03` distinguono il ruolo del contratto rispetto alle funzioni associate. Una stessa istanza di `Contract` può comparire in entrambe le interrogazioni quando è utilizzata in ruoli differenti.

La presenza di una relazione contrattuale non dimostra che un processo o una sua implementazione soddisfi i requisiti del contratto.

#### 7.4 Vincoli di completezza e coerenza documentale

##### Cardinalità

| Relazione | Cardinalità | Stato |
|---|---|---|
| Elementi associati mediante `hasContractElement` | `0..*` | Facoltativo |
| Funzioni che utilizzano il contratto in ingresso | `0..*` | Nessun vincolo di presenza |
| Funzioni che utilizzano il contratto in uscita | `0..*` | Nessun vincolo di presenza |

Un `Contract` può essere dichiarato prima di identificare i relativi elementi contrattuali.

Non sono imposte cardinalità minime universali sulle relazioni inverse con `Function`.

##### Controlli SHACL

`CON-01` segnala con `sh:Warning` un contratto privo di elementi. La struttura rimane ammessa (0..*); il warning indica incompletezza documentale, non una violazione bloccante.

```turtle ddta-shacl
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .

ddta:ContractCompletenessShape a sh:PropertyShape ;
    sh:targetClass ddta:Contract ;
    sh:path ddta:hasContractElement ;
    sh:minCount 1 ;
    sh:severity sh:Warning ;
    sh:message "CON-01: Nessun elemento contrattuale dichiarato."@it ;
    sh:message "CON-01: No contract elements declared."@en .
```

Un contratto vuoto produce un Warning; un contratto con almeno un elemento non produce CON-01. Il rapporto SHACL standard può risultare non conforme anche in presenza di soli Warning; la politica DDTA consente di proseguire se non sono presenti violazioni bloccanti.

##### Descrizione progressiva e compatibilità contrattuale

Un contratto privo di elementi è ammesso durante la definizione progressiva; CON-01 ne segnala la completezza da verificare.

Durante l'evoluzione dei requisiti, il confronto tra output e input di funzioni collegate consente di individuare possibili interruzioni della catena di elaborazione. Per esempio, un'acquisizione che passa da PNG a JPEG può non soddisfare un ingresso che richiede esclusivamente PNG, se non è prevista una conversione. Analogamente, la rimozione di un elemento obbligatorio o la variazione della sua cardinalità possono rendere incompatibili le specifiche. La compatibilità semantica dei formati richiede conoscenza specialistica esplicita: la sola differenza dei tipi non dimostra incompatibilità.

La compatibilità contrattuale, la continuità informativa prevista e la disponibilità operativa sono aspetti distinti. Un contratto condiviso esprime una specifica comune; la sua modifica interessa tutte le funzioni che lo utilizzano. Contratti distinti permettono di mantenere requisiti indipendenti e confrontarli, quando la corrispondenza informativa è documentata. PROCESS e DATA consentono di approfondire il percorso operativo. Nessuna di queste dichiarazioni costituisce prova di un trasferimento effettivamente avvenuto.

**Contratto condiviso e contratti indipendenti**

<!-- DDTA-STUDY-EXAMPLE-CONTRACT-SHARING view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/study#> .
ex:Producer a ddta:Function ; ddta:hasOutputContract ex:SharedContract .
ex:Consumer a ddta:Function ; ddta:hasInputContract ex:SharedContract .
ex:SharedContract a ddta:Contract ; ddta:hasContractElement ex:SharedData .
ex:SharedData a ddta:ContractElement .
ex:ProducerIndependent a ddta:Function ; ddta:hasOutputContract ex:OutputContract .
ex:ConsumerIndependent a ddta:Function ; ddta:hasInputContract ex:InputContract .
ex:OutputContract a ddta:Contract ; ddta:hasContractElement ex:OutputData .
ex:InputContract a ddta:Contract ; ddta:hasContractElement ex:InputData .
ex:OutputData a ddta:ContractElement .
ex:InputData a ddta:ContractElement .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_8ab04f25a5324d["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>Consumer</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span></div>"]
        direction TB
        subgraph G_ece9fe83e24bf5["Contracts"]
            direction LR
            subgraph O_e39691432c5d2d["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>SharedContract</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · INPUT</span></div>"]
                direction TB
                O_a85fbaeca4de51("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>SharedData</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
            end
        end
    end
    subgraph O_c62dacaefaab80["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>ConsumerIndependent</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span></div>"]
        direction TB
        subgraph G_6ff867fed4ea96["Contracts"]
            direction LR
            subgraph O_a434dc6f7a3a48["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>InputContract</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · INPUT</span></div>"]
                direction TB
                O_b86c5f60418ac7("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>InputData</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
            end
        end
    end
    subgraph O_38d68e26b24ebe["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>Producer</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span></div>"]
        direction TB
        subgraph G_dc18c438e82ac5["Contracts"]
            direction LR
            subgraph O_9f5e4bc8153583["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>SharedContract</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · OUTPUT</span></div>"]
                direction TB
                O_7ab2e623a782b5("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>SharedData</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
            end
        end
    end
    subgraph O_1f451193ee1090["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>ProducerIndependent</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span></div>"]
        direction TB
        subgraph G_32c6a44b13d9ad["Contracts"]
            direction LR
            subgraph O_55185dc09f590c["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>OutputContract</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · OUTPUT</span></div>"]
                direction TB
                O_e75df860538b5c("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>OutputData</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
            end
        end
    end
    classDef DDTA_C_79f0ec56fa96 fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:12px,ry:12px
    class O_55185dc09f590c,O_9f5e4bc8153583,O_a434dc6f7a3a48,O_e39691432c5d2d DDTA_C_79f0ec56fa96
    classDef DDTA_C_64f33d7120fc fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:8px,ry:8px
    class G_32c6a44b13d9ad,G_6ff867fed4ea96,G_dc18c438e82ac5,G_ece9fe83e24bf5 DDTA_C_64f33d7120fc
    classDef DDTA_C_e3649365f865 fill:#FFFCF0,stroke:#9CA3AF,color:#9CA3AF,stroke-width:1.2px,rx:7px,ry:7px
    class O_7ab2e623a782b5,O_a85fbaeca4de51,O_b86c5f60418ac7,O_e75df860538b5c DDTA_C_e3649365f865
    classDef DDTA_C_bfb810e84373 fill:#FFFFFF,stroke:#374151,color:#374151,stroke-width:1.5px,rx:14px,ry:14px
    class O_1f451193ee1090,O_38d68e26b24ebe,O_8ab04f25a5324d,O_c62dacaefaab80 DDTA_C_bfb810e84373
```

<!-- /DDTA-STUDY-EXAMPLE -->

La condivisione di SharedContract è una sola identità RDF con due occorrenze grafiche. OutputContract e InputContract devono invece essere confrontati; non si inferisce la loro compatibilità.

#### 7.5 Esempio illustrativo (escluso dal TTL generato)

L'esempio rappresenta la funzione `ImagePreparation`, associata a un contratto di ingresso e a un contratto di uscita.

Il contratto di ingresso richiede un'immagine e ammette facoltativamente una regione di ritaglio. Il contratto di uscita richiede un'immagine preparata.

**Rappresentazione Turtle:**

<!-- DDTA-STUDY-EXAMPLE-SHEET-07 view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/test#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

ex:ImagePreparation
    a ddta:Function ;
    ddta:hasInputContract ex:ImageInputContract ;
    ddta:hasOutputContract ex:PreparedImageContract .

ex:ImageInputContract
    a ddta:Contract ;
    ddta:hasContractElement
        ex:ImageElement,
        ex:CroppingRegionElement .

ex:PreparedImageContract
    a ddta:Contract ;
    ddta:hasContractElement ex:PreparedImageElement .

ex:ImageElement
    a ddta:ContractElement ;
    ddta:minOccurs 1 ;
    ddta:maxOccurs 1 .

ex:CroppingRegionElement
    a ddta:ContractElement ;
    ddta:minOccurs 0 ;
    ddta:maxOccurs 1 .

ex:PreparedImageElement
    a ddta:ContractElement ;
    ddta:minOccurs 1 ;
    ddta:maxOccurs 1 .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_733d04a6a4f9c0["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>ImagePreparation</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span></div>"]
        direction TB
        subgraph G_40acd5b751be2b["Contracts"]
            direction LR
            subgraph O_4d41946e36a16e["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>ImageInputContract</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · INPUT</span></div>"]
                direction TB
                O_fd3bc190f1b4ba("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>CroppingRegionElement</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:ContractElement</span><span style='display:block;text-align:center;font-size:12px'>0..1</span></div>")
                O_98e13acb88d298("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>ImageElement</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:ContractElement</span><span style='display:block;text-align:center;font-size:12px'>1..1</span></div>")
            end
            subgraph O_7a850c62157216["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>PreparedImageContract</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · OUTPUT</span></div>"]
                direction TB
                O_cab991ee2bf09b("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>PreparedImageElement</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:ContractElement</span><span style='display:block;text-align:center;font-size:12px'>1..1</span></div>")
            end
        end
    end
    classDef DDTA_C_79f0ec56fa96 fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:12px,ry:12px
    class O_4d41946e36a16e,O_7a850c62157216 DDTA_C_79f0ec56fa96
    classDef DDTA_C_64f33d7120fc fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:8px,ry:8px
    class G_40acd5b751be2b DDTA_C_64f33d7120fc
    classDef DDTA_C_963300b37fb7 fill:#FFFCF0,stroke:#C6A34D,color:#9CA3AF,stroke-width:1.2px,rx:7px,ry:7px
    class O_98e13acb88d298,O_cab991ee2bf09b DDTA_C_963300b37fb7
    classDef DDTA_C_81f47a4bec6f fill:#FFFCF0,stroke:#C6A34D,color:#9CA3AF,stroke-width:1.2px,stroke-dasharray:5 4,rx:7px,ry:7px
    class O_fd3bc190f1b4ba DDTA_C_81f47a4bec6f
    classDef DDTA_C_bfb810e84373 fill:#FFFFFF,stroke:#374151,color:#374151,stroke-width:1.5px,rx:14px,ry:14px
    class O_733d04a6a4f9c0 DDTA_C_bfb810e84373
```

<!-- /DDTA-STUDY-EXAMPLE -->

Le cardinalità dell'esempio specificano:

| Elemento | Cardinalità | Significato |
|---|---|---|
| `ImageElement` | `1..1` | Immagine obbligatoria |
| `CroppingRegionElement` | `0..1` | Regione di ritaglio facoltativa |
| `PreparedImageElement` | `1..1` | Immagine preparata obbligatoria |

I contratti descrivono i requisiti della funzione, non i dati concretamente ricevuti o prodotti.

Processi differenti possono realizzare `ImagePreparation` mediante modalità operative diverse, purché rispettino i contratti di ingresso e di uscita.

L'eventuale presenza di `CroppingRegionElement` nell'ingresso concreto deve rispettare i vincoli applicabili. La sua assenza è consentita dalla cardinalità dichiarata.

La presenza dei collegamenti contrattuali non dimostra, da sola, la conformità dei processi.

Le dichiarazioni dell'esempio sono separate da quelle dell'ontologia CORE e non contribuiscono alla generazione del `core.ttl`.

---

<a id="ddta-core-08"></a>

### 8. Scheda ontologica — `ContractElement`

[Torna all’indice](#ddta-core-index)

#### 8.1 Identificazione e definizione

```yaml ddta-ontology
record: class
module: core
iri: ddta:ContractElement
status: approved
label:
  en: Contract Element
  it: Elemento contrattuale
definition:
  en: >-
    An identifiable specification of an individual
    input or output element required or permitted
    by a Contract. It describes the requirement
    associated with the element, rather than
    a concrete value received or produced.
  it: >-
    Una specifica identificabile di un singolo
    elemento di ingresso o di uscita richiesto
    o ammesso da un Contract. Descrive il requisito
    associato all'elemento, anziché un valore
    concreto ricevuto o prodotto.
```

Un `ContractElement` rappresenta un elemento previsto dal contratto di ingresso o di uscita di una `Function`.

L'elemento descrive ciò che è richiesto o ammesso dalla specifica funzionale, senza rappresentare il valore concretamente ricevuto o prodotto durante l'esecuzione.

Ad esempio, un elemento `PatientBirthDate` può specificare la presenza della data di nascita del paziente, senza rappresentare una particolare data.

La stessa informazione può essere soggetta a requisiti differenti in contratti diversi. In questi casi, i requisiti sono rappresentati mediante individui distinti di `ContractElement`.

#### 8.2 Proprietà e relazioni

##### Datatype Properties

```yaml ddta-ontology
record: datatype-properties
module: core
owner: ddta:ContractElement
properties:
  - iri: ddta:minOccurs
    status: approved
    domain: ddta:ContractElement
    range: xsd:integer
    label:
      en: minimum occurrences
      it: occorrenze minime
    definition:
      en: >-
        Specifies the minimum number of occurrences
        required for an element by its contract.
      it: >-
        Specifica il numero minimo di occorrenze
        richieste per un elemento dal relativo
        contratto.

  - iri: ddta:maxOccurs
    status: approved
    domain: ddta:ContractElement
    range: xsd:integer
    label:
      en: maximum occurrences
      it: occorrenze massime
    definition:
      en: >-
        Specifies the maximum number of occurrences
        permitted for an element by its contract.
      it: >-
        Specifica il numero massimo di occorrenze
        ammesse per un elemento dal relativo
        contratto.
```

**Lettura delle proprietà.**

`minOccurs` e `maxOccurs` specificano le cardinalità dell'elemento nel contratto.

I valori sono letterali `xsd:integer` non negativi. La sintassi Turtle `0`, `1`, `2` dichiara direttamente il datatype richiesto; stringhe, decimali, booleani e risorse RDF non sono valori ammessi.

Le cardinalità riguardano le occorrenze richieste o ammesse dalla specifica funzionale, non il numero di individui `ContractElement` presenti nel grafo RDF.

| `minOccurs` | `maxOccurs` | Significato |
|---|---|---|
| `0` | `1` | Elemento facoltativo, ammesso al massimo una volta |
| `1` | `1` | Elemento obbligatorio, esattamente una volta |
| `0` | `3` | Da zero a tre occorrenze |
| `1` | `3` | Da una a tre occorrenze |

L'obbligatorietà è espressa mediante `minOccurs` e non richiede una proprietà booleana aggiuntiva.

Quando una cardinalità non è dichiarata, il relativo limite non è specificato nella documentazione. L'assenza di `minOccurs` non equivale a dichiarare zero; l'assenza di `maxOccurs` non equivale a dichiarare un massimo illimitato.

##### Object Properties

```yaml ddta-ontology
record: object-properties
module: core
owner: ddta:ContractElement
properties:
  - iri: ddta:hasSubContractElement
    status: approved
    domain: ddta:ContractElement
    range: ddta:ContractElement
    label:
      en: has sub contract element
      it: ha un sottoelemento contrattuale
    definition:
      en: >-
        Relates a contract element to another contract element that
        directly constitutes part of its informational structure.
      it: >-
        Collega un elemento contrattuale a un altro elemento contrattuale
        che costituisce direttamente parte della sua struttura informativa.
```

La relazione `hasSubContractElement` rappresenta la composizione informativa diretta. La decomposizione può essere ricorsiva, ma la proprietà non è transitiva; non sono ammessi cicli. Non introduce una nuova classe. Le cardinalità dei sottoelementi sono relative alla struttura del loro elemento padre; l'obbligatorietà di più sottoelementi non esprime una scelta esclusiva. Gli elementi possono essere condivisi quando rappresentano lo stesso requisito con gli stessi vincoli.

La relazione di appartenenza a un contratto è rappresentata mediante `hasContractElement`, definita nella scheda `Contract`:

`Contract → hasContractElement → ContractElement`

La navigazione inversa consente di individuare i contratti associati a un elemento senza introdurre una proprietà inversa aggiuntiva.

**Lettura delle relazioni.**

Un `ContractElement` è identificato indipendentemente dal contratto che lo utilizza, ma le sue cardinalità e i suoi vincoli appartengono alla specifica contrattuale rappresentata.

Quando due contratti richiedono la stessa informazione con cardinalità o condizioni differenti, utilizzano individui `ContractElement` distinti.

Lo stesso individuo può essere riutilizzato in più contratti quando rappresenta il medesimo requisito, con gli stessi vincoli.

##### Riutilizzo delle identità e delle definizioni specialistiche

Uno stesso `ContractElement` può appartenere a più contratti e a più strutture informative, quando rappresenta la medesima informazione prevista con requisiti locali compatibili e condivisi. Non si introduce un vincolo di appartenenza esclusiva. Requisiti indipendenti o differenti richiedono elementi distinti; il solo `ContentType` comune non stabilisce la continuità informativa tra tali elementi. `isDerivedFrom` documenta una derivazione, non una generica equivalenza tra requisiti.

**Esempio illustrativo — Convergenza e distribuzione.** `AcquisitionOutput` contiene `ImageA`, `KeyGenerationOutput` contiene `KeyA` e `EncryptionInput` contiene entrambi, riutilizzando le medesime identità RDF. Altri contratti possono utilizzare `ImageA` per riconoscimento o archiviazione. La convergenza e la distribuzione non richiedono nuove proprietà. La condivisione identifica dipendenze informative previste, non un flusso di esecuzione verificato.

**Esempio illustrativo — Riutilizzo delle parti.** `ReceptionOutput` contiene `SignedMessage`, che contiene direttamente `MessageA` e `SignatureA` mediante `hasSubContractElement`. `VerificationInput` riutilizza entrambi i sottoelementi, mentre `ProcessingInput` riutilizza soltanto `MessageA`. La ricerca degli elementi diretti e indiretti può utilizzare il percorso `hasContractElement/hasSubContractElement*`. L'accessibilità operativa e l'eventuale verifica positiva della firma devono essere documentate separatamente.

**Esempio illustrativo — Tipologia riutilizzabile.** Un vocabolario specialistico può dichiarare `img:JPEG` come individuo di `ContentType` e associarvi caratteristiche generali del formato. Elementi contrattuali distinti possono riferirsi allo stesso tipo mediante `hasContentType`, mantenendo requisiti locali indipendenti, ad esempio quantità o risoluzione. La condivisione del tipo non implica la condivisione dell'identità dell'informazione.

**Convergenza e distribuzione mediante identità condivise**

<!-- DDTA-STUDY-EXAMPLE-ELEMENT-SHARING view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/study#> .
ex:AcquisitionOutput a ddta:Contract ; ddta:hasContractElement ex:ImageA .
ex:KeyGenerationOutput a ddta:Contract ; ddta:hasContractElement ex:KeyA .
ex:EncryptionInput a ddta:Contract ; ddta:hasContractElement ex:ImageA, ex:KeyA .
ex:RecognitionInput a ddta:Contract ; ddta:hasContractElement ex:ImageA .
ex:ArchiveInput a ddta:Contract ; ddta:hasContractElement ex:ImageA .
ex:ImageA a ddta:ContractElement .
ex:KeyA a ddta:ContractElement .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_129e842ec806ee["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>AcquisitionOutput</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract</span></div>"]
        direction TB
        O_af616049ccd2d2("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>ImageA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
    end
    subgraph O_7a6c26332a7ed8["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>ArchiveInput</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract</span></div>"]
        direction TB
        O_f2587f0f2e8df2("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>ImageA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
    end
    subgraph O_c6704c3c1f92c7["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>EncryptionInput</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract</span></div>"]
        direction TB
        O_6b001765d64806("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>ImageA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
        O_c07e1b8a87d143("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>KeyA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
    end
    subgraph O_dba09db1c67dbd["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>KeyGenerationOutput</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract</span></div>"]
        direction TB
        O_b6252993912be9("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>KeyA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
    end
    subgraph O_75a476cd11e3e0["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>RecognitionInput</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract</span></div>"]
        direction TB
        O_b14dfc042263c9("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>ImageA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
    end
    classDef DDTA_C_79f0ec56fa96 fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:12px,ry:12px
    class O_129e842ec806ee,O_75a476cd11e3e0,O_7a6c26332a7ed8,O_c6704c3c1f92c7,O_dba09db1c67dbd DDTA_C_79f0ec56fa96
    classDef DDTA_C_e3649365f865 fill:#FFFCF0,stroke:#9CA3AF,color:#9CA3AF,stroke-width:1.2px,rx:7px,ry:7px
    class O_6b001765d64806,O_af616049ccd2d2,O_b14dfc042263c9,O_b6252993912be9,O_c07e1b8a87d143,O_f2587f0f2e8df2 DDTA_C_e3649365f865
```

<!-- /DDTA-STUDY-EXAMPLE -->

ImageA e KeyA conservano le proprie identità RDF anche se ricorrono in più contenitori grafici. La vista non dimostra l’esecuzione di un trasferimento.



**Riutilizzo delle parti di un elemento composto**

<!-- DDTA-STUDY-EXAMPLE-ELEMENT-PARTS view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/study#> .
ex:ReceptionOutput a ddta:Contract ; ddta:hasContractElement ex:SignedMessage .
ex:SignedMessage a ddta:ContractElement ; ddta:hasSubContractElement ex:MessageA, ex:SignatureA .
ex:VerificationInput a ddta:Contract ; ddta:hasContractElement ex:MessageA, ex:SignatureA .
ex:MessageA a ddta:ContractElement .
ex:SignatureA a ddta:ContractElement .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_65673aea1aaaee["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>ReceptionOutput</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract</span></div>"]
        direction TB
        subgraph O_54c9568f985ad9["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>SignedMessage</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>"]
            direction TB
            O_d08e1de7da4b5d("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>MessageA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
            O_f9bd55cb32adf4("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>SignatureA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
        end
    end
    subgraph O_fae1569cb25945["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>VerificationInput</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract</span></div>"]
        direction TB
        O_239f9b002e3532("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>MessageA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
        O_b4801d00c7f0b6("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>SignatureA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
    end
    classDef DDTA_C_79f0ec56fa96 fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:12px,ry:12px
    class O_65673aea1aaaee,O_fae1569cb25945 DDTA_C_79f0ec56fa96
    classDef DDTA_C_e3649365f865 fill:#FFFCF0,stroke:#9CA3AF,color:#9CA3AF,stroke-width:1.2px,rx:7px,ry:7px
    class O_239f9b002e3532,O_54c9568f985ad9,O_b4801d00c7f0b6,O_d08e1de7da4b5d,O_f9bd55cb32adf4 DDTA_C_e3649365f865
```

<!-- /DDTA-STUDY-EXAMPLE -->

Il contenimento grafico rappresenta le relazioni dichiarate, non la creazione di nuove copie delle parti.

##### Interpretazione delle cardinalità annidate

Le cardinalità si riferiscono a una singola occorrenza del contenitore diretto. Si consideri un `ImageRecord` ripetibile 1..10, con `Image` 1..1 e `Metadata` 0..1; all’interno di `Metadata`, `Location` ha cardinalità 1..1. Con tre record, ciascuno contiene un’immagine; se soltanto due record hanno Metadata, vi sono due Location. Location è obbligatoria se Metadata è presente, non in ogni record. Il numero complessivo di immagini è 1..10 e quello delle posizioni 0..10. Questi limiti derivano dalla struttura ad albero e dalle cardinalità esplicite; identità condivise e percorsi multipli non autorizzano somme automatiche.

##### Compatibilità quantitativa tra contratti

Il confronto è distinto dalla validità delle cardinalità locali. Supponendo una corrispondenza informativa già documentata tra due elementi distinti, senza trasformazioni intermedie e con la stessa unità di conteggio, tutte le quantità ammesse dall’output devono essere accettate dall’input affinché vi sia compatibilità quantitativa completa.

| Output | Input | Interpretazione |
|---|---|---|
| 1..5 | 1..10 | Completa: ogni quantità prodotta è accettabile |
| 1..10 | 1..5 | Parziale: da 6 a 10 non sono accettate |
| 6..10 | 1..5 | Nessuna quantità comune |
| Limite non dichiarato | 1..5 | Compatibilità non determinabile dal limite mancante |

Il criterio è l’inclusione dell’intervallo di output in quello di input. Non dimostra la compatibilità semantica né l’effettivo trasferimento. Se è prevista una suddivisione in gruppi o un’altra trasformazione, si confrontano i contratti delle singole funzioni coinvolte. Se viene riutilizzato lo stesso ContractElement, le cardinalità sono una sola specifica, non due vincoli indipendenti. Il criterio costituisce un esempio di analisi, non uno Shape normativo.

**Cardinalità locali e complessive**

<!-- DDTA-STUDY-EXAMPLE-ELEMENT-CARDINALITY view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/study#> .
ex:ImageContract a ddta:Contract ; ddta:hasContractElement ex:ImageRecord .
ex:ImageRecord a ddta:ContractElement ; ddta:minOccurs 1 ; ddta:maxOccurs 10 ; ddta:hasSubContractElement ex:Image, ex:Metadata .
ex:Image a ddta:ContractElement ; ddta:minOccurs 1 ; ddta:maxOccurs 1 .
ex:Metadata a ddta:ContractElement ; ddta:minOccurs 0 ; ddta:maxOccurs 1 ; ddta:hasSubContractElement ex:Location .
ex:Location a ddta:ContractElement ; ddta:minOccurs 1 ; ddta:maxOccurs 1 .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_8feb5d3e0a6177["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>ImageContract</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract</span></div>"]
        direction TB
        subgraph O_092af862f096e1["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>ImageRecord</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:ContractElement</span><span style='display:block;text-align:center;font-size:12px'>1..10</span></div>"]
            direction TB
            O_508e4ef11cbbd2("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>Image</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:ContractElement</span><span style='display:block;text-align:center;font-size:12px'>1..1</span></div>")
            subgraph O_6ae9a63c85497c["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>Metadata</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:ContractElement</span><span style='display:block;text-align:center;font-size:12px'>0..1</span></div>"]
                direction TB
                O_364f2f0b175150("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>Location</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:ContractElement</span><span style='display:block;text-align:center;font-size:12px'>1..1</span></div>")
            end
        end
    end
    classDef DDTA_C_79f0ec56fa96 fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:12px,ry:12px
    class O_8feb5d3e0a6177 DDTA_C_79f0ec56fa96
    classDef DDTA_C_963300b37fb7 fill:#FFFCF0,stroke:#C6A34D,color:#9CA3AF,stroke-width:1.2px,rx:7px,ry:7px
    class O_092af862f096e1,O_364f2f0b175150,O_508e4ef11cbbd2 DDTA_C_963300b37fb7
    classDef DDTA_C_81f47a4bec6f fill:#FFFCF0,stroke:#C6A34D,color:#9CA3AF,stroke-width:1.2px,stroke-dasharray:5 4,rx:7px,ry:7px
    class O_6ae9a63c85497c DDTA_C_81f47a4bec6f
```

<!-- /DDTA-STUDY-EXAMPLE -->

Nell’albero illustrato vi sono 1..10 immagini e 0..10 posizioni. Il minimo 1 di Location è locale a Metadata, che è facoltativo.

#### 8.3 Interrogazioni SPARQL

Le interrogazioni SPARQL recuperano i contratti associati a un elemento e le cardinalità dichiarate.

Le query utilizzano `ex:ExampleContractElement` come individuo di esempio.

##### Q-CEL-01 — Contratti associati all'elemento

**Scopo:** recuperare i contratti che comprendono l'elemento.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?contract
WHERE {
    ?contract
        ddta:hasContractElement
        ex:ExampleContractElement .
}
```

##### Q-CEL-02 — Cardinalità dell'elemento

**Scopo:** recuperare le cardinalità minime e massime dichiarate per l'elemento.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT ?minOccurs ?maxOccurs
WHERE {
    OPTIONAL {
        ex:ExampleContractElement
            ddta:minOccurs ?minOccurs .
    }

    OPTIONAL {
        ex:ExampleContractElement
            ddta:maxOccurs ?maxOccurs .
    }
}
```

##### Q-CEL-03 — Elementi e cardinalità di un contratto

**Scopo:** recuperare gli elementi di un contratto e le rispettive cardinalità dichiarate.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT ?element ?minOccurs ?maxOccurs
WHERE {
    ex:ExampleContract
        ddta:hasContractElement ?element .

    OPTIONAL {
        ?element ddta:minOccurs ?minOccurs .
    }

    OPTIONAL {
        ?element ddta:maxOccurs ?maxOccurs .
    }
}
ORDER BY ?element
```

##### Q-CEL-04 — Discendenti di un elemento contrattuale

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>
SELECT DISTINCT ?element WHERE {
    ex:ExampleContractElement ddta:hasSubContractElement+ ?element .
}
```

##### Q-CEL-05 — Tutti gli elementi di un contratto, anche indiretti

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>
SELECT DISTINCT ?element WHERE {
    ex:ExampleContract ddta:hasContractElement/ddta:hasSubContractElement* ?element .
}
```

##### Interpretazione dei risultati

`Q-CEL-01` recupera i contratti che fanno riferimento all'elemento mediante `hasContractElement`.

`Q-CEL-02` restituisce i limiti dichiarati per l'elemento. Una variabile non valorizzata indica che il corrispondente limite non è specificato nel grafo interrogato.

`Q-CEL-03` consente di esaminare gli elementi diretti di un contratto insieme alle rispettive cardinalità.

`Q-CEL-04` e `Q-CEL-05` navigano la decomposizione ricorsiva senza inferire nuove triple.

Le interrogazioni descrivono la specifica contrattuale. Non verificano il numero di occorrenze effettivamente presenti nei dati ricevuti o prodotti da un processo.

#### 8.4 Vincoli di completezza e coerenza documentale

##### Cardinalità

| Proprietà o relazione | Cardinalità | Stato |
|---|---|---|
| `minOccurs` | `0..1` | Facoltativo |
| `maxOccurs` | `0..1` | Facoltativo |
| Contratti associati mediante `hasContractElement` | `0..*` | Nessun vincolo di presenza |
| Sottoelementi mediante `hasSubContractElement` | `0..*` | Facoltativo |

Un `ContractElement` può essere dichiarato senza specificare immediatamente tutte le sue cardinalità.

Quando entrambe le cardinalità sono presenti, il valore minimo non deve superare il massimo.

##### Controlli SHACL

| ID | Controllo |
|---|---|
| `CEL-01` | `minOccurs` non deve essere maggiore di `maxOccurs` quando entrambi sono dichiarati |
| `CEL-02` | Nessun ciclo nella decomposizione dei ContractElement |
| `CEL-03` | `minOccurs`, se dichiarato, deve essere non negativo |
| `CEL-04` | `maxOccurs`, se dichiarato, deve essere non negativo |

Il controllo riguarda la coerenza dei valori della specifica contrattuale.

Il range `xsd:integer` è dichiarato una sola volta nelle Datatype Properties. I controlli di datatype sono derivati automaticamente dal grafo OWL mediante TR-05; i controlli di dominio e natura del valore sono derivati mediante TR-03 e TR-02. La non negatività non deriva da `xsd:integer`: è dichiarata mediante i due vincoli SHACL espliciti CEL-03 e CEL-04. I controlli sono indipendenti; un valore di tipo errato può produrre più risultati di validazione. Non viene effettuata alcuna conversione automatica del valore dichiarato.

##### Dichiarazione normativa SHACL

```turtle ddta-shacl
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .

ddta:ContractElementOccursIntervalShape a sh:NodeShape ;
    sh:targetClass ddta:ContractElement ;
    sh:severity sh:Violation ;
    sh:sparql [
        sh:message "CEL-01: Il minimo delle occorrenze non deve superare il massimo."@it ;
        sh:message "CEL-01: Minimum occurrences must not exceed maximum occurrences."@en ;
        sh:select """
            PREFIX ddta: <https://w3id.org/ddta/core#>
            SELECT $this WHERE {
                $this ddta:minOccurs ?min .
                $this ddta:maxOccurs ?max .
                FILTER(?min > ?max)
            }
        """
    ] .

ddta:ContractElementDecompositionCycleShape a sh:NodeShape ;
    sh:targetClass ddta:ContractElement ;
    sh:severity sh:Violation ;
    sh:sparql [
        sh:message "CEL-02: La decomposizione degli elementi contrattuali deve essere aciclica."@it ;
        sh:message "CEL-02: Contract element decomposition must be acyclic."@en ;
        sh:select """
            PREFIX ddta: <https://w3id.org/ddta/core#>
            SELECT $this WHERE { $this ddta:hasSubContractElement+ $this . }
        """
    ] .
```

```turtle ddta-shacl
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .

ddta:ContractElementMinOccursNonNegativeShape
    a sh:PropertyShape ;
    sh:targetSubjectsOf ddta:minOccurs ;
    sh:path ddta:minOccurs ;
    sh:minInclusive 0 ;
    sh:severity sh:Violation ;
    sh:message "CEL-03: minOccurs deve essere non negativo."@it ;
    sh:message "CEL-03: minOccurs must be non-negative."@en .

ddta:ContractElementMaxOccursNonNegativeShape
    a sh:PropertyShape ;
    sh:targetSubjectsOf ddta:maxOccurs ;
    sh:path ddta:maxOccurs ;
    sh:minInclusive 0 ;
    sh:severity sh:Violation ;
    sh:message "CEL-04: maxOccurs deve essere non negativo."@it ;
    sh:message "CEL-04: maxOccurs must be non-negative."@en .
```

I controlli CEL-03 e CEL-04 si applicano a ogni dichiarazione della rispettiva proprietà, indipendentemente dal tipo esplicito del soggetto. Non impongono la presenza della proprietà. L'assenza di un limite conserva il significato di limite non specificato.

Il controllo `CEL-02` identifica i cicli, anche indiretti. I discendenti sono interrogabili mediante `ddta:hasSubContractElement+`, senza inferire relazioni dirette.

Il controllo `CEL-01` identifica gli elementi per i quali è dichiarato un minimo maggiore del massimo.

Se uno dei due valori non è presente, il confronto non viene effettuato.

Lo Shape appartiene al grafo SHACL separato, non al `core.ttl` dell'ontologia OWL.

#### 8.5 Esempio illustrativo (escluso dal TTL generato)

L'esempio considera due contratti di ingresso che richiedono informazioni relative a un'immagine. Nel primo contratto la regione di ritaglio è facoltativa; nel secondo è obbligatoria. I requisiti sono rappresentati da individui `ContractElement` distinti.

**Rappresentazione Turtle:**

<!-- DDTA-STUDY-EXAMPLE-SHEET-08 view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/test#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

ex:StandardImageInputContract
    a ddta:Contract ;
    ddta:hasContractElement ex:OptionalCroppingRegion .

ex:CropRequiredInputContract
    a ddta:Contract ;
    ddta:hasContractElement ex:RequiredCroppingRegion .

ex:OptionalCroppingRegion
    a ddta:ContractElement ;
    ddta:minOccurs 0 ;
    ddta:maxOccurs 1 .

ex:RequiredCroppingRegion
    a ddta:ContractElement ;
    ddta:minOccurs 1 ;
    ddta:maxOccurs 1 .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_2384243e4feb9a["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>CropRequiredInputContract</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract</span></div>"]
        direction TB
        O_c06e1afb8a9a10("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>RequiredCroppingRegion</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:ContractElement</span><span style='display:block;text-align:center;font-size:12px'>1..1</span></div>")
    end
    subgraph O_52833dbea6a0ae["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>StandardImageInputContract</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract</span></div>"]
        direction TB
        O_3ddc9bf69c425d("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>OptionalCroppingRegion</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:ContractElement</span><span style='display:block;text-align:center;font-size:12px'>0..1</span></div>")
    end
    classDef DDTA_C_79f0ec56fa96 fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:12px,ry:12px
    class O_2384243e4feb9a,O_52833dbea6a0ae DDTA_C_79f0ec56fa96
    classDef DDTA_C_963300b37fb7 fill:#FFFCF0,stroke:#C6A34D,color:#9CA3AF,stroke-width:1.2px,rx:7px,ry:7px
    class O_c06e1afb8a9a10 DDTA_C_963300b37fb7
    classDef DDTA_C_81f47a4bec6f fill:#FFFCF0,stroke:#C6A34D,color:#9CA3AF,stroke-width:1.2px,stroke-dasharray:5 4,rx:7px,ry:7px
    class O_3ddc9bf69c425d DDTA_C_81f47a4bec6f
```

<!-- /DDTA-STUDY-EXAMPLE -->

Entrambi gli elementi descrivono una regione di ritaglio, ma impongono requisiti differenti. L'esempio non modella alcun valore concreto della regione, né richiede di definire un tipo tecnico per rappresentarla.

Le cardinalità dichiarate sono coerenti e soddisfano il controllo `CEL-01`.

Le dichiarazioni dell'esempio sono separate da quelle dell'ontologia CORE e non contribuiscono alla generazione del `core.ttl`.


---

<a id="ddta-core-09"></a>

### 9. Scheda ontologica — `Store`

[Torna all’indice](#ddta-core-index)

#### 9.1 Identificazione e definizione

```yaml ddta-ontology
record: class
module: core
iri: ddta:Store
status: approved
subClassOf: ddta:Resource
label:
  en: Store
  it: Deposito logico
definition:
  en: >-
    An identifiable logical storage entity that
    can hold other stores or stored content.
    A store is independent of the underlying
    storage technology and does not imply
    persistence or a dedicated physical device.
  it: >-
    Un'entità di memorizzazione logica identificabile
    che può contenere altri depositi o contenuti
    memorizzati. Uno Store è indipendente dalla
    tecnologia di memorizzazione sottostante e
    non implica persistenza né un dispositivo
    fisico dedicato.
```

`Store` rappresenta un deposito logico nel quale possono essere conservati contenuti identificabili.

La classe è una specializzazione di `Resource`, mediante `rdfs:subClassOf`. Ogni individuo di `Store` appartiene quindi anche alla classe `Resource`.

Uno `Store` può contenere altri Store logici, permettendo di rappresentare strutture di memorizzazione annidate.

L'identità dello Store è indipendente dalla tecnologia utilizzata. Store differenti possono condividere lo stesso dispositivo fisico, mentre uno Store logico può essere realizzato utilizzando più risorse tecniche.

La definizione non impone una particolare tecnologia, né distingue memorizzazione persistente e volatile. Tali caratteristiche possono essere specificate mediante ontologie specializzate.

#### 9.2 Relazioni

```yaml ddta-ontology
record: object-properties
module: core
owner: ddta:Store
properties:
  - iri: ddta:stores
    status: approved
    domain: ddta:Store
    range:
      unionOf:
        - ddta:Store
        - ddta:StoredContent
    label:
      en: stores
      it: memorizza
    definition:
      en: >-
        Relates a store to another store or to
        identifiable content directly held within
        its logical storage structure.
      it: >-
        Collega uno Store a un altro Store oppure
        a un contenuto identificabile conservato
        direttamente nella sua struttura di
        memorizzazione logica.
```

**Lettura delle relazioni.**

`stores` rappresenta il contenimento diretto all'interno della struttura logica di memorizzazione.

La proprietà può collegare:

- uno `Store` a un altro `Store`;
- uno `Store` a uno `StoredContent`.

La relazione non rappresenta un'operazione di scrittura o lettura, né un evento di trasferimento.

Il dominio della proprietà è `Store`, mentre il range è l'unione delle classi `Store` e `StoredContent`.

L'unione è espressa mediante `owl:unionOf`, senza introdurre una nuova classe nominata.

##### Annidamento degli Store

Uno Store può contenere altri Store, permettendo di organizzare logicamente i contenuti su più livelli.

Ad esempio:

`StoreA → stores → ClinicalImagesStore → stores → Image001`

La relazione `stores` non è dichiarata transitiva. Di conseguenza, dall'esistenza dei due collegamenti non viene inferita automaticamente la relazione diretta:

`StoreA → stores → Image001`

La struttura completa può comunque essere percorsa mediante query SPARQL che utilizzano il property path `stores+`.

Uno Store annidato conserva la propria identità. La relazione di contenimento non implica che gli Store coinvolti utilizzino dispositivi fisici differenti.

##### Collegamento con Environment

La relazione `makesAvailable`, definita nella scheda `Environment`, permette di dichiarare uno Store come risorsa disponibile in un ambiente operativo.

`Environment → makesAvailable → Store`

La disponibilità dello Store non implica che uno specifico sistema lo utilizzi effettivamente.

##### Distinzione dalle funzioni

`Store` rappresenta una risorsa, non una capacità funzionale.

Le operazioni di lettura, scrittura e gestione dei contenuti appartengono alle funzioni e ai processi che utilizzano lo Store.

##### Semantica del contenimento

La relazione `stores` rappresenta il contenimento logico; non implica automaticamente l’ereditarietà delle caratterizzazioni del contenitore da parte dei contenuti.

#### 9.3 Interrogazioni SPARQL

Le interrogazioni SPARQL recuperano gli Store e i contenuti direttamente conservati, la struttura di memorizzazione annidata e gli ambienti che rendono disponibile uno Store.

Le query utilizzano `ex:ExampleStore` come individuo di esempio.

##### Q-STO-01 — Store direttamente contenuti

**Scopo:** recuperare gli Store direttamente contenuti nello Store interrogato.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?store
WHERE {
    ex:ExampleStore ddta:stores ?store .
    ?store a ddta:Store .
}
```

La query recupera gli Store direttamente collegati, senza attraversare ulteriori livelli di annidamento.

##### Q-STO-02 — Contenuti direttamente memorizzati

**Scopo:** recuperare i contenuti direttamente conservati nello Store interrogato.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?content
WHERE {
    ex:ExampleStore ddta:stores ?content .
    ?content a ddta:StoredContent .
}
```

La query distingue i contenuti identificabili dagli Store logici annidati.

##### Q-STO-03 — Struttura completa dello Store

**Scopo:** recuperare gli Store e i contenuti raggiungibili attraverso uno o più livelli di memorizzazione.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?element
WHERE {
    ex:ExampleStore ddta:stores+ ?element .
}
```

Il property path `stores+` permette di attraversare ricorsivamente la struttura senza dichiarare transitiva la proprietà OWL.

La query recupera sia gli Store annidati sia i contenuti identificabili raggiungibili.

##### Q-STO-04 — Store contenitori

**Scopo:** recuperare gli Store che contengono direttamente lo Store interrogato.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?parentStore
WHERE {
    ?parentStore ddta:stores ex:ExampleStore .
}
```

La query utilizza la relazione `stores` in direzione inversa, senza richiedere una proprietà OWL aggiuntiva.

##### Q-STO-05 — Ambienti che rendono disponibile lo Store

**Scopo:** recuperare gli ambienti operativi che dichiarano disponibile lo Store.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?environment
WHERE {
    ?environment
        ddta:makesAvailable ex:ExampleStore .
}
```

##### Interpretazione dei risultati

Le query restituiscono le relazioni disponibili nel grafo RDF interrogato, comprese eventuali inferenze rese disponibili dal sistema di interrogazione.

`Q-STO-01` e `Q-STO-02` distinguono gli Store logici annidati dai contenuti direttamente conservati.

`Q-STO-03` recupera l'intera struttura raggiungibile mediante `stores`, senza introdurre nuove relazioni dirette tra lo Store iniziale e i contenuti indiretti.

`Q-STO-04` identifica gli Store contenitori, mentre `Q-STO-05` individua gli ambienti che rendono disponibile lo Store.

Le interrogazioni descrivono la struttura logica dichiarata. Non dimostrano la presenza fisica dei contenuti, l'effettivo funzionamento del deposito o l'applicazione di misure di sicurezza.

#### 9.4 Vincoli di completezza e coerenza documentale

##### Cardinalità

| Relazione | Cardinalità | Stato |
|---|---|---|
| Store direttamente contenuti mediante `stores` | `0..*` | Facoltativo |
| Contenuti direttamente memorizzati mediante `stores` | `0..*` | Facoltativo |
| Store contenitori | `0..*` | Nessun vincolo di presenza |
| Ambienti che rendono disponibile lo Store | `0..*` | Nessun vincolo di presenza |

Uno `Store` può essere dichiarato senza specificare immediatamente i propri contenuti o altri Store annidati.

Non è obbligatorio che uno Store sia contenuto in un altro Store.

Non sono imposte cardinalità minime universali.

##### Controlli SHACL

| ID | Controllo | Severità |
|---|---|---|
| `STO-01` | Il contenimento `stores` non contiene cicli diretti o indiretti | `sh:Violation` |

Il controllo è applicato ai soggetti di `stores`, anche in assenza di una dichiarazione esplicita di tipo. Il percorso `stores+` verifica se il nodo di partenza è raggiungibile da sé stesso dopo almeno un collegamento. Non modifica gli assiomi OWL e non vieta contenitori condivisi.

##### Dichiarazione normativa SHACL

```turtle ddta-shacl
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .

ddta:StoreContainmentShape a sh:NodeShape ;
    sh:targetSubjectsOf ddta:stores ;
    sh:severity sh:Violation ;
    sh:sparql [
        sh:message "STO-01: Il contenimento degli store contiene un ciclo."@it ;
        sh:message "STO-01: Cyclic store containment detected."@en ;
        sh:select """
            PREFIX ddta: <https://w3id.org/ddta/core#>
            SELECT $this WHERE { $this ddta:stores+ $this . }
        """
    ] .
```

Lo Shape appartiene al grafo di validazione separato dal vocabolario OWL.

| Caso di regressione | Esito atteso |
|---|---|
| Store vuoto | Conforme |
| A → B | Conforme |
| A → B → C | Conforme |
| A → A | Violazione |
| A → B → A | Violazione |
| A → B → C → A | Violazione |
| A → C e B → C | Conforme |
| Store → StoredContent | Conforme |

**Caso conforme a STO-01**

<!-- DDTA-STUDY-EXAMPLE-STORE-ACYCLIC view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/study#> .
ex:StoreA a ddta:Store ; ddta:stores ex:StoreB .
ex:StoreB a ddta:Store ; ddta:stores ex:StoreC .
ex:StoreC a ddta:Store .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_35641fd9cd33bc["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IiM0NTg0NUIiIHN0cm9rZS13aWR0aD0iMS43NSIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48ZWxsaXBzZSBjeD0iMTIiIGN5PSI1IiByeD0iOSIgcnk9IjMiLz48cGF0aCBkPSJNMyA1djE0YzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTNWNSIvPjxwYXRoIGQ9Ik0zIDEyYzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTMiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>StoreA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>"]
        direction TB
        subgraph O_84929e9f697abe["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IiM0NTg0NUIiIHN0cm9rZS13aWR0aD0iMS43NSIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48ZWxsaXBzZSBjeD0iMTIiIGN5PSI1IiByeD0iOSIgcnk9IjMiLz48cGF0aCBkPSJNMyA1djE0YzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTNWNSIvPjxwYXRoIGQ9Ik0zIDEyYzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTMiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>StoreB</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>"]
            direction TB
            O_d58caa75bec3b3("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>StoreC</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>")
        end
    end
    classDef DDTA_C_2c6e0269ee60 fill:#F1F5F9,stroke:#64748B,color:#64748B,stroke-width:1.5px
    class O_d58caa75bec3b3 DDTA_C_2c6e0269ee60
    classDef DDTA_C_9c53de845317 fill:#F1F5F9,stroke:#64748B,color:#64748B,stroke-width:1.5px,rx:12px,ry:12px
    class O_35641fd9cd33bc,O_84929e9f697abe DDTA_C_9c53de845317
```

<!-- /DDTA-STUDY-EXAMPLE -->


**Caso negativo STO-01 (Turtle di verifica, non visualizzabile come contenimento conforme).**

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/study#> .
ex:StoreX a ddta:Store ; ddta:stores ex:StoreY .
ex:StoreY a ddta:Store ; ddta:stores ex:StoreX .
```

Il percorso `stores+` ritorna al nodo iniziale da entrambi gli Store. La proiezione grafica deve rifiutare il ciclo, non inventare un contenimento. L'esempio negativo è escluso dai blocchi di rigenerazione Mermaid.

#### 9.5 Esempio illustrativo (escluso dal TTL generato)

L'esempio rappresenta uno Store logico generale che contiene due Store specializzati nell'organizzazione dei contenuti: uno dedicato alle immagini cliniche e uno ai modelli AI.

Entrambi possono utilizzare lo stesso dispositivo fisico, senza che tale dispositivo debba essere rappresentato nel modello logico.

**Rappresentazione Turtle:**

<!-- DDTA-STUDY-EXAMPLE-SHEET-09 view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/test#> .

ex:StoreA
    a ddta:Store ;
    ddta:stores
        ex:ClinicalImagesStore,
        ex:AIModelsStore .

ex:ClinicalImagesStore
    a ddta:Store ;
    ddta:stores ex:Image001 .

ex:AIModelsStore
    a ddta:Store ;
    ddta:stores
        ex:ModelA,
        ex:ModelWeights .

ex:Image001
    a ddta:StoredContent .

ex:ModelA
    a ddta:StoredContent .

ex:ModelWeights
    a ddta:StoredContent .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_0b968682cac5da["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IiM0NTg0NUIiIHN0cm9rZS13aWR0aD0iMS43NSIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48ZWxsaXBzZSBjeD0iMTIiIGN5PSI1IiByeD0iOSIgcnk9IjMiLz48cGF0aCBkPSJNMyA1djE0YzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTNWNSIvPjxwYXRoIGQ9Ik0zIDEyYzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTMiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>StoreA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>"]
        direction TB
        subgraph O_2e6085da818b0c["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IiM0NTg0NUIiIHN0cm9rZS13aWR0aD0iMS43NSIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48ZWxsaXBzZSBjeD0iMTIiIGN5PSI1IiByeD0iOSIgcnk9IjMiLz48cGF0aCBkPSJNMyA1djE0YzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTNWNSIvPjxwYXRoIGQ9Ik0zIDEyYzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTMiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>AIModelsStore</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>"]
            direction TB
            O_fe374b504a913d["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#94A3B8'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#94A3B8'>ModelA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#94A3B8'>ddta:StoredContent</span></div>"]
            O_46526bb16c4aae["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#94A3B8'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#94A3B8'>ModelWeights</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#94A3B8'>ddta:StoredContent</span></div>"]
        end
        subgraph O_1b4c85cb440818["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IiM0NTg0NUIiIHN0cm9rZS13aWR0aD0iMS43NSIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48ZWxsaXBzZSBjeD0iMTIiIGN5PSI1IiByeD0iOSIgcnk9IjMiLz48cGF0aCBkPSJNMyA1djE0YzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTNWNSIvPjxwYXRoIGQ9Ik0zIDEyYzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTMiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>ClinicalImagesStore</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>"]
            direction TB
            O_d060283b6723f1["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#94A3B8'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#94A3B8'>Image001</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#94A3B8'>ddta:StoredContent</span></div>"]
        end
    end
    classDef DDTA_C_9c53de845317 fill:#F1F5F9,stroke:#64748B,color:#64748B,stroke-width:1.5px,rx:12px,ry:12px
    class O_0b968682cac5da,O_1b4c85cb440818,O_2e6085da818b0c DDTA_C_9c53de845317
    classDef DDTA_C_51a0b50eca1f fill:#F1F5F9,stroke:#94A3B8,color:#94A3B8,stroke-width:1.0px,stroke-dasharray:5 4,rx:5px,ry:5px
    class O_46526bb16c4aae,O_d060283b6723f1,O_fe374b504a913d DDTA_C_51a0b50eca1f
```

<!-- /DDTA-STUDY-EXAMPLE -->

Poiché `Store` è sottoclasse di `Resource`, un reasoner può inferire:

```turtle
ex:StoreA a ddta:Resource .
ex:ClinicalImagesStore a ddta:Resource .
ex:AIModelsStore a ddta:Resource .
```

Il modello identifica due Store logici annidati e tre contenuti specifici.

La presenza di `ModelWeights` permette di identificare il file dei pesi come elemento distinto, ad esempio per analizzare una sua modifica non autorizzata.

L'esempio non specifica il formato dei file, il dispositivo fisico utilizzato, la persistenza della memorizzazione o i meccanismi di protezione applicati.

La struttura logica consente di distinguere i requisiti riferiti allo Store complessivo, ai singoli Store annidati e ai contenuti identificabili.

Le dichiarazioni dell'esempio sono separate da quelle dell'ontologia CORE e non contribuiscono alla generazione del `core.ttl`.

---

<a id="ddta-core-10"></a>

### 10. Scheda ontologica — `StoredContent`

[Torna all’indice](#ddta-core-index)

#### 10.1 Identificazione e definizione

```yaml ddta-ontology
record: class
module: core
iri: ddta:StoredContent
status: approved
label:
  en: Stored Content
  it: Contenuto memorizzato
definition:
  en: >-
    An identifiable content entity that can be
    held in a Store. Stored content is distinct
    from the logical storage entity that holds it
    and does not depend on a particular data
    format or storage technology.
  it: >-
    Un'entità di contenuto identificabile che può
    essere conservata in uno Store. Il contenuto
    memorizzato è distinto dal deposito logico
    che lo conserva e non dipende da uno specifico
    formato dei dati o da una tecnologia di
    memorizzazione.
```

`StoredContent` rappresenta un contenuto identificabile che può essere conservato in uno `Store`.

La classe permette di rappresentare contenuti individuali, come una specifica immagine o un file dei pesi di un modello AI, senza introdurre nel CORE classi dipendenti dal dominio applicativo.

L'identità del contenuto è distinta dall'identità dello Store che lo conserva.

Un contenuto può essere identificato indipendentemente dallo Store nel quale è conservato. La medesima entità di contenuto può essere associata a più Store. La condivisione dell’identità di un contenuto memorizzato rappresenta la condivisione dello stesso contenuto logico. Quando due rappresentazioni possono evolvere indipendentemente o possiedono caratteristiche differenti, devono essere documentate mediante identità distinte.

`StoredContent` non è una sottoclasse di `Store` né di `Resource`. Le tre classi rappresentano concetti distinti.

Le caratteristiche specifiche dei contenuti, come formato, struttura, versioni o proprietà dei modelli AI, possono essere rappresentate mediante ontologie specializzate.

#### 10.2 Relazioni

`StoredContent` non introduce Object Properties proprie.

La relazione tra uno Store e i contenuti che conserva è rappresentata mediante `stores`, definita nella scheda `Store`:

`Store → stores → StoredContent`

La stessa proprietà permette inoltre di rappresentare l'annidamento degli Store:

`Store → stores → Store`

**Lettura delle relazioni.**

`stores` identifica i contenuti direttamente conservati in uno Store logico.

Un contenuto può essere raggiungibile attraverso più livelli di annidamento. Ad esempio:

`StoreA → stores → ModelStore → stores → ModelWeights`

In questo caso `ModelWeights` è direttamente conservato in `ModelStore` ed è raggiungibile da `StoreA` attraverso la struttura di memorizzazione.

La proprietà `stores` non è transitiva. Il collegamento indiretto non implica automaticamente una relazione diretta tra `StoreA` e `ModelWeights`.

Uno stesso `StoredContent` può essere collegato a più Store logici che espongono il medesimo contenuto. Questa dichiarazione non dimostra l’identità fisica dei supporti né la sincronizzazione dei dati.

L'identificazione di un contenuto non ne garantisce l'integrità, l'autenticità o la disponibilità operativa.

##### Identità distinte e trasferimenti tra Store

Un file di configurazione conservato in uno `StableStore` e la configurazione caricata in uno `RunningStore` sono rappresentati mediante due individui distinti quando possono essere modificati indipendentemente. Il trasferimento è documentato mediante la lettura del contenuto sorgente, la continuità informativa e la scrittura nel deposito di destinazione, a livello operativo (PROCESS e DATA). La scrittura deve ancora essere consolidata nel modulo DATA; questo esempio è concettuale.

<!-- DDTA-STUDY-EXAMPLE-CONTENT-COPIES view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/study#> .
ex:StableConfigurationStore a ddta:Store ; ddta:stores ex:ConfigurationFile .
ex:RunningConfigurationStore a ddta:Store ; ddta:stores ex:RuntimeConfiguration .
ex:ConfigurationFile a ddta:StoredContent .
ex:RuntimeConfiguration a ddta:StoredContent .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_e82b6d7a4b93ac["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IiM0NTg0NUIiIHN0cm9rZS13aWR0aD0iMS43NSIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48ZWxsaXBzZSBjeD0iMTIiIGN5PSI1IiByeD0iOSIgcnk9IjMiLz48cGF0aCBkPSJNMyA1djE0YzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTNWNSIvPjxwYXRoIGQ9Ik0zIDEyYzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTMiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>RunningConfigurationStore</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>"]
        direction TB
        O_60324e8cfc51f5["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#94A3B8'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#94A3B8'>RuntimeConfiguration</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#94A3B8'>ddta:StoredContent</span></div>"]
    end
    subgraph O_f89b2e18f72e6e["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IiM0NTg0NUIiIHN0cm9rZS13aWR0aD0iMS43NSIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48ZWxsaXBzZSBjeD0iMTIiIGN5PSI1IiByeD0iOSIgcnk9IjMiLz48cGF0aCBkPSJNMyA1djE0YzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTNWNSIvPjxwYXRoIGQ9Ik0zIDEyYzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTMiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>StableConfigurationStore</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>"]
        direction TB
        O_7e7aea5f5ee480["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#94A3B8'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#94A3B8'>ConfigurationFile</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#94A3B8'>ddta:StoredContent</span></div>"]
    end
    classDef DDTA_C_9c53de845317 fill:#F1F5F9,stroke:#64748B,color:#64748B,stroke-width:1.5px,rx:12px,ry:12px
    class O_e82b6d7a4b93ac,O_f89b2e18f72e6e DDTA_C_9c53de845317
    classDef DDTA_C_51a0b50eca1f fill:#F1F5F9,stroke:#94A3B8,color:#94A3B8,stroke-width:1.0px,stroke-dasharray:5 4,rx:5px,ry:5px
    class O_60324e8cfc51f5,O_7e7aea5f5ee480 DDTA_C_51a0b50eca1f
```

<!-- /DDTA-STUDY-EXAMPLE -->

La vista mostra le sole identità e collocazioni CORE. I nomi degli Store non dichiarano le sottoclassi DATA. Lettura, continuità informativa e scrittura non sono ancora rappresentate in questo grafo.

Il percorso informativo (lettura, continuità e scrittura) non è rappresentato da nuove proprietà RDF in questo esempio. Non si introduce una relazione diretta di copia tra StoredContent, né si estende `isDerivedFrom` a StoredContent. La sola presenza di una lettura e una scrittura non dimostra l'identità dei valori: occorre documentare il collegamento informativo tra le operazioni.

La distinzione permette anche di caratterizzare separatamente una chiave conservata in forma cifrata e la sua rappresentazione in chiaro dopo una decifratura documentata. Le caratterizzazioni e le proprietà di sicurezza di una rappresentazione non sono automaticamente attribuite all'altra.

**Un contenuto logico condiviso**

<!-- DDTA-STUDY-EXAMPLE-CONTENT-SHARING view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/study#> .
ex:StoreA a ddta:Store ; ddta:stores ex:SharedContent .
ex:StoreB a ddta:Store ; ddta:stores ex:SharedContent .
ex:SharedContent a ddta:StoredContent .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_35641fd9cd33bc["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IiM0NTg0NUIiIHN0cm9rZS13aWR0aD0iMS43NSIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48ZWxsaXBzZSBjeD0iMTIiIGN5PSI1IiByeD0iOSIgcnk9IjMiLz48cGF0aCBkPSJNMyA1djE0YzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTNWNSIvPjxwYXRoIGQ9Ik0zIDEyYzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTMiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>StoreA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>"]
        direction TB
        O_d3e64e5d7e0b00["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#94A3B8'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#94A3B8'>SharedContent</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#94A3B8'>ddta:StoredContent</span></div>"]
    end
    subgraph O_de468d1aa9c8dd["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IiM0NTg0NUIiIHN0cm9rZS13aWR0aD0iMS43NSIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48ZWxsaXBzZSBjeD0iMTIiIGN5PSI1IiByeD0iOSIgcnk9IjMiLz48cGF0aCBkPSJNMyA1djE0YzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTNWNSIvPjxwYXRoIGQ9Ik0zIDEyYzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTMiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>StoreB</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>"]
        direction TB
        O_0e8024c93a0cb3["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#94A3B8'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#94A3B8'>SharedContent</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#94A3B8'>ddta:StoredContent</span></div>"]
    end
    classDef DDTA_C_9c53de845317 fill:#F1F5F9,stroke:#64748B,color:#64748B,stroke-width:1.5px,rx:12px,ry:12px
    class O_35641fd9cd33bc,O_de468d1aa9c8dd DDTA_C_9c53de845317
    classDef DDTA_C_51a0b50eca1f fill:#F1F5F9,stroke:#94A3B8,color:#94A3B8,stroke-width:1.0px,stroke-dasharray:5 4,rx:5px,ry:5px
    class O_0e8024c93a0cb3,O_d3e64e5d7e0b00 DDTA_C_51a0b50eca1f
```

<!-- /DDTA-STUDY-EXAMPLE -->

Le due occorrenze grafiche di SharedContent corrispondono allo stesso IRI, non a due copie indipendenti.

#### 10.3 Interrogazioni SPARQL

Le interrogazioni SPARQL recuperano gli Store che conservano un contenuto e permettono di risalire alla struttura logica di memorizzazione.

Le query utilizzano `ex:ExampleStoredContent` come individuo di esempio.

##### Q-SCT-01 — Store che conserva direttamente il contenuto

**Scopo:** recuperare gli Store che dichiarano di conservare direttamente il contenuto.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?store
WHERE {
    ?store
        ddta:stores ex:ExampleStoredContent .

    ?store a ddta:Store .
}
```

##### Q-SCT-02 — Store dai quali il contenuto è raggiungibile

**Scopo:** recuperare tutti gli Store dai quali il contenuto è raggiungibile attraverso uno o più livelli della relazione `stores`.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?store
WHERE {
    ?store
        ddta:stores+ ex:ExampleStoredContent .

    ?store a ddta:Store .
}
```

Il property path `stores+` comprende gli Store che conservano direttamente il contenuto e quelli che lo raggiungono attraverso altri Store annidati.

La query non richiede che `stores` sia dichiarata transitiva nell'ontologia OWL.

##### Q-SCT-03 — Contenuti conservati in più Store

**Scopo:** individuare i contenuti associati direttamente a più Store distinti.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>

SELECT DISTINCT ?content ?storeA ?storeB
WHERE {
    ?storeA ddta:stores ?content .
    ?storeB ddta:stores ?content .

    ?storeA a ddta:Store .
    ?storeB a ddta:Store .
    ?content a ddta:StoredContent .

    FILTER(STR(?storeA) < STR(?storeB))
}
```

La query restituisce coppie di Store con IRI differenti che dichiarano di conservare il medesimo individuo `StoredContent`.

L'utilizzo dello stesso individuo identifica lo stesso contenuto logico, senza dimostrare l'identità dei dati fisicamente conservati.

##### Interpretazione dei risultati

`Q-SCT-01` recupera gli Store direttamente collegati al contenuto.

`Q-SCT-02` recupera anche gli Store che contengono indirettamente il contenuto attraverso altri Store logici.

`Q-SCT-03` individua contenuti associati a più Store, permettendo di esaminare situazioni di memorizzazione logicamente condivisa.

Le query descrivono la struttura logica dichiarata nel grafo RDF. Non verificano la presenza fisica dei file, l'uguaglianza delle copie o lo stato di integrità dei contenuti.

#### 10.4 Vincoli di completezza e coerenza documentale

##### Cardinalità

| Relazione | Cardinalità | Stato |
|---|---|---|
| Store che conservano direttamente il contenuto | `0..*` | Nessun vincolo di presenza |
| Store dai quali il contenuto è raggiungibile indirettamente | `0..*` | Nessun vincolo di presenza |

Un `StoredContent` può essere dichiarato senza specificare immediatamente lo Store nel quale viene conservato.

Non è richiesto che un contenuto sia conservato in un unico Store.

Non sono imposte cardinalità minime universali.

##### Controlli SHACL

Non sono definiti controlli SHACL specifici per la classe `StoredContent`.

La relazione `stores` è definita nella scheda `Store` mediante:

- `rdfs:domain ddta:Store`;
- `rdfs:range` costituito dall'unione OWL di `ddta:Store` e `ddta:StoredContent`.

Il range consente che l'oggetto della relazione sia uno Store oppure uno StoredContent.

L'appartenenza a tale unione non determina automaticamente quale delle due classi debba essere assegnata all'oggetto. La classificazione specifica può essere dichiarata esplicitamente o derivare da ulteriori assiomi.

Non viene generato uno `sh:NodeShape` specifico per `StoredContent`.

#### 10.5 Esempio illustrativo (escluso dal TTL generato)

L'esempio rappresenta uno Store generale che contiene due Store logici: uno dedicato alle immagini e uno ai modelli AI.

La struttura permette di identificare singoli contenuti, compreso un file dei pesi di un modello.

**Rappresentazione Turtle:**

<!-- DDTA-STUDY-EXAMPLE-SHEET-10 view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/test#> .

ex:StoreA
    a ddta:Store ;
    ddta:stores
        ex:ClinicalImagesStore,
        ex:AIModelsStore .

ex:ClinicalImagesStore
    a ddta:Store ;
    ddta:stores
        ex:Image001,
        ex:Image002 .

ex:AIModelsStore
    a ddta:Store ;
    ddta:stores
        ex:ModelA,
        ex:ModelWeights .

ex:Image001
    a ddta:StoredContent .

ex:Image002
    a ddta:StoredContent .

ex:ModelA
    a ddta:StoredContent .

ex:ModelWeights
    a ddta:StoredContent .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_0b968682cac5da["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IiM0NTg0NUIiIHN0cm9rZS13aWR0aD0iMS43NSIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48ZWxsaXBzZSBjeD0iMTIiIGN5PSI1IiByeD0iOSIgcnk9IjMiLz48cGF0aCBkPSJNMyA1djE0YzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTNWNSIvPjxwYXRoIGQ9Ik0zIDEyYzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTMiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>StoreA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>"]
        direction TB
        subgraph O_2e6085da818b0c["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IiM0NTg0NUIiIHN0cm9rZS13aWR0aD0iMS43NSIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48ZWxsaXBzZSBjeD0iMTIiIGN5PSI1IiByeD0iOSIgcnk9IjMiLz48cGF0aCBkPSJNMyA1djE0YzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTNWNSIvPjxwYXRoIGQ9Ik0zIDEyYzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTMiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>AIModelsStore</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>"]
            direction TB
            O_fe374b504a913d["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#94A3B8'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#94A3B8'>ModelA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#94A3B8'>ddta:StoredContent</span></div>"]
            O_46526bb16c4aae["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#94A3B8'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#94A3B8'>ModelWeights</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#94A3B8'>ddta:StoredContent</span></div>"]
        end
        subgraph O_1b4c85cb440818["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IiM0NTg0NUIiIHN0cm9rZS13aWR0aD0iMS43NSIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48ZWxsaXBzZSBjeD0iMTIiIGN5PSI1IiByeD0iOSIgcnk9IjMiLz48cGF0aCBkPSJNMyA1djE0YzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTNWNSIvPjxwYXRoIGQ9Ik0zIDEyYzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTMiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>ClinicalImagesStore</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>"]
            direction TB
            O_d060283b6723f1["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#94A3B8'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#94A3B8'>Image001</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#94A3B8'>ddta:StoredContent</span></div>"]
            O_cbdb11a64965d4["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#94A3B8'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#94A3B8'>Image002</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#94A3B8'>ddta:StoredContent</span></div>"]
        end
    end
    classDef DDTA_C_9c53de845317 fill:#F1F5F9,stroke:#64748B,color:#64748B,stroke-width:1.5px,rx:12px,ry:12px
    class O_0b968682cac5da,O_1b4c85cb440818,O_2e6085da818b0c DDTA_C_9c53de845317
    classDef DDTA_C_51a0b50eca1f fill:#F1F5F9,stroke:#94A3B8,color:#94A3B8,stroke-width:1.0px,stroke-dasharray:5 4,rx:5px,ry:5px
    class O_46526bb16c4aae,O_cbdb11a64965d4,O_d060283b6723f1,O_fe374b504a913d DDTA_C_51a0b50eca1f
```

<!-- /DDTA-STUDY-EXAMPLE -->

In questa rappresentazione `ModelWeights` è un contenuto distinto, identificabile indipendentemente dagli altri contenuti conservati nello stesso Store.

Questo permette, ad esempio, di riferire un'analisi di sicurezza a un possibile intervento non autorizzato sul file dei pesi, senza dover modellare individualmente tutti i contenuti dello Store.

Il collegamento tra `ModelA` e `ModelWeights` come modello e relativi pesi non è rappresentato dalla relazione `stores`: tale relazione esprime esclusivamente l'organizzazione logica della memorizzazione.

La rappresentazione specifica dei modelli AI e delle relazioni tra modelli, pesi e versioni appartiene alle ontologie specializzate.

L'esempio non afferma che i contenuti siano effettivamente integri, che siano utilizzati da un processo o che siano protetti mediante particolari meccanismi di sicurezza.

Le dichiarazioni dell'esempio sono separate da quelle dell'ontologia CORE e non contribuiscono alla generazione del `core.ttl`.

---

<a id="ddta-core-11"></a>

### 11. Scheda ontologica — `Boundary`

[Torna all’indice](#ddta-core-index)

#### 11.1 Identificazione e definizione

```yaml ddta-ontology
record: class
module: core
iri: ddta:Boundary
status: approved
label:
  en: Boundary
  it: Confine logico
definition:
  en: >-
    An identifiable logical boundary associated
    with a system that delineates a set of
    resources and may directly contain other
    logical boundaries. Boundaries may overlap or
    be explicitly nested, without implying a
    specific protection mechanism.
  it: >-
    Un confine logico identificabile associato
    a un sistema che delimita un insieme di
    risorse e può racchiudere direttamente altri
    confini logici. I confini possono sovrapporsi
    o essere esplicitamente annidati, senza implicare
    uno specifico meccanismo di protezione.
```

Un `Boundary` rappresenta un confine logico associato a un `System`, utilizzato per delimitare un insieme di risorse e, quando necessario, racchiudere altri confini logici.

Un sistema può avere più Boundary, ciascuno dei quali identifica un ambito logico distinto.

La stessa risorsa può appartenere a più Boundary. Di conseguenza, i confini possono sovrapporsi senza essere necessariamente disgiunti o organizzati gerarchicamente.

L'appartenenza di una risorsa a un Boundary è indipendente dall'ambiente operativo che la rende disponibile e dalle relazioni di memorizzazione tra risorse.

Un Boundary non rappresenta necessariamente un confine fisico o geografico e non implica, da solo, l'esistenza di particolari requisiti o meccanismi di sicurezza.

#### 11.2 Relazioni

```yaml ddta-ontology
record: object-properties
module: core
owner: ddta:Boundary
properties:
  - iri: ddta:hasBoundary
    status: approved
    domain: ddta:System
    range: ddta:Boundary
    label:
      en: has boundary
      it: ha un confine
    definition:
      en: >-
        Relates a system to one of its
        associated logical boundaries.
      it: >-
        Collega un sistema a uno dei
        confini logici a esso associati.

  - iri: ddta:encloses
    status: approved
    domain: ddta:Boundary
    range:
      unionOf:
        - ddta:Resource
        - ddta:Boundary
    label:
      en: encloses
      it: racchiude
    definition:
      en: >-
        Relates a logical boundary to a resource
        or another logical boundary explicitly
        and directly enclosed within it.
      it: >-
        Collega un confine logico a una risorsa
        o a un altro confine logico esplicitamente
        e direttamente racchiuso al suo interno.
```

**Lettura delle relazioni.**

`hasBoundary` associa un `System` ai suoi confini logici.

La relazione non implica che il sistema abbia un solo Boundary. Più confini possono essere associati allo stesso sistema.

`encloses` identifica le risorse e gli altri Boundary esplicitamente e direttamente inclusi in un determinato Boundary. Il range è l'unione OWL di `Resource` e `Boundary`, non la loro intersezione.

Poiché `Store` è una sottoclasse di `Resource`, uno Store può essere racchiuso in un Boundary senza richiedere una proprietà aggiuntiva.

Analogamente, altre specializzazioni di `Resource` possono essere incluse nei confini.

La stessa risorsa può essere collegata mediante `encloses` a più Boundary. Tale appartenenza multipla non rende i Boundary equivalenti.

##### Annidamento esplicito dei confini

La stessa relazione `encloses` consente di racchiudere un Boundary in un altro Boundary, senza introdurre nuove classi o proprietà. L'annidamento è facoltativo e ricorsivo; non è obbligatorio organizzare tutti i confini in un albero. Sono ammesse sovrapposizioni e appartenenze multiple. Il contenimento di un Boundary in sé stesso, direttamente o indirettamente, non è conforme alla convenzione documentale.

La relazione rimane non transitiva: se `BoundaryA encloses BoundaryB` e `BoundaryB encloses ResourceR`, la tripla diretta `BoundaryA encloses ResourceR` non viene inferita. È tuttavia possibile ricostruire il contenimento indiretto mediante un percorso `encloses+` per le analisi che lo richiedono. L'appartenenza diretta e quella raggiungibile attraverso l'annidamento sono informazioni distinte.

L'annidamento non implica una gerarchia tra sistemi o ambienti, né attribuisce ruoli, permessi, fiducia, isolamento o proprietà di sicurezza ai confini o alle risorse. L'associazione `hasBoundary` rimane indipendente e non viene propagata automaticamente.

##### Indipendenza dalla struttura di memorizzazione

L'appartenenza a un Boundary è indipendente dalla relazione `stores`.

Ad esempio:

`StoreA → stores → StoreB`

non implica che i due Store appartengano allo stesso Boundary.

Se un Boundary racchiude `StoreA`, l'appartenenza di `StoreB` deve essere dichiarata separatamente.

La relazione `encloses` non è transitiva e non propaga automaticamente l'appartenenza lungo le relazioni di memorizzazione. I percorsi di annidamento usano esclusivamente `encloses`, mai `stores`.

##### Indipendenza dalle proprietà di sicurezza

Un Boundary delimita un ambito logico, ma non definisce automaticamente le proprietà di sicurezza delle risorse racchiuse.

Ad esempio, l'appartenenza a un Boundary non dimostra che le risorse siano cifrate, anonimizzate o protette mediante altri meccanismi.

I requisiti di sicurezza e le relative condizioni di applicazione possono essere descritti attraverso ontologie specializzate.

**Annidamento e sovrapposizione di confini**

<!-- DDTA-STUDY-EXAMPLE-BOUNDARY-NESTED view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/study#> .
ex:ApplicationBoundary a ddta:Boundary ; ddta:encloses ex:ApplicationStore, ex:KeyBoundary, ex:SharedResource .
ex:KeyBoundary a ddta:Boundary ; ddta:encloses ex:KeyStore .
ex:OtherBoundary a ddta:Boundary ; ddta:encloses ex:SharedResource .
ex:ApplicationStore a ddta:Store .
ex:KeyStore a ddta:Store .
ex:SharedResource a ddta:Resource .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_119e9bcea35f01["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNCODVDNUMiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xNCAyLjggMjMgNnY3LjdjMCA1LjUtNC4xIDkuNS05IDExLjUtNC45LTItOS02LTktMTEuNVY2bDktMy4yWiIvPjxwYXRoIGQ9Ik0xMCAxNGg4TTE0IDEwdjgiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#B85C5C'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#B85C5C'>ApplicationBoundary</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#B85C5C'>ddta:Boundary</span></div>"]
        direction TB
        O_9c7cd6e74de4af("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>ApplicationStore</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>")
        subgraph O_175900952eb957["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNCODVDNUMiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xNCAyLjggMjMgNnY3LjdjMCA1LjUtNC4xIDkuNS05IDExLjUtNC45LTItOS02LTktMTEuNVY2bDktMy4yWiIvPjxwYXRoIGQ9Ik0xMCAxNGg4TTE0IDEwdjgiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#B85C5C'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#B85C5C'>KeyBoundary</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#B85C5C'>ddta:Boundary</span></div>"]
            direction TB
            O_10343fb7db80da("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>KeyStore</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>")
        end
        O_3b10003df7cac4["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#111827'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#111827'>SharedResource</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#111827'>ddta:Resource</span></div>"]
    end
    subgraph O_9840a7a70a860e["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNCODVDNUMiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xNCAyLjggMjMgNnY3LjdjMCA1LjUtNC4xIDkuNS05IDExLjUtNC45LTItOS02LTktMTEuNVY2bDktMy4yWiIvPjxwYXRoIGQ9Ik0xMCAxNGg4TTE0IDEwdjgiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#B85C5C'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#B85C5C'>OtherBoundary</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#B85C5C'>ddta:Boundary</span></div>"]
        direction TB
        O_a8cdedcaa44b03["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#111827'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#111827'>SharedResource</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#111827'>ddta:Resource</span></div>"]
    end
    classDef DDTA_C_2c6e0269ee60 fill:#F1F5F9,stroke:#64748B,color:#64748B,stroke-width:1.5px
    class O_10343fb7db80da,O_9c7cd6e74de4af DDTA_C_2c6e0269ee60
    classDef DDTA_C_069d7d57acd8 fill:#FFFFFF,stroke:#111827,color:#111827,stroke-width:1.5px
    class O_3b10003df7cac4,O_a8cdedcaa44b03 DDTA_C_069d7d57acd8
    classDef DDTA_C_14ee534bd087 fill:#FFFFFF,stroke:#B85C5C,color:#B85C5C,stroke-width:2px,stroke-dasharray:5 4,rx:12px,ry:12px
    class O_119e9bcea35f01,O_175900952eb957,O_9840a7a70a860e DDTA_C_14ee534bd087
```

<!-- /DDTA-STUDY-EXAMPLE -->

KeyBoundary è annidato, SharedResource appartiene a due confini. Non ne deriva ereditarietà delle autorizzazioni.

#### 11.3 Interrogazioni SPARQL

Le interrogazioni SPARQL recuperano i Boundary associati a un sistema, le risorse racchiuse e gli eventuali confini condivisi.

Le query utilizzano gli individui `ex:ExampleSystem`, `ex:ExampleBoundary` ed `ex:ExampleResource` come riferimenti illustrativi.

##### Q-BND-01 — Boundary associati a un sistema

**Scopo:** recuperare tutti i confini logici associati al sistema.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?boundary
WHERE {
    ex:ExampleSystem
        ddta:hasBoundary ?boundary .
}
```

##### Q-BND-02 — Risorse racchiuse in un Boundary

**Scopo:** recuperare le risorse esplicitamente incluse in un determinato confine.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?resource
WHERE {
    ex:ExampleBoundary
        ddta:encloses ?resource .
    FILTER NOT EXISTS { ?resource a ddta:Boundary . }
}
```

##### Q-BND-03 — Boundary che racchiudono una risorsa

**Scopo:** recuperare tutti i confini ai quali una risorsa appartiene.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?boundary
WHERE {
    ?boundary
        ddta:encloses ex:ExampleResource .
}
```

La query permette di identificare risorse appartenenti contemporaneamente a più Boundary.

##### Q-BND-04 — Risorse condivise tra due Boundary

**Scopo:** individuare le risorse esplicitamente racchiuse da due confini distinti.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?resource
WHERE {
    ex:BoundaryA
        ddta:encloses ?resource .

    ex:BoundaryB
        ddta:encloses ?resource .
    FILTER NOT EXISTS { ?resource a ddta:Boundary . }
}
```

La query restituisce le risorse direttamente racchiuse da entrambi i Boundary. Le query Q-BND-02 e Q-BND-04 presuppongono che gli individui Boundary siano esplicitamente tipizzati o riconoscibili come tali nel grafo interrogato; il filtro non costituisce una validazione del tipo Resource.

##### Q-BND-05 — Confronto di appartenenza di due risorse

**Scopo:** confrontare l'appartenenza diretta o indiretta di due risorse ai Boundary associati a un sistema.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?boundary ?sourceInside ?destinationInside
WHERE {
    ex:ExampleSystem
        ddta:hasBoundary ?boundary .

    BIND(
        EXISTS {
            ?boundary ddta:encloses+ ex:SourceResource .
        }
        AS ?sourceInside
    )

    BIND(
        EXISTS {
            ?boundary ddta:encloses+ ex:DestinationResource .
        }
        AS ?destinationInside
    )
}
```

La query permette di verificare, per ogni Boundary associato al sistema, se le due risorse sono raggiungibili mediante uno o più collegamenti `encloses` esplicitamente documentati.

Il confronto delle appartenenze costituisce una base per individuare possibili attraversamenti di confine nelle comunicazioni.

##### Q-BND-06 — Confini direttamente annidati

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?innerBoundary
WHERE {
    ex:ExampleBoundary ddta:encloses ?innerBoundary .
    ?innerBoundary a ddta:Boundary .
}
```

##### Q-BND-07 — Controllo documentale dei cicli di contenimento

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>

SELECT DISTINCT ?boundary
WHERE {
    ?boundary a ddta:Boundary ;
        ddta:encloses+ ?boundary .
}
```

Un risultato non vuoto indica un contenimento ciclico non conforme alla convenzione documentale. Questa interrogazione è illustrativa e non introduce un controllo SHACL automatico.

##### Interpretazione dei risultati

Le query restituiscono le relazioni disponibili nel grafo RDF interrogato.

`Q-BND-01` recupera i confini associati al sistema.

`Q-BND-02` e `Q-BND-03` permettono di navigare la relazione `encloses` nelle due direzioni.

`Q-BND-04` individua le risorse direttamente condivise tra Boundary distinti. `Q-BND-06` recupera invece i confini direttamente annidati. `Q-BND-07` verifica la presenza di cicli.

`Q-BND-05` confronta le appartenenze dirette e indirette di due risorse. Un valore `false` indica l'assenza di un percorso `encloses+` nel grafo interrogato, non dimostra in senso OWL che la risorsa sia esterna.

Per l'analisi degli attraversamenti viene adottata una convenzione locale: rispetto a un Boundary, una risorsa è considerata interna quando è raggiungibile attraverso uno o più collegamenti `encloses`, ed esterna quando non risulta raggiungibile nel grafo assunto completo per quella verifica. La completezza riguarda anche gli eventuali confini annidati; non si segue la struttura `stores`.

Tale convenzione è distinta dalla semantica aperta di OWL.

Il confronto delle appartenenze non dimostra che una comunicazione sia effettivamente avvenuta né che sia sicura.

#### 11.4 Vincoli di completezza e coerenza documentale

##### Cardinalità

| Relazione | Cardinalità | Stato |
|---|---|---|
| Boundary associati a un `System` | `0..*` | Facoltativo |
| Risorse o Boundary direttamente racchiusi mediante `encloses` | `0..*` | Facoltativo |
| Boundary che racchiudono una stessa risorsa | `0..*` | Nessun vincolo di unicità |

Un sistema può essere descritto senza specificare immediatamente i propri Boundary.

Un Boundary può essere dichiarato senza elencare immediatamente tutte le risorse o i confini che racchiude.

Una risorsa può appartenere a più Boundary.

Non sono imposte cardinalità minime universali.

##### Controlli SHACL

`BND-01` vieta i cicli diretti o indiretti di `encloses`.

Le proprietà sono definite mediante:

- `hasBoundary`: `rdfs:domain ddta:System` e `rdfs:range ddta:Boundary`;
- `encloses`: `rdfs:domain ddta:Boundary` e `rdfs:range` pari all'unione OWL di `ddta:Resource` e `ddta:Boundary`.

Gli assiomi RDFS/OWL permettono di inferire le classificazioni associate alle due proprietà.

Non viene introdotto uno Shape SHACL che ripeta sistematicamente i controlli di dominio e range.

```turtle ddta-shacl
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .

ddta:BoundaryContainmentShape a sh:NodeShape ;
    sh:targetSubjectsOf ddta:encloses ;
    sh:severity sh:Violation ;
    sh:sparql [
        sh:message "BND-01: Il contenimento dei boundary contiene un ciclo."@it ;
        sh:message "BND-01: Cyclic boundary containment detected."@en ;
        sh:select """
            PREFIX ddta: <https://w3id.org/ddta/core#>
            SELECT $this WHERE { $this ddta:encloses+ $this . }
        """
    ] .
```

L’annidamento aciclico e la condivisione di risorse fra confini restano ammessi. Q-BND-07 permette di interrogare la medesima struttura.

L'interpretazione locale dell'appartenenza ai confini utilizzata nelle analisi di sicurezza non costituisce un assioma OWL né un controllo SHACL di questa scheda.

#### 11.5 Esempio illustrativo (escluso dal TTL generato)

L'esempio rappresenta un sistema con due Boundary indipendenti e parzialmente sovrapposti.

Il primo delimita un ambito logico di protezione crittografica; il secondo un ambito logico relativo all'anonimizzazione.

Queste denominazioni servono a distinguere i confini e non dichiarano automaticamente meccanismi di protezione.

**Rappresentazione Turtle:**

<!-- DDTA-STUDY-EXAMPLE-SHEET-11 view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/test#> .

ex:ExampleSystem
    a ddta:System ;
    ddta:hasBoundary
        ex:EncryptionBoundary,
        ex:AnonymizationBoundary .

ex:EncryptionBoundary
    a ddta:Boundary ;
    ddta:encloses
        ex:StoreA,
        ex:StoreB .

ex:AnonymizationBoundary
    a ddta:Boundary ;
    ddta:encloses
        ex:StoreA,
        ex:StoreC .

ex:StoreA
    a ddta:Store .

ex:StoreB
    a ddta:Store .

ex:StoreC
    a ddta:Store .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_c9c6dc30648396["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNCODVDNUMiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xNCAyLjggMjMgNnY3LjdjMCA1LjUtNC4xIDkuNS05IDExLjUtNC45LTItOS02LTktMTEuNVY2bDktMy4yWiIvPjxwYXRoIGQ9Ik0xMCAxNGg4TTE0IDEwdjgiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#B85C5C'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#B85C5C'>AnonymizationBoundary</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#B85C5C'>ddta:Boundary</span></div>"]
        direction TB
        O_091a1d57fa2c7e["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#2563EB'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#2563EB'>ExampleSystem</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#2563EB'>ddta:System</span></div>"]
        O_923b7f00019665("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>StoreA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>")
        O_f4ed3001b49a3f("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>StoreC</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>")
    end
    subgraph O_bbc60b33156a5a["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNCODVDNUMiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xNCAyLjggMjMgNnY3LjdjMCA1LjUtNC4xIDkuNS05IDExLjUtNC45LTItOS02LTktMTEuNVY2bDktMy4yWiIvPjxwYXRoIGQ9Ik0xMCAxNGg4TTE0IDEwdjgiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#B85C5C'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#B85C5C'>EncryptionBoundary</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#B85C5C'>ddta:Boundary</span></div>"]
        direction TB
        O_46802a7e50d77e["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#2563EB'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#2563EB'>ExampleSystem</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#2563EB'>ddta:System</span></div>"]
        O_a302f818e7df70("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>StoreA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>")
        O_820be82c81cb0d("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>StoreB</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>")
    end
    classDef DDTA_C_ec3c1934ce4a fill:#E8F1FF,stroke:#2563EB,color:#2563EB,stroke-width:1.5px
    class O_091a1d57fa2c7e,O_46802a7e50d77e DDTA_C_ec3c1934ce4a
    classDef DDTA_C_2c6e0269ee60 fill:#F1F5F9,stroke:#64748B,color:#64748B,stroke-width:1.5px
    class O_820be82c81cb0d,O_923b7f00019665,O_a302f818e7df70,O_f4ed3001b49a3f DDTA_C_2c6e0269ee60
    classDef DDTA_C_14ee534bd087 fill:#FFFFFF,stroke:#B85C5C,color:#B85C5C,stroke-width:2px,stroke-dasharray:5 4,rx:12px,ry:12px
    class O_bbc60b33156a5a,O_c9c6dc30648396 DDTA_C_14ee534bd087
```

<!-- /DDTA-STUDY-EXAMPLE -->

Poiché `Store` è sottoclasse di `Resource`, un reasoner può inferire che `StoreA`, `StoreB` e `StoreC` appartengono anche alla classe `Resource`.

Nel grafo dichiarato:

| Risorsa | EncryptionBoundary | AnonymizationBoundary |
|---|---|---|
| `StoreA` | Interna | Interna |
| `StoreB` | Interna | Non dichiarata interna |
| `StoreC` | Non dichiarata interna | Interna |

Applicando la convenzione locale di analisi, le appartenenze non dichiarate vengono trattate come esterne rispetto al Boundary considerato.

Si considerino due coppie di risorse, confrontandone esclusivamente l’appartenenza ai confini (non sono canali di comunicazione):

- `StoreA → StoreB`
- `StoreA → StoreC`

Il confronto produce:

| Coppia di risorse | EncryptionBoundary | AnonymizationBoundary |
|---|---|---|
| `StoreA → StoreB` | Nessun attraversamento | Attraversamento |
| `StoreA → StoreC` | Attraversamento | Nessun attraversamento |

La tabella illustra il confronto delle appartenenze, non un trasferimento tra Store. Per analizzare un canale effettivamente documentato si considerano le risorse dichiarate come sue estremità; si veda [l’esempio integrativo sui canali direzionali](#ddta-core-16).

L'attraversamento di un Boundary non implica automaticamente una violazione di sicurezza.

Le eventuali condizioni di protezione applicabili al passaggio tra ambiti differenti devono essere specificate separatamente.

L'esempio non dichiara che gli Store siano effettivamente cifrati o che i contenuti siano anonimizzati.

Le dichiarazioni dell'esempio sono separate da quelle dell'ontologia CORE e non contribuiscono alla generazione del `core.ttl`.

---

<a id="ddta-core-12"></a>

### 12. Scheda ontologica — `CommunicationFunction`

[Torna all’indice](#ddta-core-index)

#### 12.1 Identificazione e definizione

```yaml ddta-ontology
record: class
module: core
iri: ddta:CommunicationFunction
status: approved
subClassOf: ddta:Function
label:
  en: Communication Function
  it: Funzione di comunicazione
definition:
  en: >-
    A Function that specifies the capability to
    communicate content between entities according
    to functional requirements and contracts,
    independently of the processes and technical
    mechanisms used to realize the communication.
  it: >-
    Una Function che specifica la capacità di
    comunicare contenuti tra entità secondo
    requisiti e contratti funzionali,
    indipendentemente dai processi e dai
    meccanismi tecnici utilizzati per
    realizzare la comunicazione.
```

`CommunicationFunction` rappresenta una capacità funzionale di comunicazione tra entità.

È una specializzazione di `Function`, mediante `rdfs:subClassOf`, e ne mantiene le caratteristiche fondamentali.

Una comunicazione può interessare entità appartenenti allo stesso sistema oppure a sistemi differenti.

La funzione definisce la capacità di comunicare e i requisiti funzionali applicabili, senza identificarsi con un singolo scambio concretamente eseguito.

La stessa `CommunicationFunction` può essere realizzata mediante processi e tecnologie differenti, purché siano rispettati i contratti funzionali applicabili.

`CommunicationFunction` è distinta da `CommunicationChannel`: la prima rappresenta la capacità, mentre il secondo rappresenta il canale previsto per la comunicazione.

#### 12.2 Relazioni

```yaml ddta-ontology
record: object-properties
module: core
owner: ddta:CommunicationFunction
properties:
  - iri: ddta:usesChannel
    status: approved
    domain: ddta:CommunicationFunction
    range: ddta:CommunicationChannel
    label:
      en: uses channel
      it: utilizza un canale
    definition:
      en: >-
        Relates a communication function to a communication channel
        specified in its description without specifying
        an input or output role and without asserting
        that communication actually occurred.
      it: >-
        Collega una funzione di comunicazione a un canale previsto
        nella sua descrizione senza specificare un ruolo
        di ingresso o uscita e senza affermare che
        la comunicazione sia effettivamente avvenuta.

  - iri: ddta:usesChannelForInput
    status: approved
    subPropertyOf: ddta:usesChannel
    domain: ddta:CommunicationFunction
    range: ddta:CommunicationChannel
    label:
      en: uses channel for input
      it: utilizza un canale per l'ingresso
    definition:
      en: >-
        Relates a communication function to a communication channel
        through which the function is expected to receive
        input, without asserting actual transmission.
      it: >-
        Collega una funzione di comunicazione a un canale mediante il quale
        è prevista la ricezione di un ingresso, senza
        affermare che la trasmissione sia avvenuta.

  - iri: ddta:usesChannelForOutput
    status: approved
    subPropertyOf: ddta:usesChannel
    domain: ddta:CommunicationFunction
    range: ddta:CommunicationChannel
    label:
      en: uses channel for output
      it: utilizza un canale per l'uscita
    definition:
      en: >-
        Relates a communication function to a communication channel
        through which the function is expected to transmit
        output, without asserting actual transmission.
      it: >-
        Collega una funzione di comunicazione a un canale mediante il quale
        è prevista la trasmissione di un'uscita, senza
        affermare che la trasmissione sia avvenuta.
```

**Lettura delle relazioni.**

`usesChannel` associa una `CommunicationFunction` a un `CommunicationChannel` previsto nella descrizione architetturale, senza stabilire se la funzione riceva o trasmetta tramite quel canale. Il soggetto deve essere dichiarato come `CommunicationFunction` o come istanza di una sua sottoclasse documentata, prima delle inferenze di dominio e range (CMF-01).

Le due sottoproprietà `usesChannelForInput` e `usesChannelForOutput` specificano rispettivamente la ricezione e la trasmissione previste per la funzione. Entrambe implicano `usesChannel` per `rdfs:subPropertyOf`, ma la sola relazione generica **non** permette di inferire un ruolo INPUT o OUTPUT.

Queste relazioni non rappresentano trasferimenti effettivamente eseguiti e non implicano che il canale sia operativamente disponibile. Una funzione può prevedere più canali. Per una risposta in direzione opposta a quella del canale dichiarato occorre identificare un canale orientato nel verso opposto; il CORE non attribuisce automaticamente bidirezionalità a un canale.

`hasInputContract` e `hasOutputContract` descrivono requisiti funzionali e non dichiarano né richiedono autonomamente comunicazioni attraverso canali. Un output contrattuale non implica `usesChannelForOutput`: può rimanere interno alla descrizione funzionale.

La presenza di un canale non modifica l'identità funzionale della comunicazione. Processi differenti possono realizzare la stessa capacità comunicativa utilizzando modalità operative diverse, nel rispetto dei contratti applicabili.

##### Relazioni ereditate da Function

In quanto sottoclasse di `Function`, `CommunicationFunction` può utilizzare le relazioni definite nella scheda generale:

- `hasInputContract`: specifica i requisiti sui contenuti in ingresso;
- `hasOutputContract`: specifica i requisiti sui contenuti in uscita;
- `hasSubFunction`: permette la decomposizione funzionale;
- `mustPrecede`: rappresenta vincoli di precedenza funzionale.

Queste proprietà non vengono ridefinite nella presente scheda.

La relazione `realizesFunction`, definita nella scheda `Process`, consente di associare una realizzazione operativa alla funzione di comunicazione.

##### Distinzione da CommunicationChannel

`CommunicationFunction` e `CommunicationChannel` rappresentano concetti distinti.

La funzione descrive la capacità di comunicare secondo requisiti funzionali.

Il canale descrive il collegamento utilizzabile per la comunicazione. Le caratteristiche del canale, comprese la direzione e le estremità della comunicazione, appartengono alla sua descrizione.

Una stessa funzione può essere associata a più canali e uno stesso canale può essere dichiarato da più funzioni. La topologia del canale è descritta da `hasSource` e `hasDestination`; il ruolo dichiarato con `usesChannelForInput` o `usesChannelForOutput` non identifica da solo quale risorsa realizzi la funzione.

##### Relazione con Boundary

La presenza di una funzione di comunicazione non implica automaticamente l'attraversamento di un `Boundary`.

L'eventuale attraversamento dipende dalle risorse coinvolte nella comunicazione e dalla loro appartenenza ai confini logici dichiarati.

La valutazione dell'attraversamento richiede quindi di combinare la descrizione del canale con le relazioni `encloses` definite nella scheda `Boundary`.

L'attraversamento di un confine non implica, da solo, una violazione di sicurezza.

#### 12.3 Interrogazioni SPARQL

Le interrogazioni SPARQL recuperano i canali associati alla funzione, i contratti funzionali e i processi che dichiarano di realizzarla.

Le query utilizzano `ex:ExampleCommunicationFunction` come individuo di esempio.

##### Q-CMF-01 — Canali associati alla funzione

**Scopo:** recuperare i canali previsti per la funzione di comunicazione, inclusi quelli dichiarati attraverso le proprietà direzionali.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?channel
WHERE {
    ex:ExampleCommunicationFunction
        (ddta:usesChannel|ddta:usesChannelForInput|ddta:usesChannelForOutput) ?channel .
}
```

##### Q-CMF-02 — Contratti di ingresso

**Scopo:** recuperare i contratti che specificano i requisiti sugli ingressi della funzione di comunicazione.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?contract
WHERE {
    ex:ExampleCommunicationFunction
        ddta:hasInputContract ?contract .
}
```

##### Q-CMF-03 — Contratti di uscita

**Scopo:** recuperare i contratti che specificano i requisiti sulle uscite attese della funzione di comunicazione.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?contract
WHERE {
    ex:ExampleCommunicationFunction
        ddta:hasOutputContract ?contract .
}
```

##### Q-CMF-04 — Processi che realizzano la funzione

**Scopo:** recuperare i processi che dichiarano di realizzare la funzione di comunicazione.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?process
WHERE {
    ?process
        ddta:realizesFunction
        ex:ExampleCommunicationFunction .
}
```

##### Q-CMF-05 — Funzioni associate a un canale

**Scopo:** recuperare le funzioni di comunicazione associate a uno specifico canale.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?function
WHERE {
    ?function
        (ddta:usesChannel|ddta:usesChannelForInput|ddta:usesChannelForOutput) ex:ExampleChannel .
}
```

##### Q-CMF-06 — Ruolo esplicito dei canali per la funzione

**Scopo:** recuperare soltanto i ruoli INPUT e OUTPUT dichiarati esplicitamente, senza dedurre direzioni da `usesChannel` o dai contratti.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?channel ?role
WHERE {
    VALUES (?property ?role) {
        (ddta:usesChannelForInput "INPUT")
        (ddta:usesChannelForOutput "OUTPUT")
    }
    ex:ExampleCommunicationFunction ?property ?channel .
}
```

##### Interpretazione dei risultati

`Q-CMF-01` recupera i canali dichiarati nella specifica architetturale della funzione, includendo le sottoproprietà senza richiedere inferenza RDFS.

`Q-CMF-02` e `Q-CMF-03` recuperano i contratti funzionali senza rappresentare i contenuti concretamente scambiati.

`Q-CMF-04` permette di individuare le realizzazioni operative dichiarate. La presenza di `realizesFunction` non dimostra che il processo sia conforme ai contratti né che sia stato eseguito.

`Q-CMF-05` permette di individuare le funzioni associate allo stesso canale anche quando dichiarano un ruolo direzionale. `Q-CMF-06` restituisce i ruoli INPUT e OUTPUT esplicitamente descritti; la sola `usesChannel` non produce righe nella query dei ruoli.

Le interrogazioni restituiscono le relazioni disponibili nel grafo RDF interrogato. Non dimostrano l'avvenuta comunicazione, la disponibilità operativa dei canali o la sicurezza degli scambi.

#### 12.4 Vincoli di completezza e coerenza documentale

##### Cardinalità

| Relazione | Cardinalità | Stato |
|---|---|---|
| Canali associati mediante `usesChannel` | `0..*` | Facoltativo |
| Canali dichiarati mediante `usesChannelForInput` | `0..*` | Facoltativo |
| Canali dichiarati mediante `usesChannelForOutput` | `0..*` | Facoltativo |
| Contratti di ingresso | `0..1` | Facoltativo |
| Contratti di uscita | `0..1` | Facoltativo |
| Sottofunzioni | `0..*` | Facoltativo |
| Processi realizzativi | `0..*` | Nessun vincolo di presenza |

Una `CommunicationFunction` può essere descritta prima di specificare il canale utilizzato o il processo che la realizza. Una funzione generica può comprendere sottofunzioni di comunicazione senza utilizzare direttamente canali. I contratti di ingresso e uscita sono facoltativi: la topologia, la caratterizzazione tecnologica e la specifica informativa possono essere documentate indipendentemente, senza un ordine obbligatorio. L’assenza di contratti non genera CON-01; il controllo riguarda esclusivamente un Contract dichiarato senza elementi.

La funzione può prevedere più canali senza che sia necessario dichiararne uno come unico canale obbligatorio.

I vincoli strutturali generali delle funzioni, compresi quelli relativi alla decomposizione e alle precedenze funzionali, rimangono applicabili anche agli individui di `CommunicationFunction`.

##### Controlli SHACL

**CMF-01 — Responsabilità comunicativa.** L’uso diretto di un canale è riservato alle istanze di `CommunicationFunction` e delle sue sottoclassi. La classificazione deve risultare dai tipi dichiarati e dalla gerarchia di classi, non dal dominio delle proprietà di utilizzo del canale.

Le tre proprietà hanno dominio OWL `ddta:CommunicationFunction` e range `ddta:CommunicationChannel`. Le due proprietà direzionali rimangono sottoproprietà di `usesChannel`. Il dominio OWL consente di inferire il tipo; non costituisce un controllo di correttezza documentale. Per questo CMF-01 deve essere valutato sul grafo originale, senza materializzazione RDFS/OWL e prima di qualsiasi arricchimento. Non si introduce un obbligo di dichiarare un canale per ogni CommunicationFunction.

```turtle ddta-shacl
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .

ddta:ExplicitCommunicationFunctionShape a sh:NodeShape ;
    sh:targetSubjectsOf ddta:usesChannel, ddta:usesChannelForInput, ddta:usesChannelForOutput ;
    sh:class ddta:CommunicationFunction ;
    sh:severity sh:Violation ;
    sh:message "CMF-01: Solo le istanze di CommunicationFunction possono utilizzare canali di comunicazione."@it ;
    sh:message "CMF-01: Only CommunicationFunction instances may use communication channels."@en .
```

Lo Shape è separato dal vocabolario OWL. I vincoli generali di Function continuano ad applicarsi. Il CORE non verifica automaticamente la corrispondenza tra funzione e risorsa sorgente/destinataria; le cardinalità delle estremità rimangono definite nella scheda CommunicationChannel.

#### 12.5 Esempio illustrativo (escluso dal TTL generato)

L'esempio rappresenta due funzioni di comunicazione: una trasmette i risultati di un'analisi dermatologica e l'altra li riceve attraverso un unico canale direzionale.

La funzione trasmittente dichiara i propri contratti di ingresso e di uscita e usa `ClinicalResultChannel` in OUTPUT. La funzione ricevente dichiara lo stesso canale in INPUT e un proprio contratto di ingresso. Il contratto di ingresso della funzione trasmittente non implica l'utilizzo di un ulteriore canale. Le due estremità del canale sono risorse dichiarate esplicitamente nell'esempio.

**Rappresentazione Turtle:**

<!-- DDTA-STUDY-EXAMPLE-SHEET-12 view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/test#> .

ex:ClinicalResultCommunication
    a ddta:CommunicationFunction ;
    ddta:hasInputContract
        ex:ClinicalResultInputContract ;
    ddta:hasOutputContract
        ex:ClinicalResultOutputContract ;
    ddta:usesChannelForOutput
        ex:ClinicalResultChannel .

ex:ReceiveClinicalResult
    a ddta:CommunicationFunction ;
    ddta:hasInputContract ex:ClinicalResultOutputContract ;
    ddta:usesChannelForInput ex:ClinicalResultChannel .

ex:ClinicalResultInputContract
    a ddta:Contract .

ex:ClinicalResultOutputContract
    a ddta:Contract .

ex:ClinicalResultSource
    a ddta:Resource .

ex:ClinicalResultDestination
    a ddta:Resource .

ex:ClinicalResultChannel
    a ddta:CommunicationChannel ;
    ddta:hasSource ex:ClinicalResultSource ;
    ddta:hasDestination ex:ClinicalResultDestination .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    O_ea91c9ed4b5c53("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#8870B5'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#8870B5'>ClinicalResultChannel</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#8870B5'>ddta:CommunicationChannel</span></div>")
    subgraph O_50c180a5465927["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#8870B5'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#8870B5'>ClinicalResultCommunication</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#8870B5'>ddta:CommunicationFunction</span></div>"]
        direction TB
        subgraph G_a00881e5cb5dd7["Contracts"]
            direction LR
            O_cb7b6a91f028c4("<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>ClinicalResultInputContract</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · INPUT</span></div>")
            O_ba2e29559a7a92("<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>ClinicalResultOutputContract</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · OUTPUT</span></div>")
        end
    end
    O_409dd2f4d3db9c["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#111827'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#111827'>ClinicalResultDestination</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#111827'>ddta:Resource</span></div>"]
    O_74590f705e9e46["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#111827'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#111827'>ClinicalResultSource</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#111827'>ddta:Resource</span></div>"]
    subgraph O_3145db99f1fbc1["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#8870B5'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#8870B5'>ReceiveClinicalResult</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#8870B5'>ddta:CommunicationFunction</span></div>"]
        direction TB
        subgraph G_5b4fd6470b414c["Contracts"]
            direction LR
            O_1c7ac22d5a0760("<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>ClinicalResultOutputContract</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · INPUT</span></div>")
        end
    end
    G_a93eb34379b165(["OUTPUT"])
    O_ea91c9ed4b5c53 --- G_a93eb34379b165 --> O_409dd2f4d3db9c
    G_f6c7c485023e11(["INPUT"])
    O_74590f705e9e46 --- G_f6c7c485023e11 --> O_ea91c9ed4b5c53
    G_1585031a236614(["usesChannelForInput"])
    O_3145db99f1fbc1 --- G_1585031a236614 --> O_ea91c9ed4b5c53
    G_75c4f7f4bef14a(["usesChannelForOutput"])
    O_50c180a5465927 --- G_75c4f7f4bef14a --> O_ea91c9ed4b5c53
    classDef DDTA_C_7a452e043c60 fill:#F0EBFA,stroke:#8870B5,color:#8870B5,stroke-width:1.5px
    class G_1585031a236614,G_75c4f7f4bef14a DDTA_C_7a452e043c60
    classDef DDTA_C_1ae4e3c918ad fill:#F0EBFA,stroke:#8870B5,color:#8870B5,stroke-width:1.5px,rx:12px,ry:12px
    class G_a93eb34379b165,G_f6c7c485023e11,O_ea91c9ed4b5c53 DDTA_C_1ae4e3c918ad
    classDef DDTA_C_79f0ec56fa96 fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:12px,ry:12px
    class O_1c7ac22d5a0760,O_ba2e29559a7a92,O_cb7b6a91f028c4 DDTA_C_79f0ec56fa96
    classDef DDTA_C_64f33d7120fc fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:8px,ry:8px
    class G_5b4fd6470b414c,G_a00881e5cb5dd7 DDTA_C_64f33d7120fc
    classDef DDTA_C_069d7d57acd8 fill:#FFFFFF,stroke:#111827,color:#111827,stroke-width:1.5px
    class O_409dd2f4d3db9c,O_74590f705e9e46 DDTA_C_069d7d57acd8
    classDef DDTA_C_8f7a37e1c601 fill:#FFFFFF,stroke:#8870B5,color:#8870B5,stroke-width:2px,rx:14px,ry:14px
    class O_3145db99f1fbc1,O_50c180a5465927 DDTA_C_8f7a37e1c601
    linkStyle 0,1 stroke:#8870B5,stroke-width:1.5px
    linkStyle 2,3 stroke:#8870B5,stroke-width:1.5px
    linkStyle 4,5 stroke:#8870B5,stroke-width:2px
    linkStyle 6,7 stroke:#8870B5,stroke-width:2px
```

<!-- /DDTA-STUDY-EXAMPLE -->

Poiché `CommunicationFunction` è una sottoclasse di `Function`, un reasoner può inferire:

```turtle
ex:ClinicalResultCommunication
    a ddta:Function .
ex:ReceiveClinicalResult
    a ddta:Function .
```

L'esempio distingue le capacità funzionali dal canale previsto e dai contratti che specificano gli ingressi e le uscite. Il contratto di uscita del trasmittente è riutilizzato esplicitamente come contratto di ingresso del ricevente: tale riuso non viene dedotto automaticamente dai ruoli del canale.

Non vengono rappresentate operazioni concretamente eseguite, protocolli tecnici o eventi di trasferimento.

Il canale è orientato da `ClinicalResultSource` verso `ClinicalResultDestination`, come richiesto dai vincoli documentali `CHN-01` e `CHN-02`. L'esempio non specifica quali risorse realizzino le funzioni trasmittente e ricevente: tale corrispondenza non viene dedotta dalla sola direzione del canale.

La presenza del canale non dimostra che la comunicazione sia stata effettuata, né che abbia attraversato un Boundary o rispettato particolari requisiti di sicurezza.

Le dichiarazioni dell'esempio sono separate da quelle dell'ontologia CORE e non contribuiscono alla generazione del `core.ttl`.

---

<a id="ddta-core-13"></a>

### 13. Scheda ontologica — `CommunicationChannel`

[Torna all’indice](#ddta-core-index)

#### 13.1 Identificazione e definizione

```yaml ddta-ontology
record: class
module: core
iri: ddta:CommunicationChannel
status: approved
subClassOf: ddta:Resource
label:
  en: Communication Channel
  it: Canale di comunicazione
definition:
  en: >-
    An identifiable directional communication
    resource that connects a source resource
    to a destination resource. A communication
    channel represents a planned communication
    connection without asserting actual
    transmission or requiring a particular
    protocol or technical implementation.
  it: >-
    Una risorsa di comunicazione direzionale
    identificabile che collega una risorsa
    sorgente a una risorsa destinazione.
    Un canale di comunicazione rappresenta
    un collegamento previsto senza affermare
    l'avvenuta trasmissione né richiedere
    uno specifico protocollo o una particolare
    implementazione tecnica.
```

`CommunicationChannel` rappresenta un collegamento direzionale previsto tra due risorse.

La classe è una specializzazione di `Resource`, mediante `rdfs:subClassOf`. Ogni individuo di `CommunicationChannel` appartiene quindi anche alla classe `Resource`.

Il canale identifica la sorgente e la destinazione della comunicazione, senza rappresentare il contenuto concretamente trasmesso o un evento di comunicazione effettivamente avvenuto.

Un canale può collegare risorse appartenenti allo stesso sistema oppure a sistemi differenti, indipendentemente dagli ambienti operativi nei quali tali risorse sono disponibili.

L'identità del canale è distinta dalla capacità di comunicazione rappresentata da `CommunicationFunction`.

La descrizione del canale non richiede di specificare un protocollo, un dispositivo fisico o una particolare tecnologia di trasporto.

Le estremità identificate da `hasSource` e `hasDestination` sono risorse, non responsabilità funzionali. Descrivono la topologia logica o fisica al livello di astrazione adottato: possono essere dispositivi, interfacce fisiche o virtuali, socket o estremità applicative. Un router intermedio non è necessariamente l’estremità di un canale applicativo; può essere l’estremità di un singolo collegamento di rete. Il CORE non identifica automaticamente la realizzazione fisica di un canale logico.

![Responsabilità funzionali ed estremità topologiche](figures/communication-functional-topology.svg)

*Figura — Funzioni di comunicazione e risorse alle estremità del canale. Schema illustrativo; fonte: elaborazione dell’autore sulla base del modello DDTA, con assistenza di ChatGPT per la realizzazione grafica.*

![Canale logico e rete fisica](figures/communication-logical-physical.svg)

*Figura — Distinzione tra un collegamento logico e una possibile infrastruttura fisica. Schema illustrativo; fonte: elaborazione dell’autore sulla base del modello DDTA, con assistenza di ChatGPT per la realizzazione grafica.*

![Caratterizzazione specialistica delle estremità](figures/communication-endpoint-specialization.svg)

*Figura — Esempio concettuale di specializzazione delle risorse; i tipi illustrati non sono dichiarazioni normative CORE. Fonte: elaborazione dell’autore sulla base del modello DDTA, con assistenza di ChatGPT per la realizzazione grafica.*

#### 13.2 Relazioni

```yaml ddta-ontology
record: object-properties
module: core
owner: ddta:CommunicationChannel
properties:
  - iri: ddta:hasSource
    status: approved
    domain: ddta:CommunicationChannel
    range: ddta:Resource
    label:
      en: has source
      it: ha una sorgente
    definition:
      en: >-
        Relates a communication channel to
        the resource from which the communication
        is directed.
      it: >-
        Collega un canale di comunicazione
        alla risorsa dalla quale è diretta
        la comunicazione.

  - iri: ddta:hasDestination
    status: approved
    domain: ddta:CommunicationChannel
    range: ddta:Resource
    label:
      en: has destination
      it: ha una destinazione
    definition:
      en: >-
        Relates a communication channel to
        the resource toward which the
        communication is directed.
      it: >-
        Collega un canale di comunicazione
        alla risorsa verso la quale è diretta
        la comunicazione.
```

**Lettura delle relazioni.**

`hasSource` identifica la risorsa dalla quale è prevista la comunicazione.

`hasDestination` identifica la risorsa alla quale è diretta la comunicazione.

Le due proprietà definiscono la direzione del canale.

Un canale da `ResourceA` a `ResourceB` è distinto da un canale da `ResourceB` a `ResourceA`.

La presenza di entrambi i canali consente di rappresentare una comunicazione bidirezionale senza introdurre una proprietà aggiuntiva.

Sorgente e destinazione possono coincidere. Tale possibilità non viene esclusa mediante vincoli ontologici.

##### Collegamento con CommunicationFunction

Le proprietà `usesChannel`, `usesChannelForInput` e `usesChannelForOutput` sono definite nella scheda `CommunicationFunction`, e hanno dominio `ddta:CommunicationFunction`.

`CommunicationFunction → usesChannel → CommunicationChannel` (associazione senza ruolo)

`CommunicationFunction → usesChannelForInput → CommunicationChannel` (ricezione)

`CommunicationFunction → usesChannelForOutput → CommunicationChannel` (trasmissione)

Uno stesso canale può essere associato a più funzioni e una funzione può prevedere più canali. L'impiego di `usesChannelForInput` e `usesChannelForOutput` implica la relazione generale `usesChannel`, non viceversa.

Il canale non specifica autonomamente i contenuti che devono essere comunicati. I relativi requisiti sono definiti dai contratti di ingresso e di uscita delle funzioni, senza associare automaticamente un contratto a uno specifico canale.

Il ruolo INPUT o OUTPUT deve essere dichiarato dalla funzione. Non si deduce dai contratti e non stabilisce di per sé una corrispondenza fra la funzione e la risorsa `hasSource` o `hasDestination`. Tale verifica può essere specificata in un'estensione architetturale, senza introdurre nuove proprietà nel CORE.

La presenza di una relazione di utilizzo del canale non dimostra che il canale sia stato effettivamente utilizzato durante un'esecuzione.

##### Identificazione progressiva delle estremità

Durante la progettazione iniziale, sorgente e destinazione possono essere risorse logiche generiche (`ddta:Resource`), rese disponibili dagli ambienti pertinenti. La caratterizzazione specialistica successiva mantiene la stessa identità RDF quando descrive la medesima risorsa. Non occorre sostituire collegamenti a System con collegamenti a Resource: il range resta Resource. Una risorsa logica a caratterizzazione incompleta non implica una specifica implementazione fisica.

Quando una funzione prevede più canali e più contratti, le associazioni non identificano automaticamente quale contratto riguardi ciascun canale. Se le responsabilità sono distinguibili, la decomposizione mediante `hasSubFunction` consente di documentare funzioni comunicative separate, per esempio SendClinicalResult e SendDiagnosticLog con i rispettivi contratti e canali. Non si introduce una relazione diretta Contract–Channel.

##### Direzione e precedenza funzionale

La direzione del canale è distinta dall'ordine delle comunicazioni.

`hasSource` e `hasDestination` non stabiliscono quale comunicazione debba avvenire per prima.

Quando una sequenza è funzionalmente obbligatoria, il vincolo può essere rappresentato mediante `mustPrecede` tra le funzioni coinvolte, anche se appartengono a sistemi differenti.

Non vengono introdotte proprietà `initiatedBy`, `firstSender` o altre relazioni temporali specifiche del canale.

##### Relazione con Boundary

Le risorse sorgente e destinazione possono appartenere a Boundary differenti.

L'attraversamento di un Boundary viene valutato confrontando le appartenenze dirette e indirette delle due risorse mediante percorsi `encloses+`, secondo la convenzione locale definita nella scheda `Boundary`.

La stessa comunicazione può attraversare un determinato Boundary senza attraversarne un altro.

L'appartenenza ai Boundary non viene inferita dalla presenza del canale.

L'attraversamento di un confine non implica automaticamente una violazione di sicurezza.

**Estremità a caratterizzazione incompleta**

<!-- DDTA-STUDY-EXAMPLE-CHANNEL-ENDPOINTS view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/study#> .
ex:ClientSystem a ddta:System ; ddta:hasPrimaryFunction ex:SendRequest ; ddta:hasOperationalEnvironment ex:ClientEnvironment .
ex:ServerSystem a ddta:System ; ddta:hasPrimaryFunction ex:ReceiveRequest ; ddta:hasOperationalEnvironment ex:ServerEnvironment .
ex:ClientEnvironment a ddta:Environment ; ddta:makesAvailable ex:ClientEndpoint .
ex:ServerEnvironment a ddta:Environment ; ddta:makesAvailable ex:ServerEndpoint .
ex:ClientEndpoint a ddta:Resource .
ex:ServerEndpoint a ddta:Resource .
ex:SendRequest a ddta:CommunicationFunction ; ddta:usesChannelForOutput ex:RequestChannel .
ex:ReceiveRequest a ddta:CommunicationFunction ; ddta:usesChannelForInput ex:RequestChannel .
ex:RequestChannel a ddta:CommunicationChannel ; ddta:hasSource ex:ClientEndpoint ; ddta:hasDestination ex:ServerEndpoint .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_5cf7164edf0a51["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#45845B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#45845B'>ClientEnvironment</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#45845B'>ddta:Environment</span></div>"]
        direction TB
        subgraph G_67653f1b293ec0["Associated Systems"]
            direction TB
            subgraph O_a0deaf11377e1f["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#2563EB'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#2563EB'>ClientSystem</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#2563EB'>ddta:System</span></div>"]
                direction LR
                subgraph G_28151079c94532["Primary Functions"]
                    direction LR
                    O_7e67a881cc8688("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#8870B5'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#8870B5'>SendRequest</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#8870B5'>ddta:CommunicationFunction</span></div>")
                end
            end
        end
        subgraph G_7597d3c9520604["Available Resources"]
            direction TB
            subgraph G_3524fbec70a0b9[" "]
                direction TB
                O_6986afe654f5b0["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#111827'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#111827'>ClientEndpoint</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#111827'>ddta:Resource</span></div>"]
                G_ae741d5faf4fe4["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IiM0NTg0NUIiIHN0cm9rZS13aWR0aD0iMS43NSIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48cmVjdCB4PSIzIiB5PSIyLjUiIHdpZHRoPSIxOCIgaGVpZ2h0PSI4IiByeD0iMS41Ii8+PHJlY3QgeD0iMyIgeT0iMTMuNSIgd2lkdGg9IjE4IiBoZWlnaHQ9IjgiIHJ4PSIxLjUiLz48Y2lyY2xlIGN4PSI2LjUiIGN5PSI2LjUiIHI9Ii42IiBmaWxsPSIjNDU4NDVCIiBzdHJva2U9Im5vbmUiLz48Y2lyY2xlIGN4PSI2LjUiIGN5PSIxNy41IiByPSIuNiIgZmlsbD0iIzQ1ODQ1QiIgc3Ryb2tlPSJub25lIi8+PHBhdGggZD0iTTEwIDYuNWg3TTEwIDE3LjVoNyIvPjwvc3ZnPg==' width='32' height='32'/>Other Resources"]
                O_6986afe654f5b0 ~~~ G_ae741d5faf4fe4
            end
        end
    end
    O_f31b819dbe282b("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#8870B5'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#8870B5'>RequestChannel</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#8870B5'>ddta:CommunicationChannel</span></div>")
    subgraph O_2c15042346a7cb["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#45845B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#45845B'>ServerEnvironment</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#45845B'>ddta:Environment</span></div>"]
        direction TB
        subgraph G_64b6eefff25347["Associated Systems"]
            direction TB
            subgraph O_424dce1c877ad9["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#2563EB'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#2563EB'>ServerSystem</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#2563EB'>ddta:System</span></div>"]
                direction LR
                subgraph G_4780ac79038608["Primary Functions"]
                    direction LR
                    O_68561df081fe37("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#8870B5'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#8870B5'>ReceiveRequest</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#8870B5'>ddta:CommunicationFunction</span></div>")
                end
            end
        end
        subgraph G_bbe6fb933838ac["Available Resources"]
            direction TB
            subgraph G_4a361bf215ec10[" "]
                direction TB
                O_d0390b93d3e120["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#111827'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#111827'>ServerEndpoint</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#111827'>ddta:Resource</span></div>"]
                G_5650e55ab814b7["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IiM0NTg0NUIiIHN0cm9rZS13aWR0aD0iMS43NSIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48cmVjdCB4PSIzIiB5PSIyLjUiIHdpZHRoPSIxOCIgaGVpZ2h0PSI4IiByeD0iMS41Ii8+PHJlY3QgeD0iMyIgeT0iMTMuNSIgd2lkdGg9IjE4IiBoZWlnaHQ9IjgiIHJ4PSIxLjUiLz48Y2lyY2xlIGN4PSI2LjUiIGN5PSI2LjUiIHI9Ii42IiBmaWxsPSIjNDU4NDVCIiBzdHJva2U9Im5vbmUiLz48Y2lyY2xlIGN4PSI2LjUiIGN5PSIxNy41IiByPSIuNiIgZmlsbD0iIzQ1ODQ1QiIgc3Ryb2tlPSJub25lIi8+PHBhdGggZD0iTTEwIDYuNWg3TTEwIDE3LjVoNyIvPjwvc3ZnPg==' width='32' height='32'/>Other Resources"]
                O_d0390b93d3e120 ~~~ G_5650e55ab814b7
            end
        end
    end
    G_b322d89ee637d2(["OUTPUT"])
    O_f31b819dbe282b --- G_b322d89ee637d2 --> O_d0390b93d3e120
    G_54f6236b016ea7(["INPUT"])
    O_6986afe654f5b0 --- G_54f6236b016ea7 --> O_f31b819dbe282b
    G_9201ef40902daa(["usesChannelForInput"])
    O_68561df081fe37 --- G_9201ef40902daa --> O_f31b819dbe282b
    G_3bcd57fb4fa273(["usesChannelForOutput"])
    O_7e67a881cc8688 --- G_3bcd57fb4fa273 --> O_f31b819dbe282b
    classDef DDTA_C_ec3c1934ce4a fill:#E8F1FF,stroke:#2563EB,color:#2563EB,stroke-width:1.5px
    class O_424dce1c877ad9,O_a0deaf11377e1f DDTA_C_ec3c1934ce4a
    classDef DDTA_C_764b3983e628 fill:#E8F1FF,stroke:#2563EB,color:#2563EB,stroke-width:1.5px,stroke-dasharray:5 4
    class G_28151079c94532,G_4780ac79038608 DDTA_C_764b3983e628
    classDef DDTA_C_47a0c203a3c4 fill:#EAF5EC,stroke:#45845B,color:#45845B,stroke-width:1.5px
    class G_64b6eefff25347,G_67653f1b293ec0,G_7597d3c9520604,G_bbe6fb933838ac,O_2c15042346a7cb,O_5cf7164edf0a51 DDTA_C_47a0c203a3c4
    classDef DDTA_C_f87c22e49ae1 fill:#EAF5EC,stroke:#45845B,color:#45845B,stroke-width:1.5px,stroke-dasharray:5 4
    class G_3524fbec70a0b9,G_4a361bf215ec10 DDTA_C_f87c22e49ae1
    classDef DDTA_C_7a452e043c60 fill:#F0EBFA,stroke:#8870B5,color:#8870B5,stroke-width:1.5px
    class G_3bcd57fb4fa273,G_9201ef40902daa DDTA_C_7a452e043c60
    classDef DDTA_C_1ae4e3c918ad fill:#F0EBFA,stroke:#8870B5,color:#8870B5,stroke-width:1.5px,rx:12px,ry:12px
    class G_54f6236b016ea7,G_b322d89ee637d2,O_f31b819dbe282b DDTA_C_1ae4e3c918ad
    classDef DDTA_C_069d7d57acd8 fill:#FFFFFF,stroke:#111827,color:#111827,stroke-width:1.5px
    class O_6986afe654f5b0,O_d0390b93d3e120 DDTA_C_069d7d57acd8
    classDef DDTA_C_8f7a37e1c601 fill:#FFFFFF,stroke:#8870B5,color:#8870B5,stroke-width:2px,rx:14px,ry:14px
    class O_68561df081fe37,O_7e67a881cc8688 DDTA_C_8f7a37e1c601
    classDef DDTA_C_dd44c4d967c8 fill:transparent,stroke:transparent,stroke-width:0px
    class G_5650e55ab814b7,G_ae741d5faf4fe4 DDTA_C_dd44c4d967c8
    linkStyle 0 stroke:transparent,stroke-width:0px,opacity:0
    linkStyle 1 stroke:transparent,stroke-width:0px,opacity:0
    linkStyle 2,3 stroke:#8870B5,stroke-width:1.5px
    linkStyle 4,5 stroke:#8870B5,stroke-width:1.5px
    linkStyle 6,7 stroke:#8870B5,stroke-width:2px
    linkStyle 8,9 stroke:#8870B5,stroke-width:2px
```

<!-- /DDTA-STUDY-EXAMPLE -->

Le due risorse possono essere specializzate successivamente senza cambiare le relazioni del canale.

**Decomposizione funzionale e associazione dei contratti ai canali**

<!-- DDTA-STUDY-EXAMPLE-CHANNEL-DECOMPOSITION view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/study#> .
ex:SendResults a ddta:Function ; ddta:hasSubFunction ex:SendClinicalResult, ex:SendDiagnosticLog .
ex:SendClinicalResult a ddta:CommunicationFunction ; ddta:hasOutputContract ex:ClinicalContract ; ddta:usesChannelForOutput ex:ClinicalChannel .
ex:SendDiagnosticLog a ddta:CommunicationFunction ; ddta:hasOutputContract ex:LogContract ; ddta:usesChannelForOutput ex:LoggingChannel .
ex:ClinicalContract a ddta:Contract ; ddta:hasContractElement ex:ClinicalResult .
ex:LogContract a ddta:Contract ; ddta:hasContractElement ex:DiagnosticLog .
ex:ClinicalResult a ddta:ContractElement .
ex:DiagnosticLog a ddta:ContractElement .
ex:ClinicalChannel a ddta:CommunicationChannel ; ddta:hasSource ex:DiagnosticSystemEndpoint ; ddta:hasDestination ex:ClinicalServerEndpoint .
ex:LoggingChannel a ddta:CommunicationChannel ; ddta:hasSource ex:DiagnosticSystemEndpoint ; ddta:hasDestination ex:LoggingServerEndpoint .
ex:DiagnosticSystemEndpoint a ddta:Resource .
ex:ClinicalServerEndpoint a ddta:Resource .
ex:LoggingServerEndpoint a ddta:Resource .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    O_23f04de01bc685("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#8870B5'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#8870B5'>ClinicalChannel</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#8870B5'>ddta:CommunicationChannel</span></div>")
    O_44408bee937841["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#111827'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#111827'>ClinicalServerEndpoint</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#111827'>ddta:Resource</span></div>"]
    O_3c3942deaac95b["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#111827'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#111827'>DiagnosticSystemEndpoint</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#111827'>ddta:Resource</span></div>"]
    O_68d47684a4b42b("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#8870B5'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#8870B5'>LoggingChannel</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#8870B5'>ddta:CommunicationChannel</span></div>")
    O_c130b8048258a8["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#111827'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#111827'>LoggingServerEndpoint</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#111827'>ddta:Resource</span></div>"]
    subgraph O_9593589a1f2ef5["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>SendResults</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span></div>"]
        direction TB
        subgraph G_fa236495cb0111["Subfunctions"]
            direction TB
            subgraph O_c7aa3472fab9b3["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#8870B5'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#8870B5'>SendClinicalResult</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#8870B5'>ddta:CommunicationFunction</span></div>"]
                direction TB
                subgraph G_0883a6af7b6380["Contracts"]
                    direction LR
                    subgraph O_15e7eaf46fcbfc["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>ClinicalContract</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · OUTPUT</span></div>"]
                        direction TB
                        O_556f44eff90fdc("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>ClinicalResult</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
                    end
                end
            end
            subgraph O_27a7ce633ff4bd["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#8870B5'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#8870B5'>SendDiagnosticLog</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#8870B5'>ddta:CommunicationFunction</span></div>"]
                direction TB
                subgraph G_ee08df4351a7f9["Contracts"]
                    direction LR
                    subgraph O_e12cf85c0c5b03["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>LogContract</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · OUTPUT</span></div>"]
                        direction TB
                        O_742a450df4e15b("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>DiagnosticLog</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
                    end
                end
            end
        end
    end
    G_4f00b4a3ce59bc(["OUTPUT"])
    O_23f04de01bc685 --- G_4f00b4a3ce59bc --> O_44408bee937841
    G_7f544d74122335(["OUTPUT"])
    O_68d47684a4b42b --- G_7f544d74122335 --> O_c130b8048258a8
    G_7d8c79b4b14b2f(["INPUT"])
    O_3c3942deaac95b --- G_7d8c79b4b14b2f --> O_23f04de01bc685
    G_457a8bb28ba69a(["INPUT"])
    O_3c3942deaac95b --- G_457a8bb28ba69a --> O_68d47684a4b42b
    G_7e096971de471c(["usesChannelForOutput"])
    O_c7aa3472fab9b3 --- G_7e096971de471c --> O_23f04de01bc685
    G_1b0cb842b4d58d(["usesChannelForOutput"])
    O_27a7ce633ff4bd --- G_1b0cb842b4d58d --> O_68d47684a4b42b
    classDef DDTA_C_7a452e043c60 fill:#F0EBFA,stroke:#8870B5,color:#8870B5,stroke-width:1.5px
    class G_1b0cb842b4d58d,G_7e096971de471c DDTA_C_7a452e043c60
    classDef DDTA_C_1ae4e3c918ad fill:#F0EBFA,stroke:#8870B5,color:#8870B5,stroke-width:1.5px,rx:12px,ry:12px
    class G_457a8bb28ba69a,G_4f00b4a3ce59bc,G_7d8c79b4b14b2f,G_7f544d74122335,O_23f04de01bc685,O_68d47684a4b42b DDTA_C_1ae4e3c918ad
    classDef DDTA_C_79f0ec56fa96 fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:12px,ry:12px
    class O_15e7eaf46fcbfc,O_e12cf85c0c5b03 DDTA_C_79f0ec56fa96
    classDef DDTA_C_64f33d7120fc fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:8px,ry:8px
    class G_0883a6af7b6380,G_ee08df4351a7f9 DDTA_C_64f33d7120fc
    classDef DDTA_C_e3649365f865 fill:#FFFCF0,stroke:#9CA3AF,color:#9CA3AF,stroke-width:1.2px,rx:7px,ry:7px
    class O_556f44eff90fdc,O_742a450df4e15b DDTA_C_e3649365f865
    classDef DDTA_C_069d7d57acd8 fill:#FFFFFF,stroke:#111827,color:#111827,stroke-width:1.5px
    class O_3c3942deaac95b,O_44408bee937841,O_c130b8048258a8 DDTA_C_069d7d57acd8
    classDef DDTA_C_1a97e3c85c24 fill:#FFFFFF,stroke:#374151,color:#374151,stroke-width:1.5px
    class G_fa236495cb0111 DDTA_C_1a97e3c85c24
    classDef DDTA_C_bfb810e84373 fill:#FFFFFF,stroke:#374151,color:#374151,stroke-width:1.5px,rx:14px,ry:14px
    class O_9593589a1f2ef5 DDTA_C_bfb810e84373
    classDef DDTA_C_8f7a37e1c601 fill:#FFFFFF,stroke:#8870B5,color:#8870B5,stroke-width:2px,rx:14px,ry:14px
    class O_27a7ce633ff4bd,O_c7aa3472fab9b3 DDTA_C_8f7a37e1c601
    linkStyle 0,1 stroke:#8870B5,stroke-width:1.5px
    linkStyle 2,3 stroke:#8870B5,stroke-width:1.5px
    linkStyle 4,5 stroke:#8870B5,stroke-width:1.5px
    linkStyle 6,7 stroke:#8870B5,stroke-width:1.5px
    linkStyle 8,9 stroke:#8870B5,stroke-width:2px
    linkStyle 10,11 stroke:#8870B5,stroke-width:2px
```

<!-- /DDTA-STUDY-EXAMPLE -->

Ogni funzione comunicativa ha un proprio contratto e un proprio canale; nessuna nuova relazione Contract–Channel.

#### 13.3 Interrogazioni SPARQL

Le interrogazioni SPARQL recuperano le estremità del canale, le funzioni che lo utilizzano e le appartenenze ai Boundary delle risorse collegate.

Le query utilizzano `ex:ExampleChannel` come individuo di esempio.

##### Q-CHN-01 — Sorgente e destinazione del canale

**Scopo:** recuperare le due estremità del canale e la relativa direzione.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT ?source ?destination
WHERE {
    ex:ExampleChannel
        ddta:hasSource ?source ;
        ddta:hasDestination ?destination .
}
```

##### Q-CHN-02 — Funzioni associate al canale

**Scopo:** recuperare le funzioni che dichiarano di utilizzare il canale, incluse quelle che ne specificano il ruolo INPUT o OUTPUT.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?function
WHERE {
    ?function
        (ddta:usesChannel|ddta:usesChannelForInput|ddta:usesChannelForOutput) ex:ExampleChannel .
}
```

##### Q-CHN-03 — Canali tra due risorse

**Scopo:** recuperare i canali direzionali dichiarati tra due risorse specifiche.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?channel
WHERE {
    ?channel
        ddta:hasSource ex:ResourceA ;
        ddta:hasDestination ex:ResourceB .
}
```

La query considera soltanto la direzione da `ResourceA` a `ResourceB`.

I canali nella direzione opposta non vengono restituiti.

##### Q-CHN-04 — Appartenenza delle estremità ai Boundary

**Scopo:** confrontare, per ogni Boundary associato a un sistema, l'appartenenza diretta o indiretta delle risorse sorgente e destinazione del canale.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT
    ?boundary
    ?source
    ?destination
    ?sourceInside
    ?destinationInside
WHERE {
    ex:ExampleChannel
        ddta:hasSource ?source ;
        ddta:hasDestination ?destination .

    ex:ExampleSystem
        ddta:hasBoundary ?boundary .

    BIND(
        EXISTS {
            ?boundary ddta:encloses+ ?source .
        }
        AS ?sourceInside
    )

    BIND(
        EXISTS {
            ?boundary ddta:encloses+ ?destination .
        }
        AS ?destinationInside
    )
}
```

La query confronta le appartenenze ricostruibili dai collegamenti `encloses` esplicitamente disponibili nel grafo RDF, anche attraverso Boundary annidati.

Un valore `true` indica che la risorsa è raggiungibile dal Boundary mediante uno o più collegamenti `encloses`.

Un valore `false` indica che non è presente un percorso `encloses+` corrispondente nel grafo interrogato.

Applicando la convenzione locale di analisi definita nella scheda `Boundary`, un valore `false` viene interpretato come appartenenza esterna rispetto al grafo assunto completo per la verifica.

Quando i due valori sono differenti, il canale rappresenta un possibile attraversamento del Boundary considerato.

##### Q-CHN-05 — Ruoli direzionali dichiarati per il canale

**Scopo:** distinguere le funzioni che dichiarano la ricezione e la trasmissione attraverso lo stesso canale, senza inferire il ruolo dalle estremità.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?function ?role
WHERE {
    VALUES (?property ?role) {
        (ddta:usesChannelForInput "INPUT")
        (ddta:usesChannelForOutput "OUTPUT")
    }
    ?function ?property ex:ExampleChannel .
}
```

##### Interpretazione dei risultati

`Q-CHN-01` recupera le estremità e la direzione del canale.

`Q-CHN-02` identifica le funzioni che prevedono il canale nella propria descrizione architetturale, anche quando usano una delle sottoproprietà direzionali.

`Q-CHN-03` recupera i collegamenti dichiarati in una direzione specifica.

`Q-CHN-04` permette di confrontare le appartenenze delle due estremità ai Boundary del sistema. `Q-CHN-05` restituisce soltanto i ruoli INPUT e OUTPUT dichiarati esplicitamente e non assegna automaticamente i ruoli alle funzioni in base alla topologia.

Le query restituiscono informazioni presenti nel grafo RDF, comprese eventuali inferenze disponibili durante l'interrogazione.

L'assenza di una relazione non dimostra, secondo la semantica OWL, che essa sia falsa.

La convenzione locale utilizzata per l'analisi dei Boundary è distinta dalla semantica aperta di OWL.

Le interrogazioni descrivono comunicazioni previste, senza dimostrare che siano state eseguite o che rispettino particolari requisiti di sicurezza.

#### 13.4 Vincoli di completezza e coerenza documentale

##### Cardinalità

| Relazione | Cardinalità | Stato |
|---|---|---|
| `hasSource` | `1..1` | Obbligatorio |
| `hasDestination` | `1..1` | Obbligatorio |
| Funzioni associate mediante `usesChannel` | `0..*` | Nessun vincolo di presenza |
| Funzioni che usano il canale mediante `usesChannelForInput` | `0..*` | Nessun vincolo di presenza |
| Funzioni che usano il canale mediante `usesChannelForOutput` | `0..*` | Nessun vincolo di presenza |
| Boundary che racchiudono la sorgente | `0..*` | Nessun vincolo di presenza |
| Boundary che racchiudono la destinazione | `0..*` | Nessun vincolo di presenza |

Ogni individuo di `CommunicationChannel` deve dichiarare esattamente una sorgente e una destinazione, anche quando compare soltanto come oggetto di `usesChannelForInput` o `usesChannelForOutput`.

Non è richiesto che le due risorse siano differenti. Le cardinalità `1..1` sono vincoli documentali SHACL, non assiomi OWL di cardinalità e non vengono soddisfatte automaticamente dall'inferenza RDFS.

Un canale può essere identificato senza specificare immediatamente una funzione che lo utilizza.

Non sono imposti vincoli di presenza sui Boundary associati alle estremità.

##### Controlli SHACL

| ID | Controllo |
|---|---|
| `CHN-01` | Ogni CommunicationChannel deve avere esattamente una sorgente |
| `CHN-02` | Ogni CommunicationChannel deve avere esattamente una destinazione |

I controlli verificano la completezza documentale dei collegamenti direzionali.

Le proprietà `hasSource` e `hasDestination` utilizzano `rdfs:range ddta:Resource`.

Non vengono introdotti ulteriori controlli SHACL che ripetano sistematicamente il range OWL.

##### Dichiarazione normativa SHACL

```turtle ddta-shacl
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .

ddta:CommunicationChannelSourceMinimumShape a sh:PropertyShape ;
    sh:targetClass ddta:CommunicationChannel ;
    sh:path ddta:hasSource ;
    sh:minCount 1 ;
    sh:severity sh:Violation ;
    sh:message "CHN-01: Il canale deve dichiarare almeno una sorgente."@it ;
    sh:message "CHN-01: A communication channel must declare at least one source."@en .

ddta:CommunicationChannelSourceMaximumShape a sh:PropertyShape ;
    sh:targetClass ddta:CommunicationChannel ;
    sh:path ddta:hasSource ;
    sh:maxCount 1 ;
    sh:severity sh:Violation ;
    sh:message "CHN-01: Il canale deve dichiarare al massimo una sorgente."@it ;
    sh:message "CHN-01: A communication channel must declare at most one source."@en .

ddta:CommunicationChannelDestinationMinimumShape a sh:PropertyShape ;
    sh:targetClass ddta:CommunicationChannel ;
    sh:path ddta:hasDestination ;
    sh:minCount 1 ;
    sh:severity sh:Violation ;
    sh:message "CHN-02: Il canale deve dichiarare almeno una destinazione."@it ;
    sh:message "CHN-02: A communication channel must declare at least one destination."@en .

ddta:CommunicationChannelDestinationMaximumShape a sh:PropertyShape ;
    sh:targetClass ddta:CommunicationChannel ;
    sh:path ddta:hasDestination ;
    sh:maxCount 1 ;
    sh:severity sh:Violation ;
    sh:message "CHN-02: Il canale deve dichiarare al massimo una destinazione."@it ;
    sh:message "CHN-02: A communication channel must declare at most one destination."@en .
```

`CHN-01` verifica che il canale dichiari una sola risorsa sorgente.

`CHN-02` verifica che il canale dichiari una sola risorsa destinazione.

I controlli riguardano le relazioni presenti nel grafo documentale e non implicano che la comunicazione sia effettivamente avvenuta.

Lo Shape appartiene al grafo SHACL separato e non viene incluso nel `core.ttl` dell'ontologia OWL.

#### 13.5 Esempio illustrativo (escluso dal TTL generato)

L'esempio rappresenta due funzioni di comunicazione che utilizzano due canali direzionali opposti tra `EndpointA` e `EndpointB`. Gli Store sono risorse distinte e non sono le estremità del canale.

Le risorse alle estremità appartengono a Boundary differenti; ciascun confine contiene anche uno Store.

**Rappresentazione Turtle:**

<!-- DDTA-STUDY-EXAMPLE-SHEET-13 view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/test#> .

ex:ExampleSystem
    a ddta:System ;
    ddta:hasBoundary
        ex:BoundaryA,
        ex:BoundaryB .

ex:BoundaryA
    a ddta:Boundary ;
    ddta:encloses ex:StoreA, ex:EndpointA .

ex:BoundaryB
    a ddta:Boundary ;
    ddta:encloses ex:StoreB, ex:EndpointB .

ex:StoreA
    a ddta:Store .

ex:StoreB
    a ddta:Store .

ex:ChannelAB
    a ddta:CommunicationChannel ;
    ddta:hasSource ex:EndpointA ;
    ddta:hasDestination ex:EndpointB .

ex:ChannelBA
    a ddta:CommunicationChannel ;
    ddta:hasSource ex:EndpointB ;
    ddta:hasDestination ex:EndpointA .

ex:CommunicationAB
    a ddta:CommunicationFunction ;
    ddta:usesChannelForOutput ex:ChannelAB .

ex:CommunicationBA
    a ddta:CommunicationFunction ;
    ddta:usesChannelForOutput ex:ChannelBA .
ex:EndpointA a ddta:Resource .
ex:EndpointB a ddta:Resource .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_f9139dac044984["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNCODVDNUMiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xNCAyLjggMjMgNnY3LjdjMCA1LjUtNC4xIDkuNS05IDExLjUtNC45LTItOS02LTktMTEuNVY2bDktMy4yWiIvPjxwYXRoIGQ9Ik0xMCAxNGg4TTE0IDEwdjgiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#B85C5C'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#B85C5C'>BoundaryA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#B85C5C'>ddta:Boundary</span></div>"]
        direction TB
        O_e65e3d77ef2d6e["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#2563EB'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#2563EB'>ExampleSystem</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#2563EB'>ddta:System</span></div>"]
        O_1b281604913311["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#111827'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#111827'>EndpointA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#111827'>ddta:Resource</span></div>"]
        O_9d1c818e7e87c9("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>StoreA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>")
    end
    subgraph O_feb126670acb2f["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNCODVDNUMiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xNCAyLjggMjMgNnY3LjdjMCA1LjUtNC4xIDkuNS05IDExLjUtNC45LTItOS02LTktMTEuNVY2bDktMy4yWiIvPjxwYXRoIGQ9Ik0xMCAxNGg4TTE0IDEwdjgiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#B85C5C'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#B85C5C'>BoundaryB</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#B85C5C'>ddta:Boundary</span></div>"]
        direction TB
        O_9acdf446b9f170["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#2563EB'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#2563EB'>ExampleSystem</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#2563EB'>ddta:System</span></div>"]
        O_72cec31e8cb803["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#111827'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#111827'>EndpointB</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#111827'>ddta:Resource</span></div>"]
        O_9262042f081618("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>StoreB</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>")
    end
    O_b786adfceeaf84("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#8870B5'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#8870B5'>ChannelAB</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#8870B5'>ddta:CommunicationChannel</span></div>")
    O_16f168fbe684ff("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#8870B5'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#8870B5'>ChannelBA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#8870B5'>ddta:CommunicationChannel</span></div>")
    O_ab6a35807d8a3c("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#8870B5'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#8870B5'>CommunicationAB</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#8870B5'>ddta:CommunicationFunction</span></div>")
    O_de4dfd64cf5166("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#8870B5'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#8870B5'>CommunicationBA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#8870B5'>ddta:CommunicationFunction</span></div>")
    G_721ea1f929d2ad(["OUTPUT"])
    O_b786adfceeaf84 --- G_721ea1f929d2ad --> O_72cec31e8cb803
    G_8d7a504d614e16(["OUTPUT"])
    O_16f168fbe684ff --- G_8d7a504d614e16 --> O_1b281604913311
    G_610ed712eaedee(["INPUT"])
    O_1b281604913311 --- G_610ed712eaedee --> O_b786adfceeaf84
    G_d7222961ea3d76(["INPUT"])
    O_72cec31e8cb803 --- G_d7222961ea3d76 --> O_16f168fbe684ff
    G_8832e1adb9b857(["usesChannelForOutput"])
    O_ab6a35807d8a3c --- G_8832e1adb9b857 --> O_b786adfceeaf84
    G_c291cfb9c4e5a2(["usesChannelForOutput"])
    O_de4dfd64cf5166 --- G_c291cfb9c4e5a2 --> O_16f168fbe684ff
    classDef DDTA_C_ec3c1934ce4a fill:#E8F1FF,stroke:#2563EB,color:#2563EB,stroke-width:1.5px
    class O_9acdf446b9f170,O_e65e3d77ef2d6e DDTA_C_ec3c1934ce4a
    classDef DDTA_C_7a452e043c60 fill:#F0EBFA,stroke:#8870B5,color:#8870B5,stroke-width:1.5px
    class G_8832e1adb9b857,G_c291cfb9c4e5a2 DDTA_C_7a452e043c60
    classDef DDTA_C_1ae4e3c918ad fill:#F0EBFA,stroke:#8870B5,color:#8870B5,stroke-width:1.5px,rx:12px,ry:12px
    class G_610ed712eaedee,G_721ea1f929d2ad,G_8d7a504d614e16,G_d7222961ea3d76,O_16f168fbe684ff,O_b786adfceeaf84 DDTA_C_1ae4e3c918ad
    classDef DDTA_C_2c6e0269ee60 fill:#F1F5F9,stroke:#64748B,color:#64748B,stroke-width:1.5px
    class O_9262042f081618,O_9d1c818e7e87c9 DDTA_C_2c6e0269ee60
    classDef DDTA_C_069d7d57acd8 fill:#FFFFFF,stroke:#111827,color:#111827,stroke-width:1.5px
    class O_1b281604913311,O_72cec31e8cb803 DDTA_C_069d7d57acd8
    classDef DDTA_C_8f7a37e1c601 fill:#FFFFFF,stroke:#8870B5,color:#8870B5,stroke-width:2px,rx:14px,ry:14px
    class O_ab6a35807d8a3c,O_de4dfd64cf5166 DDTA_C_8f7a37e1c601
    classDef DDTA_C_14ee534bd087 fill:#FFFFFF,stroke:#B85C5C,color:#B85C5C,stroke-width:2px,stroke-dasharray:5 4,rx:12px,ry:12px
    class O_f9139dac044984,O_feb126670acb2f DDTA_C_14ee534bd087
    linkStyle 0,1 stroke:#8870B5,stroke-width:1.5px
    linkStyle 2,3 stroke:#8870B5,stroke-width:1.5px
    linkStyle 4,5 stroke:#8870B5,stroke-width:1.5px
    linkStyle 6,7 stroke:#8870B5,stroke-width:1.5px
    linkStyle 8,9 stroke:#8870B5,stroke-width:2px
    linkStyle 10,11 stroke:#8870B5,stroke-width:2px
```

<!-- /DDTA-STUDY-EXAMPLE -->

Poiché `CommunicationChannel` è sottoclasse di `Resource`, un reasoner può inferire:

```turtle
ex:ChannelAB a ddta:Resource .
ex:ChannelBA a ddta:Resource .
```

Analogamente, `StoreA` e `StoreB` appartengono alla classe `Resource` mediante la specializzazione `Store`.

I due canali identificano direzioni differenti e soddisfano i controlli `CHN-01` e `CHN-02`.

Applicando la convenzione locale di appartenenza ai Boundary, entrambi i canali rappresentano comunicazioni che attraversano `BoundaryA` e `BoundaryB`, con direzioni opposte.

Le funzioni `CommunicationAB` e `CommunicationBA` dichiarano ciascuna un utilizzo in OUTPUT del proprio canale orientato. Non sono dichiarate funzioni riceventi in questo esempio. La proprietà `usesChannelForOutput` non altera `hasSource` o `hasDestination` e non attribuisce automaticamente alla funzione l'appartenenza alla risorsa sorgente.

Non è dichiarata alcuna precedenza funzionale tra `CommunicationAB` e `CommunicationBA`. La presenza di due canali opposti non impone un ordine di comunicazione.

Le funzioni non specificano in questo esempio i propri contratti di ingresso e di uscita. Tali contratti possono essere associati mediante le proprietà definite nella scheda `Function`.

L'esempio non descrive comunicazioni effettivamente eseguite, protocolli o meccanismi di protezione.

Le dichiarazioni dell'esempio sono separate da quelle dell'ontologia CORE e non contribuiscono alla generazione del `core.ttl`.

---

<a id="ddta-core-14"></a>

### 14. Scheda ontologica — `Process`

[Torna all’indice](#ddta-core-index)

#### 14.1 Identificazione e definizione

```yaml ddta-ontology
record: class
module: core
iri: ddta:Process
status: approved
label:
  en: Process
  it: Processo
definition:
  en: >-
    An identifiable specification of the operational
    organization through which one or more functions
    can be realized. A process may define activities,
    execution order, alternatives and conditions.
    It is distinct from the functions it realizes
    and from individual executions of the process.
  it: >-
    Una specifica identificabile dell'organizzazione
    operativa attraverso la quale possono essere
    realizzate una o più funzioni. Un processo può
    definire attività e collegamenti operativi;
    ontologie specializzate possono precisare
    alternative e condizioni. È distinto dalle
    funzioni che realizza e dalle singole
    esecuzioni del processo.
```

Un `Process` rappresenta l'organizzazione operativa attraverso cui vengono realizzate le capacità definite dalle `Function`.

La funzione definisce il comportamento o risultato atteso, mentre il processo specifica le modalità operative previste per ottenerlo.

Un processo può comprendere attività e collegamenti di flusso. La semantica di diramazioni, condizioni, parallelismo e percorsi di gestione degli errori può essere specificata attraverso un’ontologia specializzata dei processi, senza cambiare l’identità del processo.

La descrizione di un `Process` non rappresenta una singola esecuzione effettivamente avvenuta. Il processo mantiene la propria identità attraverso le eventuali esecuzioni.

La stessa `Function` può essere realizzata da processi differenti. Tali processi possono adottare algoritmi, strutture operative e tecnologie diverse, mantenendo il medesimo obiettivo funzionale.

Processi che realizzano la stessa funzione possono presentare caratteristiche differenti di prestazione, robustezza e sicurezza.

#### 14.2 Relazioni

```yaml ddta-ontology
record: object-properties
module: core
owner: ddta:Process
properties:
  - iri: ddta:realizesFunction
    status: approved
    domain: ddta:Process
    range: ddta:Function
    label:
      en: realizes function
      it: realizza una funzione
    definition:
      en: >-
        Relates a process to a function that
        the process is intended to realize.
        The relation does not establish
        conformance with the function's contracts.
      it: >-
        Collega un processo a una funzione
        che il processo è destinato a realizzare.
        La relazione non dimostra la conformità
        ai contratti della funzione.

  - iri: ddta:hasStep
    status: approved
    domain: ddta:Process
    range: ddta:ProcessStep
    label:
      en: has step
      it: ha un passo
    definition:
      en: >-
        Relates a process to an activity
        belonging directly to its operational
        structure.
      it: >-
        Collega un processo a un'attività
        appartenente direttamente alla sua
        struttura operativa.
```

**Lettura delle relazioni.**

`realizesFunction` collega un `Process` alla `Function` che è destinato a realizzare.

La stessa funzione può essere associata a processi differenti e un processo può essere destinato a realizzare più funzioni.

La dichiarazione `realizesFunction` non dimostra che il processo rispetti i contratti della funzione.

Per costituire una realizzazione conforme, il processo deve rispettare i requisiti definiti dai contratti di ingresso e di uscita applicabili.

Processi differenti possono utilizzare ingressi facoltativi o produrre uscite facoltative in modi diversi, purché tali differenze siano ammesse dai contratti.

Il rispetto dei contratti funzionali non implica equivalenza delle caratteristiche non funzionali dei processi.

##### Composizione operativa

`hasStep` collega un processo alle attività che costituiscono direttamente la sua struttura operativa.

Gli Step rappresentano attività collocate nel processo e non coincidono necessariamente con le sottofunzioni della funzione realizzata.

La decomposizione funzionale e quella operativa sono indipendenti.

Una funzione composta da più sottofunzioni non richiede necessariamente un processo con un numero corrispondente di Step.

Analogamente, un processo può comprendere più Step per realizzare una singola funzione non ulteriormente decomposta.

L'esistenza di `hasStep` non definisce l'ordine operativo delle attività. Le relazioni di flusso tra gli Step sono descritte nella scheda `ProcessStep`.

Un processo può essere identificato senza specificare immediatamente tutti i propri Step.

La classe Process rimane nel CORE per consentire anche a DATA di riferirsi alla struttura operativa senza importare necessariamente PROCESS. Il CORE non introduce `hasSubProcess` o ProcessType: la composizione e l'invocazione operativa sono responsabilità del modulo PROCESS. Le caratterizzazioni delle funzioni realizzate possono essere interrogate tramite `realizesFunction` e `hasFunctionType`. Non si deduce da esse la conformità della realizzazione.

##### Relazione con le precedenze funzionali

La proprietà `mustPrecede`, definita nella scheda `Function`, rappresenta un vincolo di precedenza tra funzioni.

Le sequenze operative del processo sono distinte da tali vincoli.

Un processo può adottare un ordine operativo più specifico, purché rispetti le precedenze funzionali applicabili.

La corrispondenza tra precedenze funzionali e percorsi operativi non viene inferita automaticamente dalla presenza di `realizesFunction`.

##### Distinzione tra processo e implementazione

Un `Process` descrive l'organizzazione operativa prevista, indipendentemente dai singoli elementi software o tecnici che possono implementarla.

La medesima organizzazione operativa può essere realizzata mediante implementazioni differenti.

Il riferimento all'implementazione può riguardare il processo nel suo insieme oppure singoli Step, quando sono disponibili informazioni sufficienti per identificare tali collegamenti.

La descrizione del processo non richiede di rappresentare il grafo delle chiamate tra file o moduli software.

#### 14.3 Interrogazioni SPARQL

Le interrogazioni SPARQL recuperano le funzioni realizzate da un processo, gli Step che lo compongono e gli eventuali processi alternativi associati alla stessa funzione.

Le query utilizzano `ex:ExampleProcess` come individuo di esempio.

##### Q-PRC-01 — Funzioni realizzate dal processo

**Scopo:** recuperare le funzioni che il processo dichiara di realizzare.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?function
WHERE {
    ex:ExampleProcess
        ddta:realizesFunction ?function .
}
```

##### Q-PRC-02 — Step del processo

**Scopo:** recuperare gli Step direttamente appartenenti al processo.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?step
WHERE {
    ex:ExampleProcess
        ddta:hasStep ?step .
}
```

La query restituisce le attività appartenenti al processo, senza determinarne l'ordine operativo.

##### Q-PRC-03 — Processi che realizzano la stessa funzione

**Scopo:** recuperare gli altri processi che dichiarano di realizzare almeno una delle funzioni associate al processo interrogato.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?function ?otherProcess
WHERE {
    ex:ExampleProcess
        ddta:realizesFunction ?function .

    ?otherProcess
        ddta:realizesFunction ?function .

    FILTER(?otherProcess != ex:ExampleProcess)
}
```

La query permette di individuare processi alternativi o concorrenti associati alla stessa funzione.

La presenza di più processi non implica che siano equivalenti, conformi o utilizzati contemporaneamente.

##### Q-PRC-04 — Processo di appartenenza di uno Step

**Scopo:** recuperare i processi che dichiarano uno specifico Step come parte della propria struttura operativa.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?process
WHERE {
    ?process
        ddta:hasStep ex:ExampleStep .
}
```

La query utilizza la navigazione inversa di `hasStep`, senza introdurre una Object Property aggiuntiva.

##### Interpretazione dei risultati

`Q-PRC-01` identifica le funzioni che un processo è destinato a realizzare.

`Q-PRC-02` recupera le attività direttamente associate al processo.

`Q-PRC-03` individua processi che condividono almeno una funzione realizzata, senza affermare che adottino la stessa organizzazione operativa.

`Q-PRC-04` recupera i processi ai quali uno Step risulta associato.

Le interrogazioni restituiscono le relazioni disponibili nel grafo RDF interrogato, comprese eventuali inferenze rese disponibili dal sistema di interrogazione.

La presenza di `realizesFunction` non costituisce una verifica della conformità del processo ai contratti funzionali.

La presenza degli Step non dimostra che tutte le attività siano state eseguite o che tutti i percorsi operativi rispettino i vincoli applicabili.

#### 14.4 Vincoli di completezza e coerenza documentale

##### Cardinalità

| Relazione | Cardinalità | Stato |
|---|---|---|
| Funzioni realizzate mediante `realizesFunction` | `0..*` | Nessun vincolo di presenza |
| Step direttamente associati mediante `hasStep` | `0..*` | Facoltativo |
| Processi che realizzano una stessa funzione | `0..*` | Nessun vincolo di unicità |

Non sono imposte cardinalità minime universali.

Un processo può essere identificato prima di completare la descrizione delle funzioni realizzate o dei propri Step.

La stessa funzione può essere associata a più processi.

Un processo può essere descritto senza decomporlo in Step.

##### Controlli SHACL

Non sono definiti controlli SHACL specifici aggiuntivi per la classe `Process`.

Le proprietà sono definite mediante:

- `realizesFunction`: `rdfs:domain ddta:Process` e `rdfs:range ddta:Function`;
- `hasStep`: `rdfs:domain ddta:Process` e `rdfs:range ddta:ProcessStep`.

Gli assiomi RDFS/OWL definiscono la semantica delle proprietà e consentono le relative inferenze di classificazione.

Non vengono introdotti controlli SHACL che ripetano sistematicamente i rispettivi domini e range.

La conformità del processo ai contratti funzionali e il rispetto delle precedenze richiedono verifiche che considerino il comportamento e il flusso operativo, non soltanto le relazioni `realizesFunction` e `hasStep`.

Non viene generato uno `sh:NodeShape` specifico per `Process`.

#### 14.5 Esempio illustrativo (escluso dal TTL generato)

L'esempio rappresenta una funzione di riconoscimento delle cifre realizzabile mediante due processi differenti.

La funzione `DigitRecognition` specifica la capacità di riconoscere una cifra a partire da un'immagine e produrre un risultato conforme ai contratti applicabili.

Il processo `CNNRecognitionProcess` utilizza un'organizzazione operativa basata su una rete neurale convoluzionale.

Il processo `SVMRecognitionProcess` utilizza un'organizzazione operativa basata su una Support Vector Machine.

Entrambi dichiarano di realizzare la stessa funzione.

**Rappresentazione Turtle:**

<!-- DDTA-STUDY-EXAMPLE-SHEET-14 view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/test#> .

ex:DigitRecognition
    a ddta:Function ;
    ddta:hasInputContract
        ex:DigitImageInputContract ;
    ddta:hasOutputContract
        ex:DigitLabelOutputContract .

ex:DigitImageInputContract
    a ddta:Contract .

ex:DigitLabelOutputContract
    a ddta:Contract .

ex:CNNRecognitionProcess
    a ddta:Process ;
    ddta:realizesFunction ex:DigitRecognition .

ex:SVMRecognitionProcess
    a ddta:Process ;
    ddta:realizesFunction ex:DigitRecognition .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    O_bb8786a8cc7ef9("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>CNNRecognitionProcess</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:Process</span></div>")
    subgraph O_bfce6705e4c571["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>DigitRecognition</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span></div>"]
        direction TB
        subgraph G_f8d6956815a102["Contracts"]
            direction LR
            O_f0aac62332e8b3("<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>DigitImageInputContract</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · INPUT</span></div>")
            O_858f1a2936f6dc("<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>DigitLabelOutputContract</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · OUTPUT</span></div>")
        end
    end
    O_ae367fdbd14e30("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>SVMRecognitionProcess</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:Process</span></div>")
    G_e683c18e04c66b@{ img: "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIzMiIgaGVpZ2h0PSI0OCIgdmlld0JveD0iMCAwIDMyIDQ4IiBmaWxsPSJub25lIj48cGF0aCBkPSJNMTYgNDJWMTBNNiAyMCAxNiAxMGwxMCAxMCIgc3Ryb2tlPSIjN0I4Nzk0IiBzdHJva2Utd2lkdGg9IjMiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCIvPjwvc3ZnPg==", h: 27, constraint: "on" }
    G_308e1f6a2ed199(["realizesFunction"])
    O_bfce6705e4c571 --- G_308e1f6a2ed199 --- G_e683c18e04c66b --- O_bb8786a8cc7ef9
    G_7dee2f180d2e2f@{ img: "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIzMiIgaGVpZ2h0PSI0OCIgdmlld0JveD0iMCAwIDMyIDQ4IiBmaWxsPSJub25lIj48cGF0aCBkPSJNMTYgNDJWMTBNNiAyMCAxNiAxMGwxMCAxMCIgc3Ryb2tlPSIjN0I4Nzk0IiBzdHJva2Utd2lkdGg9IjMiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCIvPjwvc3ZnPg==", h: 27, constraint: "on" }
    G_cb7ec68faf9f45(["realizesFunction"])
    O_bfce6705e4c571 --- G_cb7ec68faf9f45 --- G_7dee2f180d2e2f --- O_ae367fdbd14e30
    classDef DDTA_C_db520d489522 fill:#F8FAFC,stroke:#7B8794,color:#7B8794,stroke-width:2px
    class O_ae367fdbd14e30,O_bb8786a8cc7ef9 DDTA_C_db520d489522
    classDef DDTA_C_79f0ec56fa96 fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:12px,ry:12px
    class O_858f1a2936f6dc,O_f0aac62332e8b3 DDTA_C_79f0ec56fa96
    classDef DDTA_C_64f33d7120fc fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:8px,ry:8px
    class G_f8d6956815a102 DDTA_C_64f33d7120fc
    classDef DDTA_C_bfb810e84373 fill:#FFFFFF,stroke:#374151,color:#374151,stroke-width:1.5px,rx:14px,ry:14px
    class O_bfce6705e4c571 DDTA_C_bfb810e84373
    classDef DDTA_C_f0a25d642bef fill:#FFFFFF,stroke:#7B8794,color:#7B8794,stroke-width:0.5px
    class G_308e1f6a2ed199,G_cb7ec68faf9f45 DDTA_C_f0a25d642bef
    classDef DDTA_C_dd44c4d967c8 fill:transparent,stroke:transparent,stroke-width:0px
    class G_7dee2f180d2e2f,G_e683c18e04c66b DDTA_C_dd44c4d967c8
```

<!-- /DDTA-STUDY-EXAMPLE -->

I due processi condividono la funzione che dichiarano di realizzare, ma mantengono identità operative distinte.

La rappresentazione non afferma che i processi siano equivalenti per accuratezza, prestazioni, robustezza o sicurezza.

Ad esempio, i due processi possono presentare sensibilità differenti a perturbazioni degli ingressi o a modifiche non autorizzate dei rispettivi elementi tecnici.

La dichiarazione di una funzione comune non implica quindi che i due processi siano soggetti alle stesse minacce o che reagiscano nello stesso modo a un attacco.

Entrambi devono rispettare i contratti funzionali applicabili per costituire realizzazioni conformi.

L'esempio non introduce Step, poiché la distinzione tra funzione e processi alternativi può essere rappresentata anche senza descrivere il flusso operativo interno.

Le dichiarazioni dell'esempio sono separate dall'ontologia CORE e non contribuiscono alla generazione del `core.ttl`.

---

<a id="ddta-core-15"></a>

### 15. Scheda ontologica — `ProcessStep`

[Torna all’indice](#ddta-core-index)

#### 15.1 Identificazione e definizione

```yaml ddta-ontology
record: class
module: core
iri: ddta:ProcessStep
status: approved
label:
  en: Process Step
  it: Passo di processo
definition:
  en: >-
    An identifiable activity positioned within
    the operational structure of a Process.
    A process step may be connected to other
    steps to describe possible operational
    paths, without representing an actual
    execution or a function in itself.
  it: >-
    Un'attività identificabile collocata nella
    struttura operativa di un Process.
    Un passo può essere collegato ad altri
    passi per descrivere possibili percorsi
    operativi, senza rappresentare una
    esecuzione effettiva né costituire
    di per sé una funzione.
```

Un `ProcessStep` rappresenta un'attività appartenente alla struttura operativa di un `Process`.

Gli Step permettono di descrivere le attività e i collegamenti che costituiscono il flusso previsto del processo.

Uno Step non coincide con una `Function`. La funzione definisce una capacità logica, mentre lo Step rappresenta un'attività attraverso cui un processo contribuisce alla sua realizzazione.

La decomposizione funzionale e quella operativa sono indipendenti. Una funzione può essere realizzata attraverso più Step e uno Step non deve necessariamente corrispondere a una specifica sottofunzione.

Uno Step non rappresenta un'esecuzione effettivamente avvenuta, né coincide con un file o un modulo software utilizzato per implementare l'attività.

#### 15.2 Relazioni

```yaml ddta-ontology
record: object-properties
module: core
owner: ddta:ProcessStep
properties:
  - iri: ddta:hasNextStep
    status: approved
    domain: ddta:ProcessStep
    range: ddta:ProcessStep
    label:
      en: has next step
      it: ha un passo successivo
    definition:
      en: >-
        Relates a process step to another step
        that may directly follow it in the
        declared operational flow of a process.
        The relation does not assert that the
        transition has actually occurred.
      it: >-
        Collega un passo di processo a un altro
        passo che può seguirlo direttamente
        nel flusso operativo dichiarato.
        La relazione non afferma che la
        transizione sia effettivamente avvenuta.
```

**Lettura delle relazioni.**

`hasNextStep` rappresenta un collegamento diretto tra due attività del flusso operativo.

La relazione indica che uno Step può essere seguito da un altro Step, secondo la struttura dichiarata del processo.

Non afferma che la transizione sia stata effettivamente eseguita.

Uno Step può avere più successori o più predecessori.

Questa possibilità consente di rappresentare strutture operative che comprendono sequenze, diramazioni, convergenze e cicli.

La relazione `hasNextStep` non è transitiva.

Se `StepA` è collegato a `StepB` e `StepB` è collegato a `StepC`, non viene inferita automaticamente una relazione diretta tra `StepA` e `StepC`.

La raggiungibilità attraverso più Step può essere interrogata mediante percorsi SPARQL.

##### Appartenenza al processo

La proprietà `hasStep`, definita nella scheda `Process`, collega un processo agli Step che appartengono direttamente alla sua struttura operativa:

`Process → hasStep → ProcessStep`

La navigazione inversa permette di individuare il processo associato a uno Step senza introdurre una Object Property aggiuntiva.

L'appartenenza al processo e i collegamenti di flusso sono due informazioni distinte.

`hasStep` identifica le attività appartenenti al processo, mentre `hasNextStep` specifica i collegamenti operativi dichiarati tra tali attività.

Uno Step appartiene al massimo a un Process (STP-01). Identità diverse permettono di riutilizzare lo stesso algoritmo o codice in processi diversi mantenendo indipendenti contratti e successori. `hasNextStep` collega attività interne allo stesso processo (STP-02); in assenza di appartenenza dichiarata la verifica è incompleta. Le invocazioni di altri processi appartengono al modulo PROCESS e non sono successioni interne. La successione non dimostra continuità informativa: i contratti operativi e gli accessi DATA devono documentarla separatamente.

##### Diramazioni e cicli

Uno Step può avere più collegamenti `hasNextStep`.

Questi collegamenti identificano possibili continuazioni del flusso, senza imporre che tutti i successori siano sempre eseguiti.

La relazione non specifica autonomamente se più rami siano alternativi, paralleli o subordinati a condizioni.

La presenza di un ciclo non è considerata automaticamente un errore: un processo può prevedere la ripetizione di attività.

L'assenza di predecessori o successori non determina automaticamente il ruolo di uno Step come punto iniziale o finale del processo. Tale interpretazione dipende dalla struttura del flusso documentato.

##### Distinzione dalle precedenze funzionali

`hasNextStep` e `mustPrecede` descrivono relazioni differenti.

`mustPrecede` rappresenta una precedenza obbligatoria tra funzioni, anche quando appartengono a sistemi differenti.

`hasNextStep` rappresenta invece un collegamento operativo possibile tra Step.

Una precedenza funzionale non determina automaticamente una specifica sequenza di Step.

Analogamente, un collegamento tra Step non introduce automaticamente una precedenza funzionale.

I processi che realizzano una funzione devono rispettare i vincoli funzionali applicabili, indipendentemente dalla struttura operativa utilizzata.

#### 15.3 Interrogazioni SPARQL

Le interrogazioni SPARQL recuperano i processi associati a uno Step, i collegamenti operativi diretti e le attività raggiungibili attraverso il flusso.

Le query utilizzano `ex:ExampleStep` come individuo di esempio.

##### Q-PST-01 — Processi associati allo Step

**Scopo:** recuperare i processi che comprendono direttamente lo Step.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?process
WHERE {
    ?process ddta:hasStep ex:ExampleStep .
}
```

##### Q-PST-02 — Step successivi diretti

**Scopo:** recuperare gli Step direttamente successivi a quello interrogato.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?nextStep
WHERE {
    ex:ExampleStep ddta:hasNextStep ?nextStep .
}
```

##### Q-PST-03 — Step precedenti diretti

**Scopo:** recuperare gli Step che possono precedere direttamente quello interrogato.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?previousStep
WHERE {
    ?previousStep ddta:hasNextStep ex:ExampleStep .
}
```

La query utilizza la relazione `hasNextStep` in direzione inversa, senza richiedere la definizione di `hasPreviousStep`.

##### Q-PST-04 — Step raggiungibili

**Scopo:** recuperare gli Step raggiungibili attraverso uno o più collegamenti del flusso operativo.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?reachableStep
WHERE {
    ex:ExampleStep
        ddta:hasNextStep+ ?reachableStep .
}
```

Il property path `hasNextStep+` attraversa ricorsivamente il flusso senza richiedere la transitività della proprietà OWL.

In presenza di cicli, la query può restituire anche lo Step iniziale, quando esso risulta raggiungibile mediante uno o più collegamenti.

##### Q-PST-05 — Collegamenti operativi di un processo

**Scopo:** recuperare le transizioni dichiarate tra gli Step appartenenti direttamente al processo.

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
PREFIX ex: <https://example.org/ddta/test#>

SELECT DISTINCT ?sourceStep ?destinationStep
WHERE {
    ex:ExampleProcess ddta:hasStep ?sourceStep .
    ex:ExampleProcess ddta:hasStep ?destinationStep .

    ?sourceStep
        ddta:hasNextStep ?destinationStep .
}
```

La query recupera i collegamenti diretti tra attività dichiarate appartenenti al processo interrogato.

##### Interpretazione dei risultati

`Q-PST-01` individua i processi ai quali lo Step è associato.

`Q-PST-02` e `Q-PST-03` recuperano rispettivamente successori e predecessori diretti.

`Q-PST-04` identifica gli Step raggiungibili attraverso il flusso dichiarato.

`Q-PST-05` recupera i collegamenti operativi tra Step appartenenti al medesimo processo.

La presenza di un collegamento `hasNextStep` indica una possibile continuazione del flusso e non dimostra che la transizione sia stata effettivamente eseguita.

La raggiungibilità non implica che tutti gli Step attraversati siano eseguiti in ogni percorso del processo.

Le interrogazioni descrivono la struttura operativa presente nel grafo RDF.

#### 15.4 Vincoli di completezza e coerenza documentale

##### Cardinalità

| Relazione | Cardinalità | Stato |
|---|---|---|
| Processi associati mediante `hasStep` | `0..1` | STP-01; assegnazione progressiva ammessa |
| Successori mediante `hasNextStep` | `0..*` | Facoltativo |
| Predecessori mediante `hasNextStep` inversa | `0..*` | Facoltativo |

Uno `ProcessStep` può essere identificato senza specificare immediatamente tutti i suoi collegamenti operativi.

Non è obbligatorio che ogni Step abbia un predecessore o un successore.

Un processo può comprendere Step collegati mediante percorsi differenti.

Non vengono imposti vincoli di aciclicità, poiché la ripetizione di attività può appartenere alla struttura operativa prevista.

##### Controlli SHACL

| ID | Vincolo | Severità |
|---|---|---|
| STP-01 | Al massimo un processo contenitore per Step | `sh:Violation` |
| STP-02 | Nessuna successione tra Step con processi contenitori differenti | `sh:Violation` |

Dichiarazioni normative SHACL, separate dal vocabolario OWL.

```turtle ddta-shacl
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .

ddta:ProcessStepOwnershipShape a sh:PropertyShape ;
    sh:targetClass ddta:ProcessStep ;
    sh:targetObjectsOf ddta:hasStep ;
    sh:path [ sh:inversePath ddta:hasStep ] ;
    sh:maxCount 1 ;
    sh:severity sh:Violation ;
    sh:message "STP-01: Un ProcessStep non può appartenere a più processi."@it ;
    sh:message "STP-01: A ProcessStep cannot belong to multiple processes."@en .

ddta:ProcessStepSuccessorShape a sh:NodeShape ;
    sh:targetSubjectsOf ddta:hasNextStep ;
    sh:severity sh:Violation ;
    sh:sparql [
        sh:message "STP-02: I passi successivi appartengono a processi differenti."@it ;
        sh:message "STP-02: Successor steps belong to different processes."@en ;
        sh:select """
            PREFIX ddta: <https://w3id.org/ddta/core#>
            SELECT DISTINCT $this ?value WHERE {
                $this ddta:hasNextStep ?value .
                ?processA ddta:hasStep $this .
                ?processB ddta:hasStep ?value .
                FILTER (?processA != ?processB)
            }
        """
    ] .
```

Uno Step non assegnato non viola STP-01; STP-02 non conclude la conformità di appartenenze non documentate. I cicli interni sono ammessi. Nessun limite universale al numero dei successori o predecessori. Il target aggiuntivo `targetObjectsOf` permette di verificare anche gli oggetti di hasStep non ancora tipizzati esplicitamente.

**Identità degli Step e successioni indipendenti**

<!-- DDTA-STUDY-EXAMPLE-STEP-IDENTITY view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/study#> .
ex:OCRProcess a ddta:Process ; ddta:hasStep ex:OCRNormalizeImage, ex:RecognizeCharacters .
ex:MLProcess a ddta:Process ; ddta:hasStep ex:MLNormalizeImage, ex:RunInference .
ex:OCRNormalizeImage a ddta:ProcessStep ; ddta:hasNextStep ex:RecognizeCharacters .
ex:RecognizeCharacters a ddta:ProcessStep .
ex:MLNormalizeImage a ddta:ProcessStep ; ddta:hasNextStep ex:RunInference .
ex:RunInference a ddta:ProcessStep .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_82cd9402b64a46["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>MLProcess</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:Process</span></div>"]
        direction LR
        O_3d09b1b3943647["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>MLNormalizeImage</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:ProcessStep</span></div>"]
        O_19024b7519f8fa["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>RunInference</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:ProcessStep</span></div>"]
    G_42c7cb72ec6e86(["hasNextStep"])
    O_3d09b1b3943647 --- G_42c7cb72ec6e86 --> O_19024b7519f8fa
    end
    subgraph O_fa61c06175cdd0["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>OCRProcess</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:Process</span></div>"]
        direction LR
        O_9121c7fdda1120["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>OCRNormalizeImage</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:ProcessStep</span></div>"]
        O_9f99d9c1222709["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>RecognizeCharacters</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:ProcessStep</span></div>"]
    G_c0d11b251a1655(["hasNextStep"])
    O_9121c7fdda1120 --- G_c0d11b251a1655 --> O_9f99d9c1222709
    end
    classDef DDTA_C_a6bdc037a9c8 fill:#F8FAFC,stroke:#7B8794,color:#7B8794,stroke-width:2px,rx:8px,ry:8px
    class O_82cd9402b64a46,O_fa61c06175cdd0 DDTA_C_a6bdc037a9c8
    classDef DDTA_C_c5903718b18b fill:#FFFFFF,stroke:#7B8794,color:#7B8794,rx:12px,ry:12px
    class G_42c7cb72ec6e86,G_c0d11b251a1655 DDTA_C_c5903718b18b
    classDef DDTA_C_a6141e99742b fill:#FFFFFF,stroke:#7B8794,color:#7B8794,stroke-width:1.5px,stroke-dasharray:5 4
    class O_19024b7519f8fa,O_3d09b1b3943647,O_9121c7fdda1120,O_9f99d9c1222709 DDTA_C_a6141e99742b
    linkStyle 0,1 stroke:#7B8794,stroke-width:1.5px
    linkStyle 2,3 stroke:#7B8794,stroke-width:1.5px
```

<!-- /DDTA-STUDY-EXAMPLE -->

Le due normalizzazioni possono riutilizzare lo stesso codice, ma sono attività documentate distintamente. Il riuso del codice non è rappresentato da una proprietà CORE.



**Ciclo operativo ammesso**

<!-- DDTA-STUDY-EXAMPLE-STEP-LOOP view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/study#> .
ex:AcquireProcess a ddta:Process ; ddta:hasStep ex:AcquireImage, ex:EvaluateImage, ex:RecognizePlate .
ex:AcquireImage a ddta:ProcessStep ; ddta:hasNextStep ex:EvaluateImage .
ex:EvaluateImage a ddta:ProcessStep ; ddta:hasNextStep ex:AcquireImage, ex:RecognizePlate .
ex:RecognizePlate a ddta:ProcessStep .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_f3852f35bdb062["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>AcquireProcess</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:Process</span></div>"]
        direction LR
        O_53c45dacdde3cf["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>AcquireImage</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:ProcessStep</span></div>"]
        O_81c0e25cd60036["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>EvaluateImage</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:ProcessStep</span></div>"]
        O_e15c931e8864de["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>RecognizePlate</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:ProcessStep</span></div>"]
    G_42e32c6549c978(["hasNextStep"])
    O_53c45dacdde3cf --- G_42e32c6549c978 --> O_81c0e25cd60036
    G_ecc343e2e19a31(["hasNextStep"])
    O_81c0e25cd60036 --- G_ecc343e2e19a31 --> O_53c45dacdde3cf
    G_57a22799ae2101(["hasNextStep"])
    O_81c0e25cd60036 --- G_57a22799ae2101 --> O_e15c931e8864de
    end
    classDef DDTA_C_a6bdc037a9c8 fill:#F8FAFC,stroke:#7B8794,color:#7B8794,stroke-width:2px,rx:8px,ry:8px
    class O_f3852f35bdb062 DDTA_C_a6bdc037a9c8
    classDef DDTA_C_c5903718b18b fill:#FFFFFF,stroke:#7B8794,color:#7B8794,rx:12px,ry:12px
    class G_42e32c6549c978,G_57a22799ae2101,G_ecc343e2e19a31 DDTA_C_c5903718b18b
    classDef DDTA_C_a6141e99742b fill:#FFFFFF,stroke:#7B8794,color:#7B8794,stroke-width:1.5px,stroke-dasharray:5 4
    class O_53c45dacdde3cf,O_81c0e25cd60036,O_e15c931e8864de DDTA_C_a6141e99742b
    linkStyle 0,1 stroke:#7B8794,stroke-width:1.5px
    linkStyle 2,3 stroke:#7B8794,stroke-width:1.5px
    linkStyle 4,5 stroke:#7B8794,stroke-width:1.5px
```

<!-- /DDTA-STUDY-EXAMPLE -->

Il CORE rappresenta le successioni possibili, non la guardia che seleziona il ramo: tale semantica appartiene a PROCESS.

#### 15.5 Esempio illustrativo (escluso dal TTL generato)

L'esempio rappresenta un flusso lineare di preparazione dell'immagine. È una delle possibili organizzazioni operative della funzione `ImagePreparation`; non impone un ordinamento universale per tutte le realizzazioni della funzione.

**Rappresentazione Turtle:**

<!-- DDTA-STUDY-EXAMPLE-SHEET-15 view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/test#> .

ex:ImagePreparationProcess a ddta:Process ;
    ddta:realizesFunction ex:ImagePreparation ;
    ddta:hasStep ex:ImageLoadingStep,
        ex:ImageCroppingStep,
        ex:GrayscaleConversionStep,
        ex:ImageVectorizationStep .

ex:ImagePreparation a ddta:Function .
ex:ImageLoadingStep a ddta:ProcessStep ;
    ddta:hasNextStep ex:ImageCroppingStep .
ex:ImageCroppingStep a ddta:ProcessStep ;
    ddta:hasNextStep ex:GrayscaleConversionStep .
ex:GrayscaleConversionStep a ddta:ProcessStep ;
    ddta:hasNextStep ex:ImageVectorizationStep .
ex:ImageVectorizationStep a ddta:ProcessStep .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph G_aed529478baee2[" "]
        direction TB
        O_733d04a6a4f9c0("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>ImagePreparation</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span></div>")
        subgraph G_10586d617f21e7[" "]
            direction TB
            G_897a6dd63ad530@{ img: "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIzMiIgaGVpZ2h0PSI0OCIgdmlld0JveD0iMCAwIDMyIDQ4IiBmaWxsPSJub25lIj48cGF0aCBkPSJNMTYgNDJWMTBNNiAyMCAxNiAxMGwxMCAxMCIgc3Ryb2tlPSIjN0I4Nzk0IiBzdHJva2Utd2lkdGg9IjMiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCIvPjwvc3ZnPg==", h: 42, constraint: "on" }
            G_b99ed9a917c616(["realizesFunction"])
            G_897a6dd63ad530 ~~~ G_b99ed9a917c616
        end
        subgraph O_15a6d3e475ca0d["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>ImagePreparationProcess</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:Process</span></div>"]
            direction LR
            O_202752a3fb6004["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>GrayscaleConversionStep</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:ProcessStep</span></div>"]
            O_fa4ccd61ed88d7["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>ImageCroppingStep</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:ProcessStep</span></div>"]
            O_5b83d2b85f3738["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>ImageLoadingStep</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:ProcessStep</span></div>"]
            O_0df68469e37d6f["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>ImageVectorizationStep</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:ProcessStep</span></div>"]
    G_f713767dfa92ec(["hasNextStep"])
    O_202752a3fb6004 --- G_f713767dfa92ec --> O_0df68469e37d6f
    G_4eac29cee53ab2(["hasNextStep"])
    O_fa4ccd61ed88d7 --- G_4eac29cee53ab2 --> O_202752a3fb6004
    G_03e31344d417e3(["hasNextStep"])
    O_5b83d2b85f3738 --- G_03e31344d417e3 --> O_fa4ccd61ed88d7
        end
        O_733d04a6a4f9c0 ~~~ G_10586d617f21e7
        G_10586d617f21e7 ~~~ O_15a6d3e475ca0d
    end
    classDef DDTA_C_a6bdc037a9c8 fill:#F8FAFC,stroke:#7B8794,color:#7B8794,stroke-width:2px,rx:8px,ry:8px
    class O_15a6d3e475ca0d DDTA_C_a6bdc037a9c8
    classDef DDTA_C_1a97e3c85c24 fill:#FFFFFF,stroke:#374151,color:#374151,stroke-width:1.5px
    class O_733d04a6a4f9c0 DDTA_C_1a97e3c85c24
    classDef DDTA_C_c5903718b18b fill:#FFFFFF,stroke:#7B8794,color:#7B8794,rx:12px,ry:12px
    class G_03e31344d417e3,G_4eac29cee53ab2,G_f713767dfa92ec DDTA_C_c5903718b18b
    classDef DDTA_C_a6141e99742b fill:#FFFFFF,stroke:#7B8794,color:#7B8794,stroke-width:1.5px,stroke-dasharray:5 4
    class O_0df68469e37d6f,O_202752a3fb6004,O_5b83d2b85f3738,O_fa4ccd61ed88d7 DDTA_C_a6141e99742b
    classDef DDTA_C_8158d1a47075 fill:#FFFFFF,stroke:transparent,color:#7B8794,stroke-width:0px
    class G_b99ed9a917c616 DDTA_C_8158d1a47075
    classDef DDTA_C_dd44c4d967c8 fill:transparent,stroke:transparent,stroke-width:0px
    class G_10586d617f21e7,G_897a6dd63ad530,G_aed529478baee2 DDTA_C_dd44c4d967c8
    linkStyle 0 stroke:transparent,stroke-width:0px,opacity:0
    linkStyle 1,2 stroke:#7B8794,stroke-width:1.5px
    linkStyle 3,4 stroke:#7B8794,stroke-width:1.5px
    linkStyle 5,6 stroke:#7B8794,stroke-width:1.5px
    linkStyle 7 stroke:transparent,stroke-width:0px,opacity:0
    linkStyle 8 stroke:transparent,stroke-width:0px,opacity:0
```

<!-- /DDTA-STUDY-EXAMPLE -->

Gli Step appartengono al processo tramite `hasStep`; `hasNextStep` ne descrive la successione diretta prevista. La sequenza non dimostra l'esecuzione effettiva, né la conformità a tutti i contratti della funzione. Il CORE non impone una corrispondenza uno-a-uno tra Step e sottofunzioni.

L'esempio è separato dalle dichiarazioni normative e non contribuisce alla generazione del `core.ttl`.

---

<a id="ddta-core-part-iii"></a>

## Parte III — Caratterizzazione semantica ed estendibilità

I costrutti di questa parte appartengono al vocabolario CORE e possono essere utilizzati indipendentemente da PROCESS e DATA. Consentono di arricchire le descrizioni strutturali con conoscenza semantica riutilizzabile e specialistica. Il lettore può approfondirli anche dopo lo studio degli altri moduli fondanti. I principi generali di estensione sono illustrati nella [Parte IV](#ddta-core-part-iv).

<a id="ddta-core-19"></a>

### 16. Caratterizzazione semantica dei contenuti

[Torna all’indice](#ddta-core-index)

`ddta:ContentType` identifica una categoria semantica relativa alla natura, al significato o allo stato dichiarato di un contenuto. I moduli specialistici possono definire individui di questa classe. Una categoria non prova l'efficacia di un trattamento né implica una garanzia di sicurezza.

```yaml ddta-ontology
record: class
module: core
iri: ddta:ContentType
status: approved
label:
  en: Content Type
  it: Tipologia di contenuto
definition:
  en: A semantic category of the nature, meaning or declared state of informational content.
  it: Categoria semantica della natura, del significato o dello stato dichiarato di un contenuto informativo.
```

```yaml ddta-ontology
record: object-properties
module: core
owner: ddta:ContentType
properties:
  - iri: ddta:hasContentType
    status: approved
    propertyChainAxiom:
      - ddta:hasContentType
      - ddta:specializesContentType
    domain:
      unionOf:
        - ddta:ContractElement
        - ddta:StoredContent
    range: ddta:ContentType
    label:
      en: has content type
      it: ha tipologia di contenuto
    definition:
      en: Relates informational content to a declared semantic category.
      it: Collega un contenuto informativo a una categoria semantica dichiarata.
  - iri: ddta:specializesContentType
    status: approved
    domain: ddta:ContentType
    range: ddta:ContentType
    label:
      en: specializes content type
      it: specializza tipologia di contenuto
    definition:
      en: Relates a content type to a directly more general content type.
      it: Collega una tipologia di contenuto a una tipologia direttamente più generale.
```

Cardinalità documentale 0..*, non funzionale, non transitiva. DataBlock può utilizzare la relazione in quanto specializzazione di StoredContent. Non è una relazione di composizione. Il dominio OWL è inferenziale; la validazione documentale dell'uso richiede controlli espliciti. La sola tipologia non dimostra riservatezza, integrità, anonimato o altre garanzie; non si inferiscono tipi dal nome degli individui o dai contenitori. Le motivazioni e le valutazioni tecniche possono rimanere nelle Decision testuali.


Le caratterizzazioni multiple di uno stesso contenuto sono congiuntive, non alternative; la loro assenza è ammessa durante la documentazione progressiva. La condivisione di una tipologia non implica identità dei contenuti. La derivazione informativa non propaga automaticamente le tipologie: un'immagine JPEG cifrata non è per questo un JPEG leggibile. La relazione `specializesContentType` collega individui ContentType dal tipo specifico al generale (0..*, non transitiva). Sono ammesse più generalizzazioni dirette; i cicli sono vietati. La catena OWL su `hasContentType` permette di derivare tutte le caratterizzazioni generali raggiungibili, mai quelle specifiche a partire da una generale. Non propaga tipi tra individui di contenuto distinti. Ad esempio, una chiave simmetrica caratterizzata esplicitamente può essere riconosciuta come chiave crittografica se il modulo specialistico dichiara tale specializzazione.

```turtle ddta-shacl
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .

ddta:ContentTypeSpecializationSubjectShape a sh:NodeShape ;
    sh:targetSubjectsOf ddta:specializesContentType ;
    sh:class ddta:ContentType ;
    sh:severity sh:Violation ;
    sh:message "CT-01: Il soggetto della specializzazione deve appartenere a ContentType."@it ;
    sh:message "CT-01: The specialization subject must be a ContentType."@en .

ddta:ContentTypeSpecializationObjectShape a sh:PropertyShape ;
    sh:targetSubjectsOf ddta:specializesContentType ;
    sh:path ddta:specializesContentType ;
    sh:class ddta:ContentType ;
    sh:severity sh:Violation ;
    sh:message "CT-01: Il tipo specializzato deve appartenere a ContentType."@it ;
    sh:message "CT-01: Specialization must reference the same type category."@en .

ddta:ContentTypeSpecializationShape a sh:NodeShape ;
    sh:targetSubjectsOf ddta:specializesContentType ;
    sh:severity sh:Violation ;
    sh:sparql [
        sh:message "CT-01: La specializzazione dei tipi contiene un ciclo."@it ;
        sh:message "CT-01: Type specialization contains a cycle."@en ;
        sh:select """
            PREFIX ddta: <https://w3id.org/ddta/core#>
            SELECT $this WHERE { $this ddta:specializesContentType+ $this . }
        """
    ] .
```

**Caratterizzazioni semantiche condivise e multiple**

<!-- DDTA-STUDY-EXAMPLE-CONTENT-TYPE view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/study#> .
ex:JPEG a ddta:ContentType .
ex:ClinicalImage a ddta:ContentType .
ex:StoredImage a ddta:StoredContent ; ddta:hasContentType ex:JPEG .
ex:InputImage a ddta:ContractElement ; ddta:hasContentType ex:JPEG, ex:ClinicalImage .
ex:ImageStore a ddta:Store ; ddta:stores ex:StoredImage .
ex:ImageInput a ddta:Contract ; ddta:hasContractElement ex:InputImage .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_af7ecbae216c1c["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>ImageInput</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract</span></div>"]
        direction TB
        O_7b0d9c2e5b2be3("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>InputImage</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasContentType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>ex:ClinicalImage</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>ex:JPEG</span></div>")
    end
    subgraph O_720ec28b1c501d["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI0IDI0IiBmaWxsPSJub25lIiBzdHJva2U9IiM0NTg0NUIiIHN0cm9rZS13aWR0aD0iMS43NSIgc3Ryb2tlLWxpbmVjYXA9InJvdW5kIiBzdHJva2UtbGluZWpvaW49InJvdW5kIj48ZWxsaXBzZSBjeD0iMTIiIGN5PSI1IiByeD0iOSIgcnk9IjMiLz48cGF0aCBkPSJNMyA1djE0YzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTNWNSIvPjxwYXRoIGQ9Ik0zIDEyYzAgMS42NiA0LjAzIDMgOSAzczktMS4zNCA5LTMiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>ImageStore</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>"]
        direction TB
        O_f2e6660dda243d["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#94A3B8'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#94A3B8'>StoredImage</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#94A3B8'>ddta:StoredContent</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasContentType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>ex:JPEG</span></div>"]
    end
    classDef DDTA_C_9c53de845317 fill:#F1F5F9,stroke:#64748B,color:#64748B,stroke-width:1.5px,rx:12px,ry:12px
    class O_720ec28b1c501d DDTA_C_9c53de845317
    classDef DDTA_C_51a0b50eca1f fill:#F1F5F9,stroke:#94A3B8,color:#94A3B8,stroke-width:1.0px,stroke-dasharray:5 4,rx:5px,ry:5px
    class O_f2e6660dda243d DDTA_C_51a0b50eca1f
    classDef DDTA_C_79f0ec56fa96 fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:12px,ry:12px
    class O_af7ecbae216c1c DDTA_C_79f0ec56fa96
    classDef DDTA_C_e3649365f865 fill:#FFFCF0,stroke:#9CA3AF,color:#9CA3AF,stroke-width:1.2px,rx:7px,ry:7px
    class O_7b0d9c2e5b2be3 DDTA_C_e3649365f865
```

<!-- /DDTA-STUDY-EXAMPLE -->

JPEG e ClinicalImage sono individui illustrativi di ContentType, non nuove classi o definizioni specialistiche normative. Le identità degli elementi caratterizzati rimangono distinte.

<a id="ddta-core-20"></a>

### 17. Caratterizzazione funzionale e contratti di riferimento

[Torna all’indice](#ddta-core-index)

`FunctionType` identifica una categoria semantica della responsabilità di una funzione. Una sottofunzione è una Function e può ricevere la stessa caratterizzazione. La categoria non identifica un algoritmo o una realizzazione tecnica.

```yaml ddta-ontology
record: class
module: core
iri: ddta:FunctionType
status: approved
label:
  en: Function Type
  it: Tipologia funzionale
definition:
  en: A semantic category of the responsibility of a function.
  it: Categoria semantica della responsabilità di una funzione.
```

```yaml ddta-ontology
record: object-properties
module: core
owner: ddta:FunctionType
properties:
  - iri: ddta:hasFunctionType
    status: approved
    propertyChainAxiom:
      - ddta:hasFunctionType
      - ddta:specializesFunctionType
    domain: ddta:Function
    range: ddta:FunctionType
    label:
      en: has function type
      it: ha tipologia funzionale
    definition:
      en: Characterizes the semantic responsibility of a function.
      it: Caratterizza la responsabilità semantica di una funzione.
  - iri: ddta:hasReferenceInputContract
    status: approved
    domain: ddta:FunctionType
    range: ddta:Contract
    label:
      en: has reference input contract
      it: ha contratto di ingresso di riferimento
    definition:
      en: Relates a function type to its reusable input specification.
      it: Collega una tipologia funzionale alla sua specifica di ingresso riutilizzabile.
  - iri: ddta:hasReferenceOutputContract
    status: approved
    domain: ddta:FunctionType
    range: ddta:Contract
    label:
      en: has reference output contract
      it: ha contratto di uscita di riferimento
    definition:
      en: Relates a function type to its reusable output specification.
      it: Collega una tipologia funzionale alla sua specifica di uscita riutilizzabile.
  - iri: ddta:specializesFunctionType
    status: approved
    domain: ddta:FunctionType
    range: ddta:FunctionType
    label:
      en: specializes function type
      it: specializza tipologia funzionale
    definition:
      en: Relates a function type to a directly more general function type.
      it: Collega una tipologia funzionale a una tipologia direttamente più generale.
```

#### 17.1 Semantica delle caratterizzazioni e dei riferimenti

`hasFunctionType` ha cardinalità 0..*; le caratterizzazioni sono congiuntive. `specializesFunctionType` ha cardinalità 0..*, descrive generalizzazioni dirette e ammette più genitori, senza cicli. La catena OWL generalizza le caratterizzazioni delle funzioni, non i contratti né i tipi dei loro elementi. Le dichiarazioni specialistiche appartengono ai moduli che estendono CORE, indipendentemente dal dominio. Una funzione specializzata può essere riconosciuta dai pattern generali senza ripetere le dichiarazioni. Nessuna garanzia di sicurezza è inferita dalla sola caratterizzazione.

`hasReferenceInputContract` e `hasReferenceOutputContract` hanno cardinalità 0..1. Il riferimento è una specifica informativa riutilizzabile di un FunctionType, non un esempio minimo. Il contratto concreto ha identità propria; il suo utilizzo resta facoltativo e un contratto personalizzato è ammesso. La presenza di un tipo funzionale può consentire suggerimenti di authoring anche prima di documentare il contratto. Non sono previste proprietà di mapping, fusione automatica o modifiche automatiche al documento.

Un riferimento generico deve includere le informazioni comuni note: per esempio una cifratura richiede dati in chiaro e una chiave crittografica; una specializzazione può precisare la chiave come simmetrica o pubblica. Il confronto considera il riferimento più specifico disponibile per direzione; riferimenti specifici non confrontabili sono presentati separatamente. La catena OWL non copia o eredita automaticamente i riferimenti. Responsabilità distinte suggeriscono una decomposizione in sottofunzioni; più caratterizzazioni della stessa responsabilità restano ammesse.

#### 17.2 Criteri del confronto documentale

| Aspetto | Criterio |
|---|---|
| Corrispondenza | Caratterizzazioni semantiche dichiarate o legittimamente derivate, struttura diretta e cardinalità locali; non nomi o ordine. |
| Assenza di caratterizzazioni | Nessuna adozione riconoscibile del riferimento; non produrre attribuzioni arbitrarie. Se il FunctionType è noto, offrire il riferimento come suggerimento di authoring. |
| Adozione parziale | Segnalare incompletezza o ambiguità; un candidato univocamente motivato resta un suggerimento. |
| Elementi mancanti | Obbligatori mancanti da segnalare; facoltativi assenti ammessi. |
| Elementi aggiuntivi | Segnalare le differenze, anche annidate; distinguere tipi aggiuntivi compatibili da incompatibilità esplicitamente documentate. Possibili input inattesi o output con informazioni ulteriori richiedono analisi, non costituiscono prova di vulnerabilità. |
| Cardinalità | Per conformità al riferimento l'intervallo concreto deve essere incluso in quello di riferimento; valori mancanti non equivalgono a illimitato. Un minimo inferiore può compromettere una funzione consumatrice, un massimo superiore può ampliare i flussi informativi. |
| Struttura | Confrontare ricorsivamente i figli diretti, senza appiattire gli annidamenti. Preservare le identità condivise tra input, output e altri contesti; IRI distinti non provano valori runtime distinti. |

Il confronto è un controllo facoltativo di coerenza con una specifica, non una condizione generale di validità SHACL. Distinguere fatti dichiarati, fatti derivati con assiomi e suggerimenti: nessun tipo di contenuto viene attribuito automaticamente a un elemento sulla sola base del FunctionType. La presenza di contenitori non prova protezione crittografica dei discendenti. La caratterizzazione non dimostra l'effettiva esecuzione o la sicurezza. Il motore generico di confronto R2 e i primi contratti specialistici CRYPTOGRAPHY sono implementati e sottoposti a regressione nella baseline del 6 dicembre 2026. La R3 del comparatore conserva l’algoritmo R2 e introduce politiche diagnostiche dichiarative; la revisione rimane candidata e non esaurisce tutti i criteri qui dichiarati. Si vedano [i contratti specialistici](../cryptography/DDTA_CRYPTOGRAPHY_CONTRACTS.md) e [la specifica tecnica del confronto](../../tools/ontology-tool/docs/REFERENCE_CONTRACT_COMPARISON.md) per comportamento, diagnostiche e limiti.

**Consolidamento del confronto (R3).** Selezionare per direzione il riferimento più specifico disponibile, risalendo la gerarchia; mantenere separati i riferimenti incomparabili e consentire il confronto esplicito. I contratti specialistici sono dichiarati integralmente, senza ereditarietà per delta. Una tipologia concreta più specifica copre quella attesa, non viceversa. Non scegliere arbitrariamente tra corrispondenze ambigue; preservare quelle confermate. La mancanza di sovrapposizione semantica è una divergenza documentale, non una prova di incompatibilità.

**Politica diagnostica.** Separare riconoscimento ed evidenze dalla severità configurabile dichiarativamente. La politica predefinita assegna warning non bloccanti alle divergenze significative; una politica alternativa non modifica la semantica del confronto né introduce vincoli SHACL. Un codice riconosciuto senza classificazione assume error di configurazione, con indicazione della voce da aggiungere e conservazione delle evidenze. Severità e blocco operativo restano distinti. La specifica tecnica del comparatore definisce catalogo, politiche e test.

#### 17.3 Vincoli SHACL

```turtle ddta-shacl
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .

ddta:FunctionTypeReferenceShape a sh:NodeShape ;
    sh:targetClass ddta:FunctionType ;
    sh:targetSubjectsOf ddta:hasReferenceInputContract, ddta:hasReferenceOutputContract ;
    sh:class ddta:FunctionType ;
    sh:severity sh:Violation ;
    sh:message "FT-01 / FT-02: Il soggetto deve appartenere alla classe FunctionType."@it ;
    sh:message "FT-01 / FT-02: The subject must be a FunctionType."@en .

ddta:FunctionTypeInputReferenceClassShape a sh:PropertyShape ;
    sh:targetClass ddta:FunctionType ;
    sh:targetSubjectsOf ddta:hasReferenceInputContract, ddta:hasReferenceOutputContract ;
    sh:path ddta:hasReferenceInputContract ;
    sh:class ddta:Contract ;
    sh:severity sh:Violation ;
    sh:message "FT-01: Il contratto di riferimento in ingresso deve appartenere alla classe Contract."@it ;
    sh:message "FT-01: The input reference contract must be a Contract."@en .

ddta:FunctionTypeInputReferenceMaximumShape a sh:PropertyShape ;
    sh:targetClass ddta:FunctionType ;
    sh:targetSubjectsOf ddta:hasReferenceInputContract, ddta:hasReferenceOutputContract ;
    sh:path ddta:hasReferenceInputContract ;
    sh:maxCount 1 ;
    sh:severity sh:Violation ;
    sh:message "FT-01: È ammesso al massimo un contratto di riferimento in ingresso."@it ;
    sh:message "FT-01: At most one input reference contract is allowed."@en .

ddta:FunctionTypeOutputReferenceClassShape a sh:PropertyShape ;
    sh:targetClass ddta:FunctionType ;
    sh:targetSubjectsOf ddta:hasReferenceInputContract, ddta:hasReferenceOutputContract ;
    sh:path ddta:hasReferenceOutputContract ;
    sh:class ddta:Contract ;
    sh:severity sh:Violation ;
    sh:message "FT-02: Il contratto di riferimento in uscita deve appartenere alla classe Contract."@it ;
    sh:message "FT-02: The output reference contract must be a Contract."@en .

ddta:FunctionTypeOutputReferenceMaximumShape a sh:PropertyShape ;
    sh:targetClass ddta:FunctionType ;
    sh:targetSubjectsOf ddta:hasReferenceInputContract, ddta:hasReferenceOutputContract ;
    sh:path ddta:hasReferenceOutputContract ;
    sh:maxCount 1 ;
    sh:severity sh:Violation ;
    sh:message "FT-02: È ammesso al massimo un contratto di riferimento in uscita."@it ;
    sh:message "FT-02: At most one output reference contract is allowed."@en .

ddta:FunctionTypeSpecializationSubjectShape a sh:NodeShape ;
    sh:targetSubjectsOf ddta:specializesFunctionType ;
    sh:class ddta:FunctionType ;
    sh:severity sh:Violation ;
    sh:message "FT-03: Il soggetto della specializzazione deve appartenere a FunctionType."@it ;
    sh:message "FT-03: The specialization subject must be a FunctionType."@en .

ddta:FunctionTypeSpecializationObjectShape a sh:PropertyShape ;
    sh:targetSubjectsOf ddta:specializesFunctionType ;
    sh:path ddta:specializesFunctionType ;
    sh:class ddta:FunctionType ;
    sh:severity sh:Violation ;
    sh:message "FT-03: Il tipo specializzato deve appartenere a FunctionType."@it ;
    sh:message "FT-03: Specialization must reference the same type category."@en .

ddta:FunctionTypeSpecializationShape a sh:NodeShape ;
    sh:targetSubjectsOf ddta:specializesFunctionType ;
    sh:severity sh:Violation ;
    sh:sparql [
        sh:message "FT-03: La specializzazione dei tipi contiene un ciclo."@it ;
        sh:message "FT-03: Type specialization contains a cycle."@en ;
        sh:select """
            PREFIX ddta: <https://w3id.org/ddta/core#>
            SELECT $this WHERE { $this ddta:specializesFunctionType+ $this . }
        """
    ] .
```

I vincoli sono verificati sul grafo dichiarato prima dell'inferenza. I riferimenti sono facoltativi. Le query SPARQL possono percorrere la gerarchia con `specializesFunctionType*` o `specializesContentType*`, anche senza materializzare i fatti derivati.

**Proiezione del risultato caratterizzato**

<!-- DDTA-STUDY-EXAMPLE-FUNCTION-TYPE view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/study#> .
ex:Encryption a ddta:FunctionType .
ex:Ciphertext a ddta:ContentType .
ex:EncryptImage a ddta:Function ; ddta:hasFunctionType ex:Encryption ; ddta:hasOutputContract ex:EncryptionOutput .
ex:EncryptionOutput a ddta:Contract ; ddta:hasContractElement ex:EncryptedImage .
ex:EncryptedImage a ddta:ContractElement ; ddta:hasContentType ex:Ciphertext .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_9fffa248621402["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>EncryptImage</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasFunctionType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>ex:Encryption</span></div>"]
        direction TB
        subgraph G_207390f471bbf5["Contracts"]
            direction LR
            subgraph O_c0461dff0f4922["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>EncryptionOutput</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · OUTPUT</span></div>"]
                direction TB
                O_32ee1e10411afe("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>EncryptedImage</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasContentType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>ex:Ciphertext</span></div>")
            end
        end
    end
    classDef DDTA_C_79f0ec56fa96 fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:12px,ry:12px
    class O_c0461dff0f4922 DDTA_C_79f0ec56fa96
    classDef DDTA_C_64f33d7120fc fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:8px,ry:8px
    class G_207390f471bbf5 DDTA_C_64f33d7120fc
    classDef DDTA_C_e3649365f865 fill:#FFFCF0,stroke:#9CA3AF,color:#9CA3AF,stroke-width:1.2px,rx:7px,ry:7px
    class O_32ee1e10411afe DDTA_C_e3649365f865
    classDef DDTA_C_bfb810e84373 fill:#FFFFFF,stroke:#374151,color:#374151,stroke-width:1.5px,rx:14px,ry:14px
    class O_9fffa248621402 DDTA_C_bfb810e84373
```

<!-- /DDTA-STUDY-EXAMPLE -->

La figura mostra una caratterizzazione dichiarata esplicitamente come dato dell’esempio; nessuna attribuzione del tipo di contenuto segue automaticamente dalla tipologia funzionale. Il renderer non effettua inferenze.

#### 17.4 Caratterizzazioni funzionali multiple

Le tipologie funzionali multiple sono congiuntive; non si propagano automaticamente alle sottofunzioni. Una sottoclasse OWL è giustificata quando introduce semantica strutturale, proprietà o vincoli propri; non è necessario introdurre una sottoclasse per ogni categoria funzionale.

<a id="ddta-core-21"></a>

### 18. Provenienza informativa e tipologie funzionali inverse

[Torna all’indice](#ddta-core-index)

Questi due costrutti sono generali: CORE non conosce specifiche tecniche di cifratura, compressione o elaborazione AI. Le ontologie specialistiche dichiarano le associazioni fra tipi; la documentazione del sistema dichiara gli elementi di contratto coinvolti. Il motore di reasoning può correlare le due conoscenze senza incorporare nomi o algoritmi del dominio.

#### 18.1 Provenienza informativa diretta — isDerivedFrom

```yaml ddta-ontology
record: object-properties
module: core
owner: ddta:ContractElement
properties:
  - iri: ddta:isDerivedFrom
    status: approved
    domain: ddta:ContractElement
    range: ddta:ContractElement
    label:
      en: is derived from
      it: deriva da
    definition:
      en: Identifies a direct informational source of a result represented by a contract element.
      it: Identifica una sorgente informativa diretta del risultato rappresentato da un elemento di contratto.
```

Cardinalità documentale 0..*. Non funzionale, non transitiva e non dichiarata simmetrica. La direzione è dal risultato alla sorgente. Può descrivere una trasformazione, un'estrazione o un risultato derivato da più sorgenti; non rende automaticamente ogni parametro di una funzione una sorgente informativa. Una chiave di cifratura, per esempio, può contribuire alla trasformazione senza essere il contenuto trasformato. Non implica identità del contenuto, recuperabilità, esecuzione o preservazione automatica delle caratterizzazioni semantiche. Una derivazione indiretta può essere interrogata attraverso un property path `ddta:isDerivedFrom+` senza introdurre nuove triple di derivazione diretta.

Il dominio e il range sono limitati a ContractElement: non si estende la relazione a StoredContent. La provenienza attraverso la persistenza dovrà essere ricostruita attraverso letture e scritture documentate nei moduli pertinenti. La relazione riguarda la documentazione statica; non è una traccia di Execution/Event. La funzione responsabile può essere ricercata tramite i contratti di input e output, ma la relazione binaria non identifica da sola una funzione univoca. Eventuali controlli SHACL sul collegamento con i contratti e sulla completezza sono da sperimentare, non introdotti in questo incremento. L'uso di domain/range OWL non equivale a un controllo documentale chiuso.

#### 18.2 Tipologie funzionali inverse — isInverseFunctionOf

```yaml ddta-ontology
record: object-properties
module: core
owner: ddta:FunctionType
properties:
  - iri: ddta:isInverseFunctionOf
    status: approved
    domain: ddta:FunctionType
    range: ddta:FunctionType
    symmetric: true
    label:
      en: is inverse function of
      it: è una tipologia funzionale inversa di
    definition:
      en: Associates function types describing compatible inverse operations when the conditions for inversion are satisfied.
      it: Associa tipologie funzionali che descrivono operazioni inverse compatibili quando sono soddisfatte le condizioni necessarie all'inversione.
```

Cardinalità documentale 0..*. Non funzionale, non transitiva. Simmetrica come associazione fra tipologie compatibili: `symmetric: true` genera l'assioma `owl:SymmetricProperty`. Non significa che ogni operazione sia una biiezione o che le singole funzioni siano automaticamente inverse. I parametri, le chiavi, l'ambito, la direzione concreta della trasformazione e le condizioni del recupero devono essere verificati separatamente. La proprietà ha domain e range FunctionType, non Function. Non è `owl:inverseOf` (che riguarda proprietà RDF). Non si inferisce il recupero del contenuto o del suo ContentType dalla sola relazione fra tipologie.

Il campo YAML opzionale `symmetric` è generico per le Object Property e deve essere booleano: `true` emette l'assioma; `false` o l'omissione non emettono un assioma di simmetria e non dichiarano asimmetria.

**Provenienza e caratterizzazioni distinte**

<!-- DDTA-STUDY-EXAMPLE-PROVENANCE-INVERSE view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/study#> .
ex:JPEG a ddta:ContentType .
ex:Ciphertext a ddta:ContentType .
ex:Encryption a ddta:FunctionType .
ex:Decryption a ddta:FunctionType ; ddta:isInverseFunctionOf ex:Encryption .
ex:OriginalImage a ddta:ContractElement ; ddta:hasContentType ex:JPEG .
ex:EncryptedImage a ddta:ContractElement ; ddta:hasContentType ex:Ciphertext ; ddta:isDerivedFrom ex:OriginalImage .
ex:RecoveredImage a ddta:ContractElement ; ddta:isDerivedFrom ex:EncryptedImage .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    O_aafebbf0725cd8("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#909090'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#909090'>Decryption</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#909090'>ddta:FunctionType</span></div>")
    O_3347ed0754d7e7("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>EncryptedImage</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasContentType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>ex:Ciphertext</span></div>")
    O_033460951659af("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#909090'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#909090'>Encryption</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#909090'>ddta:FunctionType</span></div>")
    O_aa5d0294f3e820("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>OriginalImage</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasContentType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>ex:JPEG</span></div>")
    O_d9e84230688d08("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>RecoveredImage</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
    G_8fdeccf1ab150e(["isDerivedFrom"])
    O_3347ed0754d7e7 --- G_8fdeccf1ab150e --> O_aa5d0294f3e820
    G_2f4fd7ed463517(["isDerivedFrom"])
    O_d9e84230688d08 --- G_2f4fd7ed463517 --> O_3347ed0754d7e7
    G_83bb8db49f4070(["isInverseFunctionOf"])
    O_aafebbf0725cd8 --- G_83bb8db49f4070 --> O_033460951659af
    classDef DDTA_C_77f933282724 fill:#EFF6FF,stroke:#2563EB,color:#2563EB,rx:12px,ry:12px
    class G_2f4fd7ed463517,G_83bb8db49f4070,G_8fdeccf1ab150e DDTA_C_77f933282724
    classDef DDTA_C_41f7a2acb072 fill:#F1F5F9,stroke:#909090,color:#475569,stroke-width:1px,rx:4px,ry:4px
    class O_033460951659af,O_aafebbf0725cd8 DDTA_C_41f7a2acb072
    classDef DDTA_C_e3649365f865 fill:#FFFCF0,stroke:#9CA3AF,color:#9CA3AF,stroke-width:1.2px,rx:7px,ry:7px
    class O_3347ed0754d7e7,O_aa5d0294f3e820,O_d9e84230688d08 DDTA_C_e3649365f865
    linkStyle 0,1 stroke:#2563EB,stroke-width:1.8px,stroke-dasharray:6 4
    linkStyle 2,3 stroke:#2563EB,stroke-width:1.8px,stroke-dasharray:6 4
    linkStyle 4,5 stroke:#2563EB,stroke-width:1.8px,stroke-dasharray:6 4
```

<!-- /DDTA-STUDY-EXAMPLE -->

Le relazioni di derivazione sono orientate dal risultato alla sorgente. Nessuna caratterizzazione JPEG è automaticamente attribuita al ciphertext o al contenuto recuperato.

#### 18.3 Ricerca di associazioni inverse candidate (esempio non normativo)

Una stessa tipologia funzionale può caratterizzare più funzioni. L'associazione tra specifiche funzioni si ricerca attraverso la provenienza e la continuità informativa dei contratti. La seguente query, sul grafo congiunto del sistema e dei vocabolari selezionati, restituisce cammini documentali a due trasformazioni. Non aggiunge triple e non materializza una relazione tra individui Function. La continuità in questa prima prova è espressa dal riuso dell'identità RDF dell'elemento intermedio. I trasferimenti attraverso store, eventuali rappresentazioni distinte e i contratti composti saranno trattati separatamente. La query considera soltanto elementi diretti dei contratti; non presuppone che tutti gli output intermedi debbano comparire nel contratto superiore.

<!-- DDTA-QUERY-INVERSE-CANDIDATES -->
```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
SELECT DISTINCT ?forward ?reverse ?source ?intermediate ?result
WHERE {
  ?forward a ddta:Function ; ddta:hasFunctionType ?t1 ;
           ddta:hasInputContract/ddta:hasContractElement ?source ;
           ddta:hasOutputContract/ddta:hasContractElement ?intermediate .
  ?reverse a ddta:Function ; ddta:hasFunctionType ?t2 ;
           ddta:hasInputContract/ddta:hasContractElement ?intermediate ;
           ddta:hasOutputContract/ddta:hasContractElement ?result .
  ?t2 (ddta:isInverseFunctionOf|^ddta:isInverseFunctionOf) ?t1 .
  ?intermediate ddta:isDerivedFrom ?source .
  ?result ddta:isDerivedFrom ?intermediate .
  FILTER (?forward != ?reverse)
}
ORDER BY ?forward ?reverse ?source ?intermediate ?result
```

La query considera entrambe le direzioni della dichiarazione simmetrica anche senza un reasoner OWL. I risultati sono candidati: più cammini possono essere compatibili, la documentazione può essere incompleta e non si assume il mondo chiuso. L'identificazione di una coppia candidata non prova compatibilità concreta dei parametri o recupero del contenuto originario. La conoscenza specialistica per ulteriori verifiche dovrà essere introdotta in forma dichiarativa, senza modifiche specifiche del dominio nel motore. Non è una regola di ripristino automatico delle tipologie informative.

<a id="ddta-core-resource-type"></a>

### Caratterizzazione semantica delle risorse

[Torna all’indice](#ddta-core-index)

`ResourceType` identifica una categoria semantica riutilizzabile di una
risorsa, analogamente a FunctionType e ContentType. Una risorsa conserva
la propria identità, classe strutturale e relazioni. La specializzazione
strutturale mediante `rdfs:subClassOf` resta appropriata quando si
introducono responsabilità o vincoli propri, come Store e
CommunicationChannel. Le categorie di dominio sono individui di
ResourceType definiti dai moduli specialistici, senza dipendenze inverse
dal CORE verso tali moduli.

```yaml ddta-ontology
record: class
module: core
iri: ddta:ResourceType
status: approved
label:
  en: Resource Type
  it: Tipologia di risorsa
definition:
  en: A semantic category characterizing a resource.
  it: Categoria semantica che caratterizza una risorsa.
```

```yaml ddta-ontology
record: object-properties
module: core
owner: ddta:ResourceType
properties:
  - iri: ddta:hasResourceType
    status: approved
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
    status: approved
    domain: ddta:ResourceType
    range: ddta:ResourceType
    label:
      en: specializes resource type
      it: specializza tipologia di risorsa
    definition:
      en: Relates a resource type to a directly more general resource type.
      it: Collega una tipologia di risorsa a una tipologia direttamente più generale.
```

#### Semantica e vincoli documentali

`hasResourceType` ha cardinalità 0..*, non funzionale e non transitiva.
Le caratterizzazioni multiple sono congiuntive, non alternative.
Una risorsa può essere documentata prima della caratterizzazione.
La relazione è disponibile per tutte le sottoclassi di Resource.

`specializesResourceType` collega un tipo specifico ai tipi generali
diretti (0..*, non transitiva). Sono ammesse più generalizzazioni;
i cicli sono vietati. La catena OWL generalizza la caratterizzazione
della risorsa lungo la gerarchia dei tipi, non rende transitiva la
relazione di specializzazione e non inferisce tipi specifici da tipi
generali. La condivisione di una tipologia non implica identità delle
risorse. Le caratterizzazioni non si propagano fra risorse collegate,
né implicano proprietà dei contenuti, l'effettivo utilizzo della
risorsa o una garanzia di sicurezza.

Il controllo documentale distingue l'asserzione del tipo di risorsa
e del tipo semantico dalle inferenze OWL di dominio e range. La
compatibilità di una tipologia specialistica con una particolare
classe strutturale può essere dichiarata nel modulo pertinente.
Le alternative tecnologiche si confrontano separatamente, senza
attribuire caratterizzazioni alternative simultaneamente al modello.

```turtle ddta-shacl
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .

ddta:ResourceTypeAssignmentSubjectShape a sh:NodeShape ;
    sh:targetSubjectsOf ddta:hasResourceType ;
    sh:class ddta:Resource ;
    sh:severity sh:Violation ;
    sh:message "RT-01: Il soggetto della caratterizzazione deve appartenere a Resource."@it ;
    sh:message "RT-01: The characterization subject must be a Resource."@en .

ddta:ResourceTypeAssignmentObjectShape a sh:PropertyShape ;
    sh:targetSubjectsOf ddta:hasResourceType ;
    sh:path ddta:hasResourceType ;
    sh:class ddta:ResourceType ;
    sh:severity sh:Violation ;
    sh:message "RT-01: La caratterizzazione deve riferirsi a un ResourceType."@it ;
    sh:message "RT-01: The characterization must reference a ResourceType."@en .

ddta:ResourceTypeSpecializationSubjectShape a sh:NodeShape ;
    sh:targetSubjectsOf ddta:specializesResourceType ;
    sh:class ddta:ResourceType ;
    sh:severity sh:Violation ;
    sh:message "RT-02: Il soggetto della specializzazione deve appartenere a ResourceType."@it ;
    sh:message "RT-02: The specialization subject must be a ResourceType."@en .

ddta:ResourceTypeSpecializationObjectShape a sh:PropertyShape ;
    sh:targetSubjectsOf ddta:specializesResourceType ;
    sh:path ddta:specializesResourceType ;
    sh:class ddta:ResourceType ;
    sh:severity sh:Violation ;
    sh:message "RT-02: Il tipo generalizzato deve appartenere a ResourceType."@it ;
    sh:message "RT-02: The general type must be a ResourceType."@en .

ddta:ResourceTypeSpecializationShape a sh:NodeShape ;
    sh:targetSubjectsOf ddta:specializesResourceType ;
    sh:severity sh:Violation ;
    sh:sparql [
        sh:message "RT-02: La specializzazione dei tipi contiene un ciclo."@it ;
        sh:message "RT-02: Type specialization contains a cycle."@en ;
        sh:select """
            PREFIX ddta: <https://w3id.org/ddta/core#>
            SELECT $this WHERE { $this ddta:specializesResourceType+ $this . }
        """
    ] .
```

#### Caratterizzazione di una risorsa

I tipi seguenti sono individui illustrativi, non categorie normative del
CORE. La generalizzazione permette di riconoscere una tipologia più
generale anche da una caratterizzazione specifica. Nel grafico sono
visualizzate le caratterizzazioni effettivamente fornite al renderer;
la selezione non comporta inferenze autonome.

Ad esempio, un modulo specialistico può dichiarare un tipo specifico e
una categoria più generale:

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/study#> .

ex:OpticalLink a ddta:ResourceType ;
    ddta:specializesResourceType ex:PhysicalLink .

ex:PhysicalLink a ddta:ResourceType .
```

La dichiarazione appartiene alla conoscenza tipologica. La guida grafica
rappresenta la caratterizzazione della risorsa, non la gerarchia di
definizione dei tipi; quest'ultima rimane disponibile per le interrogazioni
semantiche.

<!-- DDTA-STUDY-EXAMPLE-RESOURCE-TYPE view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/study#> .

ex:Link01 a ddta:CommunicationChannel ;
    ddta:hasSource ex:Source ;
    ddta:hasDestination ex:Destination ;
    ddta:hasResourceType ex:OpticalLink .

ex:Source a ddta:Resource .
ex:Destination a ddta:Resource .
ex:OpticalLink a ddta:ResourceType .
```

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    O_865d0c89d395a7["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#111827'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#111827'>Destination</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#111827'>ddta:Resource</span></div>"]
    O_c614b797020107("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#8870B5'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#8870B5'>Link01</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#8870B5'>ddta:CommunicationChannel</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasResourceType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>ex:OpticalLink</span></div>")
    O_deef45058aaebe["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#111827'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#111827'>Source</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#111827'>ddta:Resource</span></div>"]
    G_8761fa98789c98(["OUTPUT"])
    O_c614b797020107 --- G_8761fa98789c98 --> O_865d0c89d395a7
    G_045a23fb67d94a(["INPUT"])
    O_deef45058aaebe --- G_045a23fb67d94a --> O_c614b797020107
    classDef DDTA_C_1ae4e3c918ad fill:#F0EBFA,stroke:#8870B5,color:#8870B5,stroke-width:1.5px,rx:12px,ry:12px
    class G_045a23fb67d94a,G_8761fa98789c98,O_c614b797020107 DDTA_C_1ae4e3c918ad
    classDef DDTA_C_069d7d57acd8 fill:#FFFFFF,stroke:#111827,color:#111827,stroke-width:1.5px
    class O_865d0c89d395a7,O_deef45058aaebe DDTA_C_069d7d57acd8
    linkStyle 0,1 stroke:#8870B5,stroke-width:1.5px
    linkStyle 2,3 stroke:#8870B5,stroke-width:1.5px
```

<!-- /DDTA-STUDY-EXAMPLE -->

<a id="ddta-core-part-iv"></a>

## Parte IV — Esempi integrativi

<a id="ddta-core-16"></a>

### 19. Esempi integrativi del modello CORE

[Torna all’indice](#ddta-core-index)

Gli esempi seguenti sono istanze illustrative, **separate dai blocchi normativi `ddta-ontology`**. Non introducono nuove classi, proprietà o Shape. Le dichiarazioni Turtle degli esempi non confluiscono in `core.ttl`.

#### 19.1 Due processi per la stessa funzione

Una funzione `DigitRecognition` specifica una capacità di riconoscimento, indipendente dall'algoritmo adottato. Due processi distinti possono dichiarare di realizzarla, senza risultare per questo equivalenti o conformi.

<!-- DDTA-STUDY-EXAMPLE-INTEGRATED-01 view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/test#> .

ex:DigitRecognition a ddta:Function .
ex:CNNRecognitionProcess a ddta:Process ;
    ddta:realizesFunction ex:DigitRecognition .
ex:SVMRecognitionProcess a ddta:Process ;
    ddta:realizesFunction ex:DigitRecognition .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    O_bb8786a8cc7ef9("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>CNNRecognitionProcess</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:Process</span></div>")
    O_bfce6705e4c571("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>DigitRecognition</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span></div>")
    O_ae367fdbd14e30("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>SVMRecognitionProcess</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:Process</span></div>")
    G_e683c18e04c66b@{ img: "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIzMiIgaGVpZ2h0PSI0OCIgdmlld0JveD0iMCAwIDMyIDQ4IiBmaWxsPSJub25lIj48cGF0aCBkPSJNMTYgNDJWMTBNNiAyMCAxNiAxMGwxMCAxMCIgc3Ryb2tlPSIjN0I4Nzk0IiBzdHJva2Utd2lkdGg9IjMiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCIvPjwvc3ZnPg==", h: 27, constraint: "on" }
    G_308e1f6a2ed199(["realizesFunction"])
    O_bfce6705e4c571 --- G_308e1f6a2ed199 --- G_e683c18e04c66b --- O_bb8786a8cc7ef9
    G_7dee2f180d2e2f@{ img: "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIzMiIgaGVpZ2h0PSI0OCIgdmlld0JveD0iMCAwIDMyIDQ4IiBmaWxsPSJub25lIj48cGF0aCBkPSJNMTYgNDJWMTBNNiAyMCAxNiAxMGwxMCAxMCIgc3Ryb2tlPSIjN0I4Nzk0IiBzdHJva2Utd2lkdGg9IjMiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCIvPjwvc3ZnPg==", h: 27, constraint: "on" }
    G_cb7ec68faf9f45(["realizesFunction"])
    O_bfce6705e4c571 --- G_cb7ec68faf9f45 --- G_7dee2f180d2e2f --- O_ae367fdbd14e30
    classDef DDTA_C_db520d489522 fill:#F8FAFC,stroke:#7B8794,color:#7B8794,stroke-width:2px
    class O_ae367fdbd14e30,O_bb8786a8cc7ef9 DDTA_C_db520d489522
    classDef DDTA_C_1a97e3c85c24 fill:#FFFFFF,stroke:#374151,color:#374151,stroke-width:1.5px
    class O_bfce6705e4c571 DDTA_C_1a97e3c85c24
    classDef DDTA_C_f0a25d642bef fill:#FFFFFF,stroke:#7B8794,color:#7B8794,stroke-width:0.5px
    class G_308e1f6a2ed199,G_cb7ec68faf9f45 DDTA_C_f0a25d642bef
    classDef DDTA_C_dd44c4d967c8 fill:transparent,stroke:transparent,stroke-width:0px
    class G_7dee2f180d2e2f,G_e683c18e04c66b DDTA_C_dd44c4d967c8
```

<!-- /DDTA-STUDY-EXAMPLE -->

La comparazione tra i processi può riguardare accuratezza, prestazioni, robustezza o superfici di attacco, ma tali caratteristiche non vengono dedotte dalla sola relazione `realizesFunction`.

#### 19.2 Due canali direzionali e attraversamento dei confini

Un sistema definisce due confini logici. `EndpointA` e `StoreA` appartengono al primo; `EndpointB` e `StoreB` al secondo. Due canali collegano esclusivamente gli endpoint in direzioni opposte; i contratti, quando presenti, appartengono alle rispettive `CommunicationFunction`, non ai canali.

<!-- DDTA-STUDY-EXAMPLE-INTEGRATED-02 view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/test#> .

ex:ExampleSystem a ddta:System ;
    ddta:hasPrimaryFunction ex:RequestCommunication ;
    ddta:hasBoundary ex:BoundaryA, ex:BoundaryB .
ex:BoundaryA a ddta:Boundary ; ddta:encloses ex:StoreA, ex:EndpointA .
ex:BoundaryB a ddta:Boundary ; ddta:encloses ex:StoreB, ex:EndpointB .
ex:StoreA a ddta:Store .
ex:StoreB a ddta:Store .
ex:RequestCommunication a ddta:CommunicationFunction ;
    ddta:usesChannelForOutput ex:ChannelAB .
ex:ResponseCommunication a ddta:CommunicationFunction ;
    ddta:usesChannelForOutput ex:ChannelBA .
ex:ChannelAB a ddta:CommunicationChannel ;
    ddta:hasSource ex:EndpointA ; ddta:hasDestination ex:EndpointB .
ex:ChannelBA a ddta:CommunicationChannel ;
    ddta:hasSource ex:EndpointB ; ddta:hasDestination ex:EndpointA .
ex:EndpointA a ddta:Resource .
ex:EndpointB a ddta:Resource .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_f9139dac044984["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNCODVDNUMiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xNCAyLjggMjMgNnY3LjdjMCA1LjUtNC4xIDkuNS05IDExLjUtNC45LTItOS02LTktMTEuNVY2bDktMy4yWiIvPjxwYXRoIGQ9Ik0xMCAxNGg4TTE0IDEwdjgiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#B85C5C'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#B85C5C'>BoundaryA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#B85C5C'>ddta:Boundary</span></div>"]
        direction TB
        subgraph O_e65e3d77ef2d6e["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#2563EB'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#2563EB'>ExampleSystem</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#2563EB'>ddta:System</span></div>"]
            direction LR
            subgraph G_ef25f1c8728738["Primary Functions"]
                direction LR
                O_f0e5a341fa4fec("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#8870B5'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#8870B5'>RequestCommunication</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#8870B5'>ddta:CommunicationFunction</span></div>")
            end
        end
        O_1b281604913311["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#111827'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#111827'>EndpointA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#111827'>ddta:Resource</span></div>"]
        O_9d1c818e7e87c9("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>StoreA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>")
    end
    subgraph O_feb126670acb2f["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNCODVDNUMiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xNCAyLjggMjMgNnY3LjdjMCA1LjUtNC4xIDkuNS05IDExLjUtNC45LTItOS02LTktMTEuNVY2bDktMy4yWiIvPjxwYXRoIGQ9Ik0xMCAxNGg4TTE0IDEwdjgiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#B85C5C'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#B85C5C'>BoundaryB</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#B85C5C'>ddta:Boundary</span></div>"]
        direction TB
        subgraph O_9acdf446b9f170["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#2563EB'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#2563EB'>ExampleSystem</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#2563EB'>ddta:System</span></div>"]
            direction LR
            subgraph G_46ba7d3eff4654["Primary Functions"]
                direction LR
                O_d66eb9a6ea7a83("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#8870B5'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#8870B5'>RequestCommunication</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#8870B5'>ddta:CommunicationFunction</span></div>")
            end
        end
        O_72cec31e8cb803["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#111827'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#111827'>EndpointB</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#111827'>ddta:Resource</span></div>"]
        O_9262042f081618("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>StoreB</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>")
    end
    O_b786adfceeaf84("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#8870B5'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#8870B5'>ChannelAB</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#8870B5'>ddta:CommunicationChannel</span></div>")
    O_16f168fbe684ff("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#8870B5'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#8870B5'>ChannelBA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#8870B5'>ddta:CommunicationChannel</span></div>")
    O_d804fe307f4cad("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#8870B5'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#8870B5'>ResponseCommunication</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#8870B5'>ddta:CommunicationFunction</span></div>")
    G_721ea1f929d2ad(["OUTPUT"])
    O_b786adfceeaf84 --- G_721ea1f929d2ad --> O_72cec31e8cb803
    G_8d7a504d614e16(["OUTPUT"])
    O_16f168fbe684ff --- G_8d7a504d614e16 --> O_1b281604913311
    G_610ed712eaedee(["INPUT"])
    O_1b281604913311 --- G_610ed712eaedee --> O_b786adfceeaf84
    G_d7222961ea3d76(["INPUT"])
    O_72cec31e8cb803 --- G_d7222961ea3d76 --> O_16f168fbe684ff
    G_ea2be3918de63c(["usesChannelForOutput"])
    O_d66eb9a6ea7a83 --- G_ea2be3918de63c --> O_b786adfceeaf84
    G_47c19554d9a3eb(["usesChannelForOutput"])
    O_d804fe307f4cad --- G_47c19554d9a3eb --> O_16f168fbe684ff
    classDef DDTA_C_ec3c1934ce4a fill:#E8F1FF,stroke:#2563EB,color:#2563EB,stroke-width:1.5px
    class O_9acdf446b9f170,O_e65e3d77ef2d6e DDTA_C_ec3c1934ce4a
    classDef DDTA_C_764b3983e628 fill:#E8F1FF,stroke:#2563EB,color:#2563EB,stroke-width:1.5px,stroke-dasharray:5 4
    class G_46ba7d3eff4654,G_ef25f1c8728738 DDTA_C_764b3983e628
    classDef DDTA_C_7a452e043c60 fill:#F0EBFA,stroke:#8870B5,color:#8870B5,stroke-width:1.5px
    class G_47c19554d9a3eb,G_ea2be3918de63c DDTA_C_7a452e043c60
    classDef DDTA_C_1ae4e3c918ad fill:#F0EBFA,stroke:#8870B5,color:#8870B5,stroke-width:1.5px,rx:12px,ry:12px
    class G_610ed712eaedee,G_721ea1f929d2ad,G_8d7a504d614e16,G_d7222961ea3d76,O_16f168fbe684ff,O_b786adfceeaf84 DDTA_C_1ae4e3c918ad
    classDef DDTA_C_2c6e0269ee60 fill:#F1F5F9,stroke:#64748B,color:#64748B,stroke-width:1.5px
    class O_9262042f081618,O_9d1c818e7e87c9 DDTA_C_2c6e0269ee60
    classDef DDTA_C_069d7d57acd8 fill:#FFFFFF,stroke:#111827,color:#111827,stroke-width:1.5px
    class O_1b281604913311,O_72cec31e8cb803 DDTA_C_069d7d57acd8
    classDef DDTA_C_8f7a37e1c601 fill:#FFFFFF,stroke:#8870B5,color:#8870B5,stroke-width:2px,rx:14px,ry:14px
    class O_d66eb9a6ea7a83,O_d804fe307f4cad,O_f0e5a341fa4fec DDTA_C_8f7a37e1c601
    classDef DDTA_C_14ee534bd087 fill:#FFFFFF,stroke:#B85C5C,color:#B85C5C,stroke-width:2px,stroke-dasharray:5 4,rx:12px,ry:12px
    class O_f9139dac044984,O_feb126670acb2f DDTA_C_14ee534bd087
    linkStyle 0,1 stroke:#8870B5,stroke-width:1.5px
    linkStyle 2,3 stroke:#8870B5,stroke-width:1.5px
    linkStyle 4,5 stroke:#8870B5,stroke-width:1.5px
    linkStyle 6,7 stroke:#8870B5,stroke-width:1.5px
    linkStyle 8,9 stroke:#8870B5,stroke-width:2px
    linkStyle 10,11 stroke:#8870B5,stroke-width:2px
```

<!-- /DDTA-STUDY-EXAMPLE -->

Entrambi i canali soddisfano i vincoli di sorgente e destinazione. Le funzioni `RequestCommunication` e `ResponseCommunication` dichiarano un ruolo OUTPUT sui rispettivi canali, senza introdurre funzioni riceventi non documentate. Il sistema soddisfa il vincolo relativo alla funzione primaria. L'analisi di attraversamento applica le regole di appartenenza della scheda 11 a ciascun Boundary, senza attribuire automaticamente proprietà di sicurezza.

#### 19.3 Due organizzazioni operative compatibili con la stessa precedenza funzionale

La funzione `ImagePreparation` richiede che il ritaglio e la conversione in scala di grigi precedano la vettorizzazione, ma non impone un ordine reciproco tra le prime due sottofunzioni.

Un processo può prevedere l'ordine `ImageCroppingStep → GrayscaleConversionStep → ImageVectorizationStep`; un altro può prevedere `GrayscaleConversionStep → ImageCroppingStep → ImageVectorizationStep`. Le due successioni illustrate non dimostrano da sole la conformità completa: è necessario verificare che i rispettivi Step realizzino effettivamente il comportamento richiesto.

<!-- DDTA-STUDY-EXAMPLE-INTEGRATED-03 view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/study#> .
ex:ImagePreparation a ddta:Function .
ex:ProcessA a ddta:Process ; ddta:realizesFunction ex:ImagePreparation ; ddta:hasStep ex:ACropping, ex:AGrayscale, ex:AVectorization .
ex:ACropping a ddta:ProcessStep ; ddta:hasNextStep ex:AGrayscale .
ex:AGrayscale a ddta:ProcessStep ; ddta:hasNextStep ex:AVectorization .
ex:AVectorization a ddta:ProcessStep .
ex:ProcessB a ddta:Process ; ddta:realizesFunction ex:ImagePreparation ; ddta:hasStep ex:BGrayscale, ex:BCropping, ex:BVectorization .
ex:BGrayscale a ddta:ProcessStep ; ddta:hasNextStep ex:BCropping .
ex:BCropping a ddta:ProcessStep ; ddta:hasNextStep ex:BVectorization .
ex:BVectorization a ddta:ProcessStep .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    O_3351e162807988("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>ImagePreparation</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span></div>")
    subgraph O_7fad19af671dcf["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>ProcessA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:Process</span></div>"]
        direction LR
        O_635723257e35f9["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>ACropping</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:ProcessStep</span></div>"]
        O_cd97d938bda2cc["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>AGrayscale</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:ProcessStep</span></div>"]
        O_0b21c1b262e674["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>AVectorization</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:ProcessStep</span></div>"]
    G_798bf1a0ebba58(["hasNextStep"])
    O_635723257e35f9 --- G_798bf1a0ebba58 --> O_cd97d938bda2cc
    G_80a11df3cfa50e(["hasNextStep"])
    O_cd97d938bda2cc --- G_80a11df3cfa50e --> O_0b21c1b262e674
    end
    subgraph O_98076b024d53f2["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>ProcessB</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:Process</span></div>"]
        direction LR
        O_fbb6e8621c5076["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>BCropping</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:ProcessStep</span></div>"]
        O_96a57b06644b55["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>BGrayscale</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:ProcessStep</span></div>"]
        O_034020b76e314e["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>BVectorization</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:ProcessStep</span></div>"]
    G_6bd7890141589f(["hasNextStep"])
    O_fbb6e8621c5076 --- G_6bd7890141589f --> O_034020b76e314e
    G_bf7142f33c5f28(["hasNextStep"])
    O_96a57b06644b55 --- G_bf7142f33c5f28 --> O_fbb6e8621c5076
    end
    G_b557b219adcc09@{ img: "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIzMiIgaGVpZ2h0PSI0OCIgdmlld0JveD0iMCAwIDMyIDQ4IiBmaWxsPSJub25lIj48cGF0aCBkPSJNMTYgNDJWMTBNNiAyMCAxNiAxMGwxMCAxMCIgc3Ryb2tlPSIjN0I4Nzk0IiBzdHJva2Utd2lkdGg9IjMiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCIvPjwvc3ZnPg==", h: 27, constraint: "on" }
    G_402a79c97581fa(["realizesFunction"])
    O_3351e162807988 --- G_402a79c97581fa --- G_b557b219adcc09 --- O_7fad19af671dcf
    G_3ef707945e933b@{ img: "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIzMiIgaGVpZ2h0PSI0OCIgdmlld0JveD0iMCAwIDMyIDQ4IiBmaWxsPSJub25lIj48cGF0aCBkPSJNMTYgNDJWMTBNNiAyMCAxNiAxMGwxMCAxMCIgc3Ryb2tlPSIjN0I4Nzk0IiBzdHJva2Utd2lkdGg9IjMiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCIvPjwvc3ZnPg==", h: 27, constraint: "on" }
    G_e4fc8efed87b8c(["realizesFunction"])
    O_3351e162807988 --- G_e4fc8efed87b8c --- G_3ef707945e933b --- O_98076b024d53f2
    classDef DDTA_C_a6bdc037a9c8 fill:#F8FAFC,stroke:#7B8794,color:#7B8794,stroke-width:2px,rx:8px,ry:8px
    class O_7fad19af671dcf,O_98076b024d53f2 DDTA_C_a6bdc037a9c8
    classDef DDTA_C_1a97e3c85c24 fill:#FFFFFF,stroke:#374151,color:#374151,stroke-width:1.5px
    class O_3351e162807988 DDTA_C_1a97e3c85c24
    classDef DDTA_C_c5903718b18b fill:#FFFFFF,stroke:#7B8794,color:#7B8794,rx:12px,ry:12px
    class G_6bd7890141589f,G_798bf1a0ebba58,G_80a11df3cfa50e,G_bf7142f33c5f28 DDTA_C_c5903718b18b
    classDef DDTA_C_f0a25d642bef fill:#FFFFFF,stroke:#7B8794,color:#7B8794,stroke-width:0.5px
    class G_402a79c97581fa,G_e4fc8efed87b8c DDTA_C_f0a25d642bef
    classDef DDTA_C_a6141e99742b fill:#FFFFFF,stroke:#7B8794,color:#7B8794,stroke-width:1.5px,stroke-dasharray:5 4
    class O_034020b76e314e,O_0b21c1b262e674,O_635723257e35f9,O_96a57b06644b55,O_cd97d938bda2cc,O_fbb6e8621c5076 DDTA_C_a6141e99742b
    classDef DDTA_C_dd44c4d967c8 fill:transparent,stroke:transparent,stroke-width:0px
    class G_3ef707945e933b,G_b557b219adcc09 DDTA_C_dd44c4d967c8
    linkStyle 0,1 stroke:#7B8794,stroke-width:1.5px
    linkStyle 2,3 stroke:#7B8794,stroke-width:1.5px
    linkStyle 4,5 stroke:#7B8794,stroke-width:1.5px
    linkStyle 6,7 stroke:#7B8794,stroke-width:1.5px
```

<!-- /DDTA-STUDY-EXAMPLE -->

#### 19.4 Limiti del flusso nel CORE

Il CORE può dichiarare `StepA hasNextStep StepB` e `StepA hasNextStep StepC`. **Questi due archi non specificano se B e C siano alternativi o concorrenti.** Non specificano neppure guardie, condizioni di attivazione o attesa del completamento di tutti i rami.

Questi aspetti appartengono a una possibile ontologia specializzata dei processi, capace di aggiungere informazioni agli stessi individui di `Process` e `ProcessStep`. La mancanza di tale semantica nel CORE non deve essere nascosta attribuendo a `hasNextStep` un significato che non possiede.

<a id="ddta-core-17"></a>

### 20. Esempi di estensione e analisi di sicurezza

[Torna all’indice](#ddta-core-index)

CORE, PROCESS e DATA costituiscono il nucleo fondante di DDTA: rispettivamente struttura logico-funzionale, organizzazione operativa e gestione delle informazioni. PROCESS e DATA sono moduli distinti che riutilizzano CORE. Il contributo metodologico non consiste nella copertura esaustiva dei domini tecnologici, ma nella definizione di una base comune e di modalità uniformi di estensione. CRYPTOGRAPHY costituisce il caso sperimentale concreto; gli altri domini in questa sezione sono esempi non normativi di progettazione e utilizzo, non attività previste dalla tesi.

#### 20.1 Scenario relativo alla funzione: manipolazione dell'input

Per `DigitRecognition`, uno scenario ipotetico è la perturbazione intenzionale dell'immagine di ingresso. Due processi realizzativi possono mostrare comportamenti differenti in prove comparabili. Il CORE descrive la funzione e i processi; non possiede classi per esprimere risultati di valutazione, metriche, evidenze o vulnerabilità accertate. Questi elementi possono appartenere a un'ontologia Security.

La condivisione della stessa funzione non garantisce prestazioni o sicurezza equivalenti. Una valutazione è significativa soltanto in relazione a uno scenario, a condizioni di prova e a una specifica realizzazione.

#### 20.2 Scenario introdotto dal processo: gradienti condivisi

Una funzione `ModelTraining` può essere realizzata mediante un processo di addestramento centralizzato oppure mediante un processo federato. Se il secondo rende osservabili aggiornamenti o gradienti a soggetti potenzialmente non fidati, introduce una superficie di esposizione assente nel primo **nell'ipotesi descritta**.

<!-- DDTA-STUDY-EXAMPLE-EXTENSION-ML view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/study#> .
ex:ModelTraining a ddta:Function .
ex:CentralizedBatchTraining a ddta:Process ; ddta:realizesFunction ex:ModelTraining .
ex:FederatedTraining a ddta:Process ; ddta:realizesFunction ex:ModelTraining .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    O_f278cb1b4d87f1("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>CentralizedBatchTraining</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:Process</span></div>")
    O_a41388897dc631("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#7B8794'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#7B8794'>FederatedTraining</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#7B8794'>ddta:Process</span></div>")
    O_07efdfd198c742("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>ModelTraining</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span></div>")
    G_6de8584a01de19@{ img: "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIzMiIgaGVpZ2h0PSI0OCIgdmlld0JveD0iMCAwIDMyIDQ4IiBmaWxsPSJub25lIj48cGF0aCBkPSJNMTYgNDJWMTBNNiAyMCAxNiAxMGwxMCAxMCIgc3Ryb2tlPSIjN0I4Nzk0IiBzdHJva2Utd2lkdGg9IjMiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCIvPjwvc3ZnPg==", h: 27, constraint: "on" }
    G_e69ad54bed3392(["realizesFunction"])
    O_07efdfd198c742 --- G_e69ad54bed3392 --- G_6de8584a01de19 --- O_f278cb1b4d87f1
    G_03b2a0a444ae56@{ img: "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIzMiIgaGVpZ2h0PSI0OCIgdmlld0JveD0iMCAwIDMyIDQ4IiBmaWxsPSJub25lIj48cGF0aCBkPSJNMTYgNDJWMTBNNiAyMCAxNiAxMGwxMCAxMCIgc3Ryb2tlPSIjN0I4Nzk0IiBzdHJva2Utd2lkdGg9IjMiIHN0cm9rZS1saW5lY2FwPSJyb3VuZCIgc3Ryb2tlLWxpbmVqb2luPSJyb3VuZCIvPjwvc3ZnPg==", h: 27, constraint: "on" }
    G_e692df46206771(["realizesFunction"])
    O_07efdfd198c742 --- G_e692df46206771 --- G_03b2a0a444ae56 --- O_a41388897dc631
    classDef DDTA_C_db520d489522 fill:#F8FAFC,stroke:#7B8794,color:#7B8794,stroke-width:2px
    class O_a41388897dc631,O_f278cb1b4d87f1 DDTA_C_db520d489522
    classDef DDTA_C_1a97e3c85c24 fill:#FFFFFF,stroke:#374151,color:#374151,stroke-width:1.5px
    class O_07efdfd198c742 DDTA_C_1a97e3c85c24
    classDef DDTA_C_f0a25d642bef fill:#FFFFFF,stroke:#7B8794,color:#7B8794,stroke-width:0.5px
    class G_e692df46206771,G_e69ad54bed3392 DDTA_C_f0a25d642bef
    classDef DDTA_C_dd44c4d967c8 fill:transparent,stroke:transparent,stroke-width:0px
    class G_03b2a0a444ae56,G_6de8584a01de19 DDTA_C_dd44c4d967c8
```

<!-- /DDTA-STUDY-EXAMPLE -->

La figura documenta esclusivamente le due realizzazioni. L’esposizione dei gradienti è un’ipotesi discussa nel testo, non una tripla del grafo.

Ciò non prova una vulnerabilità del processo federato né l'assenza di altre minacce nel processo centralizzato. L'applicabilità dello scenario dipende dalla presenza del canale e dalle capacità dell'avversario; l'effettiva vulnerabilità richiede analisi distinta. Nessuna proprietà di attacco viene aggiunta al CORE da questo esempio.

#### 20.3 Esempio di estensione: controllo degli accessi e confini annidati

L'esempio illustra come una specializzazione del nucleo fondante (CORE, PROCESS e DATA) possa riutilizzarne le identità senza modificare la semantica dei costrutti generali. Ha finalità esclusivamente illustrativa e non definisce un modulo normativo.

Si consideri un sistema che conserva dati applicativi in `ApplicationStore` e chiavi crittografiche in `KeyStore`. Il confine `KeyBoundary` è direttamente racchiuso in `ApplicationBoundary`, mentre le due risorse sono dichiarate nei rispettivi confini.

<!-- DDTA-STUDY-EXAMPLE-EXTENSION-BOUNDARY view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/test#> .

ex:ApplicationSystem a ddta:System ;
    ddta:hasPrimaryFunction ex:ManageApplicationData ;
    ddta:hasBoundary ex:ApplicationBoundary, ex:KeyBoundary .
ex:ManageApplicationData a ddta:Function .
ex:ApplicationBoundary a ddta:Boundary ;
    ddta:encloses ex:ApplicationStore, ex:KeyBoundary .
ex:KeyBoundary a ddta:Boundary ;
    ddta:encloses ex:KeyStore .
ex:ApplicationStore a ddta:Store .
ex:KeyStore a ddta:Store .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_739099e5e854c7["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNCODVDNUMiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xNCAyLjggMjMgNnY3LjdjMCA1LjUtNC4xIDkuNS05IDExLjUtNC45LTItOS02LTktMTEuNVY2bDktMy4yWiIvPjxwYXRoIGQ9Ik0xMCAxNGg4TTE0IDEwdjgiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#B85C5C'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#B85C5C'>ApplicationBoundary</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#B85C5C'>ddta:Boundary</span></div>"]
        direction TB
        subgraph O_140000c9ed355f["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#2563EB'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#2563EB'>ApplicationSystem</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#2563EB'>ddta:System</span></div>"]
            direction LR
            subgraph G_6828a85d4bb687["Primary Functions"]
                direction LR
                O_59ddce7768ea10("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>ManageApplicationData</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span></div>")
            end
        end
        O_a99dfbf36b8069("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>ApplicationStore</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>")
        subgraph O_a1dfb486aadddb["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNCODVDNUMiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik0xNCAyLjggMjMgNnY3LjdjMCA1LjUtNC4xIDkuNS05IDExLjUtNC45LTItOS02LTktMTEuNVY2bDktMy4yWiIvPjxwYXRoIGQ9Ik0xMCAxNGg4TTE0IDEwdjgiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#B85C5C'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#B85C5C'>KeyBoundary</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#B85C5C'>ddta:Boundary</span></div>"]
            direction TB
            subgraph O_2eda9348ead7e8["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#2563EB'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#2563EB'>ApplicationSystem</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#2563EB'>ddta:System</span></div>"]
                direction LR
                subgraph G_6a737a34981ab3["Primary Functions"]
                    direction LR
                    O_0d3e5cb8b80a46("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>ManageApplicationData</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span></div>")
                end
            end
            O_280689d27feabc("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#64748B'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#64748B'>KeyStore</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#64748B'>ddta:Store</span></div>")
        end
    end
    classDef DDTA_C_ec3c1934ce4a fill:#E8F1FF,stroke:#2563EB,color:#2563EB,stroke-width:1.5px
    class O_140000c9ed355f,O_2eda9348ead7e8 DDTA_C_ec3c1934ce4a
    classDef DDTA_C_764b3983e628 fill:#E8F1FF,stroke:#2563EB,color:#2563EB,stroke-width:1.5px,stroke-dasharray:5 4
    class G_6828a85d4bb687,G_6a737a34981ab3 DDTA_C_764b3983e628
    classDef DDTA_C_2c6e0269ee60 fill:#F1F5F9,stroke:#64748B,color:#64748B,stroke-width:1.5px
    class O_280689d27feabc,O_a99dfbf36b8069 DDTA_C_2c6e0269ee60
    classDef DDTA_C_1a97e3c85c24 fill:#FFFFFF,stroke:#374151,color:#374151,stroke-width:1.5px
    class O_0d3e5cb8b80a46,O_59ddce7768ea10 DDTA_C_1a97e3c85c24
    classDef DDTA_C_14ee534bd087 fill:#FFFFFF,stroke:#B85C5C,color:#B85C5C,stroke-width:2px,stroke-dasharray:5 4,rx:12px,ry:12px
    class O_739099e5e854c7,O_a1dfb486aadddb DDTA_C_14ee534bd087
```

<!-- /DDTA-STUDY-EXAMPLE -->

Per l'analisi del contenimento, `KeyStore` è raggiungibile da `ApplicationBoundary` attraverso `KeyBoundary`; ciò non costituisce una dichiarazione diretta `ApplicationBoundary encloses KeyStore` e non implica alcuna autorizzazione.

Una specializzazione per il controllo degli accessi può introdurre concetti propri, quali utente, gruppo, ruolo e politica di accesso. Le associazioni specialistiche possono riferirsi ai Boundary e alle risorse CORE esistenti, oppure agli elementi funzionali, operativi e informativi del nucleo fondante, secondo la semantica della politica. Non è necessario duplicare le identità o aggiungere tali concetti al CORE.

| Elemento specialistico illustrativo | Collegamento al nucleo fondante |
|---|---|
| Utente appartenente al gruppo Operatori | Identità e appartenenza definite nella specializzazione |
| Ruolo ApplicationReader assegnato al gruppo | Ruolo definito nella specializzazione |
| Politica di lettura dei dati applicativi | Riferimento a ApplicationBoundary e ApplicationStore, con operazione di lettura |
| Politica distinta per la gestione delle chiavi | Riferimento a KeyBoundary e KeyStore, con operazioni e condizioni proprie |

Il ruolo ApplicationReader può essere autorizzato alla lettura di ApplicationStore senza essere autorizzato a leggere KeyStore. Il fatto che KeyBoundary sia annidato in ApplicationBoundary non estende automaticamente la politica al confine interno. La mancanza di una dichiarazione di autorizzazione non equivale, nella semantica aperta del CORE, a un divieto esplicito; eventuali regole di ereditarietà, diniego o completezza devono essere definite dalla specializzazione.

Questo esempio evidenzia lo stesso principio di estensione utilizzato dalle caratterizzazioni semantiche delle schede 16–18: la conoscenza specifica del dominio utilizza punti di collegamento generali, lasciando indipendente il nucleo fondante. Il CORE rappresenta la struttura logica, non l'effettiva applicazione o efficacia delle politiche di accesso.

#### 20.4 Esempio di estensione: comunicazione e infrastrutture di rete

La comunicazione è una responsabilità fondamentale dei sistemi, in particolare di quelli distribuiti. CORE mantiene `CommunicationFunction` come specializzazione strutturale di `Function`, con proprie relazioni di utilizzo dei canali, e `CommunicationChannel` come specializzazione di `Resource`. Le responsabilità logiche e i contratti non dipendono necessariamente dalla tecnologia di rete impiegata.

Un modulo specialistico di rete può estendere separatamente funzioni e canali e descrivere apparati intermedi, interfacce, topologia e protocolli. Un apparato può essere modellato come sistema quando interessano le sue capacità oppure come risorsa quando interessa la sua disponibilità nel contesto operativo; non si assume automaticamente equivalenza fra queste prospettive.

<!-- DDTA-STUDY-EXAMPLE-EXTENSION-NETWORK view=association -->

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <https://example.org/ddta/study#> .
ex:RequestChannel a ddta:CommunicationChannel ; ddta:hasSource ex:ClientEndpoint ; ddta:hasDestination ex:ServerEndpoint .
ex:ClientEndpoint a ddta:Resource .
ex:ServerEndpoint a ddta:Resource .
ex:SendRequest a ddta:CommunicationFunction ; ddta:usesChannelForOutput ex:RequestChannel .
ex:ReceiveRequest a ddta:CommunicationFunction ; ddta:usesChannelForInput ex:RequestChannel .
```

**Mermaid generato dal Visualization Tool.**

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    O_1c224d78dd6859["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#111827'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#111827'>ClientEndpoint</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#111827'>ddta:Resource</span></div>"]
    O_837a4a14f9a486("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#8870B5'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#8870B5'>ReceiveRequest</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#8870B5'>ddta:CommunicationFunction</span></div>")
    O_f31b819dbe282b("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#8870B5'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#8870B5'>RequestChannel</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#8870B5'>ddta:CommunicationChannel</span></div>")
    O_774bfb74d81600("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#8870B5'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#8870B5'>SendRequest</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#8870B5'>ddta:CommunicationFunction</span></div>")
    O_8b0e6c648d6562["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#111827'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#111827'>ServerEndpoint</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#111827'>ddta:Resource</span></div>"]
    G_57f1af296194a3(["OUTPUT"])
    O_f31b819dbe282b --- G_57f1af296194a3 --> O_8b0e6c648d6562
    G_23cb2f7b5cb4f6(["INPUT"])
    O_1c224d78dd6859 --- G_23cb2f7b5cb4f6 --> O_f31b819dbe282b
    G_0e6c5476ae9432(["usesChannelForInput"])
    O_837a4a14f9a486 --- G_0e6c5476ae9432 --> O_f31b819dbe282b
    G_927181de6a7313(["usesChannelForOutput"])
    O_774bfb74d81600 --- G_927181de6a7313 --> O_f31b819dbe282b
    classDef DDTA_C_7a452e043c60 fill:#F0EBFA,stroke:#8870B5,color:#8870B5,stroke-width:1.5px
    class G_0e6c5476ae9432,G_927181de6a7313 DDTA_C_7a452e043c60
    classDef DDTA_C_1ae4e3c918ad fill:#F0EBFA,stroke:#8870B5,color:#8870B5,stroke-width:1.5px,rx:12px,ry:12px
    class G_23cb2f7b5cb4f6,G_57f1af296194a3,O_f31b819dbe282b DDTA_C_1ae4e3c918ad
    classDef DDTA_C_069d7d57acd8 fill:#FFFFFF,stroke:#111827,color:#111827,stroke-width:1.5px
    class O_1c224d78dd6859,O_8b0e6c648d6562 DDTA_C_069d7d57acd8
    classDef DDTA_C_8f7a37e1c601 fill:#FFFFFF,stroke:#8870B5,color:#8870B5,stroke-width:2px,rx:14px,ry:14px
    class O_774bfb74d81600,O_837a4a14f9a486 DDTA_C_8f7a37e1c601
    linkStyle 0,1 stroke:#8870B5,stroke-width:1.5px
    linkStyle 2,3 stroke:#8870B5,stroke-width:1.5px
    linkStyle 4,5 stroke:#8870B5,stroke-width:2px
    linkStyle 6,7 stroke:#8870B5,stroke-width:2px
```

<!-- /DDTA-STUDY-EXAMPLE -->

Proiezione CORE del canale logico. Il successivo frammento specialistico introduce dettagli che non appartengono alle regole grafiche CORE.

Il percorso di rete è conoscenza aggiuntiva, non inferibile dalla sola dichiarazione del canale. L'identità del canale logico può essere mantenuta al variare della realizzazione tecnica se ne rimangono invariati significato e requisiti.

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix network: <https://example.org/network#> .
@prefix ex: <https://example.org/ddta/test#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

network:TCPChannel rdfs:subClassOf ddta:CommunicationChannel .
network:Routing a ddta:FunctionType .
ex:RequestChannel a ddta:CommunicationChannel, network:TCPChannel ;
    ddta:hasSource ex:ClientEndpoint ;
    ddta:hasDestination ex:ServerEndpoint .
ex:ClientEndpoint a ddta:Resource .
ex:ServerEndpoint a ddta:Resource .
ex:SendRequest a ddta:CommunicationFunction ;
    ddta:usesChannelForOutput ex:RequestChannel .
ex:ReceiveRequest a ddta:CommunicationFunction ;
    ddta:usesChannelForInput ex:RequestChannel .
ex:RoutePacket a ddta:CommunicationFunction ;
    ddta:hasFunctionType network:Routing .
```

I termini `network:` sono esclusivamente illustrativi. Non viene definita un'ontologia NETWORK normativa. Un eventuale dettaglio di rete potrebbe essere combinato con le caratterizzazioni crittografiche del contenuto senza duplicare le identità CORE. La cifratura dichiarata non prova da sola la sicurezza della rete, né la topologia prova l'effettivo percorso durante un'esecuzione.

#### 20.5 Meccanismi uniformi e criteri di progettazione delle estensioni

| Meccanismo | Criterio di utilizzo |
|---|---|
| `rdfs:subClassOf` | Specializzare una categoria strutturale quando esistono responsabilità, relazioni o vincoli propri. |
| `rdfs:subPropertyOf` | Precisare una relazione preservando la semantica della relazione generale. |
| `FunctionType`, `ContentType`, `ResourceType` | Introdurre individui di vocabolari specialistici per caratterizzare le entità, senza moltiplicarne le classi. |
| Associazioni semantiche | Utilizzare punti generali come `specializesFunctionType`, `specializesContentType`, `specializesResourceType`, i contratti di riferimento e `isInverseFunctionOf` per dichiarare conoscenza specialistica. |
| Reasoning | Separare i fatti dichiarati, i fatti derivati e le evidenze; riutilizzare regole generali quando la semantica lo consente. |
| SHACL | Dichiarare controlli documentali distinti dagli assiomi OWL, specificando il grafo e la fase di validazione. |
| Visualizzazione | Dichiarare le convenzioni nelle guide grafiche YAML e le risorse associate, evitando comportamenti specifici del dominio nel motore generale. |

Le estensioni importano i soli moduli necessari, riutilizzano le identità esistenti e non alterano la semantica del nucleo fondante. Possono aggiungere relazioni e classi proprie quando richiesto dal dominio. L'analogia con le classi astratte della programmazione riguarda l'organizzazione dei punti di estensione, non introduce un divieto OWL di istanziare le classi generali. Non tutti i meccanismi sono necessari per ogni estensione.

CRYPTOGRAPHY esemplifica la caratterizzazione di funzioni e contenuti e le associazioni fra tipi (sezioni 16–18). L'esempio dei confini annidati mostra il riutilizzo di identità strutturali da parte di una politica specialistica. L'esempio di rete mostra come dettagliare separatamente funzioni e risorse comunicative. Le conoscenze possono essere combinate sulle medesime identità senza imporre dipendenze fra specializzazioni indipendenti. Questi esempi esprimono possibilità progettuali, non una promessa di implementazione o di validazione sperimentale di tutti i meccanismi.

#### 20.6 Pattern dichiarativi del nucleo fondante e delle estensioni

CORE, PROCESS e DATA costituiscono insieme il nucleo fondante DDTA. I pattern generici possono utilizzare uno o più di questi moduli e sono organizzabili per categoria di analisi in documenti Markdown autonomi sotto `ontologies/patterns/`, non come quarta ontologia. Le categorie illustrative comprendono funzioni, comunicazioni, flussi informativi, processi, memorizzazione e confini. I pattern specialistici risiedono nei moduli pertinenti e possono riutilizzare quelli generici. La composizione richiede associazioni esplicite delle variabili condivise.

Un pattern riconosce una struttura documentata; una regola di analisi valuta condizioni ulteriori. SPARQL permette la ricerca di strutture, SHACL la validazione di vincoli; il riconoscimento non costituisce di per sé una violazione. Il motore deve essere indipendente dal dominio: query, contratti e condizioni specialistiche risiedono nei documenti, non in rami di codice dedicati. L'assenza di evidenza non prova l'assenza di una protezione.

Esempio illustrativo: Diffie-Hellman può combinare scambio tra sistemi, trasformazioni informative, successioni operative e memorizzazione dei valori mediante CORE, PROCESS e DATA; CRYPTOGRAPHY fornisce caratterizzazioni e requisiti specialistici. Il riconoscimento del protocollo è distinto dalla verifica dell'autenticazione dello scambio. Un'autenticazione non documentata segnala incompletezza, non prova una vulnerabilità effettiva. I pattern di ricerca non costituiscono nuovi assiomi del CORE.

<a id="ddta-core-part-v"></a>

## Parte V — Generazione ed interoperabilità

<a id="ddta-core-18"></a>

### 21. Generazione del vocabolario OWL/Turtle

[Torna all’indice](#ddta-core-index)

Le dichiarazioni normative `yaml ddta-ontology` di questo documento costituiscono la sorgente del vocabolario OWL/Turtle del CORE. Il tool `ontology_from_md.py` valida tali dichiarazioni e genera il file `core.ttl`.

I comandi seguenti si eseguono **dalla directory che contiene `ontology_from_md.py`**. Il percorso del Markdown sorgente e la directory di output sono parametri espliciti: non richiedono un albero di repository prestabilito.

**Validazione senza scrittura:**

```powershell
python .\ontology_from_md.py --source "<percorso-DDTA_CORE.md>" --validate-only
```

**Generazione del Turtle:**

```powershell
python .\ontology_from_md.py --source "<percorso-DDTA_CORE.md>" --generate --output-dir "<directory-di-output>"
```

**Confronto del Turtle già generato, senza sovrascriverlo:**

```powershell
python .\ontology_from_md.py --source "<percorso-DDTA_CORE.md>" --check --output-dir "<directory-di-output>"
```

Il file `core.ttl` viene scritto nella directory di output indicata. `--source` seleziona il documento esplicitamente; per generare più moduli o risolvere dipendenze dichiarate in altri documenti, il parametro può essere ripetuto. Il parser esporta esclusivamente le dichiarazioni normative, non gli esempi illustrativi, le query SPARQL o i diagrammi Mermaid. L'installazione delle dipendenze Python e l'organizzazione dei file del toolkit sono descritte nella relativa documentazione tecnica.


**Rigenerazione degli esempi grafici (dalla radice `tesiStabile`):**

```powershell
python .\tools\visualization-tool\scripts\regenerate_core_guide_from_embedded_ttl.py `
    --repo-root . `
    --guide .\ontologies\core\DDTA_CORE.md `
    --study-guide `
    --out-dir "$env:TEMP\DDTA_CORE_STUDY_CHECK" `
    --mode check
```

`check` confronta il Mermaid generato con quello incorporato e non modifica la guida. `preview` produce una copia candidata e il rapporto nella directory indicata. La guida grafica resta la sorgente esclusiva delle convenzioni.

**Esportazione dei vincoli SHACL nativi (dalla radice `tesiStabile`):**

```powershell
$env:PYTHONPATH = (Resolve-Path .\tools\shacl-tool).Path
# core.ttl: OWL generato dal comando Ontology Tool precedente.
python -B -m ddta_shacl export --source core=.\ontologies\core\DDTA_CORE.md --vocabulary core.ttl --output core.shacl.ttl
```

Per validare una documentazione RDF usare `python -B -m ddta_shacl validate --source core=.\ontologies\core\DDTA_CORE.md --vocabulary core.ttl --data system.ttl --output report.ttl`. Usare destinazioni nuove. Il verificatore non incorpora le shape nel vocabolario OWL. Il report RDF nativo conserva tutte le severità; il runtime condiviso usa pySHACL senza inferenza.
