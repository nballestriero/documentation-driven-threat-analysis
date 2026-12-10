# DDTA — Specifica del comparatore dei contratti di riferimento

## 1. Finalità e perimetro

Il comparatore valuta la documentazione di una funzione rispetto a contratti di riferimento pertinenti. È un servizio in sola lettura, indipendente dal dominio, dall’editor e dalla modalità di invocazione. Il [CORE](../../../ontologies/core/DDTA_CORE.md) definisce la semantica dei contratti; questo documento specifica il comportamento osservabile del software. La [guida di utilizzo](REFERENCE_CONTRACT_COMPARISON_USAGE.md) definisce l’invocazione e il formato dei risultati; la [guida interna](REFERENCE_CONTRACT_COMPARISON_INTERNALS.md) spiega l’implementazione. La [specifica diagnostica](../../diagnostic-tool/docs/DIAGNOSTIC_CLASSIFICATION.md) definisce il servizio comune di classificazione.

Il riferimento guida il progettista e non implica adozione. Il confronto non modifica RDF, non assegna automaticamente tipologie, non asserisce `owl:sameAs`, non valida l’intero modello con SHACL e non dimostra proprietà di sicurezza. L’assenza di diagnostiche non dimostra conformità universale.

### 1.1 Come leggere la specifica

Ogni regola descrive una proprietà del confronto, non un obbligo di adottare il riferimento. Gli esempi seguenti sono configurazioni RDF concettuali: i nomi sono abbreviazioni di IRI distinti, salvo quando lo stesso nome è esplicitamente riutilizzato. Le figure SVG sono schemi didattici autonomi, generati da ChatGPT e ispirati alla rappresentazione dei contratti: non sono proiezioni normative del Visualization Tool e non dipendono dalle sue regole grafiche. Per i comandi e un esempio eseguibile completo consultare la guida di utilizzo; per il codice consultare la guida interna.

Il caso ricorrente è una funzione che elabora una misura. Il riferimento può richiedere un valore e un parametro di calibrazione; il progetto può descrivere entrambi, ometterne uno o rappresentarli in modo diverso. Le tipologie negli esempi sono ipotetiche: il motore non contiene regole dedicate alla misurazione.

## 2. Modello di ingresso e risultato

Il grafo del progetto contiene la funzione, i suoi `hasFunctionType`, i contratti concreti `hasInputContract` e `hasOutputContract`. Il grafo della conoscenza contiene il vocabolario CORE, le tipologie specialistiche, le relazioni `specializesFunctionType`, `specializesContentType` e i riferimenti `hasReferenceInputContract` / `hasReferenceOutputContract`. Per gli elementi si usano `hasContractElement`, `hasSubContractElement`, `hasContentType`, `minOccurs`, `maxOccurs`. Il chiamante seleziona una funzione, la modalità, l’eventuale riferimento esplicito, un limite di ricerca e la politica diagnostica.

![Figura 1 — Flusso del confronto](figures/reference-contract-comparison/01-fonti-risultato.svg)

*Figura 1 — Flusso del confronto. Schema didattico generato da ChatGPT.*

I risultati comprendono riferimenti selezionati, stato del confronto, corrispondenze confermate e diagnostiche. `explore` e `explicit` condividono le condizioni di confronto: distinguono il contesto dell’invocazione, non l’adozione del riferimento.

### 2.1 Distinguere progetto e conoscenza (RC-API-01–07)

Nel grafo della conoscenza `Measurement` è un FunctionType con un riferimento di output contenente un elemento `ExpectedValue` tipizzato `Temperature`. Nel grafo del progetto `Measure` è una Function caratterizzata come `Measurement`, con un contratto di output contenente `Result`. I due elementi hanno IRI distinti. Se Result è tipizzato Pressure, il motore segnala la divergenza; se è tipizzato Temperature, può riconoscere una corrispondenza. Non modifica nessuno dei grafi e non copia il riferimento nel progetto. Una seconda funzione nello stesso grafo non viene analizzata dalla medesima chiamata.

![Figura 2 — Separazione delle fonti](figures/reference-contract-comparison/02-progetto-conoscenza.svg)

*Figura 2 — Separazione delle fonti. Schema didattico generato da ChatGPT.*

## 3. Selezione dei riferimenti e condizioni del confronto

