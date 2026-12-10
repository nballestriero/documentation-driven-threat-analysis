# DDTA — Architettura interna e algoritmi del comparatore dei contratti

## 1. Responsabilità e dipendenze

La [specifica funzionale](REFERENCE_CONTRACT_COMPARISON.md) definisce il comportamento osservabile; la [guida esterna](REFERENCE_CONTRACT_COMPARISON_USAGE.md) illustra l’API e i comandi. L’implementazione è in `ddta_ontology/contracts/`. L’accesso pubblico è `ddta_ontology.reference_comparison.compare`; la CLI è un adattatore. Il comparatore usa RDFLib e la libreria diagnostica. Nessun modulo importa Pattern Engine o l’editor. La scelta del catalogo e della politica predefinita avviene in `ddta_ontology/diagnostic_policy.py`, adattatore specifico; la classificazione è nella libreria `ddta_diagnostics`.

La seguente figura mostra il percorso temporale principale (non un grafo di importazioni).

![01-ordine-chiamate](figures/reference-contract-internals/01-ordine-chiamate.svg)

*Schema didattico statico, generato da ChatGPT.*


| Modulo | Responsabilità | Simboli principali |
|---|---|---|
| `comparator.py` | Orchestrazione di una funzione | `compare` |
| `model.py` | Modello dati e tipi di risultato | `Comparison`, `ComparisonResult`, `ComparisonJob`, `Coverage`, `Path`, `Mapping` |
| `structure.py` | Lettura RDF, chiusure, percorsi | `objects`, `ancestors`, `content_types`, `ContractGraphs.compatible`, `contract_paths` |
| `selection.py` | Riferimenti e condizioni di confronto | `select_jobs`, `_less_specific`, `_eligible_job` |
| `matching.py` | Candidati e ricerca ottima | `MatchingProblem`, `build_problem`, `optimal_mappings` |
| `cardinality.py` | Lettura e confronto dei limiti | `bound`, `check_cardinality` |
| `evaluation.py` | Interpretazione degli ottimi | `identity_conflicts`, `_evaluate_occurrence`, `_unmatched`, `evaluate_group` |
| `findings.py` | Situazioni, evidenze e copertura | `FindingCollector.add`, `annotate_coverage` |

## 2. Modello dati interno

`ContractGraphs` è un dataclass congelato contenente i due grafi; il wrapper non rende immutabili gli oggetti RDFLib, ma i metodi non scrivono triple. `Path` è una tupla di identificatori RDF, utilizzabile come chiave di dizionario. `Occurrence` è `(indice_job, path)`. `Mapping` associa occorrenze di riferimento a percorsi concreti. `ComparisonJob` raccoglie la voce di risultato e le liste dei percorsi. `Comparison` e `ComparisonResult` sono `TypedDict`: documentano la struttura serializzabile, non effettuano validazione runtime. `Coverage` separa l’insieme dei percorsi concreti usati dagli ottimi dalle corrispondenze confermate. `text_path` converte gli identificatori in stringhe per JSON, al confine tra rappresentazione RDF e risultato.

Per esempio, un contratto con un elemento composto `Envelope` e un figlio `Payload` ha percorsi `(Envelope,)` e `(Envelope, Payload)`. Due occorrenze di uno stesso individuo possono avere percorsi differenti; l’identità viene confrontata tramite l’ultimo identificatore, non il nome visualizzato.

## 3. Orchestrazione

`compare` convalida modalità e limite, carica la politica, crea il risultato e il `FindingCollector`, poi chiama `select_jobs`. Quest’ultimo inserisce le voci di confronto, anche se non eleggibili. I job eleggibili vengono raggruppati per IRI del proprietario di riferimento; per ciascun gruppo si costruisce un problema, si ricercano gli ottimi, si interpretano le assegnazioni. Infine si annota la copertura tra riferimenti e si classifica ciascun finding. Solo le strutture di risultato vengono mutate.

Il dettaglio delle chiamate e dei dati scambiati è riportato nella sezione 3.1.

### 3.1 Ordine delle chiamate, parametri e mutazioni

Il modulo pubblico `reference_comparison.py` riesporta la funzione `compare` definita in `contracts/comparator.py`: non introduce un secondo livello di esecuzione. La CLI `main()` è facoltativa; un chiamante Python può invocare direttamente `compare`. L'orchestratore richiama i moduli nell'ordine seguente; le chiamate dei singoli moduli ritornano al chiamante prima della fase successiva.

