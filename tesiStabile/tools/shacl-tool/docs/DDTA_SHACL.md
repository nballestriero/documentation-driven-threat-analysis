# DDTA — Standard di authoring e verifica SHACL

## 1. Finalità e architettura del sistema

### 1.1 Ruolo di SHACL in DDTA

SHACL esprime obblighi documentali espliciti, distinti dalla semantica OWL e dalla compatibilità con i contratti di riferimento. La fonte normativa dei controlli è la guida dell'ontologia che introduce il requisito, attraverso gli assiomi OWL e le dichiarazioni SHACL esplicite. Il tool è indipendente dall'editor e dai motori specialistici. Il generatore strutturale ricava obblighi documentali dagli assiomi OWL secondo una politica di trasformazione esplicita, distinta dalla semantica OWL. Il tool non modifica i documenti e non interpreta indiscriminatamente l'assenza di una dichiarazione come falsità.

Il profilo adotta [SHACL W3C 2017](https://www.w3.org/TR/shacl/) (Core e SPARQL) e aggiunge convenzioni DDTA verificabili. Un costrutto W3C lecito può non appartenere al profilo DDTA. La regola normativa, il controllo eseguibile, il risultato nativo e il finding non sono la stessa entità.

### 1.2 Componenti e separazione delle responsabilità

| Componente | Responsabilità |
|---|---|
| Extractor | Raccolta dei blocchi, modulo proprietario, sorgente, intervallo, contenuto, impronta. Nessuna decisione semantica. |
| Structural Generator | Trasformazioni dichiarative OWL → SHACL, identità stabili, provenienza e inventario della copertura. |
| Standard Validator | Parsing RDF, catalogo delle shape, verifiche DDTA, riferimenti, composizione e Meta-SHACL. |
| Rule Tester | Esecuzione di casi dichiarativi e confronto dei risultati RDF effettivi. |
| Motore di progetto | Esecuzione delle regole verificate sul grafo progettuale. |
| Servizio di integrazione | Semantic Evidence, Diagnostic Tool, localizzazione, report e authoring assistito. |

![Architettura e responsabilità dei componenti SHACL](figures/01_architettura.svg)

*Figura 1 — Architettura logica del sistema SHACL DDTA. Schema SVG generato da ChatGPT.*

Il sistema separa il controllo della conoscenza normativa dal controllo della documentazione progettuale. Il primo verifica che le regole siano utilizzabili; il secondo applica tali regole alle dichiarazioni del progettista. Un errore nella definizione di una shape non rappresenta una violazione del progetto.

### 1.3 Identificativi dei requisiti e delle diagnostiche

Le sezioni sono organizzate per argomento. I codici `SH-*` sono identificativi stabili di requisiti software e, quando associati a una non conformità automatica, codici diagnostici del verificatore. Servono per collegare specifica, implementazione, test e report; non sono identificativi delle shape ontologiche. Gli identificativi vengono riportati separatamente dai titoli. Un intervallo di identificativi indica un gruppo di requisiti, non una singola regola.

| Famiglia | Significato |
|---|---|
| `SH-EXT` / `SH-FORMAT` / `SH-TTL` | Estrazione, formato dei blocchi e validità Turtle |
| `SH-ID` / `SH-TYPE` / `SH-TARGET` / `SH-PATH` | Identità, tipo, applicabilità e percorso della shape |
| `SH-MSG` / `SH-SEV` | Messaggi e severità |
| `SH-SPARQL` / `SH-PROFILE` | Query e perimetro dei costrutti ammessi |
| `SH-REF` / `SH-META` | Riferimenti ontologici e conformità SHACL |
| `SH-OUT` / `SH-LOC` | Output, evidenze e localizzazione |
| `SH-TEST` | Prove dichiarative e copertura |

Ad esempio, `SH-ID-03` segnala che un controllo non è direttamente attribuibile a una sola famiglia di vincolo; `SH-MSG-01` segnala messaggi non conformi al requisito bilingue; `SH-SEV-01` segnala una severità non dichiarata secondo il profilo. L'IRI `urn:demo:IntegerDatatype`, invece, identifica un controllo sul progetto. La distinzione impedisce di confondere un errore nello standard di scrittura con una violazione del modello.

## 2. Authoring normativo

### 2.1 Sorgenti normative e riconoscimento dei blocchi

**Riferimenti ai requisiti:** SH-EXT-01, SH-EXT-02, SH-EXT-03, SH-FORMAT-01, SH-FORMAT-02.

La forma normativa è un fence Markdown top-level chiuso con info-string esatta `turtle ddta-shacl`. I prefissi sono dichiarati nel blocco; ciascun blocco è analizzabile autonomamente, senza dipendenze lessicali da altri blocchi. Gli IRI normativi sono assoluti dopo risoluzione di eventuali BASE espliciti. Gli esempi `turtle`, anche quelli che illustrano la sintassi mediante un fence esterno, non sono normativi. Non acquisire implicitamente gli esempi.

Il modulo proprietario viene dalla selezione esplicita delle sorgenti (`module=path`); non dal nome della classe target, dal prefisso usato o dal nome del file. La selezione può indicare più file per modulo o directory. Uno stesso file non può avere due proprietari in una selezione. Il servizio comune di risoluzione delle dipendenze fornisce questa selezione a partire da configurazione/importazioni e dipendenze; un prefisso Turtle non è una importazione OWL. L’estrattore non risolve autonomamente le importazioni e non scarica ontologie. La selezione di un solo modulo esclude tutti gli altri dall'acquisizione. Una regola PROCESS che controlla una classe CORE resta PROCESS. La migrazione di `yaml ontology-validation` è esplicita: il blocco viene raccolto e segnalato come legacy, mai compilato o scartato silenziosamente.

![Estrazione e provenienza dei blocchi](figures/02_estrazione.svg)

*Figura 2 — Estrazione delle dichiarazioni e selezione delle sorgenti. Schema SVG generato da ChatGPT.*

### 2.2 Identificazione dei controlli, target e proprietà

**Riferimenti ai requisiti:** SH-ID-01, SH-ID-02, SH-ID-03, SH-TYPE-01, SH-TARGET-01, SH-PATH-01.

Ogni controllo primario ha uno IRI stabile e una shape esplicitamente tipizzata (`sh:NodeShape` o `sh:PropertyShape`) direttamente targettizzata mediante i target standard (`targetClass`, `targetNode`, `targetSubjectsOf`, `targetObjectsOf`). Una PropertyShape ha un path. Identità del controllo = IRI completo della shape; non un frammento di messaggio, non il nome del modulo o la riga del documento. L'IRI può richiamare l'ID del requisito; il nome non costituisce un collegamento formale con un requisito distinto.

Una shape diagnostica diretta ha una sola famiglia di vincolo e un solo valore del parametro principale; più controlli sullo stesso path sono shape distinte. Una shape SPARQL ha una sola `sh:sparql`. La query può essere un nodo anonimo interno perché la shape identifica univocamente il controllo. Liste RDF, path e strutture ausiliarie anonime sono ammissibili. Il profilo non consente `sh:property` sulla shape diagnostica primaria: i controlli diretti vengono separati. Le composizioni interne restano soggette a Meta-SHACL e ai test; eventuali dettagli annidati vengono conservati nel report nativo. Non ridefinire una shape nominata in un altro blocco. La verifica intercetta duplicati tra blocchi; RDF non distingue una tripla identica ripetuta all'interno di un blocco. Un blocco senza controlli diretti è fuori dal profilo corrente (eventuali librerie di shape condivise richiedono estensione esplicita).

### 2.3 Messaggi diagnostici e severità originaria

**Riferimenti ai requisiti:** SH-MSG-01, SH-MSG-02, SH-SEV-01.

Ogni controllo ha esattamente un messaggio non vuoto `@it` e uno `@en`. Per SHACL Core i messaggi sono sulla shape; per SPARQL sulla risorsa `sh:sparql`, non duplicati sulla shape. Dichiarare una severità SHACL (`sh:Violation`, `sh:Warning`, `sh:Info`). L’adattatore conserva entrambe le lingue e la severità nativa; la politica DDTA classifica la situazione indipendentemente. Il testo non è l'identificativo del controllo. Il messaggio deve spiegare l'obbligo violato e, quando identificabili, le entità coinvolte; la chiarezza richiede revisione umana. Per SPARQL i template di messaggio W3C possono utilizzare variabili effettivamente restituite; i test verificano il messaggio finale in entrambe le lingue. La conservazione delle lingue è obbligatoria nell’output strutturato DDTA; il report nativo è conservato senza alterazioni. Vedere SH-MSG-03.

Esempio didattico su un vocabolario autonomo:

```turtle
@prefix demo: <urn:demo:> .
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .

demo:IntegerDatatype a sh:PropertyShape ;
    sh:targetClass demo:Measurement ;
    sh:path demo:amount ;
    sh:datatype xsd:integer ;
    sh:severity sh:Violation ;
    sh:message "La misura deve essere un intero."@it ;
    sh:message "The measurement must be an integer."@en .
```

### 2.4 Controlli SHACL-SPARQL e perimetro del profilo

**Riferimenti ai requisiti:** SH-SPARQL-01, SH-SPARQL-02, SH-PROFILE-01.

Preferire i vincoli Core quando espressivi. Le query SPARQL sono SELECT, proiettano esplicitamente `$this`, dichiarano i PREFIX inline; restituire `?path` e `?value` quando identificano correttamente la dichiarazione. Non richiedere path/value fittizi per violazioni strutturali o dati mancanti. Il profilo non include SERVICE, FROM, MINUS, VALUES, target custom, regole SHACL-AF, JS, import dinamici, ASK/custom constraint component o funzioni eseguibili esterne. La verifica statica del codice SPARQL copre la sintassi, la proiezione e alcune restrizioni strutturali, non dimostra l'intera conformità SHACL-SPARQL, la correttezza semantica o la terminazione. Eseguire esclusivamente sorgenti locali fidate. Le restrizioni non costituiscono una sandbox di sicurezza.

### 2.5 Conformità statica e coerenza ontologica

**Riferimenti ai requisiti:** SH-TTL-01, SH-TTL-02, SH-REF-01, SH-META-01.

1. Verificare sintassi Turtle e composizione, profilo, identità, messaggi, severità e target.
2. Verificare i riferimenti espliciti a classi e proprietà in un grafo di vocabolario fornito dall'esterno. Il controllo automatico corrente riguarda targetClass, class, targetSubjectsOf, targetObjectsOf, path IRI semplice, equals, disjoint, lessThan e lessThanOrEquals. Non dimostra la copertura di ogni IRI interno alle query o path complessi. I riferimenti non coperti richiedono test e revisione. Nessun vocabulario implicito.
3. Se i controlli precedenti non producono non conformità, utilizzare l'API pySHACL con `meta_shacl=True` su grafo dati vuoto; distinguere il controllo Meta-SHACL dall'eventuale esecuzione su target espliciti del grafo vuoto. Il risultato di conformità dei dati vuoti non certifica la regola. Gli errori globali di composizione non vengono attribuiti a un blocco arbitrario.

Stati: `passed`, `nonconformant`, `incomplete`. La modalità statica parziale o la mancanza di pySHACL o del vocabolario non certifica le regole. La conformità statica non sostituisce le prove dinamiche. Il codice non dichiara approvazione metodologica. Un insieme senza controlli è inventariabile ma non certificato come insieme di regole verificate.

## 3. Catalogo ed evidenze

### 3.1 Catalogazione e provenienza normativa

**Riferimenti ai requisiti:** SH-EXT-02, SH-OUT-01.

Ogni blocco conserva modulo, tipo di sorgente, percorso assoluto nel contesto di esecuzione, intervallo 1-based inclusivo (apertura e chiusura), prima riga del contenuto, info-string, contenuto normalizzato dal parser, SHA256 del contenuto, stato del fence. Il catalogo delle shape parseabili conserva IRI, riferimento al blocco, constraint family, target, path, messaggi, severità e query quando presenti. Le shape fuori standard non sono attive: sono materiale di audit. I blocchi malformati e legacy restano disponibili. Il riferimento a una regola è per IRI e intervallo del blocco, non una promessa di posizione del token esatto. Non ricavare il modulo dal namespace del target.

### 3.2 Risultati, evidenze e localizzazione

**Riferimenti ai requisiti:** SH-OUT-02, SH-LOC-01, SH-LOC-02, SH-LOC-03, SH-LOC-04, SH-LOC-05, SH-LOC-06.

Conservare il grafo `sh:ValidationReport` originale. I risultati primari devono essere riconducibili a una shape registrata. Raccogliere `sh:focusNode`, `sh:sourceShape`, `sh:sourceConstraintComponent`, `sh:resultSeverity`, `sh:resultMessage` (entrambe le lingue), `sh:resultPath` e `sh:value` quando presenti, e `sh:detail` nativo. I valori RDF mantengono distinzione IRI/blank node/letterale, datatype e lingua. Il report nativo non contiene le posizioni dei sorgenti.

Il contratto con Semantic Evidence prevede evidenze primarie e contestuali. La localizzazione usa l'identità RDF della tripla completa o dell'individuo, non una ricerca per stringa. Quando tutte le entità non sono localizzabili, è sufficiente ancorare la diagnostica a un'entità pertinente e indicare le altre entità realmente riconosciute nel messaggio e, se possibile, in forma strutturata. Non inventare triple, percorsi o posizioni. Le assenze si ancorano all'individuo. Un path complesso non è automaticamente una proprietà. La provenienza normativa e la provenienza documentale sono distinte. L’adattatore e il localizzatore appartengono al livello di integrazione, distinto dalla verifica delle regole.

### 3.3 Conservazione e normalizzazione dei messaggi bilingui

**Riferimenti ai requisiti:** SH-MSG-03.

Il report nativo è una fonte di evidenza, non un formato da correggere in-place. pySHACL 0.31.0 può perdere il tag di lingua dei messaggi SPARQL durante la formattazione. Il catalogo verificato è la fonte delle attribuzioni linguistiche. Per ogni risultato con due messaggi nativi non vuoti già marcati IT/EN, conservare direttamente i due testi (`native`). Solo per una shape SPARQL univocamente riconosciuta e con il corrispondente constraint component, due letterali senza lingua e senza datatype esplicito possono essere ricondotti ai messaggi normativi (`recovered-from-rule`) se coincidono esattamente e univocamente con i testi attesi dalle dichiarazioni della regola. Per template parametrizzati sono ammessi in questo meccanismo soltanto i binding disponibili nel risultato (`this`, `path`, `value`), univoci e sostituiti con la loro forma testuale; altre variabili richiedono un meccanismo di acquisizione verificabile. Non ricavare evidenze semantiche dal testo. Non tradurre, inventare messaggi assenti o inferire la lingua dalla sintassi o dall'ordine. Ambiguità, perdita del testo, tag misti e binding non disponibili fanno fallire la verifica. Il report dei casi conserva `messageModes` (conteggi delle modalità) accanto al report RDF nativo. Il confronto con le aspettative dichiarative resta esatto. La normalizzazione non rimuove il requisito dei messaggi normativi bilingui e non modifica il grafo SHACL né la libreria esterna.

## 4. Verifica dinamica mediante prove dichiarative

**Riferimenti ai requisiti:** SH-TEST-01–SH-TEST-05.

Per ogni controllo: almeno un caso che esercita il target senza violazione e un caso che esercita il target con violazione. Verificare con pySHACL reale, non confrontare il testo della console. Il formato JSON descritto nella guida USAGE include ID univoco del caso, IRI della regola, grafo dati Turtle, multinsieme dei risultati attesi. L'ordine non ha significato; molteplicità sì. Ogni risultato atteso dichiara focusNode, path, value, sourceShape, sourceConstraintComponent, severity, messaggi esatti IT/EN. I termini usano N3 senza prefissi (IRI completi; letterali con datatype/lingua); `null` significa assenza, non wildcard. Le aspettative sono confrontate per regola, mentre l'esecuzione usa il grafo composto per conservare la semantica. Il report nativo integrale è mantenuto per ogni caso, incluse altre violazioni. I test rifiutano risultati primari non attribuibili al catalogo, campi obbligatori mancanti e lingue non conservabili o non recuperabili secondo SH-MSG-03. Il profilo dei test non confronta in modo portabile gli identificativi blank node o i path complessi. Il confronto di tali strutture richiede un criterio di isomorfismo; non sono ammessi identificativi anonimi casuali nelle aspettative. Un caso senza risultati non dimostra automaticamente l'applicabilità: la fixture deve esercitare esplicitamente il target e questo va verificato in revisione. Il report di copertura conta i casi positivi e negativi riusciti; non è una misura esaustiva delle regole o dei progetti.

Il regime di esecuzione è grafo dati asserito + vocabolario esplicito, shapes graph separato, inference none, senza OWL imports, AF o JS. SHACL può riconoscere sottoclassi secondo la propria semantica; non si materializzano le inferenze di dominio/range per occultare obblighi documentali.

## 5. Verifica della conoscenza prima dell'editing

### 5.1 Controllo autonomo delle guide ontologiche

Il processo di qualificazione delle regole opera indipendentemente da VS Code. L'autore seleziona le guide e il vocabolario OWL corrispondente; l'estrattore restituisce tutti i blocchi pertinenti, anche quelli malformati. Il generatore strutturale acquisisce il vocabolario OWL e produce le shape derivabili secondo il profilo di trasformazione. Il validatore controlla sintassi, convenzioni DDTA, riferimenti e conformità SHACL per entrambe le origini. Il Rule Tester esegue i casi dichiarativi e verifica il report nativo e la proiezione strutturata. La verifica della conoscenza è distinta dall'esecuzione delle regole sul progetto.

![Verifica pre-editor](figures/03_pre_editor.svg)

*Figura 3 — Qualificazione delle regole prima dell'utilizzo nel servizio di authoring. Schema SVG generato da ChatGPT.*

L'audit produce un inventario e un report delle non conformità con riferimenti alle sorgenti. La CLI espone `extract`, `check` e `test`: il primo raccoglie, il secondo verifica staticamente, il terzo esegue anche le prove dichiarative. Un esito parziale non equivale a conformità. Un errore nelle guide viene associato al blocco o alla composizione delle shape; non viene attribuito a un individuo del progetto. Le regole fuori standard, non verificate o prive della copertura richiesta non costituiscono conoscenza qualificata. Il controllo automatico non sostituisce l'approvazione semantica da parte dell'autore dell'ontologia.

### 5.2 Preparazione della sessione di authoring

Il servizio di integrazione determina il perimetro della conoscenza a partire dalla configurazione del progetto e dalle importazioni ontologiche risolte. La chiusura delle dipendenze stabilisce i moduli attivi. Una dichiarazione `@prefix` non attiva un modulo; una regola appartiene al modulo che introduce il requisito, anche se controlla classi di un altro modulo. Le regole estranee al perimetro non vengono eseguite, anziché essere eseguite e filtrate a posteriori.

All'avvio del servizio normativo qualificato (vedere anche la modalità sperimentale del §9), il catalogo delle regole qualificate e il vocabolario coerente costituiscono la conoscenza attiva. Il controllo di validità è obbligatorio per l'attivazione; i risultati delle prove dinamiche devono corrispondere al contenuto e al contesto verificati. Non è necessario ripetere l'intera suite ad ogni modifica del documento progettuale. La verifica preventiva da CLI e la verifica all'avvio condividono il medesimo standard. L'assenza di una conoscenza valida impedisce l'attivazione del servizio SHACL e viene segnalata esplicitamente; i servizi indipendenti possono operare se i loro prerequisiti sono soddisfatti.

## 6. Collaborazione con l'ambiente di editing

### 6.1 Conoscenza attiva e ciclo di analisi

Il servizio di integrazione mantiene in memoria una vista coerente e versionata del vocabolario e del catalogo verificato. Il motore SHACL riceve il grafo del progetto, le regole attive e il regime di esecuzione definito nella sezione 4. Il motore non interpreta la struttura dei file Markdown e non dipende dall'editor. L'indice del progetto gestisce i documenti aperti, anche non salvati, e le occorrenze RDF; le modifiche al progetto non richiedono la ricostruzione delle regole.

![Collaborazione durante editing](figures/04_editing.svg)

*Figura 4 — Flusso di validazione e assistenza all'editing alimentato dalla conoscenza attiva. Schema SVG generato da ChatGPT.*

Una modifica salvata a una sorgente normativa attiva, o una richiesta manuale di ricaricamento, avvia una nuova estrazione e verifica. Il servizio sostituisce la conoscenza attiva soltanto dopo la verifica della nuova composizione. Se la verifica fallisce, conserva l'ultima conoscenza valida, quando disponibile, indicandola esplicitamente come non aggiornata; la conserva solo per audit: dopo il fallimento il componente SHACL rimane inattivo fino a una nuova acquisizione valida. I risultati di analisi sono associati alla versione del progetto e della conoscenza, così da non pubblicare risultati obsoleti. Questi comportamenti sono responsabilità del servizio di integrazione, non dell'estrattore.

### 6.2 Diagnostica e assistenza preventiva

Il servizio di validazione restituisce risultati strutturati al Diagnostic Tool. La politica diagnostica determina la severità DDTA senza perdere la severità SHACL originaria. Il Semantic Source Locator risolve le evidenze rispetto alle occorrenze del documento, mentre il catalogo identifica la sorgente della regola. Per esempio, se `ex:Pressure` compare sia come oggetto di `hasContentType` sia come oggetto di `maxOccurs`, una violazione del datatype di `maxOccurs` interessa la seconda tripla, non tutte le occorrenze testuali di `ex:Pressure`. Quando una violazione coinvolge più individui, è sufficiente ancorarla a uno dei punti pertinenti e riportare nel messaggio le altre entità effettivamente individuate; le evidenze strutturate disponibili restano conservate.

![Localizzazione della diagnostica](figures/05_localizzazione.svg)

*Figura 5 — Collegamento tra risultato SHACL, provenienza normativa e posizione documentale. Schema SVG generato da ChatGPT.*

L'assistenza preventiva interroga invece le shape applicabili al contesto di editing mediante una Constraint Query API. Vincoli quali `sh:datatype`, `sh:class`, `sh:in`, `sh:minCount`, `sh:maxCount` e limiti numerici forniscono informazioni per suggerimenti e spiegazioni. L'applicabilità dipende dal target, dal path e dal contesto; un vincolo non si estende automaticamente a tutti gli usi della proprietà. Le query SPARQL arbitrarie non costituiscono automaticamente regole di completamento. Le informazioni non ricavabili in modo sicuro non vengono utilizzate per escludere suggerimenti.

### 6.3 Relazione con gli altri motori

Il controllo SHACL della validità documentale e il confronto Contracts con i contratti di riferimento sono indipendenti. Una proprietà con datatype errato può essere riconosciuta da SHACL anche in assenza di un contratto di riferimento; un ContentType formalmente valido ma incompatibile con un riferimento appartiene al confronto Contracts. L'integrazione conserva identità, provenienza, evidenze e classificazioni dei risultati di ciascun motore. Non è richiesto codice dedicato a ogni nuova regola conforme al profilo. Il Diagnostic Tool e il localizzatore sono servizi comuni e non duplicano la logica specialistica.

## 7. Perimetro delle responsabilità e criteri di verifica

La specifica descrive il comportamento del sistema e i contratti tra componenti. L'estrattore, il verificatore dello standard e il Rule Tester costituiscono la verifica autonoma della conoscenza; il motore di progetto, la gestione della conoscenza attiva, l'adattamento dei finding e l'assistenza all'editing costituiscono il livello di utilizzo della conoscenza. La conformità di ogni componente è valutata mediante i propri test, non desunta dalla descrizione architetturale.

La qualificazione richiede esiti positivi delle verifiche statiche, Meta-SHACL, riferimenti al vocabolario e prove dichiarative applicabili. La verifica dell'integrazione richiede prove di selezione dei moduli, ricaricamento, localizzazione delle evidenze, indipendenza dei motori e coerenza dei risultati rispetto alle versioni dei grafi. Un esito non eseguito o incompleto è distinto da un esito positivo. La guida [di utilizzo](DDTA_SHACL_USAGE.md) descrive le interfacce operative; la guida [interna](DDTA_SHACL_INTERNALS.md) descrive i componenti software e la tracciabilità delle prove.


## 8. Derivazione automatica dei vincoli strutturali

### 8.1 Principio di dichiarazione unica

La conoscenza espressa negli assiomi OWL costituisce la sorgente dei controlli strutturali. L'autore dell'ontologia non ripete tali dichiarazioni in blocchi SHACL. Il Structural Generator opera sul grafo OWL asserito, indipendentemente dal formato usato per scriverlo. Il profilo di trasformazione costituisce una politica documentale DDTA, non una traduzione logicamente equivalente dell'intero linguaggio OWL. Il controllo della documentazione richiede appartenenze dichiarate o riconducibili a specializzazioni; non materializza tipi dedotti da dominio e range.

![Acquisizione dei vincoli espliciti e generati](figures/06_structural_generator.svg)

*Figura 6 — Acquisizione dei vincoli strutturali e loro relazione con il motore SHACL. Schema SVG generato da ChatGPT.*

### 8.2 Profilo dichiarativo delle trasformazioni

Il file `standard/owl_to_shacl.yaml` contiene il profilo di versione 1. Ogni record contiene `id`, `match` (SPARQL SELECT) e `construct` (SPARQL CONSTRUCT). SELECT restituisce `?s`, `?p`, `?o`, che identificano una tripla realmente asserita, e gli eventuali binding aggiuntivi. CONSTRUCT riceve tali binding e `?shape`, un IRI riservato calcolato dall'interprete. Ogni corrispondenza genera un solo controllo diagnostico identificabile; possono essere presenti nodi ausiliari nominati. Il profilo ammette termini RDF nominati, letterali e nodi anonimi provenienti dai grafi sorgente canonizzati. Non ammette nodi anonimi creati dalle interrogazioni. I binding facoltativi `context_s`, `context_p`, `context_o` identificano congiuntamente una tripla ausiliaria asserita e univocamente attribuibile alla sua sorgente; se utilizzati, sono tutti obbligatori. Le espressioni non comprese nel profilo non sono approssimate. L'output non contiene blank node. Le query operano su grafi locali e non impiegano operazioni casuali, temporali o accessi esterni. Le dichiarazioni sono sorgenti normative fidate, non codice arbitrario proveniente dal progetto.

| Trasformazione | Costrutto sorgente | Controllo |
|---|---|---|
| TR-01 | ObjectProperty | `sh:nodeKind sh:BlankNodeOrIRI` |
| TR-02 | DatatypeProperty | `sh:nodeKind sh:Literal` |
| TR-03 | Dominio nominato | `sh:targetSubjectsOf`, `sh:class` sul soggetto |
| TR-04 | Range nominato di ObjectProperty | `sh:path`, `sh:class` |
| TR-05 | Range nominato di DatatypeProperty | `sh:path`, `sh:datatype` |
| TR-06 | Gerarchia delle classi | Contesto per `sh:class`, senza shape autonoma |
| TR-07 | Gerarchia delle proprietà | Espansione dei target dei controlli di dominio e range con percorso `rdfs:subPropertyOf*` |
| TR-08 | Incompatibilità tra due classi nominate (`owl:disjointWith`) | `sh:not` con shape ausiliaria `sh:class` |
| TR-09-2 | Dominio: unione anonima di due classi nominate | `sh:targetSubjectsOf`, `sh:or` sul soggetto |
| TR-10-2 | Range di ObjectProperty: unione anonima di due classi nominate | `sh:path`, `sh:or` sui valori |

TR-06 e TR-07 sono principi del profilo, non record separati. Domini o range multipli nominati costituiscono vincoli congiunti; una unione OWL non equivale a una pluralità di domini e non viene tradotta come congiunzione. Il generatore opera su proprietà esplicitamente tipizzate, incluse le sottoproprietà selezionate. Il vocabolario asserito deve includere le classi e proprietà necessarie. Il controllo `sh:datatype` verifica il datatype RDF richiesto; non converte stringhe, risorse o decimali in interi. Per le cardinalità numeriche DDTA adotta il datatype `xsd:integer` e un vincolo non negativo distinto. Un limite numerico non è deducibile dal solo datatype intero.

### 8.3 Identità, provenienza e copertura

L'IRI della shape deriva da modulo proprietario, identificativo della trasformazione e binding RDF ordinati. Prima della composizione, i nodi anonimi sono canonizzati separatamente per ogni grafo sorgente e qualificati mediante il modulo e il digest del grafo canonico. In questo modo le etichette anonime casuali del parser e le collisioni tra documenti non determinano l'identità delle shape. L'IRI dei controlli fondati su assiomi anonimi è stabile a parità di grafo e modulo, non necessariamente a seguito di una modifica della sorgente. La serializzazione Turtle usa statement ordinati con IRI espansi; grafi RDF isomorfi e profilo identico determinano gli stessi byte. Il report JSON include inoltre i percorsi delle sorgenti e risulta identico a parità di tali metadati. Il catalogo conserva modulo, documento OWL, tripla sorgente, binding, identificativo e digest della trasformazione, nonché l’eventuale tripla ausiliaria (`contextAxiom`) con la propria provenienza. Un input OWL privo di posizioni testuali produce `sourceRange: null`: il collegamento alla scheda Markdown richiede la mappa di provenienza dell'Ontology Tool, non una posizione inventata. La proprietà applicata può appartenere a un modulo differente da quello che dichiara il vincolo ereditato; il catalogo conserva i binding per distinguerli. La selezione delle dipendenze avviene prima della generazione.

L'inventario distingue le seguenti categorie.

| Stato | Significato |
|---|---|
| `transformed` | Assioma sorgente di almeno una shape generata |
| `hierarchy-context` | Gerarchia di classi o proprietà che costituisce il contesto di specializzazione |
| `structural-component` | Tripla ausiliaria effettivamente acquisita da una trasformazione (per esempio `owl:unionOf`) |
| `inference-context` | Catena di proprietà o dichiarazione di simmetria; la relazione derivabile non deve essere ripetuta nel documento |
| `explicit-dependency-selection` | Dichiarazione di importazione; la selezione delle dipendenze è esterna al generatore |
| `not-translated` | Dichiarazione inventariata non coperta dal profilo |

`inventory-covered` indica che l'inventario non contiene elementi `not-translated`; non dimostra copertura semantica completa di OWL, né conformità di un progetto. Le liste RDF costituiscono la struttura delle espressioni e non sono conteggiate come vincoli indipendenti. I vincoli espliciti restano disponibili anche quando la copertura automatica è parziale. Le espressioni e le restrizioni non comprese nel profilo non sono sostituite con controlli arbitrari. Catene e simmetrie sono conservate nel contesto semantico, senza generare obblighi di duplicazione delle triple inferibili. L'esito del profilo SHACL generato è separato dalla copertura della traduzione e dall'esito delle prove dinamiche.

### 8.4 Estensione e verifica

Il compilatore esegue le query dichiarate senza distinguere i domini ontologici o introdurre rami Python per gli ID delle trasformazioni. Una nuova trasformazione esprimibile attraverso il contratto SELECT/CONSTRUCT si aggiunge al file YAML; la verifica di estendibilità confronta gli hash dei sorgenti Python prima e dopo l'estensione. Le trasformazioni sono sottoposte al validatore comune e a prove dinamiche su grafi validi e non validi. L'adozione di un nuovo costrutto può richiedere un ampliamento del contratto generale, non codice specialistico per una singola ontologia.

| Requisiti | Criteri di verifica |
|---|---|
| GEN-01, GEN-02, GEN-03 | Identità e serializzazione stabili, estensione dichiarativa, hash Python invariati |
| GEN-04, GEN-05 | Conformità al profilo e Meta-SHACL, riferimenti e catalogo di provenienza |
| GEN-06, GEN-07, GEN-09 | Inventario esplicito, generazione dei controlli supportati anche con copertura parziale |
| GEN-08 | Composizione dei blocchi generati ed espliciti attraverso il verificatore comune |
| GEN-10, GEN-11, GEN-12 | CLI autonoma, API Python, prove statiche e dinamiche |

Il Structural Generator non interagisce con VS Code. Il motore SHACL acquisisce i controlli verificati, indipendentemente dalla loro origine, e ne rende disponibili vincoli e risultati ai servizi DDTA. L'assistenza all'editing non duplica la logica di trasformazione.

### 8.5 Esempio integrativo — ereditarietà dei vincoli tra CORE e PROCESS

La specializzazione di una proprietà consente di riutilizzare i vincoli del modulo che la definisce senza duplicare la conoscenza nelle ontologie dipendenti. CORE dichiara dominio e range di `ddta:hasNextStep` come `ddta:ProcessStep`. PROCESS introduce due sottoproprietà, `process:hasTrueNextStep` e `process:hasFalseNextStep`.

Il seguente frammento Turtle isola gli assiomi rilevanti (non rappresenta le dichiarazioni complete delle proprietà).

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix process: <https://w3id.org/ddta/process#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

ddta:hasNextStep a owl:ObjectProperty ;
    rdfs:domain ddta:ProcessStep ;
    rdfs:range ddta:ProcessStep .

process:hasTrueNextStep a owl:ObjectProperty ;
    rdfs:subPropertyOf ddta:hasNextStep .

process:hasFalseNextStep a owl:ObjectProperty ;
    rdfs:subPropertyOf ddta:hasNextStep .
```

![Ereditarietà dei vincoli tra CORE e PROCESS](figures/07_inherited_constraints.svg)

*Figura 7 — Derivazione dei controlli di dominio e range per le sottoproprietà PROCESS a partire dagli assiomi CORE. Schema SVG generato da ChatGPT.*

Le trasformazioni TR-03 e TR-04 attraversano la gerarchia `rdfs:subPropertyOf*`. Il catalogo distingue l'assioma sorgente (`axiom`) dalla proprietà effettivamente controllata (`bindings.property`). In questo modo il modulo proprietario del vincolo rimane CORE anche quando il controllo si applica a una proprietà PROCESS. Il controllo è generato soltanto nel perimetro in cui la sottoproprietà è disponibile.

| Assioma sorgente | Proprietà controllata | Trasformazione | Vincolo |
|---|---|---|---|
| `hasNextStep rdfs:domain ProcessStep` | `hasTrueNextStep` | TR-03 | Classe del soggetto |
| `hasNextStep rdfs:range ProcessStep` | `hasTrueNextStep` | TR-04 | Classe dell'oggetto |
| `hasNextStep rdfs:domain ProcessStep` | `hasFalseNextStep` | TR-03 | Classe del soggetto |
| `hasNextStep rdfs:range ProcessStep` | `hasFalseNextStep` | TR-04 | Classe dell'oggetto |

Le dichiarazioni di dominio o range proprie delle sottoproprietà rimangono applicabili in aggiunta ai vincoli ereditati. Ad esempio, il dominio diretto `process:ControlNode` di `hasTrueNextStep` non viene sostituito dal dominio ereditato `ddta:ProcessStep`.

La verifica sperimentale del 10 dicembre 2026, effettuata con Python 3.14.3, RDFLib 7.6.0 e pySHACL 0.31.0 sul profilo comprendente TR-01–TR-08, restituisce i seguenti conteggi:

| Moduli selezionati | Shape attribuite a CORE | Shape attribuite a PROCESS | Totale |
|---|---:|---:|---:|
| CORE | 101 | 0 | 101 |
| CORE, PROCESS, CRYPTOGRAPHY | 105 | 84 | 189 |

Le quattro shape CORE aggiuntive sono identificabili nel catalogo della generazione combinata tramite TR-03 e TR-04, l'assioma `hasNextStep` e i binding delle due sottoproprietà. La generazione combinata supera il controllo statico, Meta-SHACL e il controllo del vocabolario. Il conteggio documenta la derivazione e la conformità delle shape, non una validazione completa di un progetto. Le prove dinamiche generali del generatore sono verificate separatamente.


### 8.6 Unioni di classi: trasformazioni di arità fissa

La presenza di più assiomi `rdfs:domain` (o `rdfs:range`) richiede il soddisfacimento congiunto dei vincoli. Un singolo assioma che usa `owl:unionOf` richiede invece l'appartenenza ad almeno una delle classi dell'unione. Separare le alternative in più shape diagnostiche autonome trasformerebbe impropriamente una disgiunzione in una congiunzione.

TR-09-2 e TR-10-2 riconoscono espressioni anonime con una lista RDF ben formata di esattamente due classi nominate. Le query SELECT verificano le due celle `rdf:first`/`rdf:rest`, la chiusura con `rdf:nil`, l'univocità dei collegamenti e la natura nominata dei membri. La CONSTRUCT genera un'unica shape diagnostica `sh:or` e due shape ausiliarie, con celle RDF e IRI ausiliari derivati dall'IRI della shape principale. Il controllo si applica anche alle sottoproprietà selezionate. Gli assiomi diretti delle sottoproprietà si aggiungono al vincolo ereditato.

![Unione di classi e controllo disgiuntivo](figures/08_binary_union.svg)

*Figura 8 — Trasformazione di una unione binaria in un unico controllo diagnostico disgiuntivo. Schema SVG generato da ChatGPT.*

**Esempio CORE: `stores`.** Il range consente la memorizzazione di uno Store o di uno StoredContent. La dichiarazione sorgente è:

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix owl: <http://www.w3.org/2002/07/owl#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

ddta:stores a owl:ObjectProperty ;
    rdfs:domain ddta:Store ;
    rdfs:range [ a owl:Class ;
        owl:unionOf (ddta:Store ddta:StoredContent) ] .
```

La forma leggibile del controllo di range derivato è la seguente. Per chiarezza gli IRI generati sono abbreviati in nomi simbolici e le liste Turtle sono mostrate in forma compatta; il grafo prodotto usa nodi ausiliari nominati e messaggi con IRI completi.

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix sh: <http://www.w3.org/ns/shacl#> .
@prefix ex: <urn:example:shape:> .

ex:StoresRange a sh:PropertyShape ;
    sh:targetSubjectsOf ddta:stores ;
    sh:path ddta:stores ;
    sh:or ( [ sh:class ddta:Store ]
            [ sh:class ddta:StoredContent ] ) ;
    sh:severity sh:Violation ;
    sh:message "Il valore deve essere uno Store o uno StoredContent."@it ;
    sh:message "The value must be a Store or a StoredContent."@en .
```

| Classe dichiarata per l'oggetto | Esito del controllo di range |
|---|---|
| Store | Conforme |
| StoredContent | Conforme |
| Specializzazione di Store | Conforme |
| Entrambe | Conforme al solo controllo OR; altri vincoli restano applicabili |
| Nessuna delle classi ammesse | Violazione |

Il controllo di dominio e quello sulla natura RDF dell'oggetto sono distinti e rimangono applicabili. La conformità alla sola unione non implica la conformità complessiva.

L'arità è definita nelle trasformazioni dichiarative, non nelle funzioni Python. Il profilo adottato comprende le unioni binarie. Una unione di lunghezza diversa o con membri anonimi non è approssimata; rimane esplicita nella copertura. Una trasformazione di arità tre costituisce una prova di estendibilità nella suite, non una regola attiva del profilo normativo. La suite confronta output su casi validi e non validi, specializzazioni, sottoproprietà e identificativi anonimi indipendenti. La definizione di ulteriori arità richiede solamente nuove dichiarazioni conformi al contratto SELECT/CONSTRUCT, con le relative prove.


## 9. Integrazione SHACL

La qualificazione del §5.2 resta obbligatoria per l’uso normativo consolidato. La modalità esplicita `candidate` permette esclusivamente prove di integrazione: verifica profilo, vocabolario e Meta-SHACL, senza attestare copertura dinamica completa. `qualified` richiede `cases`, esito positivo e copertura di ogni regola della composizione. Il motore non decide quali sorgenti usare; il KnowledgeService acquisisce mediante le API già esistenti.

| ID | Requisito | Verifica prevista |
|---|---|---|
| SH-INT-01 | Selezione esplicita dei moduli e delle guide, nessuna attivazione implicita | `test_shacl_integration` |
| SH-INT-02 | Composizione profilo, vocabolario, Meta-SHACL; qualificazione distinta | `test_shacl_integration`, `test_core_shacl_migration` |
| SH-INT-03 | Artefatto immutabile, revisione, trasporto v3 e isolamento degli errori | `test_shacl_integration` |
| SH-INT-04 | Adattatore DDTAEngine, esecuzione nativa condivisa, conoscenza normativa attiva e selezione dei target pertinenti, conservazione report | `test_projection`, `test_shacl_integration`, `test_shacl_reference_knowledge`, `test_shacl_scoped_runtime` |
| SH-INT-05 | Semantic Evidence: triple osservate o ancoraggi reali; nessun calcolo di coordinate; nessun binding inventato | `test_projection`, `test_shacl_integration`, `test_shacl_reference_knowledge` |
| SH-INT-06 | Classificazione esterna; severità nativa e identità regola conservate | `test_shacl_integration` |
| SH-INT-07 | Reload e invalidazione; errori SHACL non bloccano gli altri motori | `test_shacl_integration` |
| SH-INT-08 | Migrazione CORE senza modificare OWL, vincoli e severità | `test_core_shacl_migration` |

### Perimetro della validazione con conoscenza normativa (SH-INT-04/05)

Il modello asserito, il vocabolario OWL attivo e le asserzioni normative di riferimento attive sono ingressi distinti. Le asserzioni di riferimento sono disponibili al controllo nativo, anche per `sh:class`, vincoli annidati e query SHACL-SPARQL; non devono essere duplicate nel modello. Le fonti dei moduli inattivi non forniscono evidenza. Non si introduce inferenza di tipo dal range della stessa proprietà per soddisfare il suo vincolo.

La conoscenza di riferimento non trasforma gli individui estranei al progetto in nuovi target automatici. Per `sh:targetClass` possono contribuire i tipi normativi dei nodi descritti nel modello; i target per soggetto/oggetto di proprietà preservano le occorrenze RDF pertinenti, inclusi letterali e blank node. Restano validi i target già pertinenti al modello e al vocabolario OWL e i target espliciti `sh:targetNode`, anche se assenti. La restrizione dei target iniziali non filtra i valori raggiunti dai vincoli annidati. Un insieme vuoto di target non autorizza una validazione indiscriminata. Gli ingressi non vengono modificati.

Le regressioni WP02 verificano questo perimetro e la conservazione del report nativo; la qualificazione delle singole regole resta distinta. Vedere [collaudo WP02](../../vscode-tool/docs/DDTA_WP02_QUALIFICATION.md).

Il report conserva `nativeConforms`, `nativeReport`, `nativeTriples`, `ruleCatalog`, `projectionComplete` e gli eventuali `projectionErrors`. Una proiezione incompleta non è una conformità attestata. Il catalogo conserva la provenienza delle regole. Le politiche DDTA classificano i codici di esito per categoria nativa, non modificano la severità SHACL né la semantica; una politica per singola shape non è introdotta. L’ultima composizione valida resta disponibile nel servizio per audit, mai trasmessa come valida dopo un reload fallito.

CORE: separazione delle shape a vincolo primario unico e messaggi bilingui; 33 regole esplicite, 104 derivate dal profilo corrente. I vincoli espliciti preesistenti sono preservati per regressione, anche dove vi sono sovrapposizioni con quelli derivati; la rimozione richiede verifica semantica e revisione del principio di dichiarazione unica (§8.1). Non si presume la qualificazione completa del catalogo CORE: la modalità candidata non la sostituisce. Le guide degli altri moduli richiedono la propria verifica prima dell’attivazione. La Constraint Query API per editing preventivo e la localizzazione puntuale degli assiomi OWL generati non sono implementate da questa revisione.
