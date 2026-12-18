# DDTA — Architettura della validazione documentale

## 1. Dalla rappresentazione della conoscenza alla validazione documentale

RDF e OWL consentono di rappresentare, integrare e interrogare conoscenza proveniente da fonti differenti. La flessibilità di questi linguaggi non coincide con la conformità di una descrizione a un modello documentale stabilito. DDTA distingue sintassi, consistenza logica, conformità documentale e analisi specialistica.

In un linguaggio tipizzato, l'analisi statica può riconoscere un identificativo non dichiarato o un tipo incompatibile. Un parser Turtle verifica invece la grammatica e produce triple RDF: un IRI sintatticamente valido non deve necessariamente essere già dichiarato. OWL adotta l'Open World Assumption: l'assenza di una dichiarazione non implica la sua falsità. Domain e range possono determinare appartenenze inferite anziché rappresentare controlli sui tipi esplicitamente dichiarati. Un reasoner può rilevare inconsistenze, ad esempio in presenza di classi disgiunte, ma non sostituisce un controllo di conformità al vocabolario selezionato. SHACL consente di specificare vincoli sui grafi RDF. DDTA usa questi standard secondo le rispettive responsabilità, senza alterarne la semantica.

Esempio (prefissi illustrativi):

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix ex: <urn:example:> .
ex:Element a ddta:ContractElement ;
    ddta:maxOccur 3 ;
    ddta:maxOccurs ex:Pressure .
```

Il parser accetta la sintassi. Il controllo del vocabolario individua `maxOccur`; il controllo strutturale individua il valore non letterale e il datatype incompatibile di `maxOccurs`. I due problemi sono indipendenti. La semantica di un contratto di riferimento non è necessaria per rilevarli.

## 2. Principi metodologici

| Principio | Identificativo | Prescrizione |
|---|---|---|
| Rigore documentale | PM-01 | La scrittura di documentazione DDTA persegue un rigore comparabile all'analisi statica dei linguaggi tipizzati; la sintassi valida non è sufficiente. |
| Unicità della conoscenza | PM-02 | Una dichiarazione normativa ha una sola sorgente autorevole; cataloghi, indici e vincoli derivati sono prodotti riproducibili, non copie da manutenere manualmente. |
| Determinismo | PM-03 | A parità di input, configurazione e versione degli strumenti, i controlli formali producono esiti riproducibili; non richiedono un LLM. |
| Indipendenza dall'editor | PM-04 | I motori espongono API e CLI autonome; il Language Server coordina e presenta i risultati senza duplicare gli algoritmi. |
| Estendibilità dichiarativa | PM-05 | La nuova conoscenza conforme agli standard è acquisita senza modificare gli algoritmi; una nuova capacità non esprimibile dal profilo può richiedere un'estensione esplicita. |
| Prevenzione degli errori | PM-06 | L'assistenza usa la conoscenza attiva e le entità di progetto per proporre dichiarazioni pertinenti, senza confondere suggerimenti e prova di conformità. |
| Contestualizzazione | PM-07 | La struttura documentale delimita i suggerimenti pertinenti senza confondere la loro visibilità con la validità dei riferimenti. |
| Sviluppo guidato da interfacce e servizi formalizzati | PM-08 | Contratti formali, modelli implementativi riutilizzabili e API documentate delimitano le decisioni implementative e favoriscono la conformità e la manutenibilità del software prodotto da sviluppatori umani o con assistenza di LLM. |

Il rigore perseguito non equivale a rendere RDF un linguaggio di programmazione né a garantire correttezza, completezza o sicurezza del sistema reale. Il risultato attesta soltanto i controlli eseguiti sul perimetro documentale selezionato.

## 3. Conoscenza normativa e documentazione concreta

![Architettura comune](figures/01_validation_architecture.svg)

*Figura 1 — Conoscenza, registri e motori indipendenti. Schema SVG generato da ChatGPT.*

Si distinguono il catalogo della conoscenza disponibile, lo snapshot della conoscenza attiva, il grafo del progetto e il catalogo dei controlli. La configurazione esplicita e le dipendenze determinano i moduli attivi; dichiarare un prefisso Turtle non attiva un modulo. La conoscenza include vocabolari OWL, shape esplicite e derivate, contratti e pattern applicabili. La proprietà normativa di una regola e i moduli necessari alla sua applicazione sono informazioni distinte. I motori condividono snapshot coerenti, non si chiamano attraverso l'editor. Il caricamento e la validazione della conoscenza sono distinti dalla validazione del progetto.

## 4. Registro del vocabolario e registro delle entità

### 4.1 Ontology Vocabulary

Il registro del vocabolario è derivato dalle dichiarazioni delle ontologie selezionate. Contiene IRI, categorie (classi, proprietà, datatype e individui ontologici pertinenti), modulo di provenienza, descrizioni e assiomi applicabili. La gerarchia di classi e proprietà contribuisce alla determinazione dei vincoli. Il registro disponibile permette di distinguere un termine sconosciuto da uno noto ma inattivo. Il registro attivo è l'autorità per l'utilizzo nel progetto. La mera presenza di un IRI come oggetto di una tripla non costituisce una dichiarazione del termine.

### 4.2 Project Entity Registry

Il registro di progetto è una vista derivata dall'indice dei contributi documentali. Conserva l'identità RDF completa, tipi esplicitamente dichiarati, etichette, documenti che contengono asserzioni e riferimenti, eventuali posizioni disponibili e stato della conoscenza. Un'entità può essere descritta da più documenti MR, FR, DECISION o da altri documenti normativi del progetto. Le dichiarazioni RDF estratte dai documenti selezionati costituiscono la sorgente; l'identificativo documentale è un metadato di provenienza solo quando dichiarato secondo il formato adottato. Il testo libero non introduce automaticamente una risorsa RDF.

L'IRI completo, non l'etichetta, il prefisso locale o il nome del file, identifica una risorsa. Più asserzioni sullo stesso IRI arricchiscono la stessa descrizione; non sono automaticamente duplicati errati. Due IRI diversi con la stessa etichetta restano distinti. Si distingue un'entità con dichiarazioni effettive da un riferimento privo di dichiarazione locale. Un blank node non è un identificativo globale riutilizzabile tra documenti. Le entità esistenti non vengono copiate in un TTL mantenuto a mano. Un eventuale export dell'indice è rigenerabile e non ha autorità normativa.

### 4.3 Aggiornamento coerente e riutilizzo

L'indice si aggiorna per contributo documentale, al cambiamento del file o del buffer aperto. Eliminazioni e rinomine rimuovono o sostituiscono le provenienze pertinenti senza cancellare asserzioni rimaste in altri documenti. Si distinguono snapshot incompleti e completi; durante la scrittura sono ammissibili dichiarazioni parziali, ma non si dichiara superata una validazione completa su dati mancanti. L'analisi CLI ricostruisce l'indice dalle sorgenti selezionate; l'editor può riusare l'indice in memoria. I registri non dipendono da un salvataggio manuale di un elenco di nomi.

### 4.4 Contesto documentale dei suggerimenti

Il Vocabulary Tool distingue due sottocomponenti indipendenti, Ontology Vocabulary e Project Vocabulary, con una superficie API comune. Il primo acquisisce il vocabolario OWL; il secondo consulta l'indice progettuale senza replicarlo. La selezione contestuale delle entità progettuali usa relazioni documentali esplicite, non convenzioni sui nomi dei file.

| Documento corrente | Contesto ordinario dei suggerimenti |
|---|---|
| MR | MR corrente e altre MR |
| DECISION | MR padre e DECISION della stessa MR |
| FR | DECISION padre e FR della stessa DECISION |

Il contesto filtra i suggerimenti, non la validità dei riferimenti. La ricerca globale esplicita (`DDTA: Search All Project Entities`) permette di consultare il registro completo. La compatibilità ontologica e il testo digitato restringono ulteriormente i candidati. La struttura dei documenti e le relazioni gerarchiche sono disciplinate dalle guide di authoring.

## 5. Esempio integrativo — riutilizzo fra MR, FR e DECISION

Esempi didattici di blocchi RDF normativi in tre documenti, non un nuovo schema per MR, FR o DECISION. Ogni blocco autonomo dichiara gli stessi namespace; i prefissi sono abbreviati soltanto per comodità di lettura.

**MR-01.md — dichiarazione di una funzione**

```turtle
@prefix ex: <urn:example:plate-gate:> .
@prefix ddta: <https://w3id.org/ddta/core#> .
ex:PlateGateSystem a ddta:System ;
    ddta:hasPrimaryFunction ex:RecognizePlate .