Per ciascuna direzione si considerano i riferimenti associati ai tipi funzionali dichiarati e ai loro tipi generali, anche indiretti. Si preferisce il riferimento più specifico disponibile. Se due tipi non sono ordinabili per specializzazione, i loro riferimenti restano separati. Anche in presenza di specializzazioni cicliche non si impone un ordine arbitrario. Un riferimento esplicito seleziona l’IRI richiesto tra quelli disponibili, anche se generale. Non esiste composizione per delta. Più contratti per una direzione dove ne è previsto uno producono `INVALID-STRUCTURE`.

| Situazione | Stato del confronto | Situazione riconosciuta |
|---|---|---|
| Riferimento disponibile, contratto concreto assente | `available` | `REFERENCE-AVAILABLE` |
| Contratto concreto interamente non tipizzato | `not-adopted` | `CONTENT-TYPES-UNDOCUMENTED` |
| Tipi dichiarati, nessuna coppia compatibile | `no-evidence` | `NO-SEMANTIC-OVERLAP` |
| Struttura non rappresentabile | `unresolved` | `INVALID-STRUCTURE` |
| Informazioni sufficienti | `explored` / `compared` a confronto concluso | Valutazione delle corrispondenze |

`not-adopted` significa assenza di evidenza semantica, non dichiarazione di intenzione. Zero overlap è divergenza dal riferimento, non incompatibilità ontologica dimostrata. Se un riferimento esplicito non è selezionabile, il risultato contiene `REFERENCE-NOT-AVAILABLE`.

### 3.1 Esempi di selezione (RC-SEL-01–08)

Si considerino tre tipi funzionali con contratti integrali, non differenze da applicare a un genitore.

![Figura 3 — Gerarchia e riferimenti disponibili](figures/reference-contract-comparison/03-selezione.svg)

*Figura 3 — Gerarchia e riferimenti disponibili. Schema didattico generato da ChatGPT.*

| Funzione caratterizzata come | Input selezionato | Output selezionato |
|---|---|---|
| PrecisionMeasurement | Input di PrecisionMeasurement | Output di TemperatureMeasurement |
| TemperatureMeasurement | Input di TemperatureMeasurement | Output di TemperatureMeasurement |
| Measurement | Nessuno nell'esempio | Output di Measurement |

Il contratto più specifico disponibile è scelto separatamente per direzione. Se due tipi pertinenti non sono ordinabili mediante specializzazione, i loro riferimenti vengono esaminati separatamente. Una richiesta esplicita dell'IRI di un riferimento generale disponibile consente di confrontarlo; una richiesta di un riferimento estraneo produce REFERENCE-NOT-AVAILABLE.

### 3.2 Quando il confronto può essere eseguito (RC-ELIG-01–03)

Supponiamo che l'output atteso sia Temperature. La tabella distingue l'assenza del contratto dall'assenza di tipologie e da una caratterizzazione divergente.

| Output concreto | Stato | Interpretazione |
|---|---|---|
| Nessun contratto | available | Suggerire il riferimento disponibile |
| Contratto con Result senza ContentType | not-adopted | Suggerire caratterizzazioni; nessuna adozione implicita |
| Result tipizzato Pressure | no-evidence | Warning predefinito: nessuna coppia semanticamente compatibile |
| Result tipizzato Temperature | explored o compared | Eseguire il confronto secondo le regole successive |
| Struttura ciclica | unresolved | Non presentare una corrispondenza non verificabile |

![Figura 4 — Condizioni di accesso al confronto](figures/reference-contract-comparison/04-condizioni.svg)

*Figura 4 — Condizioni di accesso al confronto. Schema didattico generato da ChatGPT.*

Le modalità explore ed explicit non modificano queste condizioni. Il termine not-adopted è uno stato tecnico, non una conclusione sull'intenzione del progettista.

## 4. Corrispondenza semantica e strutturale

Un percorso è una sequenza di identificatori degli elementi dal primo elemento del contratto all’occorrenza esaminata; la radice contratto non è inclusa. Un individuo riusato in più posizioni produce più percorsi, mantenendo la stessa identità. Il grafo non è appiattito in un insieme di tipologie.

Una corrispondenza semantica richiede almeno una tipologia attesa dichiarata e che tutte le tipologie attese siano soddisfatte dalle tipologie concrete, direttamente oppure attraverso specializzazioni anche indirette. Un tipo concreto più specifico può soddisfare quello generale, non viceversa. Nomi e ordine non sono evidenze. Elementi non caratterizzati possono essere candidati strutturali, mai corrispondenze semantiche confermate.

