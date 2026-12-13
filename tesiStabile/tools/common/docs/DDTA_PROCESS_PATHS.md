# DDTA — Process Path Analyzer (SE-03.3)

Stato: candidato, non installato nel repository stabile.

## Contratto operativo

`ddta_process_paths.enumerate_paths(graph, process)` riceve un grafo RDF di progetto (asserito o materializzato) e l'IRI del processo. Non carica documenti, non richiede SECURITY e non modifica il grafo. L'API restituisce dataclass immutabili `PathAnalysis`, `Path`, `Branch`. Il chiamante fornisce il grafo tramite i servizi comuni (Dependency Injection); il risultato è un Immutable Snapshot. Non è un motore autonomo né un adattatore DDTAEngine. La Facade di accesso dal contesto e l'integrazione con l'interprete SECURITY appartengono a SE-03.4.

## Semantica del profilo

Riferimenti: DDTA_PROCESS.md §§7.2–7.4, 9.2, PRC-CTRL-02/03/04, PRC-COMP-02. Si enumerano sequenze con ingresso esplicito, XOR e ricongiungimenti XOR. Le uscite TRUE/FALSE conservano criterio (se dichiarato), nodo, destinazione e polarità; l'eventuale `hasNextStep` inferito non duplica il ramo. Due polarità verso la stessa destinazione restano due alternative. XOR non qualificati conservano `UNQUALIFIED`, senza assumere polarità. Non si valuta la verità delle condizioni né si escludono combinazioni logicamente incompatibili: ogni percorso è candidato strutturale, non una traccia di esecuzione. Uno stesso criterio può essere valutato in stati diversi. Le precedenze non dimostrano trasferimento dei dati.

Il profilo conservativo richiede un solo ingresso esplicito e un `END_PROCESS` per ogni percorso completo. Una foglia non documentata è un prefisso incompleto. Ingressi multipli, WAIT ed END_BRANCH non sono ancora supportati; i cicli sono riassunti strutturalmente da SE-03.5d senza enumerare iterazioni illimitate. Le invocazioni ordinarie sono supportate strutturalmente da SE-03.5c, come precisato sotto. SE-03.5a estende il profilo ai gruppi isolati con completamento totale, come precisato sotto. Le anomalie di topologia sono esplicite; questo servizio non sostituisce la validazione PROCESS/SHACL. I membri non raggiunti sono segnalati. `complete` indica soltanto l'enumerazione del profilo strutturale, non la completezza del modello reale o la fattibilità delle condizioni. Non usare prefissi incompleti come esecuzioni complete. Identificativi deterministici SHA-256 includono processo, passi, scelte e stato; nessuna ottimizzazione delle prestazioni prevista ora.

## Livello di astrazione e analisi di sicurezza

La concorrenza logica di PROCESS indica partecipanti e condizioni di completamento, non parallelismo temporale. ALL/ANY/N-of-M specificano la prosecuzione logica, non il comportamento temporale dei partecipanti residui. Le invocazioni non implicano attesa bloccante o esecuzione asincrona. L'obiettivo successivo è analizzare linearizzazioni compatibili con le precedenze dichiarate, per evidenziare possibili lacune di sicurezza (ad esempio cifratura e trasmissione prive di ordine reciproco), non simulare thread o scheduling. La guida generale `DDTA_DOCUMENTATION_GUIDE.md` contiene l'esempio e i limiti interpretativi. La linearizzazione del profilo a completamento totale è implementata in SE-03.5a; la diagnostica di sicurezza dipendente dall’ordine non è ancora implementata.

## Esempio

```python
from ddta_process_paths import enumerate_paths

result = enumerate_paths(project_graph, process_iri)
for path in result.paths:
    print(path.id, path.steps, path.branches, path.status)
```

Due XOR binari consecutivi danno quattro percorsi candidati. Nella revisione SE-03.5a l’esempio originale PLATE_GATE_PROCESS_TEST.ttl supera il blocco OCR (due partecipanti, N_OF_M con N=M): quattro candidati terminano esplicitamente, due prefissi raggiungono un’invocazione non supportata. La topologia complessiva resta incompleta. Il test di regressione `integration/test_se033.py` è aggiornato a questa frontiera.

## Utilizzo da SECURITY — SE-03.4

