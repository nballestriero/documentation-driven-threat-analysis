# DDTA — Utilizzo e integrazione del comparatore dei contratti

## 1. Finalità e destinatari

Il comparatore aiuta a verificare se gli input e gli output documentati per una funzione corrispondono a quelli descritti dalla conoscenza di riferimento. Per esempio, una funzione di misurazione della temperatura dovrebbe produrre un contenuto caratterizzato come temperatura. Se il progettista documenta invece una pressione, il comparatore evidenzia la divergenza e fornisce le informazioni necessarie per riesaminarla.

Il riferimento non è automaticamente un requisito obbligatorio. Il progettista può mantenere una soluzione differente quando è appropriata. Il comparatore non modifica i documenti e non verifica il comportamento di un dispositivo in esecuzione.

Questa guida è destinata a chi utilizza il componente da terminale o lo integra in una propria applicazione Python. Per i criteri normativi del confronto consultare la [specifica funzionale](REFERENCE_CONTRACT_COMPARISON.md); per gli algoritmi e il codice consultare la [guida interna](REFERENCE_CONTRACT_COMPARISON_INTERNALS.md).

## 2. Informazioni richieste

Il comparatore riceve due grafi RDF separati e l'IRI completo della funzione da esaminare. L'IRI è l'identificativo RDF dichiarato nel grafo del progetto; non viene assegnato dal comparatore. La sezione 2.1 spiega come individuarlo e utilizzarlo.

| Ingresso | Contenuto |
|---|---|
| Grafo della conoscenza | Tipologie funzionali e di contenuto, specializzazioni e contratti di riferimento. |
| Grafo del progetto | Funzione concreta, relativi contratti e caratterizzazioni dei contenuti. |
| IRI della funzione | Identificativo univoco della funzione da analizzare. |
| Politica diagnostica (facoltativa) | Associazione fra situazioni riconosciute e livelli di severità. |

```mermaid
flowchart LR
    K[Conoscenza di riferimento] --> C[Comparatore]
    P[Documentazione del progetto] --> C
    F[IRI della funzione] --> C
    C --> E[Situazioni ed evidenze]
    E --> D[Classificatore diagnostico]
    Y[Politica] --> D
    D --> J[Risultato JSON]
```

*Figura 1 — Informazioni ricevute e risultato del confronto. Schema Mermaid generato da ChatGPT.*

### 2.1 Individuare l'identificativo della funzione

In RDF un IRI (Internationalized Resource Identifier) identifica una risorsa. In Turtle è possibile scriverlo per esteso oppure mediante un prefisso. Consideriamo una dichiarazione tratta dall'esempio del capitolo 4:

```turtle
@prefix ex: <urn:demo:> .
@prefix d: <https://w3id.org/ddta/core#> .

ex:Measure a d:Function ;
    d:hasFunctionType ex:Measurement ;
    d:hasOutputContract ex:Output .
```

La dichiarazione `a d:Function` indica che `ex:Measure` è un individuo della classe Function. Il prefisso `ex:` rappresenta `urn:demo:`; pertanto l'IRI completo dell'individuo è `urn:demo:Measure`.

| Informazione | Valore nell'esempio |
|---|---|
| Prefisso | `ex:` |
| Namespace associato | `urn:demo:` |
| Nome locale | `Measure` |
| Forma abbreviata | `ex:Measure` |
| IRI completo della funzione | `urn:demo:Measure` |
| IRI completo della classe | `https://w3id.org/ddta/core#Function` |

Per selezionare la funzione da terminale, utilizzare `--function urn:demo:Measure`, senza le parentesi angolari della sintassi Turtle. L'API Python riceve invece `URIRef("urn:demo:Measure")`. Non utilizzare il solo nome `Measure`, il prefisso abbreviato `ex:Measure` o l'IRI della tipologia funzionale `urn:demo:Measurement`: quest'ultimo identifica una tipologia, non la funzione concreta.

Se sono presenti più funzioni, ciascuna è selezionabile tramite il proprio IRI. Per elencare quelle dichiarate direttamente come `Function` nel grafo dell'esempio, si può utilizzare il seguente programma Python, eseguendolo dalla cartella `tools/ontology-tool` dopo la preparazione descritta nel capitolo 3:

