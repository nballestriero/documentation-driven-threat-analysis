# DDTA — Guida di documentazione ed estensione delle ontologie

Le guide ontologiche costituiscono la sorgente completa della documentazione del linguaggio e sono predisposte per l’inclusione nella tesi. Il Markdown è il documento sorgente; gli artefatti formali e le eventuali rappresentazioni editoriali sono prodotti a partire da esso, non mantenuti come definizioni indipendenti.

## Indice

- [Organizzazione comune](#organizzazione-comune)
- [Schede ontologiche](#schede-ontologiche)
- [Figure ed esempi](#figure-ed-esempi)
- [Dichiarazioni formali](#dichiarazioni-formali)
- [Integrazione nella tesi](#integrazione-nella-tesi)
- [Metodologia di estensione](#metodologia-di-estensione)
- [Pattern e regole di analisi](#pattern-e-regole-di-analisi)
- [Risultati strutturati degli strumenti](#risultati-strutturati-degli-strumenti)
- [Procedura operativa](#procedura-operativa)
- [Verifica e criteri di accettazione](#verifica-e-criteri-di-accettazione)

## Organizzazione comune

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

Gli esempi formalizzati come grafi RDF utilizzano Turtle autonomo e, quando rappresentati graficamente, Mermaid prodotto dal Visualization Tool secondo la guida grafica del modulo. Il diagramma generato non viene corretto manualmente. Le figure concettuali, architetturali o metodologiche possono utilizzare SVG statici in una cartella `figures/`, con riferimenti relativi, didascalia, attribuzione della fonte e indicazione esplicita della natura illustrativa. Le figure generate da ChatGPT devono recare in didascalia l’attribuzione «Figura generata da ChatGPT». Per figure preesistenti di origine non accertata, verificare la provenienza prima di attribuirle; non confondere le immagini illustrative con i Mermaid prodotti dal renderer deterministico. Non si introduce semantica RDF mediante una figura.

## Dichiarazioni formali

Il vocabolario OWL/RDF è dichiarato in blocchi `yaml ddta-ontology`; gli Shape normativi sono scritti in blocchi `turtle ddta-shacl`. Le query sono espresse in SPARQL nativo. Le convenzioni grafiche sono definite mediante le dichiarazioni della guida grafica. Le dichiarazioni normative sono esportate separatamente dagli esempi. Per ciascun controllo documentale devono essere definiti severità, grafi utilizzati e fase di validazione, inclusa la politica di inferenza. Le proposte non approvate e i registri di sviluppo rimangono fuori dalla specifica normativa; i limiti semantici del modello sono documentati.

## Integrazione nella tesi

I documenti CORE, PROCESS e DATA sono predisposti come capitoli autonomi della definizione del linguaggio. L’indice locale resta utile nell’authoring; i riferimenti stabili e le didascalie consentono di ricomporre i capitoli e numerare sezioni, figure e tabelle nel documento complessivo. La conversione editoriale deve conservare il contenuto integrale, risolvere i riferimenti relativi, includere i grafici vettoriali e preservare i blocchi di codice e la distinzione tra esempi e dichiarazioni. Il formato finale dipende dal modello editoriale adottato per la tesi.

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

Dalla radice `tesiStabile`, per il nuovo file ipotetico `ontologies/example-domain/DDTA_EXAMPLE_DOMAIN.md`:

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