ex:RecognizePlate a ddta:Function .
```

**FR-01.md — aggiunta della decomposizione**

```turtle
@prefix ex: <urn:example:plate-gate:> .
@prefix ddta: <https://w3id.org/ddta/core#> .
ex:RecognizePlate ddta:hasSubFunction ex:AcquirePlateImage .
ex:AcquirePlateImage a ddta:Function .
```

**DECISION-01.md — descrizione di un contratto adottato**

```turtle
@prefix ex: <urn:example:plate-gate:> .
@prefix ddta: <https://w3id.org/ddta/core#> .
ex:AcquirePlateImage ddta:hasInputContract ex:AcquisitionInput .
ex:AcquisitionInput a ddta:Contract .
```

Gli esempi illustrano identità e riutilizzo; non attestano la completezza di un progetto plate-gate né la conformità a tutti i suoi vincoli. La vista del registro risulta, per le asserzioni mostrate:

| Entità | Tipo esplicito | Documenti con asserzioni | Documenti con riferimenti come oggetto |
|---|---|---|---|
| PlateGateSystem | System | MR-01 | — |
| RecognizePlate | Function | MR-01, FR-01 | MR-01 |
| AcquirePlateImage | Function | FR-01, DECISION-01 | FR-01 |
| AcquisitionInput | Contract | DECISION-01 | DECISION-01 |

Quando l'analista scrive `ddta:hasSubFunction`, il range Function consente di proporre le funzioni già dichiarate, anche in altri documenti. `ddta:hasInputContract` propone invece i contratti compatibili. Il contesto del soggetto, le gerarchie e i vincoli applicabili contribuiscono a filtrare le proposte; non si presenta il filtro come garanzia di soddisfare tutti i vincoli di progetto (ad esempio assenza di cicli). La creazione intenzionale di una nuova entità rimane possibile. L'assistenza può proporre la navigazione alle dichiarazioni e ai riferimenti e rendere visibili tipi e provenienze, senza reinserire il tipo in tutti i file.

## 6. Responsabilità dei motori

| Componente | Responsabilità |
|---|---|
| Parser ed estrattori | Sintassi, contributi RDF e provenienza disponibile |
| Indice di progetto e registro della conoscenza | Identità, riferimenti, snapshot, vocabolario disponibile e attivo |
| Vocabulary Tool | Esistenza e categoria dei termini nelle posizioni che li richiedono, nel perimetro del vocabolario autorizzato |
| SHACL Tool | Derivazione dei vincoli OWL, acquisizione delle shape esplicite, conformità ed esecuzione dei vincoli documentali |
| Contracts, Patterns, Security | Confronti, riconoscimenti e analisi specifici della rispettiva capacità |
| Diagnostic Tool | Classificazione secondo cataloghi e politiche, distinta dal riconoscimento delle situazioni |
| Semantic Source Locator | Risoluzione comune delle evidenze RDF nelle occorrenze sorgente, con controllo della revisione |
| Language Server | Coordinamento dei servizi abilitati, suggerimenti e presentazione delle evidenze tramite il localizzatore comune |

Il Vocabulary Tool è un componente autonomo, non una parte del motore SHACL. La sua struttura segue la guida allo sviluppo software: `tools/vocabulary-tool/`, specifica `docs/DDTA_VOCABULARY.md`, guide `_USAGE.md` e `_INTERNALS.md`, package Python, CLI e test. Non assume elenchi codificati delle classi e proprietà DDTA e non dipende da VS Code. Consuma il vocabolario e le dichiarazioni del progetto attraverso interfacce esplicite; l'esatta struttura del package appartiene alla sua specifica. Non replica il ProjectIndex. Il controllo di esistenza è distinto dal controllo SHACL su domain, range e datatype.

### 6.1 Confini e dipendenze

La proiezione grafica Mermaid da Turtle è una capacità autonoma del Visualization Tool. Non è un motore dell'analisi interattiva del Language Server. Il suo utilizzo offline e l'eventuale produzione di viste per la comprensione e l'analisi umana non richiedono la dipendenza dell'editor dal renderer. La validazione utilizzata dalla pipeline grafica può consumare il servizio di validazione comune attraverso un'interfaccia esplicita, senza incorporare la logica di editing o di orchestrazione. Le implementazioni esistenti si sostituiscono soltanto dopo prove di equivalenza.

Il seguente schema esprime le **dipendenze funzionali**: una freccia va dal componente utilizzatore al servizio utilizzato. Non rappresenta l'ordine temporale delle chiamate né gli import Python letterali. Le dipendenze indicate per i motori di validazione descrivono l'architettura obiettivo.

```mermaid
flowchart TD
  LS[DDTA Language Server] --> EM[EngineManager]
  CLI[CLI di analisi del progetto] --> EM
  LS --> EDIT[EditingService]
  LS --> LOC[Semantic Source Locator]
  LOC --> IDX[ProjectIndex / Semantic Source Index]
  EM --> CTX[ContextResolver / AnalysisContext]
  EDIT --> IDX
  EDIT --> KC
  CTX --> IDX
  CTX --> KC[KnowledgeContext]
  KS[KnowledgeService] --> REG[Ontology Vocabulary Registry]
  KS --> IDX
  REG --> OWL[Grafi OWL generati o forniti]
  KS --> KC
  KC --> REG
  KC --> NORM[Contributi normativi selezionati]
  EM --> V[Vocabulary Validator]
  EM --> S[SHACL Engine]
  EM --> C[Contracts]
  EM --> P[Patterns]
  V --> DG[Diagnostic Tool]
  S --> DG
  C --> DG
  P --> DG
  EM --> ER[EngineResult / proiezione diagnostica]
  LS --> ER
  VIS[Visualization Tool - offline] --> TTL[TTL del progetto]