L'adattatore `ddta_security.path_analysis.analyze_paths` consuma i risultati del servizio senza modificarne l'API. Il servizio comune non dipende da SECURITY. Ogni candidato completo riceve una proiezione privata e un'analisi locale separata; i prefissi incompleti non ricevono un payload di percorso. Le evidenze funzionali globali non vengono trasferite agli Step tramite `realizesFunction`. Si veda `integration/SE034_README.md` nel pacchetto candidato per il contratto operativo, l'esempio riproducibile e i limiti del profilo.

## SE-03.5a — Gruppi obbligatori non ordinati

PROCESS §7.2 dichiara i partecipanti con `hasParticipantStep`, il criterio di completamento con `completionCriterion` e la regola con `joinPolicy`. Per un blocco isolato con ALL o N_OF_M con N=M (anche ANY con un unico partecipante), si enumerano tutte le permutazioni dei partecipanti ordinari, seguite dalla prosecuzione dichiarata sul controllo. `Completion` è una dataclass immutabile che registra controllo, partecipanti, policy e criterio. Il campo `Path.completions` e il corrispondente JSON conservano queste informazioni; gli identificativi includono le dichiarazioni quando presenti, senza cambiare quelli dei percorsi precedenti privi di gruppi. Le condizioni di eleggibilità SUCCESS/TERMINATED sono richieste, non osservazioni di eventi. Le linearizzazioni sono ipotesi logiche a livello di Step, non interleaving di istruzioni o simulazioni temporali. Nessun arco RDF viene aggiunto; la proiezione SECURITY conserva la successione originaria dal controllo alla prosecuzione, senza creare archi fra partecipanti.

Il profilo è volutamente circoscritto: partecipanti ordinari appartenenti allo stesso processo, a un solo controllo, non ingressi indipendenti, senza collegamenti di successione propri, controlli annidati o invocazioni; un solo successore esplicito del blocco. `hasNextStep` indica successione diretta, non un generico vincolo di precedenza da usare arbitrariamente per ordinare membri del gruppo; `mustPrecede` riguarda Function, non Step. I modelli più complessi ricevono un prefisso incompleto. ANY con più membri e N_OF_M parziale sono estesi in SE-03.5b, nel medesimo profilo isolato. Non si presume cancellazione o esecuzione tardiva di membri residui. La complessità delle permutazioni non viene ottimizzata ora.

L’analisi SECURITY locale corrente riconosce le evidenze di entrambi gli accessi in ciascun ordine, ma non valuta ancora l’effetto dell’ordine su una protezione: non vengono inferiti handoff o attribuiti effetti funzionali. Il caso `examples/paths/UNORDERED_ALL.ttl` e il relativo JSON eseguito mostrano tale distinzione. La diagnostica cifratura/trasmissione resta un obiettivo successivo.


## SE-03.5b — Soglie minime di completamento

PROCESS §7.2 definisce `requiredCount` come minimo, non come numero esatto. Per M partecipanti, si enumerano tutte le permutazioni di sottoinsiemi di cardinalità da N a M (ANY equivale a minimo 1). Per tre membri e N=2 si ottengono 6 ordini di due membri e 6 ordini di tre. Sono ipotesi di eleggibilità al punto di prosecuzione, non osservazioni di esecuzione o di successo; `criterion` conserva SUCCESS o TERMINATED e `feasibility` resta unknown. `participants` conserva il gruppo originale, `minimum` la soglia effettiva, `eligible` il sottoinsieme ipotizzato idoneo e `undetermined` gli altri membri. L'ordine è in `steps`, non in `eligible`. Nessun membro residuo è dichiarato annullato, escluso dall'esecuzione, fallito o ancora in corso. Il modello non specifica quando siano valutati i criteri rispetto agli eventi reali.

