# DDTA — Revisione architetturale e qualità del Security Engine (SE-06B.3)

## 1. Perimetro e metodo

Checkpoint Git di riferimento `ecc922833d548cb6a6a2f52549618d6f93656403`, con SE-06A/B già applicati al candidato. L’output Windows SE-06B attesta 270 test in 22 suite. In questa revisione i sorgenti sono stati ricostruiti dai pacchetti incrementali e dalla promozione R3; i 38 file identificati prima dell’intervento sono stati confrontati con gli hash delle rispettive distribuzioni. Le 481 voci della baseline originale sono state confrontate con il manifest. Non è stato eseguito un nuovo git checkout remoto.

Riferimenti normativi: `tesiStabile/tools/DDTA_SOFTWARE_DEVELOPMENT.md`, §§1–6; `DDTA_VALIDATION_ARCHITECTURE.md`, PM-02/03/04/05/08, INT-API-05, §6.4; `common/docs/DDTA_COMMON_SERVICES.md`.

L’ispezione AST comprende tutti i 15 moduli `.py` di `ddta_security` (85 definizioni di funzione/metodo, incluse funzioni annidate), import locali alle funzioni compresi. Non comprende in questa fase le suite di test come oggetto di revisione stilistica, i moduli degli altri strumenti né il grafo dinamico completo del runtime.

## 2. Pattern e responsabilità

| Pattern/principio | Evidenza nel codice | Esito e limite |
| --- | --- | --- |
| Template Method | `diagnostics.SecurityDiagnosticAdapter.analyze`; `diagnose` chiama `DDTAEngine.run`; `common/ddta_engine/base.py` valida l’envelope | Presente per la diagnosi; il worker che acquisisce ed esegue l’intera analisi SECURITY resta da integrare in SE-07. |
| Adapter | `resolvers.Resolvers.reference_target` usa il confronto Contracts; `pattern_requirements.evaluate_policies` usa `run_pattern`; `functional_paths.analyze_functional_path` usa `resolve_function_uses`; `diagnostics` converte esiti in finding | Presente. Nessuna nuova implementazione del localizzatore o della classificazione. |
| Registry | `resolvers.Resolvers.registry()` e `semantics.RESOLVER_SIGNATURES` (`MappingProxyType`); `interpreter.interpret` accetta la mappa ed esegue resolver espliciti | Presente; estendere una regola nel profilo esistente non richiede dispatch specifico per dominio. Nuovi servizi eseguibili richiedono implementazione e registrazione. |
| Strategy dichiarativa | `GoalEvaluator.evaluate_point/evaluate_scope` consumano `pointCriteria` e `outcomes`; `diagnostics.SecurityDiagnosticAdapter` usa `load_policy` e `classify` | Presente. Il linguaggio delle politiche è un profilo limitato, non codice arbitrario. |
| Facade | `interpreter.analyze/analyze_goals`, `path_analysis.analyze_paths`, `diagnostics.diagnose`; `knowledge.acquire` usa `PatternArtifact.metadata` | API funzionali a responsabilità definite; non occorre imporre una nuova classe Facade. L’interfaccia del worker non è ancora completa. |
| Dependency Injection | `analyze`/`analyze_paths` ricevono `materialize` e `compare`; `Resolvers` riceve `compare`; `interpret` riceve `registry`; `load_semantics` riceve `signatures` | Presente, con firme dei servizi iniettati da completare. |
| Immutable Snapshot | `SemanticsSnapshot.metadata_json` in dataclass frozen; `metadata()` decodifica una nuova copia; `policy()` legge una copia; `query_dataset()` costruisce grafi separati | Snapshot normativo immutabile. `Analysis.payload` e `issues` contengono dict mutabili: frozen non implica immutabilità profonda. Le API usano gli input in lettura; non garantire un risultato immutabile in profondità. |

## 3. Dipendenze effettive

Import DDTA esterni rilevati (statici e all’interno delle funzioni):

| Proprietario | API o modulo | Utilizzo |
| --- | --- | --- |
| Pattern Tool | `pattern_engine.materialize`, `run_pattern`, `UniqueLoader`, `iri` | Materializzazione, riconoscimento pattern, parsing YAML e controllo IRI. |
| Ontology Tool / Contracts | `ddta_ontology.reference_comparison.compare` | Facade pubblica per confronto dei contratti. |
| Common | `ddta_process_paths.enumerate_paths`, `resolve_function_uses` | Servizi generali PROCESS. |
| Diagnostic Tool | `ddta_diagnostics` | Evidenze, politiche, classificazione. |
| Common | `ddta_engine.base`, `ddta_engine.result` | Template Method e protocollo. |