```

*Figura 2 — Dipendenze funzionali dei servizi DDTA. Schema Mermaid generato da ChatGPT.*

Il Visualization Tool non appartiene alla catena di integrazione interattiva. I motori non dipendono reciprocamente dalle proprie implementazioni interne; il coordinatore passa la conoscenza e la documentazione selezionate. Il Diagnostic Tool non dipende dal Language Server. `EngineResult` è il contratto di trasporto dei motori, non un nuovo motore né una seconda politica diagnostica. `ddta_engine` è una libreria comune indipendente dalle implementazioni specialistiche e dal Language Server.

### 6.2 Contratti delle interfacce di integrazione

| Interfaccia | Responsabilità | Confine |
|---|---|---|
| `KnowledgeContext` | Vista versionata della conoscenza normativa disponibile e attiva, scelta dei moduli e delle dipendenze, provenienza e artefatti associati | Non acquisisce indipendentemente i documenti del progetto; non interpreta un prefisso come importazione |
| `AnalysisContext` | Selezione coerente della documentazione, copertura e riferimento alla conoscenza utilizzata | Estende il contesto esistente di `ContextResolver` e `Snapshot`; non costruisce un secondo indice |
| `EngineResult` | Contratto di uscita versionato: `findings` e `payload` | Non riconosce le violazioni, non riclassifica le diagnostiche, non calcola coordinate testuali; lo stato operativo è aggiunto dal coordinatore |

**INT-CTX-01 — Autorità unica.** Il catalogo disponibile è costruito dal `Registry` del Vocabulary Tool; le viste attive sono ottenute dalla selezione esplicita di moduli e dipendenze. I grafi OWL forniti a Editing, Vocabulary e SHACL devono corrispondere alla medesima selezione. I contributi normativi aggiuntivi, ad esempio contratti di riferimento, non vanno confusi con le dichiarazioni OWL di classi e proprietà. `Snapshot.graph("knowledge")` non è automaticamente sinonimo di grafo OWL. I motori consumano le parti pertinenti della stessa conoscenza; non si caricano una seconda copia autonoma da un percorso implicito.

**INT-CTX-02 — Identità, provenienza e revisioni.** La revisione della conoscenza identifica la selezione dei moduli e la versione delle sorgenti normative. La revisione del progetto identifica lo snapshot documentale. Il coordinatore cattura entrambe e la configurazione di analisi; un risultato obsoleto non è pubblicato come corrente. Un aggiornamento della conoscenza è acquisito e verificato prima della sostituzione atomica dello snapshot; eventuali errori rendono esplicito l'uso dell'ultima versione valida. La verifica corrente riguarda configurazione, parsing e costruzione del registro; la validazione normativa completa delle shape e delle ontologie è distinta. La canonizzazione dei blank node per cataloghi o artefatti generati non deve alterare le identità delle triple di progetto utilizzate dal Semantic Source Index. Una conversione tra identificativi richiede una corrispondenza verificabile.

**INT-CTX-03 — Selezione e copertura.** Un contesto può essere locale, contestuale o globale. Il registro disponibile permette di riconoscere termini inattivi. La selezione corrente è a livello di progetto e dichiarata nella configurazione; le eventuali importazioni documentali e la risoluzione automatica delle dipendenze sono estensioni distinte. Non è previsto caricamento di rete implicito. Un motore che necessita dell'intero modello deve poter dichiarare il requisito di copertura; la selezione di un documento non costituisce di per sé prova di completezza.

**INT-API-01 — Contratto diagnostico comune.** L'adattatore del motore restituisce `protocolVersion`, `findings` e `payload` conformemente a `engine-result.schema.json`. Un finding contiene `diagnostic` ed eventualmente `contextResource` (IRI per un fallback documentale esplicito). Le evidenze mantengono il contratto `SemanticEvidence` del Diagnostic Tool. L'orchestratore espone `findings` e conserva il contenuto di `payload` nel campo `result` del report; non interpreta il payload, non modifica severità, codici, messaggi o evidenze.

**INT-API-02 — Unico formato e responsabilità locali.** Ogni motore integrato espone la medesima struttura, anche in assenza di diagnostiche (`findings: []`). Un adattatore Python può derivare da `DDTAEngine[ContextT]`: `run()` invoca il metodo astratto `analyze(context, options)`, costruisce il risultato versionato e lo valida. La lettura/decodifica dell'input e la serializzazione del risultato appartengono al worker comune. La conoscenza del formato nativo di Contracts appartiene esclusivamente a `ContractsAdapter`; il comparatore conserva la propria API. Non si aggiungono proiettori centrali per nuovi formati. L'ereditarietà Python è raccomandata, non obbligatoria per un adattatore già conforme; la validazione runtime del contratto è obbligatoria al confine del worker. Il protocollo JSON non impone un linguaggio, ma l'esecutore locale supporta moduli Python importabili.

**INT-API-03 — Stati e localizzazione.** L'esecuzione completata non equivale a conformità. Il worker verifica il formato e le evidenze mediante il servizio del Diagnostic Tool, anche per gli adattatori che non derivano da `DDTAEngine`. La risposta è ricontrollata dal coordinatore. Un formato di trasporto non valido è un fallimento di integrazione, con risultato originale conservato quando disponibile e serializzabile. Disabilitazione, indisponibilità, incompletezza, timeout e fallimento non producono falsi esiti positivi e non impediscono la raccolta dei risultati degli altri motori. Le evidenze sono localizzate attraverso l'indice esistente, senza ipotizzare una funzione come soggetto universale. Un'evidenza non localizzata rimane nel report, con fallback solo su un contesto effettivamente noto.

**INT-API-04 — Estendibilità mediante contratto.** Un modulo Python conforme, con ingressi già supportati, è registrabile dichiarativamente nel manifest fidato `tools/vscode-tool/server/engines.json`, con identificativo, modulo importabile, requisito di copertura e percorsi di importazione quando necessari. Il profilo di progetto ne seleziona l'attivazione, senza modificare il coordinatore, il Language Server o il localizzatore. Una nuova categoria di input richiede una revisione esplicita del contratto. Gli schemi `engine-request`, `engine-result` e `engine-manifest` sono collocati in `tools/common/ddta_engine`; il contratto unico di richiesta v3 conserva Snapshot, identità RDF, opzioni, ambito, copertura e KnowledgeContext (revisione, catalogo disponibile e moduli attivi). Il contratto di risultato e il manifest restano alla versione 1; le versioni dei tre schemi sono distinte. Il codec RDF resta unico.

**INT-API-05 — Una sola versione operativa.** Durante lo sviluppo del framework non è richiesta retrocompatibilità dei contratti software interni: per ciascun contratto una sola versione è accettata. Un aggiornamento modifica insieme produttori, consumatori, schemi, test e guide; i formati superati restano nello storico Git, non in rami di compatibilità del codice operativo. Il numero di versione è mantenuto per rifiutare incompatibilità, non per negoziare formati alternativi. La request v3 richiede sempre `knowledge.artifacts`, anche se vuoto. Le revisioni dei documenti e della conoscenza sono indipendenti dalla versione del protocollo.

Il Template Method, le interfacce tipizzate, i contratti JSON e il catalogo dei servizi sono strumenti per limitare la duplicazione e rendere verificabile la conformità. Essi aiutano anche lo sviluppo assistito da LLM, ma non garantiscono la correttezza dell'algoritmo specialistico né l'assenza di ridondanze. Le verifiche di conformità, regressione e integrazione restano necessarie. Le istruzioni per implementare un adattatore e le API effettivamente riutilizzabili sono in [DDTA_ENGINE_DEVELOPMENT.md](common/docs/DDTA_ENGINE_DEVELOPMENT.md) e [DDTA_COMMON_SERVICES.md](common/docs/DDTA_COMMON_SERVICES.md).

### 6.3 Flusso di esecuzione

```mermaid
flowchart TD
  OWLMD["Guide ontologiche .md: CORE, PROCESS, DATA, CRYPTOGRAPHY"] --> GEN[Ontology Tool]
  GEN --> OWL[Grafi OWL .ttl]
  OWL --> REG[Registry disponibile]
  EXTOWL[Ontologie OWL esterne .ttl] --> REG
  RULES["Guide .md: SHACL"] --> KNOW[Acquisizione normativa SHACL]
  KNOW --> KC[KnowledgeContext]
  REG --> KNOW
  PAT["Cataloghi YAML + TTL pattern"] --> PK[Acquisizione Patterns]
  REG --> PK
  PK --> KC
  REF["Riferimenti normativi .md e .ttl"] --> EX
  REG --> KS[KnowledgeService]
  SEL[Moduli attivi espliciti] --> KS
  KS --> KC
  DOC["MR .md, DECISION .md, FR .md, BA .md"] --> EX[Estrazione Turtle]
  TTL[Modello .ttl] --> EX
  BUFFER[Buffer non salvati] --> EX
  EX --> IDX[ProjectIndex / Semantic Source Index]
  IDX --> SNAP[Project Snapshot]
  SNAP --> KS
  SNAP --> CTX[AnalysisContext]
  KC --> CTX
  KC --> EDIT[EditingService]
  IDX --> EDIT
  CTX --> EM[EngineManager]
  EM --> V[Vocabulary Adapter]
  EM --> S[SHACL Adapter]
  EM --> C[Contracts Adapter]
  EM --> P[Pattern Adapter]
  V --> OUT[EngineResult v1]
  S --> OUT
  C --> OUT
  P --> OUT
  OUT --> CHECK[Validazione contratto e raccolta risultati]
  CHECK --> R[Report JSON e Markdown]
  CHECK --> LOC[Semantic Source Locator]
  IDX --> LOC
  LOC --> LSP[Diagnostiche nell'editor]
```

*Figura 3 — Flusso della conoscenza, sorgenti documentali, analisi e risultati; le linee tratteggiate indicano acquisizioni e motori non ancora collegati. Schema Mermaid generato da ChatGPT.*

Le funzioni generali si collocano nel servizio proprietario già esistente quando possibile. Un pacchetto di utilità comune è giustificato da almeno due consumatori effettivi e da un contratto di comportamento verificato; non si introducono astrazioni o duplicazioni preventive. Si distinguono la navigazione generica delle gerarchie RDF/OWL, la valutazione delle espressioni di classe e le inferenze specialistiche. L'eventuale riuso di algoritmi di canonizzazione, gerarchia e serializzazione preserva le rispettive politiche di identità e copertura, senza sostituire le trasformazioni dichiarative SHACL con logica Python ad hoc.

### 6.4 Design pattern e responsabilità condivise

Le astrazioni sono motivate da consumatori reali e testabili. Non sono prescritti contenitori DI, servizi remoti o ulteriori livelli di ereditarietà. L'obiettivo è ridurre le decisioni implementative ripetitive, facilitando manutenzione, integrazione e sviluppo umano o assistito da LLM; non si assume che l'uso dei pattern renda automaticamente corretto il codice.

| Pattern o principio | Applicazione concreta | Vantaggio verificabile |
|---|---|---|
| Template Method | `DDTAEngine.run()` invoca l'hook `analyze()` e valida il risultato | Il ciclo di output non è riscritto dai motori |
| Adapter | `ContractsAdapter`, `VocabularyAdapter`, `ShaclAdapter`, `PatternAdapter` adattano le rispettive API specialistiche | API specialistiche separate e output uniforme |
| Registry | `Registry` del Vocabulary Tool e manifest dei motori, con responsabilità distinte | Moduli e motori selezionabili senza dispatch specialistico nel coordinatore |
| Facade | `KnowledgeContext` espone vocabolario, OWL e riferimenti tramite API semplici | L'adattatore non conosce percorsi e modalità di acquisizione |
| Dependency Injection | `AnalysisContext` è passato all'adattatore; `KnowledgeService` è fornito al resolver | Dipendenze esplicite e testabili senza avviare VS Code |
| Immutable Snapshot | Contributi immutabili, registro con mapping in sola lettura, copie dei grafi e revisione | Una modifica a un grafo restituito non altera il contesto condiviso |
| Politiche dichiarative (Strategy) | Politiche di classificazione del Diagnostic Tool | Variazione della severità senza modificare il riconoscimento |

Il **Source Location Service** è una capacità condivisa dell'infrastruttura DDTA, implementata da `ProjectIndex`/Semantic Source Index e `ddta_workspace.source_locator.locate()`. I motori non calcolano numeri di riga, colonne, alias di prefisso o intervalli testuali. Restituiscono le evidenze del Diagnostic Tool e DDTA le risolve automaticamente quando le pubblica. I consumatori dell'indice possono anche invocare direttamente `locate(index, evidence, revision=...)`; non è necessario avviare il Language Server. Il servizio non introduce un secondo indice e non richiede una chiamata di ritorno IPC dal worker. Le coordinate LSP sono ricavate da `LocatedEvidence.range(index)` per la stessa revisione; una posizione obsoleta è rifiutata. Un grafo RDF aggregato non rappresenta una posizione: una tripla può avere molte occorrenze. I riferimenti a conoscenza e progetto sono distinti; gli assiomi OWL generati da YAML e le inferenze non hanno ancora una mappa puntuale alla sorgente normativa. Non si inventano tali posizioni. Il report strutturato conserva le evidenze anche quando non sono localizzabili; la proiezione delle coordinate nei report offline è una capacità distinta dall'attuale pubblicazione LSP.

### 6.5 Contratto operativo del KnowledgeContext

`KnowledgeService` riutilizza il registro del Vocabulary Tool e i contributi normativi già acquisiti dal ProjectIndex. `ontologyModules` dichiara i file OWL Turtle disponibili, `activeModules` la selezione esplicita, `moduleKnowledge` le sorgenti di riferimento dei singoli moduli. `knowledge` contiene invece contributi globali esplicitamente autorizzati. Non si deve usare un glob globale per includere anche riferimenti di moduli inattivi. I file OWL configurati sono relativi al progetto e distinti dai documenti indicizzati; La configurazione del progetto è l’unica sorgente di selezione OWL; senza catalogo la vista OWL è vuota. I moduli disponibili sono tutti acquisiti al caricamento del catalogo, anche quelli inattivi; nessuna attivazione per prefisso o `owl:imports`.

Le revisioni del progetto e della conoscenza sono distinte. La seconda è un hash del registro catturato (incluse identità RDF e selezione) e dei contributi di riferimento con provenienza. Non è un identificatore universale di equivalenza semantica fra revisioni, né un hash dei byte di ogni file OWL. Il worker ricostruisce le identità trasmesse senza riparsare Turtle e verifica la revisione catturata. L'output v1 resta invariato. Un reload non valido conserva l'ultima vista valida per l'editing, segnala l'errore e sospende le nuove analisi; la pubblicazione verifica le due revisioni. Un report manuale storico è marcato obsoleto. La modifica di un file di modello non rilegge l'OWL; la modifica di un file OWL attivo o un reload esplicito ricostruisce il registro. Una modifica a un OWL inattivo segnala `catalogDirty` senza attivarlo né ricaricare automaticamente il catalogo. Prima di verifiche sul catalogo disponibile dopo tale evento è necessario ricaricarlo. Il manifest v1 supporta la precondizione opzionale `requiresFreshCatalog`. `EngineManager` restituisce `incomplete` ai soli motori che la dichiarano quando la cattura del coordinatore segnala `catalogDirty`; il Vocabulary Validator la dichiara (VOC-VAL-06). Il passaggio allo stato obsoleto invalida anche risultati in corso. Il report espone lo stato; request v3 e result v1 sono gli unici formati operativi. Le modifiche alla configurazione del progetto richiedono il riavvio della sessione.

L’estrazione, il controllo del profilo e il runtime SHACL appartengono esclusivamente allo SHACL Tool. La CLI autonoma e l’adattatore usano le stesse API; l’Ontology Tool non replica queste responsabilità. I test `test_native_rdf_cli` e `test_prepared_project` verificano rispettivamente il report nativo della CLI e il progetto integrato.

La conoscenza SHACL è acquisita mediante le API del tool esistente: composizione di shape esplicite selezionate e derivate dagli OWL attivi, verifica del profilo e Meta-SHACL. Patterns acquisisce i cataloghi attivi, risolve la specializzazione e trasporta grafi con appartenenza per pattern e provenienza. L’OWL resta un input Turtle già generato. La request v3 contiene sempre la lista degli artefatti normativi identificati per nome, grafo RDF, metadati e stato di errore; quando non configurati, la lista è vuota. Il manifest v1 supporta `requiredKnowledge`, indipendente dal tipo di motore. Un artefatto invalido non rende inutilizzabile la conoscenza indipendente: il relativo motore è `incomplete`, non riceve shape obsolete come valide. Una modifica salvata a una sorgente SHACL o Patterns attiva ricostruisce solo il relativo artefatto; un reload OWL ricostruisce entrambi. Il risultato obsoleto non è pubblicato. Il modo `candidate` è unicamente sperimentale; `qualified` richiede la copertura dinamica dichiarativa della composizione attiva. Il trasporto corrente invia il registro catturato e i documenti ai worker locali, senza cache distribuite o selezione di proiezioni di input per motore. Una modifica del contratto è necessaria solo per nuove categorie di input.

| Requisito | Comportamento | Test in `test_knowledge_context.py` |
|---|---|---|
| KC-01 (INT-CTX-01/03) | Registro unico, selezione esplicita, sorgenti separate | `test_selection_and_contracts`, `test_explicit_config` |
| KC-02 (INT-CTX-01/02) | Riutilizzo OWL e riferimenti; stessa conoscenza per editor e motori | `test_selection_and_contracts`, `test_cache_and_isolation`, `test_inactive_catalog` |
| KC-03 (INT-API-03, INT-API-05) | Trasporto v3 unico con revisione verificata; rifiuto delle versioni non operative | `test_transport`, `test_worker_protocol` |
| KC-04 (INT-CTX-02) | Identità RDF e isolamento | `test_transport`, `test_cache_and_isolation` |
| KC-05 (INT-CTX-02) | Reload atomico e risultati obsoleti | `test_atomic_reload_and_old_results`, `test_invalid_reference`, `test_inactive_catalog` |
| KC-06 (INT-API-03) | Localizzazione condivisa e controllo revisione | `test_shared_location`, suite `test_semantic_location` |
| KC-07 (INT-CTX-01/02, INT-API-03) | Artefatti normativi isolati, revisionati e trasportati senza riparsing | `test_shacl_integration` |
| KC-08 (INT-API-04) | Precondizioni per componente, errore selettivo e reload | `test_shacl_integration` |

## 7. Perimetro e politiche del vocabolario

Il vocabolario controllato non è un insieme chiuso di tutte le risorse RDF. Le classi e proprietà normative sono riconosciute in base al ruolo del termine e alle sorgenti autorizzate; gli individui del progetto possono essere nuovi. Un IRI sconosciuto in posizione di predicato o come classe di una dichiarazione `rdf:type` non è equivalente a un nuovo individuo. Riferimenti a moduli inattivi sono distinti dai termini inesistenti. I riferimenti a entità locali non ancora dichiarate si distinguono da termini di vocabolario sconosciuti: riferimenti in avanti sono compatibili con la scrittura incrementale. La politica definitiva per riferimenti locali irrisolti, vocabolari esterni e dichiarazioni di estensioni locali appartiene alla specifica del Vocabulary Tool e alla configurazione del progetto. Non si presume che qualunque IRI esterno sia un errore. Nessun caricamento di rete è implicito nella risoluzione di un IRI. Il validatore del vocabolario è integrato tramite `VocabularyAdapter`; il suo perimetro e le policy sono definiti in `vocabulary-tool/docs/DDTA_VOCABULARY.md` (VOC-VAL-01–06). I namespace controllati sono dichiarati nelle opzioni di progetto, non dedotti da prefissi Turtle.

## 8. Diagnostica e assistenza

I motori ricevono gli snapshot di cui necessitano e producono finding con identificativo del controllo, provenienza normativa, evidenze RDF e stato. La classificazione e la politica di blocco restano distinte. La localizzazione usa le occorrenze effettivamente disponibili; non inventa intervalli. I controlli generali non sono subordinati al successo di un confronto specialistico. Una validazione incompleta o non eseguita non equivale a un esito positivo. La selezione dei motori e dei moduli è esplicita. I risultati si riferiscono alla revisione del progetto e della conoscenza utilizzate; risultati obsoleti non sono presentati come attuali.

## 9. Verifica e criteri di accettazione

| Requisito | Prova di accettazione |
|---|---|
| VAL-ARCH-01 — Indipendenza | Stessi finding semantici da API e CLI a parità di input e configurazione, senza editor. |
| VAL-ARCH-02 — Vocabolario | Termine noto, errato, di categoria incompatibile, inattivo; nuova ontologia senza cambi di codice. |
| VAL-ARCH-03 — Identità | Riutilizzo tra documenti con prefissi differenti ma stesso IRI; due IRI distinti con stessa etichetta; contributi multipli. |
| VAL-ARCH-04 — Aggiornamento | Aggiunta, modifica, cancellazione e buffer non salvato; nessun riferimento obsoleto; indice incompleto segnalato. |
| VAL-ARCH-05 — Assistenza | Candidati da altri file filtrati per tipo e vincolo; nuova entità ammessa; nessuna modifica automatica non richiesta. |
| VAL-ARCH-06 — Composizione | Proprietà sconosciuta e datatype errato rilevati indipendentemente da Contracts; controlli espliciti utilizzabili anche in assenza di trasformazione OWL. |
| VAL-ARCH-07 — Riproducibilità | Identità dei risultati a input invariato; confronto di hash per l'estensione dichiarativa, provenienza preservata. |

### 9.1 Consolidamento dei componenti

La verifica autonoma non equivale al collaudo integrato. Per ogni capacità significativa il ciclo di consolidamento comprende specifica e ricognizione delle responsabilità, implementazione API/CLI, test autonomi, integrazione attraverso il coordinatore esistente, test funzionali nell'editor per le capacità pertinenti e controllo delle guide. Il controllo formale verifica struttura, riferimenti, identificativi ed esempi; quello tecnico verifica la tracciabilità tra requisiti, codice e test. La revisione didattica verifica chiarezza e assenza di ridondanze. Le implementazioni precedenti sono ritirate soltanto dopo le verifiche di equivalenza e dei chiamanti.

## 10. Riferimenti

- W3C, [RDF 1.1 Concepts and Abstract Syntax](https://www.w3.org/TR/2014/REC-rdf11-concepts-20140225/), 25 febbraio 2014.
- W3C, [OWL 2 Web Ontology Language Primer (Second Edition)](https://www.w3.org/TR/2012/REC-owl2-primer-20121211/), 11 dicembre 2012.
- W3C, [Shapes Constraint Language (SHACL)](https://www.w3.org/TR/2017/REC-shacl-20170720/), 20 luglio 2017.
- [Guida allo sviluppo software](DDTA_SOFTWARE_DEVELOPMENT.md).
- [Guida SHACL](shacl-tool/docs/DDTA_SHACL.md).


Patterns: [PAT-INT-01–06](../ontologies/patterns/DDTA_PATTERNS.md#13-regole-di-integrazione-ddta-pat-int) applica INT-API e KC senza estendere il contratto comune. Le occorrenze positive sono payload specialistico, non findings; anche per esse le coordinate sono risolte esclusivamente dal Source Location Service. L’acquisizione dei due tipi di artefatto è configurata esplicitamente nel KnowledgeService; l’orchestrazione dei worker rimane indipendente dai motori.


### 9.2 Tracciabilità delle interfacce comuni

Questa mappa integra le matrici delle specifiche specialistiche: non attribuisce copertura a un requisito soltanto perché il suo identificativo compare in un commento. I percorsi sono relativi a `tesiStabile`. Le suite indicate verificano i comportamenti elencati; non sostituiscono il collaudo grafico né la qualificazione di ogni regola normativa.

| Requisiti | Implementazione corrente | Prova di accettazione automatica |
|---|---|---|
| INT-API-01/02 | `tools/common/ddta_engine/base.py`, `result.py`; `tools/vscode-tool/server/ddta_workspace/engine_results.py` | `test_engine_results.py`: `test_native_projection`, `test_template` |
| INT-API-03/05 | `tools/common/ddta_engine/protocol.py` e i tre schemi JSON; `tools/vscode-tool/server/ddta_workspace/worker_protocol.py` | `test_engine_results.py`: `test_invalid_result`, `test_evidence`, `test_strict_json`; `test_worker_protocol.py`: `test_invalid_request`, `test_roundtrip` |
| INT-API-04 | `tools/vscode-tool/server/engines.json`, `ddta_workspace/analysis.py`, `engine_worker.py`; adattatori nelle cartelle specialistiche | `test_engine_results.py`: `test_manifest`, `test_current_manifest_adapters`, `test_documented_adapter`; `test_analysis.py`: `test_isolation` |
| INT-CTX-01/03, KC-01/02 | `tools/vocabulary-tool/ddta_vocabulary/api.py`; `tools/vscode-tool/server/ddta_workspace/knowledge.py`, `context.py`, `workspace.py` | `test_knowledge_context.py`: `test_selection_and_contracts`, `test_explicit_config`, `test_cache_and_isolation` |
| INT-CTX-02, KC-03/04/05/07/08 | `tools/vscode-tool/server/ddta_workspace/knowledge.py`, `normative_artifact.py`, `worker_protocol.py`, `lsp_server.py` | `test_knowledge_context.py`: `test_transport`, `test_atomic_reload_and_old_results`; `test_shacl_integration.py`: `test_artifact_transport_and_required_knowledge`, `test_real_reload_and_stale_results`; `test_pattern_integration.py`: `test_saved_dependency_reload_and_repair` |
| KC-06, VS-LOC-01–08 | `tools/common/ddta_rdf/parser.py`, `source_locator.py`, `positions.py`; `tools/diagnostic-tool/ddta_diagnostics/evidence.py` | `test_knowledge_context.py`: `test_shared_location`; suite `test_semantic_location.py`; `test_evidence.py`: `test_valid`, `test_invalid` |
| DG-CLS-01–03 | `tools/diagnostic-tool/ddta_diagnostics/policy.py` (`classify`, `load_policy`) | `test_policy.py`: `test_policy_switch`, `test_missing_and_repair`, `test_new_catalog` |
| VS-RC-01/03, RC-API-06 | `tools/ontology-tool/ddta_ontology/contracts_adapter.py`, `reference_comparison.py` | `test_contract_input.py`: `test_equivalent_and_corrected`; `test_contract_regression.py`: `test_baseline_equivalence` |
| VOC-VAL-05/06 | `tools/vocabulary-tool/ddta_vocabulary/adapter.py`, `validation.py` | `test_vocabulary_integration.py`: `test_joint_profile_and_correction`, `test_dirty_catalog_and_reload`, `test_registered_worker_and_location` |
| SH-INT-01–08 | `tools/shacl-tool/ddta_shacl/knowledge.py`, `adapter.py`, `runtime.py`, `projection.py` | suite `test_shacl_integration.py`, suite `test_core_shacl_migration.py`, suite `test_projection.py` |
| PAT-INT-01–06 | `tools/pattern-tool/pattern_knowledge.py`, `pattern_engine.py`, `pattern_adapter.py` | suite `test_pattern_integration.py` e suite `test_pattern_engine.py` |

Il controllo degli adattatori correnti verifica i moduli effettivamente registrati, la loro collocazione, l'uso del Template Method e l'assenza di import diretti dei servizi dell'editor nei loro percorsi eseguibili. Le importazioni utilizzate esclusivamente per le annotazioni di tipo sono ammesse. Il controllo statico non dimostra l'assenza di ogni dipendenza dinamica: le prove di esecuzione reale, equivalenza e isolamento restano obbligatorie. Il contratto comune rimane indipendente dall'ereditarietà Python per motori futuri.

## Adozione modulare della metodologia documentale (VS-DOCS-01–05)

Il framework DDTA separa l'infrastruttura di rappresentazione e analisi
della conoscenza dalla metodologia di organizzazione documentale.
Quest'ultima è una componente attivabile esplicitamente mediante il
profilo del progetto, non un vincolo imposto all'intero framework.
Un progetto ontologico o di analisi semantica può utilizzare i motori
esistenti senza adottare le categorie documentali. I servizi sono
combinabili, non livelli obbligatori di maturità.

Questa scelta favorisce la riusabilità dei componenti in contesti
progettuali diversi e l'adozione incrementale: l'integrazione non
introduce un secondo Language Server, una seconda acquisizione di
Markdown/RDF o una seconda definizione delle regole. Il nuovo Adapter
proietta lo snapshot Workspace in un indice documentale immutabile,
riutilizzato dai consumatori della stessa revisione. Il contratto
normativo dichiarativo resta proprietà del Documentation Tool.
La prova della separazione comprende attivazione/disattivazione,
identità degli snapshot, modifica della guida e invarianza degli input
RDF dei motori; cfr. `tools/vscode-tool/tests/test_documentation_workspace.py`.
Le prove GUI e l'integrazione completa dei controlli restano distinte.
