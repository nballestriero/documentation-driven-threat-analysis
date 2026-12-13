# DDTA — Revisione della qualità software

## Stato e perimetro

SE-06C.2, checkpoint Git `ecc922833d548cb6a6a2f52549618d6f93656403`, candidato con SE-06A/B/B3/C1 applicati. Revisione statica dei sorgenti Python sotto `tesiStabile/tools` nel framework ricostruito; esclusi test, esempi e cache. Include gli script operativi del Visualization Tool. Non comprende la verifica TypeScript, la GUI o una prova esaustiva delle dipendenze dinamiche. Nessun codice operativo modificato in questa fase.

Riferimenti normativi: `tools/DDTA_SOFTWARE_DEVELOPMENT.md` §§1–6, `tools/DDTA_VALIDATION_ARCHITECTURE.md` PM-02/03/04/05/08, INT-API-02/04/05, INT-CTX-01, e `tools/common/docs/DDTA_COMMON_SERVICES.md`. Il catalogo non impone che tutti i servizi risiedano in common. Evitare astrazioni inutili e riscritture estetiche.

## Baseline funzionale

Log Windows del 13 dicembre 2026: 270 test candidato superati in 22 suite; suite native 402 superati, 2 saltati, nessun fallimento (404 test in 8 suite). Runner nativo `incomplete`, exit 2. Totale delle due esecuzioni: 672 superati, 2 saltati, 30 suite; non è una certificazione completa. Python 3.14.3, RDFLib 7.6.0, PyYAML 6.0.3, markdown-it-py 4.3.0, pyparsing 3.3.3, jsonschema 4.26.0, pyshacl 0.31.0, owlrl 7.6.2. Nessun nuovo test funzionale eseguito per questa revisione statica.

## Pattern e confini

| Pattern | Evidenza nel codice | Valutazione |
|---|---|---|
| Template Method | `common/ddta_engine/base.py:DDTAEngine.run`, hook `analyze` | Unica costruzione e validazione del risultato per gli adattatori; non obbligatorio per i generatori autonomi. |
| Adapter | `ddta_ontology/contracts_adapter.py`, `ddta_vocabulary/adapter.py`, `ddta_shacl/adapter.py`, `pattern_adapter.py`, `ddta_security/diagnostics.py` | Quattro motori registrati in `vscode-tool/server/engines.json`; SECURITY non registrato, SE-07. |
| Registry | `ddta_vocabulary/ontology/registry.py:Registry`, `engines.json`, `ddta_security/resolvers.py` | Registri distinti per vocabolario, motori e resolver. |
| Facade | `ddta_workspace/knowledge.py:KnowledgeContext` | API di accesso alla conoscenza. |
| Dependency Injection | `AnalysisContext`, `KnowledgeService`, parametri di `ddta_security/interpreter.py` e `resolvers.py` | Contesto e servizi espliciti; verificare firme residue in C3. |
| Immutable Snapshot | `ddta_workspace/workspace.py:Snapshot`, `KnowledgeContext`, `ddta_security/semantics.py:SemanticsSnapshot` | Meccanismi presenti; test di isolamento già eseguiti, non prova di immutabilità di ogni oggetto. |
| Strategy | `ddta_diagnostics/policy.py`, `ddta_security/policies.py`, `goal_evaluation.py` | Configurazione separata dal riconoscimento; non richiede gerarchia di classi. |

## Dipendenze runtime esplicite

I seguenti archi sono import assoluti riconosciuti, anche interni a funzioni, esclusi i blocchi TYPE_CHECKING. Nessun ciclo tra questi componenti. Gli import a soli fini di tipizzazione sono elencati separatamente nell'inventario. Gli import dinamici e le chiamate subprocess non sono enumerati esaustivamente. I riferimenti a VS Code nei quattro adattatori sono di tipo, non runtime. Il coordinator acquisisce conoscenza da Vocabulary, Patterns, SHACL e SECURITY: non duplica necessariamente i loro algoritmi. Il manifest registra soltanto Contracts, Vocabulary, SHACL e Patterns. Visualization non presenta archi riconosciuti verso gli altri strumenti in questa scansione; ciò non implica assenza di dipendenze via CLI.

## Osservazioni e azioni

