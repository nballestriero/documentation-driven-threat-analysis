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

`document_regions.turtle_regions()` acquisisce il buffer una sola volta tramite
`ddta_markdown.parse_text` (MD-08D). Il servizio comune seleziona i fence per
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
Il worker riceve le triple e l’indicazione di errore, non le mappe di editing.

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
esterno utilizzabile, il parsing interno produce `DDTA-PARSE`. `source_index.parse_issue` isola la dipendenza dalla struttura di `BadSyntax` di RDFLib: verifica la corrispondenza del buffer, la coerenza di riga e offset e il motivo disponibile. `ParseIssue` conserva motivo e intervallo nel sorgente, acquisiti da `workspace` con la regione Turtle; `Server.publish` converte gli offset in coordinate LSP UTF-16. Il range è di un carattere quando verificabile (punto a EOF); coordinate non verificabili degradano all’ancoraggio documentale, senza ricostruzioni ipotetiche. Un errore sintattico esterno corrente sopprime la duplicazione del fallback, non lo stato di parsing incompleto. Le diagnostiche semantiche del modello incompleto sono sospese fino alla correzione. Le regressioni `test_parse_issue`, `test_parse_location` e `test_external_syntax` verificano anche CRLF, Unicode, Markdown, versioni obsolete e ripristino senza salvataggio.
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

`source_index.py` isola l'adattatore delle produzioni interne di RDFLib. `parse_region()` produce insieme il grafo e le occorrenze esplicite; verifica che ogni tripla localizzata appartenga al grafo e traduce gli offset attraverso `TurtleRegion.original()`. `ExtractedDocument.occurrences` è la mappa temporanea immutabile del documento. Non esiste un secondo indice mutabile con versionamento indipendente: il `ProjectIndex` sostituisce la mappa insieme al contributo RDF anche per variazioni di soli spazi o ritorni a capo. Le altre mappe non vengono ricostruite. Una versione identica nel contenuto può riutilizzare gli stessi intervalli; un errore sintattico annulla la mappa del documento. Le posizioni non attraversano il protocollo del worker.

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
`editor_open.py`. Questi non sono motori di analisi: non implementano il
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
e `ddta.startupCheck`. Se i valori coincidono non riscrive il file. Se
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
| VS-SETUP-03/04/05/07 | `tests/test_editor_open.py` (6 casi) |

I test utilizzano filesystem temporanei e sostituti delle utility esterne;
la prova Windows reale è distinta. Il collaudo del 16 dicembre 2026 ha
verificato installazione, avvio, report dei quattro motori dell'esempio,
riapertura e aggiornamento a parità di sorgenti. L'interfaccia grafica di
Security non è inclusa in questa prova. Il controllo non impone un lock
completo delle dipendenze transitive, né verifica l'integrità di ogni
componente installato. Le versioni risolte Python sono in `python-freeze.txt`;
le dipendenze npm risultano dalla release compilata e dal suo lockfile se
presente. Non è previsto un gestore generale di ambienti o di rollback.
