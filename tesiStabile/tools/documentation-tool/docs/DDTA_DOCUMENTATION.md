# DDTA — Organizzazione della documentazione progettuale

Il documento definisce il metodo di organizzazione della documentazione
progettuale DDTA e i relativi contratti documentali. Descrive i principi
metodologici, le categorie di documento, le relazioni e il ruolo degli
strumenti che assistono l'autore nella costruzione e nella consultazione
della conoscenza progettuale.

La [specifica dei servizi di conformità e degli strumenti](#doc-conformita-documentale-e-strumenti)
precisa i comportamenti e i contratti di riferimento. Le informazioni
operative e le scelte implementative sono descritte rispettivamente nella
[guida d'uso](DDTA_DOCUMENTATION_USAGE.md) e nella
[guida interna](DDTA_DOCUMENTATION_INTERNALS.md). La forma del documento
segue lo [standard editoriale della documentazione DDTA](../../../DDTA_EDITORIAL_STANDARD.md).

<a id="doc-principi-generali-continuita-degli-esempi-e-percorso-di-lettura"></a>
<a id="24-continuità-degli-esempi-e-percorso-di-lettura"></a>

Per le finalità generali di DDTA e il percorso di consultazione, inclusa la
[continuità degli esempi](../../../DDTA_INTRODUCTION.md#introduzione-continuita-esempi),
si rimanda all’[introduzione al framework](../../../DDTA_INTRODUCTION.md).

## Indice navigabile

- [1. Motivazione](#doc-motivazione)
- [2. Principi generali](#doc-principi-generali)
  - [2.1 Progettazione progressiva e iterativa](#doc-principi-generali-progettazione-progressiva-e-iterativa)
  - [2.2 Testo discorsivo e rappresentazione formale](#doc-principi-generali-testo-discorsivo-e-rappresentazione-formale)
  - [2.3 Schede e fonte normativa unica](#doc-principi-generali-schede-e-fonte-normativa-unica)
- [3. Inquadramento del problema progettuale (Project Framing)](#doc-inquadramento-del-problema-progettuale-project-framing)
  - [3.1 Definizione e finalità](#doc-inquadramento-del-problema-progettuale-project-framing-definizione-e-finalita)
  - [3.2 Organizzazione e formato](#doc-inquadramento-del-problema-progettuale-project-framing-organizzazione-e-formato)
  - [3.3 Esempio progressivo — Plate Gate](#doc-inquadramento-del-problema-progettuale-project-framing-esempio-progressivo-plate-gate)
  - [3.4 Contratto documentale](#doc-inquadramento-del-problema-progettuale-project-framing-contratto-documentale)
- [4. Scheda — Macro Requirement (MR)](#doc-scheda-macro-requirement-mr)
  - [4.1 Definizione e finalità](#doc-scheda-macro-requirement-mr-definizione-e-finalita)
  - [4.2 Criteri di identificazione e granularità](#doc-scheda-macro-requirement-mr-criteri-di-identificazione-e-granularita)
  - [4.3 Indicatori di supporto](#doc-scheda-macro-requirement-mr-indicatori-di-supporto)
  - [4.4 Organizzazione gerarchica](#doc-scheda-macro-requirement-mr-organizzazione-gerarchica)
  - [4.5 Evoluzione e revisione della granularità](#doc-scheda-macro-requirement-mr-evoluzione-e-revisione-della-granularita)
  - [4.6 Esempio progressivo — Plate Gate](#doc-scheda-macro-requirement-mr-esempio-progressivo-plate-gate)
  - [4.7 Formato e contratto documentale](#doc-scheda-macro-requirement-mr-formato-e-contratto-documentale)
- [5. Scheda — Decision](#doc-scheda-decision)
  - [5.1 Definizione e finalità](#doc-scheda-decision-definizione-e-finalita)
  - [5.2 Criteri di identificazione e granularità](#doc-scheda-decision-criteri-di-identificazione-e-granularita)
  - [5.3 Organizzazione gerarchica ed evoluzione](#doc-scheda-decision-organizzazione-gerarchica-ed-evoluzione)
  - [5.4 Distinzione tra Decision funzionali e di sicurezza](#doc-scheda-decision-distinzione-tra-decision-funzionali-e-di-sicurezza)
  - [5.5 Decision determinate da vincoli](#doc-scheda-decision-decision-determinate-da-vincoli)
  - [5.6 Esempio progressivo — Plate Gate](#doc-scheda-decision-esempio-progressivo-plate-gate)
  - [5.7 Formato e contratto documentale](#doc-scheda-decision-formato-e-contratto-documentale)
- [6. Scheda — Functional Requirement (FR)](#doc-scheda-functional-requirement-fr)
  - [6.1 Definizione e finalità](#doc-scheda-functional-requirement-fr-definizione-e-finalita)
  - [6.2 Criteri di identificazione e granularità](#doc-scheda-functional-requirement-fr-criteri-di-identificazione-e-granularita)
  - [6.3 Organizzazione e tracciabilità](#doc-scheda-functional-requirement-fr-organizzazione-e-tracciabilita)
  - [6.4 Esempio progressivo — Plate Gate](#doc-scheda-functional-requirement-fr-esempio-progressivo-plate-gate)
  - [6.5 Formato e contratto documentale](#doc-scheda-functional-requirement-fr-formato-e-contratto-documentale)
- [7. Scheda — Specialized Requirement](#doc-scheda-specialized-requirement)
  - [7.1 Definizione e finalità](#doc-scheda-specialized-requirement-definizione-e-finalita)
  - [7.2 Security Requirement e Security Decision](#doc-scheda-specialized-requirement-security-requirement-e-security-decision)
  - [7.3 Organizzazione documentale](#doc-scheda-specialized-requirement-organizzazione-documentale)
  - [7.4 Esempio progressivo — Plate Gate](#doc-scheda-specialized-requirement-esempio-progressivo-plate-gate)
  - [7.5 Formato e contratto documentale](#doc-scheda-specialized-requirement-formato-e-contratto-documentale)
- [8. Gerarchie e relazioni trasversali](#doc-gerarchie-e-relazioni-trasversali)
  - [8.1 Grafo di organizzazione documentale](#doc-gerarchie-e-relazioni-trasversali-grafo-di-organizzazione-documentale)
  - [8.2 Collegamento automatico con la conoscenza progettuale](#doc-gerarchie-e-relazioni-trasversali-collegamento-automatico-con-la-conoscenza-progettuale)
  - [8.3 Esempio progressivo — contratto condiviso in Plate Gate](#doc-gerarchie-e-relazioni-trasversali-esempio-progressivo-contratto-condiviso-in-plate-gate)
  - [8.4 Relazione di appartenenza gerarchica — `parent`](#doc-gerarchie-e-relazioni-trasversali-relazione-di-appartenenza-gerarchica-parent)
  - [8.5 Relazione di dipendenza progettuale — `dependsOn`](#doc-gerarchie-e-relazioni-trasversali-relazione-di-dipendenza-progettuale-dependson)
  - [8.6 Modello documentale minimo](#doc-gerarchie-e-relazioni-trasversali-modello-documentale-minimo)
  - [8.7 Collegamenti derivati, coerenza e analisi di impatto](#doc-gerarchie-e-relazioni-trasversali-collegamenti-derivati-coerenza-e-analisi-di-impatto)
- [9. Identità ed evoluzione dei documenti](#doc-identita-ed-evoluzione-dei-documenti)
  - [9.1 Identificativi](#doc-identita-ed-evoluzione-dei-documenti-identificativi)
  - [9.2 Natura e selezione](#doc-identita-ed-evoluzione-dei-documenti-natura-e-selezione)
  - [9.3 Stato e revisione](#doc-identita-ed-evoluzione-dei-documenti-stato-e-revisione)
- [10. Formato Markdown, metadati e Turtle](#doc-formato-markdown-metadati-e-turtle)
  - [10.1 Contratto comune](#doc-formato-markdown-metadati-e-turtle-contratto-comune)
  - [10.2 Struttura Markdown](#doc-formato-markdown-metadati-e-turtle-struttura-markdown)
  - [10.3 Generazione e estensibilità](#doc-formato-markdown-metadati-e-turtle-generazione-e-estensibilita)
  - [10.4 Condizioni di verifica e tracciabilità](#doc-formato-markdown-metadati-e-turtle-condizioni-di-verifica-e-tracciabilita)
- [11. Composizione e selezione della conoscenza](#doc-composizione-e-selezione-della-conoscenza)
  - [11.1 Motivazione: frammentazione e carico cognitivo](#doc-composizione-e-selezione-della-conoscenza-motivazione-frammentazione-e-carico-cognitivo)
  - [11.2 Aggregazione documentale per la progettazione e la realizzazione](#doc-composizione-e-selezione-della-conoscenza-aggregazione-documentale-per-la-progettazione-e-la-realizzazione)
  - [11.3 Composizione RDF e proiezioni grafiche](#doc-composizione-e-selezione-della-conoscenza-composizione-rdf-e-proiezioni-grafiche)
  - [11.4 Distribuzione e consultazione della conoscenza ontologica](#doc-composizione-e-selezione-della-conoscenza-distribuzione-e-consultazione-della-conoscenza-ontologica)
  - [11.5 Requisiti per gli strumenti](#doc-composizione-e-selezione-della-conoscenza-requisiti-per-gli-strumenti)
- [12. Consolidamento dell'esempio progressivo](#doc-consolidamento-dell-esempio-progressivo)
  - [12.1 Organizzazione fisica](#doc-consolidamento-dell-esempio-progressivo-organizzazione-fisica)
  - [12.2 Esempio progressivo](#doc-consolidamento-dell-esempio-progressivo-esempio-progressivo)
- [13. Conformità documentale e strumenti](#doc-conformita-documentale-e-strumenti)
  - [13.1 Controlli di organizzazione documentale](#doc-conformita-documentale-e-strumenti-controlli-di-organizzazione-documentale)
  - [13.2 Assistenza all'editing e navigazione](#doc-conformita-documentale-e-strumenti-assistenza-all-editing-e-navigazione)
  - [13.3 Perimetro realizzativo](#doc-conformita-documentale-e-strumenti-perimetro-realizzativo)
  - [13.4 Acquisizione dei contratti normativi — Document Schema Loader](#doc-conformita-documentale-e-strumenti-acquisizione-dei-contratti-normativi-document-schema-loader)
  - [13.5 Acquisizione documentale e Document Index](#doc-conformita-documentale-e-strumenti-acquisizione-documentale-e-document-index)
  - [13.6 Structure Validator](#doc-conformita-documentale-e-strumenti-structure-validator)
  - [13.7 Relations Validator](#doc-conformita-documentale-e-strumenti-relations-validator)
  - [13.8 Navigazione esplicita dei documenti](#doc-conformita-documentale-e-strumenti-navigazione-esplicita-dei-documenti)
  - [13.9 Composizione delle selezioni documentali](#doc-conformita-documentale-e-strumenti-composizione-delle-selezioni-documentali)
  - [13.10 Natura e prospettive documentali — linguaggio normativo versione 3](#doc-conformita-documentale-e-strumenti-natura-e-prospettive-documentali-linguaggio-normativo-versione-3)
  - [13.11 Dominio dichiarativo per la generazione assistita](#doc-conformita-documentale-e-strumenti-dominio-dichiarativo-per-la-generazione-assistita)
  - [13.12 Suggerimento degli identificativi](#doc-conformita-documentale-e-strumenti-suggerimento-degli-identificativi)
  - [13.13 Generazione dichiarativa del documento Markdown](#doc-conformita-documentale-e-strumenti-generazione-dichiarativa-del-documento-markdown)
  - [13.14 Collaborazione dei servizi di generazione e validazione](#doc-conformita-documentale-e-strumenti-collaborazione-dei-servizi-di-generazione-e-validazione)
  - [13.15 Composizione del contesto Turtle — Turtle Context Builder](#doc-conformita-documentale-e-strumenti-composizione-del-contesto-turtle-turtle-context-builder)
  - [13.16 Viste RDF e esportazione Turtle](#doc-conformita-documentale-e-strumenti-viste-rdf-e-esportazione-turtle)
  - [13.17 — Selezione contestuale e albero logico (DOC-05B)](#doc-conformita-documentale-e-strumenti-selezione-contestuale-e-albero-logico-doc-05b)
- [DOC-05C — Esportazione Turtle leggibile](#doc-doc-05c-esportazione-turtle-leggibile)
  - [13.19 — Composizione testuale contestuale (DOC-05E.4)](#doc-doc-05c-esportazione-turtle-leggibile-composizione-testuale-contestuale-doc-05e-4)

<a id="doc-motivazione"></a>

## 1. Motivazione

Un'ontologia definisce i concetti e le relazioni attraverso cui è possibile rappresentare la conoscenza, ma non impone necessariamente un metodo con cui procedere nella progettazione.

DDTA propone un'organizzazione della documentazione che guidi il progettista nella costruzione progressiva della conoscenza, dalle responsabilità generali alle scelte progettuali e agli approfondimenti funzionali e specialistici.

L'organizzazione documentale e la rappresentazione ontologica svolgono ruoli distinti ma complementari. La prima guida il ragionamento e la suddivisione del lavoro; la seconda formalizza la conoscenza acquisita, rendendola disponibile agli strumenti di interrogazione, validazione, analisi e visualizzazione.

<a id="doc-principi-generali"></a>

## 2. Principi generali

<a id="doc-principi-generali-progettazione-progressiva-e-iterativa"></a>

### 2.1 Progettazione progressiva e iterativa

La progettazione procede prevalentemente dal generale allo specifico. La gerarchia documentale guida l'approfondimento delle responsabilità senza impedire di rivedere le scelte precedenti o di introdurre nuove responsabilità emerse durante la progettazione.

La gerarchia documentale non coincide con la decomposizione funzionale, la distribuzione architetturale dei sistemi o la specializzazione ontologica. Una funzione può essere decomposta ricorsivamente senza richiedere una gerarchia documentale ricorsiva.

<a id="doc-principi-generali-integrazione-della-sicurezza-nel-processo-progettuale"></a>
<a id="25-integrazione-della-sicurezza-nel-processo-progettuale"></a>

Le esigenze di sicurezza, quando emergono, sono documentate nelle categorie
pertinenti già durante l'inquadramento e la progettazione. Le valutazioni
successive possono richiedere di aggiornare le responsabilità, le decisioni
e i requisiti. Il metodo non introduce una fase documentale separata per
l'analisi di sicurezza. Per il principio generale si rimanda alla sezione
[Integrazione della sicurezza nel processo progettuale](../../../DDTA_INTRODUCTION.md#introduzione-integrazione-sicurezza).

<a id="doc-principi-generali-testo-discorsivo-e-rappresentazione-formale"></a>

### 2.2 Testo discorsivo e rappresentazione formale

Il testo discorsivo e le dichiarazioni Turtle possono coesistere nello stesso documento Markdown. Il testo rende comprensibile il modello, conserva le motivazioni delle scelte, le conseguenze e le alternative significative scartate, evitando di perdere il ragionamento progettuale. La rappresentazione RDF/OWL formalizza la conoscenza destinata all'elaborazione semantica.

La conoscenza necessaria ai controlli semantici deve essere dichiarata nel modello: la sua presenza nel testo discorsivo non equivale a una dichiarazione RDF. Non è necessario ripetere integralmente in prosa ogni tripla, né formalizzare ogni motivazione discorsiva. Le dichiarazioni successive possono arricchire individui già introdotti, preservandone l'identità.

<a id="doc-principi-generali-schede-e-fonte-normativa-unica"></a>

### 2.3 Schede e fonte normativa unica

Ogni categoria documentale è descritta mediante una scheda che ne espone natura, finalità, criteri di individuazione, relazioni, formato ed esempi. Il formato è espresso mediante un contratto dichiarativo incorporato nella scheda.

La definizione dichiarativa costituisce l'unica fonte normativa del formato per il Documentation Tool. Dalla stessa definizione sono derivati il controllo della conformità, il suggerimento degli identificativi e la generazione dello scheletro dei documenti. Anche l'assistenza all'editing in VS Code deve riusare i servizi e i contratti correnti. Eventuali rappresentazioni derivate non costituiscono standard indipendenti mantenuti manualmente. I contratti delle schede e il [contratto comune](#doc-formato-markdown-metadati-e-turtle-contratto-comune) costituiscono la specifica di riferimento vigente; le interfacce software sono precisate nella sezione [Conformità documentale e strumenti](#doc-conformita-documentale-e-strumenti).

La conformità formale non dimostra la correttezza metodologica della progettazione. La valutazione della granularità, della qualità delle motivazioni e dell'adeguatezza delle scelte rimane un'attività progettuale.

<a id="doc-inquadramento-del-problema-progettuale-project-framing"></a>

## 3. Inquadramento del problema progettuale (Project Framing)

<a id="doc-inquadramento-del-problema-progettuale-project-framing-definizione-e-finalita"></a>

### 3.1 Definizione e finalità

Il Project Framing costituisce il punto di ingresso nella documentazione DDTA. Introduce il problema, le motivazioni, il contesto e le finalità generali del progetto. Svolge una funzione di orientamento cognitivo (*warm-up*), predisponendo il lettore alla comprensione degli approfondimenti successivi.

L'identificazione delle responsabilità è relativa al problema assegnato. Occorre distinguere le finalità e i vincoli già assegnati dalle scelte ancora demandate al progettista, senza anticipare la decomposizione in MR o la soluzione dettagliata.

<a id="doc-inquadramento-del-problema-progettuale-project-framing-organizzazione-e-formato"></a>

### 3.2 Organizzazione e formato

Ogni progetto organizzato secondo la metodologia documentale DDTA contiene esattamente un documento `PROJECT_FRAMING.md` nella propria radice. Il documento è esclusivamente discorsivo: non sono ammessi metadati DDTA o dichiarazioni Turtle e non è prescritta una suddivisione in sezioni. Gli strumenti lo identificano automaticamente attraverso nome e posizione. La sola inizializzazione della directory di lavoro e delle configurazioni non costituisce ancora la redazione del Project Framing.

Il Project Framing non costituisce un livello della gerarchia documentale e non partecipa alle relazioni `parent` e `dependsOn`. Gli MR non devono referenziarlo. Gli strumenti possono presentarlo come introduzione generale o radice virtuale di navigazione, senza aggiungere relazioni gerarchiche al modello.

<a id="doc-inquadramento-del-problema-progettuale-project-framing-esempio-progressivo-plate-gate"></a>

### 3.3 Esempio progressivo — Plate Gate

Il progetto riguarda il controllo automatico degli accessi veicolari
mediante riconoscimento delle targhe. Il contesto assegnato comprende
un varco fisico con telecamera per l'acquisizione delle immagini,
una base di dati interna delle autorizzazioni e l'emissione del
comando di apertura del varco per il transito autorizzato. Il perimetro
comprende anche reperimento, installazione e aggiornamento delle
risorse software necessarie.

Il [Project Framing del caso Plate Gate](../../../examples/plate-gate/project/PROJECT_FRAMING.md)
precisa il problema e il perimetro senza stabilire una particolare
architettura, tecnologia OCR, tecnologia del database o modalità
di attuazione del comando. Il
[riesame dell'inquadramento](../../../examples/plate-gate/diario/DDTA_DIARIO_DI_BORDO_PLATE_GATE.md#diario-framing-riesame)
nel diario illustra come informazioni inizialmente implicite siano
state esplicitate durante l'identificazione preliminare delle responsabilità.

<a id="doc-inquadramento-del-problema-progettuale-project-framing-contratto-documentale"></a>

### 3.4 Contratto documentale

Le intestazioni del Project Framing sono esclusivamente espositive; non rappresentano sezioni metodologiche standardizzate. Non sono ammessi blocchi di metadati DDTA o dichiarazioni Turtle.

```yaml ddta-document-schema
record: projectDocument
identity:
  filename: PROJECT_FRAMING.md
  location: projectRoot
cardinality:
  min: 1
  max: 1
metadata:
  allowed: false
sections:
  additionalSections: true
ontology:
  allowed: false
```

<a id="doc-scheda-macro-requirement-mr"></a>

## 4. Scheda — Macro Requirement (MR)

<a id="doc-scheda-macro-requirement-mr-definizione-e-finalita"></a>

### 4.1 Definizione e finalità

Un Macro Requirement individua una responsabilità generale e coerente all'interno del problema progettuale assegnato, caratterizzata da una finalità distinguibile, da un risultato significativo per il progetto e da un proprio spazio di approfondimento progettuale.

Il MR costituisce un punto di partenza per l'organizzazione e la suddivisione del lavoro. Non determina necessariamente l'architettura, la tecnologia o la composizione funzionale attraverso cui la responsabilità sarà soddisfatta. Non corrisponde necessariamente a un singolo individuo `ddta:System` o `ddta:Function`.

<a id="doc-scheda-macro-requirement-mr-criteri-di-identificazione-e-granularita"></a>

### 4.2 Criteri di identificazione e granularità

| Criterio | Significato | Domanda guida |
|---|---|---|
| Autonomia della finalità | La responsabilità risponde a un'esigenza distinguibile del progetto. | Perché esiste questa responsabilità? |
| Autonomia del risultato | Il risultato ha un significato per il progetto, non soltanto all'interno della realizzazione di un'altra responsabilità. | Quale risultato significativo deve essere ottenuto? |
| Autonomia progettuale | La responsabilità possiede un proprio spazio di approfondimento e di scelta. | È possibile affrontarne la progettazione separatamente, considerando le dipendenze? |

Il risultato può consistere nella produzione di informazioni, nell'erogazione di un servizio, nella modifica di uno stato o in un altro effetto rilevante.

L'autonomia non implica isolamento. Responsabilità autonome possono dipendere l'una dall'altra e concorrere alla medesima finalità complessiva.

I tre criteri devono essere considerati congiuntamente, in relazione al problema assegnato. Non costituiscono un algoritmo di classificazione, né garantiscono una sola decomposizione possibile.

<a id="doc-scheda-macro-requirement-mr-indicatori-di-supporto"></a>

### 4.3 Indicatori di supporto

| Indicatore | Utilità per il progettista |
|---|---|
| Confini contrattuali | Individuare input e output significativi che delimitano la responsabilità. |
| Autonomia potenziale del sistema | Valutare se la responsabilità potrebbe essere affidata a un sistema o servizio autonomo con interazioni definite. |
| Evoluzione della realizzazione | Valutare se la soluzione può cambiare preservando le altre responsabilità. |
| Condizioni di attivazione | Riconoscere esigenze attivate in circostanze differenti. |
| Ciclo di vita | Distinguere, ad esempio, responsabilità di predisposizione, esercizio, aggiornamento ed evoluzione del sistema. |

Gli indicatori supportano l'applicazione dei criteri; non sono condizioni tutte obbligatorie e non prevedono punteggi o soglie. La possibilità di immaginare sistemi autonomi non impone di realizzarli separatamente. La presenza di un contratto o di una funzione ontologica, considerata isolatamente, non è sufficiente a giustificare un MR.

L'identificazione delle responsabilità non va limitata alle operazioni
che il sistema svolge durante l'esercizio. Si considerano anche le
attività pertinenti alla predisposizione, all'aggiornamento e alle
altre esigenze del ciclo di vita acquisite dal progetto. I tre criteri
di autonomia restano il riferimento per decidere se tali attività
costituiscano responsabilità distinte o approfondimenti di una
responsabilità comune. Non è prescritto un MR per ciascuna fase. Si veda
la [prospettiva del ciclo di vita](../../../DDTA_INTRODUCTION.md#introduzione-ciclo-vita).

<a id="doc-scheda-macro-requirement-mr-organizzazione-gerarchica"></a>

### 4.4 Organizzazione gerarchica

Tutti i MR appartengono allo stesso livello documentale. Un MR non può essere figlio di un altro MR né di una Decision.

La composizione della soluzione e la suddivisione del lavoro necessario a soddisfare una responsabilità vengono affrontate attraverso le Decision. La decomposizione delle funzioni può essere rappresentata nel modello ontologico senza introdurre sotto-MR.

<a id="doc-scheda-macro-requirement-mr-evoluzione-e-revisione-della-granularita"></a>

### 4.5 Evoluzione e revisione della granularità

L'insieme dei MR non deve essere necessariamente completo all'inizio della progettazione.

| Situazione | Azione metodologica |
|---|---|
| Una responsabilità è complessa ma coerente. | Approfondirla attraverso le Decision. |
| Un MR accorpa più responsabilità sufficientemente autonome. | Riesaminare la granularità e suddividerlo in più MR sullo stesso livello. |
| Emerge una nuova responsabilità. | Valutarla attraverso i criteri e, se acquisita dal progetto, introdurre un nuovo MR. |

La complessità invita a riesaminare la granularità, ma non implica necessariamente una suddivisione.

Una Decision può far emergere la necessità di introdurre un nuovo MR. La provenienza progettuale di tale MR non costituisce una relazione gerarchica e deve essere distinta anche dalle dipendenze funzionali. I nomi e la rappresentazione formale di queste relazioni saranno definiti nella sezione dedicata.

Quando un MR viene suddiviso, l'originario non diventa il padre dei nuovi MR. La revisione deve preservare la conoscenza già acquisita e comportare il riesame delle Decision, dei riferimenti documentali e delle dichiarazioni ontologiche interessate.

<a id="doc-scheda-macro-requirement-mr-esempio-progressivo-plate-gate"></a>

### 4.6 Esempio progressivo — Plate Gate

#### 4.6.1 Problema assegnato

Progettare un sistema automatico di controllo degli accessi veicolari mediante riconoscimento delle targhe.

Il riconoscimento delle targhe appartiene al problema assegnato. Il [Project Framing](../../../examples/plate-gate/project/PROJECT_FRAMING.md) specifica anche il varco con telecamera, le informazioni sulle autorizzazioni conservate in una base di dati interna e l'inclusione del comando di apertura. Il problema comprende inoltre il reperimento, l'installazione e l'aggiornamento delle risorse software. Non sono demandate al progettista la scelta del mezzo di identificazione o la definizione di queste condizioni del contesto. Rimangono da definire le modalità di acquisizione, riconoscimento, verifica dell'autorizzazione e comando di apertura, nonché l'architettura della soluzione.

#### 4.6.2 Individuazione iniziale delle responsabilità

Per verificare il diritto di accesso mediante una targa occorre disporre di informazioni che permettano di identificarla. Il contesto assegnato comprende l'acquisizione di immagini mediante una telecamera: occorre ottenere un'immagine utilizzabile, ricavarne l'identificativo alfanumerico e verificare se tale identificativo corrisponda a un veicolo autorizzato. Le prime tre responsabilità considerate sono le seguenti.

| MR | Responsabilità | Risultato atteso | Spazio di approfondimento |
|---|---|---|---|
| MR-001 | Acquisizione dell'immagine della targa | Immagine utilizzabile per il riconoscimento | Modalità e condizioni di acquisizione, caratteristiche del sistema di acquisizione. |
| MR-002 | Riconoscimento della targa | Identificativo alfanumerico | Tecniche di riconoscimento e gestione degli esiti. |
| MR-003 | Verifica dell'autorizzazione all'accesso | Esito della verifica | Disponibilità delle informazioni di autorizzazione, modalità di confronto e gestione degli esiti. |

Le finalità e i risultati sono distinti; ciascuna responsabilità apre un proprio spazio progettuale. L'immagine prodotta dall'acquisizione è utilizzabile dal riconoscimento, il cui risultato può a sua volta essere utilizzato per la verifica dell'autorizzazione. Questi scambi suggeriscono confini contrattuali preliminari, non ancora contratti completi.

```text
MR-001                 MR-002                 MR-003
Acquisizione          Riconoscimento        Autorizzazione
       -- immagine -->       -- targa -->          -- esito -->
```

Lo schema rappresenta soltanto il passaggio concettuale dei risultati tra responsabilità; non specifica la direzione dei canali, la sequenza di esecuzione o la gerarchia documentale.

È possibile immaginare tre sistemi autonomi: un sistema di acquisizione mediante telecamera, un sistema di elaborazione dell'immagine e un sistema di verifica delle autorizzazioni. Questa possibilità sostiene la separazione delle responsabilità ma non costituisce una decisione architetturale già adottata.

La suddivisione è iniziale, non esaustiva. Il comando di apertura del varco appartiene al perimetro assegnato; la sua identificazione come responsabilità autonoma, la gestione delle informazioni di autorizzazione e le altre esigenze richiedono l'applicazione dei medesimi criteri.

Considerare il solo esercizio può lasciare fuori responsabilità
necessarie al funzionamento del sistema. Nel caso Plate Gate il
reperimento, l'installazione e l'aggiornamento delle risorse software
sono esigenze acquisite dal progetto. La loro organizzazione in uno
o più MR viene valutata con i criteri di autonomia, senza presupporre
una specifica tecnologia o architettura. Il [diario di bordo](../../../examples/plate-gate/diario/DDTA_DIARIO_DI_BORDO_PLATE_GATE.md#diario-framing-ciclo-vita)
illustra come questa esigenza sia emersa.

#### 4.6.3 Composizione della soluzione e limite della decomposizione in MR

Una volta individuato MR-002, il progettista deve stabilire come ricavare l'identificativo alfanumerico dalla rappresentazione visiva della targa. Una possibile soluzione consiste nell'utilizzare un modello OCR (*Optical Character Recognition*), in grado di riconoscere caratteri presenti in un'immagine.

Poiché il riconoscimento può produrre errori, il progettista potrebbe utilizzare due modelli OCR differenti e confrontarne i risultati per individuare eventuali disaccordi. L'accordo non garantisce di per sé la correttezza del riconoscimento; la gestione degli esiti resta da progettare.

Questa ipotesi introduce tre componenti funzionali: riconoscimento mediante il primo modello, riconoscimento mediante il secondo modello e confronto dei risultati. Le componenti derivano da una possibile scelta di composizione della soluzione e potrebbero non essere necessarie adottando una tecnica differente.

| Criterio | Acquisizione e riconoscimento | Due OCR e confronto |
|---|---|---|
| Autonomia della finalità | Rispondono a esigenze distinguibili. | Concorrono alla stessa esigenza di riconoscimento. |
| Autonomia del risultato | Immagine e identificativo sono risultati significativi per il progetto. | I risultati dei singoli OCR e il confronto sono intermedi rispetto alla responsabilità considerata. |
| Autonomia progettuale | Possono essere approfonditi come responsabilità separate. | Le scelte di dettaglio appartengono alla composizione della soluzione di riconoscimento. |
| Organizzazione | Due MR distinti. | Componenti funzionali di MR-002. |

In questa ipotesi è quindi opportuno mantenere un unico MR di riconoscimento e approfondire la soluzione attraverso una Decision. Non occorre creare un MR per ciascuna delle funzioni introdotte. La soluzione sarà sviluppata nelle sezioni successive, senza presupporre che sia già stata adottata o formalizzata.

#### 4.6.4 Emersione di una responsabilità evolutiva

Durante lo studio di MR-002, l'adozione di modelli di riconoscimento addestrabili potrebbe far emergere l'esigenza di mantenere o migliorare nel tempo la capacità di riconoscimento. Questa esigenza non è automaticamente implicata dal problema iniziale e deve essere acquisita dal progetto.

Se acquisita, può giustificare un nuovo MR: **Adattamento controllato del riconoscimento**, il cui identificativo sarà assegnato quando sarà introdotto nel progetto.

| Criterio | Riconoscimento operativo (MR-002) | Adattamento |
|---|---|---|
| Finalità | Ricavare l'identificativo da un'immagine. | Adattare nel tempo la capacità di riconoscimento. |
| Risultato | Identificativo della targa. | Una nuova configurazione o un modello candidato valutato secondo criteri da definire. |
| Approfondimento | Tecnica di riconoscimento e gestione degli esiti. | Condizioni di aggiornamento, dati, valutazione ed eventuale adozione. |

Il ciclo di vita evolutivo è distinto dall'elaborazione della singola richiesta. Il riaddestramento è una possibile modalità di soddisfare la nuova responsabilità; non deve essere confuso con la finalità generale del MR. La produzione di un nuovo modello non comporta automaticamente la sua adozione.

L'eventuale MR di adattamento appartiene allo stesso livello degli altri MR, anche se l'esigenza emerge da una Decision di MR-002.

#### 4.6.5 Revisione di una suddivisione iniziale

Se il progettista avesse inizialmente accorpato acquisizione e riconoscimento in un unico MR di identificazione della targa, l'applicazione dei criteri illustrati potrebbe suggerire di dividerlo in due MR. La suddivisione modificherebbe l'organizzazione iniziale senza introdurre sotto-MR. La conoscenza già acquisita sarebbe ridistribuita e i riferimenti interessati riesaminati.

<a id="doc-scheda-macro-requirement-mr-formato-e-contratto-documentale"></a>

### 4.7 Formato e contratto documentale

Le sezioni Intent, Context e Scope espongono rispettivamente responsabilità, contesto e confini. Stakeholders, Assumptions e Constraints sono facoltative e utilizzate soltanto se apportano conoscenza.

```yaml ddta-document-schema
record: documentType
category: MR
extends: common
nature:
  mode: fixed
  value: common
identity:
  pattern: ^MR-(?!000)[0-9]{3}$
  filename: '{id}.md'
  directory: MR
  generation:
    template: 'MR-{number}'
    first: 1
    last: 999
    width: 3
hierarchy:
  parent:
    allowed: false
sections:
  required:
  - Intent
  - Context
  - Scope
  optional:
  - Stakeholders
  - Assumptions
  - Constraints
  additionalSections: false
ontology:
  allowed: true
  required: false
```

Esempio illustrativo del formato (non file di progetto definitivo):

````markdown
```yaml ddta-document
id: MR-002
title: Riconoscimento della targa
status: approved
```

# Riconoscimento della targa

## Intent

Determinare l’identificativo alfanumerico della targa dalle immagini acquisite.

## Context

L’identificativo è necessario per verificare l’autorizzazione all’accesso.

## Scope

Elaborazione delle immagini per il riconoscimento; sono escluse acquisizione, verifica dell’autorizzazione e adattamento dei modelli.
````

<a id="doc-scheda-decision"></a>

## 5. Scheda — Decision

<a id="doc-scheda-decision-definizione-e-finalita"></a>

### 5.1 Definizione e finalità

Una Decision rappresenta una scelta progettuale significativa attraverso la quale il progettista approfondisce una responsabilità, restringendo lo spazio delle possibili soluzioni, definendone la composizione o determinandone le modalità di realizzazione.

La Decision rende esplicito il passaggio dalla responsabilità generale alla soluzione: conserva le motivazioni, le conseguenze e, quando pertinenti, le alternative considerate e scartate. Può contribuire direttamente alla costruzione del modello ontologico mediante dichiarazioni Turtle.

A differenza degli MR, relativamente stabili rispetto alle soluzioni adottate, le Decision sono direttamente legate alla progettazione della soluzione e sono suscettibili di revisione. La loro organizzazione deve favorire il contenimento dell'impatto delle modifiche e il riutilizzo delle parti già sviluppate.

<a id="doc-scheda-decision-criteri-di-identificazione-e-granularita"></a>

### 5.2 Criteri di identificazione e granularità

- **Rilevanza progettuale:** la scelta incide significativamente sulla soluzione. L'introduzione o la modifica di sistemi, funzioni, processi, contratti, risorse, obblighi o proprietà di sicurezza costituisce un possibile indicatore, non una condizione necessaria.
- **Focus progettuale circoscritto:** la Decision affronta un problema decisionale unitario. Può definire una struttura composta da più elementi senza esaurire contestualmente tutte le scelte relative alle loro realizzazioni. Gli approfondimenti autonomi sono affidati ad altre Decision collegate.
- **Autonomia di revisione:** la scelta deve essere sufficientemente delimitata da poter essere riesaminata separatamente, individuando le eventuali ripercussioni sulle altre scelte. L'autonomia non implica assenza di dipendenze.

Una Decision può avere più conseguenze funzionali, architetturali o di sicurezza senza richiedere un documento per ciascuna conseguenza. Una nuova Decision è giustificata dall'emersione di un ulteriore problema decisionale significativo, non dalla sola presenza di un nuovo elemento nel modello.

I confini contrattuali possono favorire la sostituibilità delle componenti e la conservazione delle parti già realizzate. Il rispetto dei contratti non garantisce da solo l'assenza di effetti sulle altre parti del sistema: occorre riesaminare anche le dipendenze e le proprietà rilevanti.

<a id="doc-scheda-decision-organizzazione-gerarchica-ed-evoluzione"></a>

### 5.3 Organizzazione gerarchica ed evoluzione

Le Decision appartengono direttamente al rispettivo MR. Non è ammessa una gerarchia ricorsiva tra Decision. La prevedibilità della struttura facilita la navigazione e l'aggregazione dei documenti per livello e contesto progettuale.

La struttura documentale non impone una sequenza rigida al processo di progettazione. Le Decision possono emergere progressivamente, essere riesaminate e far emergere ulteriori Decision o nuovi MR. I collegamenti tra Decision sono rappresentati mediante relazioni trasversali, distinte dall'appartenenza gerarchica. La semantica delle singole relazioni e l'ammissibilità di eventuali cicli saranno definite nella sezione 8.

<a id="doc-scheda-decision-distinzione-tra-decision-funzionali-e-di-sicurezza"></a>

### 5.4 Distinzione tra Decision funzionali e di sicurezza

Le Decision funzionali definiscono la composizione e le modalità di realizzazione delle funzionalità necessarie alla soddisfazione delle responsabilità del progetto. Le Decision di sicurezza affrontano esigenze di protezione e possono introdurre funzioni, vincoli e modifiche alla soluzione funzionale.

La distinzione riguarda la natura e la motivazione della scelta, non la natura ontologica degli elementi introdotti. Una funzione di cifratura, ad esempio, rimane una funzione del sistema, ma la scelta di introdurla può essere motivata dalla necessità di proteggere informazioni.

Le due tipologie appartengono allo stesso livello gerarchico. Una Decision di sicurezza può essere pertinente a più scelte funzionali, anche appartenenti a MR differenti; non costituisce un livello gerarchico subordinato alle Decision funzionali.

DDTA considera quindi la sicurezza fin dalla progettazione dell'organizzazione documentale. La distinzione rende riconoscibili le scelte di sicurezza, preservando i collegamenti con le funzionalità interessate e consentendo di sviluppare le due prospettive in maniera coordinata. Non implica che la progettazione funzionale preceda temporalmente quella di sicurezza (si veda la sezione 2.5), né che la sicurezza sia facoltativa.

La struttura documentale costituisce il primo livello di supporto alla selezione della conoscenza per livello, contesto e natura. Si distinguono l'aggregazione dei documenti e la proiezione grafica del modello ontologico. Una vista funzionale può omettere elementi di protezione per focalizzarsi sulle funzionalità operative; ciò non dichiara che tali elementi siano assenti dal sistema. Le eventuali astrazioni grafiche devono derivare da regole esplicite e non introdurre relazioni RDF inesistenti. La valutazione della sicurezza non deve confondere una vista parziale con il modello completo.

<a id="doc-scheda-decision-decision-determinate-da-vincoli"></a>

### 5.5 Decision determinate da vincoli

Una Decision può essere significativa anche quando i vincoli riducono le soluzioni ammissibili a una sola. Non è necessario introdurre una categoria distinta o inventare alternative.

I vincoli che condizionano o determinano la scelta devono essere riconoscibili in una sezione specifica, prevista quando pertinente (denominazione provvisoria: `Constraints`). Quando un vincolo è già documentato altrove, il riferimento alla sua origine evita di duplicarne la definizione e facilita il riesame delle scelte in caso di modifica.

Il vincolo, la scelta adottata e la sua motivazione sono concetti distinti. Un vincolo già assegnato appartiene all'inquadramento del problema o alla fonte pertinente; una conseguenza diretta di una Decision non richiede necessariamente una nuova Decision.

<a id="doc-scheda-decision-esempio-progressivo-plate-gate"></a>

### 5.6 Esempio progressivo — Plate Gate

#### 5.6.1 Composizione del riconoscimento

Riprendendo MR-002 e l'ipotesi introdotta nella sezione 4.6.3, il progettista considera due modelli OCR differenti per individuare eventuali disaccordi nel riconoscimento. La scelta di composizione consiste nell'eseguire entrambi i riconoscimenti e confrontarne i risultati. L'accordo non dimostra da solo la correttezza della targa riconosciuta.

Questa ipotesi può essere sviluppata mediante Decision distinte appartenenti allo stesso MR:

| Oggetto della Decision | Problema affrontato |
|---|---|
| Composizione del riconoscimento | Definire la struttura con due riconoscimenti e confronto dei risultati. |
| Realizzazione del primo riconoscimento | Individuare il modello e le modalità pertinenti. |
| Realizzazione del secondo riconoscimento | Individuare il modello e le modalità pertinenti. |
| Gestione dei disaccordi | Definire il comportamento quando i risultati differiscono. |

La prima scelta delimita una struttura senza determinare tutti i dettagli. Le successive possono emergere progressivamente e sono collegate alla prima, senza costituirne figlie gerarchiche. La sostituzione di un modello può preservare l'altro e il confronto, se i contratti e le altre condizioni rilevanti restano soddisfatti. La selezione concreta dei modelli e la gestione degli esiti non sono ancora definite.

#### 5.6.2 Sicurezza e scelte architetturali

Nella sezione 4.6.2 è stata individuata la possibilità di affidare acquisizione e riconoscimento a sistemi autonomi. Il progettista può ora confrontare l'elaborazione presso il dispositivo di acquisizione con l'elaborazione presso un sistema separato. Quest'ultima ipotesi introduce la necessità di trasferire l'immagine tra i due sistemi.

L'analisi di sicurezza accompagna la valutazione delle alternative. La comunicazione introduce esigenze da approfondire, quali la protezione dell'immagine durante il trasferimento e l'autenticazione dei sistemi. La presenza di una comunicazione non è sufficiente per concludere che l'architettura distribuita sia meno sicura: occorre considerare il contesto, le minacce e le protezioni.

Se si individua un'esigenza di riservatezza, una Decision di sicurezza può valutare l'adozione di un meccanismo crittografico. Una possibile conseguenza è l'introduzione di funzioni di cifratura e decifratura. La scelta è collegata a quella architetturale, ma rimane riconoscibile per la propria motivazione. La protezione concreta, le condizioni di efficacia e i contratti saranno approfonditi nelle guide pertinenti.

Le due prospettive possono così essere rappresentate separatamente oppure integrate, senza duplicare il modello del progetto. La rappresentazione funzionale astrae eventualmente dai dettagli della protezione; quella integrata li rende visibili. Le ipotesi qui illustrate non costituiscono ancora scelte tecniche definitive.

#### 5.6.3 Esempio di vincolo

A scopo illustrativo, si supponga che venga assegnato il vincolo di non utilizzare servizi cloud esterni per il riconoscimento. La Decision relativa all'ambiente di esecuzione dei modelli può prevedere risorse locali e motivare tale scelta richiamando il vincolo. Non occorre inventare alternative ammissibili. Questo vincolo è ipotetico e non è acquisito come requisito di Plate Gate.

<a id="doc-scheda-decision-formato-e-contratto-documentale"></a>

### 5.7 Formato e contratto documentale

Context espone il problema; Decision la scelta; Rationale la motivazione. Alternatives, Constraints e Consequences sono facoltative. Non si inventano alternative quando una scelta è imposta da vincoli, né si ripetono conseguenze già chiare. Il suffisso FUN o SEC distingue la natura; la progressione numerica DEC è unica.

```yaml ddta-document-schema
record: documentType
category: DEC
extends: common
nature:
  mode: identityGroup
  group: nature
  values:
    FUN: functional
    SEC: security
identity:
  pattern: ^DEC-(?!000)[0-9]{3}-(?P<nature>FUN|SEC)$
  filename: '{id}.md'
  directory: DEC
  generation:
    template: 'DEC-{number}-{variant}'
    first: 1
    last: 999
    width: 3
    variants: [FUN, SEC]
  sequenceKeyPattern: ^(DEC-[0-9]{3})-(?:FUN|SEC)$
hierarchy:
  parent:
    allowed: true
    required: true
    categories:
    - MR
sections:
  required:
  - Context
  - Decision
  - Rationale
  optional:
  - Alternatives
  - Constraints
  - Consequences
  additionalSections: false
ontology:
  allowed: true
  required: false
```

Esempio illustrativo del formato (non file di progetto definitivo):

````markdown
```yaml ddta-document
id: DEC-004-FUN
title: Composizione del riconoscimento
status: approved
parent: MR-002
```

# Composizione del riconoscimento

## Context

Occorre individuare eventuali disaccordi nel riconoscimento.

## Decision

Utilizzare due modelli OCR e confrontare i risultati.

## Rationale

Il confronto rende osservabili risultati discordanti, senza garantire la correttezza dei risultati concordanti.
````

<a id="doc-scheda-functional-requirement-fr"></a>

## 6. Scheda — Functional Requirement (FR)

<a id="doc-scheda-functional-requirement-fr-definizione-e-finalita"></a>

### 6.1 Definizione e finalità

Un Functional Requirement definisce un obbligo funzionale circoscritto, realizzabile e verificabile, derivante dall'approfondimento progettuale di una responsabilità. Costituisce il raccordo tra progettazione e realizzazione: il realizzatore deve poter individuare nel FR, insieme al contesto pertinente, ciò che deve sviluppare e verificare.

Il MR individua una responsabilità; la Decision definisce e motiva una scelta; il FR precisa gli obblighi che ne derivano. La Decision può già introdurre funzioni e contratti nel modello RDF: il FR approfondisce tali elementi preservandone l'identità, senza duplicarli né imporre che ogni contratto sia dichiarato esclusivamente in un FR.

<a id="doc-scheda-functional-requirement-fr-criteri-di-identificazione-e-granularita"></a>

### 6.2 Criteri di identificazione e granularità

- **Unità funzionale:** il documento affronta un obbligo o un insieme coerente di obblighi funzionali.
- **Autonomia di realizzazione:** il FR delimita un'attività realizzativa circoscritta, con il contesto e le dipendenze pertinenti.
- **Verificabilità:** deve essere possibile valutare il soddisfacimento dell'obbligo, anche mediante verifiche non automatizzate.
- **Tracciabilità:** deve essere possibile individuare gli elementi realizzativi e le verifiche pertinenti.

Il FR deve fornire, con i documenti collegati, informazioni sufficienti alla realizzazione senza delegare allo sviluppatore scelte progettuali significative non ancora affrontate. Se durante lo sviluppo emerge una scelta di tale natura, si torna al livello Decision e si riesaminano gli obblighi interessati. Le normali scelte implementative di dettaglio non richiedono necessariamente una nuova Decision.

<a id="doc-scheda-functional-requirement-fr-organizzazione-e-tracciabilita"></a>

### 6.3 Organizzazione e tracciabilità

Il FR appartiene al livello di approfondimento delle Decision. Può derivare sia da una Decision funzionale sia da una Decision di sicurezza. La sua stabilità dipende dagli obblighi e dalle scelte da cui deriva; la revisione di una Decision richiede il riesame dei FR interessati, senza implicare necessariamente la riscrittura di tutte le realizzazioni.

Il FR non coincide con una funzione ontologica o una funzione software. Un obbligo può riguardare più funzioni ed essere realizzato mediante più elementi software, hardware o configurazioni; un elemento realizzativo può contribuire a più FR. I riferimenti ai requisiti nel codice e nei test rendono esplicita la tracciabilità, ma non dimostrano da soli la conformità della realizzazione. La convenzione per le condizioni di verifica è stabilita nella sezione 10.4.

<a id="doc-scheda-functional-requirement-fr-esempio-progressivo-plate-gate"></a>

### 6.4 Esempio progressivo — Plate Gate

Riprendendo la composizione ipotizzata nella sezione 5.6.1, due modelli OCR producono risultati da confrontare. Un FR relativo al confronto può richiedere che, dati due identificativi validi riferiti alla stessa immagine, sia determinato se essi coincidono. Due identificativi uguali devono produrre concordanza; due identificativi differenti devono produrre discordanza. L'accordo non dimostra la correttezza del riconoscimento. La gestione di risultati mancanti, non validi o incerti deve essere approfondita separatamente.

Uno sviluppatore può realizzare il confronto a partire da tale obbligo, mantenendo un riferimento al FR nel codice e nelle verifiche. La sostituzione di un modello OCR può lasciare invariato il comparatore, se rimangono soddisfatti i contratti e le altre condizioni rilevanti. L'esempio riguarda soltanto il caso dei risultati validi e non è una specificazione completa del riconoscimento.

<a id="doc-scheda-functional-requirement-fr-formato-e-contratto-documentale"></a>

### 6.5 Formato e contratto documentale

Requirement definisce l’obbligo; Verification contiene almeno una condizione numerata. Context e Constraints sono facoltative. La motivazione della scelta è ricercata nella Decision di appartenenza. La natura è ricavata dal padre, non dall’ID del FR.

```yaml ddta-document-schema
record: documentType
category: FR
extends: common
nature:
  mode: inheritParent
identity:
  pattern: ^FR-(?!000)[0-9]{3}$
  filename: '{id}.md'
  directory: FR
  generation:
    template: 'FR-{number}'
    first: 1
    last: 999
    width: 3
hierarchy:
  parent:
    allowed: true
    required: true
    categories:
    - DEC
sections:
  required:
  - Requirement
  - Verification
  optional:
  - Context
  - Constraints
  additionalSections: false
ontology:
  allowed: true
  required: false
verification:
  section: Verification
  identifierPattern: ^V(?!00)[0-9]{2}$
  minItems: 1
  uniqueIdentifiers: true
  referenceFormat: '{id}:{verificationId}'
```

Esempio illustrativo del formato (non file di progetto definitivo):

````markdown
```yaml ddta-document
id: FR-018
title: Confronto dei risultati OCR
status: approved
parent: DEC-004-FUN
```

# Confronto dei risultati OCR

## Requirement

Confrontare due identificativi validi relativi alla stessa immagine e restituire un booleano di concordanza.

## Verification

- **V01** — Identificativi uguali producono un risultato positivo.
- **V02** — Identificativi differenti producono un risultato negativo.
````

<a id="doc-scheda-specialized-requirement"></a>

## 7. Scheda — Specialized Requirement

<a id="doc-scheda-specialized-requirement-definizione-e-finalita"></a>

### 7.1 Definizione e finalità

Un requisito specialistico integra la specificazione di un FR con un obbligo aggiuntivo pertinente alla sua realizzazione o verifica, motivato da una particolare prospettiva progettuale. Non deve ripetere una motivazione generale già documentata nella Decision. La categoria è predisposta per ulteriori specializzazioni, ad esempio prestazioni; nel perimetro attuale viene approfondita la sicurezza.

<a id="doc-scheda-specialized-requirement-security-requirement-e-security-decision"></a>

### 7.2 Security Requirement e Security Decision

La distinzione tra scelta progettuale, funzionalità di protezione e obbligo specialistico permette di organizzare il lavoro senza duplicare le responsabilità realizzative.

| Documento | Contributo |
|---|---|
| Security Decision | Definisce e motiva una scelta di protezione, con riferimento agli elementi interessati. |
| FR derivante da una Security Decision | Specifica una funzionalità o attività realizzativa introdotta per attuare la protezione. |
| Security Requirement associato a un FR | Specifica un obbligo aggiuntivo di sicurezza pertinente alla realizzazione o verifica di quel FR. |

Non ogni Security Decision deve introdurre entrambe le forme di requisito. Un obiettivo di sicurezza può riguardare più funzionalità, un canale o una risorsa e deve essere formalizzato sul pertinente elemento del modello, senza duplicarlo artificialmente sotto tutti i FR interessati. La verifica di una funzionalità di protezione non dimostra, da sola, il soddisfacimento dell'obiettivo di sicurezza nel sistema integrato.

<a id="doc-scheda-specialized-requirement-organizzazione-documentale"></a>

### 7.3 Organizzazione documentale

Il requisito specialistico approfondisce gerarchicamente il FR cui si riferisce. La Decision di sicurezza che ne condiziona la validità può essere referenziata mediante `dependsOn` quando ricorrono le condizioni della sezione 8.5; la sola motivazione storica può rimanere in prosa. La gerarchia rimane distinta dall'ambito di applicazione della protezione e dalla provenienza della scelta. Cardinalità e relazioni sono definite nella sezione 8.

<a id="doc-scheda-specialized-requirement-esempio-progressivo-plate-gate"></a>

### 7.4 Esempio progressivo — Plate Gate

#### 7.4.1 Protezione del trasferimento

Riprendendo l'ipotesi di separazione tra acquisizione ed elaborazione della sezione 5.6.2, occorre trasferire l'immagine tra i sistemi. L'analisi di sicurezza può individuare un'esigenza di riservatezza durante il trasferimento. Il progettista può considerare la cifratura del dato oppure la protezione del canale mediante un tunnel cifrato. Le due protezioni sono distinte e possono anche coesistere.

Supponendo, a fini illustrativi, di adottare il tunnel, la Security Decision motiva la scelta e può introdurre un FR relativo alla configurazione della comunicazione protetta. Gli sviluppatori della trasmissione e della ricezione possono concentrarsi sui rispettivi obblighi, mentre il realizzatore della protezione configura il tunnel; tutti devono rispettare le interfacce e le condizioni pertinenti. Non occorre ripetere il medesimo obiettivo di riservatezza in due requisiti specialistici identici. La sua soddisfazione va valutata sul modello integrato, tenendo conto delle condizioni di efficacia della protezione.

#### 7.4.2 Limite di dimensione in ricezione

Un'altra esigenza emerge considerando il possibile esaurimento delle risorse del ricevente in presenza di file eccessivamente grandi. Una misura ipotetica consiste nel limitare a 1 MB la dimensione delle immagini accettate. In questo caso il realizzatore della ricezione deve conoscere sia il FR relativo alla ricezione sia il Security Requirement che impone il limite.

La motivazione della misura può essere conservata nella pertinente Security Decision; il requisito specialistico precisa l'obbligo aggiuntivo per il realizzatore. Nella specificazione definitiva occorrerà precisare l'unità di misura, il comportamento in caso di superamento e il controllo tempestivo della dimensione, prima di un consumo eccessivo di risorse. La misura mitiga una particolare forma di denial of service (DoS), ma non garantisce da sola la disponibilità del sistema. Il valore di 1 MB è illustrativo, non ancora un vincolo approvato del progetto.

Questi esempi distinguono la protezione affidata a una realizzazione separata dal vincolo che deve essere rispettato direttamente nella realizzazione del FR operativo. Non impongono che le misure di sicurezza siano sempre assegnate a persone o componenti distinti.

<a id="doc-scheda-specialized-requirement-formato-e-contratto-documentale"></a>

### 7.5 Formato e contratto documentale

Il Security Requirement adotta la medesima struttura di un FR, ma esprime un obbligo specialistico aggiuntivo e appartiene a un FR. Le future specializzazioni potranno riutilizzare le capacità dichiarative supportate, senza che sia necessario introdurle nella specifica corrente.

```yaml ddta-document-schema
record: documentType
category: SR
extends: common
nature:
  mode: fixed
  value: security
identity:
  pattern: ^SR-(?!000)[0-9]{3}$
  filename: '{id}.md'
  directory: SR
  generation:
    template: 'SR-{number}'
    first: 1
    last: 999
    width: 3
hierarchy:
  parent:
    allowed: true
    required: true
    categories:
    - FR
sections:
  required:
  - Requirement
  - Verification
  optional:
  - Context
  - Constraints
  additionalSections: false
ontology:
  allowed: true
  required: false
verification:
  section: Verification
  identifierPattern: ^V(?!00)[0-9]{2}$
  minItems: 1
  uniqueIdentifiers: true
  referenceFormat: '{id}:{verificationId}'
```

<a id="doc-gerarchie-e-relazioni-trasversali"></a>

## 8. Gerarchie e relazioni trasversali

<a id="doc-gerarchie-e-relazioni-trasversali-grafo-di-organizzazione-documentale"></a>

### 8.1 Grafo di organizzazione documentale

DDTA distingue due grafi complementari. Il grafo della conoscenza progettuale rappresenta il sistema mediante le dichiarazioni RDF contenute nei documenti. Il grafo di organizzazione documentale rappresenta invece i documenti, la loro appartenenza gerarchica e le relazioni progettuali tra essi.

Il grafo documentale deve essere costruito automaticamente a partire da semplici metadati e riferimenti inseriti durante la normale scrittura. Il progettista non deve costruire o mantenere manualmente un secondo grafo. L'insieme dei tipi documentali e delle relazioni deve rimanere limitato a quanto possiede una semantica precisa e un'utilità metodologica o strumentale.

Le relazioni esplicite devono essere dichiarate una sola volta nella direzione prevista dal contratto documentale. Ad esempio, dichiarando il MR di appartenenza in una Decision, il tool può ricostruire l'elenco delle Decision del MR senza richiedere una seconda dichiarazione nel documento padre. Le relazioni inverse sono derivate quando la loro semantica lo consente.

<a id="doc-gerarchie-e-relazioni-trasversali-collegamento-automatico-con-la-conoscenza-progettuale"></a>

### 8.2 Collegamento automatico con la conoscenza progettuale

Le dichiarazioni Turtle permettono di ricavare automaticamente collegamenti tra i documenti e gli individui del grafo progettuale. Il collegamento si basa sull'IRI completo, risolto a partire dal sorgente, e non sul nome locale o sull'uguaglianza testuale dei prefissi.

Il sistema deve distinguere i contributi di un documento: dichiarazione esplicita di un tipo mediante `rdf:type`, caratterizzazione mediante proprietà dell'individuo e riferimento all'individuo nelle relazioni. Questi contributi possono coesistere. Una dichiarazione di tipo non implica che il documento sia il luogo di origine esclusivo dell'individuo, né permette di dedurre la cronologia della progettazione.

L'indicizzazione deve conservare il documento e la posizione delle dichiarazioni sorgente, anche quando la stessa tripla compare in più documenti e viene rappresentata una sola volta nel grafo RDF composto. I collegamenti devono essere ricavati senza richiedere annotazioni aggiuntive all'autore. Il riutilizzo del servizio comune di localizzazione delle triple costituisce un punto di partenza, da verificare rispetto alle esigenze di indicizzazione.

<a id="doc-gerarchie-e-relazioni-trasversali-esempio-progressivo-contratto-condiviso-in-plate-gate"></a>

### 8.3 Esempio progressivo — contratto condiviso in Plate Gate

Riprendendo l'ipotesi di separazione tra acquisizione ed elaborazione, il progettista può definire un contratto di trasferimento dell'immagine e richiamarlo nei documenti che specificano la trasmissione e la ricezione. Per illustrare il meccanismo, consideriamo tre documenti con identificativi provvisori.

In DEC-001-FUN il progettista introduce il contratto:

```turtle
ex:ImageTransferContract
    a ddta:Contract .
```

In FR-010 lo utilizza come contratto di output della funzione di trasmissione:

```turtle
ex:SendImage
    a ddta:CommunicationFunction ;
    ddta:hasOutputContract ex:ImageTransferContract .
```

In FR-012 lo utilizza come contratto di input della funzione di ricezione:

```turtle
ex:ReceiveImage
    a ddta:CommunicationFunction ;
    ddta:hasInputContract ex:ImageTransferContract .
```

I frammenti assumono gli stessi namespace per `ex:` e `ddta:` e illustrano il collegamento, non un modello completo validato né una convenzione definitiva per gli identificativi documentali.

| Documento | Contributo relativo a ImageTransferContract |
|---|---|
| DEC-001-FUN | Dichiarazione esplicita del tipo Contract |
| FR-010 | Riferimento come contratto di output |
| FR-012 | Riferimento come contratto di input |

Il tool può quindi individuare dove il contratto è dichiarato e utilizzato, anche quando i documenti appartengono a rami differenti. La condivisione di un individuo non implica di per sé una dipendenza progettuale, una relazione gerarchica o una provenienza cronologica tra i documenti. I collegamenti derivati devono rimanere distinguibili dalle relazioni esplicite. Non è necessario materializzare un arco tra ogni coppia di documenti che condividono un individuo: il collegamento può essere ricavato quando richiesto.

<a id="doc-gerarchie-e-relazioni-trasversali-relazione-di-appartenenza-gerarchica-parent"></a>

### 8.4 Relazione di appartenenza gerarchica — `parent`

La relazione identifica il documento nel cui contesto viene sviluppato un approfondimento progettuale. La gerarchia organizza il ragionamento e consente la selezione per livello e ramo; non rappresenta una sequenza temporale, una dipendenza funzionale o una decomposizione ontologica.

| Documento sorgente | Tipo del padre ammesso | Cardinalità |
|---|---|---|
| Macro Requirement | Nessuno | 0 |
| Decision funzionale o di sicurezza | Macro Requirement | 1..1 |
| Functional Requirement | Decision di qualsiasi natura | 1..1 |
| Security Requirement o altro requisito specialistico | Functional Requirement | 1..1 |

Ogni documento di approfondimento ha un unico padre. Il padre può avere zero o più figli dei tipi ammessi: la progettazione non richiede che tutti gli approfondimenti siano già disponibili. Il Project Framing è escluso dalla relazione. La dichiarazione avviene dal figlio verso il padre; l'elenco dei figli è derivato automaticamente. Non sono ammessi autoriferimenti, cicli gerarchici o gerarchie ricorsive tra documenti dello stesso livello.

<a id="doc-gerarchie-e-relazioni-trasversali-relazione-di-dipendenza-progettuale-dependson"></a>

### 8.5 Relazione di dipendenza progettuale — `dependsOn`

Un documento dipende da un altro quando la validità della scelta, della responsabilità o dell'obbligo che contiene è condizionata da quanto stabilito nel documento referenziato. La modifica di tale contenuto richiede il riesame della validità del documento dipendente, ma non implica necessariamente una sua modifica.

La relazione esplicita è pertinente quando il condizionamento non è già ricavabile dalla gerarchia o dalla conoscenza formalizzata e la sua dichiarazione possiede una concreta utilità progettuale. La motivazione può essere conservata nel testo discorsivo. La semplice condivisione di un individuo RDF o la somiglianza degli argomenti non giustificano una dipendenza.

| Proprietà | Regola |
|---|---|
| Dominio e destinazione | MR, Decision di qualsiasi natura, FR e requisiti specialistici |
| Cardinalità | 0..* |
| Direzione | Dal documento dipendente a quello che lo condiziona |
| Simmetria | Non implicita |
| Transitività | Non dichiarata |
| Relazione inversa | Derivata automaticamente |
| Autoriferimenti e duplicati | Vietati |
| Cicli | Ammessi |

Il Project Framing è escluso. I riferimenti devono risolversi nell'ambito del progetto. Una dipendenza reciproca è ammissibile quando due scelte si condizionano effettivamente; non equivale a un ciclo gerarchico. Un percorso di dipendenze può indicare un impatto indiretto, ma non autorizza a inventare nuove dipendenze dirette. L'esplorazione deve terminare anche in presenza di cicli, evitando visite ripetute.

Ad esempio, una Decision che limita il riconoscimento a risorse locali può condizionare una successiva scelta del modello OCR. Se il vincolo non è già formalizzato in modo sufficiente, il documento relativo alla selezione del modello può dichiarare `dependsOn` verso la Decision che stabilisce il vincolo. Se il vincolo cambia, la scelta del modello deve essere riesaminata. L'esempio non impone tale vincolo al progetto Plate Gate.

<a id="doc-gerarchie-e-relazioni-trasversali-modello-documentale-minimo"></a>

### 8.6 Modello documentale minimo

`parent` e `dependsOn` sono le sole relazioni documentali da dichiarare manualmente nel perimetro attuale. I nomi individuano le relazioni e i campi previsti; la grammatica dei metadati è definita nelle schede documentali e nella sezione 10. Non vengono introdotti ulteriori campi generici di pertinenza o provenienza storica. Le motivazioni relative all'emersione di nuove responsabilità o scelte possono essere conservate in prosa. La provenienza delle triple RDF, invece, è ricavata dai sorgenti e mantenuta nell'indice.

La rappresentazione interna del grafo documentale rimane una scelta realizzativa. Il modello richiede poche categorie e relazioni, non una seconda ontologia complessa da compilare manualmente.

<a id="doc-gerarchie-e-relazioni-trasversali-collegamenti-derivati-coerenza-e-analisi-di-impatto"></a>

### 8.7 Collegamenti derivati, coerenza e analisi di impatto

I documenti che dichiarano, caratterizzano o utilizzano lo stesso individuo RDF risultano semanticamente collegati. Ad esempio, una Decision può introdurre una funzione e un'altra caratterizzarla come funzione crittografica. Il collegamento è ricavabile dall'IRI condiviso, senza aggiungere una dipendenza documentale. Anche i percorsi attraverso individui collegati e la risalita ai rispettivi MR possono contribuire alla selezione contestuale. Le triple e le fonti che motivano i collegamenti devono restare consultabili.

Nel caso Plate Gate, la funzione di riconoscimento e quella di riaddestramento possono utilizzare lo stesso modello OCR. Se il modello è formalizzato correttamente, i due rami documentali risultano collegabili. La sostituzione del modello può rendere necessario riesaminare la procedura di riaddestramento: gli strumenti possono individuare documenti potenzialmente interessati senza concludere automaticamente che siano da modificare.

L'assenza di un collegamento atteso può rendere evidente un'identità errata, una duplicazione involontaria, una relazione omessa oppure una progettazione ancora incompleta. Può anche dipendere da una scelta intenzionale. Non costituisce quindi automaticamente un errore: una diagnostica richiede una regola o un'evidenza sufficiente a giustificare l'attesa del collegamento.

La navigazione, l'aggregazione, il supporto diagnostico e l'analisi di impatto sfruttano entrambi i grafi. I risultati derivati devono essere distinti dalle dipendenze esplicite; l'esplorazione deve essere controllabile per evitare di includere indiscriminatamente l'intero progetto. Queste capacità esprimono finalità metodologiche e strumentali, non la necessità di introdurre nuovi motori.

<a id="doc-identita-ed-evoluzione-dei-documenti"></a>

## 9. Identità ed evoluzione dei documenti

<a id="doc-identita-ed-evoluzione-dei-documenti-identificativi"></a>

### 9.1 Identificativi

L'identità è univoca nell'intero progetto e indipendente da titolo, posizione gerarchica e cartella. Il nome del file coincide con l'identificativo seguito da `.md`; il titolo è interno al documento. Le progressioni sono positive, a tre cifre, distinte per categoria; DEC ha una sola progressione comune a FUN e SEC. Non sono ammessi `DEC-003-FUN` e `DEC-003-SEC` nello stesso progetto. Non si codifica il padre nell'identificativo.

| Categoria | Identificativo | File |
|---|---|---|
| MR | MR-002 | MR-002.md |
| Decision funzionale | DEC-004-FUN | DEC-004-FUN.md |
| Decision di sicurezza | DEC-005-SEC | DEC-005-SEC.md |
| FR | FR-018 | FR-018.md |
| SR | SR-004 | SR-004.md |

<a id="doc-identita-ed-evoluzione-dei-documenti-natura-e-selezione"></a>

### 9.2 Natura e selezione

La natura della Decision deriva dal gruppo nominato del pattern dell'identificativo dichiarato, coerente con il nome del file richiesto; quella degli FR è derivata dal padre risolto. Non si aggiungono suffissi agli FR. Gli MR hanno natura comune, gli SR natura di sicurezza. Le regole sono dichiarate nelle schede normative. Una vista funzionale può escludere le Decision SEC, i relativi discendenti e gli SR anche se associati a FR di natura funzionale. L'indice gerarchico, costruito e mantenuto aggiornato a partire dai metadati, permette di evitare la lettura del contenuto discorsivo e RDF dei documenti esclusi durante la selezione. Il modello risultante può essere parziale; la validazione globale considera tutti i documenti.

<a id="doc-identita-ed-evoluzione-dei-documenti-stato-e-revisione"></a>

### 9.3 Stato e revisione

Il campo `status` distingue `approved` e `underReview`; negli esempi consolidati si utilizza `approved`. Non si introducono workflow di approvazione, versioni per documento o registri storici. Correzioni, arricchimenti e modifiche di parent non richiedono un nuovo ID quando la finalità del documento resta la stessa. Una nuova responsabilità o scelta autonoma richiede un nuovo documento; i riferimenti interessati vanno riesaminati. Il ciclo di vita completo è fuori perimetro.

<a id="doc-formato-markdown-metadati-e-turtle"></a>

## 10. Formato Markdown, metadati e Turtle

<a id="doc-formato-markdown-metadati-e-turtle-contratto-comune"></a>

### 10.1 Contratto comune

La guida contiene i contratti nei fence `yaml ddta-document-schema`; i documenti di progetto dichiarano i metadati nel fence `yaml ddta-document`. Il Turtle è espresso in fence `turtle`. Il contratto comune è specializzato dalle schede MR, DEC, FR e SR; Project Framing possiede un contratto distinto. La versione identifica il contratto software, non il documento di progetto.

```yaml ddta-document-schema
record: common
version: 3
natures:
- common
- functional
- security
perspectives:
  functional:
    primaryNatures:
    - common
    - functional
    ancestorContext: false
    includeUnresolved: false
  security:
    primaryNatures:
    - security
    ancestorContext: true
    includeUnresolved: false
  integrated:
    primaryNatures: all
    ancestorContext: false
    includeUnresolved: true
metadata:
  id:
    type: string
    required: true
  title:
    type: string
    required: true
  status:
    type: string
    required: true
    allowedValues:
    - approved
    - underReview
  parent:
    type: documentReference
  dependsOn:
    type: documentReferenceList
    required: false
    uniqueItems: true
additionalMetadata: false
```

| Campo | MR | DEC | FR | SR |
|---|---|---|---|---|
| id, title, status | obbligatori | obbligatori | obbligatori | obbligatori |
| parent | vietato | MR | DEC | FR |
| dependsOn | facoltativo | facoltativo | facoltativo | facoltativo |

`parent` è un riferimento singolo; `dependsOn` è una lista di riferimenti a documenti della gerarchia, senza autoriferimenti o duplicati; i riferimenti devono risolversi nel progetto. Si applicano le regole della sezione 8. Campi sconosciuti sono errori. Non si introducono altri metadati.

<a id="doc-formato-markdown-metadati-e-turtle-struttura-markdown"></a>

### 10.2 Struttura Markdown

Un unico blocco metadati all'inizio, seguito da un titolo H1 corrispondente a `title`. Le sezioni metodologiche sono intestazioni H2, senza ripetizioni: quelle obbligatorie devono essere presenti, quelle facoltative sono ammesse. Sezioni metodologiche non previste sono errori; eventuali nuove sezioni devono essere progettate e dichiarate nella scheda. La prosa resta libera nelle sezioni previste. I blocchi Turtle sono facoltativi e distribuiti secondo il contesto progettuale; la sintassi locale e la semantica composta sono controlli distinti. Project Framing è esclusivamente discorsivo e non segue tale struttura.

<a id="doc-formato-markdown-metadati-e-turtle-generazione-e-estensibilita"></a>

### 10.3 Generazione e estensibilità

La generazione dello scheletro include le sezioni obbligatorie; le facoltative sono disponibili attraverso l'assistenza all'editing. Una nuova categoria che utilizzi capacità dichiarative già supportate deve poter essere acquisita dalla guida senza modifiche Python. Non si mantengono template o schemi normativi indipendenti. La specifica dichiarativa viene interpretata dal Documentation Tool (§13.11–13.13); il generatore usa gli stessi vincoli dei metadati dello Structure Validator.

<a id="doc-formato-markdown-metadati-e-turtle-condizioni-di-verifica-e-tracciabilita"></a>

### 10.4 Condizioni di verifica e tracciabilità

Ogni FR e requisito specialistico contiene almeno una condizione in Verification, identificata localmente da `V01`, `V02` ecc., con progressione positiva a due cifre e unicità locale. La forma documentale illustrata nelle schede è una voce di lista `- **V01** — testo della condizione`. Il riferimento completo combina ID e identificativo locale, ad esempio `FR-018:V01`. L'inserimento di nuove condizioni non comporta la rinumerazione delle esistenti.

Esempio illustrativo di riferimento nella docstring di un test Python:

```python
def test_equal_plate_identifiers(self) -> None:
    """Verify that identical plate identifiers match.

    Verification: FR-018:V01
    """
    self.assertTrue(compare_plates("AB123CD", "AB123CD"))
```

Una condizione può richiedere più test e un test può riferirsi a più condizioni. Il riferimento non dimostra l'effettivo soddisfacimento. Le condizioni possono essere verificate anche con modalità non software. In futuro la tracciabilità potrà supportare sia il controllo della copertura delle Verification sia il controllo della giustificazione dei casi di test, inclusi riferimenti mancanti o non risolti. I test tecnici possono richiedere giustificazioni differenti. La specifica corrente prevede soltanto la convenzione, il controllo strutturale e l'unicità delle condizioni; non un motore di copertura, un registro dei test o una certificazione.

<a id="doc-composizione-e-selezione-della-conoscenza"></a>

## 11. Composizione e selezione della conoscenza

<a id="doc-composizione-e-selezione-della-conoscenza-motivazione-frammentazione-e-carico-cognitivo"></a>

### 11.1 Motivazione: frammentazione e carico cognitivo

La suddivisione documentale favorisce l'approfondimento progressivo, la responsabilizzazione dei realizzatori e il riutilizzo delle parti del progetto. Tuttavia, se il lettore deve ricercare e ricomporre manualmente informazioni distribuite in più file, la stessa suddivisione può aumentare il carico cognitivo estrinseco, cioè quello dovuto alle modalità di presentazione e reperimento delle informazioni anziché alla complessità intrinseca del problema.

DDTA deve quindi accompagnare la modularità documentale con strumenti che restituiscano una visione d'insieme pertinente all'attività in corso. La riduzione del carico cognitivo estrinseco è una finalità progettuale, non un risultato sperimentale già dimostrato. L'efficacia cognitiva delle funzionalità richiederebbe una valutazione sperimentale distinta.

<a id="doc-composizione-e-selezione-della-conoscenza-aggregazione-documentale-per-la-progettazione-e-la-realizzazione"></a>

### 11.2 Aggregazione documentale per la progettazione e la realizzazione

La selezione deve poter combinare livello documentale, contesto progettuale e natura dei documenti. Il grafo documentale fornisce i collegamenti espliciti; l’indice delle dichiarazioni RDF permette di arricchire la selezione con i documenti che descrivono o utilizzano gli individui pertinenti. L’ampiezza della selezione deve essere controllabile: la condivisione di un individuo non deve comportare automaticamente l’inclusione illimitata di tutti i documenti raggiungibili. Le relazioni gerarchiche e trasversali permettono di individuare la conoscenza pertinente senza obbligare l'autore o il realizzatore a ricercarla manualmente in tutti i file.

Ad esempio, per approfondire o realizzare il FR relativo alla ricezione dell'immagine, uno strumento deve poter aggregare la specificazione funzionale, i requisiti specialistici associati, i contratti pertinenti e le Decision e gli altri documenti necessari a comprenderne il contesto. Nell'esempio della sezione 7.4, il limite di dimensione deve risultare visibile anche se dichiarato in un file distinto dal FR. L'aggregazione deve mantenere riconoscibili le fonti e non presentare una selezione incompleta come una specificazione esaustiva.

Il servizio è utile sia durante la scrittura e la revisione della documentazione, sia nella predisposizione del contesto di lavoro per un realizzatore umano o un LLM. La vista aggregata non è una seconda fonte normativa da mantenere manualmente.

<a id="doc-composizione-e-selezione-della-conoscenza-composizione-rdf-e-proiezioni-grafiche"></a>

### 11.3 Composizione RDF e proiezioni grafiche

L'aggregazione dei documenti, la composizione delle dichiarazioni RDF e la proiezione grafica sono operazioni distinte ma coordinate. Le dichiarazioni Turtle distribuite nei file pertinenti devono poter contribuire a un modello RDF unitario, preservando identità, riferimenti e localizzazione delle fonti. Le dichiarazioni compatibili riferite allo stesso IRI arricchiscono lo stesso individuo; la composizione non deve inventare collegamenti o alterare il significato delle dichiarazioni. Eventuali incompatibilità devono essere sottoposte ai controlli pertinenti.

Le viste grafiche devono poter utilizzare il modello composto per rappresentare la conoscenza secondo il livello di dettaglio e la prospettiva richiesti, ad esempio funzionale, di sicurezza o integrata. L'omissione grafica di un elemento non ne implica l'assenza dal modello; la selezione delle fonti non deve essere confusa con la selezione degli elementi visibili. Le analisi devono rendere esplicito il proprio ambito e non assumere che un sottoinsieme equivalga al modello completo.

<a id="doc-composizione-e-selezione-della-conoscenza-distribuzione-e-consultazione-della-conoscenza-ontologica"></a>

### 11.4 Distribuzione e consultazione della conoscenza ontologica

La descrizione di un individuo può essere distribuita tra più documenti. Un MR può dichiarare una funzione, una Decision aggiungerne la composizione e un FR precisarne i contratti. Tutte le dichiarazioni riferite allo stesso IRI contribuiscono alla descrizione comune; non occorre ripetere il tipo o le proprietà già dichiarate.

Ad esempio, assumendo namespace coerenti, tre frammenti distinti possono contribuire alla funzione `ex:RecognizePlate`:

```turtle
# MR: dichiarazione della funzione
ex:RecognizePlate a ddta:Function .

# Decision: composizione funzionale
ex:RecognizePlate ddta:hasSubFunction ex:FirstOCR , ex:SecondOCR , ex:CompareResults .

# FR: contratti
ex:RecognizePlate ddta:hasInputContract ex:RecognitionInput ;
                  ddta:hasOutputContract ex:RecognitionOutput .
```

Una vista Turtle generata può ricomporre le dichiarazioni in un unico blocco:

```turtle
ex:RecognizePlate
    a ddta:Function ;
    ddta:hasSubFunction ex:FirstOCR , ex:SecondOCR , ex:CompareResults ;
    ddta:hasInputContract ex:RecognitionInput ;
    ddta:hasOutputContract ex:RecognitionOutput .
```

I frammenti illustrano la ricomposizione e non costituiscono un modello completo validato. La vista deve conservare l'accesso alle fonti di ciascuna tripla. Le proprietà uscenti possono essere affiancate dalle relazioni entranti, dalla navigazione verso gli individui referenziati e dalle relative sorgenti. La scheda dinamica dell'individuo può presentare Turtle aggregato, proprietà, riferimenti o una proiezione grafica.

Le viste aggregate sono generate in sola lettura; l'editing avviene nei documenti sorgente. La verifica sintattica considera ciascun frammento con il proprio contesto di parsing; la validazione semantica considera la conoscenza composta e il relativo ambito, non richiede che ogni frammento contenga autonomamente una descrizione completa. Dichiarazioni incompatibili distribuite in più file devono essere sottoposte ai controlli pertinenti.

DDTA non impone attualmente regole di collocazione delle specifiche triple tra MR, Decision, FR e requisiti specialistici. Il progettista introduce la conoscenza nel contesto pertinente all'attività in corso. Eventuali convenzioni più restrittive potranno derivare dall'osservazione dell'uso su progetti diversi.

<a id="doc-composizione-e-selezione-della-conoscenza-requisiti-per-gli-strumenti"></a>

### 11.5 Requisiti per gli strumenti

L'organizzazione documentale deve supportare navigazione e aggregazione per livello, contesto e natura; ricomposizione delle dichiarazioni RDF; consultazione degli individui e delle fonti; individuazione dei collegamenti e degli impatti potenziali; costruzione di viste coerenti. I servizi devono riutilizzare l'infrastruttura DDTA esistente. Le modalità di selezione, i controlli e le interfacce saranno precisati nei WP03 e WP04, senza introdurre nuovi motori o attività sperimentali.

<a id="doc-consolidamento-dell-esempio-progressivo"></a>

## 12. Consolidamento dell'esempio progressivo

<a id="doc-consolidamento-dell-esempio-progressivo-organizzazione-fisica"></a>

### 12.1 Organizzazione fisica

Il progetto contiene il Project Framing nella radice e i documenti nelle cartelle per categoria dichiarate nelle schede. La gerarchia è ricavata da `parent` e non duplicata nel filesystem.

```text
plate-gate/
├── PROJECT_FRAMING.md
├── MR/
│   └── MR-002.md
├── DEC/
│   ├── DEC-004-FUN.md
│   └── DEC-005-SEC.md
├── FR/
│   └── FR-018.md
└── SR/
    └── SR-004.md
```

L'albero è illustrativo, non un progetto completo. `identity.directory` determina la cartella di ciascuna categoria; il tool non deve cablare i nomi delle cartelle. La posizione del Project Framing è dichiarata nella relativa scheda. Gli strumenti possono offrire una navigazione logica indipendente dal filesystem.

<a id="doc-consolidamento-dell-esempio-progressivo-esempio-progressivo"></a>

### 12.2 Esempio progressivo

L'esempio Plate Gate viene sviluppato nelle schede, a partire dalla sezione 4.6. Il suo consolidamento dovrà collegare le parti introdotte nelle altre guide, preservando identità, motivazioni e stati intermedi. Si riutilizzerà `examples/plate-gate/` senza sostituire gli esempi esistenti in questa fase. Gli esempi di formato non costituiscono ancora file di progetto definitivi.

<a id="doc-conformita-documentale-e-strumenti"></a>

## 13. Conformità documentale e strumenti

<a id="doc-conformita-documentale-e-strumenti-controlli-di-organizzazione-documentale"></a>

### 13.1 Controlli di organizzazione documentale

Il futuro Documentation Tool deve derivare i controlli dalle schede dichiarative, distinguendo la conformità formale dalla qualità metodologica della progettazione. I controlli comprendono la presenza del Project Framing nella posizione convenzionale, le identità duplicate, i riferimenti non risolti, i tipi di padre ammessi, le cardinalità e le violazioni delle regole delle relazioni esplicite. Un ciclo in `dependsOn` non costituisce da solo una violazione; un ciclo gerarchico non è ammesso. Si controllano inoltre formato e unicità degli ID (inclusa la progressione DEC comune), nome e cartella, metadati, H1, sezioni H2 obbligatorie, sconosciute o duplicate e presenza, formato e unicità delle Verification. La qualità del testo discorsivo non è oggetto di valutazione automatica.

<a id="doc-conformita-documentale-e-strumenti-assistenza-all-editing-e-navigazione"></a>

### 13.2 Assistenza all'editing e navigazione

Il tool deve poter ricavare dalle schede la struttura dei nuovi documenti, i campi ammessi e i riferimenti compatibili con le regole documentali. L'integrazione con VS Code deve riutilizzare il Language Server e i servizi comuni DDTA. Generazione dello scheletro, completamenti, diagnostiche e navigazione verso dichiarazioni e riferimenti costituiscono funzionalità di interesse.

L'assistenza alla scrittura del Turtle deve poter valorizzare gli individui già presenti nel progetto, oltre alle classi e proprietà delle ontologie, per favorirne il riutilizzo ed evitare duplicazioni involontarie. La consultazione della descrizione aggregata e la navigazione alle dichiarazioni sorgente devono contribuire a ridurre l'onere della ricomposizione manuale. L'indice delle occorrenze e il servizio di localizzazione comune costituiscono una base da verificare ed eventualmente estendere.

<a id="doc-conformita-documentale-e-strumenti-perimetro-realizzativo"></a>

### 13.3 Perimetro realizzativo

Il Document Schema Loader acquisisce i contratti dichiarativi consolidati nella R7. L'acquisizione dei singoli documenti progettuali e la costruzione dell'indice di progetto sono responsabilità del Document Index. La validazione, la generazione, l'editing, la navigazione e la composizione sono responsabilità distinte; il loader non le realizza. Lo Structure Validator e il Relations Validator realizzano i controlli formali (§13.6–13.7); i servizi di navigazione, composizione delle selezioni, risoluzione delle nature e applicazione delle prospettive sono descritti in §13.8–13.10. La [guida di utilizzo](DDTA_DOCUMENTATION_USAGE.md) e la [guida interna](DDTA_DOCUMENTATION_INTERNALS.md) descrivono le interfacce operative.

<a id="doc-conformita-documentale-e-strumenti-acquisizione-dei-contratti-normativi-document-schema-loader"></a>

### 13.4 Acquisizione dei contratti normativi — Document Schema Loader

Il servizio interpreta il linguaggio dichiarativo versione 3; non contiene un elenco delle categorie progettuali. Il contratto normativo di ciascuna categoria rimane quello della relativa scheda. Le regole seguenti definiscono l'interpretazione del linguaggio, non un secondo insieme di schemi per le categorie.

| ID | Requisito software |
|---|---|
| DS-01 | Acquisire la guida tramite il Markdown Service, da file UTF-8 o da uno snapshot già disponibile, senza una seconda acquisizione di quest'ultimo. |
| DS-02 | Interpretare i fence normativi chiusi e di primo livello tramite il servizio YAML comune, con chiavi stringa univoche a ogni livello. |
| DS-03 | Verificare tipi, chiavi, cardinalità, espressioni regolari e coerenza locale delle dichiarazioni prima di produrre il risultato. |
| DS-04 | Risolvere il contratto comune e i contratti effettivi delle categorie indipendentemente dall'ordine delle schede. L'ammissibilità e l'obbligatorietà di `parent` sono già risolte nei metadati effettivi. |
| DS-05 | Verificare i riferimenti tra categorie e la possibilità di una catena finita verso una categoria radice per le categorie con padre obbligatorio. |
| DS-06 | Conservare lo snapshot sorgente, l'identità della sorgente e gli intervalli originali delle dichiarazioni. Gli errori identificano la proprietà logica e il blocco interessato, senza simulare coordinate puntuali. |
| DS-07 | Restituire uno snapshot immutabile contenente il contratto comune, i contratti effettivi e il contratto del documento speciale. |
| DS-08 | Acquisire nuove categorie che usano i costrutti supportati senza modifiche Python dedicate. |
| DS-09 | Rifiutare versioni, costrutti e valori non supportati, dichiarazioni duplicate e incoerenze rilevate; non scegliere arbitrariamente una categoria o una chiave di progressione. |
| DS-10 | Operare indipendentemente dall'editor, dal grafo RDF e dai motori di validazione dei documenti progettuali. |
| DS-11 | Acquisire un dominio comune non vuoto di nature e una sola strategia dichiarativa per categoria; verificare forme, valori, gruppi nominati e possibilità di una catena finita verso una natura locale. |
| DS-12 | Acquisire prospettive dichiarative, con selettori espliciti delle nature primarie, del contesto ascendente e dei candidati non risolti. Rifiutare opzioni non supportate. |
| DS-13 | Determinare la natura locale da ID validi e dichiarazioni fisse o da gruppi nominati. Segnalare capture concrete non mappate come errori normativi; non indovinare la natura ereditata. |
| DS-14 | Permettere nuove nature, categorie e prospettive conformi senza modifica del codice dei consumatori; mantenere immutabilità, provenienza e versione unica del linguaggio. |

Il profilo operativo v3 prevede un record `common`, un `projectDocument` a nome fisso nella radice e almeno un `documentType` con `extends: common`. Le definizioni di categoria sono acquisite senza elenco precostituito. Le chiavi ammesse sono quelle dei costrutti normativi supportati. I campi comuni `id`, `title`, `status`, `parent` e `dependsOn` mantengono i rispettivi ruoli; la definizione dei valori di stato è dichiarativa. `parent` non ha un flag `required` nel contratto comune, perché tale decisione appartiene a `hierarchy.parent`. I tipi di campo supportati sono `string`, `documentReference` e `documentReferenceList`. `allowedValues` si applica al primo; `uniqueItems` alle liste. I campi non dichiarati sono vietati nel profilo v3 (`additionalMetadata: false`).

La posizione di categoria è una singola componente portabile di percorso (massimo 255 byte UTF-8 e 255 unità UTF-16), distinta dalle altre categorie anche su filesystem Windows; il modello di nome è `{id}.md`. Il documento speciale è discorsivo, senza metadati o Turtle, con sezioni libere e cardinalità coerente con un unico file in `projectRoot`. Le liste di sezioni obbligatorie e facoltative sono prive di duplicati e disgiunte. Se `verification.minItems` è positivo, la sezione corrispondente è obbligatoria. Il formato di riferimento supportato è `{id}:{verificationId}`. Le regole incompatibili o i costrutti non supportati richiedono un aggiornamento esplicito del linguaggio e dei suoi consumatori, non un'interpretazione silenziosa.

Le espressioni regolari sono compilate secondo la sintassi Python e applicate all'intero identificativo. Un `sequenceKeyPattern` dichiarato deve avere un solo gruppo di cattura. L'uguaglianza testuale di due pattern di categoria è rifiutata in acquisizione. Il servizio non esegue una dimostrazione formale di disgiunzione o inclusione tra espressioni regolari arbitrarie: una sovrapposizione osservata su un identificativo o una chiave di progressione non estraibile da un ID valido generano un errore del contratto, con provenienza delle dichiarazioni, al momento dell'interrogazione. Non viene prodotto un risultato ambiguo per tale operazione. Queste situazioni non sono violazioni da attribuire al documento progettuale. La verifica automatica di tutte le possibili stringhe di espressioni regolari arbitrarie non costituisce una capacità del loader.

Il loader non inverte espressioni regolari per produrre identificativi: in versione 3 acquisisce il costrutto esplicito di generazione descritto in §13.11. La natura locale e le politiche di prospettiva sono interpretate dalle dichiarazioni della versione 3, secondo DS-11–14; la risoluzione della natura ereditata e l'applicazione delle prospettive appartengono a servizi distinti. La validazione dei documenti, inclusi i controlli comuni di struttura e di relazione descritti nelle sezioni precedenti, è responsabilità dei rispettivi validatori.

<a id="doc-conformita-documentale-e-strumenti-acquisizione-documentale-e-document-index"></a>

### 13.5 Acquisizione documentale e Document Index

Il Document Index condivide i fatti dichiarati nei documenti, non un giudizio di conformità. Structure Validator e Relations Validator sono consumatori indipendenti delle informazioni pertinenti; regole, classificazione delle diagnostiche e composizione RDF non appartengono all'acquisizione.

| ID | Requisito software |
|---|---|
| DI-01 | Riutilizzare snapshot Markdown già acquisiti; l'ingresso da file deve delegare al servizio comune. |
| DI-02 | Determinare le categorie mediante il contratto normativo e mantenere distinte le evidenze di identità e posizione. |
| DI-03 | Acquisire metadati con il servizio YAML comune e conservare gli errori d'acquisizione. |
| DI-04 | Conservare intestazioni, sezioni, liste e fence attraverso il modello Markdown esistente. |
| DI-05 | Conservare documenti incompleti o non conformi, con le evidenze disponibili, senza nascondere le dichiarazioni concorrenti. |
| DI-06 | Indicizzare tutte le occorrenze degli identificativi senza sovrascrivere duplicati. |
| DI-07 | Rendere interrogabili le relazioni dirette e inverse dichiarate. |
| DI-08 | Preservare identità sorgente e localizzazione delle informazioni originali. |
| DI-09 | Produrre snapshot immutabili e deterministici per gli stessi ingressi. |
| DI-10 | Operare indipendentemente da VS Code, RDF e dai validatori specialistici. |
| DI-11 | Supportare nuove categorie dichiarative senza modifiche Python dedicate. |
| DI-12 | Distinguere i documenti progettuali dagli altri file Markdown presenti nel progetto. |
| DI-13 | Interrogare l'indice per percorso, categoria, identità, progressione e riferimenti diretti/inversi, senza riacquisire le sorgenti o alterare le evidenze. |
| DI-14 | Risolvere gli ID distinguendo occorrenza unica utilizzabile, assenza di occorrenze osservate, pluralità di occorrenze e dichiarazione non effettiva. |
| DI-15 | Esporre l'incompletezza dell'acquisizione delle sorgenti esplicitamente fornite, anche quando il chiamante gestisce la lettura; non confondere assenza di evidenza con assenza certa. |

L'acquisizione singola riceve una revisione Markdown e un percorso logico relativo alla radice del progetto, con separatori `/`; non normalizza percorsi ambigui e non ricerca file. Conserva separatamente la categoria risolta dall'ID dichiarato, quella risolta dal nome del file e quella suggerita dalla prima componente di cartella. La presenza del nome convenzionale del documento speciale è un'osservazione distinta. L'identità dichiarata non viene ricavata dal file. Le osservazioni di cartella e nome speciale sono confrontate senza distinzione di maiuscole e minuscole per riconoscere possibili errori di collocazione; la grafia effettiva rimane disponibile per i controlli. Il confronto del suffisso Markdown è insensibile al caso; i pattern degli ID mantengono esattamente il comportamento del contratto.

Sono conservati tutti i fence con info string normalizzata esatta `yaml ddta-document`. Solo i fence chiusi e di primo livello vengono interpretati individualmente. Un'unica dichiarazione decodificata come mapping è interrogabile senza selezione arbitraria; con più fence non viene scelta una dichiarazione effettiva. Chiavi assenti, non ammesse e valori di tipo errato non vengono corretti. Un errore YAML impedisce l'interpretazione del relativo mapping, non la conservazione del documento. Gli errori della guida normativa, comprese le ambiguità concrete dei pattern, rimangono errori normativi. Errori di I/O e decodifica UTF-8 restano distinti dalle osservazioni acquisite; la gestione di sorgenti non leggibili compete al livello di acquisizione del progetto.

Le intestazioni, le sezioni, le liste e i fence originali restano consultabili nello snapshot Markdown. Si espongono i fence di lingua `turtle` senza dichiararne la conformità o analizzarne la sintassi RDF; anche info string aggiuntive, chiusura e contesto sono conservati. Le voci di lista delle sezioni H2 di primo livello indicate dal contratto della categoria dichiarata sono evidenze di verifica, non condizioni già riconosciute valide: la grammatica delle condizioni e il controllo delle sezioni appartengono allo Structure Validator. Se l'ID non determina la categoria, le liste e le sezioni originali rimangono accessibili senza dedurre arbitrariamente un contratto.

L'API di acquisizione singola realizza DI-01–05, DI-08–11 per una revisione. La costruzione dell'indice di progetto, descritta nel seguito, realizza la raccolta delle occorrenze e delle relazioni DI-06–07 e la distinzione DI-12. Non si introducono ricerca indiscriminata di file, giudizi sulla gerarchia, navigazione transitiva, generazione di ID, RDF o diagnostiche LSP.

#### 13.5.1 Indice di progetto e perimetro delle sorgenti

Il chiamante fornisce esplicitamente le coppie percorso logico–snapshot Markdown oppure la radice fisica e i percorsi logici da leggere. Il servizio non individua file autonomamente e non stabilisce la configurazione delle sorgenti del progetto. Ogni esatto percorso logico identifica una sola revisione nello stesso ingresso; ripeterlo è un errore del chiamante. Percorsi con grafia distinta restano distinti, senza normalizzazione implicita. Spetta al chiamante non inserire due alias della medesima sorgente fisica. L'ingresso da file risolve i percorsi e rifiuta quelli che puntano fuori dalla radice prima della lettura; è un controllo del perimetro locale, non una sandbox contro modifiche concorrenti del filesystem. Gli errori di accesso/risoluzione e di decodifica sono conservati come sorgenti non acquisite, separati dai documenti candidati e dai percorsi esclusi. Non si deduce l'assenza di un documento da una sorgente illeggibile. La gestione di tali evidenze nelle diagnostiche globali appartiene ai consumatori.

Un documento leggibile è candidato quando presenta almeno una delle seguenti evidenze, senza attribuire loro una precedenza: nome del documento speciale, nome del file che risolve una categoria, prima componente di cartella riconducibile a una categoria, oppure almeno un fence con info string normalizzata esatta `yaml ddta-document`. Anche un fence annidato o non chiuso costituisce evidenza di candidatura, senza diventare una dichiarazione acquisibile. Esempi racchiusi da un fence Markdown esterno non sono interpretati come fence di metadati. I documenti leggibili privi di tutti i segnali sono esclusi; il solo Turtle non è un segnale documentale. Le categorie e il nome speciale provengono dallo schema corrente.

L'indice conserva solo i record dei candidati, oltre ai percorsi esclusi e agli errori di sorgente. Per ogni candidato acquisisce tutte le occorrenze di ID stringa nei mapping individualmente leggibili, incluse dichiarazioni concorrenti, stringhe non conformi, duplicati e ID vuoti. Le occorrenze sono distinte per sorgente e indice del fence (base zero). L'indice per ID non promuove automaticamente tutte le occorrenze a identità effettive: l'indicatore di singola dichiarazione utilizzabile è ricavato dal record originale. Non si crea un ID dal nome del file o dalla cartella; il documento speciale privo di metadati non ha un ID sintetico. Le occorrenze che risolvono una categoria vengono indicizzate anche per coppia categoria–chiave di progressione, ottenuta dal contratto. Ambiguità dei pattern o chiavi non estraibili rimangono errori normativi, anche in dichiarazioni concorrenti.

Le relazioni sono le occorrenze stringa scritte nel ruolo `parent` e negli elementi della sequenza `dependsOn`, acquisite da ogni mapping individualmente leggibile. Una forma non conforme non viene coerciuta: ad esempio un valore scalare di `dependsOn` non diventa una lista. In una lista mista si conservano le occorrenze stringa con l'indice originale dell'elemento (base zero); gli altri valori restano nel mapping sorgente. Anche riferimenti verso ID non presenti o ambigui, duplicati, autoriferimenti, cicli e relazioni di categoria non ammesse rimangono osservabili. Le mappe di direzione uscente e inversa sono indicizzate rispettivamente per percorso logico sorgente e ID scritto di destinazione, non per un documento arbitrariamente scelto. Non vengono inferite nuove relazioni, né effettuate verifiche normative di ammissibilità o visite transitive.

Il record, la provenienza di ogni occorrenza e la revisione Markdown restano collegati. Le mappe e i gruppi di occorrenze pubblicati sono immutabili. L'ordine di costruzione è quello dei percorsi logici esatti ordinati lessicograficamente, quindi delle occorrenze dei fence nello snapshot; per ciascun mapping viene acquisito prima il ruolo `parent` e poi `dependsOn` secondo l'ordine della lista. L'ordine non ha significato progettuale. Le interrogazioni elementari di seguito definite rendono disponibili queste evidenze senza trasformarle in giudizi di conformità. La navigazione transitiva, la selezione metodologica e la composizione appartengono a servizi distinti.

#### 13.5.2 Interrogazioni e risoluzione delle identità osservate

Le interrogazioni operano sullo snapshot già costruito senza rileggere sorgenti, interpretare nuovamente Markdown/YAML, ricalcolare pattern o chiavi di progressione. I risultati sono tuple immutabili nell'ordine canonico dell'indice; si riutilizzano le istanze originali. I filtri su identificativi, categorie, chiavi e percorsi sono confronti esatti, senza normalizzazione, generazione, ricerca per prefisso o correzione automatica. Un valore non osservato produce un gruppo vuoto. Selettori di tipo di evidenza o di ruolo non supportati sono errori del chiamante.

La ricerca documentale può combinare percorso esatto, categoria e flag del nome convenzionale speciale. Per categoria, il chiamante seleziona l'osservazione dichiarata effettiva (predefinita), quella del nome del file, quella della cartella o una qualsiasi delle tre. Queste sono le osservazioni del singolo record; le categorie di ID contenuti in dichiarazioni concorrenti restano consultabili per occorrenza, non vengono promosse a categoria dichiarata effettiva. Il filtro del nome speciale non certifica la collocazione. I filtri sulle occorrenze di ID, chiave e relazione possono limitare il risultato alle dichiarazioni singole utilizzabili; per impostazione predefinita tutte le evidenze sono incluse. L'effettività non costituisce un giudizio di validità.

La risoluzione di un identificativo usa sempre l'intero gruppo delle occorrenze, senza applicare il filtro di effettività prima di valutarne la cardinalità.

| Stato | Condizione osservata |
|---|---|
| `resolved` | Esattamente una occorrenza, appartenente a una singola dichiarazione utilizzabile. |
| `not-observed` | Nessuna occorrenza stringa esatta nei mapping acquisiti. |
| `ambiguous` | Più occorrenze osservate, anche nello stesso file o con una sola occorrenza effettiva. |
| `non-effective` | Una sola occorrenza, ma appartenente a un record con dichiarazioni non selezionabili univocamente. |

Il risultato conserva tutte le occorrenze e le eventuali sorgenti non acquisite. Solo lo stato `resolved` espone il record, senza inferire conformità strutturale, categoria ammessa, unicità di progressione o validità dei riferimenti. Una stringa ID formalmente non conforme può comunque identificare un'occorrenza osservata; i validatori sono responsabili delle regole sugli ID. Le ricerche inverse restano riferimenti scritti, anche quando il target è ambiguo o non osservato; non costituiscono archi risolti.

Un indicatore separato esprime l'assenza di errori fisici di acquisizione nel perimetro esplicitamente fornito. Lo stato `resolved` descrive unicità fra le occorrenze osservate, non garantisce unicità globale se il perimetro è parziale, una sorgente è illeggibile o i metadati sono incompleti. Analogamente `not-observed` non equivale a prova di inesistenza: i consumatori valutano la sufficienza delle evidenze. L'indice non deduce che il chiamante abbia fornito tutte le sorgenti del progetto e non certifica la leggibilità dei mapping YAML con il solo indicatore di acquisizione fisica.

L'ingresso da snapshot ammette evidenze di errore di accesso/risoluzione o decodifica già acquisite dal chiamante. Sono distinte dai percorsi dei documenti leggibili e dai percorsi esclusi; non si ammettono path logici duplicati o simultaneamente acquisiti e falliti nella stessa revisione. Entrambi gli ingressi producono lo stesso modello immutabile. Il Workspace può quindi conservare il controllo del perimetro, della lettura e delle revisioni senza richiedere al Document Index una seconda acquisizione.

Questi servizi costituiscono il Document Index. La versione corrente del linguaggio normativo è 3; i costrutti di acquisizione e indicizzazione rimangono invariati. La validazione strutturale e relazionale e i servizi di generazione e selezione operano separatamente dall'indice; l'integrazione nell'unico Language Server costituisce una responsabilità distinta.

<a id="doc-conformita-documentale-e-strumenti-structure-validator"></a>

### 13.6 Structure Validator

Lo Structure Validator verifica la conformità documentale, non la qualità metodologica della progettazione. Consuma il Document Index e il contratto normativo contenuto nello stesso snapshot. Il Relations Validator, indipendente, verifica risoluzione e categoria di destinazione dei riferimenti, autoriferimenti, cicli gerarchici e altre condizioni sulle relazioni. La forma dei riferimenti e i vincoli locali sui campi dichiarati, compresa l'unicità degli elementi di una lista ove richiesta dal contratto, sono responsabilità strutturali: non vanno duplicati nel Relations Validator.

| ID | Requisito software |
|---|---|
| DV-S01 | Riutilizzare Document Index e Schema Snapshot esistenti, operando sulla revisione fornita. |
| DV-S02 | Verificare numero, posizione, ammissibilità, chiusura e acquisizione dei fence dei metadati. |
| DV-S03 | Verificare campi obbligatori, ammessi, tipi, valori e vincoli locali dichiarati. |
| DV-S04 | Verificare identificativo, nome del file e collocazione dichiarata. |
| DV-S05 | Verificare l'unicità degli identificativi e delle chiavi di progressione nell'ambito di progetto. |
| DV-S06 | Verificare presenza, unicità e corrispondenza del titolo H1. |
| DV-S07 | Verificare sezioni H2 obbligatorie, ammesse e duplicate. |
| DV-S08 | Verificare ammissibilità e obbligatorietà dei blocchi Turtle, senza interpretarli semanticamente. |
| DV-S09 | Verificare formato, cardinalità e unicità delle Verification. |
| DV-S10 | Verificare presenza e conformità del Project Framing. |
| DV-S11 | Produrre evidenze localizzabili nelle revisioni originali, distinguendo riconoscimento e classificazione. |
| DV-S12 | Distinguere le violazioni accertate dai controlli non valutabili per insufficienza delle informazioni; non perdere violazioni accertate. |
| DV-S13 | Supportare nuove categorie che utilizzano i costrutti dichiarativi supportati senza modifiche Python dedicate. |
| DV-S14 | Operare indipendentemente da VS Code, RDF e Relations Validator. |

#### 13.6.1 Metadati e identità

Il validatore realizza DV-S01–04 per il singolo documento e gli aspetti pertinenti di DV-S11–14. L'API riceve l'indice e un percorso logico esatto. Non legge file, non seleziona un contratto dal nome o dalla cartella in presenza di un ID invalido, non ricalcola l'acquisizione dei metadati e non modifica il modello. Una sorgente esplicitamente richiesta ma non acquisita produce controlli non valutabili e conserva l'errore di sorgente. Un percorso sconosciuto o escluso non è un candidato e costituisce un errore del chiamante.

Per un documento ordinario si richiede esattamente un fence DDTA chiuso, di primo livello, prima di ogni contenuto non bianco. Si utilizzano gli errori effettivi dell'acquisizione YAML. Fence concorrenti, incompleti o non interpretati non consentono di verificare i campi della dichiarazione: non si generano violazioni derivate dalla loro presunta assenza. Un unico mapping acquisibile ma mal posizionato rimane disponibile per i controlli indipendenti.

Con categoria risolta si applica il contratto effettivo, inclusa l'ammissibilità di parent. Con categoria non risolta si verificano soltanto i vincoli già determinati dal contratto comune, senza supporre obblighi o divieti specifici di categoria. L'esito del controllo sui campi rimane incompleto. I valori devono rispettare il tipo effettivo senza conversioni implicite; un titolo obbligatorio non può essere vuoto o composto soltanto da spazi. I riferimenti singoli e gli elementi delle sequenze devono essere stringhe che corrispondono a un identificativo di una categoria dichiarata; si applica l'unicità locale quando richiesta. Non si verifica ancora il target né la categoria ammessa del padre. Ambiguità dei pattern manifestate da un nuovo valore di riferimento restano errori della guida normativa, non violazioni del progetto.

L'identificativo scritto deve risolvere una categoria. Quando manca o non è stringa, la relativa violazione è riconosciuta dai controlli sui campi e il controllo identificativo non è valutabile; quando è stringa ma incongruente con i pattern si riconosce la violazione di formato senza dedurne una categoria. Il nome del file deve essere quello del template dichiarato; la collocazione è direttamente nella cartella dichiarata, senza sottocartelle o normalizzazione della grafia. Il confronto del percorso logico è esatto anche su filesystem insensibili al caso. Il nome convenzionale osservato del Project Framing seleziona il suo contratto distinto: metadati vietati e percorso esatto nella radice; non si applicano i campi ordinari. La presenza globale non è un controllo locale; per i Turtle si applica il contratto distinto (13.6.2).

I risultati immutabili conservano codice di violazione, requisito, descrizione, campo logico se pertinente, evidenze sorgente e origini normative. Le coordinate sono quelle del Markdown Service: si usa il fence per i campi YAML, l'intervallo del documento per metadati mancanti, un'evidenza di percorso senza intervallo quando non esiste un ancoraggio testuale pertinente. Non si fabbricano posizioni puntuali YAML. I risultati non contengono severità; la classificazione mediante il Diagnostic Service comune e le politiche esterne è separata dal riconoscimento (13.6.4).

Gli esiti logici sono `conform`, `nonconform` e `not-evaluable`. Un controllo può avere violazioni accertate e parti non valutabili contemporaneamente: lo stato espone le violazioni mentre l'indicatore di completezza conserva l'informazione sulla parte non verificata. I controlli non applicabili non sono inclusi. Completezza e conformità sono relative al profilo realmente eseguito, non certificano la conformità complessiva del documento o del progetto.

#### 13.6.2 Titolo, sezioni, Turtle e Verification

Il profilo `local-structure` comprende DV-S02–04 e DV-S06–09, con i controlli applicabili al contratto effettivo. Project Framing ha soltanto i controlli locali su metadati, posizione e Turtle. Se non esiste un mapping utilizzabile, il validatore non presume una categoria o una struttura ordinaria; se la categoria è irrisolta ma il mapping è disponibile valuta l'H1 del contratto comune e non presume le altre regole.

Il titolo è l'unico H1 al livello radice Markdown e segue direttamente il fence dei metadati salvo spaziature. La corrispondenza confronta il titolo scritto, compresi Unicode e markup inline, non il testo renderizzato. Le sezioni metodologiche sono gli H2 radice; i nomi si confrontano esattamente. Le intestazioni annidate e quelle rappresentate in esempi letterali non costituiscono sezioni metodologiche; H3 e livelli successivi possono organizzare il testo. Presenza, ripetizioni e ammissibilità delle sezioni derivano dai contratti.

Per uniformità con la selezione degli altri servizi, un fence Turtle utilizzabile ha info string normalizzata esatta `turtle`, apertura a colonna zero, contesto radice e chiusura riconosciuta dal Markdown Service. Il divieto di Turtle si applica alle occorrenze effettive di fence con linguaggio `turtle`, anche se non utilizzabili. Un fence Turtle richiesto ma malformato produce una violazione specifica; non viene dichiarato assente. Non si verifica qui la sintassi RDF né la semantica composta.

La sezione di Verification è quella indicata dal contratto. Una condizione è una voce di lista radice della sezione (ordinata o puntata); il prefisso della prima riga contiene un identificativo conforme al pattern, scritto in chiaro o delimitato da `**` o `__`, un separatore e un testo iniziale non vuoto. Il separatore canonico è il trattino lungo con spazi, come nell'esempio della sezione 10.4; sono ammesse anche le varianti con trattino medio/corto delimitate da spazi e i due punti seguiti da spazio. Il testo può proseguire nelle righe successive; le voci annidate, le citazioni e gli esempi non sono condizioni autonome. Il minimo conta le voci formalmente valide e l'unicità si verifica separatamente sugli identificativi riconosciuti. Non si richiede consecutività numerica né si deduce l'identificativo dal numero della lista.

Una sezione di Verification mancante o ripetuta non viene scelta arbitrariamente: l'esito specifico non è valutabile; i controlli H2 conservano le proprie osservazioni. Un fence radice non chiuso può nascondere parte della struttura; le assenze che non possono essere accertate rimangono non valutabili, mentre le violazioni già osservate vengono conservate. Le evidenze puntano ai titoli, fence, voci di lista o intervalli originali pertinenti, e alle origini dei contratti.

#### 13.6.3 Controlli globali e sufficienza del perimetro

Il profilo `project-structure` compone i risultati locali dei candidati acquisiti con gli esiti DV-S05 e DV-S10. Il chiamante dichiara esplicitamente se il perimetro fornito all'indice è completo (`complete`) o parziale (`partial`); il validatore non scopre autonomamente altri file, non trasforma l'acquisizione fisicamente completa in garanzia di copertura e non seleziona implicitamente documenti in base alle relazioni o ai contenuti RDF. Le sorgenti fallite rimangono nel risultato, distinte dalle violazioni documentali. I percorsi esclusi dall'indice non sono trattati come candidati.

Per DV-S05 i gruppi di occorrenze degli ID validi e delle chiavi di progressione sono quelli già indicizzati. La ripetizione di un ID valido in più documenti ordinari produce un finding con tutte le evidenze pertinenti. Anche una dichiarazione concorrente all'interno di un documento è evidenza della ripetizione scritta in documenti distinti: non viene scelta come identità effettiva. Più fence nello stesso documento sono già oggetto del DV-S02 locale, non costituiscono da soli due documenti. Gli ID non conformi al pattern restano violazioni locali di formato, non ID validi ai fini dell'unicità; il documento speciale non acquisisce un'identità ordinaria dai metadati che gli sono vietati. Non si assegnano identità a partire dai nomi dei file.

La chiave di progressione è univoca nel gruppo della categoria dichiarata: la ripetizione fra identificativi differenti di documenti distinti produce un finding specifico. Quando il gruppo ripete soltanto lo stesso ID si conserva il solo finding di ID duplicato. Nessuna regola specifica per una categoria o una generazione di chiavi è aggiunta dal validatore. Un perimetro parziale, una sorgente non acquisita o uno o più candidati ordinari privi di identità effettiva risolta rendono incompleto DV-S05, senza scartare conflitti osservati.

Per DV-S10 si usano il nome convenzionale, la posizione e la cardinalità dichiarati nella scheda del documento speciale. Il controllo della presenza richiesta riguarda l'esatto percorso logico nella radice; se il perimetro è completo e tale percorso non è né acquisito né registrato come fallito, l'assenza è accertata. Una sorgente fallita al percorso esatto non dimostra l'assenza. Il limite superiore conta tutti i candidati osservati con il nome convenzionale (anche con grafia non esatta o fuori posizione), senza scegliere arbitrariamente un candidato. Una sorgente fallita con nome convenzionale può impedire il completamento del controllo; fallimenti di altri percorsi non possono nascondere la sorgente al percorso esatto in un perimetro dichiarato completo. I controlli locali sulla posizione, sui metadati e sui Turtle dei candidati speciali non vengono duplicati. Un finding di assenza usa l'evidenza del percorso atteso senza inventare intervalli di testo; quello di duplicazione conserva i percorsi osservati.

Il risultato di progetto è completo soltanto con perimetro dichiarato completo, nessuna sorgente fallita e tutti gli esiti locali e globali valutabili. Una violazione accertata prevale nello stato logico globale; in sua assenza un risultato incompleto è `not-evaluable`. Queste condizioni non verificano l'esistenza dei target delle relazioni, la compatibilità delle categorie padre, i cicli gerarchici, la sintassi RDF o il soddisfacimento dei requisiti.

#### 13.6.4 Riconoscimento e classificazione

I findings strutturali immutabili conservano codice, requisito, descrizione, eventuale campo logico, evidenze sorgente e origini normative. L'adattatore `classify_structure_findings` prepara dizionari indipendenti e usa la funzione di classificazione del Diagnostic Service comune con la politica selezionata dal chiamante. Il catalogo strutturale e la politica di riferimento sono file YAML distinti in `diagnostics/`; la politica fornita classifica come errore le violazioni formali accertate. Non si carica automaticamente una politica, non si modifica lo stato logico in base alla severità e non si introducono fallback autonomi. Se manca la classificazione di un codice si applica il contratto di errore di configurazione del Diagnostic Service. L'incompletezza resta esposta negli esiti e nelle evidenze di sorgente fallita, non viene classificata come violazione inventata.

I record classificati sono trasportabili e mantengono gli intervalli Unicode originali o l'assenza esplicita di intervallo. Non sono ancora diagnostiche LSP: pubblicazione, conversione delle coordinate e associazione alla revisione corrente spettano all'integrazione editor. Il validatore strutturale rimane indipendente dal Relations Validator, da RDF e da VS Code.

<a id="doc-conformita-documentale-e-strumenti-relations-validator"></a>

### 13.7 Relations Validator

Il Relations Validator consuma le informazioni del Document Index, indipendentemente dallo Structure Validator (13.6). Verifica le relazioni documentali esplicite della sezione 8. La forma dei riferimenti, l'ammissibilità dei campi, la cardinalità locale e l'unicità degli elementi dichiarati di una lista ove richiesta dal contratto restano responsabilità strutturali. Il validatore relazionale non deduce nuove relazioni da RDF, gerarchia, somiglianze testuali o dipendenze indirette.

| ID | Requisito software |
|---|---|
| DV-R01 | Consumare Document Index e Schema Snapshot esistenti, senza acquisizioni ulteriori o invocazioni dello Structure Validator. |
| DV-R02 | Distinguere le occorrenze applicabili ai controlli relazionali da quelle formalmente non ammesse o non valutabili, senza eliminare le evidenze originali. |
| DV-R03 | Verificare la risoluzione dei riferimenti negli ID ordinari del progetto, distinguendo target osservato utilizzabile, ambiguo, non effettivo e assente accertato. |
| DV-R04 | Verificare i vincoli sui tipi di destinazione dichiarati dalla guida; Project Framing non appartiene alle relazioni ordinarie. |
| DV-R05 | Riconoscere gli autoriferimenti vietati per parent e dependsOn. |
| DV-R06 | Riconoscere i cicli delle relazioni parent osservate e risolvibili; i cicli dependsOn non costituiscono violazione. Non inferire nuove relazioni. |
| DV-R07 | Conservare la provenienza delle occorrenze, le dichiarazioni concorrenti, le identità non effettive e gli intervalli originari delle sorgenti e delle schede normative. |
| DV-R08 | Distinguere copertura dichiarata, acquisizione delle sorgenti e sufficienza delle identità; conservare violazioni accertate anche in presenza di incompletezza. |
| DV-R09 | Riutilizzare le categorie, i pattern e i vincoli documentali dichiarati, supportando le estensioni nei limiti del linguaggio normativo. |
| DV-R10 | Operare indipendentemente da VS Code, RDF e dai risultati dello Structure Validator. |
| DV-R11 | Separare riconoscimento e classificazione; utilizzare il Diagnostic Service comune e le politiche esterne. |

#### 13.7.1 Risoluzione dei riferimenti ed evidenze

Il servizio `resolve_document_references(index, *, scope)` usa tutte le occorrenze di relazione già osservate dall'indice, nell'ordine deterministico originale. Il chiamante dichiara `complete` oppure `partial`; neppure un indice fisicamente completo dimostra da solo che il perimetro sia l'intero progetto. La copertura è sufficiente per accertare l'assenza di un'identità ordinaria soltanto quando il perimetro è dichiarato completo, non esistono sorgenti fallite e tutti i candidati ordinari hanno una dichiarazione effettiva di identità riconosciuta. Non si presume un'identità dal nome o dalla cartella del file, né si esige che il resto del documento sia strutturalmente conforme per consultare le sue dichiarazioni.

Una relazione scritta in Project Framing, oppure in un campo non ammesso dal contratto effettivo, non è applicabile. Una sorgente ordinaria senza mapping effettivo unico o senza categoria riconosciuta non permette di valutare le sue relazioni. I valori stringa di riferimento che non rispettano i pattern dichiarati non sono trattati come target assenti: l'errore di formato resta strutturale. Gli elementi stringa osservati in una lista vengono considerati individualmente, senza inferire riferimenti da valori non stringa. Ogni occorrenza rimane accessibile, comprese quelle ripetute e non effettive.

Per ciascuna occorrenza applicabile si usa `DocumentIndex.resolve_identifier`. Eventuali dichiarazioni di identità contenute nel documento speciale sono evidenze di metadati non ammessi: non partecipano alla risoluzione delle identità ordinarie. Sono conservate separatamente come occorrenze escluse dalla risoluzione, senza mutare l'indice. Non si selezionano arbitrariamente dichiarazioni concorrenti. L'esito riguarda le osservazioni e il perimetro forniti:

| Stato | Significato |
|---|---|
| resolved | Un'unica dichiarazione ordinaria utilizzabile osservata. In un perimetro incompleto non garantisce l'unicità nel progetto. |
| missing | Nessuna dichiarazione ordinaria osservata, con copertura sufficiente per accertare l'assenza. |
| ambiguous | Più dichiarazioni ordinarie osservate; nessuna viene scelta, anche se alcune non sono effettive. |
| non-effective | Un'unica dichiarazione ordinaria osservata che non appartiene a un mapping effettivo unico. |
| not-evaluable | Sorgente senza identità/categoria utilizzabile oppure target non osservato senza sufficienza di copertura. |
| not-applicable | Occorrenza non soggetta alla risoluzione relazionale: ruolo vietato, documento speciale o riferimento formalmente non conforme. |

Il risultato immutabile conserva le occorrenze di relazione originarie, il risultato di risoluzione dell'indice per i target valutati, le eventuali occorrenze escluse per il documento speciale, gli errori di sorgente e i percorsi dei candidati ordinari con identità non risolta. Attraverso le occorrenze si possono ottenere le revisioni originali, i fence, l'eventuale indice scritto della voce della lista e le schede normative associate. Non si inventano posizioni puntuali YAML. Le dichiarazioni del target e le identità concorrenti sono le stesse istanze immutabili dell'indice.

La property `coverage_complete` distingue la sufficienza della copertura per le identità; `complete` indica anche se tutte le occorrenze applicabili sono valutabili nella fase di risoluzione. Una violazione potenziale confermata (assenza accertata o ambiguità) può essere pienamente valutabile; la completezza non è conformità. Un target `resolved` non garantisce la compatibilità della relazione, né la validità strutturale dei documenti. Le osservazioni confermate sono conservate anche quando la copertura è insufficiente.

La risoluzione è un passaggio indipendente dai controlli DV-R04–06 e dalla classificazione DV-R11. Gli esiti di risoluzione costituiscono la base per il riconoscimento delle violazioni relazionali, la navigazione e le viste documentali; l'interfaccia non costruisce un grafo di dipendenze né risolve relazioni indirette.

#### 13.7.2 Compatibilità delle categorie e autoriferimenti

Il servizio `check_reference_constraints(resolution)` consuma il risultato immutabile della risoluzione. Produce un `ReferenceConstraintCheck` per ogni occorrenza, nell'ordine originario, mantenendo lo stesso oggetto `ReferenceResolution`. Non ripete acquisizione, risoluzione, né controllo strutturale.

I due controlli sono indipendenti:

- **DV-R04 — compatibilità del padre:** su una relazione `parent` applicabile con target `resolved`, la categoria dichiarata del target deve appartenere a `hierarchy.parent.categories` del contratto effettivo della sorgente. Non si presume un padre o una categoria dal nome del file, dalla cartella o dal solo ID di destinazione non risolto. In presenza di target assente, ambiguo o non effettivo, la compatibilità non è valutabile; lo stato di risoluzione resta disponibile e non si inventa una seconda violazione. Su `dependsOn` non esiste un ulteriore vincolo di categoria nel profilo v3: l'appartenenza alle identità ordinarie è verificata dal resolver, senza applicare le regole del padre.
- **DV-R05 — autoriferimenti:** per entrambe le relazioni, quando il resolver ha accertato un'identità sorgente utilizzabile, il ruolo ammesso e la forma valida del riferimento, si confrontano l'ID dichiarato dalla sorgente e l'ID scritto del target. Una perfetta uguaglianza è un autoriferimento vietato, anche quando il target ha dichiarazioni concorrenti o il perimetro è parziale. Non viene scelto un documento ambiguo. ID differenti non costituiscono un autoriferimento, anche se condividono una chiave di progressione. Questo confronto non attesta che il target esista.

| Stato per controllo | Significato |
|---|---|
| conform | Il vincolo specifico è rispettato rispetto alle evidenze disponibili. |
| nonconform | Il vincolo specifico è violato rispetto alle evidenze disponibili. |
| not-evaluable | Il vincolo applicabile non è valutabile con le informazioni disponibili. |
| not-applicable | Il vincolo non si applica al ruolo o all'occorrenza (ad esempio un campo vietato o un riferimento formalmente non valido). |

Se una sorgente non ha una dichiarazione utilizzabile, non si valuta il padre né il confronto di identità; per le dipendenze il vincolo di categoria resta non applicabile. I vincoli locali di cardinalità, ammissibilità, formato e unicità delle liste ove richiesti restano responsabilità strutturali. Le occorrenze ripetute non sono deduplicate da questo servizio. Un solo riferimento può violare entrambi i vincoli: una categoria di padre non ammessa e l'uguaglianza dell'ID sono fatti distinti. Una categoria ricorsiva ammessa da un'estensione normativa non rende lecito un autoriferimento.

I controlli non certificano la completezza del progetto: un target osservato e utilizzabile in una selezione permette un controllo di categoria rispetto a quell'evidenza, non dimostra l'unicità globale. Le violazioni osservate non sono annullate da un fallimento di acquisizione non correlato. Il chiamante conserva il risultato della risoluzione per consultare i limiti di copertura; la conformità di un singolo vincolo non implica conformità delle relazioni o della struttura.

La provenienza della regola del padre è lo stesso contratto effettivo della sorgente; quella della categoria osservata è il contratto effettivo del target. Le dichiarazioni RDF non sono interpretate. I controlli individuali non eseguono visite del grafo e non classificano i finding. Il completamento del validatore utilizza i passaggi seguenti.

#### 13.7.3 Cicli gerarchici osservati

`find_hierarchy_cycles(resolution)` consuma i riferimenti `parent` applicabili con target ordinario risolto, senza ricostruire o rileggere il Document Index. I nodi sono i percorsi logici dei record effettivamente osservati; un target ambiguo o non effettivo non crea un arco arbitrario. Non si aggiungono archi transitivi né si consultano relazioni RDF. Una categoria di padre incompatibile non annulla un arco scritto e risolto: incompatibilità e ciclo sono violazioni indipendenti. Le relazioni `dependsOn` non entrano nella visita, anche se il grafo ottenuto mescolando i due ruoli avrebbe un ciclo.

L'esito contiene un `HierarchyCycle` per ogni ciclo ammesso alla visita con almeno due documenti, senza duplicazioni per rotazione o per cammini convergenti. Un autoriferimento diretto è già valutato dal requisito DV-R05 e non viene segnalato una seconda volta come ciclo. Ogni ciclo conserva i riferimenti immutabili ordinati nella direzione del padre; il target dell'ultimo è la sorgente del primo. La rappresentazione canonica inizia dal percorso logico lessicograficamente minore; i cicli sono ordinati per tale percorso. Un ramo entrante in un ciclo non ne diventa membro.

La presenza di un ciclo osservato può essere accertata anche con perimetro parziale o acquisizioni fallite. L'assenza di cicli nell'osservazione non dimostra l'assenza nel progetto quando la copertura è insufficiente o esistono padri applicabili non risolti. La visita termina senza necessità di ricorsione. Una categoria ricorsiva ammessa da un'estensione della guida può produrre una gerarchia ricorsiva aciclica; non rende ammissibile un ciclo tra le istanze.

#### 13.7.4 Esito relazionale di progetto

La Facade `validate_project_relations(index, *, scope)` esegue una sola volta ciascuno dei passaggi di 13.7.1–3 e restituisce `ProjectRelationsResult`, immutabile. Il risultato contiene `resolution`, `constraints`, `cycles` e la tupla di `findings`. I finding sono violazioni relazionali accertate, non classificazioni diagnostiche. I casi non applicabili e non valutabili restano osservabili nei risultati dei singoli passaggi: non diventano di per sé nuove violazioni.

| Codice di finding | Regola | Condizione accertata |
|---|---|---|
| DDTA-DOC-REFERENCE-MISSING | DV-R03 | Assenza di un'identità ordinaria in un perimetro utilizzabile completo. |
| DDTA-DOC-REFERENCE-AMBIGUOUS | DV-R03 | Identità ordinaria con più dichiarazioni concorrenti. |
| DDTA-DOC-REFERENCE-NON-EFFECTIVE | DV-R03 | Unica dichiarazione ordinaria osservata, senza mapping effettivo utilizzabile. |
| DDTA-DOC-PARENT-CATEGORY | DV-R04 | Categoria del padre risolto non ammessa dal contratto della sorgente. |
| DDTA-DOC-SELF-REFERENCE | DV-R05 | Identità sorgente e target scritto uguali, per un riferimento applicabile. |
| DDTA-DOC-PARENT-CYCLE | DV-R06 | Ciclo gerarchico osservato con almeno due documenti. |

Il finding per una dichiarazione non effettiva identifica un difetto accertato di utilizzabilità del target, non la sua assenza; il controllo rimane incompleto e il validatore non produce una seconda violazione di compatibilità. L'eventuale problema strutturale del documento target è un fatto distinto, in carico allo Structure Validator. Analogamente un'identità ambigua costituisce una violazione di risoluzione e non autorizza la scelta arbitraria di una categoria o di un arco.

Gli esiti per riferimento vengono aggregati nell'ordine dell'indice, con precedenza risoluzione, compatibilità, autoriferimento; seguono i finding dei cicli nell'ordine canonico. Un ciclo produce un finding con tutte le occorrenze partecipanti. Le occorrenze ripetute non sono deduplicate: la violazione locale di unicità della lista, se richiesta, resta strutturale.

`coverage_complete` riprende la sufficienza della copertura delle identità già definita dal resolver. `cycle_complete` richiede tale copertura e che tutti i riferimenti parent applicabili siano risolti. `complete` richiede inoltre la completezza di risoluzione e l'assenza di vincoli individuali non valutabili. Le occorrenze non applicabili non sono considerate vincoli mancanti: una conformità relazionale resta distinta dalla conformità strutturale.

| Stato | Significato |
|---|---|
| nonconform | Almeno una violazione osservata, anche se l'esito è incompleto. |
| conform | Nessuna violazione osservata e tutti i controlli relazionali applicabili valutabili nel perimetro completo. |
| not-evaluable | Nessuna violazione accertata, ma valutazione non completa. |

Un riferimento dependsOn mancante in perimetro utilizzabile completo viola una regola, senza impedire la valutazione completa delle altre relazioni. Un padre mancante o ambiguo, invece, lascia non valutabili anche compatibilità e completezza del grafo dei padri. La completezza non è una misura del numero di violazioni. Le sorgenti fallite e i percorsi con identità non risolta restano consultabili nel risultato di risoluzione.

Ogni `RelationFinding` conserva codice, requisito, messaggio, ruolo documentale, riferimenti originali, tuple di evidenze e origini delle dichiarazioni normative pertinenti. L'evidenza di un riferimento contiene percorso, source ID, intervallo semiaperto dell'intero fence, ID, campo, indice del fence e indice della voce di lista ove presente; le dichiarazioni dei target sono evidenze con ruolo distinto, comprese quelle del documento speciale escluse dal resolver. Per i cicli, ogni sorgente del ciclo è anche il target risolto del membro precedente: si conserva una evidenza di riferimento per membro, oltre a eventuali dichiarazioni escluse. Non si fabbricano intervalli puntuali YAML né nuove relazioni. Le origini normative locano i contratti comune, di categoria e speciale pertinenti, senza affermare di aver localizzato il singolo enunciato della regola.

#### 13.7.5 Classificazione diagnostica

`classify_relation_findings(findings, policy)` adatta i finding immutabili al Diagnostic Service comune. Il catalogo relazionale `diagnostics/relations-catalog.yaml` contiene esclusivamente i sei codici relazionali, disgiunti da quelli strutturali; `diagnostics/relations-default-policy.yaml` è la politica di riferimento esplicitamente selezionabile. Il riconoscimento non carica, non sceglie e non incorpora una politica di severità. La politica fornita classifica tali violazioni come errori, ma una politica diversa non modifica stato logico, completezza o evidenze. Una classificazione mancante usa l'esito di configurazione del Diagnostic Service, non un fallback implementato dal validatore.

I record di trasporto sono dizionari nuovi serializzabili in JSON con gli stessi campi generali delle diagnostiche strutturali, più ruoli e indici logici delle evidenze relazionali. Non si pubblicano diagnostiche LSP in questa API. La validazione relazionale standalone resta indipendente da VS Code, RDF e dallo Structure Validator; il successivo adattamento nell'unico Language Server DDTA e la qualificazione GUI appartengono alle attività di integrazione.


<a id="doc-conformita-documentale-e-strumenti-navigazione-esplicita-dei-documenti"></a>

### 13.8 Navigazione esplicita dei documenti

La navigazione documentale opera su una revisione immutabile del Document Index. Le dichiarazioni scritte e la loro risoluzione non vengono ricostruite a partire dal filesystem, dalle categorie codificate nel programma o dalle triple RDF. Il servizio permette di individuare un insieme di documenti pertinenti ad una responsabilità o ad una scelta, mantenendo distinguibili la gerarchia e le dipendenze dichiarate. Non certifica la conformità della selezione e non richiede la conformità del progetto come precondizione.

| Requisito | Contratto |
|---|---|
| DN-01 | Riutilizzare Document Index, resolver e controlli individuali di compatibilità e autoriferimento; offrire interrogazioni ripetibili sulla stessa vista senza nuova acquisizione o risoluzione. |
| DN-02 | Distinguere le quattro direzioni: ascendenti, discendenti, dipendenze dichiarate, documenti dipendenti. Non combinare implicitamente ruoli o direzioni. Project Framing non acquisisce archi virtuali. |
| DN-03 | Partire da uno o più percorsi logici esatti acquisiti; richiedere una profondità massima esplicita, anche illimitata. Zero significa solo le sorgenti iniziali. Percorsi sconosciuti e parametri non supportati sono rifiutati. |
| DN-04 | Visitare ogni documento al più una volta, anche con cicli; mantenere la distanza minima dai punti di partenza e un ordine deterministico. L'attraversamento non implica una nuova relazione diretta. |
| DN-05 | Attraversare solo riferimenti applicabili, risolti, non autoriferiti e compatibili con le regole del rispettivo ruolo; conservare le osservazioni non utilizzabili. Non scegliere target ambigui e non inferire archi inversi da soli ID scritti. |
| DN-06 | Conservare gli oggetti sorgente, le occorrenze, gli esiti e la provenienza dell'indice; rendere immutabili vista e risultato, senza riscrivere i documenti o creare nuove dichiarazioni. |
| DN-07 | Dichiarare il perimetro di acquisizione, mantenere i suoi limiti, distinguere il limite di visita dai riferimenti bloccati. Una selezione non è prova di completezza né di conformità. |

#### 13.8.1 Direzioni e limite di esplorazione

La Facade `build_document_navigation(index, *, scope)` prepara una vista di navigazione con gli esiti del resolver e dei controlli individuali DV-R04–05. La vista conserva tutte le occorrenze uscenti per percorso sorgente. Le occorrenze entranti per percorso target sono associate solo a destinazioni risolte, anche se il vincolo di categoria o di autoriferimento risulta violato. Un riferimento ambiguo rimane consultabile tra le osservazioni scritte dell'indice (`find_incoming` per ID), ma non diventa un arco inverso verso uno dei file concorrenti.

La Facade `walk_documents(navigation, seeds, *, direction, max_depth)` attraversa **una sola** direzione per invocazione:

| Direzione | Riferimenti | Significato |
|---|---|---|
| ancestors | parent, verso il target | Risalita della gerarchia di appartenenza |
| descendants | parent, verso la sorgente | Approfondimento lungo i figli |
| dependencies | dependsOn, verso il target | Condizionamenti dichiarati |
| dependents | dependsOn, verso la sorgente | Documenti potenzialmente da riesaminare |

La profondità conta gli archi attraversati, non una categoria metodologica fissa. Il livello zero contiene i percorsi iniziali; con uno si raggiungono solo i vicini diretti; `None` chiede esplicitamente la visita senza limite di profondità. La visita termina comunque in un indice finito. I percorsi di partenza ripetuti vengono deduplicati e ordinati esattamente; l'insieme vuoto non seleziona il progetto intero. I documenti sono restituiti in ordine di visita per ampiezza: a parità di distanza conta l'ordine di espansione deterministico degli archi originari, non una priorità progettuale.

Una risalita da un FR verso la Decision e l'MR non scende automaticamente nei rami adiacenti. Per un contesto verticale che includa anche gli approfondimenti del FR, si possono combinare due visite separate dal FR (ascendenti e discendenti); i servizi di selezione (§13.9–13.10) precisano la composizione di tali insiemi, i filtri di natura e categoria e il contesto ascendente. Un collegamento indiretto attraverso più archi dependsOn può suggerire un riesame, non è una dipendenza diretta aggiunta al grafo.

#### 13.8.2 Evidenza, limiti e documenti non conformi

Ogni visita trattiene il DocumentRecord originario e la distanza minima. `traversed` conserva le occorrenze degli archi utilizzabili esaminati durante l'espansione, anche se il vicino era già stato raggiunto; `blocked` conserva quelle esaminate nella direzione richiesta ma non attraversabili. Le ripetizioni scritte non sono cancellate; la deduplicazione riguarda solo i documenti visitati. Le visite che raggiungono la profondità massima sono disponibili tramite `boundary`: non sono espanse e la loro presenza non dice che esistano ulteriori archi. Il risultato conserva la vista e quindi tutti gli esiti originali, comprese le osservazioni che non erano pertinenti alla direzione richiesta.

Un documento scelto per percorso può essere incompleto. Si può consultarlo anche se la sua identità non è utilizzabile; ciò non autorizza a indovinare destinazioni. Un padre risolto ma incompatibile con la categoria dichiarata è consultabile come evidenza bloccata. Non si aggiungono diagnostiche né si esegue il giudizio globale dei validatori. Una gerarchia ciclica eventualmente ammessa dai vincoli individuali di categoria di un'estensione rimane una violazione DV-R06: la visita termina senza nascondere le sue occorrenze o certificare la gerarchia.

La copertura appartiene alla risoluzione conservata, anche se la visita è limitata a pochi documenti. Le sorgenti fallite e le identità non risolte restano disponibili. Il risultato non possiede un flag di conformità o di completezza del modello selezionato. Generazione, selezione semantica per individui RDF, composizione Turtle, interfaccia editor e visualizzazione restano operazioni distinte.


<a id="doc-conformita-documentale-e-strumenti-composizione-delle-selezioni-documentali"></a>

### 13.9 Composizione delle selezioni documentali

La selezione delle fonti è distinta dalla navigazione che le individua. Una selezione può unire fonti esplicitamente richieste e risultati di più visite indipendenti della stessa revisione. Può ad esempio restituire il contesto verticale di un FR (ascendenti e approfondimenti), aggiungervi esplicitamente documenti condizionanti e filtrare le categorie da presentare. Non trasforma tali combinazioni in nuove relazioni. La natura funzionale o di sicurezza è una dimensione ulteriore, da distinguere dalla categoria: due FR della stessa categoria possono avere natura diversa. I collegamenti derivati dagli individui RDF non appartengono alla navigazione documentale esplicita.

| Requisito | Contratto |
|---|---|
| DL-01 | Selezionare per percorsi logici esatti; richieste vuote selezionano l'insieme vuoto. Il perimetro osservato intero può essere selezionato esplicitamente. Non risolvere implicitamente ID o percorsi sconosciuti. |
| DL-02 | Comporre per unione visite già eseguite, senza espandere nuovamente o mescolare implicitamente le direzioni di visita. |
| DL-03 | Un solo candidato per percorso, ordine deterministico e immutabilità; mantenere tutte le contribuzioni originarie e distinguere la richiesta diretta dalle visite. |
| DL-04 | Filtrare le categorie dichiarate nel contratto corrente, senza inferirle da cartelle o nomi in conflitto. Le categorie non risolte sono distinguibili da quelle escluse; senza filtro restano consultabili. |
| DL-05 | Project Framing è un candidato separato dalle categorie ordinarie; può essere mantenuto o escluso esplicitamente, ma non aggiunto implicitamente. |
| DL-06 | Unire esclusivamente risultati della stessa vista e revisione del progetto; rifiutare sorgenti e visite incompatibili. |
| DL-07 | Mantenere i candidati esclusi con la causa, le visite originali con i rispettivi limiti, e il perimetro della risoluzione; non certificare completezza o conformità della selezione. |

#### 13.9.1 Unione esplicita, filtri e provenienza

La Facade `select_documents(navigation, *, paths=(), walks=(), categories=None, include_project_document=True)` restituisce un `DocumentSelection` di sola lettura. `paths` è una raccolta di percorsi esatti già acquisiti; `walks` contiene risultati di `walk_documents` sulla medesima istanza di vista. Si conserva l'ordine delle visite fornite e, per ogni candidato, il riferimento alla visita originale e il relativo indice nella raccolta di input. Gli input non generano una nuova visita. Un percorso raggiunto in più modi è un unico candidato con tutte le evidenze; la richiesta diretta, qualora presente, è esplicita. Le osservazioni sono ordinate per percorso esatto, non per categoria, distanza o priorità progettuale.

L'allowlist `categories` usa le chiavi esatte delle categorie dello snapshot normativo. `None` disabilita il filtro; una raccolta vuota non ammette alcuna categoria ordinaria. Un nome di categoria non dichiarato è un errore della richiesta e non una selezione silenziosamente vuota. Il filtro riguarda soltanto la categoria derivata dall'identità dichiarata, non stabilisce conformità di struttura, unicità dell'ID, natura, o appartenenza a una specifica prospettiva. Project Framing è trattato separatamente: se già candidato, è mantenuto con `include_project_document=True` anche quando si applica un filtro di categoria; altrimenti è escluso con la relativa causa. Non viene aggiunto da tale flag.

I filtri sono applicati **dopo** la formazione dell'insieme candidato. Se si esplora un MR per due archi e poi si seleziona la categoria FR, l'esclusione dalla vista delle Decision intermedie non impedisce di raggiungere i FR. Il documento attraversato resta nella provenienza. Questa modalità non è un'opzione di interruzione della visita su un ramo; eventuali future regole di espansione condizionata dovranno dichiararlo esplicitamente. Una selezione funzionale non si ottiene assumendo che tutti i FR abbiano natura funzionale.

Ogni `DocumentSelectionItem` conserva il record esatto e le contribuzioni delle visite (`walk_index`, `visit`). Non si inventano categorie o evidenze per documenti in lavorazione. La property `included` identifica il superamento dei filtri. La causa `exclusion` è assente se il candidato è incluso, altrimenti assume `category-mismatch`, `category-unresolved` o `project-document-excluded`. Il risultato espone tutte le osservazioni in `items`, i due sottoinsiemi in `included` ed `excluded`, e i record inclusi in `documents`. Tali esiti sono relativi a una richiesta di presentazione: non costituiscono diagnostiche.

La vista e tutte le visite originali rimangono accessibili, anche se tutti i candidati sono esclusi. Le informazioni di copertura, le sorgenti fallite e i riferimenti bloccati non sono cancellati dalla selezione; le visite al limite di profondità mantengono il proprio significato originario. La validazione globale conserva un perimetro indipendente. Le regole dichiarative della natura e delle prospettive sono acquisite come specificato in §13.10. La risoluzione della natura ereditata (§13.10.3), l'applicazione delle prospettive e l'arricchimento RDF appartengono a operazioni distinte.


<a id="doc-conformita-documentale-e-strumenti-natura-e-prospettive-documentali-linguaggio-normativo-versione-3"></a>

### 13.10 Natura e prospettive documentali — linguaggio normativo versione 3

La categoria individua il contratto strutturale; la natura individua la prospettiva metodologica alla quale appartiene il documento. Queste dimensioni sono distinte. Si evita di aggiungere un metadato di natura ai documenti: la regola appartiene alla guida normativa. La versione operativa del linguaggio è 3, senza lettori di compatibilità con versioni precedenti. I campi, le sezioni, le identità ammesse, le progressioni e le relazioni dei documenti di progetto mantengono il significato già definito.

#### 13.10.1 Strategie dichiarative di natura

Il record comune dichiara `natures`, una lista non vuota di nomi stringa distinti, e `perspectives`, una mappa non vuota di prospettive nominate. Ogni categoria dichiara un unico mapping `nature`, nelle forme supportate:

| mode | Altri campi richiesti | Interpretazione |
|---|---|---|
| fixed | value | Valore appartenente al dominio comune. |
| identityGroup | group, values | Nome di un gruppo già presente in identity.pattern; mappa non vuota dai valori catturati a nature dichiarate. |
| inheritParent | Nessuno | Valore da determinare consultando il padre realmente risolto. La categoria deve ammettere il campo parent. |

Le tre forme sono disgiunte. Non sono ammessi chiavi sconosciute, fallback impliciti o una seconda espressione regolare di estrazione della natura. Il gruppo nominato `nature` del pattern della Decision sostituisce il precedente gruppo posizionale dello stesso dominio; il pattern di progressione rimane indipendente e invariato. Il nome del gruppo e la mappa provengono dal contratto, non dal codice. Il loader verifica l'esistenza del gruppo e il dominio dei valori, senza dimostrare la copertura di tutte le possibili stringhe di espressioni regolari arbitrarie. Un ID concreto valido per cui il gruppo non partecipa al match oppure non ha un valore mappato produce `DocumentSchemaError` nel campo `nature.values`: non riceve una natura presunta.

Un contratto ereditario deve avere almeno una possibile catena di categorie ammesse verso una categoria con natura locale. La possibilità non implica che il padre sia disponibile in un progetto concreto; anche un padre facoltativo può fornire una natura, quando è risolto. I cicli tra categorie con alternative finite rimangono supportati; i cicli tra documenti non forniscono una natura per inferenza arbitraria. La risoluzione effettiva usa gli stessi riferimenti parent applicabili, risolti, compatibili e non autoriferiti della navigazione. Non si ricava la natura dal solo ID scritto di un padre assente o ambiguo. Project Framing conserva il contratto discorsivo separato: non è una categoria ordinaria e non ha una natura sintetica.

Per un ID valido, `DocumentTypeSchema.local_nature(identifier)` restituisce la natura locale in caso di fixed o identityGroup; restituisce `None` esclusivamente quando la dichiarazione richiede la risoluzione del padre. Il valore None non equivale a comune. Un ID non conforme al contratto è rifiutato. Questa interrogazione della specifica non certifica esistenza, unicità o validità strutturale del documento di progetto. Le osservazioni effettive di natura sono responsabilità del servizio specificato in §13.10.3.

#### 13.10.2 Prospettive, documenti primari e contestuali

Ogni prospettiva nel record comune dichiara tutti e tre i campi:

| Campo | Valori supportati | Significato |
|---|---|---|
| primaryNatures | Lista non vuota di nature dichiarate, oppure scalare all | Nature dei documenti primari; all vale per qualsiasi natura risolta del dominio corrente. |
| ancestorContext | Booleano | Chiede esplicitamente di includere gli ascendenti gerarchici pertinenti ai primari. |
| includeUnresolved | Booleano | Conserva i candidati ordinari di natura non risolta distinguendoli dai primari di natura accertata. |

Non esiste un elenco di nomi di prospettiva nel motore. Con le dichiarazioni attuali, la prospettiva functional comprende i primari common e functional; security comprende i primari security e richiede il loro contesto ascendente; integrated comprende tutte le nature risolte e mantiene consultabili i candidati con natura non risolta. Un errore normativo non viene declassato a semplice natura non risolta.

La prospettiva si applica a una selezione di sorgenti esplicitamente preparata (§13.9). Per security, ad esempio, SR-004 può essere primario anche se il suo padre FR-018 ha natura funzionale. In tal caso FR-018, DEC-004-FUN e MR-002, se raggiungibili, sono documenti contestuali. Non diventano Security Requirements e non cambiano natura. Un altro ramo dello stesso MR non entra automaticamente nella vista.

La politica ancestorContext, quando scelta, autorizza la risalita dagli effettivi documenti primari in quella stessa vista di navigazione, anche verso un ascendente osservato che non apparteneva alla selezione candidata iniziale. Tale inclusione deve rimanere distinguibile come contestuale, non modifica il perimetro di acquisizione e non aggiunge nuovi primari. Non si eseguono ricerche nel filesystem, discese verso rami fratelli né espansioni di dependsOn implicite. Se un padre non è utilizzabile, il limite e l'evidenza devono restare consultabili. Un documento già primario conserva il relativo ruolo; si mantiene la provenienza delle richieste di contesto. Il flag includeUnresolved non costituisce un'autorizzazione a inferire una natura o a espandere il contesto da un candidato non risolto. Il documento speciale rimane gestito dall'esplicita scelta di presentazione del servizio di selezione.

Le dichiarazioni riguardano selezioni di documenti e non la visibilità di nodi RDF, l'esportazione Turtle o la grafica. Una vista di sicurezza può includere conoscenza funzionale necessaria per comprendere un obbligo di sicurezza. L'omissione di altri documenti non dimostra l'assenza di funzionalità dal progetto e non riduce il perimetro della validazione globale.

Il loader v3 e la determinazione locale DS-13 alimentano il servizio di risoluzione effettiva (§13.10.3). L'applicazione delle regole di prospettiva (§13.10.4) costituisce un'operazione separata. I contratti dichiarativi sono una sola fonte normativa per tali servizi; non sono ancora generati documenti o completamenti LSP da queste nuove regole.


#### 13.10.3 Risoluzione della natura effettiva

Il servizio `resolve_document_natures(navigation)` prepara uno snapshot di
natura, riutilizzando integralmente la vista di navigazione del §13.8.
Non seleziona documenti, non applica prospettive e non esegue validazioni.

| ID | Requisito software |
|---|---|
| NT-01 | Produrre una osservazione per ogni record fisico acquisito, in ordine di indice, anche senza identità effettiva. Project Framing è not-applicable indipendentemente da eventuali metadati ordinari impropri. |
| NT-02 | Applicare la regola locale del contratto effettivamente dichiarato; non dedurre la natura da nome file, directory o identità presunta. Una natura locale non certifica la conformità o l'unicità globale dell'ID. Un mapping normativo incompleto è un errore, non un esito ordinario irrisolto. |
| NT-03 | Ereditare la natura tramite il singolo padre osservato e utilizzabile secondo le medesime condizioni della navigazione. Non seguire dependsOn. Una natura locale termina la catena senza richiedere la natura del padre. |
| NT-04 | Distinguere le cause di mancata determinazione; non inferire natura da un padre assente, ambiguo, non effettivo, incompatibile o autoriferito. Conservare la risoluzione e i controlli originari. |
| NT-05 | Terminare anche su catene profonde e cicli di ereditarietà. Distinguere membri del ciclo e documenti che dipendono da una natura non risolta. |
| NT-06 | Esporre esiti immutabili, interrogabili per percorso esatto; conservare record, vista, controlli originali e provenienza della catena senza riacquisizione o seconda risoluzione dei riferimenti. |
| NT-07 | Rispettare il perimetro dichiarato e le sorgenti fallite della vista; nessun record fittizio, nessun accesso a sorgenti esterne, nessuna asserzione di completezza o conformità di progetto. |

L'esito `resolved` ha una natura dichiarata; `unresolved` non ha natura
e mantiene una causa esplicita. `not-applicable` è riservato al documento
speciale, senza natura né causa di mancata risoluzione ordinaria.

| Causa | Significato |
|---|---|
| identity-unresolved | Nessuna singola identità ordinaria dichiarata interpretabile dal contratto. |
| parent-not-observed | La regola richiede ereditarietà ma l'indice non dispone di una osservazione stringa del padre (anche per un campo facoltativo assente). |
| parent-unusable | Le osservazioni del padre non identificano un singolo arco utilizzabile. I controlli originali dettagliano risoluzione, compatibilità e autoriferimento. |
| parent-nature-unresolved | Il padre è utilizzabile ma non fornisce una natura risolta. |
| inheritance-cycle | Il documento appartiene a un ciclo di archi utilizzabili sui quali la natura deve essere ereditata. |

Non si confondono i cicli di ereditarietà con tutti i cicli gerarchici:
se una dichiarazione locale termina la catena, la natura può essere risolta
anche se il Relations Validator rileva un problema nella gerarchia.
Un padre osservato e utilizzabile in un perimetro parziale può fornire
la natura; ciò non prova l'unicità del riferimento oltre il perimetro.
I controlli e la copertura originali restano consultabili.

Il risultato conserva per ogni ereditarietà il padre realmente utilizzato
(`inherited_from`) e i controlli originali (`parent_checks`), compresi
quelli inutilizzabili. Il metodo `trace(project_path)` segue esclusivamente
i padri utilizzati e si arresta prima della ripetizione di un percorso.
La sorgente normativa è accessibile tramite il contratto del record; il
riferimento è accessibile tramite il controllo originario. Nessun grafo RDF
del progetto o dell'organizzazione documentale viene generato qui.


#### 13.10.4 Applicazione delle prospettive documentali

La Facade `apply_document_perspective(selection, natures, *, perspective)`
riceve una selezione (§13.9) e lo snapshot delle nature (§13.10.3) riferiti
alla stessa istanza di navigazione. Il nome esatto della prospettiva
identifica una dichiarazione del contratto comune corrente. Non esiste
un filtro implicito per prospettiva né un valore di default.

| ID | Requisito software |
|---|---|
| DP-01 | Applicare una prospettiva nominata a una selezione esplicita e a nature della stessa revisione. Rifiutare nomi ignoti, snapshot incompatibili e record estranei. Una selezione vuota resta vuota. |
| DP-02 | Individuare i primari soltanto tra i candidati ordinari inclusi dalla selezione base con natura risolta ammessa da primaryNatures. Conservare separatamente gli irrisolti inclusi da includeUnresolved; non promuoverli a primari nemmeno con all. |
| DP-03 | Quando ancestorContext è vero, raggiungere esclusivamente gli ascendenti utilizzabili dei primari originali, anche se esterni alla selezione base o filtrati per categoria; mantenere i primari già tali e non promuovere gli ascendenti. Non espandere altri rami, dipendenze o candidati irrisolti come radici implicite. |
| DP-04 | Conservare Project Framing solo se incluso dalla selezione base, con ruolo separato; non usarlo come radice o destinazione del contesto, né attribuirgli una natura ordinaria. |
| DP-05 | Riutilizzare la navigazione esistente per gli ascendenti; mantenere le evidenze bloccate e terminare anche con gerarchie profonde o cicliche. |
| DP-06 | Produrre un solo esito immutabile per percorso, in ordine deterministico, mantenendo tutti i candidati originali anche esclusi, la natura originale, la selezione base e la provenienza di ogni richiesta di contesto. |
| DP-07 | Non riacquisire sorgenti, risolvere nuovamente le relazioni o eseguire validazioni; conservare perimetro, limiti ed errori di acquisizione. Il risultato non certifica la completezza o conformità della conoscenza. |
| DP-08 | Interpretare esclusivamente le opzioni e le nature dichiarate nel contratto; nuove prospettive conformi e nuovi valori di natura non richiedono rami Python specifici. |

Il calcolo avviene in due fasi. Prima viene applicato il filtro di natura
ai candidati già inclusi dalla selezione base. Quindi, se richiesto dal
contratto della prospettiva, si espande il contesto ascendente dai primari
così ottenuti. Una richiesta di contesto può recuperare un ascendente
escluso dal filtro di categoria base; tale esclusione rimane consultabile
come evidenza della richiesta originale. Non si aggiungono primari durante
la seconda fase, neppure per un ascendente che abbia natura primaria.

| Ruolo | Significato |
|---|---|
| primary | Candidato incluso dalla base di natura risolta ammessa. |
| context | Ascendente utilizzabile richiesto da almeno un primario, che non è già primario. |
| unresolved | Candidato base di natura irrisolta conservato per includeUnresolved, non raggiunto come contesto. |
| project-document | Documento speciale mantenuto dalla selezione base. |

Ogni item ha al massimo un ruolo. Quando un ascendente già primario è
richiesto da un altro primario, conserva il ruolo primary e tutte le
contribuzioni contestuali. Se un ascendente ha natura non risolta, il
ruolo context prevale sulla semplice conservazione unresolved; la natura
resta irrisolta. Il flag includeUnresolved governa soltanto la conservazione
di candidati ordinari irrisolti, non la percorribilità degli archi
gerarchici. L'esclusione di un candidato dalla presentazione è indicata
da ruolo assente e da `base-excluded`, `nature-mismatch` oppure
`nature-unresolved`. Nel primo caso il motivo dettagliato è disponibile
nell'item base. Il ruolo non è una categoria o una natura del documento.

`DocumentPerspective` conserva `selection`, `natures`, `name`, `policy`,
`items` e `context_walks`. Espone `primary`, `contextual`, `unresolved`,
`project_documents`, `included`, `excluded` e `documents`. La property
unresolved riguarda il ruolo di presentazione, non tutti i documenti
con natura irrisolta: questi ultimi possono anche essere contestuali
o esclusi e sono interrogabili mediante nature_resolution.

Ogni `PerspectiveItem` conserva `base_item` (assente se il record è stato
raggiunto soltanto attraverso il contesto), `nature_resolution`, `role`,
`exclusion` e `context_contributions`. Ogni contributo collega la visita
originale alla relativa richiesta di risalita da un solo primario, con
distanza e archi utilizzati/bloccati; lo stesso ascendente può essere
pertinente a più primari. L'item conserva la natura effettiva del record,
non un valore riassegnato dalla vista. Le richieste di contesto sono
ordinate per percorso del primario; gli item per percorso della sorgente.
La visita iniziale non costituisce un proprio contributo contestuale.

Le prospettive sono viste di sorgenti, non filtri RDF. La composizione
Turtle, la consultazione semantica e la visualizzazione restano operazioni
distinte; gli output aggregati non sostituiscono le sorgenti originali.


<a id="doc-conformita-documentale-e-strumenti-dominio-dichiarativo-per-la-generazione-assistita"></a>

### 13.11 Dominio dichiarativo per la generazione assistita

Il contratto di categoria può contenere `identity.generation`. È facoltativo:
la sua assenza non rende invalido un identificativo scritto manualmente e
non autorizza a inventare una progressione. I pattern di identità e le chiavi
di progressione restano i criteri di verifica, anche per gli ID proposti.
Project Framing mantiene il nome fisso e non adotta questa regola.

| ID | Requisito software |
|---|---|
| DS-15 | Acquisire immutabilmente una regola di costruzione finita, esplicita e indipendente dalle categorie note; rifiutare i costrutti non supportati con provenienza normativa. |
| DS-16 | Qualificare ogni ID del dominio dichiarato rispetto a identità, categoria, nome file, natura locale e chiave; produrre gruppi ordinati senza ambiguità, con un'unica chiave per numero e chiavi distinte tra numeri. |

`template` contiene una sola occorrenza di `{number}`; può contenere una sola
occorrenza di `{variant}` se e solo se è dichiarata la lista `variants`, non
vuota e priva di duplicati. I caratteri letterali e le varianti sono
limitati a lettere ASCII, cifre, trattino e underscore. Non sono supportati
espressioni, accessi ad attributi, conversioni o altri token di formattazione.
`first` e `last` sono interi non negativi inclusivi e ordinati; `width` è
la larghezza decimale con riempimento di zeri (da 1 a 9). Il massimo numero
deve essere rappresentabile nella larghezza. Per limitare l'enumerazione,
ogni categoria può dichiarare al massimo 10.000 identificativi (numero di
ordinali moltiplicato per il numero di varianti, se presenti).
I nomi generati devono essere componenti portabili di percorso, con
lunghezza del nome file non superiore a 255 caratteri ASCII.

Il loader verifica la forma della dichiarazione durante l'acquisizione.
L'operazione esplicita `generation_domain(schema, category)` qualifica
l'intero dominio finito prima di restituirlo. Come per i pattern generali,
un errore concreto tra regole interagenti è un errore normativo, non una
diagnostica sul documento progettuale. La categoria deve coincidere con
quella risolta dall'intera guida; la natura locale deve essere interpretabile
se non ereditata. Non sono restituiti domini parziali in caso di errore.
Non sono ammessi nomi generati equivalenti ignorando le maiuscole,
né nomi coincidenti con quello del documento speciale.
Le varianti alternative di uno stesso numero devono condividere una chiave
di progressione; numeri distinti non possono condividere tale chiave.
Per DEC, 004-FUN e 004-SEC sono alternative dello stesso gruppo DEC-004,
non due progressioni indipendenti.

La qualificazione del dominio non sceglie un ID disponibile e non usa
l'indice di progetto. La scelta assistita (§13.12) è un servizio separato basato
sulle occorrenze indicizzate, non su una scansione autonoma o sui soli
documenti validi. Una categoria priva di regola resta utilizzabile
manualmente; il dominio costruttivo non sostituisce il pattern di validazione.


<a id="doc-conformita-documentale-e-strumenti-suggerimento-degli-identificativi"></a>

### 13.12 Suggerimento degli identificativi

Il servizio `suggest_identifiers(index, category, *, scope, variant=None)`
usa soltanto il Document Index della revisione corrente e il dominio
qualificato del contratto. La proposta non assegna, non riserva e non
scrive alcun identificativo. La scelta resta al progettista.

| ID | Requisito software |
|---|---|
| DG-01 | Riutilizzare il dominio DS-15/16 e lo snapshot DI; nessun parsing, accesso al filesystem o logica per categorie note. |
| DG-02 | Conservare come occupazione prudenziale tutte le occorrenze pertinenti, anche non effettive, e i nomi file riconoscibili; distinguere dichiarazioni, nomi e alias portabili. |
| DG-03 | Proporre il primo ordinale dichiarato se il dominio non ha occupazioni, altrimenti il primo ordinale superiore al massimo osservato; non riusare i vuoti. |
| DG-04 | Tutte le varianti condividono la progressione della categoria; la variante richiesta filtra soltanto le alternative del prossimo ordinale. |
| DG-05 | Richiedere l'asserzione esplicita di perimetro completo; non proporre ID se l'acquisizione o la lettura delle dichiarazioni è incompleta. |
| DG-06 | Distinguere le categorie a identificazione manuale, gli ordinali non interpretabili e l'esaurimento; non indovinare o estendere il dominio. |
| DG-07 | Restituire proposte immutabili legate all'indice originale, con percorso dichiarato e riferimenti entranti osservati, senza effetti sulla validazione o sulle sorgenti. |

L'occupazione considera i gruppi di chiavi di progressione già indicizzati
per la categoria, comprese le dichiarazioni concorrenti o non conformi.
I nomi file riconosciuti costituiscono evidenza separata, anche se il
documento è vuoto, collocato in una cartella diversa o dichiara un ID
differente. Gli alias con confronto casefold di un ID o nome generabile
sono conservati come occupazione prudenziale, non come nuove identità
valide. Si considerano anche i percorsi esclusi dall'indice dei candidati.
Una chiave realmente osservata e non rappresentata dal dominio impedisce
una proposta: l'ordinale non può essere dedotto invertendo il pattern.
Una variante manuale non generabile con una chiave rappresentata conta
invece nella relativa progressione.

Il perimetro `complete` è un'asserzione del chiamante, non deducibile
dal numero di file indicizzati. Con `partial`, fallimenti di acquisizione
o fence di metadati non interpretabili, anche in un'altra categoria, il
servizio mantiene le evidenze ma rinuncia a suggerire un ID. Un documento
senza dichiarazioni o con una mappa leggibile priva di ID stringa valido
non costituisce invece una dichiarazione nascosta: i suoi eventuali nomi
occupati restano osservabili. Non si introduce una dipendenza dal
risultato dei validatori.

Gli stati restituiti sono `suggested`, `manual-only`, `incomplete`,
`outside-domain` ed `exhausted`. Per `suggested` viene restituito un
solo gruppo, con una o più alternative secondo la variante richiesta.
Non è lecito utilizzare più alternative del medesimo gruppo come ID
indipendenti. Una categoria sconosciuta o una variante non dichiarata
è un errore dell'ingresso; un dominio incoerente è un errore normativo.
Lo stato `incomplete` ha precedenza su `outside-domain`, conservando
comunque le occupazioni fuori dominio. Una categoria manuale non richiede
una valutazione della progressione.

I riferimenti entranti a un ID proposto sono conservati per rendere
visibile al progettista un eventuale collegamento preesistente: un
riferimento non è una dichiarazione di identità e non occupa da solo
un ordinale. La proposta non risolve tali riferimenti e non determina
la conformità del progetto. Anche con perimetro completo, la disponibilità
fisica del percorso e la validità rispetto a revisioni successive
richiedono una verifica al momento della creazione effettiva.


<a id="doc-conformita-documentale-e-strumenti-generazione-dichiarativa-del-documento-markdown"></a>

### 13.13 Generazione dichiarativa del documento Markdown

La generazione dello scheletro è distinta dal suggerimento di un
identificativo. Il progettista può fornire un ID manuale conforme al
pattern, anche in una categoria senza regola di generazione, oppure
scegliere esplicitamente una delle alternative di §13.12.
L'ID scelto non viene assegnato automaticamente dal generatore.

| ID | Requisito software |
|---|---|
| DG-08 | Riutilizzare i vincoli effettivi dei metadati di DV-S03; richiedere valori espliciti per tutti i campi obbligatori e rifiutare campi vietati, sconosciuti o non conformi. |
| DG-09 | Costruire il percorso dal contratto della categoria, verificando identità, chiave, natura locale e componenti portabili; non alterare l'ID né confondere il documento speciale. |
| DG-10 | Riprodurre il titolo scritto come unico H1 immediatamente dopo il fence dei metadati, con corrispondenza esatta. |
| DG-11 | Generare le H2 obbligatorie nell'ordine dichiarato, quelle facoltative esplicitamente selezionate nell'ordine dichiarato e, quando ammesse, le aggiuntive nell'ordine dell'autore; non inventare prosa, condizioni di verifica o contenuti. |
| DG-12 | Interpretare la politica Turtle: includere un fence vuoto quando obbligatorio o facoltativo esplicitamente richiesto; non ottenerlo con un'opzione incompatibile con il contratto. |
| DG-13 | Generare Project Framing secondo il distinto contratto a nome fisso, con titolo e H2 libere scelte dall'autore, senza metadati, ID o Turtle. |
| DG-14 | Serializzare i valori espliciti senza alterazioni, acquisire una sola volta il Markdown generato con i servizi comuni e verificare la corrispondenza esatta di metadati e intestazioni. |
| DG-15 | Restituire in memoria una bozza immutabile con percorso relativo e fonte acquisita; nessuna lettura o scrittura fisica, prenotazione ID, validazione relazionale o elaborazione RDF. |

`generate_document(schema, category, *, metadata, optional_sections=(),
additional_sections=(), include_turtle=None)` richiede i metadati
espliciti, compresi id, title, status e parent quando obbligatorio.
Le liste di riferimenti possono essere fornite come liste o tuple;
le scelte sono distaccate dal chiamante. Il generatore condivide la
verifica di forma, obbligatorietà e domini dei campi con DV-S03.
La risoluzione e la compatibilità dei riferimenti, le unicità globali
e i controlli specialistici rimangono responsabilità dei validatori.
La generazione non implica che il documento sia conforme o completo.

Il titolo e i nomi delle sezioni devono essere rappresentabili come
intestazioni Markdown di una sola riga, non vuote, senza spazi esterni o
caratteri di controllo (un tab interno è ammesso). Il testo scritto non
viene abbreviato, corretto, ripulito o interpretato come HTML.
Un nome dichiarato non rappresentabile costituisce un errore normativo
al momento della costruzione. Per il nome del file si riusa la regola di
componente portabile; si rifiuta anche un nome equivalente al documento
speciale, indipendentemente dalla cartella. I limiti dei componenti non
garantiscono la disponibilità o la lunghezza totale del percorso fisico.

Le sezioni facoltative non selezionate non compaiono. Le aggiuntive
sono ammesse soltanto con additionalSections: true e non possono
duplicare nomi dichiarati o altre selezioni. Il titolo e le H2 sono
riprodotti esattamente; la generazione usa una terminazione LF.
L'opzione include_turtle assente segue il requisito della guida;
True richiede esplicitamente il fence mentre False lo omette
solo quando consentito. Il fence vuoto è collocato dopo H1 e prima
delle prime H2, senza attribuirlo a una sezione metodologica.
Una Verification obbligatoria compare come H2 vuota: una condizione
non scritta non viene sostituita da una condizione fittizia e il
controllo del minimo rimane applicabile.

`generate_project_document(schema, *, title, sections=())` usa il nome
speciale della guida. Nessuna struttura metodologica ordinaria viene
applicata al documento discorsivo; il titolo e le eventuali sezioni sono
forniti dall'autore.

Entrambi restituiscono un `DocumentDraft` che conserva lo schema e il
DocumentRecord appena acquisito, con testo e percorso logico, senza
attribuire alla fonte un'identità fisica non ancora esistente.
`DocumentGenerationError` descrive un ingresso non rappresentabile
o non ammesso, con codice, campo ed eventuali violazioni dei metadati;
un errore del contratto rimane `DocumentSchemaError`.
La creazione effettiva del file è responsabilità del chiamante, che
deve ricontrollare il percorso, la revisione e le identità nel progetto
e ottenere la scelta esplicita dell'autore. Il generatore non compone
Turtle, non genera Mermaid e non sostituisce i validatori.

<a id="doc-conformita-documentale-e-strumenti-collaborazione-dei-servizi-di-generazione-e-validazione"></a>

### 13.14 Collaborazione dei servizi di generazione e validazione

La proposta è una consultazione di una revisione completa, non un'assegnazione.
Dopo la scelta esplicita dell'autore, il generatore restituisce la fonte
acquisita della bozza. Il consumatore può riutilizzare i MarkdownDocument
già acquisiti e quello della bozza per costruire un nuovo indice di prova.
Su tale indice i due validatori operano indipendentemente: un requisito
può avere riferimenti conformi e una Verification ancora insufficiente.
La stessa progressione non ammette due Decision con varianti diverse
dello stesso numero; una proposta precedente non impedisce questo
conflitto in una revisione successiva.

Il suggerimento, la generazione e i validatori derivano le proprie regole
dalla medesima guida: un'estensione che usa i costrutti supportati non
richiede nuovi template o codice specifico per categoria. La verifica
del flusso non equivale alla qualificazione GUI o alla garanzia di
conformità metodologica o RDF.

<a id="doc-conformita-documentale-e-strumenti-composizione-del-contesto-turtle-turtle-context-builder"></a>

### 13.15 Composizione del contesto Turtle — Turtle Context Builder

La composizione materializza una vista RDF della conoscenza esplicitamente
selezionata e non costituisce una nuova sorgente normativa. Non interpreta
nuovi contratti documentali, non estende la selezione, non inferisce triple
e non sostituisce la validazione del progetto.

| ID | Requisito |
|---|---|
| TC-01 | Comporre esclusivamente i documenti inclusi in una selezione o prospettiva acquisita; nessuna espansione implicita e nessun obbligo di conformità documentale. |
| TC-02 | Preservare identità RDF risolte dal servizio comune, provenienza di ogni tripla verso documento e regione, e tutte le occorrenze puntuali verificabili. Le triple duplicate sono uniche nel grafo ma conservano tutte le provenienze. Rifiutare una collisione di blank node fra regioni indipendenti anziché fonderle. |
| TC-03 | Conservare per riferimento l'evidenza della selezione/prospettiva originale, inclusi ruoli, esclusioni, navigazioni, limiti ed archi bloccati. |
| TC-04 | Pubblicare uno snapshot immutabile con grafi indipendenti; selezioni vuote e sorgenti senza Turtle restano vuote, senza interpretarle come errori. |
| TC-05 | Riutilizzare, se forniti, i contributi RDF della medesima istanza Markdown condivisa e del percorso assoluto originale; rifiutare una revisione o un percorso incoerente. In assenza della raccolta, delegare l'acquisizione dei soli snapshot inclusi a ddta_rdf. Se la raccolta è fornita, un contributo mancante rimane indisponibile, senza fallback. |
| TC-06 | Rendere distinti la completezza dell'acquisizione RDF dei documenti inclusi e il perimetro documentale. Il grafo ordinario rifiuta sorgenti incluse incomplete o indisponibili; una vista parziale esplicita contiene soltanto le sorgenti interamente acquisite, mai frammenti di un documento incompleto o contributi di editing. |
| TC-07 | Consentire la composizione di tutte le sorgenti RDF progettuali configurate e fornite dal chiamante, incluse sorgenti TTL e Markdown non documentali, mantenendo gli errori di acquisizione espliciti. Non scoprire implicitamente sorgenti, profili o ontologie. |

La completezza RDF di una selezione non equivale alla completezza del modello,
anche quando il perimetro dell'indice è dichiarato completo. Le evidenze di
copertura documentale rimangono nel contesto originale; un errore in una
sorgente esterna alla selezione non impedisce di consultare il RDF delle
sorgenti incluse interamente acquisite. I risultati non attestano coerenza
ontologica, conformità strutturale o sufficienza metodologica. La serializzazione Turtle e le query di vista sono servizi separati;
l'esposizione nell'editor non compete al Context Builder.

<a id="doc-conformita-documentale-e-strumenti-viste-rdf-e-esportazione-turtle"></a>

### 13.16 Viste RDF e esportazione Turtle

| ID | Requisito |
|---|---|
| TV-01 | Costruire una vista sull'intero contesto acquisito oppure sul sottoinsieme restituito dal servizio comune di query locale. Non ripetere selezione, acquisizione o validazione; nessuna espansione implicita. |
| TV-02 | Conservare un riferimento al contesto originale, alla query e alle provenienze di tutte le triple conservate, inclusi i ruoli documentali. La vista è immutabile e non modifica il contesto. |
| TV-03 | Rifiutare un contesto RDF incompleto per impostazione predefinita. Consentire il sottoinsieme disponibile solo su richiesta esplicita e mantenere evidenti lacune e copertura. |
| TV-04 | Esportare esclusivamente le triple della vista come Turtle autonomo attraverso il servizio comune. Nessuna scrittura implicita, aggiunta di metadati documentali, generazione di grafici o perdita di provenienza nello snapshot in memoria. |

Il risultato Turtle può essere consegnato a un visualizzatore indipendente
dall'origine della selezione. Il testo Turtle esportato non incorpora
la provenienza documentale: il consumatore conserva anche lo snapshot
originale per navigare alle sorgenti. Non si introduce ora un
vocabolario RDF dell'organizzazione documentale. Le modalità di
presentazione e il Visualization Tool sono responsabilità separate.

<a id="doc-conformita-documentale-e-strumenti-selezione-contestuale-e-albero-logico-doc-05b"></a>

### 13.17 — Selezione contestuale e albero logico (DOC-05B)

| ID | Contratto |
|---|---|
| DOC05-C01 | Proiettare tutti i candidati indicizzati in una foresta immutabile, per percorso esatto; mantenere osservazioni, cicli, fonti non acquisite e percorsi esclusi distinguibili. Collegare un nodo soltanto mediante un padre utilizzabile; interrompere gli archi dei membri dei cicli. Non costruire archi da dipendenze trasversali o da nomi. |
| DOC05-C02 | Sul documento ordinario con catena valida applicare la politica contestuale: inclusione del corrente, di tutti gli antenati, dei soli fratelli diretti e profondità dei discendenti configurabili indipendentemente. Il default include corrente, antenati, fratelli e figli diretti. Le radici non hanno fratelli; la profondità 0 esclude i discendenti, null visita tutti i discendenti proiettati; una catena irrisolta produce un insieme vuoto con stato unresolved e percorso del nodo che interrompe la catena. Project Framing non ha un default applicabile. La copertura e le evidenze della navigazione sono conservate indipendentemente dallo stato locale. Revisione DOC-05E.1b dopo collaudo funzionale. |
| DOC05-C03 | Selezionare per percorso singolo oppure per il ramo della foresta proiettata; unire senza duplicati. Nessuna espansione implicita di dipendenze, antenati o prospettive. I documenti acquisiti non conformi sono esplicitamente selezionabili; le sorgenti non acquisite non sono candidati. |

Il default non è una certificazione globale. Le opzioni di selezione e composizione precedenti rimangono valide. La proiezione non modifica i validatori, l’indice o le relazioni, e non conosce il formato di destinazione. La ricomposizione testuale DOC05-F09 è definita in §13.19; l’interazione editor appartiene al VS Code Tool.


<a id="doc-doc-05c-esportazione-turtle-leggibile"></a>

## DOC-05C — Esportazione Turtle leggibile

DOC-05C: l’export della vista passa al servizio RDF comune i binding effettivi delle regioni che contribuiscono alle triple selezionate. Il Turtle risultante è standalone, raggruppato e verificato per isomorfismo; la stabilità testuale è riferita alla versione RDFLib qualificata. Le provenienze mantengono le triple e le regioni originali.


<a id="doc-doc-05c-esportazione-turtle-leggibile-composizione-testuale-contestuale-doc-05e-4"></a>

### 13.19 — Composizione testuale contestuale (DOC-05E.4)

| ID | Requisito |
|---|---|
| DOC05-F09a | Proiettare esclusivamente i documenti dalla DocumentSelection sul medesimo DocumentTree. L'ordine è deterministico, preorder della foresta osservata (padre prima dei figli), senza inclusione implicita di nodi. Conservare il percorso, l'identità e i contenuti originali; anomalie documentali non generano relazioni artificiali. |
| DOC05-F09b | Ricavare i confini delle sezioni dalle intestazioni root H1/H2 di ddta_markdown, senza nuovo parsing. Il primo H1 identifica il documento; H2 e ulteriori H1 sono filtri di titolo esatto, compresi titoli nuovi, ripetuti o non conformi. Conservare testo introduttivo, sottosezioni, liste e altri fence. Escludere i fence osservati yaml ddta-document e turtle (già rappresentati separatamente), mantenendo un separatore di blocco. Nessuna valutazione di validità RDF o qualità testuale. |
| DOC05-F09c | Risultato immutabile con DocumentRecord e sezioni (titolo opzionale, intervallo originale, testo estratto, eventuale delimitatore di chiusura per un fence non tecnico incompleto). Niente I/O o modifiche ai sorgenti; rifiutare selezione e albero da revisioni differenti. |

La composizione testuale è indipendente dai compositori RDF e dal
Visualization Tool. Il filtro delle sezioni appartiene alla presentazione,
non alla selezione dei documenti. Gli intervalli identificano le regioni
originali prima dell'omissione dei fence. Non si presume esaustività del
progetto. Test permanenti: tests/test_text_view.py.
