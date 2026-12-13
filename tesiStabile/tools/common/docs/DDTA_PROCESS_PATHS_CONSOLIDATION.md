# DDTA — Consolidamento del Process Path Analyzer

Stato: profilo strutturale candidato, non promosso nella baseline stabile.
Riferimento normativo: `ontologies/process/DDTA_PROCESS.md` e CORE nella
baseline del pacchetto SE035D_R1. Nessuna modifica alle ontologie.

## 1. Contratto del servizio

`ddta_process_paths.enumerate_paths(graph, process)` restituisce `PathAnalysis`;
`enumerate_composition(graph, process)` restituisce `CompositionAnalysis`.
Il chiamante fornisce un `rdflib.Graph` e un `URIRef` esplicito, preferibilmente
dopo la validazione documentale e l'eventuale materializzazione delle tipizzazioni.
Il servizio non carica file, non materializza OWL, non modifica il grafo,
non dipende da SECURITY. I risultati sono dataclass congelate con tuple.
`complete` significa completezza dell'enumerazione nel profilo supportato;
non è una certificazione di conformità, fattibilità, successo o terminazione.
Il CLI `integration/run_process_composition.py` accetta TTL esplicito e
serializza il risultato in JSON. Non costituisce un nuovo motore DDTAEngine.

## 2. Matrice di tracciabilità

Sigle: E = enumerazione nel profilo; R = riconoscimento/riepilogo strutturale;
L = limite esplicito; X = responsabilità esterna. Non equivalgono a conformità
SHACL. I riferimenti ai test indicano suite del pacchetto `integration/`.

| Specifica | Costrutto | Profilo | Implementazione | Verifica |
|---|---|---|---|---|
| §§1–4, 9.1–9.2 | Process, ProcessStep, hasStep, hasInitialStep, hasNextStep | E: ingresso unico esplicito, successioni locali | paths.enumerate_paths | test_se033: linear, missing_entry, outside, leaf |
| §9.1; PRC-COMP-02 | ingressi indipendenti multipli | L: nessun percorso prodotto; non XOR | enumerate_paths | test_se033: multiple_entries; test_process_consolidation: independent_entries |
| §§7.2–7.4, PRC-CTRL-01..04 | controlKind, XOR_SPLIT, hasTrueNextStep, hasFalseNextStep | E: binario o alternative non qualificate; nessuna valutazione | enumerate_paths | test_se033: xor, invalid_binary, materialized, same_destination, unqualified, ordinary_fork |
| §7.2 | XOR_MERGE | E: prosecuzione locale unica; non barriera | enumerate_paths | test_se033: xor |
| §§5–6; PRC-ATOM-01..02 | AtomicCondition, Operand, confronto, riferimenti, literalValue, valueLocator | R: riferimento evaluatesCondition e polarità; X: validazione e valore degli operandi | Branch, Transition | test_se033: xor; test_se035d: region |
| §7.2; PRC-SYNC-01..06 | CONCURRENT_SPLIT, hasParticipantStep, joinPolicy, requiredCount, completionCriterion | E: gruppo isolato, partecipanti ordinari senza successioni proprie, unico successore; tutte le soglie | _completion_group, Completion | test_se035a, test_se035b |
| §7.2 | SUCCESS / TERMINATED | R: criteri distinti, ipotesi e non stati osservati | Completion | test_se035a: criterion; test_se035b: criterion, residual |
| §7.2 | partecipanti complessi, link propri, invocazioni interne al gruppo | L: non linearizzati arbitrariamente | _completion_group | test_se035a: participant_link, invoked_participant; test_se035b: complex_residual; test_process_consolidation: participant_metadata |
| §7.2 | WAIT | L: prefisso incompleto, wait-continuation-unsupported | enumerate_paths | test_process_consolidation: wait |
| §7.2 | END_BRANCH | L: prefisso incompleto, branch-termination-unsupported; non END_PROCESS | enumerate_paths | test_process_consolidation: end_branch |
| §7.2 | END_PROCESS | E: terminazione dichiarata senza successori, non esecuzione osservata | enumerate_paths | test_se033: linear, leaf; test_process_consolidation: end_process_successor |
| §7.2 | metadati di gruppo o condizioni fuori dal contesto supportato | L: nessuna omissione silenziosa durante la navigazione | enumerate_paths, _completion_group | test_process_consolidation: completion_outside_group, condition_outside_decision, group_condition, participant_metadata |
| §§1–2, 4, 7.2 | cicli di flusso | R: regioni fortemente connesse sulle transizioni esplorate, prefissi, ingressi e uscite; nessuna espansione illimitata | cycles.summarize_cycles | test_se035d |
| §§9.1–9.2; PRC-COMP-03 | invokesProcess | E/R: richiamo da Step ordinario, analisi locale separata, riferimenti per percorso | Invocation, composition.enumerate_composition | test_se035c |
| §9.1 | cicli di invocazione | R: richiamo potenzialmente ricorsivo senza unfolding | composition._reachable | test_se035c: recursive, self_call |
| §§9.1, 9.4; PRC-COMP-01 | hasSubProcess | R: non implica richiamo; X: validazione aciclicità strutturale | enumerate_composition | test_se035c: containment_not_call |
| §9.2 | declaresInputContract, declaresOutputContract, realizesFunction (CORE) | X: semantica contrattuale, non inferita dalla sequenza | adattatore SECURITY separato | test_se034: no_invented_handoff, realizes_not_occurrence, function_not_step |
| §8 | CodeReference, hasCodeReference, implementedBy, usesConfiguration e localizzatori | X: descrizione implementativa, non archi di controllo | fuori dal servizio | nessuna prova di conformità del codice |
| §§1–2, 9, 11.3 | attivazione | R: ingresso esplicito e richiamo previsto; X: condizioni runtime di avvio/scheduling/sincronia tra processi non inferite | enumerate_paths, enumerate_composition | test_se033: missing_entry; test_se035c: local, composition |