```python
from rdflib import Graph, Namespace, RDF, URIRef

DDTA = Namespace("https://w3id.org/ddta/core#")
project = Graph().parse("examples/contracts/project.ttl", format="turtle")

functions = {
    subject
    for subject in project.subjects(RDF.type, DDTA.Function)
    if isinstance(subject, URIRef)
}
for function in sorted(functions, key=str):
    print(function)
```

Risultato atteso:

```text
urn:demo:Measure
```

Questo esempio elenca soltanto gli individui con IRI e tipizzazione esplicita `Function`. Non esegue inferenze sulle sottoclassi. Se un'applicazione utilizza funzioni tipizzate mediante sottoclassi, deve selezionarle anche mediante la gerarchia delle classi o un grafo opportunamente arricchito. La selezione delle funzioni da analizzare è responsabilità del chiamante; il comparatore analizza una funzione per chiamata.

### 2.2 Compatibilità con il modello semantico

L'applicazione chiamante può utilizzare RDF prodotto con qualsiasi strumento, purché le informazioni sottoposte al confronto siano espresse secondo il vocabolario e le relazioni richiesti dal [CORE](../../../ontologies/core/DDTA_CORE.md). Un file Turtle sintatticamente valido non è necessariamente una descrizione DDTA utilizzabile: per esempio, una funzione priva di `hasFunctionType` non permette al comparatore di selezionare un riferimento mediante quella caratterizzazione.

Per le ontologie redatte secondo lo standard Markdown/YAML DDTA, il [generatore ontologico](../README.md) verifica le dichiarazioni supportate e produce Turtle. Per verificare grafi RDF rispetto a vincoli espliciti, lo [SHACL Tool](../../shacl-tool/docs/DDTA_SHACL_USAGE.md) estrae le dichiarazioni SHACL dai documenti normativi selezionati e può eseguire la validazione dei grafi. Il rapporto vale per le forme SHACL effettivamente selezionate, non per ogni possibile proprietà del modello. Queste verifiche sono distinte dal confronto dei contratti.

Un'ontologia esterna che utilizza un vocabolario differente richiede, se necessario, una mappatura semantica esplicita e verificata prima dell'utilizzo. Il comparatore non produce tale mappatura né certifica l'intera ontologia. La selezione delle conoscenze da utilizzare è responsabilità del chiamante.

## 3. Installazione e preparazione

Sono richiesti Python 3.11 o successivo, RDFLib, il package `ddta_ontology` e la libreria `ddta_diagnostics`. Il package ontologico dipende dal package comune DDTA (`ddta-yaml`, che espone `ddta_yaml` e `ddta_markdown`) e da PyYAML; markdown-it-py è una dipendenza del servizio comune. Non sono necessari un editor specifico, un server di rete o un reasoner per eseguire il confronto.

I percorsi sono relativi alla cartella principale del framework, indicata convenzionalmente come `DDTA_ROOT`. Il nome effettivo della cartella è scelto dall'utente.

```text
<DDTA_ROOT>/
└── tools/
    ├── diagnostic-tool/
    └── ontology-tool/
```

Aprire PowerShell nella cartella principale del framework e spostarsi nella cartella dello strumento:

```powershell
Set-Location ".\tools\ontology-tool"
```

Per installare i package in un ambiente isolato:

```powershell
python -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -e ../common -e ../diagnostic-tool -e .
& $py compare_reference_contracts.py --help
```

Tutti i comandi successivi sono relativi a `tools/ontology-tool` e utilizzano `$py`. Se le dipendenze sono già installate, è possibile usare l'interprete disponibile impostando temporaneamente il percorso dei sorgenti:

```powershell
$py = "python"
$env:PYTHONPATH = @((Resolve-Path "..\common").Path, (Resolve-Path "..\diagnostic-tool").Path) -join [IO.Path]::PathSeparator
```

## 4. Esempio guidato: una funzione di misurazione

### 4.1 Obiettivo

Si vuole descrivere una funzione `Measure` che produce una misurazione della temperatura. L'esperto definisce un riferimento per `Measurement`; il progettista documenta una funzione concreta caratterizzata da quel tipo. L'esempio mostra la selezione del riferimento, il rilevamento della divergenza, la correzione della documentazione e una nuova analisi.

I file sono nella cartella `examples/contracts/` dello strumento:

