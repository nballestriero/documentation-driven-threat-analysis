# SE-03.4 — analisi isolata delle alternative PROCESS

Baseline: SE033_R2, invariata. Il nuovo adattatore SECURITY riutilizza il servizio comune `ddta_process_paths.enumerate_paths` e l'interprete dichiarativo esistente. Nessuna modifica alle ontologie, al catalogo delle regole o ai payload SECURITY v1.0. Il risultato esterno è un contenitore sperimentale, non ancora parte del protocollo comune VS Code.

## Contratto e limiti

`analyze_paths(project, knowledge, snapshot, process, *, materialize=None, compare=None, policy_id=None)` valida i due grafi originali, materializza una volta e enumera i percorsi. Conserva l'analisi descrittiva globale sotto `modelAnalysis`, senza attribuirla alle singole alternative. Ogni candidato completo ha un grafo privato: passi selezionati, archi di controllo effettivamente scelti, descrizioni referenziate, contenuti e Store esplicitamente associati alle letture/scritture del percorso. Le due polarità verso la stessa destinazione rimangono distinte. Non si aggiungono archi informativi né si rimaterializza la proiezione. Sono esclusi gli altri Step, processi, funzioni e risorse non appartenenti al profilo di accesso supportato. Le evidenze di Store sono proprietà contestuali ideali, non attestazioni di autorizzazione, lettura avvenuta o protezione del valore estratto. `occurrenceEdges` rappresenta collegamenti documentali, non una traccia di esecuzione o ordine degli accessi al medesimo Store. Le ambiguità fuori da un percorso non costituiscono prova di assenza di ambiguità a livello di modello. Il modello originario rimane disponibile per i controlli globali.

- `topologyComplete` riguarda solo la completezza strutturale del servizio PROCESS, non la copertura di sicurezza.
- `paths[].feasibility` è `unknown`; non viene valutata la verità delle condizioni.
- `paths[].analysis` è nullo per i prefissi incompleti. Il candidato completo ha un payload SECURITY validato secondo lo schema esistente, le osservazioni, gli archi documentali e i problemi di accesso DATA nel profilo elementare già supportato.
- Gli ID delle evidenze sono locali al payload, da leggere insieme all'ID del percorso. Non si fondono i risultati né si deduce un giudizio di sicurezza globale.
- CORE §15.2 e PROCESS §9.2 separano Function e ProcessStep. `realizesFunction` non prova la conformità e non stabilisce dove, nel processo, si applichi un effetto funzionale. In questa fase non si trasferiscono gli effetti delle Function a uno Step. Le invocazioni rimangono fuori dal profilo (SE-03.5c); non si presume attesa bloccante o asincronia. L'analisi degli effetti funzionali lungo percorsi con invocazioni non è completata.
- SE-03.5 riguarda rami obbligatori non ordinati, condizioni di prosecuzione, composizione e cicli nei limiti del vocabolario esistente, non parallelismo temporale.
- La valutazione dei SecurityGoal (SE-04) e la classificazione delle diagnostiche (SE-05) sono differite. Nessun risultato vuoto equivale a sicurezza dimostrata.

## Architettura

Dependency Injection per materializzazione e comparatore, Adapter per la proiezione SECURITY, Facade `analyze_paths`; il servizio comune restituisce percorsi immutabili. Ogni invocazione dell'interprete costruisce un Dataset privato e un Registry separato. Non è stato modificato l'interprete lineare o il servizio PROCESS. La proiezione è un grafo di lavoro, non un nuovo modello ontologico; i risultati JSON sono nuovi oggetti, non snapshot immutabili. Nessuna ottimizzazione delle prestazioni.

## Esempio riproducibile

Da questa directory principale, con una cartella temporanea nuova:

```powershell
$trial = Join-Path $env:TEMP ("ddta-se034-" + [guid]::NewGuid().ToString("N"))
python .\integration\prepare.py $trial
python .\integration\run_se03.py $trial .\examples\paths\ISOLATED_ALTERNATIVES.ttl --process urn:ddta:se034:Process --knowledge .\examples\paths\ISOLATED_ALTERNATIVES_KNOWLEDGE.ttl
```

Il progetto ha due ReadStep alternativi con contenuti e Store distinti. La conoscenza sintetica dichiara un contributo ideale a Integrity per il tipo di Store. Il risultato JSON salvato contiene due percorsi, ciascuno con le evidenze contestuali del proprio Store/contenuto, senza mescolare i rami. Non dimostra l'integrità dei valori letti. Il catalogo è quello realmente eseguito.

`python integration/test_se034.py` verifica il caso, l'isolamento da funzioni globali, i prefissi incompleti, i rami con la stessa destinazione, gli archi e il determinismo.

## Verifica della consegna R1

105 test completati con successo (9 nuovi, 96 precedenti). La suite `test_stage041.py` è stata interrotta per timeout durante `test_independent_worker_engines`; il log parziale è incluso e la suite non è conteggiata come superata. La regressione completa VS Code non è stata eseguita. La baseline stabile e il catalogo restano invariati.