| Fase | Chiamante → funzione | Argomenti effettivi | Ritorno / effetto |
|---|---|---|---|
| 1 | CLI → `compare` | `project`, `knowledge`, `URIRef(options.function)`, `mode`, `reference`, `limit`, `policy` | `ComparisonResult` alla fine dell'esecuzione |
| 2 | `compare` → `load_policy` | `policy` (None di default) | dizionario Policy validato, con `id` e `version` |
| 3 | `compare` → `select_jobs` | `graphs, function, reference, limit, result["comparisons"], findings` | lista di `ComparisonJob`; popola comparisons e diagnostics |
| 4 | `compare` → `build_problem` | `graphs, group` | `MatchingProblem` |
| 5 | `compare` → `optimal_mappings` | `graphs, problem, limit` | lista di `Mapping` ottimi |
| 6 | `compare` → `evaluate_group` | `graphs, group, problem, solutions, mode, coverage, findings` | None; aggiorna entry, coverage e findings |
| 7 | `compare` → `annotate_coverage` | `result["diagnostics"], result["comparisons"], coverage` | None; completa evidenze aggiuntive |
| 8 | `compare` → `classify` | singolo finding, `selected_policy` | classifica il finding in place |
| 9 | `compare` → chiamante | — | result; la CLI lo serializza con `json.dumps` |

Le fasi 4–6 sono ripetute per ogni proprietario di riferimento eleggibile (ordinato per IRI). Un gruppo può comprendere input e output. La fase 7 viene eseguita solo dopo aver terminato tutti i gruppi, anche quando non ne esiste alcuno. Se la ricerca supera il limite, il gruppo viene marcato `unresolved`, si aggiunge `MATCH-LIMIT` e si passa al successivo senza interpretare risultati parziali.

### 3.2 Esecuzione guidata: dati di partenza

I file si trovano in `tools/ontology-tool/examples/contracts/`, relativamente alla radice del framework. Si utilizzano `knowledge.ttl` e `project_corrected.ttl`. La funzione selezionata è `urn:demo:Measure`; l'output atteso e quello concreto dichiarano entrambi `Temperature`, cardinalità 1..1.

![02-dati-contratti](figures/reference-contract-internals/02-dati-contratti.svg)

*Schema didattico statico, generato da ChatGPT.*

I frammenti Python che seguono rappresentano i valori effettivamente ottenuti eseguendo le funzioni della libreria sui due file. Non sono nuovi tipi di risultato pubblico. Le rappresentazioni sono riformattate per leggibilità; `URIRef` indica il tipo RDFLib.

```python
from rdflib import Graph, URIRef
from ddta_ontology.contracts.structure import ContractGraphs
from ddta_ontology.contracts.findings import FindingCollector
from ddta_ontology.contracts.selection import select_jobs
from ddta_ontology.contracts.matching import build_problem, optimal_mappings
from ddta_ontology.contracts.evaluation import evaluate_group

# Eseguire dalla cartella tools/ontology-tool, con i package installati.
k = Graph().parse("examples/contracts/knowledge.ttl", format="turtle")
p = Graph().parse("examples/contracts/project_corrected.ttl", format="turtle")
graphs = ContractGraphs(p, k)
function = URIRef("urn:demo:Measure")
comparisons, diagnostics = [], []
findings = FindingCollector(diagnostics)
jobs = select_jobs(graphs, function, None, 10000, comparisons, findings)
problem = build_problem(graphs, jobs)
solutions = optimal_mappings(graphs, problem, 10000)
coverage = {}
evaluate_group(graphs, jobs, problem, solutions, "explore", coverage, findings)
```

Questo frammento di studio ripercorre le chiamate interne nel caso di un solo proprietario. Non sostituisce l'API pubblica, non esegue il caricamento della politica o la classificazione finale e non va usato come interfaccia stabile di integrazione.

**Dopo `select_jobs`:**

```python
jobs = [ComparisonJob(
    entry={"direction": "output", "functionType": "urn:demo:Measurement",
           "reference": "urn:demo:Reference", "concrete": "urn:demo:Output",
           "matches": [], "status": "available"},
    reference_paths=[(URIRef("urn:demo:Expected"),)],
    concrete_paths=[(URIRef("urn:demo:Result"),)]
)]
```

