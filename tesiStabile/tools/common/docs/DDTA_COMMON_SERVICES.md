# DDTA — Catalogo dei servizi software comuni

Il catalogo orienta la realizzazione di nuovi adattatori e l'uso delle API esistenti. Non prescrive il trasferimento di ogni servizio nella libreria `common`: ogni responsabilità mantiene il proprio componente proprietario. La struttura di integrazione è definita nella [guida architetturale](../../DDTA_VALIDATION_ARCHITECTURE.md). L'utilizzo da un LLM richiede anche specifica e test del motore da realizzare.

| Servizio / API | Proprietario | Input → output | Responsabilità |
|---|---|---|---|
| `DDTAEngine.run(context, options)` | `common/ddta_engine/base.py` | Contesto decodificato, opzioni → `EngineResult` | Template Method; invoca `analyze`, aggiunge versione, valida. |
| `DDTAEngine.analyze(context, options)` | Implementazione dell'adattatore | Contesto, opzioni → `EngineOutput` | Hook astratto; richiama API specialistica. |
| `EngineOutput`, `EngineResult`, `FindingRecord` | `common/ddta_engine/result.py` | Record tipizzati → rappresentazione JSON | Output, envelope ed evidenze diagnostiche. |
| `validate(kind, data)` | `common/ddta_engine/protocol.py` | Tipo di contratto e oggetto → successo o `ValueError` | Controlla schema locale e compatibilità JSON. |
| `validate_result(data)` | `common/ddta_engine/protocol.py` | EngineResult → successo o `ValueError` | Verifica output e richiama il validatore di evidenze esistente. |
| [`load_yaml(source, *, key_policy, eager)`](DDTA_YAML_USAGE.md) | `common/ddta_yaml` | Testo, byte o stream → valore Python | Caricamento sicuro, chiavi univoche, politica esplicita, senza validazione di dominio. |
| [`acquire_source(path, text, markdown=...)`](DDTA_RDF_USAGE.md) | `common/ddta_rdf` | Testo o snapshot Markdown → RdfSource | Parsing RDF per regione, provenienza, errori, snapshot immutabile. |
| `select_triples(triples, query)` | `common/ddta_rdf/query.py` | Triple e CONSTRUCT locale → sottoinsieme immutabile | Query RDF senza accessi a dataset esterni o nuove asserzioni. |
| `serialize_turtle(triples)` | `common/ddta_rdf/export.py` | Triple → testo Turtle autonomo | Serializzazione verificata per isomorfismo; nessuna scrittura o visualizzazione. |
| `inspect_fence(document, block)` | `common/ddta_rdf/regions.py` | Fence acquisita → FenceShape | Fatti di forma condivisi; nessun giudizio documentale. |
| `decode_json(payload)` | `common/ddta_engine/protocol.py` | JSON testo/byte → valore | Rifiuta chiavi duplicate e costanti non finite. |
| `encode_request(module, context, options)` / `decode_request(payload)` | `vscode-tool/server/ddta_workspace/worker_protocol.py` | AnalysisContext ↔ JSON v3 | Conserva identità RDF, datatype, lingua, sorgenti, registro e revisioni. Non riparsa Turtle. |
| `load_registry(path)` | `ddta_workspace.analysis` | Manifest → mappa `EngineSpec` | Carica registrazione fidata e risolve i percorsi di importazione. |
| `ProjectIndex.snapshot()` | `ddta_workspace.workspace` | Indice → Snapshot | Cattura revisione documentale e contributi. |
| `Snapshot.graph(role)` | `ddta_workspace.workspace` | `model` o `knowledge` → grafo RDF indipendente | Aggrega contributi del ruolo. |
| `KnowledgeService.refresh(snapshot, reload_ontology=..., reload_shapes=...)` | `ddta_workspace.knowledge` | Snapshot → contesto valido o ultimo valido con errore | Carica OWL esplicito, riusa Registry, sostituisce atomicamente dopo acquisizione verificata. |
| `KnowledgeContext.ontology_graph()`, `reference_graph()`, `comparison_graph()` | `ddta_workspace.knowledge` | Contesto → grafo indipendente | OWL attivo, riferimenti selezionati, composizione per Contracts. |
| `KnowledgeContext.vocabulary`, `active_modules`, `revision` | `ddta_workspace.knowledge` | Contesto → registro immutabile e metadati | Facade; query del registro disponibile/attivo; identità di revisione. |
| `KnowledgeContext.artifact(name)`, `NormativeArtifact.graph()`, `metadata()` | `ddta_workspace.knowledge` / `ddta_workspace.normative_artifact` | Nome → artefatto catturato; copie grafo e metadati | Provenienza, revisione, stato; un artefatto invalido non fornisce un grafo. |
| `ContextResolver.resolve(scope, path)` | `ddta_workspace.context` | Ambito e documento → `AnalysisContext` | Seleziona documenti e copertura. |
| `load_vocabulary(sources)` e `Registry.select_modules(...)` | `vocabulary-tool/ddta_vocabulary` | Fonti OWL e selezione → registro/vista | Termini dichiarati e provenienza. |
| `lookup(...)`, `search(...)` | Vocabulary Tool | IRI/criteri → termini | Interrogazione del registro attivo o disponibile. |
| `rdf_term(term)` | `diagnostic-tool/ddta_diagnostics/rdf.py` | RDFLib Identifier → RdfTerm | Codec condiviso da Vocabulary, Contracts e trasporto; preserva identità e metadati senza posizioni. |
| `validate_evidence(item)` | `diagnostic-tool/ddta_diagnostics/evidence.py` | Evidenza → record verificato | Contratto semantico, senza coordinate o riclassificazione. |
| Politiche diagnostiche | Diagnostic Tool | Catalogo, politica e finding → classificazione | Separare riconoscimento e severità; usare le API della relativa guida. |
| `locate(index, evidence, revision=...)`, `LocatedEvidence.range(index)` | `ddta_workspace.source_locator` | Evidenza e indice della revisione → occorrenze e coordinate | Servizio comune, indipendente dal client VS Code. Una tripla può avere più posizioni; nessuna posizione inventata. La proiezione a coordinate rifiuta una revisione obsoleta. |
| `enumerate_paths(graph, process)` | `common/ddta_process_paths/paths.py` | Grafo RDF, IRI Process → `PathAnalysis` | Percorsi candidati, condizioni, completamenti e limiti strutturali; regioni cicliche. |
| `enumerate_composition(graph, process)` | `common/ddta_process_paths/composition.py` | Grafo RDF, IRI Process → `CompositionAnalysis` | Analisi locali e riferimenti alle invocazioni, senza ordine di completamento implicito. |
| `resolve_function_uses(graph, path)` | `common/ddta_process_paths/functions.py` | Grafo RDF, percorso → record `FunctionUse` | Funzioni associate ai Process invocati, senza attribuzione di effetti agli Step. |