| File | Contenuto |
|---|---|
| `knowledge.ttl` | Conoscenza di riferimento per la misurazione della temperatura. |
| `project.ttl` | Funzione che dichiara erroneamente una pressione come output rispetto all'intento dell'esempio. |
| `project_corrected.ttl` | Stessa funzione, con l'output caratterizzato come temperatura. |
| `project.json`, `project_corrected.json`, `project_review.json` | Risultati completi delle tre esecuzioni illustrate. |

Sono grafi minimi per mostrare il confronto, non modelli completi di un sistema né esempi di conformità SHACL complessiva.

### 4.2 Definizione della conoscenza

File `knowledge.ttl`:

```turtle
@prefix d: <https://w3id.org/ddta/core#> .
@prefix ex: <urn:demo:> .
ex:Measurement a d:FunctionType ; d:hasReferenceOutputContract ex:Reference .
ex:Reading a d:ContentType .
ex:Temperature a d:ContentType ; d:specializesContentType ex:Reading .
ex:Pressure a d:ContentType .
ex:Reference a d:Contract ; d:hasContractElement ex:Expected .
ex:Expected a d:ContractElement ; d:hasContentType ex:Temperature ; d:minOccurs 1 ; d:maxOccurs 1 .
```

`Measurement` è una tipologia funzionale. La proprietà `hasReferenceOutputContract` la collega al contratto `Reference`, il quale contiene l'elemento `Expected`. Questo elemento deve rappresentare una `Temperature`, con cardinalità logica 1..1. `Pressure` è anch'essa una tipologia di contenuto, ma il grafo non dichiara che soddisfi `Temperature`.

### 4.3 Documentazione della funzione concreta

File `project.ttl`:

```turtle
@prefix d: <https://w3id.org/ddta/core#> .
@prefix ex: <urn:demo:> .
ex:Measure a d:Function ; d:hasFunctionType ex:Measurement ; d:hasOutputContract ex:Output .
ex:Output a d:Contract ; d:hasContractElement ex:Result .
ex:Result a d:ContractElement ; d:hasContentType ex:Pressure ; d:minOccurs 1 ; d:maxOccurs 1 .
```

La relazione `hasFunctionType` permette di associare la funzione `Measure` al riferimento di `Measurement`. Il contratto concreto `Output` contiene `Result`, caratterizzato come `Pressure`. La cardinalità è corretta rispetto al riferimento, ma la tipologia non corrisponde a quella attesa.

```mermaid
flowchart LR
    subgraph K[Conoscenza]
        M[Measurement] -->|hasReferenceOutputContract| R[Reference]
        R -->|hasContractElement| E[Expected]
        E -->|hasContentType| T[Temperature]
    end
    subgraph P[Progetto]
        F[Measure] -->|hasOutputContract| O[Output]
        O -->|hasContractElement| X[Result]
        X -->|hasContentType| PR[Pressure]
    end
    F -->|hasFunctionType| M
```

*Figura 2 — Relazioni RDF rilevanti nell'esempio. Schema Mermaid illustrativo generato da ChatGPT; non è una rappresentazione prodotta dal renderer ontologico.*

### 4.4 Prima esecuzione: riconoscere la divergenza

```powershell
& $py compare_reference_contracts.py `
    --project examples/contracts/project.ttl `
    --knowledge examples/contracts/knowledge.ttl `
    --function urn:demo:Measure