Il confronto rispetta quattro regole: gli elementi possono restare senza corrispondenza; una stessa occorrenza concreta non può soddisfare due occorrenze attese nella stessa direzione; gli elementi devono occupare livelli strutturali equivalenti e appartenere a genitori corrispondenti; le identità condivise devono essere preservate nelle direzioni confrontabili dello stesso proprietario del riferimento. Le sezioni seguenti illustrano queste regole.

### 4.1 Tipologie e specializzazioni (RC-MATCH-01–03)

Se il riferimento richiede MeasurementValue e Temperature ne è una specializzazione, un elemento concreto Temperature soddisfa quella caratterizzazione. Il contrario non è dimostrato. Se il riferimento richiede contemporaneamente MeasurementValue e CalibratedValue, il concreto deve coprire entrambe le tipologie, direttamente o tramite specializzazione.

![Figura 5 — Specializzazione delle tipologie](figures/reference-contract-comparison/05-tipologie.svg)

*Figura 5 — Specializzazione delle tipologie. Schema didattico generato da ChatGPT.*

| Atteso | Dichiarato | Esito semantico |
|---|---|---|
| MeasurementValue | Temperature | Compatibile |
| Temperature | MeasurementValue | Non dimostrato |
| Temperature | Pressure | Non dimostrato |
| Temperature | Nessuna tipologia | Solo possibile candidato strutturale |

La presenza di un antenato comune non rende equivalenti Temperature e Pressure. Cambiare il nome di un individuo senza cambiare le relazioni non altera la compatibilità.

### 4.2 Occorrenze e regole di corrispondenza (RC-MATCH-04, RC-STRUCT-01)

Un'occorrenza è la posizione di un elemento in un contratto. Ad esempio `Packet/Value` è un percorso di due elementi, mentre `Value` direttamente nel contratto è un percorso di un elemento. Se lo stesso IRI Value compare sotto Packet e sotto Archive, esistono due percorsi ma una sola identità RDF.

![Figura 6 — Identità condivisa e due percorsi distinti](figures/reference-contract-comparison/06-occorrenze.svg)

*Figura 6 — Identità condivisa e due percorsi distinti. Schema didattico generato da ChatGPT.*

Una proposta di corrispondenza può lasciare elementi senza assegnazione. Questo consente di riconoscere le parti già documentate senza scartare tutto il contratto. Una stessa occorrenza concreta non può essere assegnata due volte nella stessa direzione di confronto.

![Figura 7 — Mapping parziale](figures/reference-contract-comparison/07-parziale.svg)

*Figura 7 — Mapping parziale. Schema didattico generato da ChatGPT.*

Se due elementi attesi distinti hanno entrambi un solo candidato concreto, non è ammesso assegnare entrambi a quel candidato. Le due assegnazioni alternative possono essere ambigue. La molteplicità dichiarata di un elemento non crea automaticamente ulteriori occorrenze RDF.

![Due elementi attesi non possono essere soddisfatti contemporaneamente dalla medesima occorrenza](figures/reference-contract-comparison/17-non-duplicazione.svg)

*Figura aggiuntiva — Divieto di doppia assegnazione. Schema didattico generato da ChatGPT.*

![Figura 8 — Conservazione della relazione genitore-figlio](figures/reference-contract-comparison/08-struttura-genitore.svg)

*Figura 8 — Conservazione della relazione genitore-figlio. Schema didattico generato da ChatGPT.*

Anche se Result e OtherResult hanno la stessa tipologia, soltanto il primo si trova sotto il genitore assegnato. La sola uguaglianza della profondità non basta.

### 4.3 Priorità delle evidenze e corrispondenze confermate (RC-MATCH-04–05)

Una corrispondenza sostenuta dalle tipologie documentate è più significativa di una semplice somiglianza strutturale. Per questo il confronto privilegia le assegnazioni che contengono il maggior numero di corrispondenze semanticamente compatibili. Soltanto a parità di tali corrispondenze considera quante altre posizioni possono essere associate come candidati strutturali.

| Possibile assegnazione | Corrispondenze semantiche | Candidati solo strutturali | Valutazione |
|---|---:|---:|---|
| A | 2 | 0 | Preferita a B |
| B | 1 | 2 | Minore evidenza semantica |
| C | 2 | 1 | Preferita ad A |