Per le firme complete e i limiti vedere i moduli pubblici, [guida Vocabulary](../../vocabulary-tool/docs/DDTA_VOCABULARY_USAGE.md), [guida VS Code](../../vscode-tool/docs/DDTA_VSCODE_INTERNALS.md) e [guida Diagnostic Tool](../../diagnostic-tool/docs/DIAGNOSTIC_CLASSIFICATION.md). Il contesto contiene OWL, riferimenti e, se configurate, shape SHACL e definizioni risolte dei pattern. Non sono disponibili la risoluzione delle importazioni documentali, la provenienza puntuale degli assiomi generati da YAML o delle inferenze, né nuove API RDF trasversali non elencate qui. Il contratto unico di ingresso è v3; la lista degli artefatti normativi è obbligatoria e può essere vuota. L'output rimane v1. Non sono supportate versioni precedenti (INT-API-05). Per aggiungere nuovi servizi verificare la presenza di consumatori concreti e l'equivalenza dei comportamenti esistenti.

Patterns espone evidenze semantiche dichiarate per ogni match, utilizzabili con `locate` come quelle delle diagnostiche; non inventa un finding per ottenere una posizione. Il risultato nativo conserva separatamente le triple inferite. La navigazione dei match nel client resta un collaudo/funzionalità di presentazione successiva.

Il [Process Path Analyzer](DDTA_PROCESS_PATHS.md) è un servizio generale indipendente dai motori specialistici. Il [consolidamento](DDTA_PROCESS_PATHS_CONSOLIDATION.md) esplicita il profilo supportato, le prove e i limiti. L'enumerazione non è una simulazione runtime né dimostra il completamento delle invocazioni.

Le prove di integrazione e gli esempi del checkpoint FUNCTIONAL_PATHS_R1 sono conservati nel [candidato SECURITY](../../../../research/ontology/ddta-security-candidate/README.md), con ricostruzione verificata della baseline e del servizio comune. SECURITY non è ancora installato nel framework stabile.