`entry` è lo stesso dizionario già inserito in `comparisons`: non una copia. Quando il valutatore cambia `entry["status"]` il cambiamento è quindi visibile nel risultato. Il job è un dataclass congelato, ma le liste e il dizionario contenuti sono mutabili.

**Dopo `build_problem`:**

```python
items = [(0, (URIRef("urn:demo:Expected"),))]
candidates = {
    (0, (URIRef("urn:demo:Expected"),)): [(URIRef("urn:demo:Result"),)]
}
```

La chiave è `(indice_job, path)`: l'indice zero identifica il primo job del gruppo; la tupla di un solo elemento è il percorso di profondità 1. I candidati sono percorsi concreti, non solo nomi. Per una struttura annidata il percorso include i genitori.

**Dopo `optimal_mappings`:**

```python
solutions = [
    {(0, (URIRef("urn:demo:Expected"),)): (URIRef("urn:demo:Result"),)}
]
```

Il punteggio massimo è 2 (N=1); il ramo senza assegnazione ha punteggio 0. La lista contiene un solo ottimo.

**Dopo `evaluate_group`:**

```python
comparisons[0]["status"] == "explored"
comparisons[0]["matches"] == [{
    "referencePath": ["urn:demo:Expected"],
    "concretePath": ["urn:demo:Result"],
    "evidence": "compatibleContentType"
}]
coverage == {
    ("output", "urn:demo:Measurement", "urn:demo:Reference"): Coverage(
        used={(URIRef("urn:demo:Result"),)},
        confirmed={("urn:demo:Result",)}
    )
}
diagnostics == []
```

Le ultime espressioni descrivono i valori osservati, non assegnazioni da eseguire. `used` contiene percorsi RDF, mentre `confirmed` contiene tuple di stringhe. La chiave della copertura distingue direzione, proprietario e riferimento. La conversione a stringhe avviene per le evidenze serializzabili. Nessun finding deve essere classificato in questo caso. Il risultato pubblico completo è in `examples/contracts/project_corrected.json`.

### 3.3 Percorso alternativo: assenza di compatibilità

Sostituendo solo il file del progetto con `project.ttl`, il tipo concreto è `Pressure`. `select_jobs()` produce `jobs=[]`, `comparisons[0]["status"]="no-evidence"` e un finding `DDTA-RC-NO-SEMANTIC-OVERLAP` con evidence `{"referenceTypes": ["urn:demo:Temperature"], "concreteTypes": ["urn:demo:Pressure"]}`. Il finding non ha ancora severità. `compare` salta il ciclo sui gruppi, chiama `annotate_coverage` e `classify`; con la politica di default ottiene `severity="warning"`. Il JSON completo è in `examples/contracts/project.json`. Non viene invocata la ricerca ricorsiva.

## 4. Selezione e rappresentazione

`objects` legge gli oggetti RDF, elimina duplicati e ordina lessicalmente per rendere ripetibile la visita; l’ordine non decide le corrispondenze. `ancestors` usa un insieme `seen` e una pila `pending`: parte dal nodo stesso e visita le relazioni di specializzazione fino a esaurimento. La visita termina anche in presenza di cicli; il controllo non equivale a validare l’assenza di cicli nell’ontologia. `select_jobs` esegue separatamente input e output, forma la mappa proprietario → riferimenti e usa `_less_specific` per escludere un proprietario solo quando la specializzazione è stretta. Selezionare il riferimento non significa adottarlo.

`_eligible_job` gestisce contratto assente, errore strutturale, assenza di caratterizzazioni e zero overlap. `contract_paths` visita in profondità gli elementi con genitore prima dei figli. Il controllo del ciclo avviene sul percorso corrente, così il riuso dello stesso individuo in rami distinti non è erroneamente rifiutato. Il numero di percorsi è limitato. Per le coppie tipizzate, `ContractGraphs.compatible` calcola `required` e `closure`, quindi restituisce `bool(required and required <= closure)`. La direzione del confronto è deliberatamente asimmetrica.

## 5. Ricerca delle corrispondenze

