# DDTA — Architettura interna dell'infrastruttura di progetto

## 1. Responsabilità e flusso

Il package `ddta_workspace` non dipende da LSP o dai motori. `ProjectConfig`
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
rimuove le triple obsolete e conserva il messaggio. `snapshot.complete` indica
soltanto l'assenza di errori di estrazione, non validità semantica o completezza
rispetto a fonti non selezionate. Un grafo di ruolo con errori è rifiutato.

## 2. Limiti e costi

`refresh()` legge le fonti selezionate per riconoscere cambiamenti; non riparsa
quelle invariate. `update_buffer()` non scandisce il filesystem. La costruzione
di uno snapshot visita i documenti; la materializzazione di un grafo visita
le triple del ruolo. Non sono ancora implementati cache dei grafi materializzati,
watcher, invalidazione transitiva dei risultati, posizioni esatte nel testo,
risoluzione gerarchica MR/DECISION/FR o scheduler parallelo. `related_documents()`
restituisce solo dipendenze dirette via identità RDF, non una vista sufficiente
per ogni motore. L'indice è a singolo scrittore; i futuri worker ricevono snapshot.

## 3. Tracciabilità

| Requisiti | Implementazione | Test |
|---|---|---|
| VS-INDEX-01/02 | locations, referenced_by, graph | test_cross_file, test_duplicate_triple |
| VS-INDEX-03/04, VS-DOC-01 | update_buffer, _update, snapshot | test_incremental |
| VS-INDEX-05 | refresh | test_rename_delete |
| VS-INDEX-06 (numero parsing) | parse_count | test_scale |
| VS-DOC-03 | TurtleExtractor, Snapshot.graph | test_invalid |
| VS-DOC-04 | ProjectConfig.sources | test_overlap |
| VS-CTX-01 | related_documents | test_related |
| VS-RC-01 (compatibilità ingressi) | Snapshot.graph, API pubblica esistente | test_equivalent_and_corrected |

Gli altri requisiti della specifica riguardano il componente completo e non
sono attestati da questi test.

## 4. Esecuzione dei motori e report

`ContextResolver.resolve()` visita i documenti connessi attraverso i riferimenti
in avanti e inversi; distingue copertura globale e connettività. Contracts
richiede il modello globale: una vista parziale viene rifiutata.
`EngineManager.analyze()` acquisisce uno snapshot, esegue le richieste in
sequenza tramite `subprocess.run` e conserva gli stati individuali. Il modulo
`engine_worker.py` riceve uno snapshot serializzato in JSON da `worker_protocol.py`,
ricostruisce le identità RDF senza riparsare Turtle e restituisce il risultato JSON.
Il processo figlio non usa `multiprocessing.Pipe`; stdout è riservato al risultato
strutturato e il timeout termina il processo figlio.
`contracts_adapter.analyze()` individua funzioni tipizzate esplicitamente
(anche mediante sottoclassi dichiarate), materializza i grafi e invoca `compare()`.
Il report Markdown è derivato dal risultato JSON; i sorgenti non sono modificati.
La pubblicazione LSP, l’invalidazione selettiva dei risultati e la schedulazione
non bloccante rispetto all’editor non sono ancora implementate.

| Requisiti | Implementazione | Test |
|---|---|---|
| VS-CTX-01/02 | ContextResolver | test_context |
| VS-RC-01/03 | contracts_adapter, EngineManager | test_contracts_and_buffer |
| VS-MOD-01/02/03 | EngineManager.run | test_isolation |
| VS-RPT-01 | load_profile | test_profile |
| VS-RPT-02/04, VS-PROJ-02 | write_report | test_report |
| VS-DOC-03 | EngineManager.run | test_invalid |

## 5. Assistenza ontologica

`editing.cursor_context()` riconosce la posizione del cursore in una
sotto-grammatica di dichiarazioni Turtle piatte, separatamente dal parsing RDF.
`EditingService._refresh()` combina il vocabolario selezionato con i contributi
validi dell'indice; la vista è riutilizzata finché la revisione non cambia.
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
Le fonti non valide non contribuiscono triple; non si riutilizzano asserzioni
obsolete. Le posizioni interne sono offset Python; il server le converte in range LSP UTF-16.

| Requisiti | Implementazione | Test |
|---|---|---|
| VS-EDIT-01 | complete, _matches, _ancestors | test_classes, test_properties, test_extension |
| VS-EDIT-02 (riferimenti tra file, priorità locale) | complete, _types | test_objects_and_buffer, test_extension, test_local_priority |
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
manuali conservano il proprio snapshot e generano il report anche se
successivamente cambia il documento. La localizzazione delle diagnostiche
utilizza la provenienza delle entità, con ancoraggio esplicito al documento.
Il test `test_session` esercita il processo LSP reale tramite stdin/stdout;
non sostituisce le prove con il client VS Code.

Limiti: analisi globale dopo modifica, un solo progetto locale, un solo motore
specialistico integrato, nessuna cancellazione anticipata del worker già
avviato, nessuna posizione puntuale delle triple, nessun reload dinamico
della configurazione. Il cambio di attivazione vale per la sessione.

### Verifica del client e tracciamento

`checkSession` interroga `ddta/health`, i provider di completamento e Hover
tramite i comandi VS Code, poi `ddta/analyze` e la collezione di diagnostiche.
Il controllo dell'IRI nel dettaglio dei completamenti distingue i candidati
DDTA dai suggerimenti testuali. I risultati sono riferiti alla fixture
originale, non a un progetto arbitrario. Il server registra URI, percorso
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
