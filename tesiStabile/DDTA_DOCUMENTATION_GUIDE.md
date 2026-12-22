# DDTA — Guida di documentazione ed estensione delle ontologie

Le guide ontologiche costituiscono la sorgente completa della documentazione del linguaggio e sono utilizzabili autonomamente o in un'opera editoriale più ampia. Il Markdown è il documento sorgente; gli artefatti formali e le eventuali rappresentazioni editoriali sono prodotti a partire da esso, non mantenuti come definizioni indipendenti.

Le convenzioni editoriali trasversali, applicabili anche alle guide degli
strumenti e ai percorsi applicativi, sono definite nello [standard editoriale
della documentazione DDTA](DDTA_EDITORIAL_STANDARD.md). La presente guida
contiene le convenzioni specifiche per le ontologie e la loro estensione.

## Indice

- [Organizzazione comune](#organizzazione-comune)
- [Schede ontologiche](#schede-ontologiche)
- [Figure ed esempi](#figure-ed-esempi)
- [Dichiarazioni formali](#dichiarazioni-formali)
- [Riuso e integrazione editoriale](#riuso-e-integrazione-editoriale)
- [Metodologia di estensione](#metodologia-di-estensione)
- [Pattern e regole di analisi](#pattern-e-regole-di-analisi)
- [Risultati strutturati degli strumenti](#risultati-strutturati-degli-strumenti)
- [Semantica specialistica degli effetti di sicurezza](#semantica-specialistica-degli-effetti-di-sicurezza)
- [Procedura operativa](#procedura-operativa)
- [Verifica e criteri di accettazione](#verifica-e-criteri-di-accettazione)

## Organizzazione comune

La documentazione della distribuzione deve essere utilizzabile indipendentemente
dal nome della directory che la contiene, dal repository che la ospita e dalla
destinazione editoriale. I riferimenti a documenti e immagini sono relativi.
I comandi operativi identificano la radice della distribuzione e utilizzano
variabili per i percorsi dipendenti dall'ambiente. Configurazioni tecniche locali,
nomi di account e percorsi personali non appartengono agli esempi distribuiti.

Ogni guida di modulo adotta cinque parti, con un indice navigabile iniziale e collegamenti interni stabili:

| Parte | Responsabilità |
|---|---|
| I — Fondamenti e obiettivi | Ruolo del modulo, principi e dipendenze semantiche. |
| II — Definizione del vocabolario | Classi, proprietà e vincoli strutturali. |
| III — Caratterizzazione semantica ed estendibilità | Caratterizzazioni, specializzazioni e integrazione con altri moduli. |
| IV — Esempi integrativi | Applicazioni combinate, limiti interpretativi ed esempi di estensione. |
| V — Generazione ed interoperabilità | Estrazione, validazione, riproducibilità ed esportazione. |

Le sezioni possono variare per contenuto e numero. CORE, PROCESS e DATA sono moduli distinti del nucleo fondante; l’ordine didattico non costituisce una nuova dipendenza ontologica.

### Cartelle dei moduli specialistici e documentazione software

Le estensioni della conoscenza sono organizzate in cartelle dedicate sotto `ontologies/`. Una guida principale identifica il dominio e le dipendenze, con dichiarazioni normative conformi allo schema. Contratti di riferimento, regole di visualizzazione e pattern possono essere distribuiti in documenti o raccolte dedicate secondo le rispettive convenzioni; sono facoltativi quando non pertinenti. I nomi convenzionali migliorano la consultazione, mentre il modulo e i riferimenti semantici sono identificati dalle dichiarazioni formali. Le parti elaborate automaticamente rispettano schemi rigorosi; le spiegazioni e gli esempi conservano libertà espositiva all’interno della struttura comune. Una nuova cartella non richiede un motore dedicato.

La [guida allo sviluppo software](tools/DDTA_SOFTWARE_DEVELOPMENT.md) definisce le convenzioni comuni per i motori indipendenti, le interfacce pubbliche, la documentazione interna e i test. La documentazione software è distinta dalle dichiarazioni ontologiche.

## Schede ontologiche

La struttura comune delle schede, adottata nel CORE, comprende: identificazione, definizione e motivazione; relazioni e semantica; interrogazioni SPARQL pertinenti; vincoli di completezza e coerenza con Shape SHACL nativi; esempi illustrativi. Le dichiarazioni normative sono collocate accanto alla definizione cui appartengono. Le sottosezioni non pertinenti possono essere omesse. Le cardinalità documentali sono distinte dagli assiomi OWL e dai controlli implementati.

## Figure ed esempi

Gli esempi formalizzati come grafi RDF utilizzano Turtle autonomo e, quando rappresentati graficamente, Mermaid prodotto dal Visualization Tool secondo la guida grafica del modulo. Il diagramma generato non viene corretto manualmente. Le figure concettuali, architetturali o metodologiche possono utilizzare SVG statici in una cartella `figures/`, con riferimenti relativi, didascalia, attribuzione della fonte e indicazione esplicita della natura illustrativa. Le figure generate mediante IA devono recare in didascalia l'attribuzione al servizio e al modello effettivamente noto, con il fornitore e, quando disponibile, la data della generazione. Se il modello non è noto non attribuirgli un'identità presunta. Per figure preesistenti di origine non accertata, verificare la provenienza prima di attribuirle; non confondere le immagini illustrative con i Mermaid prodotti dal renderer deterministico. Non si introduce semantica RDF mediante una figura.

## Dichiarazioni formali

Il vocabolario OWL/RDF è dichiarato in blocchi `yaml ddta-ontology`; gli Shape normativi sono scritti in blocchi `turtle ddta-shacl`. Le query sono espresse in SPARQL nativo. Le convenzioni grafiche sono definite mediante le dichiarazioni della guida grafica. Le dichiarazioni normative sono esportate separatamente dagli esempi. Per ciascun controllo documentale devono essere definiti severità, grafi utilizzati e fase di validazione, inclusa la politica di inferenza. Le proposte non approvate e i registri di sviluppo rimangono fuori dalla specifica normativa; i limiti semantici del modello sono documentati.

## Riuso e integrazione editoriale

I documenti CORE, PROCESS e DATA sono predisposti come capitoli autonomi della definizione del linguaggio. L’indice locale resta utile nell’authoring; i riferimenti stabili e le didascalie consentono di ricomporre i capitoli e numerare sezioni, figure e tabelle nel documento complessivo. La conversione editoriale deve conservare il contenuto integrale, risolvere i riferimenti relativi, includere i grafici vettoriali e preservare i blocchi di codice e la distinzione tra esempi e dichiarazioni. Il formato finale dipende dal contesto editoriale di destinazione.

## Metodologia di estensione

### Obiettivo e separazione delle responsabilità

Il DDTA non richiede un vocabolario monolitico per rappresentare tutti i domini. Il nucleo fondante (CORE, PROCESS, DATA) fornisce le identità e le relazioni condivise; le ontologie specialistiche aggiungono conoscenza pertinente. Si distinguono il vocabolario generale, la conoscenza riutilizzabile del dominio e la documentazione concreta di un progetto. Un’identità RDF del progetto può essere caratterizzata da più moduli indipendenti. La selezione dei moduli sorgente è esplicita: una specializzazione dipende solo dalle definizioni che utilizza, non dall’intero insieme delle estensioni. Il progetto non deve diventare parte della definizione generale del dominio.

### Procedimento di progettazione

| Passaggio | Decisione da documentare | Risultato |
|---|---|---|
| 1. Perimetro | Quali domande deve poter rispondere il modello? Quali non risolve? | Casi positivi e negativi, limiti |
| 2. Riutilizzo | Quali entità, relazioni e vincoli esistono già? | Identità da conservare, dipendenze minime |
| 3. Estensione | Serve struttura, caratterizzazione, associazione semantica o solo ricerca? | Scelta motivata del costrutto |
| 4. Formalizzazione | Quali affermazioni sono normative e quali illustrative? | Markdown, YAML OWL, eventuale SHACL |
| 5. Conoscenza riutilizzabile | Quali riferimenti, inferenze o pattern hanno significato generale? | Specifiche distinte dalle istanze di progetto |
| 6. Utilizzo | Come il progettista dichiara le informazioni e interpreta i risultati? | Esempi autonomi e procedure riproducibili |
| 7. Verifica | Quali controlli possono fallire e perché? | Test, rapporti, limiti espliciti |

### Scelta del meccanismo

| Esigenza | Meccanismo | Motivazione / limite |
|---|---|---|
| Categoria con struttura o vincoli propri | `rdfs:subClassOf` | Conserva l’appartenenza alla categoria generale; non introdurre classi solo per moltiplicare etichette |
| Relazione più precisa | `rdfs:subPropertyOf` | Conserva il significato generale della relazione |
| Natura di un contenuto | `ddta:ContentType`, `ddta:hasContentType` | Individui riutilizzabili; caratterizzazioni multiple |
| Responsabilità di una funzione | `ddta:FunctionType`, `ddta:hasFunctionType` | Non cambia l’identità della funzione |
| Generalizzazione di tipi | `specializesFunctionType`, `specializesContentType` | Catene OWL generali; niente propagazione arbitraria ad altri oggetti |
| Associazione tra tipologie | Per esempio `isInverseFunctionOf` | Conoscenza sui tipi, non equivalenza delle funzioni concrete |
| Specifica funzionale riutilizzabile | Contratti di riferimento | Identità distinte dal progetto; confronto facoltativo |
| Obbligo documentale | SHACL | Esplicitare severità, grafi, inferenza; diverso dall’assioma OWL |
| Riconoscimento di configurazioni | SPARQL | Risultati documentali, senza nuove asserzioni automatiche |
| Rappresentazione | Guida grafica YAML | Solo convenzioni supportate dal renderer; nessuna semantica aggiunta dal disegno |

### Applicazione a PROCESS e DATA

Il procedimento è generale; non lo sono automaticamente tutte le proprietà. PROCESS riutilizza le identità `Process` e `ProcessStep` del CORE per esprimere struttura operativa; DATA specializza la descrizione di memorizzazione e accesso. Per un dominio futuro si può riutilizzare uno o più moduli, aggiungere una classe o una relazione solo se necessaria, oppure limitarsi a query e pattern. I contratti di riferimento attuali appartengono a FunctionType. Non sono stati definiti ProcessType, processi di riferimento o un algoritmo generale di confronto operativo: un eventuale meccanismo analogo richiederà scelte su struttura, alternative, parallelismo, identità, condizioni e criteri di corrispondenza. Non introdurre questi costrutti per semplice analogia.

### Conoscenza, inferenza e decisione

Le dichiarazioni di progetto sono la base dell’analisi. OWL permette derivazioni fondate sugli assiomi; SHACL verifica i vincoli nel grafo dichiarato secondo una politica esplicita; le query riconoscono strutture; il confronto R3 restituisce suggerimenti e differenze rispetto a un riferimento, senza imporre quel riferimento. Il progettista conserva la responsabilità delle scelte e delle evidenze. Le proprietà di sicurezza non discendono automaticamente dal tipo, da una corrispondenza o dall’assenza di una diagnostica. Il renderer visualizza il grafo che riceve, senza inferire nuovi fatti.

## Pattern e regole di analisi

Un pattern è una definizione riutilizzabile di una struttura riconoscibile nel grafo: variabili, relazioni, eventuali condizioni, dipendenze e risultati. Non occorre creare una nuova ontologia per ogni struttura. Una query SPARQL può già realizzare il riconoscimento. Un pattern generico utilizza il nucleo fondante; uno specialistico aggiunge conoscenza del dominio e può riutilizzare strutture generiche. La composizione richiede associazioni esplicite delle variabili condivise, non soltanto nomi simili. Una regola di analisi valuta condizioni ulteriori su una corrispondenza; se occorre un obbligo normativo, questo deve essere dichiarato e giustificato in SHACL. L’assenza di una corrispondenza non dimostra l’assenza del comportamento reale.

Per una scheda di pattern adottare lo [standard candidato R6](ontologies/patterns/DDTA_PATTERNS.md): Markdown didattico, YAML elaborabile per identità e metadati, TTL strutturale, SPARQL generato, esempi positivi e negativi e limiti. Si vedano [pattern generici](ontologies/patterns/DDTA_FUNCTION_PATTERNS.md) e [pattern crittografici](ontologies/cryptography/DDTA_CRYPTOGRAPHY_PATTERNS.md). La cartella `patterns/` non è una quarta ontologia fondante. La R6 dispone di scoperta ed esecuzione dei pattern TTL con specializzazione additiva; la composizione di pattern indipendenti resta futura.

## Risultati strutturati degli strumenti

La documentazione semantica non serve soltanto a generare rappresentazioni grafiche. Un programma può caricare il grafo RDF del progetto e, quando necessario, i vocabolari ontologici selezionati, elaborare le identità e le relazioni e restituire risultati utilizzabili da un altro programma. Il formato di uscita dipende dalla responsabilità dello strumento: un reasoner può produrre fatti inferiti in RDF, SHACL un report RDF, una query SPARQL associazioni di variabili e un comparatore un report JSON. JSON è un formato di scambio, non un nuovo vocabolario DDTA né una sostituzione di RDF.

Il comparatore dei contratti R3 costituisce un esempio già operativo: riceve separatamente il grafo del progetto e quello della conoscenza, l’IRI della funzione e la modalità di confronto. L’API Python restituisce una struttura dati; il comando CLI la serializza come JSON sullo standard output. Il chiamante può salvarla, leggerla, filtrarla e utilizzarla senza analizzare frasi in linguaggio naturale. Le IRI permettono di collegare ogni risultato alle entità documentate. La presenza di evidenze, codici stabili e contesto del confronto consente di distinguere una corrispondenza da una differenza o da un limite dell’analisi. I risultati non sono automaticamente nuove asserzioni RDF.

Possibili utilizzi: presentare suggerimenti al progettista; raggruppare diagnostiche; selezionare le entità da sottoporre ad ulteriori analisi; integrare risultati in un editor. Non è stato definito un formato JSON universale per tutti gli strumenti. Per esempio, le query sui pattern restituiscono binding SPARQL, serializzabili dal chiamante; la R6 aggiunge un motore generico con JSON Schema 0.1, indipendente dall’editor. Il report SHACL rimane distinto dal confronto. L’integrazione VS Code non è ancora implementata: occorre fra l’altro associare le IRI alle posizioni nel documento. Nessun risultato modifica automaticamente il progetto o prova la sicurezza dell’implementazione.

Principio trasversale: separare il riconoscimento delle situazioni e le evidenze dalla severità configurata da una politica diagnostica. La R7 lo applica al comparatore dei contratti; gli altri motori non sono ancora migrati. Una classificazione mancante è un errore di configurazione da risolvere dichiarativamente. La severità non coincide con un vincolo ontologico né con un blocco operativo. Ogni comportamento significativo specificato deve essere collegato a test riproducibili; guide di utilizzo e documentazione per manutentori saranno consolidate a decisioni logiche stabili.

Il [caso CRYPTOGRAPHY, §10.1](ontologies/cryptography/DDTA_CRYPTOGRAPHY.md) mostra un comando reale, un estratto del JSON prodotto e un esempio di lettura programmatica. La specifica del formato corrente del comparatore è nella [documentazione tecnica](tools/ontology-tool/docs/REFERENCE_CONTRACT_COMPARISON.md). Questa guida generale rimane provvisoria fino al consolidamento delle scelte progettuali.

Per lo standard dichiarativo dei pattern, il riconoscimento TTL → SPARQL e il futuro collegamento con VS Code, consultare la [guida generale candidata DDTA_PATTERNS.md](ontologies/patterns/DDTA_PATTERNS.md). Il formato JSON 0.1 è disponibile; source map e adattatore LSP sono da implementare.

## Semantica specialistica degli effetti di sicurezza

L’esperto di dominio descrive non soltanto il vocabolario, ma la conoscenza
riutilizzabile dai motori. SECURITY offre il vocabolario comune; il modulo
specialistico dichiara gli effetti e la loro copertura nella propria conoscenza
Turtle, senza aggiungere istruzioni Python o modificare la politica di valutazione.
Il progettista caratterizza le funzioni del progetto e può richiedere goal;
non dichiara gli effetti specialistici nel progetto.

### Esempio: cifratura e firma di una struttura composta

Si consideri un contratto di output composto da Header, Timestamp e Payload.
Un esperto identifica il target nel contratto di riferimento e dichiara il
singolo effetto con `hasGoal`, `referenceTarget` e, facoltativamente,
`hasCoverageSemantics`. La scheda SECURITY SEC-07 (candidata) definisce
`CoverageSemantics` e i modi `TargetOnly` e `IncludedDescendants`.
La cardinalità documentale è 0..1: assenza di dichiarazione significa che
nessuna copertura derivata è deducibile, non che gli elementi siano insicuri.

| Caso | Target dichiarato | Goal | Copertura dichiarata |
|---|---|---|---|
| Cifratura di tutto il contenuto | Contratto di output | Confidentiality | IncludedDescendants |
| Firma di tutto il contenuto | Struttura sottoscritta, non il valore della firma | Integrity | IncludedDescendants |
| Cifratura selettiva | Payload | Confidentiality | IncludedDescendants limitatamente al payload |
| Effetto non distributivo | Contratto di output | Goal specialistico | TargetOnly |

Il seguente TTL è didattico: gli IRI `ex:` rappresentano tipi e target da
realizzare con le rispettive schede e contratti di riferimento. Non è un
overlay installabile. Nell'overlay effettivo CRYPTOGRAPHY si aggiunge la
proprietà all'effetto EncryptionEffect già definito; Signing non ha ancora
un contratto di riferimento stabile e non viene attivato in questa consegna.

```turtle
@prefix sec: <https://w3id.org/ddta/security#> .
@prefix ex: <urn:ddta:guide:coverage:> .

ex:EncryptWhole sec:appliesEffect ex:WholeEncryptionEffect .
ex:WholeEncryptionEffect a sec:SecurityEffect ;
    sec:hasGoal sec:Confidentiality ;
    sec:referenceTarget ex:EncryptedOutput ;
    sec:hasCoverageSemantics sec:IncludedDescendants .

ex:SignWhole sec:appliesEffect ex:SignatureIntegrityEffect .
ex:SignatureIntegrityEffect a sec:SecurityEffect ;
    sec:hasGoal sec:Integrity ;
    sec:referenceTarget ex:SignedContent ;
    sec:hasCoverageSemantics sec:IncludedDescendants .

ex:EncryptPayload sec:appliesEffect ex:PayloadEncryptionEffect .
ex:PayloadEncryptionEffect a sec:SecurityEffect ;
    sec:hasGoal sec:Confidentiality ;
    sec:referenceTarget ex:EncryptedPayload ;
    sec:hasCoverageSemantics sec:IncludedDescendants .
```

La firma consente la verifica dell'integrità dei dati e dei legami inclusi
nella rappresentazione sottoscritta; non impedisce la modifica e non firma
indipendentemente ciascuna parte. La cifratura copre solo i dati effettivamente
inclusi nella rappresentazione cifrata; metadati esterni non sono inclusi.
La composizione non autorizza da sola la deduzione di protezioni.

### Dal riferimento al modello concreto

Esempio didattico di risultato atteso: la funzione concreta EncryptMessage
risolve un contratto concreto Message con Header, Timestamp e Payload.
L'effetto originario E1 riguarda Message; la semantica dichiarata permette
coperture dipendenti sui tre elementi, non tre nuove cifrature. Se il target
è invece Payload, Header e Timestamp restano fuori dalla copertura. Una
rimozione dell'effetto riguarda la nuova rappresentazione lungo il percorso
pertinente, non cancella le evidenze storiche o quelle di altri percorsi.

| Target concreto | Origine della copertura attesa |
|---|---|
| Message | E1, effetto diretto |
| Header | E1, inclusione in Message |
| Timestamp | E1, inclusione in Message |
| Payload | E1, inclusione in Message |

### Esempio eseguito: cifratura di un elemento composto

Il caso candidato [ENCRYPTED_COMPOSITE.ttl](examples/security/coverage/ENCRYPTED_COMPOSITE.ttl)
extende il caso targa cifrato dichiarando che `EnclosedField` è incluso nella
rappresentazione `PlateTransitPayload` mediante `ddta:hasSubContractElement`.
La dichiarazione specialistica esistente `EncryptionEffect` usa
`security:IncludedDescendants`: non serve una regola Python specifica per
la cifratura. Il modello non pretende di descrivere metadati esterni.

Estratto del JSON realmente generato (due record distinti; campi selezionati):

```json
[
  {
    "id": "SEC-ae6c0f70a0ca13cbad9c4ab7a1479a33c1b6221b9ad5c5d7eec1d68752fe08c7",
    "kind": "representationProtection",
    "target": "https://example.org/ddta/plate-gate#PlateTransitPayload",
    "effect": "https://w3id.org/ddta/cryptography/security#EncryptionEffect",
    "goal": "https://w3id.org/ddta/security#Confidentiality"
  },
  {
    "id": "SEC-39a3b4cc6a9b0248747d7d040a5c699b7e4482be83d60e80525e7c201f3eabd1",
    "kind": "derivedCoverage",
    "target": "https://example.org/ddta/plate-gate#EnclosedField",
    "originEvidence": "SEC-ae6c0f70a0ca13cbad9c4ab7a1479a33c1b6221b9ad5c5d7eec1d68752fe08c7",
    "concretePath": [
      "https://example.org/ddta/plate-gate#PlateTransitPayload",
      "https://example.org/ddta/plate-gate#EnclosedField"
    ],
    "coverageSemantics": "https://w3id.org/ddta/security#IncludedDescendants"
  }
]
```

Il file [ENCRYPTED_COMPOSITE_RESULT.json](examples/security/coverage/ENCRYPTED_COMPOSITE_RESULT.json)
contiene il risultato completo, compresa la rimozione sulla rappresentazione
risultante. `originEvidence` collega sia la copertura sia la rimozione al record originario;
è obbligatorio per entrambi i tipi di record. Per una rimozione SEC-R5, deve
riferire una `representationProtection` nello stesso payload, con identici
`effect`, `goal` e `origin` e con `target` uguale a `inputTarget` della
rimozione. Il catalogo deve dichiarare il campo in `produce` e nelle uscite
del resolver `inverse-removal`. Un campo mancante o un riferimento
incoerente viene rifiutato, non ricostruito implicitamente (INT-API-05).
`concretePath` è il percorso di inclusione, non un percorso temporale.
La copertura vale nella rappresentazione protetta, non su un elemento estratto
oppure su una nuova rappresentazione. Non è un secondo meccanismo.

Dalla radice della distribuzione DDTA, verificare la copertura
e il risultato pubblicato mediante le suite autonome:

```powershell
Push-Location .\tools\security-tool\tests\integration
python -B -m unittest -v test_coverage_execution test_se06c3b
Pop-Location
```

I test utilizzano la distribuzione corrente e directory temporanee.
Il risultato JSON pubblicato non viene sovrascritto.

Il catalogo esterno versione 1.2 seleziona i modi tramite query SPARQL;
`SEC-R6-DESCENDANTS` usa il risolutore generale dei discendenti e
`SEC-R6-TARGET` riconosce il modo non distributivo. Un modo dichiarato ma
non riconosciuto da una regola genera un'osservazione `unsupported`.
La valutazione di sufficienza dei goal e le diagnostiche comuni sono disponibili nel Security Engine integrato.
La firma resta un esempio didattico; il test di integrità usa un effetto
specialistico sintetico, non un contratto di firma stabile.

## Precedenze logiche e criticità di sicurezza

DDTA può evidenziare una potenziale criticità di sicurezza derivante dall'assenza di un vincolo di precedenza documentato, senza conoscere thread, scheduling, durata delle operazioni o modalità tecnologiche di esecuzione. PROCESS descrive l'organizzazione logica del comportamento previsto: la concorrenza logica e le condizioni ALL/ANY/N-of-M di prosecuzione non implicano simultaneità fisica. L'invocazione di un processo non specifica una modalità bloccante o asincrona né una sincronizzazione temporale tra processi.

### Esempio: protezione prima della trasmissione

Si considerino due operazioni obbligatorie B (cifratura del dato) e C (trasmissione), per le quali non sia documentato un ordine reciproco. Per un requisito di riservatezza durante la trasmissione, il confronto delle linearizzazioni logiche permette di distinguere:

| Linearizzazione candidata | Interpretazione |
|---|---|
| B → C | La protezione può essere disponibile prima della trasmissione, se l'output protetto corrisponde alla rappresentazione effettivamente trasmessa. |
| C → B | La protezione prodotta da B non può giustificare la riservatezza della trasmissione precedente. Occorre verificare eventuali altre protezioni. |

Se il requisito impone che B protegga il dato prima di C, il progettista deve documentare il vincolo di precedenza con il costrutto PROCESS appropriato e le corrispondenze tra contratti e rappresentazioni. La precedenza da sola non dimostra un trasferimento di dati né la sufficienza della protezione. L'assenza del vincolo segnala una possibile lacuna documentale o progettuale, non prova una vulnerabilità reale: devono essere considerati gli altri vincoli dichiarati, le condizioni di ammissibilità e le protezioni indipendenti.

Questo esempio illustra l’obiettivo dell’analisi logica, non una diagnostica già implementata. SE-03.5a enumera entrambe le linearizzazioni dei partecipanti ordinari indipendenti con completamento totale. L’ordine di analisi non diventa una tripla `hasNextStep` né un trasferimento dati. SE-03.5b estende l’enumerazione alle soglie parziali ANY e N_OF_M: con due partecipanti richiesti su tre si considerano sia i sei ordini di due membri sia i sei ordini di tre. I membri residui hanno stato indeterminato, non sono cancellati né esclusi dall’esecuzione; le loro possibili conseguenze sulla sicurezza rimangono sconosciute. Le invocazioni sono trattate strutturalmente da SE-03.5c; la valutazione dei goal rimane da sviluppare. Il caso eseguibile `examples/paths/UNORDERED_ALL.ttl` verifica due accessi DATA obbligatori in entrambi gli ordini; il risultato JSON mostra la distinzione tra ordine candidato ed evidenza locale. Non dimostra ancora la criticità cifratura/trasmissione. Non è richiesta una simulazione temporale o concorrente.

## Procedura operativa

Seguire il caso [CRYPTOGRAPHY](ontologies/cryptography/DDTA_CRYPTOGRAPHY.md), che include comandi effettivi. Per un nuovo modulo creare una cartella `ontologies/<modulo>/`, un Markdown principale e un namespace distinto (`yaml ddta-namespace`, con `module`, `prefix`, `namespace`, `ontologyIRI`). Dichiarare le entità normative con `yaml ddta-ontology`, secondo le schede e il formato supportato dal generatore. Usare `status: approved` solo per record accettati nel vocabolario sperimentale o normativo pertinente; non trasformare una proposta in un fatto. Evitare IRI duplicati e risolvere i riferimenti selezionando insieme tutti i Markdown necessari. Un modulo può essere suddiviso in più documenti, come CRYPTOGRAPHY e i suoi contratti.

Esempio didattico minimo di un nuovo dominio, **non normativo** (copiarlo in un nuovo file solo dopo aver verificato le decisioni; sostituire namespace e nomi con quelli del dominio reale):

```yaml
module: example-domain
prefix: ed
namespace: https://example.org/ddta/example-domain#
ontologyIRI: https://example.org/ddta/example-domain
```

Il blocco seguente diventerebbe un record `yaml ddta-ontology` nel nuovo modulo:

```yaml
record: named-individuals
module: example-domain
status: approved
class: ddta:FunctionType
individuals:
  - iri: ed:NormalizeMeasurement
    label: {en: Normalize measurement, it: Normalizzare una misura}
```

Non serve una classe `NormalizeMeasurement` per questa sola caratterizzazione. Se il dominio introducesse una categoria strutturale, utilizzare invece una scheda `record: class` conforme a una scheda CORE, con `subClassOf` e gli eventuali vincoli propri. Ad esempio, in un modulo di rete una risorsa con responsabilità di inoltro potrebbe essere specializzata nel modo seguente (frammento illustrativo del medesimo namespace di esempio, non proposta di estensione normativa del DDTA):

```yaml
record: class
module: example-domain
iri: ed:ForwardingResource
status: approved
subClassOf: ddta:Resource
label: {en: Forwarding resource, it: Risorsa di inoltro}
definition:
  en: An identifiable resource intended to forward information.
  it: Una risorsa identificabile destinata all'inoltro di informazioni.
```

La relazione strutturale giustifica il riutilizzo della classe `Resource`; eventuali obblighi documentali aggiuntivi andrebbero definiti separatamente. Questo frammento mostra la sintassi supportata, non prescrive che ogni rete debba usare tale classe. L'aggiunta di una grammatica YAML non ancora supportata richiede invece una modifica del tool; l'aggiunta di un modulo mediante costrutti già supportati no. Una funzione del progetto può dichiarare `ddta:hasFunctionType ed:NormalizeMeasurement` utilizzando un IRI concreto distinto. La presenza del tipo non consente di inventare input, output o parametri.

Dalla radice della distribuzione DDTA, per il nuovo file ipotetico `ontologies/example-domain/DDTA_EXAMPLE_DOMAIN.md`:

```powershell
$tool = '.\tools\ontology-tool\ontology_from_md.py'
$core = '.\ontologies\core\DDTA_CORE.md'
$extension = '.\ontologies\example-domain\DDTA_EXAMPLE_DOMAIN.md'
$out = Join-Path $env:TEMP 'DDTA_EXAMPLE_DOMAIN'
python $tool --source $core --source $extension --validate-only
python $tool --source $core --source $extension --generate --output-dir $out
python $tool --source $core --source $extension --check --output-dir $out
```

Il comando di validazione non scrive file. La generazione esporta i moduli selezionati in Turtle; il check confronta gli artefatti già generati. Se si definiscono Shape nativi, verificarli separatamente con [SHACL Tool](tools/shacl-tool/docs/DDTA_SHACL_USAGE.md). Per un pattern utilizzare SPARQL sul grafo pertinente, con risultati attesi espliciti. Per rappresentazioni grafiche partire dalla guida CORE e dalle dichiarazioni supportate: se una nuova convenzione richiede un'estensione del renderer, documentarla come proposta prima di implementarla.

## Verifica e criteri di accettazione

Verificare almeno: risoluzione di IRI e dipendenze; validazione YAML; stabilità del Turtle generato; casi di inferenza positiva e negativa; controlli SHACL se dichiarati; correttezza e determinismo delle query e dei confronti; conservazione delle identità; resa grafica e copertura delle regole. Separare esiti normativi, suggerimenti, ipotesi e limiti. La prova su un esempio non dimostra validità universale. Nessuna modifica automatica del progetto deve essere introdotta da una query o da un confronto. Le prove e i documenti candidati devono essere revisionati prima di promuoverli a riferimento stabile.

## Analisi separata delle alternative PROCESS (esempio candidato SE-03.4)

Il servizio comune individua i percorsi strutturali e conserva le scelte e i criteri delle alternative. Il Security Engine può utilizzare lo stesso interprete su proiezioni separate, senza attribuire a un ramo le operazioni appartenenti all'altro. Nell'esempio integrativo `examples/paths/ISOLATED_ALTERNATIVES.ttl`, due ReadStep alternativi accedono a Store distinti. L'esperto dichiara in un TTL specialistico separato il contributo ideale del tipo di Store al goal Integrity. Il JSON `examples/paths/ISOLATED_ALTERNATIVES_RESULT.json` documenta due risultati indipendenti: ciascuno riconosce le evidenze contestuali del proprio Store e contenuto. Non si deduce l'integrità del valore estratto o l'avvenuta lettura. Le condizioni non sono valutate; si tratta di candidati strutturali. L'analisi funzionale generale rimane separata: il fatto che un processo realizzi una funzione non dimostra l'applicazione dell'effetto di quella funzione in un suo specifico Step. L'esempio non costituisce ancora la valutazione dei SecurityGoal né la verifica delle precedenze tra rami obbligatori non ordinati. La guida operativa del pacchetto è `integration/SE034_README.md`.


### Esempio di prosecuzione con soglia minima (SE-03.5b)

Nel modello eseguibile `examples/paths/UNORDERED_ANY.ttl` due letture B e C sono partecipanti dello stesso controllo ANY/SUCCESS. Il JSON `UNORDERED_ANY_RESULT.json`, prodotto dal motore, contiene quattro candidati: B, C, B→C, C→B (seguiti dalla prosecuzione dichiarata). Nei primi due il partecipante non incluso ha stato indeterminato e l'analisi locale mostra due evidenze contestuali; negli altri due mostra quattro evidenze. `minimum` indica la soglia, `eligible` i membri ipotizzati idonei, `undetermined` i membri residui. La fattibilità resta sconosciuta. Non si può dedurre che la lettura residua non avvenga o che non produca effetti: queste ipotesi non sono ancora valutazioni dei SecurityGoal. Non occorre modellare thread, scheduling o sincronizzazione temporale per descrivere tali alternative logiche.


### Invocazioni e confine dell'analisi funzionale (SE-03.5c)

Un effetto ideale dichiarato per una Function è atteso sulla rappresentazione individuata dai suoi contratti al corretto completamento della funzione. Il processo di realizzazione non indica automaticamente lo Step che produce tale effetto; la correttezza della realizzazione non è dimostrata dalla sola dichiarazione. SECURITY deve poter analizzare il livello funzionale anche in assenza di PROCESS. PROCESS deve poter analizzare la struttura dei percorsi indipendentemente da SECURITY.

Il servizio `enumerate_composition` collega ciascun percorso locale al processo richiamato mediante il call site dichiarato, senza appiattire i passi o introdurre semantica temporale. L'esempio `examples/paths/INVOKED_PROCESS.ttl` mostra due alternative del chiamante, di cui soltanto una richiama un altro processo. Il JSON riproducibile conserva il richiamo separatamente dalla sequenza interna del callee. Non si deduce che la Function realizzata dal callee abbia già prodotto l'effetto sul dato al momento della prosecuzione del chiamante. Dopo il consolidamento PROCESS e la valutazione funzionale dei SecurityGoal, un caso di studio progressivo CORE → CRYPTOGRAPHY → SECURITY → PROCESS → DATA consentirà di confrontare le conclusioni ottenibili ai diversi livelli. Nessuna nuova proprietà degli Step è introdotta.

### Cicli e limiti dell'analisi strutturale (SE-03.5d)

PROCESS può descrivere cicli senza imporre durate o numero di ripetizioni. Il servizio comune identifica le regioni cicliche del profilo esplorato, gli ingressi, le transizioni interne, le possibili uscite e le condizioni documentate. Conserva i prefissi che attestano un ritorno e i candidati finiti senza ripetizioni; non svolge iterazioni illimitate, non dimostra terminazione né fattibilità. L'esempio `examples/paths/CONDITIONAL_CYCLE.ttl` e il risultato JSON mostrano il ritorno TRUE e l'uscita FALSE. Questa analisi è autonoma da SECURITY; non consente di attribuire effetti funzionali ai singoli Step o a una specifica iterazione. L'utilità della combinazione sarà esaminata nel caso di studio integrativo, dopo il consolidamento PROCESS e l'analisi funzionale dei SecurityGoal.

### Consolidamento del servizio PROCESS e possibili utilizzi

Il Process Path Analyzer è un servizio generale indipendente da SECURITY:
produce ipotesi strutturali di percorso, condizioni, configurazioni di
completamento, riferimenti di invocazione e regioni cicliche nel profilo
supportato. Il servizio non valuta la fattibilità delle condizioni né prova
la terminazione. WAIT, END_BRANCH, ingressi indipendenti multipli e
partecipanti complessi ricevono un limite esplicito. La matrice di
tracciabilità è in `tools/common/docs/DDTA_PROCESS_PATHS_CONSOLIDATION.md`.

L'analisi di sicurezza funzionale rimane indipendente dal dettaglio PROCESS.
Gli effetti ideali sono attesi al corretto completamento della Function,
sulle rappresentazioni individuate dai contratti; non sono attribuiti ai
singoli Step. L'adattatore locale permette già di distinguere gli accessi
DATA delle alternative. La valutazione dei SecurityGoal e il caso di studio
progressivo CORE, CRYPTOGRAPHY, SECURITY, PROCESS e DATA sono passi successivi.
L'uso del servizio per verifiche di requisiti operativi, pattern, analisi di
impatto e progettazione di test costituisce una possibilità da verificare,
non una funzionalità specialistica già implementata.

### Utilizzo condizionale delle Function e conseguenze per SECURITY

La verifica integrativa successiva al consolidamento PROCESS conferma un
utilizzo distinto dall'analisi interna della realizzazione: un processo
può selezionare condizionalmente gli Step che richiamano altri processi.
La relazione `realizesFunction` permette di individuare le Function
associate ai richiami (PROCESS §9.3); non si attribuiscono Function o effetti
direttamente ai ProcessStep. Nel modello `CONDITIONAL_FUNCTION_USE.ttl`,
il ramo TRUE richiama i processi che realizzano FC, F1, F2 e FD, il ramo
FALSE quelli di FA e FB. Gli effetti rimangono associati ai contratti delle
Function. È possibile confrontare ipotesi funzionali locali rispetto alla
scelta operativa: con FC e FD in rami separati, una rimozione riconosciuta
nell'analisi globale CORE può non essere riconosciuta in nessuna delle
alternative PROCESS. Con FC comune ai rami, l'effetto sul suo output può
essere atteso in entrambi, senza trasferirlo ad altri output non corrispondenti.

Il servizio comune `resolve_function_uses` restituisce le associazioni
dichiarate, non l'esecuzione. SECURITY mantiene separati il payload globale,
l'analisi locale degli Step e l'ipotesi funzionale relativa ai richiami.
L'ipotesi composta usa le regole SEC-R2/R5/R6 e i contratti esistenti,
premettendo completamento conforme, rispetto delle precedenze funzionali
e corrispondenze documentali dei dati. Non si inferiscono sincronizzazione,
attese, produzione avvenuta, esecuzione dei callee o proprietà degli Step
interni. Il profilo diretto non include canali e Store nell'ipotesi composta;
la loro analisi resta separata. Il risultato non è una prova di sicurezza o
una diagnosi di vulnerabilità. La valutazione dei SecurityGoal rimane SE-04.
I tre TTL, i JSON eseguiti e `integration/FUNCTIONAL_PATHS_README.md` rendono
riproducibile l'esperimento. Nessuna modifica alle ontologie è necessaria.