| ID | Evidenza (percorsi relativi a tools) | Stato / criterio di chiusura |
|---|---|---|
| Q-01 | `pattern-tool/pattern_engine.py:UniqueLoader`; `ontology-tool/ddta_ontology/yaml_support.py:UniqueKeysSafeLoader`; `shacl-tool/ddta_shacl/structural_generator.py:UniqueLoader`; `diagnostic-tool/ddta_diagnostics/policy.py:_UniqueLoader` | Duplicazione di responsabilità. Confrontare chiavi stringa/non stringa, chiavi non hashable, deep construction, errori e contesto; definire un unico servizio se equivalenza dimostrata; preservare errori pubblici e test negativi. |
| Q-02 | `visualization-tool/src/ddta_viz/common.py:load_yaml` usa safe_load; controllare anche altri ingressi YAML | Verificare se duplicati sono già intercettati prima dell'API; testare il rifiuto nei documenti normativi prima di cambiare comportamento. |
| Q-03 | `pattern-tool/pattern_engine.py:materialize`; `security-tool/ddta_security/interpreter.py`, `path_analysis.py` importano la stessa funzione | Nessuna duplicazione del calcolo. Formalizzare proprietà e dipendenze del servizio condiviso; eventuale ricollocazione motivata, non obbligatoria. Profilo limitato: subclass, subproperty, transitivity, property chains; non OWL RL completo. |
| Q-04 | `security-tool/ddta_security/semantics.py:384–393`; schema `schemas/payload.schema.json` effectRemovals | INT-API-05: rimuovere eccezione storica per originEvidence mancante dopo verifica produttori/consumatori; test negativo schema e API, nessuna migrazione implicita. |
| Q-05 | `pattern-tool/pattern_engine.py:rdf_term` vs `diagnostic-tool/ddta_diagnostics/rdf.py:rdf_term` | Formati distinti: termType NamedNode/Literal contro contratto diagnostico; non sostituire senza confronto semantico, incluse blank nodes e metadati. |
| Q-06 | Metriche nell'inventario statico | Priorità Visualization, poi altri componenti. Docstring Google-style e riferimenti normativi dove pertinenti; annotazioni semantiche, non Any indiscriminato. Righe lunghe da valutare singolarmente. |
| Q-07 | `ontology-tool/tests/test_ontology_tool.py:21,232–242` | DDTA_TEST_DOCS assente; test si aspetta esattamente core/process/security e conteggi storici. Identificare fixture corrente prima di attivare o sostituire la prova. Non alterare aspettative per ottenere verde. |
| Q-08 | `vscode-tool/tests/test_shacl_integration.py:167–173` | Eseguire in ambiente isolato senza pyshacl; verificare incomplete per SHACL e completed per Vocabulary. |

Ulteriori candidati da esaminare: funzioni di raggiungibilità in `ddta_security/specialist.py:closure`, `ddta_ontology/contracts/structure.py:ancestors`, `ddta_process_paths/cycles.py:_reachable`, `composition.py:_reachable`. Nomi e strutture simili non dimostrano equivalenza: confrontare tipi, reflexivity, direzione, condizioni di arresto, contratto. Nessuna unificazione decisa. `legacy_functions` in `ddta_viz/project_view.py` identifica attualmente una associazione generica usesChannel senza ruolo, non prova di compatibilità obsoleta. `diagnose(include_analysis_issues=False)` conserva il vecchio default: valutare INT-API-05 distinguendo opzione di analisi supportata da retrocompatibilità non necessaria.

## Fasi successive

C3: revisione manuale dei file significativi, inventario delle difformità puntuali, correzioni documentali e di tipizzazione per gruppi coerenti. C4: correzioni contrattuali/servizi comuni motivati e prove mirate, recupero dei due test saltati, regressione generale e del candidato. SE-07: registrazione worker SECURITY e collaudo editor; SE-08: distribuzione autonoma. Non dichiarare conformità completa prima delle verifiche. La matrice SECURITY resta separata dalla presente revisione trasversale.

## Inventario statico

L'allegato `SE06C2_STATIC_INVENTORY.txt` contiene conteggi e import con file e numero di riga. Le firme incomplete includono funzioni interne, annidate e metodi speciali; esclusi self/cls. Le righe oltre 79 caratteri includono stringhe, commenti e query. Nessuna di queste metriche da sola dimostra una violazione normativa. La qualità delle docstring, dei tipi e dei commenti richiede revisione manuale.

## SE-06C3A — Servizio YAML

Q-01: implementazione unica `common/ddta_yaml`, migrazione candidata dei quattro loader rigorosi e di SECURITY. Specifica, guida d'uso e interni in `tools/common/docs/DDTA_YAML*.md`; test `integration/test_se06c3a.py`. I consumer conservano profili chiave e modalità di costruzione; gli errori non hashable di SHACL e Diagnostics diventano `ValueError` espliciti. Gli errori SECURITY provengono dal servizio comune anziché dal Pattern Tool. Le installazioni dei package Ontology e Diagnostic dichiarano `ddta-yaml`; gli entry point sorgente risolvono il servizio adiacente. La verifica candidata importa ora la distribuzione composta, non le implementazioni congelate. Q-01 resta da qualificare con regressione Windows.