Gli ID dei percorsi con soglia parziale includono soglia e ipotesi; gli ID dei profili a completamento totale e dei percorsi senza gruppi restano invariati. `topologyComplete` riguarda solo l'enumerazione strutturale del profilo, non la conoscenza completa degli effetti. Per le ipotesi con residui, l'adattatore produce `analysisScope: eligible-participants-and-continuation-only` e `residualParticipantState: unknown`. La proiezione privata conserva la prosecuzione documentata ma omette le dichiarazioni del gruppo parzialmente proiettato, evitando di reinterpretare la soglia su un gruppo ridotto. La definizione originale resta nel record `completions` e nel grafo originale. Nessun arco informativo inventato. Le evidenze locali non dimostrano l'assenza di effetti dei residui: non sono sufficienti per certificare un goal globale. Anche TERMINATED non implica SUCCESS. Restano esclusi partecipanti complessi, WAIT ed END_BRANCH; i cicli sono riassunti da SE-03.5d; le invocazioni ordinarie esterne ai gruppi sono trattate in SE-03.5c; nessuna simulazione temporale. Il caso `examples/paths/UNORDERED_ANY.ttl` e il JSON associato mostrano quattro ipotesi con due partecipanti.


## SE-03.5c — Composizione strutturale delle invocazioni

PROCESS §§9.1–9.2 distingue `invokesProcess` (richiamo previsto) da `hasSubProcess` (contenimento). Il richiamo non implica attesa del completamento, attivazione avvenuta o esecuzione asincrona. `enumerate_paths` mantiene la prosecuzione locale esplicita e registra `Path.invocations` (Step, Process invocato). Gli ID dei percorsi con richiami includono tali riferimenti; gli altri ID restano invariati. Il profilo ammette Step ordinari con un unico target Process tipizzato e IRI. I richiami su controlli o partecipanti complessi restano fuori dal profilo; target mancanti, non tipizzati o multipli non sono scelti arbitrariamente.

`enumerate_composition(graph, process)` restituisce `CompositionAnalysis`: `root`, `processes` (analisi locali immutabili), `calls` (caller, path, step, callee, recursive), `issues` e `complete`. Il servizio esplora soltanto i richiami incontrati nei candidati o prefissi locali, non il semplice contenimento. Ogni definizione raggiunta è analizzata una volta; più call site restano distinti. Non si appiattiscono i passi, non si combinano artificialmente i rami del chiamante con quelli del chiamato e non si introducono archi RDF. Un ciclo potenziale nel grafo di richiamo è segnalato senza espansione infinita: non dimostra ricorsione effettiva né un errore ontologico. Un callee senza ingresso rende incompleta la composizione ma non invalida la topologia locale del chiamante. `complete` non dimostra esecuzione o successo, né copertura degli effetti. I cicli di flusso ordinari sono riassunti in SE-03.5d, come descritto sotto.

Esempio `examples/paths/INVOKED_PROCESS.ttl`: il chiamante ha due candidati, TRUE e FALSE; solo TRUE richiama il callee, che ha una sequenza locale. Il JSON `INVOKED_PROCESS_RESULT.json` conserva le due analisi e un riferimento alla specifica alternativa. Nel modello originale delle targhe ci sono ora sei candidati locali; due richiamano PlateRetrainingProcess, privo di ingresso dichiarato. `PLATE_INVOCATION_RESULT.json` conserva il limite senza attribuire al retraining operazioni non documentate.

L'adattatore SECURITY mantiene soltanto la proiezione locale: espone i richiami e `invokedProcessEffects: unknown`, non importa i passi o gli effetti del chiamato. L'effetto ideale associato alla Function è atteso sul suo output al corretto completamento della funzione; non è attribuito a uno Step interno né a un richiamo semplicemente dichiarato. Il servizio comune resta indipendente da SECURITY. Un caso di studio progressivo, successivo al consolidamento PROCESS e alla valutazione funzionale dei SecurityGoal, servirà a verificare se e come integrare i due livelli senza ampliare implicitamente l'ontologia.

## SE-03.5d — Regioni cicliche e limiti dell'enumerazione

PROCESS §§1–2 distingue successione prevista da esecuzione avvenuta. `enumerate_paths` mantiene i candidati finiti e arresta ogni prefisso alla prima ripetizione di un nodo. Non si introduce un limite numerico di iterazioni, non si dimostra terminazione e non si valuta la verità delle condizioni. Il motivo storico `cycle-unsupported` significa che l'espansione delle iterazioni non è supportata, non che il ciclo sia illegale. `complete` resta falso quando si incontrano cicli.