Non risultano import diretti del Language Server, di `ddta_workspace` o di un modulo Python CRYPTOGRAPHY in `ddta_security`. Il grafo degli import relativi interni è aciclico. L’analisi statica non dimostra l’assenza di tutti i possibili cicli fra strumenti; ciò resta parte di SE-06C.

Dipendenze interne, per modulo (anche import locali):

| Modulo | Dipendenze |
| --- | --- |
| `__init__` | — |
| `diagnostics` | `interpreter`, `semantics`, `specialist` |
| `functional_paths` | `interpreter`, `occurrences`, `path_goals`, `resolvers`, `semantics` |
| `goal_evaluation` | `occurrences`, `specialist` |
| `interpreter` | `goal_evaluation`, `pattern_requirements`, `policies`, `query_context`, `resolvers`, `semantics`, `specialist` |
| `knowledge` | `policies`, `semantics`, `specialist` |
| `occurrences` | `specialist` |
| `path_analysis` | `functional_paths`, `interpreter`, `occurrences`, `path_goals`, `resolvers`, `semantics`, `specialist` |
| `path_goals` | `goal_evaluation`, `pattern_requirements`, `semantics`, `specialist` |
| `pattern_requirements` | `goal_evaluation`, `occurrences` |
| `policies` | `specialist` |
| `query_context` | `semantics` |
| `resolvers` | `occurrences`, `specialist` |
| `semantics` | — |
| `specialist` | — |

## 4. Qualità del codice: misure riproducibili

Le misure sono ottenute da AST: una funzione è priva di docstring se `ast.get_docstring` restituisce un valore assente; è incompleta nelle annotazioni se manca un tipo di parametro (eccetto self/cls) o di ritorno. Le righe oltre 79 caratteri sono contate con `len(line) > 79` anche per commenti e docstring. Non sono un report completo PEP 8, PEP 257, PEP 484 o Google-style. Le forme `dict`, `tuple` e `set` non parametrizzate possono risultare formalmente annotate ma non sufficientemente specifiche.

| Modulo | Funzioni | Docstring mancanti prima → dopo | Firme incomplete prima → dopo | Righe >79 dopo |
| --- | ---: | ---: | ---: | ---: |
| `__init__.py` | 0 | 0 → 0 | 0 → 0 | 0 |
| `diagnostics.py` | 10 | 0 → 0 | 0 → 0 | 33 |
| `functional_paths.py` | 2 | 0 → 0 | 1 → 1 | 13 |
| `goal_evaluation.py` | 13 | 1 → 0 | 1 → 0 | 36 |
| `interpreter.py` | 6 | 0 → 0 | 2 → 2 | 29 |
| `knowledge.py` | 2 | 0 → 0 | 0 → 0 | 3 |
| `occurrences.py` | 9 | 1 → 0 | 1 → 0 | 22 |
| `path_analysis.py` | 2 | 0 → 0 | 1 → 1 | 10 |
| `path_goals.py` | 2 | 0 → 0 | 0 → 0 | 9 |
| `pattern_requirements.py` | 3 | 0 → 0 | 0 → 0 | 11 |
| `policies.py` | 2 | 1 → 0 | 1 → 0 | 9 |
| `query_context.py` | 1 | 0 → 0 | 0 → 0 | 0 |
| `resolvers.py` | 8 | 1 → 0 | 1 → 1 | 26 |
| `semantics.py` | 17 | 1 → 0 | 0 → 0 | 25 |
| `specialist.py` | 8 | 0 → 0 | 0 → 0 | 23 |

**Totale:** 85 definizioni, docstring mancanti 5 → 0, firme senza almeno una annotazione 8 → 5, 249 righe oltre 79 caratteri. Non equivale a conformità completa allo standard.

## 5. Correzioni apportate

- `goal_evaluation.py`: documentato il costruttore e il ruolo degli indici; annotazione del ritorno.
- `interpreter.py`: aggiornate le docstring di `Analysis`, `interpret`, `analyze` e `analyze_goals`; esplicitati mutabilità interna e rapporti fra riconoscimento, valutazione e diagnostica.
- `occurrences.py`: documentato e tipizzato l’helper locale `edge`, con riferimento a SEC-R4/R5.
- `policies.py`: documentato e tipizzato l’helper locale `require`, relativo a SEC-POL.
- `resolvers.py`: documentato il costruttore e la dipendenza Contracts; ritorno annotato.
- `semantics.py`: documentato il costruttore della cache locale di acquisizione.

