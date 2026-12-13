# SE-04A — Valutazione di requisiti puntuali

Checkpoint di partenza: `28d7441` (Promotion R3). Candidato, non installazione
attiva nel Language Server. Nessuna modifica alle ontologie, al comparatore,
al servizio PROCESS, al catalogo delle evidenze, alle policy o allo schema JSON.

## Principio e origine

Il progettista dichiara `requiresGoal` su un'istanza. L'esperto dichiara i
contributi. Non si introduce una matrice classe × goal. Il motore usa il target,
l'identità del goal, le occorrenze documentate e la policy scelta.
Riferimenti: SEC-02/EXT-07, DDTA_SECURITY_ANALYSIS.md §§ Raccordo R3 e
Correzione Integration R2; review/security_review.py (active effects, local
context, aggregate scope); SEC-R2/R4/R5/R6 e le policy YAML già acquisite in SE-02.
Il vecchio proiettore è già consolidato in occurrences.py: non se ne crea un altro.

## API

`ddta_security.interpreter.analyze_goals(project, knowledge, snapshot, policy_id=...)`
(o `analyze(..., evaluate_goals=True)`) compone la stessa acquisizione,
materializzazione, comparazione e riconoscimento di SE-03 con GoalEvaluator.
`analyze()` senza opzione mantiene il profilo descrittivo per i chiamanti esistenti.
La stessa vista materializzata viene riutilizzata. `goalEvaluations` è validato
con lo schema esistente; i riferimenti puntano agli ID delle evidenze SE-03.

- I punti sono porte di input/output, transiti documentati, store con contenuto
  esplicito, risorse. Non si deducono requisiti sulle parti o sulle rappresentazioni
  derivate. Una dichiarazione senza punti supportati resta `notEvaluated`.
- Evidenza diretta e copertura derivata autorizzata dalle regole SEC-R6 rimangono
  distinte. La continuità è riconosciuta solo lungo un percorso informativo univoco
  con la stessa identità; non si inventa conservazione attraverso `isDerivedFrom`.
- La rimozione SEC-R5 resta disponibile con il suo ID e l'origine. Un output
  distinto prodotto dalla trasformazione inversa non eredita la protezione del
  suo input; non si cancella retroattivamente l'evidenza storica. Non si implementa
  un simulatore dello stato degli effetti a runtime.
- I contributi contestuali restano locali. La protezione del canale non diviene
  protezione intrinseca della rappresentazione, e viceversa. Per i Contract si
  conserva il binding locale di output completo e il profilo R3 di continuità
  di un Contract condiviso con un solo membro; gli altri casi aggregati di
  trasporto non coperti dal profilo sono indeterminati. Non si promuove una
  protezione di un elemento a protezione del Contract.
- La copertura stored è valutata tramite il contributo contestuale esplicito;
  senza contributo sufficiente il punto è `notEvaluated` (la continuità di una
  protezione intrinseca attraverso accessi DATA non è ancora qualificata).
- L'algoritmo applica anyOf di congiunzioni in `pointCriteria`, conserva tutti
  gli ID pertinenti e usa `outcomes` per aggregare. Un punto irrisolto impedisce
  una conferma globale; `contradicted` non è prodotto da questa tappa.
  Un'assenza di evidenza riconosciuta non dimostra vulnerabilità.

## Risultati attesi (verificati dai test nuovi)

| Modello | Transito standard | Transito dual | Requisito puntuale standard | Requisito puntuale dual |
|---|---|---|---|---|
| 01_PLAIN | notDemonstrated | notDemonstrated | notDemonstrated | notDemonstrated |
| 02_ENCRYPTED | covered | notDemonstrated | covered | partiallyCovered |
| 03_TUNNEL | covered | notDemonstrated | partiallyCovered | notDemonstrated |
| 04_BOTH | covered | covered | covered | covered |

Il requisito puntuale riguarda tutte le occorrenze del payload, non soltanto
il transito. Il risultato del solo transito è il punto `mode=transit`.

## Limiti e prossimi passi

SE-04A è una prima integrazione puntuale nel profilo documentato, non l'intero
SE-04. Le politiche dei requisiti associate ai pattern (SE-04B) e le valutazioni
nelle alternative PROCESS (SE-04C) non sono ancora attive; la CLI rifiuta la
combinazione delle opzioni `--process` e `--evaluate-goals`. Restano da qualificare
anche continuità aggregata più generale e accessi DATA, senza inventare proprietà
ontologiche. Diagnostiche e integrazione editor restano SE-05/07.

## Riproduzione

Eseguire `reproduce.py --repo-root ... --destination ... --run-tests` dal candidato.
Totale previsto: 207 test, 16 suite (191 precedenti + 16 nuove). Preparare poi
un workspace con `integration/prepare.py` e utilizzare `integration/run_se03.py`
con `--evaluate-goals` ed eventualmente `--policy DDTA-DUAL-TRANSIT-EXPERIMENTAL`.
