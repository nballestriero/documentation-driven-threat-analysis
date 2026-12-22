# DDTA — Architettura interna dell'infrastruttura di progetto

## 1. Responsabilità e flusso

Il nucleo di indicizzazione di `ddta_workspace` non dipende da LSP o dai motori. `ProjectConfig`
seleziona le fonti. `ProjectIndex.refresh()` riconcilia la selezione con i file
su disco; `update_buffer()` riceve invece testo e versione dall'utilizzatore.
L'estrattore restituisce un contributo immutabile; l'indice sostituisce le voci
relative a quel documento. `snapshot()` restituisce la revisione e i contributi;
`Snapshot.graph(role)` materializza un grafo indipendente.

```mermaid
flowchart LR
    C[ProjectConfig] --> R[refresh]
    B[update_buffer] --> U[_update]
    R --> U
    U --> E[TurtleExtractor]
    E --> P[_replace]
    P --> I[ProjectIndex]
    I --> S[Snapshot]
    S --> G[graph role]
```

*Figura 1 — Flusso delle chiamate e dei dati. Schema generato da ChatGPT.*

`_update()` riutilizza le triple quando il testo e il ruolo non cambiano.
`_replace()` aggiorna gli indici soggetto e oggetto per il solo documento
interessato, conservando tutti gli altri contributi. Un errore di parsing
rimuove le triple obsolete della regione e conserva il messaggio. Le altre
regioni valide possono alimentare l’assistenza; l’analisi completa resta sospesa. `snapshot.complete` indica
soltanto l'assenza di errori di estrazione, non validità semantica o completezza
rispetto a fonti non selezionate. Un grafo di ruolo con errori è rifiutato.

## 2. Limiti e costi

`refresh()` legge le fonti selezionate per riconoscere cambiamenti; non riparsa
quelle invariate. `update_buffer()` non scandisce il filesystem. La costruzione
di uno snapshot visita i documenti; la materializzazione di un grafo visita
le triple del ruolo. Non sono ancora implementati cache dei grafi materializzati,
invalidazione transitiva selettiva dei risultati,
risoluzione gerarchica MR/DECISION/FR o scheduler parallelo. `related_documents()`
restituisce solo dipendenze dirette via identità RDF, non una vista sufficiente
per ogni motore. L'indice è a singolo scrittore; i worker ricevono un AnalysisContext catturato.

## 3. Tracciabilità

| Requisiti | Implementazione | Test |
|---|---|---|
| VS-INDEX-01/02 | locations, referenced_by, graph | test_cross_file, test_duplicate_triple |
| VS-INDEX-03/04, VS-DOC-01 | update_buffer, _update, snapshot | test_incremental |
| VS-INDEX-05 | refresh | test_rename_delete |
| VS-INDEX-06 (numero parsing) | parse_count | test_scale |
| VS-DOC-03 | TurtleExtractor, Snapshot.graph, ParseIssue, parse_issue, Server.publish | test_invalid, test_parse_issue, test_parse_location, test_external_syntax |
| VS-DOC-04 | ProjectConfig.sources | test_overlap |
| VS-CTX-01 | related_documents | test_related |
| VS-RC-01 (compatibilità ingressi) | Snapshot.graph, API pubblica esistente | test_equivalent_and_corrected |

Gli altri requisiti della specifica riguardano il componente completo e non
sono attestati da questi test.

## 4. Esecuzione dei motori e report

`ContextResolver.resolve()` visita i documenti connessi attraverso i riferimenti
in avanti e inversi; distingue copertura globale e connettività. Contracts
richiede il modello globale: una vista parziale viene rifiutata.
`EngineManager.analyze()` acquisisce un AnalysisContext con le revisioni di progetto e conoscenza, esegue le richieste in
sequenza tramite `subprocess.run` e conserva gli stati individuali. Il modulo
`engine_worker.py` riceve un AnalysisContext serializzato in JSON v3 da `worker_protocol.py`,
ricostruisce le identità RDF e il registro senza riparsare Turtle, verifica la revisione della conoscenza e restituisce un EngineResult v1.
Il processo figlio non usa `multiprocessing.Pipe`; stdout è riservato al risultato
strutturato e il timeout termina il processo figlio.
`ddta_ontology.contracts_adapter.analyze()` invoca il Template Method `DDTAEngine.run()`; il suo hook individua funzioni tipizzate esplicitamente (anche mediante sottoclassi dichiarate), materializza i grafi e invoca `compare()`. L’adattatore conserva il risultato specialistico e costruisce i finding con il contesto della funzione. Il worker verifica `EngineResult` anche per adattatori senza ereditarietà. Il manifest fidato `server/engines.json` definisce i moduli e i percorsi di importazione; l’EngineManager non seleziona formati specifici dei motori. La libreria `tools/common/ddta_engine` contiene tipi, Template Method e schemi del protocollo, senza dipendenze dal Language Server. Vedere [sviluppo dei motori](../../common/docs/DDTA_ENGINE_DEVELOPMENT.md).
Il report Markdown è derivato dal risultato JSON; i sorgenti non sono modificati.
Il server LSP pubblica i risultati correnti solo quando le revisioni del progetto e della conoscenza corrispondono; schedula il lavoro dei motori su un contesto separato. L’invalidazione resta conservativa e globale.

| Requisiti | Implementazione | Test |
|---|---|---|
| VS-CTX-01/02 | ContextResolver | test_context |
| VS-RC-01/03 | contracts_adapter, EngineManager | test_contracts_and_buffer |
| VS-MOD-01/02/03 | EngineManager.run | test_isolation |
| INT-API-01–04 | DDTAEngine, protocollo, manifest, EngineManager | test_engine_results, test_independent_native_diagnostics, test_invalid_request |
| VS-RPT-01 | load_profile | test_profile |
| VS-RPT-02/04, VS-PROJ-02 | write_report | test_report |
| VS-DOC-03 | EngineManager.run | test_invalid |

### 4.1 KnowledgeService e KnowledgeContext

`knowledge.py` acquisisce gli OWL disponibili mediante l'API del Vocabulary Tool. Il registro conserva l'identità di modulo e la vista esplicita attiva; i riferimenti sono le triple dei contributi `knowledge` già indicizzati. Il Facade espone grafi indipendenti, mantenendo le identità dei riferimenti originali per il Source Locator. Il resolver acquisisce la conoscenza una volta per contesto. Un cambio ai soli documenti di modello non rilegge il registro. Un reload completo viene validato in base alla configurazione, alla sintassi Turtle e alla costruzione del registro; se fallisce non sostituisce il contesto precedente. Il contesto stale è segnalato e nessun nuovo worker analizza su di esso. Il codice non introduce un parser di ontologie, una nuova politica diagnostica o una seconda indicizzazione. Le shape configurate sono acquisite dal KnowledgeService tramite SHACL Tool; l’artefatto normativo v3 conserva grafo e metadati. Il manifest richiede `requiredKnowledge: ["shacl"]`. Un errore del componente SHACL blocca soltanto i motori dipendenti, non il registro OWL. Il risultato resta v1.

Il servizio mantiene le sorgenti normative catturate, la revisione e lo stato di errore. `Server._refresh_knowledge()` sostituisce la vista di EditingService e, se necessario, riavvia l'adattatore del server Turtle esterno passandogli il medesimo grafo OWL. I file OWL attivi sono osservati tramite le notifiche dei file del progetto. Un evento su un OWL inattivo marca il catalogo disponibile come da aggiornare, senza ricaricarlo. Il client può invocare `ddta/reloadKnowledge` e leggere lo stato in `ddta/health`. Il report registra le due revisioni, moduli attivi ed errore di conoscenza. I consumatori del catalogo disponibile devono tener conto del flag `catalogDirty` della sessione. Non si genera automaticamente OWL da Markdown; la configurazione viene riletta al riavvio. I requisiti KC-01–06 e i relativi test sono nella [guida architetturale](../../DDTA_VALIDATION_ARCHITECTURE.md#65-contratto-operativo-del-knowledgecontext).

