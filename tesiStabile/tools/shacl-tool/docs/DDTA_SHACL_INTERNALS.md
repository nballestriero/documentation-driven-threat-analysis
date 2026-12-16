# DDTA SHACL — Funzionamento interno

## 1. Componenti e dipendenze

| Modulo | Responsabilità |
|---|---|
| `extractor.py` | `Source`, `Block`, `extract`: acquisizione con ddta_markdown, selezione normativa, conversione degli intervalli in righe, SHA256 (MD-08B). |
| `standard_validator.py` | `Issue`, `Rule`, `Inspection`, `inspect`: grafo RDF candidato, controlli strutturali DDTA, catalogo, verifica riferimenti, parsing SPARQL e Meta-SHACL. |
| `result_messages.py` | `result_messages`: conservazione nativa o recupero univoco dei tag IT/EN secondo SH-MSG-03, senza modifiche al report. |
| `rule_tester.py` | `load_cases`, `project_results`, `run_cases`: contratto dei test, confronto con il report pySHACL. |
| `structural_generator.py` | Caricamento YAML, compilazione SELECT/CONSTRUCT, catalogo, inventario e verifica comune. |
| `generate_cli.py` | CLI autonoma del generatore strutturale, scrittura esplicita dei risultati. |
| `cli.py` | Selezione esplicita, serializzazione report e codici di uscita. |

Nessuna dipendenza da Contracts, VS Code o Visualization Tool. RDFLib fornisce il parsing RDF; ddta_markdown acquisisce la struttura Markdown una sola volta per sorgente, mantenendo contenuto normalizzato e intervalli originali. Il campo closed indica la chiusura effettiva anche nei contenitori annidati; top_level continua a escludere questi blocchi dalla validazione normativa. La selezione per parole della stringa informativa, la proprietà del modulo e il digest restano responsabilità SHACL; pySHACL è caricato soltanto per le verifiche effettive. L'accesso al parse tree RDFLib/pyparsing è isolato in `_walk` e `_query`: è una dipendenza di struttura da verificare a ogni cambio di versione. Il controllo Meta-SHACL usa l'API pubblica pySHACL su una copia indipendente del grafo candidato, preservando triple e prefissi. La libreria può aggiungere triple di sistema al proprio grafo di lavoro; tali triple non entrano nel catalogo né nella serializzazione normativa. Il confronto di integrità tra grafo generato e grafo verificato rimane obbligatorio. Non si implementa un interprete SHACL. Il grafo `Inspection.graph` è un candidato mutabile RDFLib; non è uno snapshot condiviso immutabile. Il chiamante non deve alterarlo dopo la verifica.

## 2. Flusso

```mermaid
flowchart TD
  A[Selezione esplicita delle sorgenti] --> B[Extractor]
  B --> C[Block con contenuto e provenienza]
  C --> D[Standard Validator]
  D --> E[Catalogo e non conformità]
  D --> F{Static verification OK}
  F -->|No| G[Report incompleto o non conforme]
  F -->|Sì| H[Rule Tester]
  I[Casi dichiarativi] --> H
  H --> J[pySHACL report RDF]
  J --> K[Proiezioni e confronto multinsieme]
  K --> L[Esito e copertura]
```

Schema architetturale generato da ChatGPT, non rappresentazione ontologica.

I blocchi sono ordinati per modulo, percorso e ordine sorgente. Gli intervalli sono 1-based inclusivi; il contenuto è normalizzato dal parser (non hash del file intero). Le shape vengono controllate prima dell'unione, così la fusione RDF non nasconde le collisioni tra blocchi. I blank node delle parse separate rimangono distinti. I riferimenti di provenance sono associati alla shape e al blocco, non alla posizione del token; nessun tentativo di source mapping del progetto. Le issue di composizione hanno sorgente `(composition)` e righe 0 (non localizzate). Il catalogo di audit può contenere definizioni non conformi.

Il Rule Tester esegue il grafo completo delle shape per ciascun caso, con grafo dati composto con vocabolario esplicito. Controlla che ogni risultato primario abbia una shape nota e campi fondamentali; delega la verifica linguistica a `result_messages`, conserva la modalità di acquisizione e proietta soltanto i risultati della regola verificata per il confronto esatto. Il report RDF originale è serializzato in Turtle senza alterarlo semanticamente; l'ordine e gli identificativi anonimi non sono byte-stabili. La proiezione N3 dei termini nominati e dei letterali è confrontata come multinsieme, senza assumere ordinamento dei risultati. Le informazioni non rappresentabili nella proiezione (per esempio dettagli annidati) rimangono nel report nativo. Il recupero linguistico usa il catalogo della shape identificata e i termini nativi disponibili; non modifica pySHACL, non interpreta il testo per individuare triple e non riesegue le query. I template con altre variabili non sono recuperabili in modo sicuro senza ulteriori dati. Il caso reale di perdita dei tag è riprodotto nella fixture `tests/fixtures/pyshacl_031_sparql_report.ttl`, estratta dal report Windows; la fixture non sostituisce le prove con il motore. Il futuro adattatore Semantic Evidence non deve dipendere dal testo del messaggio o dall'ordinamento dei risultati.