Q-02 e il refactoring Visualization restano rinviati a dopo SE-07/SE-08 e la prova integrata; in questo intervento non sono migrati i loader permissivi di Visualization né quelli di configurazione VS Code. Q-03 ricollocazione RDF rinviata (l'algoritmo è già condiviso). Q-04 ancora da correggere. La revisione finale della documentazione comprenderà tutti i documenti DDTA e in particolare quelli destinati alla tesi. I documenti correnti del nuovo servizio sono separati dai log e dai piani operativi.

Verifiche locali SE-06C3A: 15/15 nuove prove dedicate; 91/91 test preesistenti nelle prime sei suite cumulative (esecuzione interrotta dal limite dell'ambiente prima della settima suite completa); 55 test nativi superati e uno saltato (Diagnostic 9, Patterns 18, Ontology test_ontology_tool 19+1 skip, SHACL statici selezionati 9). CLI sorgente Ontology, Patterns e generazione SHACL: `--help` senza PYTHONPATH riuscito. `pyshacl` e `owlrl` non disponibili localmente. La regressione cumulativa attesa è 285 test in 23 suite; i risultati completi non sono ancora attestati.

## SE-06C3B — Contratto di rimozione SEC-R5

Q-01 qualificato sul candidato Windows (log SE06C3A: 285/285, 23 suite; native 402/404, 8 suite, due skip già identificati, zero fallimenti).

Q-04 / SQ-SEC-01: `originEvidence` obbligatorio nei due schemi correnti (`rule` produce, `payload` effectRemovals) e nelle uscite della firma `inverse-removal`. Eliminato il ramo di compatibilità che saltava la validazione della rimozione senza origine. Il validatore mantiene il controllo che l'origine sia una protezione diretta del medesimo payload, coerente con inputTarget, effect, goal, origin. SEC-R5.yaml e i due rami del resolver (elemento, contratto intero) producono già il campo, non richiedono modifiche. I consumatori dei percorsi non necessitano di un valore predefinito. Nessuna nuova semantica, nessuna modifica a ontologie o regole YAML, nessuna migrazione implicita. Versione 1.0 candidata mantenuta: una sola forma operativa, non un nuovo protocollo affiancato al precedente. Guida corrente aggiornata.

Verifiche locali: test_se06c3b 7/7, test_se032 8/8, test_se032b 8/8, test_se02 35/35, test_se04c 13/13 (71/71). Scansione dei JSON di esempio sotto examples e integration/overlay/ontologies: 28 payload con effectRemovals validati, sette con rimozioni (inclusa la copia documentale). Q-04 corretto nel candidato, da qualificare con regressione cumulativa Windows. Nessuna modifica dei motori nativi.

## SE-06C3C — Qualità delle interfacce e degli algoritmi principali

Q-04 qualificato nel candidato Windows: 292/292 test, 24 suite (log SE06C3B, checkpoint ecc9228). Le otto suite native precedenti, dopo SE06C3A, contavano 402 test superati e due skip. Non sono ancora la regressione finale di SE06C3C.

Intervento circoscritto alle convenzioni di DDTA_SOFTWARE_DEVELOPMENT.md §3. La scansione dell'unione baseline/overlay, esclusi test, esempi e Visualization, individua 411 funzioni/metodi. Prima del delta 26 senza docstring, 19 con firma incompleta; dopo 1 e 1, rispettivamente. Aggiunte 25 docstring con Args/Returns/Raises/Notes e riferimenti normativi pertinenti; completate 18 firme, corrette alcune descrizioni e impaginazioni locali. Il conteggio è sintattico, non una certificazione PEP 8/257/484 o una verifica statica dei tipi. Le annotazioni della funzione di confronto iniettata in SECURITY descrivono un callable con risultato Mapping; la firma esatta richiesta è documentata nell'API e nel resolver, non controllata da un nuovo Protocol. La materializzazione è annotata Callable[[Graph, Graph], Graph]. Nessun servizio o pattern aggiunto; nessun cambiamento del riconoscimento o delle politiche.

I 22 moduli interessati includono il protocollo comune, le strutture/matching e la validazione/serializzazione Ontology-Contracts, la proiezione e le prove SHACL, le API/resolver SECURITY, l'indice, il coordinatore e gli adattatori editor. Il delta resta nel candidato, con 15 nuovi file overlay derivati dalla baseline e sette file overlay aggiornati. Non modifica `tesiStabile`. Per ogni file, `SE06C3C_QUALITY_DELTA.json` registra l'origine esatta, gli hash, le docstring aggiunte, le annotazioni mancanti prima/dopo e gli import di tipo introdotti. Il confronto AST è uguale esclusi docstring, annotazioni delle firme e import a livello modulo; tutti gli import precedenti sono presenti e gli import aggiunti sono registrati. Questo non prova l'equivalenza di introspezione Python o l'assenza di ogni possibile regressione. Compilazione dei 22 file riuscita.

`common/ddta_process_paths/cycles.py`, helper annidato `selected`, resta l'unico punto senza docstring e firma completa nella scansione non-Visualization: è uno dei sette file comuni congelati, recuperati da `reproduce.py`, che sovrascriverebbe una copia candidata. Non cambiare il checkpoint o la ricostruzione per una correzione puramente documentale. Recuperare al consolidamento. Le righe lunghe residue, la precisione semantica dei tipi generici e la completezza delle docstring già esistenti non sono attestazioni di piena conformità. Gli interventi ulteriori sono subordinati alla necessità concreta; evitare formattazione massiva. Q-02/Q-06 Visualization (compresa la migrazione YAML) rinviati al refactoring dopo l'integrazione VS Code e la prova generale. Q-03 ricollocazione RDF e Q-05 codec non modificati. La revisione finale dei documenti per la tesi resta necessaria.

Verifica locale dopo il delta: 60/60 test del candidato in cinque suite; 66 test nativi superati e uno saltato in gruppi selezionati, inclusi Contratti, Ontology, proiezione SHACL, protocollo, indice, editing, localizzazione e sessione LSP. La suite completa `test_semantic_location.py` non ha terminato entro il limite locale; tre suoi test mirati sono stati rieseguiti con successo. Q-08: in ambiente locale senza pyshacl, `test_missing_pyshacl_is_not_certification` è passato; SHACL incompleto e Vocabulary completato, senza disinstallare dipendenze su Windows. Q-07 fixture opzionale non recuperata. `pyshacl` e `owlrl` non disponibili localmente per una regressione nativa completa. Totale locale completato 126 superati, uno skip; nessun fallimento nei gruppi completati. La regressione Windows dell'intera distribuzione resta necessaria.

## SE-06C4 — Esito conclusivo

Log Windows `Testo incollato(20261213-143010).txt`: SHA-256 pacchetto SE06C3C conforme; 25 target già applicati, 72 guardie, baseline 481 e common 7 conformi. 292/292 test candidato in 24 suite; 402/404 test nativi in otto suite, tutti con exit code 0, due skip, runner `incomplete` exit 2. Totale 694 superati su 696. Python 3.14.3, RDFLib 7.6.0, PyYAML 6.0.3, markdown-it-py 4.3.0, pyparsing 3.3.3, jsonschema 4.26.0, pyshacl 0.31.0, owlrl 7.6.2. Non equivale a prova GUI o compilazione TypeScript.

Q-07: il test opzionale richiedeva DDTA_TEST_DOCS e una composizione storica CORE/PROCESS/SECURITY (31 classi, 26 datatype properties, 53 object properties, 12 individui). Non recuperata la fixture storica; sostituito il test, non il motore. La nuova verifica usa la distribuzione stabile effettiva: cinque Markdown normativi, quattro moduli CORE/CRYPTOGRAPHY/DATA/PROCESS, 24 classi (15 CORE, 4 PROCESS, 5 DATA), 14 datatype properties (2 CORE, 12 PROCESS), 50 object properties (30 CORE, 17 PROCESS, 3 DATA), 29 individui CRYPTOGRAPHY. Conteggi riscontrati anche per record, congelati nel test. Verifica selezione file, generazione deterministica e dichiarazioni OWL Ontology. Le dichiarazioni SECURITY candidate continuano a essere qualificate nelle suite di integrazione. Al consolidamento SE08 aggiornare esplicitamente le aspettative di distribuzione. Eseguito localmente l'intero file test_ontology_tool.py dopo la sostituzione: 20 test superati senza skip. Da ripetere su Windows dopo APPLY; nessun codice operativo cambiato.

Q-08: test_missing_pyshacl_is_not_certification superato localmente dopo SE06C3C in ambiente privo di pyshacl, log `targeted-location-and-missing.txt` (4 prove, tutte OK). Lo skip Windows è intenzionale e resta visibile. Non modificare la dipendenza dell'ambiente principale. Le evidenze sono di ambienti distinti, non un singolo run 696/696.

## Decisioni e limiti residui

Q-01 loader comune verificato (15 test dedicati); Q-04 originEvidence obbligatorio (7 test dedicati). Q-02/Q-06 Visualization rinviati a dopo integrazione VS Code e prova generale, inclusa migrazione YAML. Q-03 ricollocazione materializzazione RDF e Q-05 codec non modificati: nessuna necessità operativa accertata. Helper selected in cycles.py congelato, correzione documentale al consolidamento. PEP 8/257/484 non certificati integralmente; annotazioni generiche, lunghezze e docstring residue restano documentate. Revisione integrale documentazione tesi differita. Nessun nuovo algoritmo, ontologia, worker o modifica diretta a tesiStabile. SE07 deve integrare il worker SECURITY e verificare isolamento, pubblicazione diagnostiche, revisione e configurazione esplicita. Il checkpoint deve includere esclusivamente i delta SE06, non i precedenti SE04/05 già committati.