## 5. Assistenza ontologica

`editing.cursor_context()` riconosce la posizione del cursore in una
sotto-grammatica di dichiarazioni Turtle piatte, separatamente dal parsing RDF.
`EditingService._refresh()` combina il vocabolario selezionato con i contributi
validi dell'indice; in modalità gestita usa il KnowledgeContext, non uno schema aperto autonomamente. La vista è riutilizzata finché la revisione non cambia, ed è invalidata anche dal cambio di conoscenza.
`complete()` seleziona classi, proprietà o individui secondo il contesto,
risolve sottoclassi e semplici unionOf, filtra il frammento digitato e restituisce
intervalli di sostituzione. Domain e range multipli sono trattati come
intersezioni. Il risultato è un suggerimento, non una verifica SHACL o una
conclusione OWL completa. `hover()` legge commenti e label espliciti.

La vista viene ricostruita integralmente alla prima richiesta dopo una
revisione: non si riparsano i file, ma il costo di materializzazione cresce
con le triple. Le richieste successive alla stessa revisione riutilizzano
la vista. L'ordinamento privilegia il documento corrente, poi l'ordine lessicale;
la gerarchia MR/DECISION/FR e le precedenze contestuali non sono implementate.
Le regioni non valide non contribuiscono triple; non si riutilizzano asserzioni
obsolete. Le regioni valide di un documento parzialmente non valido sono utili
per l’editing, ma non costituiscono uno snapshot analizzabile. Le posizioni interne sono offset Python; il server le converte in range LSP UTF-16.

| Requisiti | Implementazione | Test |
|---|---|---|
| VS-EDIT-01 | complete, _matches, _ancestors | test_classes, test_properties, test_extension |
| VS-EDIT-02 (riferimenti tra file, priorità locale) | complete, _types | test_objects_and_buffer, test_extension, test_local_priority, test_same_file_incomplete, test_prefix_boundaries, test_same_region_editing_prefix |
| VS-EDIT-03 (sotto-grammatica) | cursor_context, hover | test_hover_and_cache, test_ranges_and_unsupported |
| VS-EDIT-04 (indipendenza API) | EditingService | test_hover_and_cache |

Gli individui delle fonti di modello e conoscenza sono candidati distinti per
IRI; un contratto di riferimento suggerito per compatibilità di tipo non è
automaticamente adottato. I vincoli specialistici richiedono ulteriori controlli.

## Collegamento LSP

`lsp_server.py` riceve messaggi JSON-RPC con framing Content-Length su stdio.
Il coordinatore mantiene l’indice in un solo thread; un lettore inserisce i
messaggi in coda e un executor analizza uno snapshot tramite EngineManager.
Il debounce è di 600 ms. La generazione di editing impedisce la pubblicazione
di risultati calcolati prima dell’ultima modifica elaborata. Le analisi
manuali conservano il proprio contesto e generano un report storico marcato obsoleto se
successivamente cambia il documento o la conoscenza. La localizzazione delle diagnostiche
utilizza il servizio condiviso `locate(index, evidence, revision=...)` e le occorrenze RDF dell'indice corrente, con ancoraggio documentale esplicito quando non esiste una posizione verificabile. `LocatedEvidence.range(index)` rifiuta una revisione non più corrente. Questo servizio è utilizzabile anche senza LSP; non viene reimplementato dai motori specialistici. I worker non ricevono le posizioni, ma restituiscono le evidenze RDF. La mappa dei singoli assiomi generati da YAML e delle inferenze non è ancora implementata.
Il test `test_session` esercita il processo LSP reale tramite stdin/stdout;
non sostituisce le prove con il client VS Code.

Limiti: analisi globale dopo modifica, un solo progetto locale, nessuna cancellazione anticipata del worker già
avviato, nessuna localizzazione puntuale delle strutture anonime complesse, nessun reload dinamico
della configurazione. Il cambio di attivazione vale per la sessione.

### Verifica del client e tracciamento

`checkSession` interroga `ddta/health`, i provider di completamento e Hover
tramite i comandi VS Code, poi `ddta/analyze` e la collezione di diagnostiche.
Controlla l’insieme esatto delle proprietà e gli IRI, gli intervalli di modifica,
la presenza di individui in entrambi i formati, le diagnostiche su buffer non
salvati e la corrispondenza delle posizioni. Le prove sono riferite alla fixture
mista, non a un progetto arbitrario. Il server registra URI, percorso
risolto, versione, posizione, tipo di contesto e candidati limitati; non
registra l'intero buffer. `file_path` normalizza il separatore di unità
Windows codificato in URI prima della decodifica ordinaria.

| Requisiti | Verifica |
|---|---|
| VS-DOC-01 | test_encoded_drive, test_session con CRLF |
| VS-EDIT-01–04 | test_session con documento completo e completamenti, checkSession |
| VS-DIAG-01, VS-RPT-01 | checkSession, test_session |

La prova del client richiede una sessione VS Code reale; non equivale a un
test automatico della presentazione grafica o della digitazione.

## 6. Regioni Turtle e coordinamento del servizio esterno

`TurtleExtractor` delega a `ddta_rdf.acquire_source()`, che acquisisce il buffer
una sola volta tramite `ddta_markdown.parse_text`. Il servizio RDF seleziona i fence per
info normalizzata e fornisce contesto, delimitatori, chiusura e intervalli.
Il Workspace conserva il vincolo di fence Turtle non annidati a colonna zero
e rifiuta CR isolati. Una `TurtleRegion` usa direttamente `content_span` e
`document.extract`, senza normalizzare CRLF o caratteri Unicode. Poiché il
parser RDF riceve il sottointervallo originale contiguo, la conversione
relativa è una somma di offset Python; la SourceMap del contenuto
normalizzato non è necessaria e non viene duplicata.
`positions.py` converte da e verso posizioni UTF-16. `region_at()`
distingue il cursore in una regione dal cursore nel testo o sulla fence.
`TurtleExtractor` analizza ogni regione con un grafo RDFLib distinto e IRI
base del documento originale; `ProjectIndex` conserva contributi per documento.
Il contributo RDF per regione è conservato in `ExtractedDocument.rdf_source`. Il worker riceve le triple e l’indicazione di errore, non le mappe di editing o lo snapshot Markdown.

```mermaid
flowchart TD
    VS[VS Code] <-->|LSP| DDTA[Server DDTA]
    DDTA --> MAP[Regioni e source mapping]
    MAP --> EDIT[EditingService]
    MAP --> EXT[SyntaxAdapter]
    EXT <-->|LSP stdio| TLS[Turtle Language Server]
    EDIT --> COORD[Completion Coordinator]
    EXT --> COORD
    COORD --> DDTA
```

*Figura 2 — Flusso di coordinamento. Schema generato da ChatGPT.*

`ExternalLanguageClient` gestisce un processo e il framing Content-Length.
Un thread drena stdout; stderr rimane in un log temporaneo separato. Il
coordinatore mantiene un solo scrittore; le richieste originate dal servizio
esterno sono trattate secondo il sottoinsieme implementato. La negoziazione
verifica UTF-16 e sincronizzazione full o incremental. `SyntaxAdapter` verifica
`serverInfo` e la capacità di completamento, crea un workspace temporaneo
contenente il vocabolario e assegna a ogni regione aperta un URI virtuale.
Non trasferisce riferimenti a processi esterni come autorità sulle identità
RDF. Le modifiche a testo sono versionate e la chiusura ritira gli URI.