`PathAnalysis.cycles` espone regioni immutabili `CycleRegion`, ottenute dalle componenti fortemente connesse (intersezione di raggiungibilità diretta e inversa) delle transizioni esplorate e accettate dal profilo corrente. `members` contiene i nodi di controllo reciprocamente raggiungibili, `entries`, `internal` ed `exits` le transizioni documentate, con `source`, `target`, `outcome` (ORDINARY, TRUE, FALSE, UNQUALIFIED) e `condition`; `contains_initial_step` indica un ingresso direttamente interno alla regione; `witness_paths` conserva gli ID dei prefissi che testimoniano il ritorno; `iteration_count` è unknown. Una regione può comprendere più cicli elementari. Non è un elenco esaustivo di cicli del grafo RDF arbitrario: le transizioni oltre costrutti non supportati non vengono esplorate. I membri di un gruppo isolato non sono archi di controllo; rimangono descritti nei record `completions` dei prefissi. Nessuna uscita rilevata nel profilo non significa necessariamente non terminazione reale.

Il caso `examples/paths/CONDITIONAL_CYCLE.ttl` produce un candidato A→B→C→Z, un prefisso A→B→C→B e una regione {B,C} con ingresso A→B, ripetizione TRUE C→B, uscita FALSE C→Z. Il JSON è generato con `run_process_composition.py`. Un candidato senza ripetizioni non rappresenta tutti i percorsi attraverso il ciclo. Il servizio non deduce disponibilità di dati, effetti funzionali o stati runtime. SECURITY espone il riepilogo quando presente, mantiene privo di payload il prefisso incompleto e non valuta il goal globale. La composizione di processi conserva separatamente i cicli locali e quelli del grafo di invocazione.

## Consolidamento del profilo

Si veda [DDTA_PROCESS_PATHS_CONSOLIDATION.md](DDTA_PROCESS_PATHS_CONSOLIDATION.md)
per la matrice specifica–codice–test e il contratto di riutilizzo. WAIT ed
END_BRANCH sono riconosciuti come limiti distinti; condizioni e metadati di
completamento fuori dai contesti supportati non sono ignorati. Il profilo
resta conservativo e non sostituisce la validazione SHACL. Il nome storico
`cycle-unsupported` è conservato per stabilità degli ID già distribuiti.

## Uso condizionale delle Function (FUNCTIONAL_PATHS_R1)

PROCESS §9.3 prevede la navigazione da uno Step al Process invocato e da
quest'ultimo alla Function realizzata. Il servizio comune espone
`resolve_function_uses(graph, path)` e `FunctionUse`: un record immutabile
per call site, con IRI dello Step, del Process, delle Function dichiarate e
stato `single`, `multiple`, `undeclared` o `invalid-target`. Usa i riferimenti
prodotti dall'enumeratore, non il contenimento strutturale. Più realizzazioni
possibili della stessa Function possono appartenere a rami diversi; più
Function associate a uno stesso Process sono mantenute senza dedurre il loro
ordine. `multiple` è una situazione ammessa da CORE (§14), non un errore
ontologico. L'API non cambia il risultato dell'enumeratore, non crea triple,
non valuta condizioni e non dipende da SECURITY. L'ordine di visita riguarda
le invocazioni, non il completamento delle Function.

```python
from ddta_process_paths import enumerate_paths, resolve_function_uses

for path in enumerate_paths(graph, process_iri).paths:
    for use in resolve_function_uses(graph, path):
        print(path.id, use.step, use.process, use.functions, use.status)
```

L'adattatore SECURITY aggiunge `functionalUse` ai record con invocazioni,
senza modificare l'analisi locale degli Step. `expectedEvidenceIds` punta
all'analisi globale, mentre l'eventuale `hypothesis` è un payload distinto
ottenuto rieseguendo le regole esistenti sulle sole Function selezionate e
sui loro collegamenti documentati, sotto premesse esplicite. La rimozione
riconosciuta globalmente può non essere riconosciuta in alcun ramo locale.
`invokedProcessEffects` resta unknown; non viene inferito lo stato runtime
in alcun passo. La composizione non è una concatenazione dei percorsi
interni dei callee. L'ipotesi composta è limitata a richiami diretti,
Function distinte e univoche, senza partecipanti residui o prefissi incompleti;
canali e Store non fanno parte di questo nuovo profilo funzionale. I tre
esempi `*FUNCTION_USE.ttl`, i JSON e `integration/FUNCTIONAL_PATHS_README.md`
documentano le prove e i limiti. Nessuna nuova proprietà OWL.