`build_problem` costruisce una lista ordinata di occorrenze e un dizionario di candidati a pari profondità, filtrati per compatibilità semantica o assenza di tipizzazione su almeno un lato. L’algoritmo di ricerca non usa una corrispondenza greedy: una scelta locale può impedire il mapping globale corretto.

`optimal_mappings` usa una visita ricorsiva in profondità. `_SearchState` contiene numero di stati visitati, miglior punteggio e lista degli ottimi. La funzione locale `visit` riceve indice, mapping, mappa di identità diretta, mappa inversa e punteggio. Per ogni candidato controlla:

1. Il genitore del riferimento è assegnato al genitore concreto, se presente.
2. Una identità già assegnata conserva la stessa destinazione; la mappa inversa evita fusioni arbitrarie.
3. Il percorso concreto non è già usato per un’altra occorrenza nello stesso job.
4. Il ramo viene esplorato; al ritorno si rimuove l’assegnazione e si esplorano alternative, compresa l’assenza di assegnazione.

Il caso di due candidati equivalenti è illustrato nella sezione 5.1.

Il peso di un match semantico è `len(problem.items) + 1`; quello di un candidato strutturale è 1. Con N occorrenze, al massimo N candidati strutturali possono essere assegnati: un match tipizzato pesa quindi più di qualsiasi differenza di punteggio puramente strutturale. Questa implementazione realizza la priorità lessicografica richiesta. Se il punteggio supera il migliore, gli ottimi precedenti sono sostituiti; a parità si aggiunge una copia del mapping. Un limite esaurito solleva `OverflowError` o, per profondità Python, `RecursionError`: `compare` scarta il gruppo incompleto. La funzione locale è mantenuta perché implementa una sola visita ricorsiva e condivide esclusivamente lo stato di ricerca di quella chiamata; non usa variabili globali.

Esempio: riferimento A di tipo T, B di tipo U; concreto X e Z di tipo T, Y di tipo U. Gli ottimi associano A a X oppure Z, ma entrambi associano B a Y. Il valutatore conferma B→Y e segnala l’ambiguità per A. Il test `test_partial_ambiguity_and_resolution` esercita questo principio; `test_optimal_search` verifica direttamente gli ottimi e il limite.

### 5.1 Traccia di una ricerca ambigua

Partendo dall'esempio corretto, aggiungere a `Output` un secondo elemento `Alternative`, con lo stesso ContentType e cardinalità 1..1. L'esempio è eseguibile in memoria, senza modificare i file.

```python
from rdflib import Literal
from ddta_ontology.contracts.model import D
alt = URIRef("urn:demo:Alternative")
p.add((URIRef("urn:demo:Output"), D.hasContractElement, alt))
p.add((alt, D.hasContentType, URIRef("urn:demo:Temperature")))
p.add((alt, D.minOccurs, Literal(1)))
p.add((alt, D.maxOccurs, Literal(1)))
# Ripetere select_jobs con nuove liste comparisons, diagnostics,
# poi build_problem e optimal_mappings.
```

![03-ricerca-ambigua](figures/reference-contract-internals/03-ricerca-ambigua.svg)

*Schema didattico statico, generato da ChatGPT.*


| Visita | index | mapping (nomi locali per leggibilità) | score | Effetto |
|---|---:|---|---:|---|
| 1 | 0 | vuoto | 0 | prepara i rami |
| 2 | 1 | Expected → Alternative | 2 | best=2; salva copia |
| 3 | 1 | Expected → Result | 2 | best=2; aggiunge copia |
| 4 | 1 | vuoto | 0 | non conserva il mapping |

L'ordine `Alternative`, `Result` deriva dall'ordinamento lessicale dei percorsi, non dalla preferenza semantica. Ad ogni ritorno ricorsivo `del mapping[key]` ripristina lo stato del ramo. Le mappe `identity` e `reverse` sono copiate per ogni discesa; il punteggio è passato come intero. Lo stato condiviso `_SearchState` conserva contatore, migliore punteggio e soluzioni. Non c'è pruning basato sul punteggio: si esplorano i rami ammessi e quello senza assegnazione.