Questi numeri illustrano il criterio di preferenza, non costituiscono un indice di qualità o conformità del progetto. Quando più assegnazioni sono equivalenti secondo entrambi i criteri, nessuna viene scelta arbitrariamente. Si confermano soltanto le corrispondenze semantiche comuni a tutte le assegnazioni preferite. Il metodo di calcolo e la ricerca delle assegnazioni sono descritti nella guida [INTERNALS](REFERENCE_CONTRACT_COMPARISON_INTERNALS.md).

## 5. Cardinalità e differenze

I limiti documentati sono interi non negativi; un intervallo noto deve essere ordinato. Un limite assente è sconosciuto, non infinito. Per ogni corrispondenza semantica si confrontano separatamente minimo e massimo: il concreto è compatibile se il suo minimo non è inferiore al minimo atteso e il suo massimo non supera il massimo atteso, per i limiti noti. Un intervallo concreto più ristretto è ammesso. Una cardinalità è una molteplicità logica, non il numero di identificatori RDF.

Un elemento richiesto non assegnato viene segnalato se il genitore è supportato in tutte le assegnazioni preferite; l’assenza di un elemento facoltativo non produce `MISSING`. Se esiste contenuto compatibile in posizione strutturale diversa si emette `STRUCTURE-DIFFERENCE`, non una normale assenza. Un minimo non documentato può produrre `CARDINALITY-UNKNOWN`. Un elemento concreto non usato da alcuna assegnazione preferita è aggiuntivo, salvo candidati coinvolti in conflitti di identità riconosciuti. Un suggerimento per un candidato non tipizzato richiede supporto semantico nella stessa direzione in tutte le assegnazioni preferite.

### 5.1 Intervalli di cardinalità (RC-CARD-01–03)

Supponiamo che il riferimento preveda da uno a tre valori. Un progetto che ne prevede esattamente due soddisfa il riferimento: ogni quantità ammessa dal progetto è ammessa dal riferimento.

| Riferimento | Concreto | Esito |
|---|---|---|
| 1..3 | 2..2 | Incluso, nessuna divergenza di cardinalità |
| 1..3 | 0..3 | CARDINALITY sul minimo |
| 1..3 | 1..4 | CARDINALITY sul massimo |
| 1..3 | 1..non dichiarato | CARDINALITY-UNKNOWN sul massimo |
| 1..3 | 3..1 | INVALID-STRUCTURE, intervallo invertito |

![Figura 9 — Inclusione degli intervalli](figures/reference-contract-comparison/09-cardinalita.svg)

*Figura 9 — Inclusione degli intervalli. Schema didattico generato da ChatGPT.*

Un singolo ContractElement con minOccurs 1 e maxOccurs 3 descrive una molteplicità logica, non tre identificativi RDF. Il comparatore controlla i limiti delle corrispondenze confermate e non sostituisce la validazione generale di tutti gli individui del grafo.

### 5.2 Elementi mancanti, aggiuntivi e suggerimenti (RC-MATCH-06)

Si assuma un input atteso contenente Value (1..1), Calibration (1..1) e Note (0..1), e un input concreto con Result compatibile con Value e Extra di tipo estraneo. La presenza di Result rende il confronto semanticamente pertinente.

![Figura 10 — Elementi mancanti, facoltativi e aggiuntivi](figures/reference-contract-comparison/10-differenze.svg)

*Figura 10 — Elementi mancanti, facoltativi e aggiuntivi. Schema didattico generato da ChatGPT.*

Calibration manca, Note è facoltativa, Extra non è usato in alcuna assegnazione preferita. Per un output si usa ADDITIONAL-OUTPUT. Se il minimo di Calibration non è documentato, non si presume l'obbligatorietà: si produce CARDINALITY-UNKNOWN. Per un elemento annidato, la valutazione di assenza richiede che il genitore abbia un'assegnazione in tutte le assegnazioni preferite; non si genera una cascata di assenze per una struttura superiore non riconosciuta.

Se invece Extra non ha ContentType e viene assegnato univocamente a Calibration in tutte le assegnazioni preferite, mentre Result fornisce evidenza semantica nella stessa direzione in tutte le assegnazioni preferite, si può emettere CONTENT-TYPE-SUGGESTION. Il software non aggiunge il tipo nel grafo.

### 5.3 Divergenza strutturale (RC-STRUCT-02)

Si considerino Packet e Value con tipologie compatibili nei due grafi. Nel riferimento Value è un figlio di Packet; nel progetto Result è un elemento indipendente. Packet è riconosciuto, quindi il motore può evidenziare che il contenuto atteso si trova in posizione diversa.