`assistance.coordinate()` estrae `data.iri` dalla risposta Turtle 0.24.0.
Questa chiave è specifica di quel server: non è una garanzia del protocollo
LSP. L’identità, non `label`, `filterText` o `sortText`, determina la
corroborazione di un candidato ontologico. L’insieme e l’ordine rimangono
quelli dell’EditingService; si deduplica per IRI e si aggiunge la provenienza
`external-iri` quando verificata. Un candidato con lo stesso label e IRI
diverso viene escluso. Un alias con IRI coincidente è riconosciuto. Le proposte
esterne prive di IRI non sono considerate conferme semantiche. Il testo da
inserire e il range sono quelli DDTA, non edit arbitrari del provider esterno.
`syntax_items()` gestisce separatamente un sottoinsieme di token grammaticali
nel contesto riconosciuto. Non inoltra comandi, snippet o edit aggiuntivi.

`SyntaxAdapter.poll()` filtra le notifiche `publishDiagnostics` per URI,
versione, provenienza `turtle` e codice `syntax`; una notifica priva di
versione o riferita a una regione ritirata non è pubblicata. Le posizioni
sono validate e rimappate. Il server aggrega i risultati sintattici correnti
con quelli specialistici della stessa generazione, senza sostituire i secondi
quando arriva una notifica sintattica. In mancanza di un errore sintattico
esterno utilizzabile, il parsing interno produce `DDTA-PARSE`. `ddta_rdf.parser.parse_issue` isola la dipendenza dalla struttura di `BadSyntax` di RDFLib: verifica la corrispondenza del buffer, la coerenza di riga e offset e il motivo disponibile. `ParseIssue` conserva motivo e intervallo nel sorgente, acquisiti da `workspace` con la regione Turtle; `Server.publish` converte gli offset in coordinate LSP UTF-16. Il range è di un carattere quando verificabile (punto a EOF); coordinate non verificabili degradano all’ancoraggio documentale, senza ricostruzioni ipotetiche. Un errore sintattico esterno corrente sopprime la duplicazione del fallback, non lo stato di parsing incompleto. Le diagnostiche semantiche del modello incompleto sono sospese fino alla correzione. Le regressioni `test_parse_issue`, `test_parse_location` e `test_external_syntax` verificano anche CRLF, Unicode, Markdown, versioni obsolete e ripristino senza salvataggio.
Il campo `reportedVersion` distingue una risposta vuota del servizio esterno
all’ultima versione dall’invalidazione delle vecchie diagnostiche. Il comando
interno `ddta/syntaxStatus` espone questa evidenza al controllo della sessione.
Un problema del processo esterno è registrato in `externalStatus` e nel log;
il coordinatore conserva i servizi DDTA disponibili.

Limiti: la richiesta esterna di completamento occupa il coordinatore fino
alla risposta o al timeout di 3 secondi (inizializzazione: 20 secondi).
Non sono ancora disponibili cancellazione delle richieste esterne, riavvio
automatico del servizio guasto, formattazione, Code Actions, Semantic Tokens
o delega completa dell’Hover. I token grammaticali supportati non costituiscono
una grammatica completa. Le mappe sono per regioni contigue, non per ogni
tripla. Non sono supportati fence annidati o indentati, dichiarazioni di
prefissi condivise implicitamente tra blocchi o il caricamento di nuovi file
non ancora presenti su disco. Le prove di prestazione e l’assistenza
specialistica rimangono separate.

| Requisiti | Implementazione | Verifica |
|---|---|---|
| VS-EXT-01/03 | ExternalLanguageClient, SyntaxAdapter, Server | test_editor_bridge (processo simulato), checkSession (server reale richiesto) |
| VS-EXT-02 | coordinate, syntax_items | test_iri_filter, test_editor_bridge |
| VS-EXT-04 | SyntaxAdapter.poll, Server.publish | test_editor_bridge, test_external_failure, test_external_syntax |
| VS-MD-01/02 | turtle_regions, TurtleRegion, positions | test_regions, test_editor_bridge |
| VS-MD-03 | TurtleExtractor, ProjectIndex, Contracts adapter | test_index_and_contracts |
| VS-MD-04 | Server.handle, checkSession | test_editor_bridge, checkSession |

I test Python esercitano l’API consolidata e un processo LSP simulato. Il
controllo del binario effettivo, della compilazione TypeScript e dei provider
VS Code richiede l’ambiente editor; non è deducibile dal superamento dei test
Python.

## Localizzazione semantica (VS-LOC-01–08)

`common/ddta_rdf/parser.py` isola l'adattatore delle produzioni interne di RDFLib. `parse_region()` produce insieme il grafo e le occorrenze esplicite; verifica che ogni tripla localizzata appartenga al grafo e traduce gli offset attraverso `TurtleRegion.original()`. `ExtractedDocument.occurrences` è la mappa temporanea immutabile del documento. Non esiste un secondo indice mutabile con versionamento indipendente: il `ProjectIndex` sostituisce la mappa insieme al contributo RDF anche per variazioni di soli spazi o ritorni a capo. Le altre mappe non vengono ricostruite. Una versione identica nel contenuto può riutilizzare gli stessi intervalli; un errore sintattico annulla la mappa del documento. Le posizioni non attraversano il protocollo del worker.

`source_locator.locate()` interpreta soltanto `semanticEvidence` (specifica comune del Diagnostic Tool). Decodifica i termini RDF, usa gli indici soggetto/riferimenti per restringere le fonti e verifica ruolo e triple, non le etichette. Per ogni evidenza primaria conserva le occorrenze distinte. Le relazioni mancanti sono ancorate al soggetto, non a una tripla inesistente. Le evidenze di contesto sono collegate mediante `relatedInformation`, senza creare una violazione nel riferimento. `publish()` verifica la revisione del risultato e usa gli intervalli UTF-16 dello stesso contributo. Una diagnostica può apparire in più posizioni senza modificare il finding originale nel report.

La mappa vive in memoria e non è scritta nei sorgenti. L'adattatore usa API interne di RDFLib, quindi aggiornamenti della dipendenza richiedono regressioni. Il fallback usa il parser ordinario, conserva il grafo valido senza inventare intervalli e registra `location_errors`. `ddta/health` espone `locationAdapterErrors` e `unlocatedTriples`. Quest'ultimo conta triple distinte senza alcuna occorrenza disponibile, non la copertura di tutte le occorrenze testuali. Le property list anonime e le collezioni sono analizzate semanticamente ma non localizzate in modo puntuale. Un'evidenza senza posizione può avere un ancoraggio documentale esplicito oppure essere presentata nel contesto di analisi; il report mantiene sempre il finding. Non è previsto il recupero parziale delle posizioni di un documento sintatticamente incompleto. La ricerca scorre le occorrenze dei soli documenti candidati, senza indicizzazione inversa delle singole triple. Non sono ancora misurate latenze su progetti grandi.

| Requisiti | Test |
|---|---|
| VS-LOC-01–05 | `test_unsaved_whitespace_and_alias`, `test_parser_equivalence_and_literals`, `test_duplicates_and_move` |
| VS-LOC-06–07 | `test_inverted_and_split`, `test_reference_not_project`, `test_divergence_reference_context`, `test_missing_parent` |
| VS-LOC-05/08 | `test_live_debounce`, `test_incomplete_and_fallback` |

### Precondizioni del manifest e catalogo disponibile