La lista effettiva contiene due mapping, ciascuno con la chiave `(0, (URIRef("urn:demo:Expected"),))`; uno vale `(URIRef("urn:demo:Alternative"),)`, l'altro `(URIRef("urn:demo:Result"),)`. `_evaluate_occurrence` raccoglie entrambe le scelte, produce `DDTA-RC-AMBIGUOUS` con `unmatchedPossible=false`, e lascia `matches=[]`. Nessun candidato è scartato come aggiuntivo perché entrambi sono in `used`.

## 6. Interpretazione e cardinalità

`identity_conflicts` costruisce una mappa dei candidati locali univoci compatibili con il genitore in tutti gli ottimi; raggruppa le occorrenze per identità di riferimento e registra quelle con destinazioni distinte. `_evaluate_occurrence` raccoglie l’insieme delle scelte negli ottimi. Se c’è un conflitto riconosciuto, produce la relativa evidenza. Altrimenti, più scelte generano `AMBIGUOUS`; una scelta nulla invoca `_unmatched`; una scelta comune tipizzata produce un `Match` e verifica i limiti; una scelta strutturale non tipizzata può produrre un suggerimento solo con supporto semantico nella stessa direzione. `evaluate_group` registra copertura e segnala percorsi aggiuntivi non usati.

`bound` esige un singolo letterale RDF `xsd:integer` o `xsd:nonNegativeInteger`, convertibile in intero non negativo; nessun valore restituisce `None`. `check_cardinality` verifica gli intervalli di entrambi gli elementi prima di emettere diagnosi. Per il minimo, `actual < expected` significa divergenza; per il massimo, `actual > expected`. Un limite assente genera `CARDINALITY-UNKNOWN`. `_unmatched` controlla il supporto del genitore, legge il minimo atteso e verifica se contenuto compatibile si trova in posizione diversa, prima di segnalare `MISSING`. Il limite zero consente assenza; non si confronta il numero degli individui RDF.

### 6.1 Traccia delle chiamate interne del valutatore