```

Il comparatore seleziona il riferimento di output `Reference`, tenta di trovare corrispondenze tra i suoi elementi e quelli di `Output` e restituisce il risultato seguente.

```json
{
  "function": "urn:demo:Measure",
  "mode": "explore",
  "comparisons": [
    {
      "direction": "output",
      "functionType": "urn:demo:Measurement",
      "reference": "urn:demo:Reference",
      "concrete": "urn:demo:Output",
      "matches": [],
      "status": "no-evidence"
    }
  ],
  "diagnostics": [
    {
      "code": "DDTA-RC-NO-SEMANTIC-OVERLAP",
      "source": "reference-contract-comparison",
      "message": "Declared content types diverge from this reference: no compatible correspondence is supported.",
      "subject": "urn:demo:Output",
      "evidence": {
        "referenceTypes": [
          "urn:demo:Temperature"
        ],
        "concreteTypes": [
          "urn:demo:Pressure"
        ]
      },
      "location": null,
      "conditionalOnReference": true,
      "adoptionAsserted": false,
      "direction": "output",
      "functionType": "urn:demo:Measurement",
      "reference": "urn:demo:Reference",
      "concrete": "urn:demo:Output",
      "semanticEvidence": [
        {
          "kind": "triple",
          "graph": "project",
          "subject": {
            "kind": "iri",
            "value": "urn:demo:Result"
          },
          "predicate": "https://w3id.org/ddta/core#hasContentType",
          "object": {
            "kind": "iri",
            "value": "urn:demo:Pressure"
          },
          "focus": "object",
          "role": "primary"
        }
      ],
      "policy": "DDTA-DESIGN",
      "severity": "warning",
      "classificationStatus": "classified"
    }
  ],
  "diagnosticPolicy": {
    "id": "DDTA-DESIGN",
    "version": 1
  }
}
```

La sezione `comparisons` indica quale confronto è stato effettuato. `direction: output` indica la direzione; `reference` identifica il contratto atteso e `concrete` quello del progetto. `status: no-evidence` significa che le caratterizzazioni dichiarate non permettono di trovare una coppia semanticamente compatibile. Per questo `matches` è vuoto.

La sezione `diagnostics` spiega la divergenza. Il codice `DDTA-RC-NO-SEMANTIC-OVERLAP` identifica la situazione; `evidence` contiene le tipologie attesa e dichiarata. Il progettista può così capire che il riferimento richiede `Temperature`, mentre il progetto dichiara `Pressure`. Con la politica `DDTA-DESIGN` la situazione è classificata come `warning`. Il risultato non dimostra che la pressione sia ontologicamente disgiunta dalla temperatura: constata l'assenza di una corrispondenza supportata dalla conoscenza disponibile.

### 4.5 Correzione della documentazione e nuova esecuzione

Il progettista verifica l'intento della funzione e constata che deve effettivamente produrre una temperatura. Sostituisce unicamente la caratterizzazione di `Result`:

```diff
-ex:Result a d:ContractElement ; d:hasContentType ex:Pressure ; d:minOccurs 1 ; d:maxOccurs 1 .
+ex:Result a d:ContractElement ; d:hasContentType ex:Temperature ; d:minOccurs 1 ; d:maxOccurs 1 .
```

Il file `project_corrected.ttl` contiene questa modifica, senza modifiche alla funzione, al riferimento o al codice Python.

```powershell
& $py compare_reference_contracts.py `
    --project examples/contracts/project_corrected.ttl `
    --knowledge examples/contracts/knowledge.ttl `
    --function urn:demo:Measure
```

```json
{
  "function": "urn:demo:Measure",
  "mode": "explore",
  "comparisons": [
    {
      "direction": "output",
      "functionType": "urn:demo:Measurement",
      "reference": "urn:demo:Reference",
      "concrete": "urn:demo:Output",
      "matches": [
        {
          "referencePath": [
            "urn:demo:Expected"
          ],
          "concretePath": [
            "urn:demo:Result"
          ],
          "evidence": "compatibleContentType"
        }
      ],
      "status": "explored"
    }
  ],
  "diagnostics": [],
  "diagnosticPolicy": {
    "id": "DDTA-DESIGN",
    "version": 1
  }
}
```

Ora `matches` contiene una corrispondenza tra `Expected` e `Result`, giustificata da `compatibleContentType`. `explored` indica che il confronto in modalità esplorativa è terminato. `diagnostics: []` significa che in questo confronto non sono state riconosciute situazioni da segnalare. Non significa che l'intero progetto sia stato validato o che la funzione sia stata eseguita correttamente.

Se invece la funzione dovesse realmente misurare una pressione, cambiare la caratterizzazione in temperatura sarebbe una modifica errata: occorrerebbe riesaminare il tipo funzionale o la conoscenza di riferimento.

### 4.6 Cambiare la politica diagnostica

La medesima divergenza può essere trattata con una severità differente, senza alterare la semantica del confronto.

```powershell
& $py compare_reference_contracts.py `
    --project examples/contracts/project.ttl `
    --knowledge examples/contracts/knowledge.ttl `
    --function urn:demo:Measure `
    --policy ddta_ontology/diagnostic_review.yaml
```

Il risultato completo è `project_review.json`. Rispetto alla prima esecuzione, il codice, le tipologie nelle evidenze, il soggetto e lo stato del confronto restano invariati. Cambiano l'identificativo della politica (`DDTA-REVIEW`) e la severità (`error`).