Il manifest dichiara facoltativamente `requiresFreshCatalog` (VOC-VAL-06), come per la copertura `requiresFullModel`. Il coordinatore cattura `catalogDirty` nel contesto locale e non avvia il worker che richiede catalogo fresco finché lo stato è obsoleto. Il passaggio allo stato dirty invalida la generazione delle analisi precedenti senza ricaricare un modulo inattivo. Il reload riuscito consente nuove analisi; la richiesta JSON v3 non trasporta lo stato perché i worker che ne dipendono non sono avviati con catalogo dirty. Il report include lo stato. Il manifest registra il Vocabulary Adapter esterno a `ddta_workspace`; la localizzazione delle sue evidenze usa il medesimo `locate` di Contracts. Nessun dispatch specialistico è introdotto nel Language Server.


SHACL: configurazione e modalità di qualificazione in [DDTA_SHACL_USAGE](../../shacl-tool/docs/DDTA_SHACL_USAGE.md). Le sorgenti normative salvate richiedono reload del componente; gli artefatti non validi non sono trasmessi come validi. `knowledgeComponents` espone l’errore per componente. `test_shacl_integration` verifica trasporto, reload e indipendenza; le prove grafiche effettivamente svolte sono registrate nel [Collaudo WP02](DDTA_WP02_QUALIFICATION.md); non attestano una qualificazione esaustiva.