![Figura 11 — Divergenza strutturale a genitore riconosciuto](figures/reference-contract-comparison/11-divergenza-strutturale.svg)

*Figura 11 — Divergenza strutturale a genitore riconosciuto. Schema didattico generato da ChatGPT.*

In questo caso si riconosce STRUCTURE-DIFFERENCE per Value, anche se facoltativo quando esiste contenuto compatibile altrove. Result può inoltre essere segnalato come aggiuntivo, con il percorso di riferimento associato alla divergenza strutturale. Non è una semplice assenza del contenuto.

## 6. Identità e ambiguità

La condivisione di un identificatore nel riferimento richiede coerenza nelle assegnazioni; due identità di riferimento differenti non possono essere associate alla stessa identità concreta. Se una stessa identità di riferimento ha candidati concreti distinti, localmente univoci e supportati nelle posizioni rilevanti, il comparatore emette `SHARED-IDENTITY-NOT-PRESERVED` per le occorrenze interessate. Non si presume che identificatori differenti implichino valori runtime differenti. Le ambiguità locali non giustificano da sole una diagnosi di conflitto di identità.

Se le assegnazioni preferite differiscono nella corrispondenza di una occorrenza, `AMBIGUOUS` conserva candidati, percorsi e l’eventuale alternativa senza assegnazione. Le corrispondenze non ambigue restano disponibili. Non si presume intercambiabilità.

### 6.1 Identità condivisa (RC-IDENT-01–02)

Una funzione di inoltro può avere lo stesso elemento logico in input e output. Se il riferimento usa lo stesso IRI ExpectedValue in entrambe le direzioni, il confronto deve preservare tale identità entro il gruppo dello stesso proprietario.

![Figura 12 — Identità preservata](figures/reference-contract-comparison/12-identita-preservata.svg)

*Figura 12 — Identità preservata. Schema didattico generato da ChatGPT.*

![Figura 13 — Identità non preservata](figures/reference-contract-comparison/13-identita-distinta.svg)

*Figura 13 — Identità non preservata. Schema didattico generato da ChatGPT.*

Quando ValueA e ValueB sono candidati semanticamente compatibili, localmente univoci e supportati nelle posizioni rilevanti, viene segnalato SHARED-IDENTITY-NOT-PRESERVED. La sola uguaglianza della tipologia non prova che i due valori a runtime siano uguali; IRI distinti non provano neppure che siano differenti. Il motore conserva le evidenze senza asserire owl:sameAs. Il vincolo inverso impedisce anche di assegnare due identità attese differenti alla stessa identità concreta.

### 6.2 Ambiguità e risultati parziali (RC-MATCH-05)

Si supponga che due elementi attesi A e B abbiano entrambi tipo Parameter e che due elementi concreti X e Y abbiano lo stesso tipo. Un terzo elemento Value corrisponde univocamente a Result.

![Figura 14 — Ambiguità parziale](figures/reference-contract-comparison/14-ambiguita.svg)

*Figura 14 — Ambiguità parziale. Schema didattico generato da ChatGPT.*

| Occorrenza attesa | Assegnazione A | Assegnazione B | Risultato |
|---|---|---|---|
| A | X | Y | AMBIGUOUS |
| B | Y | X | AMBIGUOUS |
| Value | Result | Result | Confermato |

Se A e B competono per un unico candidato, anche la possibilità di non assegnazione viene conservata (`unmatchedPossible`). Il motore non sceglie in base ai nomi o all'ordine. Caratterizzazioni più precise, strutture o identità condivise possono rendere univoca l'assegnazione, se effettivamente documentate. Non si presume che elementi ambigui siano intercambiabili.

## 7. Copertura tra riferimenti e limiti

Per ogni elemento aggiuntivo viene annotata la copertura dello stesso percorso concreto negli altri riferimenti selezionati della stessa direzione. La precedenza è `covered-elsewhere` (match confermato), `possibly-covered-elsewhere` (candidato utilizzato o conflitto identificato), `undetermined` (almeno un confronto non completato), `not-matched-in-selected-references` (nessuna copertura evidenziata). Sono riportati gli IRI dei riferimenti e dei proprietari. Nessuna fusione dei riferimenti e nessuna soppressione automatica del finding.