| Campo | Politica DDTA-DESIGN | Politica DDTA-REVIEW |
|---|---|---|
| `code` | DDTA-RC-NO-SEMANTIC-OVERLAP | DDTA-RC-NO-SEMANTIC-OVERLAP |
| `severity` | warning | error |
| `classificationStatus` | classified | classified |

L'uscita della CLI rimane positiva se il confronto è stato eseguito correttamente. Un'applicazione può decidere separatamente se la severità debba impedire una revisione o un'altra attività.

## 5. Interpretare i risultati

### 5.1 Struttura del risultato

| Campo | Significato nell'esempio |
|---|---|
| `function` | Funzione richiesta: `urn:demo:Measure`. |
| `mode` | Modalità richiesta: `explore` oppure `explicit`. |
| `comparisons` | Riferimenti selezionati e risultati dei singoli confronti. |
| `diagnostics` | Situazioni riconosciute, evidenze e classificazioni. |
| `diagnosticPolicy` | Identificativo e versione della politica utilizzata. |

Una diagnostica contiene il codice stabile `code`, un messaggio leggibile `message`, il soggetto RDF `subject`, la provenienza software `source` e le informazioni su cui si basa il risultato (`evidence`). Quando disponibili, `direction`, `functionType`, `reference` e `concrete` indicano il contesto preciso del confronto.

`conditionalOnReference: true` chiarisce che la segnalazione è relativa al riferimento selezionato. `adoptionAsserted: false` significa che il motore non ha dichiarato l'adozione del riferimento da parte del progetto, nemmeno quando la modalità è `explicit`. `location: null` significa che il comparatore non ha individuato un intervallo di righe o caratteri nel file sorgente; conosce invece gli IRI degli individui RDF coinvolti. Il campo additivo `semanticEvidence` conserva i termini e le triple, il ruolo del grafo e il focus; un consumatore esterno può collegarli al testo sorgente. Le evidenze contestuali non sono segnalazioni autonome. I consumer preesistenti possono ignorare il nuovo campo.

### 5.2 Percorsi degli elementi

Nel risultato corretto `referencePath` contiene `["urn:demo:Expected"]` e `concretePath` contiene `["urn:demo:Result"]`. Sono percorsi nella struttura dei contratti, non percorsi di file. Se un elemento `Part` è contenuto in un elemento `Message`, il percorso può contenere due IRI, nell'ordine genitore-figlio. Questo distingue contenuti ugualmente caratterizzati ma collocati in strutture diverse. Il contratto radice non è incluso nel percorso.

### 5.3 Stati del singolo confronto

| Stato | Situazione concreta | Interpretazione |
|---|---|---|
| `available` | `Measure` non dichiara un contratto di output, ma esiste `Reference`. | Il riferimento è disponibile come suggerimento. |
| `not-adopted` | `Output` esiste ma i suoi elementi non hanno alcun ContentType dichiarato. | Mancano caratterizzazioni per confrontare; non indica un rifiuto intenzionale del riferimento. |
| `no-evidence` | `Result` è Pressure mentre Expected è Temperature. | Nessuna coppia semanticamente compatibile supportata. |
| `explored` | Il confronto in modalità `explore` è terminato. | Esaminare corrispondenze e diagnostiche; non implica conformità. |
| `compared` | Il confronto in modalità `explicit` è terminato. | Stessi criteri di confronto, diverso contesto dell'invocazione. |
| `unresolved` | Struttura ciclica oppure limite di ricerca raggiunto. | Il confronto interessato non è risolto; non assumere un risultato positivo. |

Se nessun riferimento viene selezionato, `comparisons` può essere vuoto: non equivale a un confronto riuscito. In particolare, la richiesta esplicita di un riferimento non disponibile produce una diagnostica dedicata.

### 5.4 Classificazione mancante

Se una politica non contiene la classificazione di una situazione riconosciuta, il classificatore conserva le evidenze e assegna `severity: error`, `classificationStatus: missing` e un oggetto `configurationError` che indica la classificazione da aggiungere. Si tratta di un errore della configurazione, non della dimostrazione di un errore semantico del progetto. Per riprodurlo, copiare `ddta_ontology/diagnostic_default.yaml` in un file temporaneo, rimuovere soltanto la riga `DDTA-RC-NO-SEMANTIC-OVERLAP: warning` e rieseguire l'esempio iniziale con `--policy` seguito dal percorso della copia. Ripristinare quella riga e ripetere l'analisi: la severità torna `warning` senza modificare il Python o il grafo RDF. Per struttura e validazione delle politiche consultare la [guida di utilizzo del classificatore](../../diagnostic-tool/docs/DIAGNOSTIC_CLASSIFICATION_USAGE.md).