## 3. Esito del consolidamento

Non si estende il vocabolario PROCESS. WAIT, END_BRANCH, ingressi multipli e
partecipanti complessi rimangono fuori dall'enumerazione completa per scelta
conservativa, non perché siano necessariamente vietati dall'ontologia. Non
sono introdotte assunzioni sull'attesa o sull'attivazione dei processi.
Il motivo storico `cycle-unsupported` è mantenuto per compatibilità con gli ID
dei prefissi e i JSON già distribuiti: designa l'espansione non supportata delle
iterazioni, non il riconoscimento del ciclo. Nessun cambio del formato pubblico.
I nuovi motivi rendono distinguibili WAIT, END_BRANCH, END_PROCESS con
successori, criteri di decisione fuori contesto e metadati di completamento
fuori profilo. La verifica riguarda i nodi esplorati: non è un validatore
generale delle triple arbitrarie. Un modello parziale è ammesso dal vocabolario,
ma non riceve automaticamente una conclusione completa.

## 4. Utilizzo e responsabilità

Il servizio consente navigazione, confronto di alternative, inventario dei
passi raggiunti e delle regioni cicliche nel profilo, individuazione di lacune
strutturali e preparazione di candidati per analisi successive. Può essere
riusato per analisi di requisiti operativi, accessi a risorse, pattern, impatto
di modifiche e progettazione di casi di test. Questi ultimi sono possibili
applicazioni, non motori già implementati né una prova di copertura dei test.

L'adattatore SECURITY esistente esegue analisi locali separate sugli Step e
sugli accessi DATA supportati. Non attribuisce gli effetti funzionali agli
Step, non prova una vulnerabilità, non valuta ancora i SecurityGoal. La
Function e i suoi contratti restano la sede degli effetti funzionali ideali
attesi al corretto completamento; il processo non identifica necessariamente
il passo che produce l'effetto. La valutazione funzionale dei SecurityGoal
può essere completata senza PROCESS. L'utilità integrativa sarà verificata
su un caso di studio progressivo, non presupposta. La diagnostica relativa
all'assenza di precedenze resta un obiettivo sperimentale; la linearizzazione
non crea nuove relazioni RDF né nuovi trasferimenti informativi.

## 5. Verifica e passi successivi

Nuova suite `integration/test_process_consolidation.py` (8 prove). La regressione
comprende le precedenti 13 suite (164 prove). I log effettivi sono nel pacchetto
`verification/PROCESS_CONSOLIDATION_*.log`. La regressione completa VS Code
non è parte di questa verifica. Non si introduce ottimizzazione combinatoria,
valutazione di condizioni, dimostrazione di terminazione o simulazione runtime.
Prima della promozione stabile si dovranno verificare l'integrazione complessiva
con gli strumenti esistenti e la documentazione definitiva.

## 6. Verifica integrativa dell'uso condizionale delle Function

| Riferimento | Costrutto | Capacità aggiunta | Codice | Test |
|---|---|---|---|---|
| PROCESS §9.3; CORE §14 | invokesProcess / realizesFunction | R: associazioni funzionali per call site, non completamento | `functions.resolve_function_uses` | `test_functional_paths.FunctionSelectionTests` |
| CORE §7; SEC-R2/R5/R6 | contratti e precedenze delle Function richiamate | ipotesi funzionale separata, non analisi degli Step né prova runtime | `ddta_security.functional_paths.analyze_functional_path` | `test_functional_paths.FunctionalEvidenceTests` |

La decisione di mantenere il servizio generale indipendente da SECURITY è
confermata. Il caso di studio anticipato verifica concretamente un possibile
uso: distinguere le Function associate alle invocazioni in alternative e
separare le loro aspettative di sicurezza. La descrizione della Function
non viene trasferita agli Step. La valutazione dei SecurityGoal rimane
successiva. Vedere `integration/FUNCTIONAL_PATHS_README.md` nel candidato.