Per ciascuno dei sei file modificati, l’AST prima/dopo coincide dopo l’esclusione di docstring e annotazioni di firma. Tutti e sei sono compilabili. Nessuna modifica alle condizioni, chiamate, flussi, dichiarazioni ontologiche o schema. Questo controllo non è da solo una prova di equivalenza a runtime.

## 6. Difformità e verifiche da completare

| ID revisione | Evidenza concreta | Azione prevista |
| --- | --- | --- |
| SQ-SEC-01 | `semantics.py:validate_payload` salta il controllo dell’origine delle rimozioni se `originEvidence` manca, con commento esplicito di retrocompatibilità. Il campo è opzionale nello schema payload e nella firma `inverse-removal`, mentre il resolver corrente lo produce. | Riesaminare rispetto a INT-API-05; verificare tutti i produttori/consumatori e rendere coerente l’unico contratto operativo, con test negativo per origine mancante. Non modificato in questo delta documentale. |
| SQ-SEC-02 | Cinque firme con annotazioni mancanti: `analyze_functional_path`, `analyze`, `analyze_goals`, `analyze_paths`, `Resolvers.__init__`. I parametri sono servizi iniettati. | Documentare e tipizzare le interfacce callable con i contratti effettivi dei servizi; evitare un nuovo framework DI. |
| SQ-SEC-03 | `UniqueLoader`, `iri`, `materialize` risiedono nel Pattern Tool ma svolgono anche capacità trasversali. Il catalogo comune non impone lo spostamento di tutti i servizi in common. | Verificare insieme agli altri strumenti la collocazione, l’API pubblica e i consumatori; eventuale estrazione solo se motivata e con regressione. |
| SQ-SEC-04 | Diverse annotazioni usano contenitori non parametrizzati e docstring brevi senza tutti i campi pertinenti; 249 righe oltre 79 caratteri. | Revisione manuale PEP/Google-style e dei riferimenti a specifica in SE-06C.3/4. Nessuna certificazione di conformità automatica. |
| SQ-SEC-05 | `Analysis`/`Resolution` dataclass frozen con valori annidati mutabili; `evaluate_analysis` copia superficialmente il payload. | Chiarire il contratto di proprietà e mutabilità dei risultati durante l’integrazione. Non confondere snapshot immutabile con risultato JSON indipendente. |
| SQ-SEC-06 | `diagnose(..., include_analysis_issues=False)` e `analyze(..., evaluate_goals=False)` consentono modalità esplicite; alcuni commenti le motivano con compatibilità storica. | Verificare con INT-API-05 che siano modalità funzionali correnti e non versioni alternative del protocollo; il worker SE-07 dovrà selezionare la modalità completa. |
| SQ-SEC-07 | `SecurityDiagnosticAdapter` adatta un risultato già calcolato; non registra né esegue autonomamente l’intera pipeline del worker SECURITY. | Completare il collegamento in SE-07 senza duplicare il coordinatore. |

## 7. Verifiche eseguite su questo delta

| Suite locale | Risultato |
| --- | ---: |
| `test_se02.py` | 35/35 |
| `test_se03.py` | 11/11 |
| `test_se04c.py` | 13/13 |
| `test_se05a.py` | 11/11 |
| `test_se06b.py` | 9/9 |
| **Totale** | **79/79** |

Python locale 3.13; fixture e servizi esistenti, nessuna nuova suite. Avvisi di deprecazione RDFLib/pyparsing non bloccanti. Non è stata completata una nuova regressione cumulativa dei 270 test dopo le correzioni, né una regressione degli altri strumenti. Il log Windows precedente conferma 270/270 prima di SE-06B.3.

## 8. Criteri per SE-06C

La revisione generale deve includere Ontology, Visualization, SHACL, Contracts, Patterns, Security, Diagnostic, Vocabulary, Common e VS Code/Language Server. Inventariare suite realmente eseguite, esiti, skip e prerequisiti; verificare pattern, dipendenze, PEP 8/257/484, docstring Google-style, commenti motivazionali e riferimenti alle specifiche. Le difformità devono avere percorso e riferimento al codice, evidenza, priorità, decisione e test. Non riscrivere codice funzionante per estetica. L’integrazione end-to-end con il worker resta SE-07; la distribuzione stabile resta SE-08.