Patterns usa `requiredKnowledge: ["patterns"]`, l’artefatto catturato in request 3 e la risposta v1 senza schema parallelo. Il watcher dei file salvati ricarica cataloghi e definizioni note; un modello modificato non ricarica il catalogo. Il report conserva le occorrenze e le relative evidenze semantiche senza trasformarle in diagnostiche; PAT-INT-01–06 in [DDTA_PATTERNS](../../../ontologies/patterns/DDTA_PATTERNS.md#13-regole-di-integrazione-ddta-pat-int).

### Editing di una regione Turtle incompleta (VS-EDIT-02/03, VS-DOC-03)

`LocatedParser.directiveOrStatement` osserva il termine delle produzioni RDFLib concluse con punto. Se anche il parser ordinario rifiuta la regione, il prefisso fino all’ultima produzione completa viene riparsato rigorosamente in un grafo indipendente; le triple eventualmente emesse dalla produzione fallita non vengono riutilizzate. `IncompleteRegion` trasferisce soltanto tale contributo a `TurtleExtractor`, che lo memorizza in `ExtractedDocument.editing_triples` per i documenti di modello. `EditingService` unisce questo contributo alla propria vista revisionata, anche per la priorità locale. Non entra in `triples`, negli indici semantici, nelle occorrenze o nel contratto worker. `Snapshot.complete` resta falso e la diagnostica sintattica rimane. I test coprono identità locali, cancellazione e cambio di tipo nel buffer, delimitatori dentro letterali, numeri e commenti, Markdown e richiesta LSP con range UTF-16. Il recupero si ferma al primo errore nella regione; non è un parser di riparazione generale.


### Attivazione dinamica dei motori (VS-MOD-04, INT-API-04)

`ddta/listEngines` restituisce ID, registrazione, presenza nella configurazione
corrente e stato di attivazione, senza importare adattatori. Il client costruisce
il selettore a partire dalla risposta. `ddta/setEngineEnabled` accetta un ID e
un Boolean; modifica un solo `EngineRequest` (o crea la richiesta predefinita
per un motore registrato selezionato esplicitamente). Gli ID non registrati
non sono attivabili. Il profilo su disco rimane invariato. Il comando non
richiede un nuovo protocollo worker né un metodo specialistico.

Il server incrementa la generazione di analisi, esclude il risultato del
motore modificato dalle diagnostiche correnti e conserva i risultati dei
peer relativi alla revisione corrente. I job precedenti non possono pubblicare
risultati dopo il cambio di generazione; il normale debounce pianifica un
nuovo snapshot. I cambi di stato identici sono no-op. L'eventuale job in corso
non viene terminato anticipatamente: rimane soggetto al timeout comune.

```mermaid
sequenceDiagram
    participant E as VS Code
    participant L as Language Server
    participant M as Engine Manager
    participant W as Worker registrato
    E->>L: listEngines
    L-->>E: Stati dal registro e profilo corrente
    E->>L: setEngineEnabled(id, enabled)
    L->>L: Invalida generazione e filtra risultato interessato
    L-->>E: publishDiagnostics / stati aggiornati
    L->>M: Analisi snapshot e richieste correnti
    M->>W: Contratto worker comune
    W-->>M: Risultato standard DDTA
    M-->>L: Risultati
    alt Generazione corrente
        L->>L: Localizzazione semantica
        L-->>E: publishDiagnostics
    else Generazione superata
        L->>L: Scarta pubblicazione obsoleta
    end
```

*Diagramma di sequenza generato da ChatGPT.*


## Installazione e lancio dell'editor (VS-SETUP-01–07)

Gli script PowerShell in `scripts/` risolvono i percorsi e inoltrano le
opzioni ai moduli Python standard-library `editor_setup.py` e
`editor_open.py` e `editor_new.py`. Questi non sono motori di analisi: non implementano il
protocollo LSP e non duplicano la lettura della configurazione semantica.

### Organizzazione dell'ambiente persistente

```text
Editor/
    editor-root.json
    installation.json
    releases/<id>/
        extension/              # client, dipendenze npm e out/extension.js
        server/                 # server DDTA
        common/                 # servizi condivisi
        python/                 # virtualenv
        python-freeze.txt
        editor-dependencies.json
        dependencies/           # acquisizione separata del fornitore Turtle
        acquisition-profile/
    editor-profile/
    editor-extensions/
    reports/<project-id>/
    workspaces/<project-id>/
```

L'installatore `install()` controlla piattaforma, strumenti e destinazione.
`editor-root.json` identifica una directory di proprietà DDTA; `.install.lock`
impedisce installazioni simultanee. La destinazione non può sovrapporsi al
repository. La release viene costruita direttamente nel suo percorso finale
per non spostare il virtualenv dopo la creazione. `runtime_roots()` ricava
le radici di importazione dal registro canonico dei motori e dai servizi
comuni; le dipendenze Python vengono installate dai requirements presenti
in tali radici e dalla copia di `common`. Si verificano `pip check` e gli
import dei worker registrati. Il client è compilato nella release; il
manifest del fornitore identifica versione, piattaforma, nome e digest del
binario Turtle. `verified_binary()` richiede un solo file corrispondente
al digest. L'estensione del fornitore non deve essere presente tra le
estensioni del profilo DDTA.

### Contratto dell'installazione e compatibilità

`installation.json` è un oggetto JSON interno con `schemaVersion: 1`.
Contiene `frameworkRoot`, `frameworkFingerprint`, `release`, `python`,
`extension`, `externalServer`, `externalSha256`, `editorProfile`,
`editorExtensions`, `reportsRoot`, `workspacesRoot` e `code`. La versione
è condivisa con il lanciatore; non si applicano conversioni di versioni
incompatibili. `fingerprint()` calcola SHA256 sui percorsi relativi e digest
dei file software delle radici runtime e sul manifest delle dipendenze;
esclude documentazione, test, esempi e directory di build secondo la politica
`ignored()`. Non identifica ogni file del progetto o dell'ontologia e non
è una firma di autenticità o una verifica integrale di tutti i file installati.
I worker utilizzano anche il framework originale indicato da `frameworkRoot`;
la compatibilità evita di mescolare revisioni software differenti.

`publish_json()` scrive un temporaneo nella stessa directory e sostituisce
il manifest con `os.replace` soltanto dopo i controlli, incluso il confronto
finale del fingerprint. Un aggiornamento fallito non seleziona la release
incompleta; non garantisce che una release precedente rimanga compatibile
con sorgenti del framework nel frattempo modificati. Le release non attive
non vengono rimosse automaticamente; il profilo e gli output sono separati
dalle release. Il lock viene rimosso nel blocco `finally` durante una normale
uscita, ma può restare dopo una terminazione anomala.

### Inizializzazione di un progetto documentale (VS-PROJ-03/04)

`New-DDTAProject.ps1` delega a `editor_new.create()`. Le configurazioni
sono inizializzate dai template in `templates/document-project/`, separati
dal codice; le sole sostituzioni riguardano il nome e il percorso del
framework, codificati come stringhe JSON valide in YAML. Si preferisce
un percorso relativo alla nuova radice, con ripiego su quello assoluto
quando non è possibile (unità diverse). La directory deve essere nuova;
`repository_root()` e `overlaps()` condividono la protezione degli alberi
sorgente e dell'installazione. Le due scritture sono esclusive.
Il creatore invoca `editor_open.prepare(..., check_only=True)`, quindi non
duplica la validazione della configurazione, del fingerprint o dell'editor.
Non concede workspace trust e non avvia VS Code. In caso di errore gestito,
tenta di rimuovere soltanto i file appena scritti e non modificati, quindi
la directory se vuota. Non esegue cancellazioni ricorsive; possono
rimanere directory padre create, file modificati o residui dopo
un'interruzione anomala. Gli script e i template sono utilizzati direttamente
dalla distribuzione e non fanno parte delle radici del fingerprint runtime.
Non occorre ricompilare l'editor per la sola aggiunta di questi file.

### Lancio e validazione preliminare

`editor_open.prepare()` verifica proprietà e versione dell'installazione,
fingerprint, percorsi registrati, componenti richiesti e SHA256 Turtle. Il
lettore `validate_project()` usa l'interprete della release, `ProjectConfig.load()`
e `load_profile()` già esistenti: verifica il formato e la corrispondenza
con il framework, non esegue una validazione semantica. Il controllo della
lista delle estensioni impedisce l'avvio con il provider Turtle concorrente.
Le directory di report e workspace sono distinte per progetto, mediante
SHA256 del percorso risolto con `casefold()` su Windows.

`settings_object()` accetta un oggetto JSON rigoroso e rifiuta JSONC, chiavi
duplicate e costanti numeriche non standard; non tenta una correzione
silenziosa. Il merge conserva i valori non gestiti e aggiorna solo
`ddta.python`, `ddta.externalServer`, `ddta.externalRoot`, `ddta.reportRoot`
`ddta.startupCheck` e `markdown.preview.openMarkdownLinks` (inEditor,
VS-DOCS-44). Quest'ultima chiave riguarda il workspace, non il profilo User.
Se i valori coincidono non riscrive il file. Se
occorre scrivere usa `publish_json()`; la formattazione può cambiare.
`-CheckOnly` non crea output, non modifica impostazioni e non lancia la
finestra; effettua comunque controlli di lettura e interroga la lista delle
estensioni. L'avvio usa il percorso dell'estensione compilata e i parametri
`--user-data-dir`, `--extensions-dir`, `--new-window` e
`--extensionDevelopmentPath`. Non concede workspace trust.

### Verifiche e limiti

| Requisiti | Verifica automatica |
|---|---|
| VS-SETUP-01/02/06/07 | `tests/test_editor_setup.py` (5 casi) |
| VS-SETUP-03/04/05/07, VS-PROJ-03/04 | `tests/test_editor_open.py` (8 casi) |
| VS-PROJ-03/04 | `tests/test_editor_new.py` (6 casi, lettori canonici effettivi e preflight sostituito) |

I test utilizzano filesystem temporanei e sostituti delle utility esterne;
la prova Windows reale è distinta. Il collaudo del 16 dicembre 2026 ha
verificato installazione, avvio, report dei quattro motori dell'esempio,
riapertura e aggiornamento a parità di sorgenti. L'interfaccia grafica di
Security non è inclusa in questa prova. Il controllo non impone un lock
completo delle dipendenze transitive, né verifica l'integrità di ogni
componente installato. Le versioni risolte Python sono in `python-freeze.txt`;
le dipendenze npm risultano dalla release compilata e dal suo lockfile se
presente. Non è previsto un gestore generale di ambienti o di rollback.

## Adapter documentale e contratto di attivazione

`ProjectConfig.documentation_scope` è None (disattivato), complete o
partial. Il server crea un `DocumentationWorkspace` inattivo fino alla
prima richiesta; senza attivazione non carica il package specialistico
né la guida. Il percorso normativo è
`tools/documentation-tool/docs/DDTA_DOCUMENTATION.md` del framework
configurato. Il servizio usa lo stesso criterio di importazione dei
moduli specialistici dal framework fidato, nel processo singolo del server.
L'installatore include il runtime documentale nel fingerprint e ne
verifica l'importazione; la guida normativa rimane separata dall'identità
del software installato.

`capture(snapshot)` legge i byte correnti della guida e delega la loro
acquisizione al servizio Markdown e al loader normativo. Memorizza
esclusivamente l'ultima acquisizione riuscita; riusa il contratto per
byte identici e l'indice per la medesima istanza di contratto e per
gli stessi contributi immutabili del Workspace (non soltanto il numero di
revisione). Gli snapshot precedenti già ottenuti restano consultabili,
ma non sono restituiti come attuali quando l'acquisizione fallisce.

`DocumentationSnapshot` conserva la revisione Workspace, l'indice
documentale, il perimetro dichiarato e i contributi RDF model originali.
L'indice riceve tutti i Markdown model già acquisiti; le categorie e i
documenti esclusi vengono riconosciuti unicamente dal Documentation Tool.
I contributi TTL autonomi non diventano record documentali.
Un errore Turtle non elimina il Markdown già acquisito. Se manca proprio
il Markdown condiviso non si dichiara falsamente assente il documento:
l'adattatore rifiuta l'acquisizione corrente. Le sorgenti RDF autonome
non disponibili sono elencate separatamente.

L'endpoint interno `ddta/documentationStatus` (parametri vuoti)
restituisce enabled, status (disabled/ready/unavailable) e revision.
In stato ready aggiunge scope, schemaVersion, documents, excluded,
unavailableRdfPaths e incompleteRdfPaths; in stato unavailable espone
error. Ready indica l'acquisizione dell'indice, non conformità,
completezza RDF o qualificazione metodologica. Il perimetro è dichiarato
dal chiamante relativamente ai glob model; non viene verificato mediante
una seconda scansione del disco. Il protocollo dei worker RDF e la loro
schedulazione restano invariati. I controlli sono collegati mediante il coordinatore diagnostico; le
azioni GUI restano da integrare.

### Coordinamento e proiezione delle diagnostiche documentali

`DocumentationDiagnostics` è un adapter del Workspace: invoca i due
validatori pubblici e i rispettivi classificatori del Documentation Tool.
I cataloghi e le politiche predefinite sono acquisiti da
`tools/documentation-tool/diagnostics` mediante il loader YAML comune.
Nessuna regola documentale è duplicata nel Language Server.

La cache conserva al massimo un esito per passaggio, associato
all'identità dello snapshot documentale e ai byte di catalogo e politica.
La guida e le politiche sono rilette alla successiva acquisizione/pubblicazione
o richiesta di stato; non si aggiunge un watcher autonomo. I passaggi sono
sincroni nel coordinatore a singolo scrittore; non si introducono nuovi worker
o protocolli. Un risultato non è riutilizzato dopo un errore del passaggio.

`diagnostic_projection` converte gli span originali in coordinate LSP
UTF-16 mediante il servizio di posizione esistente. La struttura proietta
le evidenze osservate; nelle relazioni, il riferimento è primario e la
dichiarazione di destinazione è correlata. Un'evidenza relativa a un
documento esistente ma priva di span è esplicitamente ancorata al documento.
Nessuna posizione è inventata per documenti assenti o sorgenti non
corrispondenti alla revisione. Il payload data conserva il finding
classificato e la provenienza; la normalizzazione della severità LSP è
condivisa con le diagnostiche RDF. Le pubblicazioni sono aggregate per URI
nello stesso meccanismo esistente di aggiornamento e ritiro dei risultati.

`ddta/documentationStatus` in stato ready include validation, con le
chiavi structure e relations. Ogni esito valutato espone status=evaluated,
complete, outcome (esito nativo), findings (conteggio) e unlocatedFindings
(finding classificati senza posizione primaria). Un esito indisponibile
espone status=unavailable ed error; l'altro passaggio rimane indipendente.
Il log segnala indisponibilità e finding non localizzati senza ripetere
lo stesso messaggio a ogni pubblicazione consecutiva. Gli errori sintattici
Turtle mantengono il comportamento preesistente per i motori RDF e non
impediscono la verifica del Markdown disponibile.

### Adapter di authoring documentale

`DocumentationAuthoring` usa il medesimo `DocumentationWorkspace`,
senza riacquisire i documenti del progetto o introdurre regole di generazione.
Proietta i contratti effettivi e interroga `suggest_identifiers`,
`generate_document` e `generate_project_document`. I candidati relazionali
sono una selezione conservativa delle dichiarazioni risolte nell'indice:
la categoria del parent deriva dal contratto della sorgente, il dominio
eventuale dal campo. Non rappresentano una verifica dei cicli gerarchici
o della validità globale; quest'ultima rimane al Relations Validator.

Il protocollo interno prevede tre richieste (JSON-RPC sul server esistente):

- `ddta/documentationAuthoringContext`, parametri vuoti: restituisce token,
  revision, schemaVersion, scope, categories (schede effettive) e
  projectDocument. Sono esposti i domini dei campi, le scelte di sezioni
  e la politica Turtle, non una seconda dichiarazione normativa.
- `ddta/documentationAuthoringChoices`, token, category e identifier
  facoltativo: restituisce identifierStatus, proposals (ID, variante,
  percorso ed eventuali riferimenti entranti) e referenceCandidates per
  ciascun campo di riferimento. Se lo scope è parziale le proposte native
  automatiche non attestano un nuovo ordinale. I riferimenti senza
  risoluzione e il documento speciale sono esclusi dai candidati.
- `ddta/documentationDraft`, token e kind: per ordinary sono richiesti
  category e metadata, con optionalSections, additionalSections e
  includeTurtle facoltativi; per project sono richiesti title e,
  facoltativamente, sections. Restituisce la bozza nativa (markdown,
  projectPath, category, identifier), scope, token e
  physicalAvailabilityChecked=false.

Il token opaco è emesso per l'identità dell'acquisizione corrente;
la revisione numerica Workspace da sola non è sufficiente poiché la guida
può cambiare senza un edit del progetto. Ogni richiesta ricattura lo stato
corrente; un token obsoleto richiede di ricominciare la selezione. Non
vengono mantenute prenotazioni né una cache delle bozze. Un'acquisizione
fallita invalida il token. Il controllo preventivo di collisioni osservate
usa indice, chiavi di progressione e occupazione nativa per le categorie
con dominio di generazione. Non sostituisce la verifica fisica e non
prova l'unicità fuori dallo scope dichiarato. Una bozza può ancora
contenere relazioni o Verification incomplete.

Le tre richieste restano di sola lettura. La richiesta separata di creazione
è descritta di seguito.

### Creazione documentale esplicita

`authoring_flow.ts` orchestra i passi attraverso una porta tipizzata
(Dependency Injection), indipendente dall'API VS Code. L'adattatore
`documentation_commands.ts` traduce le scelte in Quick Pick e input,
registra il provider virtuale di sola lettura e richiede conferma esplicita.
Nessuno dei due interpreta la guida o genera direttamente Markdown.

Il coordinatore LSP aggiorna il Workspace prima di ogni richiesta di
authoring, preservando i buffer e verificando che la configurazione su disco
sia quella attiva. `ddta/documentationCreate` riceve request, preview
(projectPath e markdown) e confirmPartial. DocumentCreation rigenera la
bozza tramite l'adattatore esistente, confronta l'anteprima esatta e
verifica il perimetro fisico. Il matcher applica glob ancorati per file
prospettici; un selettore finale ** non è sufficiente (semantica variabile
tra versioni Python). Rifiuta alias di maiuscole, percorsi reindirizzati,
collisioni e percorsi riservati. Il file temporaneo fratello è pubblicato
mediante hard link esclusivo: non esiste fallback con sovrascrittura.

La pubblicazione non è una prenotazione distribuita di ID, né una sandbox
contro modifiche ostili concorrenti al filesystem. Una creazione fallita
può lasciare directory vuote. Dopo il successo il coordinatore aggiorna
l'indice e le diagnostiche; un fallimento di aggiornamento è distinto dalla
mancata creazione. Nessuna modifica automatica del profilo.
I test Python verificano perimetro, collisioni, revisioni e pubblicazione;
i test Node del flusso simulano le porte senza dipendere da VS Code.

### Completamento documentale nell'unico LSP

Il dispatcher lascia invariato il ramo Turtle e, fuori da quelle regioni,
delega le richieste di completion su Markdown model a DocumentationCompletion.
L'adattatore riusa DocumentationWorkspace e l'indice corrente, scegliendo
la categoria solo se le osservazioni disponibili sono coerenti. La
funzione reference_candidates in documentation_candidates.py è condivisa
con l'authoring guidato; non replica le regole del Relations Validator.

Il fence è identificato dal Markdown Service. Un riconoscimento limitato
del token sulla riga corrente individua una possibile chiave, valore
scalare o voce di sequenza a blocchi. Una copia temporanea dei metadati
sostituisce quel token con un marcatore univoco e il loader YAML comune
verifica la posizione semantica del marcatore in una mappa. Se il contesto
non è verificabile non si propongono modifiche. Non è introdotto un parser
YAML alternativo né una politica di riparazione automatica del documento.
Le coordinate della proposta sono ricavate dal sorgente originale tramite
positions.py. La richiesta non acquisisce nuovi documenti da disco, non
genera ID e non modifica sorgenti; la revisione normativa viene verificata
dal servizio condiviso. I due validatori rimangono indipendenti.

### Protocollo delle viste documentali (DOC-05D, contractVersion=1)

DocumentationViews usa il capture di DocumentationWorkspace e mantiene
una vista di navigazione e il corrispondente albero nativo per l'identità di quello snapshot. Il
coordinatore riusa il refresh che preserva i buffer e verifica la
configurazione. Non ci sono algoritmi di visita o composizione nel server.

Tutte le richieste e le risposte hanno contractVersion=1. I campi
richiesti sono esatti: versioni mancanti, incompatibili e opzioni sconosciute
sono rifiutate. Non è mantenuto il precedente contratto non versionato.

- `ddta/documentationViewContext`, anchorPath (percorso logico esatto o null): restituisce token,
  revision, scope, coverageComplete (copertura identitaria documentale),
  unresolvedIdentityPaths, documents (percorsi e URI esatti), categories,
  perspectives, excludedPaths e modelSources. Ogni document espone parentPath,
  treeStatus, parentChecks e bufferVersion; cycles conserva i cicli rilevati.
  defaultContext è null se anchorPath è null, altrimenti contiene anchorPath,
  status (ready, unresolved, not-applicable), unresolvedPath e paths
  selezionati dal servizio nativo secondo la politica attiva del progetto. Un percorso sconosciuto è rifiutato.
  Un anchor non applicabile o irrisolto non comporta composizione implicita.
- `ddta/documentationSelection`, token e selection: il contratto di
  selection contiene paths (array), branches (array di radici dei rami), walks (array di oggetti seeds,
  direction, maxDepth), categories (array o null), includeProjectDocument
  (booleano) e perspective (nome dichiarato o null). Le visite sono
  indipendenti e la loro unione e i filtri sono nativi. Le radici dei rami
  sono espanse da select_tree_documents sul medesimo albero; si uniscono
  ai paths prima dei filtri e della prospettiva. Non diventano implicitamente
  semi delle visite esplicite.
  Il risultato contiene items con ruolo, inclusione, esclusione, natura,
  contributi delle visite, contextFor; walks e contextWalks riportano
  percorsi, distanze, confini e riferimenti seguiti o bloccati con
  l'intervallo UTF-16 dell'intero fence originale.
- `ddta/documentationComposition`, token, mode (documents o project),
  selection (come sopra, null in project), query (CONSTRUCT locale o
  null), allowPartial (booleano). Il risultato contiene selection (o
  null), sources (URI, ruolo, stato, errore), rdfComplete,
  availableTripleCount, requiresPartialConfirmation, query, turtle,
  tripleCount, origins, assertionOrigins. Ogni source espone bufferVersion (null
  se non aperta). Se una sorgente inclusa è incompleta e non è
  stato espresso opt-in, turtle e tripleCount sono null e origins e
  assertionOrigins sono vuoti:
  non si esegue neppure la query. Il consumatore può confermare e ripetere
  esattamente la richiesta con allowPartial=true e lo stesso token.

La modalità project include le sorgenti model, anche Markdown non
documentale e TTL autonomi; non include knowledge. Se una sorgente non
ha alcun contributo RDF condiviso e non è classificabile come I/O o
decode, il servizio rifiuta la composizione project invece di inventare
una causa. In documents un contributo mancante rimane unavailable.
Lo scope partial non implica, da solo, RDF incompleto. Nessun risultato
è una certificazione di conformità o chiusura del modello.

La proiezione origins riporta il conteggio delle asserzioni distinte
selezionate che hanno origine in ogni sorgente e gli intervalli delle
regioni originali che contribuiscono. Una tripla può avere più sorgenti:
la somma dei conteggi non è necessariamente il totale del grafo. Non si
associa una riga del Turtle serializzato a una tripla originale: prefissi,
ordine e label dei blank node sono presentazione. Il modello nativo
mantiene l'evidenza per tripla; assertionOrigins contiene terms (tre forme N3
dei termini originali, non dei label canonicalizzati) e origins con
projectPath, bufferVersion, region e occurrences. Ogni occurrence ha subject,
predicate e object come intervalli LSP UTF-16 verificati. Le costruzioni senza
posizioni puntuali hanno occurrences vuoto e conservano la regione.
I termini dei blank node sono significativi soltanto entro il token.
Il riepilogo per sorgente resta disponibile. Le coordinate non vanno applicate
a un'altra revisione.