## 6. API Python e integrazione in applicazioni

Un'applicazione può costruire i grafi in memoria o caricarli da file, quindi richiamare la stessa API usata dalla CLI. Il seguente programma, eseguito dalla cartella dello strumento con l'ambiente configurato nella sezione 3, riproduce il primo confronto e stampa le segnalazioni:

```python
from rdflib import Graph, URIRef
from ddta_ontology.reference_comparison import compare

project = Graph().parse("examples/contracts/project.ttl", format="turtle")
knowledge = Graph().parse("examples/contracts/knowledge.ttl", format="turtle")
result = compare(project, knowledge, URIRef("urn:demo:Measure"))
for diagnostic in result["diagnostics"]:
    print(diagnostic["code"], diagnostic["severity"])
```

Risultato:

```text
DDTA-RC-NO-SEMANTIC-OVERLAP warning
```

| Parametro | Tipo / default | Significato |
|---|---|---|
| `project` | `Graph` | Grafo concreto. |
| `knowledge` | `Graph` | Conoscenza selezionata. |
| `function` | `URIRef` | IRI della funzione. |
| `mode` | `explore` / `explicit` | Default `explore`; contesto del confronto. |
| `reference` | `URIRef`, stringa o `None` | IRI esplicito, altrimenti selezione automatica. |
| `limit` | `int`, 10000 | Limite positivo dei percorsi e degli stati di ricerca per proprietario. |
| `policy` | percorso, dizionario o `None` | Default: politica del comparatore. |

Il risultato `ComparisonResult` è serializzabile in JSON. Il comparatore tratta i grafi in sola lettura. Una chiamata esamina una funzione; per analizzarne più di una il chiamante può riutilizzare i grafi ed eseguire un ciclo sugli IRI desiderati. `ValueError`, `OSError` o errori YAML possono propagarsi per opzioni o configurazioni non valide; l'analisi interrotta per limite di ricerca restituisce invece uno stato `unresolved` con le relative evidenze.

## 7. Opzioni della CLI

`--project` e `--knowledge` ricevono uno o più file Turtle, aggregati separatamente. `--function` e `--reference` richiedono IRI completi. Per confrontare esplicitamente il riferimento dell'esempio:

```powershell
& $py compare_reference_contracts.py `
    --project examples/contracts/project_corrected.ttl `
    --knowledge examples/contracts/knowledge.ttl `
    --function urn:demo:Measure `
    --reference urn:demo:Reference `
    --mode explicit
```

Il risultato contiene la stessa corrispondenza confermata della sezione 4.5, con `mode: explicit` e `status: compared`. Non viene dichiarata l'adozione del riferimento. `--limit` permette di limitare la ricerca; `--policy` seleziona una politica esterna. La CLI può terminare con codice non zero se gli input non sono elaborabili.

## 8. Integrazione con strumenti di editing e verifiche

L'applicazione o l'adattatore editor ha la responsabilità di costruire i grafi, selezionare le funzioni da analizzare, associare gli IRI alle posizioni nel testo e presentare le diagnostiche. Il comparatore non gestisce direttamente documenti aperti, eventi di editing o protocollo LSP. Le applicazioni esterne possono utilizzare il componente senza adottare l'intero framework.

Gli esempi sono verificati da `tests/test_contract_regression.py` (`test_cli_examples`). Per eseguire i test dalla cartella dello strumento, con le dipendenze configurate:

```powershell
$env:PYTHONPATH = @((Resolve-Path '..\common').Path, (Resolve-Path '..\diagnostic-tool').Path, (Resolve-Path '..\shacl-tool').Path) -join [IO.Path]::PathSeparator
& $py -B -m unittest discover -s tests -v
```

La [specifica funzionale](REFERENCE_CONTRACT_COMPARISON.md) contiene la matrice di tracciabilità; la [guida interna](REFERENCE_CONTRACT_COMPARISON_INTERNALS.md) descrive i moduli e gli algoritmi per chi deve manutenere il software.