| Chiamata (nell'ordine) | Valore passato nell'esempio corretto | Risultato |
|---|---|---|
| `identity_conflicts(graphs, group, problem, solutions)` | unico job e unico ottimo | `local` contiene Expected→Result; `conflicts={}` |
| `_evaluate_occurrence(graphs, job, 0, ref, solutions, local, conflicts, used, findings)` | ref=(Expected,) | choices={(Result,)}; registra match |
| `check_cardinality(graphs, ref, concrete, entry, findings)` | (Expected,), (Result,) | verifica intervalli; nessun finding |
| `bound(graph, element, predicate)` | graph knowledge/project; elemento Expected/Result; minOccurs/maxOccurs | intero 1 per tutti i limiti |

`check_cardinality` legge prima entrambi gli intervalli completi per validarne l'ordine, quindi rilegge i limiti per confrontarli. Non restituisce un booleano: aggiunge eventuali findings e solleva `ValueError` per limiti non validi, intercettato dal valutatore. `evaluate_group` registra infine `Coverage` e percorre gli elementi concreti non utilizzati.

### 6.2 Una diagnostica attraversa i moduli

Ripartire dal progetto corretto, senza `Alternative`, e cambiare solo il massimo concreto:

```python
from rdflib import Literal
from ddta_ontology.contracts.model import D
p.set((URIRef("urn:demo:Result"), D.maxOccurs, Literal(2)))
```

![04-diagnostica-cardinalita](figures/reference-contract-internals/04-diagnostica-cardinalita.svg)

*Schema didattico statico, generato da ChatGPT.*


Il match rimane confermato. `check_cardinality` rileva il massimo 2 superiore al massimo atteso 1 e chiama `findings.add("CARDINALITY", concrete, context=entry, property=str(D.maxOccurs), reference=1, actual=2, referencePath=["urn:demo:Expected"], concretePath=["urn:demo:Result"])`. `FindingCollector.add` costruisce e aggiunge il finding non classificato. Il ritorno è il dizionario aggiunto; il chiamante non usa tale ritorno. Dopo `classify` la diagnostica contiene, tra gli altri, questi campi (estratto JSON effettivo):

```json
{
  "code": "DDTA-RC-CARDINALITY",
  "subject": "urn:demo:Result",
  "evidence": {
    "property": "https://w3id.org/ddta/core#maxOccurs",
    "reference": 1,
    "actual": 2,
    "referencePath": ["urn:demo:Expected"],
    "concretePath": ["urn:demo:Result"]
  },
  "policy": "DDTA-DESIGN",
  "severity": "warning",
  "classificationStatus": "classified"
}
```

La divergenza è riconosciuta dal comparatore; il livello è assegnato dalla libreria indipendente. La politica non cambia il match e non scrive triple.

## 7. Evidenze e classificazione

`FindingCollector.add` costruisce un dizionario con codice `DDTA-RC-*`, soggetto, messaggio, evidenze, contesto e metadati che distinguono divergenza da adozione. Non assegna severità. `annotate_coverage` percorre le altre voci selezionate della stessa direzione e aggiunge evidenze di copertura agli elementi aggiuntivi. Non elimina finding. Il comparatore invoca poi `ddta_diagnostics.classify(finding, selected_policy)` per ogni finding. L’adattatore `diagnostic_policy.load_policy` carica catalogo e default specifici e delega la validazione alla libreria. La [guida interna del classificatore](../../diagnostic-tool/docs/DIAGNOSTIC_CLASSIFICATION_INTERNALS.md) descrive tale algoritmo.

## 8. Complessità, invarianti e limiti

La visita delle specializzazioni usa un insieme dei nodi visitati. L’enumerazione dei percorsi può crescere con le occorrenze anche se gli individui sono pochi. Con N occorrenze e fino a C candidati per occorrenza, la ricerca esaustiva ha limite superiore combinatorio dell’ordine di `(C + 1)^N` prima del taglio; i vincoli riducono i rami effettivi. La memoria degli ottimi può crescere con il numero delle soluzioni conservate. Il limite degli stati non è una garanzia temporale e non sostituisce test di performance. Nessun matching cross-owner generale, ereditarietà di contratti, source mapping, cache o editor sono implementati internamente.

Invarianti per la manutenzione: grafi in sola lettura; separazione dei grafi; ordinamento per determinismo, non per scelta semantica; conservazione di tutti gli ottimi completati; nessun risultato parziale presentato come conclusivo; classificazione successiva e indipendente. Le funzioni interne non costituiscono API pubblica. L’API esistente e il JSON devono rimanere compatibili per i chiamanti.

## 9. Verifica e studio dei sorgenti

Per seguire una esecuzione partire da `compare_reference_contracts.py` (facoltativo), `reference_comparison.py` (riesportazione), `comparator.py`, poi seguire le chiamate nella tabella della sezione 3.1. Consultare `model.py` quando si incontra una struttura dati e `structure.py` quando si incontra una lettura RDF. Non confondere l’ordine di studio dei moduli con l’ordine di esecuzione. In VS Code usare Go to Definition sulle chiamate e consultare le docstring e i type hints. I commenti RC-* rimandano agli identificativi della specifica. La matrice collega ogni famiglia di requisiti alle funzioni e ai test. `test_contract_components.py` verifica le responsabilità separabili; `test_contract_regression.py` riproduce grafi e opzioni di un corpus congelato di 102 confronti e verifica l’intero JSON. Il corpus è un oracolo di regressione, non una dimostrazione che ogni comportamento sia semanticamente corretto; le asserzioni funzionali restano distinte. I test di integrazione del classificatore e gli esempi CLI verificano il confine pubblico. Consultare il README per l’installazione.

## Produzione delle evidenze semantiche

`contracts/evidence.py` serializza i termini RDFLib e costruisce record conformi al Diagnostic Tool. I punti di riconoscimento in `selection.py`, `evaluation.py`, `cardinality.py` e `comparator.py` forniscono le evidenze a `FindingCollector.add(semantic_evidence=...)`. `CardinalityError` è una sottoclasse di `ValueError`: conserva le asserzioni osservate prima che il chiamante trasformi l'eccezione in `INVALID-STRUCTURE`. `ContractStructureError` conserva l'arco osservato per un ciclo, ma non attribuisce una violazione a un arco per il solo superamento di un limite computazionale. I nodi radice tipizzati sono mantenuti nel `ComparisonJob` per localizzare gli archi dei percorsi senza inferire il tipo RDF da stringhe. L'algoritmo di matching non è modificato. La regressione sulle 102 coppie di grafi confronta esattamente tutti i campi legacy, valida separatamente i record additivi e verifica che le triple osservate appartengano al grafo indicato. I risultati CLI degli esempi includono il campo nuovo.