Il client verifica versione, token e revision delle risposte; prima di una
nuova anteprima ricontrolla il token corrente. ContextViewRequests consente
la richiesta del default senza wizard e invalida le generazioni precedenti;
l'adattatore E.1 chiama invalidate quando cambia il contesto.
Il consumer non interpreta YAML, RDF o gerarchia e non crea una cache
alternativa dei buffer. Le verifiche DOC-05D sono headless; il cablaggio degli
eventi dell'editor è introdotto in DOC-05E.1, con qualificazione GUI separata.

### Adattatore UI delle viste (DOC-04E4.2)

`view_flow.ts` orchestra i passi tramite ViewPort, senza dipendenze
dall'API VS Code; `view_commands.ts` implementa la porta con Quick Pick,
input, conferme e trasporto LanguageClient. I nomi di categoria e
prospettiva provengono dal catalogo corrente. L'interfaccia semplifica
la richiesta nativa utilizzando gli stessi seed per tutte le direzioni
scelte, con profondità indipendenti. La selezione diretta non aggiunge
implicitamente Project Framing. Il protocollo nativo conserva la
possibilità di specificare seed distinti per visita.

Il provider `ddta-view` pubblica testo immutabile tramite URI unici.
La composizione presenta il testo Turtle restituito senza commenti
aggiunti e un secondo documento virtuale testuale con riepilogo
dell'evidenza. Il riepilogo non è il Report Builder e non ricostruisce
la semantica. Il documentSelector del client rimane limitato allo
scheme file: le anteprime non partecipano alla sincronizzazione,
composizione o diagnostica del progetto. Le entry in memoria sono
rimosse alla chiusura del documento; le anteprime aperte restano
utilizzabili come snapshot. Non c'è aggiornamento live o esportazione
automatica del file.

