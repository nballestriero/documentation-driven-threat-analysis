# DDTA — Integrazione con gli editor mediante Language Server Protocol

Questo documento definisce la specifica funzionale dell'infrastruttura DDTA per l'integrazione con VS Code. La semantica dei modelli e i comportamenti dei motori sono definiti nelle rispettive guide; l'infrastruttura rende disponibili i servizi di analisi durante l'authoring dei documenti senza duplicarne gli algoritmi.

<a id="index"></a>
## Indice navigabile

- [Parte I — Fondamenti](#part-i)
  - [1. Language Server e Language Server Protocol](#sec-1)
  - [2. Documenti, messaggi e diagnostiche](#sec-2)
- [Parte II — Architettura DDTA](#part-ii)
  - [3. Responsabilità e organizzazione](#sec-3)
  - [4. Attivazione e isolamento dei motori](#sec-4)
  - [5. Contesto documentale e aggiornamento](#sec-5)
  - [5.1 Progetto indipendente e fonti](#sec-5-1)
  - [5.2 Estrazione, indice e gerarchia](#sec-5-2)
  - [5.3 Contesto e prestazioni](#sec-5-3)
  - [6. Proiezione dei risultati nell'editor](#sec-6)
  - [6.1 Assistenza all'authoring](#sec-6-1)
  - [6.2 Analisi esplicita e report](#sec-6-2)
- [Parte III — Esempi e verifica](#part-iii)
  - [7. Integrazione del comparatore dei contratti](#sec-7)
  - [8. Requisiti e criteri di accettazione](#sec-8)
  - [9. Riferimenti](#sec-9)

<a id="part-i"></a>
## Parte I — Fondamenti

<a id="sec-1"></a>
### 1. Language Server e Language Server Protocol

[Torna all'indice](#index)

Un editor di testo gestisce la rappresentazione e la modifica dei documenti. Un **Language Server** offre servizi che richiedono l'interpretazione del loro contenuto: diagnostiche, completamento, informazioni contestuali e navigazione. Non è necessariamente il compilatore di un linguaggio di programmazione: può offrire analisi di documenti dichiarativi e modelli semantici.

Il **Language Server Protocol (LSP)** standardizza lo scambio di informazioni tra un client integrato nell'editor e un server di linguaggio. Il server può essere riutilizzato da editor compatibili senza replicare l'analisi per ciascuna interfaccia. Il termine server indica un ruolo nella comunicazione e non implica un servizio remoto: il server DDTA opera localmente.

```mermaid
flowchart LR
    subgraph E[Editor]
      D[Documento aperto] --> C[Language Client]
    end
    C -->|Richieste e notifiche LSP| S[Language Server]
    S -->|Risposte e diagnostiche LSP| C
    S -->|Invocazione| A[Servizio di analisi]
    A -->|Risultato strutturato| S
```

*Figura 1 — Separazione tra editor e analisi. Schema generato da ChatGPT; non costituisce una proiezione ontologica.*

#### 1.1 Livelli di comunicazione

| Livello | Responsabilità |
|---|---|
| Trasporto | Trasferimento dei messaggi tra processi, ad esempio mediante standard input e standard output |
| JSON-RPC 2.0 | Rappresentazione di richieste, risposte, notifiche ed errori di protocollo |
| LSP | Definizione dei metodi, parametri, capacità e strutture proprie dei servizi di linguaggio |
| DDTA | Interpretazione semantica dei modelli e riconoscimento delle situazioni documentali |

Una richiesta JSON-RPC contiene un identificatore che permette di associare la risposta alla richiesta. Una notifica non richiede una risposta JSON-RPC. Una diagnostica può essere trasmessa mediante notifica indipendentemente da una richiesta di analisi esplicita. Il protocollo non prescrive l'algoritmo con cui il server riconosce una situazione.

#### 1.2 Capacità e ciclo di vita

All'inizializzazione client e server comunicano le capacità supportate. Il server dichiara soltanto quelle effettivamente offerte. Il supporto del protocollo per completamento, navigazione e azioni correttive non implica che DDTA implementi tali capacità. Le capacità previste comprendono sincronizzazione, diagnostiche, completamento, hover e comandi di analisi; il server dichiara soltanto quelle effettivamente implementate.

<a id="sec-2"></a>
### 2. Documenti, messaggi e diagnostiche

[Torna all'indice](#index)

Il contenuto aperto nell'editor può differire dal file presente sul disco. Per l'analisi durante l'editing il server utilizza il testo sincronizzato, non una rilettura indiscriminata dell'ultima versione salvata.

| Metodo LSP | Direzione | Significato |
|---|---|---|
| `initialize` | Client → server | Richiesta di inizializzazione e negoziazione delle capacità |
| `initialized` | Client → server | Notifica di inizializzazione completata |
| `textDocument/didOpen` | Client → server | Apertura, URI, testo e versione del documento |
| `textDocument/didChange` | Client → server | Aggiornamento del contenuto e della versione |
| `textDocument/didSave` | Client → server | Notifica di salvataggio, se prevista dalla sincronizzazione |
| `workspace/didChangeConfiguration` | Client → server | Aggiornamento della configurazione, se supportato |
| `textDocument/publishDiagnostics` | Server → client | Pubblicazione dell'insieme corrente delle diagnostiche di un URI |
| `textDocument/didClose` | Client → server | Chiusura del documento sincronizzato |
| `shutdown` / `exit` | Client → server | Richiesta di arresto e successiva notifica di uscita |

```mermaid
sequenceDiagram
    participant C as Language Client
    participant S as Language Server
    participant M as Motore DDTA
    C->>S: initialize
    S-->>C: capacità
    C->>S: initialized
    C->>S: didOpen (URI, testo, versione 1)
    S->>M: analisi dello snapshot 1
    M-->>S: risultato strutturato
    S->>C: publishDiagnostics (versione 1)
    C->>S: didChange (versione 2)
    S->>M: analisi dello snapshot 2
    M-->>S: risultato strutturato
    S->>C: publishDiagnostics (versione 2)
```

*Figura 2 — Ciclo di analisi durante l'editing. Schema generato da ChatGPT.*

Una diagnostica LSP contiene un intervallo nel documento, un messaggio e, quando disponibili, codice, origine e severità. Le posizioni sono a base zero; l'unità dei caratteri dipende dalla codifica negoziata (UTF-16 per impostazione predefinita). L'intervallo appartiene al testo, mentre l'IRI identifica un'entità RDF: non sono la stessa informazione.

<a id="part-ii"></a>
## Parte II — Architettura DDTA

<a id="sec-3"></a>
### 3. Responsabilità e organizzazione (VS-ARCH-01–03)

[Torna all'indice](#index)

L'infrastruttura segue la [guida allo sviluppo software](../../DDTA_SOFTWARE_DEVELOPMENT.md). Una sola estensione DDTA integra il Language Client in VS Code; un Language Server comune coordina i motori abilitati. I motori restano indipendenti dall'editor e conservano le proprie API e CLI.

```mermaid
flowchart TB
    C[VS Code - DDTA Language Client] <-->|LSP| S[DDTA Language Server]
    S --> R[Configurazione e registro motori]
    S --> D[Gestione snapshot e diagnostiche]
    R --> A[Adattatore Contracts]
    R -.-> B[Adattatori ulteriori]
    A <-->|API tramite worker isolato| M[Contract Comparator]
    M --> G[Diagnostic Tool]
    B -.-> N[Altri motori]
    classDef shared fill:#e8f0ff,stroke:#365c9b,color:#19365f
    class S,R,D,G shared
```

*Figura 3 — Infrastruttura comune e dipendenze. Schema generato da ChatGPT. Le linee tratteggiate identificano punti di estensione, non componenti disponibili.*

| Componente | Responsabilità | Esclusioni |
|---|---|---|
| Language Client | Interazione con VS Code, avvio del server, trasmissione eventi | Algoritmi semantici |
| Language Server | Configurazione, snapshot, orchestrazione e pubblicazione | Regole specifiche dei domini |
| Adattatore | Traduzione del contesto documentale negli ingressi dell'API e dei risultati nella forma comune | Replica dell'algoritmo del motore |
| Motore | Analisi prevista dalla propria specifica | Dipendenza dall'editor |
| Diagnostic Tool | Classificazione secondo catalogo e politica del chiamante | Interpretazione RDF e proiezione LSP |

L'organizzazione del componente è `tools/vscode-tool/`, relativa a `<DDTA_ROOT>`. `docs/` contiene specifica, guida di utilizzo e guida interna; `extension/` contiene il client; `server/` contiene il server e gli adattatori; `tests/` contiene le verifiche; `examples/` raccoglie i casi di integrazione. Le guide di utilizzo e interne descrivono esclusivamente interfacce e implementazioni effettivamente disponibili.

<a id="sec-4"></a>
### 4. Attivazione e isolamento dei motori (VS-MOD-01–04)

[Torna all'indice](#index)

Ogni motore ha un identificatore stabile, un adattatore e una configurazione esplicita. Il manifest fidato del framework registra il modulo; il profilo del progetto ne seleziona l’esecuzione. Il contratto EngineResult v1 è obbligatorio per tutti i motori. L’EngineManager e il Language Server non interpretano formati specialistici. Un nuovo motore con ingressi supportati è collegabile senza modificare il coordinatore, secondo INT-API-04 della [guida di architettura](../../DDTA_VALIDATION_ARCHITECTURE.md). L'aggiunta di un dominio ontologico conforme non costituisce l'aggiunta di un motore.

Un motore disabilitato non è importato né eseguito; la disabilitazione interrompe o invalida le elaborazioni pendenti e rimuove soltanto le sue diagnostiche. Un motore abilitato riceve il contesto pertinente ed esegue in un worker separato, con gestione di eccezioni, arresti e limiti temporali. Un guasto non deve impedire la pubblicazione dei risultati degli altri motori. Un errore tecnico non equivale a un risultato semantico privo di segnalazioni.

| Configurazione | Contracts | Motore indipendente |
|---|---|---|
| Solo Contracts | Attivo | Non caricato |
| Solo altro motore | Non caricato | Attivo |
| Entrambi | Attivo | Attivo |
| Guasto di Contracts | Guasto dichiarato | Continua a operare |

<a id="sec-5"></a>
### 5. Contesto documentale e aggiornamento (VS-DOC-01–04)

[Torna all'indice](#index)

Il contesto distingue le fonti del progetto dalle fonti della conoscenza. La selezione delle fonti è esplicita e relativa al workspace; non dipende dal nome del repository. Il documento analizzato è identificato dall'URI e dalla versione, insieme alla configurazione e alle dipendenze utilizzate. Le modifiche a una fonte di conoscenza o a una politica invalidano i risultati dipendenti, anche quando il documento di progetto non cambia.

Il server accorpa modifiche ravvicinate e scarta risultati obsoleti. Se il Turtle in editing non è analizzabile, il server segnala il problema di parsing e sospende la presentazione delle diagnostiche semantiche del modello incompleto. La correzione del buffer riattiva l’analisi senza richiedere salvataggio. La diagnostica sintattica esterna utilizzabile e corrente ha precedenza sul fallback interno; quest’ultimo conserva il motivo del parser e una posizione verificabile, anche nel documento Markdown ospitante. In assenza di una posizione verificabile usa un ancoraggio documentale, senza inventare coordinate. Il completamento tollerante resta distinto dall’analisi rigorosa (§6.1). Nessuna elaborazione scrive sul documento originale o sui file di conoscenza. Documenti e workspace distinti non condividono implicitamente configurazioni o risultati. Le fonti Turtle autonome e le regioni Turtle nei Markdown selezionati alimentano lo stesso indice e gli stessi motori.

<a id="sec-5-1"></a>
#### 5.1 Progetto indipendente e fonti (VS-PROJ-01–04)

Il progetto ha una radice e una configurazione esplicita, indipendenti dalla posizione del framework. I progetti possono essere collocati esternamente al framework; gli esempi permanenti sono collocati in `examples/`. La configurazione distingue le fonti del modello dalle fonti di conoscenza. La selezione delle ontologie e dei motori è indipendente; le fonti di conoscenza non diventano dichiarazioni di progetto. I percorsi relativi sono risolti rispetto alla radice dichiarata, non alla directory corrente del processo. Nessun file temporaneo, cache o report viene scritto nei sorgenti del framework o nei documenti di progetto.

L'inizializzazione di un nuovo progetto documentale è distinta dall'installazione
e dall'apertura. Il comando crea i due file di configurazione iniziali da template
dichiarativi, imposta esplicitamente la metodologia documentale e non anticipa
documenti, conoscenza, ontologie o richieste ai motori. Riutilizza il controllo
preliminare del lanciatore, rifiuta sovrapposizioni e destinazioni esistenti,
e non avvia l'editor. Il nome è scelto dall'autore o derivato dalla directory;
la configurazione riferisce la distribuzione installata.

<a id="sec-5-2"></a>
#### 5.2 Estrazione, indice e gerarchia (VS-INDEX-01–06)

Il Document Manager gestisce versioni e buffer. Gli estrattori separano formato fisico e contenuto: restituiscono contributi documentali con provenienza, metadati, triple e posizioni disponibili. Il supporto generico riconosce i blocchi `turtle` nei Markdown esplicitamente selezionati. I documenti strutturati Markdown DDTA possiedono intestazione YAML, campi testuali predefiniti e una sezione TTL a posizione strutturale fissa, identificata da delimitatori di apertura e chiusura definiti dallo standard documentale. I nomi esatti dei delimitatori e dei campi MR, DECISION e FR appartengono alle rispettive specifiche, non a questa guida. Le posizioni sono ricondotte al documento sorgente; se non disponibili, non sono inventate.

L'indice di progetto conserva contributi per documento, identità RDF e riferimenti inversi. Un IRI può avere asserzioni in più documenti: la rimozione di un contributo non elimina asserzioni ancora presenti altrove. Le etichette dei blank node sono locali alla singola unità Turtle (file o blocco Markdown); la medesima etichetta in unità distinte non implica identità. Le fonti di conoscenza sono indicizzate separatamente per ruolo; il grafo di un motore non dipende dalla suddivisione in file.

Per le gerarchie documentali future, ciascun figlio dichiara il proprio padre. Una DECISION dichiara il MR padre, un FR dichiara la DECISION padre. L'indice ricava figli e fratelli senza modificare i documenti o richiedere dichiarazioni inverse. La collocazione fisica non sostituisce le relazioni dichiarate. I riferimenti mancanti, ambigui o di tipo incompatibile sono distinguibili. I controlli specifici di MR, DECISION e FR appartengono ai rispettivi standard e motori.

```mermaid
flowchart TB
    A[Documenti di progetto] --> X[Estrattori]
    B[Fonti di conoscenza] --> X
    X --> I[Indice per documento e identita]
    I --> C[Context Resolver]
    C --> E[Servizi di editing]
    C --> M[Adattatori dei motori]
    classDef shared fill:#e8f0ff,stroke:#365c9b,color:#19365f
    class X,I,C shared
```

*Figura 5 — Accesso condiviso alle informazioni. Schema generato da ChatGPT.*

<a id="sec-5-3"></a>
#### 5.3 Contesto e prestazioni (VS-CTX-01–03)

Il contesto locale riguarda il documento corrente; quello contestuale comprende le dipendenze pertinenti; quello globale comprende le fonti selezionate del progetto. Ogni adattatore richiede un contesto sufficiente alla propria analisi. Per un FR, il contesto iniziale comprende gli FR fratelli, la DECISION padre e il MR padre; può estendersi tramite riferimenti espliciti. La gerarchia determina la priorità, non la validità dei riferimenti. Una vista parziale non è dichiarata equivalente a un controllo globale senza giustificazione.

L'indicizzazione iniziale acquisisce le fonti selezionate. Una modifica aggiorna il contributo interessato e i riferimenti inversi; i documenti invariati non vengono riparsati. La scoperta di file aggiunti, eliminati o rinominati è distinta dall'aggiornamento di un buffer. Le elaborazioni dipendenti sono invalidate; il completamento privilegia risposte da indici già disponibili. Le analisi onerose sono differite o esplicite; snapshot coerenti e identificabili impediscono la pubblicazione di risultati obsoleti. La misura delle prestazioni distingue numero di parsing, costo della materializzazione dei grafi, latenza di risposta e costo dei motori. I test sintetici usano 10, 100 e 1.000 documenti aggiuntivi; non si assume una soglia di latenza senza misurazioni.

<a id="sec-6"></a>
### 6. Proiezione dei risultati nell'editor (VS-DIAG-01–04)

[Torna all'indice](#index)

Ogni risultato conserva l'identità del motore, il codice diagnostico, la severità classificata e l'evidenza. L'adattatore traduce la severità senza riclassificarla.

| DDTA | LSP DiagnosticSeverity |
|---|---|
| `error` | Error (1) |
| `warning` | Warning (2) |
| `information` | Information (3) |
| `hint` | Hint (4) |

Il risultato del motore può contenere evidenze semantiche comuni, indipendenti dall'editor. Il localizzatore associa identità e triple RDF alle occorrenze originali dello stesso snapshot. In assenza di una posizione certa la segnalazione può essere documentale o riferita esplicitamente al contesto di analisi; non viene attribuita arbitrariamente a una tripla. Le informazioni semantiche complete restano disponibili nel risultato strutturato.

LSP sostituisce le diagnostiche precedenti di un URI quando il server pubblica un nuovo insieme. Il server DDTA aggrega quindi i risultati correnti dei motori attivi prima di pubblicarli, preservando la provenienza di ciascuna segnalazione. Se non restano diagnostiche pubblica un insieme vuoto. Non confonde assenza di risultati, analisi non eseguita ed esito privo di segnalazioni.

<a id="sec-6-1"></a>
#### 6.1 Assistenza all'authoring (VS-EDIT-01–04)

Il completamento ontologico usa classi, proprietà e individui delle fonti selezionate. Domain, range, specializzazioni e vincoli applicabili orientano le proposte; non costituiscono da soli una dimostrazione di validità. La selezione delle proprietà e degli individui non contiene liste di termini DDTA codificate nel client. La ricerca di individui privilegia il contesto, mantenendo accessibili le identità compatibili dell'intero progetto. Hover mostra informazioni disponibili nella conoscenza. Un buffer sintatticamente incompleto richiede riconoscimento contestuale tollerante per il completamento, distinto dal parsing rigoroso per l'analisi. Per i suggerimenti e hover, le dichiarazioni complete che precedono il primo errore nella regione Turtle del buffer corrente possono essere riutilizzate dopo parsing RDF rigoroso del prefisso. Il contributo parziale è esclusivamente di editing: non entra nel grafo di analisi, nella localizzazione o nel trasporto verso i motori. Non si conservano dichiarazioni obsolete né si inventano terminatori. Le dichiarazioni successive al primo errore nella stessa regione non sono recuperate.

I servizi dichiarano le capacità offerte e operano sulla sezione pertinente. L'assistenza ontologica non dipende dall'attivazione di Contracts. L’estrattore Markdown instrada già le richieste relative alle regioni Turtle; l’instradamento futuro per i campi YAML e testuali segue le definizioni documentali: i campi ammessi, obbligatori, i riferimenti e i tipi di destinazione sono ricavati dalle definizioni documentali, senza codificare MR, DECISION o FR nel server. L'assistenza LLM sul testo naturale potrà utilizzare lo stesso contesto e proporre dichiarazioni sottoposte ai motori deterministici e all'accettazione dell'autore. Non è una capacità richiesta alla prima integrazione.

<a id="sec-6-2"></a>
#### 6.2 Analisi esplicita e report (VS-RPT-01–04)

La Command Palette (`Ctrl+Shift+P`) espone i comandi DDTA. Non sono necessarie scorciatoie personalizzate o pannelli dedicati. Il comando di analisi completa utilizza la configurazione corrente della sessione,
inizializzata dal profilo del progetto, con ambito globale, motori selezionati e
parametri dichiarati. `DDTA: Manage Analysis Engines` espone l'attivazione
indipendente già prevista da VS-MOD-04 per ogni motore registrato. La selezione
esplicita di un motore registrato ma assente dal profilo usa i valori predefiniti;
non modifica il profilo persistente. Un motore non disponibile o un contesto incompleto è indicato nel risultato; l'assenza di diagnostiche non equivale a successo di un'analisi non eseguita.

L'analisi opera su uno snapshot coerente. Il report strutturato JSON conserva parametri, revisione, ambito, risultati originali, severità, provenienza e stato per motore; il Markdown è derivato dallo stesso risultato, senza nuova analisi. I report vengono scritti in una directory temporanea esterna al progetto e al framework; il Markdown viene aperto dall'editor. L'esportazione permanente è una scelta dell'utente. L'esecuzione onerosa non blocca l'editing; risultati obsoleti non sostituiscono le diagnostiche correnti.

<a id="part-iii"></a>
## Parte III — Esempi e verifica

<a id="sec-7"></a>
### 7. Integrazione del comparatore dei contratti (VS-RC-01–03)

[Torna all'indice](#index)

Il comportamento del comparatore è definito nella [specifica funzionale](../../ontology-tool/docs/REFERENCE_CONTRACT_COMPARISON.md) e nella [guida di utilizzo](../../ontology-tool/docs/REFERENCE_CONTRACT_COMPARISON_USAGE.md). L'adattatore acquisisce il grafo di progetto, il grafo della conoscenza, l'IRI della funzione selezionata e le opzioni del confronto. Invoca l'API pubblica `compare()`; non replica la selezione dei riferimenti, il matching o la classificazione diagnostica.

Si considerino gli esempi in `tools/ontology-tool/examples/contracts/`. Il file `knowledge.ttl` descrive un riferimento di output per `Measurement`; `project.ttl` descrive la funzione `urn:demo:Measure` con risultato caratterizzato come `Pressure`. Il riferimento richiede `Temperature`. Nell'esempio corretto `project_corrected.ttl` la caratterizzazione è `Temperature`.

```mermaid
flowchart TB
    T[Testo Turtle corrente] --> A[Adattatore Contracts]
    K[Grafo conoscenza selezionato] --> A
    F[IRI funzione e opzioni] --> A
    A -->|Grafi RDF e parametri| C[compare]
    C -->|Risultato strutturato| P[Proiezione diagnostica]
    T --> P
    P -->|Diagnostiche con URI e range| S[Language Server]
    S -->|publishDiagnostics| V[VS Code]
```

*Figura 4 — Flusso dei dati del confronto nell'editor. Schema generato da ChatGPT.*

| Stato del documento | Comportamento atteso |
|---|---|
| `Pressure` | Risultato equivalente all'API per lo stesso input; divergenza dal riferimento |
| Modifica non salvata in `Temperature` | Nuovo risultato equivalente all'API sul testo modificato; rimozione delle diagnostiche non più applicabili |
| Turtle temporaneamente non valido | Segnalazione di parsing; nessuna presentazione del vecchio confronto come corrente |
| Contracts disabilitato | Nessuna esecuzione del comparatore; rimozione delle sole diagnostiche Contracts |

Le indicazioni del comparatore restano condizionate al riferimento: non attestano adozione, conformità universale o sicurezza. Una correzione del testo è una scelta dell'autore; non è effettuata automaticamente.

<a id="sec-8"></a>
### 8. Requisiti e criteri di accettazione

[Torna all'indice](#index)

| ID | Criterio di accettazione |
|---|---|
| VS-ARCH-01 | API e CLI esistenti utilizzabili senza VS Code |
| VS-ARCH-02 | Un solo client/server DDTA coordina più adattatori |
| VS-ARCH-03 | Nessun algoritmo semantico duplicato nell'integrazione |
| VS-MOD-01 | Motore disabilitato non importato né invocato |
| VS-MOD-02 | Motore fittizio indipendente registrabile senza modifiche al comparatore |
| VS-MOD-03 | Eccezione, arresto e timeout del worker non bloccano gli altri motori |
| VS-MOD-04 | Disabilitazione invalida risultati pendenti e rimuove solo le proprie diagnostiche |
| VS-DOC-01 | Modifica non salvata analizzata con la versione corretta |
| VS-DOC-02 | Risultato obsoleto o di configurazione precedente scartato |
| VS-DOC-03 | Parsing non valido distinto dall'esito semantico; sospensione dei risultati semantici, localizzazione verificabile e recupero dopo correzione del buffer |
| VS-DOC-04 | Fonti e workspace separati; file originali invariati |
| VS-DIAG-01 | Codice, origine, severità e significato preservati |
| VS-DIAG-02 | Range verificabile oppure localizzazione documentale esplicita |
| VS-DIAG-03 | Aggregazione e rimozione corrette per URI e motore |
| VS-DIAG-04 | Nessun risultato obsoleto pubblicato dopo chiusura o disabilitazione |
| VS-RC-01 | Equivalenza del risultato strutturato con l'API del comparatore |
| VS-RC-02 | Correzione del caso di misura rilevata durante editing reale |
| VS-RC-03 | Natura consultiva e condizionata del confronto preservata |

| VS-PROJ-01 | Lo stesso progetto funziona esternamente al framework con configurazione esplicita |
| VS-PROJ-02 | Nessun output temporaneo nei sorgenti o documenti |
| VS-PROJ-03 | Creare un nuovo progetto documentale esterno con le due configurazioni iniziali da template dichiarativi, senza documenti, ontologie, motori attivi o impostazioni VS Code. |
| VS-PROJ-04 | Rifiutare destinazioni esistenti e sovrapposizioni; verificare la configurazione e la compatibilità attraverso il preflight esistente, senza avviare l'editor né sovrascrivere dati. |
| VS-INDEX-01 | Identità e riferimenti tra file riconosciuti |
| VS-INDEX-02 | Asserzioni condivise preservate dopo la rimozione di una fonte |
| VS-INDEX-03 | Una modifica non riparsa documenti invariati |
| VS-INDEX-04 | Snapshot precedente conservato e versioni obsolete respinte |
| VS-INDEX-05 | Rinomina ed eliminazione riconciliate nell'indice |
| VS-INDEX-06 | Prove di scalabilità riproducibili |
| VS-CTX-01 | Dipendenze dirette recuperabili e distinte da un contesto completo |
| VS-CTX-02 | Contesto sufficiente per ciascun motore o incompletezza dichiarata |
| VS-CTX-03 | Invalidazione delle elaborazioni dipendenti e rispetto delle versioni |
| VS-EDIT-01 | Completamento classi e proprietà da conoscenza dichiarativa |
| VS-EDIT-02 | Completamento individui tra file e ordinamento contestuale |
| VS-EDIT-03 | Hover e riconoscimento di dichiarazioni parziali |
| VS-EDIT-04 | Assistenza ontologica disponibile senza Contracts |
| VS-RPT-01 | Comando di analisi globale con profilo predefinito |
| VS-RPT-02 | JSON e Markdown coerenti con lo stesso risultato |
| VS-RPT-03 | Apertura del report temporaneo in VS Code |
| VS-RPT-04 | Snapshot, stato per motore e completezza riconoscibili nel report |

Le verifiche comprendono test unitari degli adattatori, integrazione del server con worker reali e fittizi, scambio LSP e verifica in una sessione VS Code. I criteri non attestano l'esecuzione di test: la matrice requisito–implementazione–test appartiene alla documentazione interna del componente effettivamente realizzato.

<a id="sec-9"></a>
### 9. Riferimenti

[Torna all'indice](#index)

- Microsoft, [Language Server Protocol](https://microsoft.github.io/language-server-protocol/).
- Microsoft, [Language Server Extension Guide](https://code.visualstudio.com/api/language-extensions/language-server-extension-guide).
- [JSON-RPC 2.0 Specification](https://www.jsonrpc.org/specification).
- DDTA, [Guida allo sviluppo software](../../DDTA_SOFTWARE_DEVELOPMENT.md).

### Dipendenze dell’ambiente di authoring

- **VS-ENV-01** — L’ambiente verifica la presenza, la versione dichiarata e l’identità del binario Turtle esterno. I motori autonomi non dipendono da esso. Il server esterno opera come processo locale subordinato, senza registrarsi come estensione concorrente nell’editor.
- **VS-ENV-02** — Il servizio Turtle produce le diagnostiche sintattiche; DDTA le associa al documento originale, conserva la verifica interna della validità RDF e sospende le analisi incomplete. In assenza di una diagnostica esterna utilizzabile, il controllo interno segnala l’incompletezza. Le diagnostiche semantiche degli altri servizi non sono delegate.

### Installazione e avvio riproducibile (VS-SETUP-01–07)

L'installazione dell'ambiente di authoring è distinta dalla configurazione
semantica del progetto e dall'avvio della sessione. L'interfaccia operativa
corrente è PowerShell su Windows x64; il nucleo Python resta utilizzabile
indipendentemente dall'editor.

| ID | Requisito e criterio di accettazione |
|---|---|
| VS-SETUP-01 | Installare in una directory persistente esterna ai sorgenti, con ambiente Python dedicato e client compilato; pubblicare il manifest soltanto dopo verifica delle dipendenze. |
| VS-SETUP-02 | Acquisire il server Turtle dichiarato nel manifest, verificare SHA256 e mantenere il provider del fornitore fuori dal profilo DDTA. Rifiutare un binario non corrispondente. |
| VS-SETUP-03 | Aprire un progetto valido con una release compatibile, i percorsi DDTA e il profilo isolato; configurare nel workspace la navigazione Markdown inEditor per i sorgenti della vista composta (VS-DOCS-44). L'utente decide se autorizzare il workspace. |
| VS-SETUP-04 | Riaprire un progetto senza installare, scaricare o ricompilare; conservare le impostazioni quando già coerenti. |
| VS-SETUP-05 | Rifiutare installazioni incompatibili, configurazioni non leggibili o percorsi non ammessi; consentire un controllo preliminare senza scritture nel progetto. |
| VS-SETUP-06 | Preparare l'aggiornamento in una nuova release, pubblicarlo solo dopo verifica e mantenere il manifest precedente in caso di fallimento; riallineare le impostazioni all'apertura. |
| VS-SETUP-07 | Non modificare sorgenti stabili, documenti o configurazioni semantiche del progetto. Conservare le chiavi VS Code non gestite e tenere gli output fuori dai sorgenti. |

La procedura, le precondizioni e i limiti sono nella
[guida di utilizzo](DDTA_VSCODE_USAGE.md#avvio-rapido--ambiente-windows-x64).
Il risultato positivo del lancio non equivale a conformità del modello né
alla qualificazione dell'interfaccia.

### Coordinamento dell’assistenza linguistica (VS-EXT-01–04)

| ID | Requisito |
|---|---|
| VS-EXT-01 | DDTA comunica come client LSP con un processo linguistico esterno, ne verifica le capacità e ne gestisce la terminazione. |
| VS-EXT-02 | I candidati RDF sono selezionati e deduplicati mediante identità IRI; un’etichetta o un prefisso coincidente non costituisce evidenza di identità. |
| VS-EXT-03 | Un unico servizio DDTA restituisce l’assistenza semantica per le fonti selezionate; la sintassi generica rimane responsabilità del servizio esterno. |
| VS-EXT-04 | Le diagnostiche sintattiche sono accettate soltanto per la versione corrente della regione; un errore tecnico esterno resta distinguibile e non disabilita parsing e assistenza interni. |

Il coordinatore riceve candidati esterni e candidati prodotti dall’EditingService. L’insieme dei candidati ontologici pertinenti è determinato dalla conoscenza DDTA, non dal numero o dalla qualità delle proposte esterne. Un IRI esterno che coincide con un candidato DDTA può corroborarlo; gli IRI non pertinenti non sono trasmessi. Un candidato DDTA assente dalla risposta esterna rimane disponibile. Una coincidenza testuale non prova equivalenza: prefissi diversi possono identificare lo stesso IRI, mentre la stessa etichetta può riferirsi a IRI diversi. Le modifiche proposte sono ricostruite da intervalli di sorgente verificati; comandi ed edit aggiuntivi esterni non vengono inoltrati automaticamente. I token grammaticali non RDF sono trattati separatamente. La politica iniziale accetta un sottoinsieme conservativo di token di direttiva e `a`; non realizza la grammatica Turtle completa né impone l’adozione di un contratto di riferimento.

### Turtle incorporato nel Markdown (VS-MD-01–04)

| ID | Requisito |
|---|---|
| VS-MD-01 | Le fonti Markdown sono selezionate esplicitamente nel progetto; sono riconosciute regioni Turtle multiple, senza interpretare il testo descrittivo. |
| VS-MD-02 | Le posizioni delle regioni e dei risultati si riferiscono al testo originale, comprese le modifiche in memoria e le posizioni UTF-16. |
| VS-MD-03 | L’indice e i motori consumano le medesime identità RDF indipendentemente dal formato; una regione non valida sospende le analisi che richiedono completezza. |
| VS-MD-04 | Completamento, Hover e diagnostiche sintattiche sono disponibili all’interno delle regioni Turtle; DDTA non produce completamenti ontologici nel testo descrittivo. |

La convenzione generica corrente comprende fence CommonMark non annidate a colonna zero con info string `turtle`, anche multiple. Ogni blocco ha prefissi e ambito dei blank node autonomi; l’IRI base del parsing RDF è l’URI del documento originale. I file non selezionati e le fence di altri linguaggi non contribuiscono al modello. Una fence non chiusa è disponibile all’editing ma rende incompleta l’analisi. I risultati di ciascun motore rimangono indipendenti dalla suddivisione in file e blocchi. Le regole documentali specifiche di MR, DECISION e FR non sono definite qui.


## Localizzazione delle evidenze (VS-LOC)

La mappa semantica sorgente è temporanea, incrementale a livello di documento e associata allo stesso contributo RDF. Il motore conserva le evidenze quando riconosce la situazione; non conosce coordinate, formato documentale o editor. Lo standard `semanticEvidence` è definito nella specifica del [Diagnostic Tool](../../diagnostic-tool/docs/DIAGNOSTIC_CLASSIFICATION.md). Una posizione primaria è distinta da un riferimento contestuale, che non costituisce un finding autonomo.

| ID | Requisito |
|---|---|
| VS-LOC-01 | Localizzare mediante termini RDF e triple, non etichette. |
| VS-LOC-02 | Conservare le occorrenze multiple di una tripla. |
| VS-LOC-03 | Conservare distintamente gli intervalli di soggetto, predicato e oggetto. |
| VS-LOC-04 | Riferire le coordinate al sorgente originale Turtle o Markdown in UTF-16. |
| VS-LOC-05 | Aggiornare le mappe anche per variazioni testuali semanticamente neutre; scartare risultati di altre revisioni. |
| VS-LOC-06 | Consumare evidenze comuni senza regole specifiche dei codici diagnostici del motore. |
| VS-LOC-07 | Rappresentare più posizioni e collegamenti contestuali tra fonti. |
| VS-LOC-08 | Non inventare posizioni: distinguere evidenza non localizzata e ancoraggio documentale. |


### Contesto normativo e servizio di localizzazione

L'architettura di integrazione usa la medesima selezione OWL per l'editing e il contesto dei motori. `KnowledgeService`/`KnowledgeContext` riutilizzano il registro del Vocabulary Tool; `AnalysisContext` associa la revisione normativa alla revisione documentale. Il contratto unico di ingresso è v3, con lista degli artefatti normativi obbligatoria anche se vuota; il risultato comune rimane v1. I motori restituiscono evidenze RDF, risolte dal servizio condiviso `source_locator` senza calcolo autonomo di posizioni testuali. Si vedano i requisiti INT-CTX e KC-01–08 nella [guida architetturale](../../DDTA_VALIDATION_ARCHITECTURE.md), la [guida d'uso](DDTA_VSCODE_USAGE.md) e la [guida interna](DDTA_VSCODE_INTERNALS.md).


L’integrazione SHACL usa lo stesso manifest e protocollo, senza dipendenze tra motori. Configurazione e precondizioni: [specifica SHACL](../../shacl-tool/docs/DDTA_SHACL.md) §9. Il report espone `knowledgeComponents`; una conoscenza SHACL invalida produce `incomplete` per i soli motori dipendenti. La qualificazione normativa è distinta dal collaudo di integrazione. Il [Collaudo WP02](DDTA_WP02_QUALIFICATION.md) registra le prove effettive e le limitazioni residue.


Patterns usa `requiredKnowledge: ["patterns"]`, l’artefatto catturato in request 3 e la risposta v1 senza schema parallelo. Il watcher dei file salvati ricarica cataloghi e definizioni note; un modello modificato non ricarica il catalogo. Il report conserva le occorrenze e le relative evidenze semantiche senza trasformarle in diagnostiche; PAT-INT-01–06 in [DDTA_PATTERNS](../../../ontologies/patterns/DDTA_PATTERNS.md#13-regole-di-integrazione-ddta-pat-int).

## Integrazione documentale opzionale (VS-DOCS-01–05)

| ID | Requisito |
|---|---|
| VS-DOCS-01 | Attivare la metodologia documentale soltanto mediante una dichiarazione esplicita nella configurazione di progetto, con perimetro completo o parziale. L'assenza non impone contratti documentali né acquisizione della guida. |
| VS-DOCS-02 | Costruire l'indice documentale dal medesimo snapshot Workspace delle sorgenti model Markdown, senza ripetere l'acquisizione dei testi, il parsing Markdown o il parsing RDF. Escludere sorgenti knowledge e mantenere il contributo RDF anche dei model TTL autonomi. |
| VS-DOCS-03 | Conservare insieme la revisione Workspace e il contratto normativo corrente; riusare l'indice soltanto per la stessa revisione effettiva delle sorgenti e della guida. Una modifica del contratto vale dalla successiva acquisizione. |
| VS-DOCS-04 | Rifiutare contratti o snapshot documentali non acquisibili, senza mascherarli con dati precedenti. Distinguere la disponibilità dell'indice documentale dalla completezza RDF e dal perimetro dichiarato. |
| VS-DOCS-05 | Offrire lo stato nel Language Server unico, senza modificare gli ingressi, la configurazione di attivazione o la pubblicazione degli altri motori. Rendere disponibile il contributo condiviso alla composizione documentale. |

Le verifiche di questi requisiti sono in
`tests/test_documentation_workspace.py`. L'acquisizione e la pubblicazione delle diagnostiche documentali sono
integrate nel server. La qualificazione GUI resta da effettuare.

### Pubblicazione delle diagnostiche documentali (VS-DOCS-06–10)

| ID | Requisito |
|---|---|
| VS-DOCS-06 | Eseguire indipendentemente Structure Validator e Relations Validator sullo stesso indice, con i rispettivi cataloghi e politiche diagnostiche esterne, senza replicare regole. |
| VS-DOCS-07 | Pubblicare coordinate UTF-16 sul sorgente acquisito; distinguere riferimenti primari, evidenze correlate e ancoraggi documentali; non attribuire coordinate a documenti assenti. |
| VS-DOCS-08 | Aggiornare le diagnostiche al cambiamento della revisione Workspace, compresi buffer non salvati; ritirare risultati obsoleti o non più disponibili. Conservare codice, severità classificata e provenienza. |
| VS-DOCS-09 | Conservare gli esiti e le evidenze senza posizione nello stato di progetto; rendere visibili nel log indisponibilità e risultati non localizzati. Il fallimento di un passaggio non deve sopprimere l'altro né modificare la politica dei motori RDF. |
| VS-DOCS-10 | Integrare la pubblicazione nel Language Server unico e mantenere il comportamento dei progetti senza attivazione documentale, anche in presenza di errori Turtle. |

Verifiche software: `tests/test_documentation_diagnostics.py` (compresa
una sessione LSP stdio reale). La qualifica GUI rimane distinta.

### Servizi di authoring documentale (VS-DOCS-11–15)

| ID | Requisito |
|---|---|
| VS-DOCS-11 | Esporre il catalogo delle categorie, i campi effettivi, le sezioni, le opzioni Turtle e il contratto del documento speciale dal medesimo snapshot normativo, senza un secondo schema o template editor. |
| VS-DOCS-12 | Delegare le proposte di ID al servizio dichiarativo nativo, preservando scope, stato e riferimenti entranti; offrire candidati osservati per i campi di riferimento, filtrando ambiguità, autoriferimenti e categorie parent non ammesse. Non presentare una proposta come ID riservato né un candidato come relazione validata. |
| VS-DOCS-13 | Delegare la costruzione in memoria di bozze ordinarie e speciali al generatore nativo, con scelte esplicite; non creare file, inventare contenuti o aggirare vincoli. |
| VS-DOCS-14 | Associare catalogo, candidati e bozza alla stessa acquisizione corrente (sorgenti, guida); rifiutare richieste obsolete, identità, progressioni e percorsi già osservati. La disponibilità fisica non è attestata dall'anteprima. |
| VS-DOCS-15 | Rifiutare authoring documentale quando il servizio è disattivato o il contratto non è acquisibile, senza riutilizzare scelte precedenti e senza modificare gli altri motori. |

Verifiche: `tests/test_documentation_authoring.py`. Le API server sono
operative e riutilizzate dal comando di creazione.

### Creazione guidata (VS-DOCS-16–19)

| ID | Requisito |
|---|---|
| VS-DOCS-16 | Offrire un'interazione basata sul catalogo effettivo, senza categorie o template duplicati nel client. |
| VS-DOCS-17 | Presentare un'anteprima immutabile e richiedere conferma esplicita; l'annullamento non crea file. |
| VS-DOCS-18 | Rigenerare e confrontare la bozza confermata con lo stato corrente; verificare perimetro, scope parziale e destinazione nuova prima della pubblicazione esclusiva UTF-8. Non modificare la configurazione. |
| VS-DOCS-19 | Aggiornare indice e diagnostiche dopo la creazione, distinguendo un errore successivo di indicizzazione da una mancata creazione. |

Verifiche: `tests/test_document_creation.py` e
`extension/tests/test_authoring_flow.cjs` (npm test). La qualificazione
nell'editor installato resta distinta.

### Completamento dei metadati (VS-DOCS-20–22)

| ID | Requisito |
|---|---|
| VS-DOCS-20 | Derivare suggerimenti di chiavi mancanti, valori enumerati e riferimenti osservati dai contratti effettivi e dall'indice corrente, condividendo la selezione di candidati con la creazione guidata. |
| VS-DOCS-21 | Restituire proposte non invasive con intervallo di sostituzione UTF-16 esatto; non riservare identificativi, scrivere file o modificare la revisione durante una richiesta. |
| VS-DOCS-22 | Limitare l'assistenza ai blocchi metadati documentali univoci e ai contesti YAML semplici verificabili; nessuna proposta in caso di disattivazione, contratto non disponibile o contesto ambiguo. Conservare il completamento Turtle esistente. |

Verifiche: `tests/test_documentation_completion.py`. Il completamento
dei metadati è parte del server unico; non richiede un provider YAML DDTA
separato. Qualificazione GUI ancora da eseguire.

### Navigazione e composizione documentale: servizio server (VS-DOCS-23–27)

| ID | Requisito |
|---|---|
| VS-DOCS-23 | Esporre i percorsi osservati, le categorie e le prospettive dichiarate, distinguendo documenti, sorgenti model RDF e sorgenti escluse, con scope effettivo. |
| VS-DOCS-24 | Delegare visite direzionali, selezioni e prospettive ai servizi nativi sullo stesso indice. Conservare ruoli, esclusioni, profondità, confini, riferimenti bloccati ed evidenza disponibile. |
| VS-DOCS-25 | Comporre le sorgenti incluse in una selezione documentale oppure l'intero insieme model RDF, senza knowledge, senza una nuova acquisizione e distinguendo copertura documentale da completezza RDF. Richiedere opt-in per RDF incompleto. |
| VS-DOCS-26 | Delegare la selezione SPARQL CONSTRUCT locale e l'esportazione Turtle al servizio esistente. Conservare riepilogo di provenienza per sorgente e regioni originali senza inventare coordinate nell'output serializzato. |
| VS-DOCS-27 | Collegare le richieste a un token della revisione corrente (sorgenti e guida); rifiutare opzioni non supportate, selezioni obsolete e metodologia non attiva. Non scrivere file, modificare sorgenti o configurazione. |

Verifiche: `tests/test_documentation_views.py`. Il servizio è operativo nel
Language Server ed è collegato ai comandi dell'editor.

### Contesto documentale interattivo: trasporto (DOC-05D)

| ID | Requisito |
|---|---|
| VS-DOCS-32 | Esporre albero, stati, padri, cicli e default dal servizio Context Selection nativo; versionare l'unico contratto per contesto, selezione e composizione, rifiutando contratti incompatibili. |
| VS-DOCS-33 | Espandere rami e singoli percorsi sullo stesso albero e unire esplicitamente le visite, con i filtri e le prospettive esistenti. |
| VS-DOCS-34 | Esporre provenienze per asserzione, regione, eventuali occorrenze e versione del buffer associata al token; non ricostruire coordinate nel Turtle generato. |
| VS-DOCS-35 | Verificare token e revisione delle risposte, invalidare generazioni precedenti; in assenza di default risolto o RDF completo non presentare una composizione implicita. |

Verifiche: test_documentation_views.py, test_context_protocol.py,
extension/tests/test_view_flow.cjs. Gli eventi del pannello sono integrati
nel controller dell'authoring contestuale (DOC-05E). I test di trasporto
non sostituiscono il collaudo funzionale in VS Code.

### Interazione con le viste (VS-DOCS-28–31)

| ID | Requisito |
|---|---|
| VS-DOCS-28 | Consentire selezioni esplicite tramite percorsi osservati, visite direzionali con profondità dichiarata, filtri per categoria e prospettive normative. Delegare al server i risultati. |
| VS-DOCS-29 | Offrire composizione documentale o dell'intero model e filtro CONSTRUCT opzionale; richiedere conferma esplicita per composizione RDF incompleta, senza creare un'anteprima se annullata. |
| VS-DOCS-30 | Mostrare testo Turtle esatto in un documento virtuale di sola lettura e un riepilogo separato delle evidenze, dell'acquisizione e della copertura. Non aggiungere output al modello né generare grafica. |
| VS-DOCS-31 | Consentire l'apertura delle sorgenti originali da una vista. Verificare nuovamente il token; se obsoleto, consentire solo apertura del percorso ancora osservato, con conferma esplicita, senza applicare posizioni precedenti. |

Verifiche: `extension/tests/test_view_flow.cjs` e
`extension/tests/test_view_commands.cjs` (npm test). I test
simulano le porte utente e trasporto. La qualificazione GUI resta distinta.


### Primo authoring contestuale (DOC-05E.1)

| ID | Requisito |
|---|---|
| VS-DOCS-36 | Attivare esplicitamente una vista di albero documentale nativa, distinta dall'Explorer fisico, con gerarchia e anomalie restituite dal server; distinguere indicazione di inclusione e apertura sorgente. |
| VS-DOCS-37 | Mostrare un unico documento Turtle virtuale di sola lettura a fianco del Markdown; seguire il documento originale corrente escludendo il focus della vista virtuale; rifiutare default irrisolti, RDF incompleto e risultati obsoleti. |
| VS-DOCS-38 | Leggere la politica contestuale opzionale da documentation.context nel progetto, con quattro campi esatti: includeCurrent, includeAncestors, includeSiblings (booleani) e descendantsDepth (intero non negativo o null). In assenza del blocco si applica il default nativo DOC05-C02. Modifiche alla configurazione richiedono riapertura della sessione; nessuna selezione precedente viene pubblicata come corrente. |
| VS-DOCS-39 | Invalidare subito la vista al cambiamento dei sorgenti e ricomporla automaticamente dopo inattività configurabile in VS Code (default 2000 ms; intervallo intero 250–30000 ms). Coalescere eventi buffer e file, cancellare ritardi e richieste obsolete su navigazione, refresh manuale e dispose; usare lo snapshot corrente anche non salvato, senza ripresentare una vista incompleta. |

Test permanenti: extension/tests/test_context_authoring.cjs;
test_documentation_views.py e test_context_protocol.py; il collaudo
funzionale G4 richiede una sessione reale VS Code su progetto isolato.
E.1c anticipa il ricalcolo durante editing. Pin e persistenza tra
anchor/sessioni sono definiti in E.3.

### Selezione interattiva (DOC-05E.2)

| ID | Requisito |
|---|---|
| VS-DOCS-40 | La checkbox agisce sul singolo documento. Azioni separate di inclusione/esclusione del ramo delegano l'espansione al servizio nativo. Il conteggio N/M comprende il nodo e i suoi discendenti; la spunta indica solo il nodo. Sono disponibili selezione di tutti i documenti indicizzati, svuotamento e ripristino del default. |
| VS-DOCS-41 | Conservare la selezione manuale per lo stesso anchor anche durante invalidazione, modifiche del buffer e default irrisolto. Rimuovere e segnalare percorsi non più presenti senza aggiungere implicitamente nuovi documenti o rimappare rinominati. La composizione riceve l'insieme esatto, incluso Project Framing solo se esplicitamente selezionato in modalità manuale; niente RDF parziale. In modalità Follow il cambio di anchor ripristina il default. |

Test permanenti: extension/tests/test_context_authoring.cjs e test_view_flow.cjs;
G5 richiede anche il collaudo reale VS Code.

### Selezione condivisa E.2/E.4

DOC05-F04/F09: un solo albero con un'unica selezione di documenti
condivisa tra composizione Turtle e composizione testuale.
La vista testuale può filtrare le sezioni dei documenti selezionati
senza modificare l'insieme dei documenti e senza un secondo selettore
per documento. I due compositori restano indipendenti, alimentati
dalla stessa selezione e revisione. Il Visualization Tool riceve
unicamente il Turtle generato.


### Pin e persistenza del contesto documentale (DOC-05E.3)

| ID | Requisito |
|---|---|
| VS-DOCS-42 | In modalità Pinned conservare l'insieme esatto della selezione risolta, anche se si apre un documento diverso o si perde il focus dell'editor Markdown. La selezione resta modificabile tramite gli stessi controlli E.2. L'indicatore del documento corrente è indipendente dalle spunte. Il ricalcolo automatico continua sullo snapshot corrente, senza RDF parziale. Unpin e Reset in modalità Pinned ripristinano Follow e il default dell'ultimo sorgente corrente (o il catalogo se assente). |
| VS-DOCS-43 | Persistenza locale VS Code specifica del progetto, limitata ai percorsi confermati della selezione Pinned (anche vuota). Ripristino alla prima attivazione esplicita dell'authoring nel medesimo workspace; ricomposizione da sorgenti correnti senza anchor. Rifiutare contratti incompatibili; rimuovere percorsi scomparsi, segnalare la rimozione e aggiornare lo stato salvato. Unpin/Reset cancellano lo stato persistito. Non salvare Turtle, token, revisione o buffer. |

Test permanenti: extension/tests/test_context_authoring.cjs,
test_view_flow.cjs e test_context_protocol.py (stdio reale anchorless).
Il gate G6 richiede anche il collaudo funzionale in VS Code, inclusa
la ricarica della finestra con ripristino del pin.


### Composizione testuale contestuale (DOC-05E.4)

| ID | Requisito |
|---|---|
| VS-DOCS-44 | Aprire esplicitamente una vista Markdown composta read-only con gli stessi percorsi e revisione della selezione contestuale. Mantenere il renderer agganciato al documento virtuale anche durante la navigazione dei sorgenti, indipendentemente da Follow/Pinned. Identificare i documenti e le fonti; mantenere ordine della foresta, sezioni osservate e testi originali. Nessun file temporaneo nel progetto. Ricalcolo su selezione, Follow/Pinned, editing e refresh; niente pubblicazione di risposte obsolete. Testo disponibile anche con RDF incompleto. |
| VS-DOCS-45 | Filtrare e ripristinare nella vista testuale i titoli delle sezioni realmente osservate (o regioni introduttive). La selezione dei documenti, il pin, il Turtle e la diagnostica non cambiano. Filtro locale alla sessione e non persistito. |
| VS-DOCS-46 | Offrire layout compact predefinito e standard alternativo per la documentazione composta, configurabili tramite ddta.composedDocumentationLayout e commutabili durante la sessione. Variazioni di presentazione sul risultato testuale già acquisito, senza chiamate al server, effetti sulla selezione, RDF o filtri. Non alterare gli stili globali Markdown o i corpi originali. |

La vista composta usa la Markdown Preview virtuale bloccata. I link
relativi alla radice del workspace aprono i sorgenti nel medesimo ambiente,
con la preferenza inEditor gestita dal lanciatore (VS-SETUP-03).
Le verifiche automatiche e il collaudo funzionale restano distinti.