I cicli strutturali o l’eccesso di percorsi interrompono la rappresentazione. Il superamento dei limiti di elaborazione produce `MATCH-LIMIT` e stato `unresolved` per il gruppo interessato; non viene presentata come confermata una soluzione provvisoria. Il limite non garantisce un tempo massimo né un limite globale di memoria. I dettagli tecnici sono nella guida interna. Non è eseguito un reasoner OWL: il riconoscimento delle specializzazioni riguarda le due relazioni di specializzazione esplicitamente definite. Non si esegue un controllo generale di identità tra proprietari differenti né di incompatibilità OWL. Per la riproducibilità usare individui nominati; gli identificatori di blank node non sono stabili tra parsing distinti.

### 7.1 Copertura e ricerca incompleta (RC-COV-01, RC-LIMIT-01–02)

Una funzione può possedere due tipi funzionali incomparabili. Un elemento concreto Calibration può essere aggiuntivo rispetto al riferimento A e confermato rispetto al riferimento B, nella medesima direzione. Il finding di A rimane e riceve l'indicazione covered-elsewhere. Se B offre soltanto un candidato, l'indicazione è possibly-covered-elsewhere; se non è disponibile alcuna evidenza di copertura e B è irrisolto, è undetermined. Se i confronti sono completati senza evidenza di copertura, è not-matched-in-selected-references.

![Figura 15 — Copertura tra riferimenti senza fusione](figures/reference-contract-comparison/15-copertura.svg)

*Figura 15 — Copertura tra riferimenti senza fusione. Schema didattico generato da ChatGPT.*

Una struttura A → B → A non è rappresentabile come percorsi finiti senza ripetere un nodo. Viene segnalato INVALID-STRUCTURE. Una ricerca che eccede il limite non restituisce la migliore soluzione provvisoria: MATCH-LIMIT indica che non è stato possibile completare l'esplorazione. Aumentare il limite può consentire il completamento, ma non garantisce un tempo massimo di esecuzione.

## 8. Politiche diagnostiche

Le situazioni sono riconosciute prima di applicare la severità. Il catalogo è specifico del comparatore; il classificatore è una libreria indipendente. La politica predefinita `DDTA-DESIGN` è non bloccante per le divergenze; `DDTA-REVIEW` è un esempio di politica più restrittiva. YAML è la fonte eseguibile; le tabelle sono una rappresentazione verificata dai test. La mancata classificazione produce `error` con `classificationStatus: missing` e `configurationError` che indica il codice da aggiungere. Le evidenze restano inalterate. Una politica non valida o non leggibile è un errore di configurazione; una severità `error` non è una violazione SHACL e non determina automaticamente un codice di uscita di errore.

### 8.1 Esempio di classificazione (RC-DIAG-01)

Un output concreto Pressure rispetto a Temperature può produrre NO-SEMANTIC-OVERLAP. La politica DDTA-DESIGN lo classifica warning, quella DDTA-REVIEW error. Il codice della situazione, le tipologie dichiarate e il riferimento non cambiano. Se manca la voce corrispondente nella politica selezionata, il risultato conserva le evidenze ma assume error con configurationError che richiede di aggiungere la classificazione.

![Figura 16 — Separazione fra riconoscimento e severità](figures/reference-contract-comparison/16-politiche.svg)

*Figura 16 — Separazione fra riconoscimento e severità. Schema didattico generato da ChatGPT.*

Una severità error assegnata dal comparatore non equivale a un errore sintattico o a una violazione SHACL. Il chiamante decide come usare le diagnostiche.

### Diagnostic catalog and default/experimental policy

The YAML files are the executable source for severity assignments. This table is their human-readable mirror; a test checks that they agree.

| Code (DDTA-RC- prefix) | Recognition condition | DDTA-DESIGN | DDTA-REVIEW |
|---|---|---|---|
| REFERENCE-AVAILABLE | Concrete contract absent | hint | hint |
| REFERENCE-NOT-AVAILABLE | Explicit reference not selectable | information | information |
| CONTENT-TYPE-SUGGESTION | Untyped candidate supported by other semantic evidence | hint | hint |
| CONTENT-TYPES-UNDOCUMENTED | No concrete element has a content type | hint | warning |
| NO-SEMANTIC-OVERLAP | Declared types but no compatible pair | warning | error |
| CARDINALITY | Known concrete bound extends reference interval | warning | error |
| CARDINALITY-UNKNOWN | Unknown bound or requiredness | information | information |
| INVALID-STRUCTURE | Detected malformed contract structure or cardinality | warning | warning |
| MATCH-LIMIT | Search unresolved at limit | information | information |
| SHARED-IDENTITY-NOT-PRESERVED | Shared reference identity has distinct uniquely supported concrete candidates | warning | warning |
| STRUCTURE-DIFFERENCE | Compatible content at a different structural position | warning | warning |
| MISSING | Required element without supported match | warning | error |
| AMBIGUOUS | Multiple optimal mappings disagree | warning | warning |
| ADDITIONAL-INPUT | Input path unused by optimal mappings | warning | warning |
| ADDITIONAL-OUTPUT | Output path unused by optimal mappings | warning | warning |