## Aggiornamento SE-06C3B

SQ-SEC-01 corretto: rimozione di compatibilità non necessaria; `originEvidence` obbligatorio nella firma del resolver e nei due schemi. Il controllo esistente di origine diretta e coerenza semantica viene ora applicato a ogni rimozione. Il produttore SEC-R5 già soddisfa il contratto. Nessun aggiornamento degli algoritmi di riconoscimento o dei consumatori. Test dedicati 7/7 e regressione mirata 64/64 locali; qualificazione cumulativa ancora richiesta. Per Q-01 vedere DDTA_SOFTWARE_QUALITY_REVIEW.md: regressione Windows completata per il servizio YAML. Le altre osservazioni restano aperte o differite.

## Aggiornamento SE-07A

SQ-SEC-06/07: registrato `SecurityAdapter` sul Template Method esistente; seleziona valutazione globale e osservazioni diagnostiche, senza riscrivere il motore. `SecurityDiagnosticAdapter` resta il responsabile della classificazione e il suo hook è riusato dall'adattatore esterno. Il worker usa il contesto già catturato e i servizi `restore_semantics` e `pattern_knowledge.restore`; nessuna lettura delle fonti normative del progetto durante l'esecuzione. I documenti di classificazione sono quelli installati e restano separati dalla cattura di progetto. Nessun nuovo protocollo o coordinatore. Dieci prove locali in tre esecuzioni e CLI con report JSON/Markdown; il profilo dei percorsi, le verifiche di pubblicazione LSP e del client restano aperte.

## Aggiornamento SE-07B

L'opzione `processIri` seleziona una facciata esistente (`analyze_paths` invece di `analyze_goals`) nel solo adattatore. Il Template Method comune, i servizi RDF, i percorsi PROCESS e il classificatore restano immutati. Nessun nuovo schema di trasporto; il payload specialistico conserva integralmente i tre scope e le diagnostiche native. Non introdurre scansione automatica di tutti i processi: selezione esplicita, timeout comune, fattibilità e stato runtime ignoti. Sei prove locali mediante worker reale; verifica cumulativa e pubblicazione LSP ancora da eseguire.

## Aggiornamento SE-07C1

Il requisito di estensibilità INT-API-04 e l'isolamento VS-MOD-01/04 erano già
previsti; nessun nuovo coordinatore o schema worker. La lacuna del comando
LSP specifico per Contracts è chiusa mediante una lista dinamica ricavata dal
registro e dalla configurazione corrente e un comando generico per ID.
La modifica è limitata alla superficie LSP e al client TypeScript, con
aggiornamento dei test e delle guide esistenti nell'overlay candidato.
Il profilo su disco rimane la sorgente persistente iniziale. Gli ID non
registrati non sono attivabili. Un'attivazione esplicita fuori profilo usa
EngineRequest predefinito. Il cambio di stato invalida la generazione e
conserva i finding correnti dei peer; non introduce cancellazione anticipata
del worker. Tre nuovi test di integrazione e quattro test stdio preesistenti
superati localmente; replay deterministico per il risultato obsoleto, non
una prova di tutte le possibili concorrenze. TypeScript: solo controllo di
transpilation sintattica, compilazione completa bloccata per dipendenze npm
non presenti in cache. Verifica cumulativa e collaudo grafico da effettuare.


## SE-07 FINAL — chiusura del perimetro di integrazione

Il delta contiene esclusivamente verifiche, preparazione di un progetto
sperimentale e documentazione. LSP, coordinatore, registro, adattatori,
protocolli, ontologie e regole operative restano identici a SE-07C1.
La prova stdio reale supera il ciclo automatico e l'analisi della correzione;
la prova congiunta è parziale in assenza di pyshacl (quattro motori e isolamento
verificati). Nessuna nuova architettura. La chiusura Windows richiede i due
nuovi test, la regressione nativa (distinguere lo skip intenzionale della prova
senza pyshacl), la compilazione dell'estensione e il collaudo manuale previsto.
Il progetto temporaneo contiene una shape demo esplicitamente candidata e
un modello plate-gate intenzionalmente non protetto all'apertura. Non attesta
la sicurezza runtime né la qualificazione delle shape normative CORE.