Per la composizione parziale la porta richiede conferma esplicita
prima di ripetere la stessa richiesta con allowPartial=true. Il server
ricontrolla il token. Il comando Open View Source espone solo URI
associati alla vista ricevuta e ricattura il catalogo dopo la scelta.
Un token cambiato può dipendere anche dall'apertura di un file.
In tal caso verifica la presenza del percorso corrente e richiede
conferma; controlla nuovamente il token dopo la conferma e apre
soltanto il file, senza riutilizzare intervalli di testo obsoleti.

I test Node esercitano il flusso con porte simulate e l'adattatore
con un mock dell'API VS Code; la compilazione verifica i tipi. Non sostituiscono il collaudo
manuale della GUI sulla distribuzione installata.


### DOC-05E.1 — Presentazione nativa dell'albero e del default

context_authoring.ts è un Adapter dell'estensione, registrato sullo stesso
LanguageClient e FileSystemWatcher. Riusa ContextViewRequests: la generazione
è invalidata sincronicamente per cambio del sorgente o modifica dei buffer.
Un ticket di presentazione impedisce che una richiesta già conclusa
aggiorni una vista successivamente invalidata. L'albero usa parentPath e
treeStatus già proiettati dal server; non risolve relazioni. Il provider
virtuale ddta-context espone una singola URI Context.ttl read-only, separata
dai documenti reali e dalle anteprime statiche ddta-view.
L'apertura dei nodi usa URI originali dopo una verifica di appartenenza
corrente; non applica coordinate precedenti. Il cambio documento segue
il nuovo anchor e ignora il focus del virtuale. L'editing in E.1 sostituisce
il contenuto valido con un commento di stato esplicito, non con un risultato
parziale; la riattivazione manuale o il cambio documento ricalcola il
default subito, mentre E.1c aggiunge il ricalcolo differito dopo editing.
Le spunte diventano interattive in E.2. I test mock non qualificano
disposizione dei gruppi o comportamento grafico reale.

### DOC-05E.1b — Configurazione della politica contestuale

ProjectConfig.load usa il caricatore YAML del progetto già esistente.
DocumentationContextPolicy è un record immutabile con i quattro campi
validati; se context è assente, il server delega al default nativo.
DocumentationViews passa i parametri a select_default_context senza
calcolare relazioni nel server o nel client. Il controllo esistente
_refresh_authoring rifiuta una configurazione modificata a sessione
aperta. La politica non modifica DocumentSelection, la composizione
RDF o le diagnostiche. Il contratto wire conserva forma, campi e
contractVersion=1: paths è sempre il risultato della politica attiva,
non una lista normativa fissa.