## 3. Matrice di tracciabilità

| Requisiti | Implementazione | Test |
|---|---|---|
| SH-EXT-01/03 | extractor.extract | test_extract, test_nested_example, test_ownership, test_selection |
| SH-FORMAT-01/02, SH-TTL-01 | inspect | test_legacy_and_invalid |
| SH-ID-01/03, SH-MSG-01, SH-SEV-01 | inspect, _messages | test_bad_profile, test_duplicate_identity, test_demo_static |
| SH-SPARQL-01 | _query, _walk | test_query_syntax_and_projection, test_external_query_rejected |
| SH-REF-01 | inspect | test_unknown_reference, test_demo_static |
| SH-META-01 | inspect | test_real_meta_rejection, test_real_engine |
| SH-MSG-03 | result_messages, run_cases | test_recorded_sparql_message_recovery, test_message_recovery_rejects_bad_outputs, test_message_recovery_dynamic_report_fields, test_native_bilingual_messages, test_real_dynamic_messages |
| SH-OUT-01/02, SH-TEST-01/05 | load_cases, project_results, run_cases | test_native_projection, test_declarative_suite, test_real_engine |
| Scrittura esplicita e stato incompleto | cli.main | test_cli_partial_and_readonly |
| SH-LOC-01/06 e integrazione | contratto futuro | non implementato in questo package |

La matrice collega gruppi di requisiti ai test principali; non implica copertura di ogni ramo o di ogni vincolo W3C. I casi nuovi devono ampliare la suite quando emerge una lacuna. Verificare la conformità e le prestazioni su regole reali prima di attivare l'integrazione.

## 4. Limiti e manutenzione

Profilo limitato: riferimenti SPARQL/path complessi non completamente verificati staticamente; nessuna analisi di terminazione, prova di completezza semantica o sandbox; nessun confronto isomorfo di risultati con path anonimi; applicabilità del caso positivo richiede revisione; nessuna risoluzione comune delle dipendenze, snapshot, finding DDTA, source mapping, integrazione VS Code. Le regole legacy sono diagnosticate, non migrate. L'estrattore non modifica mai i documenti. Le meta-regole DDTA sono implementate come controlli Python generici sul grafo; una futura rappresentazione dichiarativa delle meta-regole può sostituirle, evitando due autorità normative. Il documento DDTA_SHACL.md è la specifica del profilo. Le convenzioni di sviluppo comuni si applicano al componente; verificare stile e copertura prima del consolidamento.


## Generatore strutturale

`OntologySource` associa un grafo RDF asserito a modulo e documento. `load_rules` carica YAML con SafeLoader, rifiuta chiavi duplicate e verifica la struttura delle query. `generate` compone i grafi senza inferenze, conserva la proprietà delle triple, esegue le SELECT, deduplica i binding, calcola l'IRI riservato della shape e invoca la CONSTRUCT con binding iniziali. Non seleziona algoritmi per ID di trasformazione. Una tripla di origine deve esistere ed essere associata univocamente a modulo/documento. La composizione include una verifica di collisione degli identificativi. L'output contiene una sola shape diagnostica diretta per binding. L'identità dei nodi ausiliari è dichiarata nella CONSTRUCT; il profilo non ammette blank node nel grafo generato. `stable` ordina gli statement RDF espansi, senza dipendere dai prefissi di serializzazione. `_canonical_sources` usa `to_canonical_graph` di RDFLib sui singoli grafi che contengono blank node e qualifica le etichette canoniche con un digest del modulo e del contenuto canonico. L'operazione non muta i grafi ricevuti e impedisce collisioni fra blank node locali a sorgenti diverse. Due sorgenti anonime con lo stesso modulo e identico contenuto canonico sono rifiutate per ambiguità di provenienza. La canonizzazione precede la composizione e la SELECT; il catalogo e l'inventario usano le stesse identità. Le etichette canoniche non sono coordinate testuali. Gli IRI derivati da assiomi anonimi possono cambiare se cambia il contenuto del grafo sorgente. La stabilità richiesta riguarda grafi isomorfi e profilo invariato.

La SELECT può restituire i binding ausiliari riservati `context_s`, `context_p`, `context_o`. Il generatore verifica che rappresentino una tripla effettivamente asserita e univocamente attribuibile, registra `contextAxiom` nel catalogo e classifica tale tripla come `structural-component` quando non è già trasformata. Questa capacità è indipendente dalla semantica del costrutto. `_inventory` classifica inoltre le catene e la simmetria come `inference-context`, senza eseguire inferenza. Il catalogo conserva gli assiomi sorgente reali, non posizioni simulate.