### Matrice di tracciabilità

I requisiti seguenti identificano comportamenti osservabili e il punto di implementazione. I nomi delle funzioni sono relativi al package `ddta_ontology.contracts`, salvo adattatori espliciti. I test funzionali sono in `tests/test_reference_comparison.py` e `tests/test_diagnostic_policy.py`; i test dei componenti e di equivalenza sono in `tests/test_contract_components.py` e `tests/test_contract_regression.py`. I test sono una verifica riproducibile, non una dimostrazione di tutte le combinazioni possibili.

| ID | Requisito | Implementazione | Test |
|---|---|---|---|
| RC-API-01 | Interfaccia indipendente da file, CLI ed editor. | comparator.compare | test_exact_specialization_and_read_only |
| RC-API-02 | Grafo progetto e grafo conoscenza separati. | structure.ContractGraphs | test_exact_specialization_and_read_only |
| RC-API-03 | Nessuna modifica dei grafi sorgente. | comparator.compare; structure.ContractGraphs | test_exact_specialization_and_read_only |
| RC-API-04 | Gli adattatori invocano la API, senza duplicare la logica. | compare_reference_contracts.main | test_cli_yaml_repair_preserves_source_and_evidence |
| RC-API-05 | Una funzione per invocazione; orchestrazione multipla a carico del chiamante. | comparator.compare | test_single_function_scope |
| RC-API-06 | Risultato JSON strutturato, deterministico con identità nominate. | model.ComparisonResult; findings.FindingCollector | test_exact_specialization_and_read_only; test_baseline_equivalence |
| RC-API-07 | Nessuna conoscenza specialistica codificata nel comparatore. | comparator.compare; structure.ContractGraphs | test_new_domain_from_markdown |
| RC-SEL-01 | Usare FunctionType dichiarati nel progetto. | selection.select_jobs | test_most_specific |
| RC-SEL-02 | Considerare il tipo dichiarato e le sue generalizzazioni anche indirette. | structure.ancestors | test_exact_specialization_and_read_only; test_closure_cycle |
| RC-SEL-03 | Selezionare i riferimenti più specifici disponibili. | selection._less_specific | test_most_specific |
| RC-SEL-04 | Selezionare input/output indipendentemente. | selection.select_jobs | test_specific_selection_per_direction |
| RC-SEL-05 | Mantenere distinti proprietari incomparabili. | selection.select_jobs | test_incomparable_owners; test_reference_specific_coverage |
| RC-SEL-06 | Consentire selezione esplicita di un riferimento disponibile. | selection.select_jobs | test_most_specific; test_explicit_unknown_reference |
| RC-SEL-07 | Non asserire adozione o identità RDF. | findings.FindingCollector.add | test_interactive_diagnostics_are_conditional |
| RC-SEL-08 | Selezionare contratti integrali, senza fusione o ereditarietà. | selection.select_jobs | test_specific_selection_per_direction; test_incomparable_owners |
| RC-ELIG-01 | Contratto concreto assente: riferimento disponibile. | selection._eligible_job | test_no_contract |
| RC-ELIG-02 | Contratto privo di caratterizzazioni: suggerimento senza assegnazioni. | selection._eligible_job | test_untyped |
| RC-ELIG-03 | Tipologie dichiarate senza sovrapposizione: divergenza non prova di incompatibilità. | selection._eligible_job | test_no_semantic_overlap_distinct_from_untyped; test_real_yaml_references |
| RC-MATCH-01 | Nomi e ordine delle triple non costituiscono criteri semantici. | structure.objects; matching.build_problem | test_names_and_order_independent |
| RC-MATCH-02 | Tutte le tipologie attese devono essere soddisfatte dalle tipologie concrete. | structure.ContractGraphs.compatible | test_reverse_specialization; test_conjunctive_content_types |
| RC-MATCH-03 | Elementi non tipizzati possono essere candidati strutturali ma non match semantici. | matching.build_problem; evaluation._evaluate_occurrence | test_untyped |
| RC-MATCH-04 | Consentire corrispondenze parziali senza riuso della stessa occorrenza; priorità alle evidenze semantiche. | matching.optimal_mappings | test_optimal_search; test_identity_resolves_ambiguity |
| RC-MATCH-05 | Conservare corrispondenze comuni alle assegnazioni preferite e segnalare alternative ambigue. | evaluation._evaluate_occurrence | test_ambiguity; test_partial_ambiguity_and_resolution |
| RC-MATCH-06 | Elementi mancanti, aggiuntivi e suggerimenti dipendono da evidenze e percorsi. | evaluation.evaluate_group; evaluation._unmatched | test_missing_optional; test_additional_input; test_extra_output; test_untyped |
| RC-STRUCT-01 | Rappresentare occorrenze con percorsi e preservare il genitore. | structure.contract_paths; matching.optimal_mappings | test_nested; test_path_order |
| RC-STRUCT-02 | Contenuto compatibile in posizione diversa: differenza strutturale, non equivalenza. | evaluation._unmatched | test_structure_paths |
| RC-CARD-01 | Leggere limiti non negativi e validare intervalli confrontati. | cardinality.bound; cardinality.check_cardinality | test_bound_validation; test_unknown_and_wider |
| RC-CARD-02 | Limite assente sconosciuto; minimo zero facoltativo. | cardinality.bound; evaluation._unmatched | test_missing_optional; test_unknown_and_wider |
| RC-CARD-03 | Intervallo concreto incluso in quello di riferimento, per limiti noti. | cardinality.check_cardinality | test_interval_inclusion |
| RC-IDENT-01 | Preservare identità condivise entro lo stesso proprietario. | matching.optimal_mappings | test_shared_identity; test_identity_resolves_ambiguity |
| RC-IDENT-02 | Segnalare conflitti di identità solo con candidati locali univoci supportati. | evaluation.identity_conflicts | test_identity_conflict_paths |
| RC-COV-01 | Annotare copertura di elementi aggiuntivi rispetto ad altri riferimenti selezionati. | findings.annotate_coverage | test_reference_specific_coverage; test_unknown_other_reference_coverage |
| RC-LIMIT-01 | Interrompere rappresentazione in presenza di cicli o limite percorsi. | structure.contract_paths | test_bounded_and_cycle; test_path_order |
| RC-LIMIT-02 | Ricerca interrotta: esito unresolved, nessuna soluzione provvisoria presentata come confermata. | matching.optimal_mappings; comparator.compare | test_bounded_and_cycle; test_optimal_search |
| RC-DIAG-01 | Classificare dopo il riconoscimento con politica esterna, senza cambiare evidenze. | findings.FindingCollector; comparator.compare; diagnostic_policy.load_policy | test_default_and_alternative; test_cli_yaml_repair_preserves_source_and_evidence |