### DOC-05E.1c — Debounce e ciclo di vita (VS-DOCS-39)

ContextAuthoring usa un unico timer standard dell'estensione, senza
servizio di parsing, composizione o watcher aggiuntivo. scheduleRefresh
riusa invalidate e quindi annulla timer, generazione ContextViewRequests
e ticket di presentazione prima di programmare una nuova richiesta.
Il timer conserva l'identità dell'anchor; refresh, cambio sorgente,
riattivazione manuale e dispose lo cancellano. La callback usa il flusso
refresh esistente, o catalogue senza anchor. Il ritardo si legge dalla
configurazione VS Code ad ogni evento. Non è introdotto un polling.
La chiusura dell'anteprima non viene annullata da un refresh automatico
dopo che l'anteprima è stata mostrata. Le garanzie di token/revisione,
RDF completo e provenienza sono invariate. I test simulano il tempo,
incluso un risultato precedente in ritardo; il collaudo editor resta
separato.


### DOC-05E.2 — Stato della selezione (VS-DOCS-40/41)

ContextAuthoring mantiene l'intenzione manuale indipendentemente
dall'output RDF: insieme base di percorsi e azioni ordinate ancora
da risolvere. Le checkbox native, con manageCheckboxStateManually,
non propagano azioni agli altri nodi. Il provider usa parentPath già
proiettato dal server solo per il conteggio visivo del ramo; non
implementa una politica di selezione o un nuovo indice.

ContextViewRequests.refreshContext riusa la richiesta nativa di contesto;
risolve il default o applica l'intenzione manuale ai percorsi osservati.
L'espansione di un ramo delega a ddta/documentationSelection. Le azioni
sono risolte in ordine; generazione e token rendono innocue le risposte
obsolete. La composizione riceve percorsi esatti e allowPartial=false;
il risultato viene verificato rispetto all'insieme richiesto. Solo una
pubblicazione corrente conferma lo stato risolto e svuota le azioni.
Una selezione manuale non dipende dal successo della composizione RDF.

ContextView.selection conserva l'insieme risolto e la modalità, con lo
snapshot contestuale della stessa richiesta. Costituirà l'ingresso
comune alla vista testuale E.4, senza introdurre un secondo albero.
I filtri delle sezioni resteranno locali a quella vista. Nessuna modifica
a contratti LSP, servizi Python, parser, motori o Visualization Tool.


### DOC-05E.3 — Modalità Follow/Pinned e persistenza (VS-DOCS-42/43)

ContextAuthoring separa activeAnchor (editor) da anchor (contesto Follow).
La modalità Pinned usa la stessa ManualContextSelection E.2 e una cattura
nativa con anchorPath=null; ContextViewRequests richiede un'intenzione
esplicita in questo caso, rifiuta un default implicito e verifica token,
revisione, insieme dei percorsi e completezza RDF come in E.2.
Il cambio di editor aggiorna solo il marcatore current durante il pin:
non annulla il debounce o la ricomposizione in corso. L'uscita dal pin
invalida generazioni e ticket prima del ritorno a Follow.

Persistenza tramite ExtensionContext.workspaceState (Memento), con chiave
ddta.contextPin: seguita dal percorso assoluto del progetto. Contratto
locale StoredPin: oggetto con esattamente contractVersion=1 e paths,
array di percorsi canonici relativi distinti, ordinati. L'assenza del
record equivale a Follow; un array vuoto è un pin valido. Versioni o
forme incompatibili vengono ignorate con avviso. Nessun fallback o
migrazione a un altro contratto, nessuna persistenza dell'output RDF.
Il ripristino avviene alla prima attivazione esplicita della vista;
la riconciliazione con il catalogo è quella già implementata in E.2.

Le scritture Memento vengono serializzate e solo le selezioni risolte
da una cattura corrente vengono persistite; aggiornamenti identici
non riscrivono lo stato. Unpin accoda la cancellazione dopo eventuali
scritture precedenti. Gli errori di persistenza vengono notificati senza
alterare la selezione operativa. Nessuna modifica al protocollo LSP,
ai servizi Python o al Visualization Tool. La vista E.4 riceve
la medesima ContextView.selection, indipendentemente da Follow/Pinned.


### DOC-05E.4 — Composizione testuale (VS-DOCS-44/45)

Nuova operazione additiva ddta/documentationTextComposition sul medesimo
contratto versionato: richiesta con campi esatti contractVersion=1, token
e paths (array di percorsi logici esatti). Risposta con ViewHeader e
documents in preorder: campi documentali già usati nella proiezione
documentale, heading (primo H1 root o null), bufferVersion e sections
(array di title o null, text, closingFence o null, range UTF-16 del corpo
originale). La cattura e la selezione native sono riutilizzate. La
risposta non contiene RDF e non invoca il compositore Turtle.

ContextTextView è adapter di presentazione su una URI virtuale
ddta-context-text:/Documentation.md, con la preview Markdown nativa
bloccata tramite markdown.showLockedPreviewToSide. Il lock impedisce
al renderer nativo di seguire il sorgente corrente; non blocca il buffer
virtuale né la selezione DDTA. È indipendente dal pin Follow/Pinned.
In caso di errore nell'apertura resta disponibile il Markdown virtuale,
senza aprire una preview dinamica.
Il controller ContextAuthoring passa il ContextView corrente; il
client verifica token, revisione, insieme dei percorsi e URI. Il
fallimento di composizione RDF non pubblica Turtle e non impedisce
una proiezione testuale della selezione ancora corrente. Le generazioni
della vista testuale rifiutano risposte tardive. Il filtro è locale al
risultato strutturato, non richiede selezione, parsing o chiamate server.
Aprire l'anteprima non modifica l'anchor. Le etichette generate sono
distinte dai corpi Markdown originali. I link relativi interni e le
risorse dei singoli file non vengono riscritti nella prima versione.

Test permanenti: test_context_authoring.cjs, test_view_flow.cjs e
test_context_protocol.py (stdio reale; buffer non salvato, token obsoleto,
RDF non valido). Il test editor reale resta distinto.


#### Layout della documentazione composta (VS-DOCS-46)

renderText supporta compact (titolo H3 collegato al sorgente, etichetta
sezione in grassetto, separatore tra documenti e riepilogo breve) e standard
(H1/H2 con link sorgente separato). Entrambe le modalità usano lo stesso
TextComposition, mantengono i testi e il lock di Documentation.md.
ContextTextView mantiene il layout come stato di presentazione: il
comando Toggle Composed Documentation Layout cambia lo stato solo per
la sessione e richiama renderCapture. Il listener di configurazione
ddta.composedDocumentationLayout aggiorna la preferenza a vista aperta.
Non vengono eseguite richieste JSON-RPC, né CSS globali o parsing dei
corpi Markdown. La preferenza non modifica la persistenza del pin.

I link generati da DDTA usano sourceLink in context_text.ts: costruisce
un percorso root-relative dalla projectPath osservata e codificata
per segmento (un solo workspace richiesto dall'attivazione DDTA).
Rifiuta segmenti non validi, traversal e URI di origine non file. Non
modifica l'URI del contratto né i link nel testo sorgente. Non invoca
URI esterne vscode://file o command:; la navigazione dall'albero resta
sempre disponibile. L'apertura dal buffer virtuale nel tab del medesimo
workspace è un criterio GUI G6T, non simulato dai test del formatter.