TR-09-2 e TR-10-2 contengono nel solo YAML la logica di riconoscimento delle liste binarie e di emissione delle celle e delle shape ausiliarie. CONSTRUCT usa gli IRI `?shape` con suffissi deterministici per i nodi interni, mentre l'identità della shape principale è assegnata dall'interprete. Il generatore non contiene dispatch su `owl:unionOf` o sull'arità. La prova TEST-UNION-3 aggiunge una trasformazione di arità tre tramite il medesimo contratto. Il profilo di default non acquisisce quella fixture.

`Generation` espone grafo, catalogo, copertura e `Inspection` comune. `generate_cli` legge input TTL espliciti e rifiuta la sovrascrittura di directory esistenti. La CLI e l'API non dipendono da editor, Contracts, motore di progetto o strumenti di visualizzazione. La verifica statica non sostituisce un reasoner OWL: l'ingresso è un vocabolario asserito già validato dal suo autore/compilatore. La restrizione delle operazioni SPARQL è un profilo per sorgenti normative fidate, non una sandbox generale. L'inventario considera famiglie strutturali OWL/RDFS definite nel codice e non è una classificazione esaustiva di OWL. La copertura di ogni assioma è relativa alle trasformazioni dichiarate e non dimostra da sola la correttezza semantica di una nuova query.

| Requisiti | Implementazione | Test |
|---|---|---|
| GEN-01/03 | load_rules, _canonical_sources, generate, stable | test_determinism, test_extension, test_other_ontology, test_reject_nondeterminism, test_anonymous_determinism, test_ternary_extension |
| GEN-04/05 | generate, inspect | test_profile, test_inheritance, test_multiple_domains, test_binary_shapes_and_coverage, test_anonymous_source_scopes |
| GEN-06/07/09 | inventario | test_coverage, test_complex_range_not_approximated, test_unsupported_and_malformed_lists, test_inference_context |
| GEN-08 | blocchi compatibili con inspect | test_combine_explicit |
| GEN-10/11 | generate_cli, generate | test_cli, prove API |
| GEN-12 | pySHACL e project_results | test_live, test_extension_live, test_binary_live, test_ternary_extension_live |

I test verificano le shape generate su vocabolari artificiali e i campi del report nativo; la verifica di equivalenza con regole esplicite delle singole ontologie appartiene alle rispettive suite. La localizzazione delle schede OWL, l'unificazione dei finding duplicati, la gestione delle importazioni e la validazione di progetto appartengono ai servizi di integrazione. Le versioni delle dipendenze e gli esiti delle prove si registrano separatamente dalla specifica.


## Integrazione nel contesto comune

`knowledge.acquire` usa Registry, extractor, structural_generator e standard_validator; verifica la composizione e acquisisce catalogo e provenienza. In modo qualified usa `rule_tester.run_cases` e registra digest e copertura. `KnowledgeService` cattura l’artefatto `shacl`; `worker_protocol` trasporta grafo e catalogo senza riparsare la fonte. `runtime.execute_native` è riutilizzato dalle prove e dall’adattatore, con OWL attivo unito al modello, shape separate, inference none, niente import, JS o advanced. L’adattatore passa separatamente `reference_graph()` al parametro `references` del runtime. La conoscenza attiva di riferimento partecipa alla valutazione dei vincoli; la selezione dei target iniziali mantiene il perimetro del modello e del vocabolario, evitando nuovi target automatici estranei provenienti dai riferimenti. La selezione conserva i target espliciti e non restringe i valori dei controlli annidati. Gli input rimangono indipendenti e il report nativo non viene sostituito da una proiezione. `adapter.ShaclAdapter` eredita DDTAEngine, applica il profilo e mantiene il report RDF. `projection.evidence_for` usa solo triple osservate, o risorse realmente presenti come ancoraggio per assenze. Non cerca coordinate. `result_messages` recupera messaggi bilingui soltanto quando verificabili; una proiezione errata resta esplicita. Diagnostic Tool applica il catalogo/policy; il localizzatore comune risolve le occorrenze. I moduli sono indipendenti dall’editor.

Tracciabilità: tabella SH-INT-01–08 nella specifica e test `test_projection.py`, `test_shacl_integration.py`, `test_core_shacl_migration.py`, `test_shacl_reference_knowledge.py` (worker, revisioni, isolamento e localizzazione) e `test_shacl_scoped_runtime.py` (target, valori, SPARQL ed equivalenza nativa); i test dinamici richiedono pySHACL. I test su report registrati non sostituiscono le prove dinamiche. La CLI autonoma e l’adattatore condividono estrattore, verificatore e runtime nativo; non esiste un secondo percorso di esecuzione SHACL nell’Ontology Tool.