## 9. Confini operativi

Il comparatore riceve grafi in memoria. Non gestisce documenti non salvati, associazione delle entità RDF a posizioni testuali, cache incrementali, cancellazione o protocollo LSP. Il campo `location` è nullo; un adattatore esterno può associarlo a un intervallo sorgente. Le analisi di più funzioni e la gestione dell’editor sono responsabilità del chiamante. Le funzionalità indicate come escluse non sono prerequisiti per l’uso autonomo del comparatore.

## Evidenze semantiche per i consumatori

Il comparatore conserva `evidence` specialistico, `subject`, contesto, codice e classificazione; aggiunge `semanticEvidence` secondo lo standard comune del [Diagnostic Tool](../../diagnostic-tool/docs/DIAGNOSTIC_CLASSIFICATION.md). I record RDF sono costruiti quando sono riconosciute le situazioni, con ruolo `project` o `knowledge`. Per i limiti di cardinalità non validi si conservano le proprietà e i termini effettivamente osservati, anche multipli; per un intervallo invertito entrambi i limiti. Una divergenza di cardinalità indica il valore concreto come evidenza primaria e il valore del riferimento come contesto. Un elemento obbligatorio mancante indica il contenitore concreto possibile, non una tripla inesistente. Le informazioni sulla posizione del riferimento restano nelle evidenze specialistiche. La selezione, il matching, gli stati e la politica di severità non cambiano. Le posizioni testuali rimangono responsabilità del consumatore.
