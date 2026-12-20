# DDTA — Guida al funzionamento del generatore grafico

## 1. Scopo

Il generatore produce diagrammi **Mermaid** da dati RDF e dalle regole di presentazione dichiarate nelle guide grafiche DDTA. Non crea nuove triple per disegnare i contenitori e non sostituisce il generatore ontologico Markdown → Turtle.

Le fonti autorevoli delle regole sono le **guide grafiche dei moduli DDTA selezionati**, collocate in `ontologies/<modulo>/`. Gli SVG di ogni modulo risiedono accanto alla sua guida. CORE è il primo modulo documentato, non un limite del programma: il motore non deve contenere copie delle regole né definizioni di classi specifiche.

Le guide CORE, PROCESS e DATA possono alimentare il servizio comune e il Graphic Model. Il CLI e la rigenerazione storici restano disponibili per confrontare i risultati; la loro sostituzione e l'integrazione UI richiedono ancora qualifica.

## 2. Ingressi e risultato

```mermaid
flowchart TB
    G["Una o più guide grafiche Markdown\nyaml ddta-visualization"] --> C["Compilazione delle regole"]
    I["Icone SVG locali"] --> C
    T["Uno o più Turtle RDF\nanche di moduli diversi"] --> S["Selezione del sottografo"]
    Q["Query SPARQL opzionale"] -.-> S
    C --> P["Proiezione grafica"]
    S --> P
    P --> R["Renderer Mermaid"]
    R --> M["Diagramma .mmd"]
    R --> V["Anteprima .md per VS Code"]
    P --> D["Diagnostiche .json"]
```

La query facoltativa deve essere un **CONSTRUCT locale**. Il servizio comune `ddta_rdf.select_triples` restituisce esclusivamente asserzioni presenti nel grafo caricato; non aggiunge triple e non interroga sorgenti esterne. Gli IRI/prefissi della query devono essere espliciti. Un errore non ripristina automaticamente la vista completa. Senza query vengono considerati tutti i dati RDF caricati. Non è più supportato SELECT nella CLI di selezione grafica.

Esempio (intero grafo, oppure aggiungere condizioni al WHERE):

```sparql
CONSTRUCT WHERE { ?s ?p ?o }
```

Le interrogazioni SELECT di validazione SHACL e diagnostica non sono viste grafiche e non vengono sostituite.

Il parametro `--focus` seleziona una radice grafica di partenza; non modifica il Turtle. Il parametro `--view` sceglie la resa delle comunicazioni (`association` oppure `functional-flow`).

## 3. Uso con una o più ontologie

La pipeline espone già `--guides-md` e `--ttl` come parametri che accettano **più percorsi**. Il motore deve applicare alle risorse RDF le regole raccolte dai moduli selezionati, rispettando gli IRI e l'identità delle risorse indipendentemente dal file di origine. Una regola grafica appartiene al modulo dichiarato nel suo YAML, non al modulo per cui è stato originariamente sviluppato il codice.

**Stato della verifica:** la configurazione multiguida è prevista dalla CLI, ma la sua correttezza completa con ontologie diverse da CORE va dimostrata tramite test di integrazione. L'esistenza dei parametri non certifica ancora la risoluzione di conflitti o l'interoperabilità delle guide.

```mermaid
flowchart TB
    G1["Guida CORE"] --> C["Catalogo grafico comune"]
    G2["Guida PROCESS"] --> C
    G3["Guida SECURITY"] --> C
    R1["RDF CORE"] --> G["Grafo RDF selezionato"]
    R2["RDF PROCESS"] --> G
    R3["RDF SECURITY"] --> G
    C --> P["Proiezione tramite regole"]
    G --> P
    P --> O["Mermaid + diagnostiche"]
```

## 4. Esecuzione in PowerShell

Dalla radice di `tesiStabile`, una volta collocato il tool in `tools/visualization-tool/` e installate le dipendenze Python, il comando principale è:

```powershell
$repo = "$env:USERPROFILE\Documents\TESI\tesiStabile"
$tool = "$repo\tools\visualization-tool"
$guide = "$repo\ontologies\core\DDTA_CORE_VISUALIZATION.md"
$ttl = "C:\Percorso\ai\dati\sistema.ttl"
$output = "C:\Percorso\ai\risultati\diagramma"

python "$tool\scripts\pipeline.py" `
    --guides-md "$guide" `
    --ttl "$ttl" `
    --view association `
    --out-dir "$output"

code "$output\05_graph.md"
```

**Esempio di uso multiguida** (da eseguire soltanto quando le relative guide siano state definite e verificate):

```powershell
$guides = @(
    "$repo\ontologies\core\DDTA_CORE_VISUALIZATION.md",
    "$repo\ontologies\process\DDTA_PROCESS_VISUALIZATION.md",
    "$repo\ontologies\security\DDTA_SECURITY_VISUALIZATION.md"
)
$graphs = @("C:\Dati\core.ttl", "C:\Dati\process.ttl", "C:\Dati\security.ttl")
python "$tool\scripts\pipeline.py" --guides-md $guides --ttl $graphs --out-dir "$env:TEMP\ddta-mermaid"
```

Per una vista che usa soltanto CORE, selezionare solo la sua guida e i Turtle pertinenti. Le guide di più ontologie non devono essere caricate obbligatoriamente in ogni vista.

Per un diagramma più focalizzato, aggiungere `--query "C:\Percorso\vista.rq"` (CONSTRUCT) oppure `--focus "https://...#Individuo"`. Per una vista di comunicazione basata su contratti compatibili, usare `--view functional-flow`.

Con `--strict` le ambiguità e le altre condizioni classificate come **warning** bloccano la generazione. Le occorrenze grafiche lecite dello stesso IRI sono invece documentate come **info** e non bloccano `--strict`.

## 5. File prodotti

| File | Uso |
|---|---|
| `01_rules_extracted.yaml` | Regole estratte dal Markdown e riferimenti alle sorgenti |
| `02_rules_compiled.yaml` | Catalogo grafico compilato per la proiezione |
| `03_selected.ttl` | Dati RDF effettivamente rappresentati |
| `04_projection.json` | Modello grafico intermedio: identità, occorrenze, gruppi e archi |
| `05_graph.mmd` | Diagramma Mermaid puro |
| `05_graph.md` | Diagramma pronto per la preview Markdown di VS Code |
| `06_diagnostics.json` | Statistiche e diagnostiche di elaborazione |
| `icons/` | Copie tecniche degli SVG impiegati per il rendering |

I file di output sono artefatti rigenerabili; non costituiscono nuove dichiarazioni ontologiche. In VS Code: **Ctrl+Shift+V** apre l'anteprima Markdown.

## 6. Identità RDF e contenimento grafico

Lo stesso contratto può figurare in più funzioni. Ogni occorrenza ha un identificatore Mermaid diverso, ma conserva lo stesso IRI RDF:

```mermaid
flowchart LR
    subgraph F1["FunzioneInviante"]
        direction TB
        C1["OUTPUT: ContrattoCondiviso"]
    end
    subgraph F2["FunzioneRicevente"]
        direction TB
        C2["INPUT: ContrattoCondiviso"]
    end
    C1 --- X["Stesso IRI RDF"]
    C2 --- X
```

I collegamenti dell'esempio precedente sono **soltanto esplicativi**: il renderer non introduce archi RDF di identità o proprietà aggiuntive. L'IRI comune è registrato nel JSON di proiezione, sia in `nodes` sia nelle `occurrences`.

Un normale annidamento (Function → Contract → ContractElement) non equivale a un individuo con due genitori RDF distinti. Le occorrenze duplicate sono informazioni utili alla tracciabilità, non errori di per sé.

## 7. Diagnostiche e limiti

- **info:** ripetizione lecita di un IRI RDF in più contesti grafici (`SHARED_RDF_INDIVIDUAL`, `MULTIPLE_GRAPHIC_PARENTS`).
- **warning:** mancanza di uno stile, collegamento non risolvibile, ambiguità di proiezione o altra condizione che richiede attenzione; `--strict` la rifiuta.
- **errore:** dati o regole incompatibili, ciclo di contenimento, restrizione di proiezione esplicitamente dichiarata come `multipleParents: error`.

La scelta di una occorrenza destinataria per un arco che collega individui ripetuti rimane governata dalle regole di layout del motore: non tutte le combinazioni complesse sono state dimostrate non ambigue. L'uguaglianza testuale del Mermaid con un esempio non sostituisce una verifica visiva.

## 8. Manutenzione ordinaria

Per modificare colori, forme e icone si interviene nella scheda grafica del modulo proprietario che definisce l'elemento e nel relativo blocco YAML. Il Python non deve contenere eccezioni basate sui nomi dei singoli sistemi o contratti. Per nuove primitive grafiche, invece, può essere necessaria un'estensione del renderer e dei relativi test.

## 9. Percorso modulare in qualifica (G2B.2B.2A)

Il nuovo percorso Python interno parte da un grafo RDF già acquisito, dal
Vocabulary Registry e dallo snapshot del catalogo grafico compilato dalle
guide. `projection_catalog.project_selected` applica la configurazione
della vista, risolve gli stili per il proiettore disponibile e restituisce
Graphic Model, selezione e diagnostiche separate. Mermaid si ottiene
dal modello mediante `render_model` e la presentazione dichiarata.

Esempio concettuale, con input e conoscenza già acquisiti:

```python
result = project_selected(
    graph, registry, catalog, view,
    projection_modules=("core",),
)
mermaid = render_model(
    result.model,
    MermaidPresentation.from_catalog(result.rules.index),
)
```

`projection_modules` indica la capacità interna attualmente migrata,
non i moduli che l'utente vuole vedere. Escludere PROCESS da
`visibleModules` non esclude le classi di CORE anche quando descrivono
processi. Nessun elemento escluso viene aggiunto al grafo per ragioni
di completezza. Selezione vuota, stile locale mancante e ruolo composto
non applicabile sono gestiti senza inventare stili alternativi.

I conflitti noti tra dichiarazioni sono segnalati; senza una scelta
esplicita resta la rappresentazione predefinita del proprietario. Nel percorso
interattivo qualificato si usa la politica `report`; gli errori
strutturali del catalogo, le primitive non ancora supportate e i
vincoli espliciti del proiettore storico non sono ancora isolati
come anomalie locali generiche. Il CLI storico e la rigenerazione
delle guide mantengono il comportamento già verificato.

## 10. Visualization Service e preset (G2B.2B.2B)

Il punto di accesso riusabile è `VisualizationService.visualize(request,
knowledge)`. La conoscenza è uno snapshot esplicito creato dopo aver
acquisito il Registry e compilato le guide. Il servizio non conosce MR,
Decision, FR, file aperti o struttura documentale. Riceve soltanto il
Turtle risultante e la configurazione risolta.

```python
from ddta_viz.knowledge import VisualizationKnowledge
from ddta_viz.presets import load_presets
from ddta_viz.service import VisualizationService

# registry, catalog, preset_directory e turtle acquisiti dal client
knowledge = VisualizationKnowledge(registry, catalog, ("core", "process", "data"))
presets = {p.id: p for p in load_presets(preset_directory)}
config = presets["complete"].to_dict()
request = {
    "schema": "ddta-visualization-request-v2",
    "requestId": "view-1",
    "source": {
        "mediaType": "text/turtle",
        "content": turtle,
        "revision": "editor-r1",
        "baseIri": None,
    },
    "view": config["view"],
    "render": config["render"],
    "highlights": [],
}
result = VisualizationService().visualize(request, knowledge)
if result["status"] == "success":
    mermaid = result["artifacts"][0]["content"]
```

I preset distribuiti sono esempi modificabili in `config/presets/*.yaml`:

| ID | Selezione dichiarata |
|---|---|
| complete | Nessun filtro ontologico o per classe |
| functional | Esclude CORE Process, ProcessStep e sottoclassi |
| contracts | Seleziona Function, Contract, ContractElement e sottoclassi |
| communication-flow | Proiezione functional-flow secondo le regole grafiche |

Per un preset in più aggiungere un file YAML con ID univoco nella
directory letta dal client. Il nome non attiva logica Python.
La configurazione del preset è una copia modificabile: cambiare
`visibleModules`, filtri di classe, proprietà, caratterizzazioni,
individui, focus o CONSTRUCT non richiede modificare il preset originario.
`null` significa nessuna restrizione; una lista di inclusione vuota
significa nessun elemento. Moduli visibili e selezione delle classi
sono indipendenti. La capacità di proiezione attuale è separata.

Le dichiarazioni in conflitto non sovrascrivono implicitamente quelle
del proprietario. Una richiesta può scegliere una regola esistente
mediante `view.variants`: chiave slot `class-style/IRI` oppure
`relation-style/IRI` (per uno stile globale, `global-label-style/global`), valore ID completo della regola catalogata.
Usare gli slot e gli ID effettivi del report del catalogo, non il nome
del tipo. Una scelta esplicita di una regola non proprietaria è
segnalata; una scelta inesistente o fuori dal profilo migrato è
rifiutata, non sostituita da un default. Non esiste un meccanismo
di autorizzazioni tra ontologie.

Il risultato v3 contiene il Graphic Model v2 distaccato, artefatto,
diagnostiche, statistiche e revisioni distinte. `sourceToken` è il
token del client; `source` è l'hash del contenuto e della base effettivi
forniti in richiesta. La versione della conoscenza, della vista e del
renderer permette al futuro client di riconoscere risultati obsoleti.
Il servizio non conserva l'ultimo grafico né gestisce debounce.
Un Turtle relativo richiede base assoluta dichiarata in richiesta o
nel testo; non si usa implicitamente la cartella corrente.

I warning grafici locali già qualificati non bloccano rendering.
Errori del Turtle, della configurazione, del catalogo strutturale, del
renderer o della proiezione globale non producono un nuovo diagramma.
Per i casi composti ancora non isolati non è promessa una resa parziale
generale. Il solo renderer realmente disponibile è Mermaid; le altre
strategie vanno implementate e registrate, non basta indicare "svg".
Le evidenze `highlights` restano riservate. Restano da migrare i
consumatori CLI e le procedure di rigenerazione definitiva delle guide;
interfaccia e aggiornamento interattivo in VS Code richiedono collaudi
dedicati.

## 11. Primitive specialistiche nel servizio comune (G3)

Con la conoscenza CORE, PROCESS e DATA il servizio rappresenta anche
i marker dichiarati, i contratti interni, le condizioni atomiche con
operandi e operatore, le regioni di scelta e partecipazione, le risorse
contestuali, le specializzazioni grafiche DATA e i riferimenti a contenuti
già rappresentati. Il grafo selezionato rimane la fonte delle identità
RDF; gruppi di layout, simboli e label non sono nuovi individui.

La variante PROCESS di `ddta:hasNextStep` è una scelta esplicita, non
un effetto dell'inclusione di PROCESS. Ad esempio:

```yaml
variants:
  relation-style/https://w3id.org/ddta/core#hasNextStep: process/relation-style/https://w3id.org/ddta/core#hasNextStep
```

Per una regione concorrente incompleta dopo un filtro non si ricalcola
il numero di partecipanti come se l'esclusione fosse un cambiamento del
processo. La composizione incompleta è segnalata e non vengono inventati
rami. Un ControlNode senza marker dichiarato univocamente (per esempio
XOR_MERGE nella guida corrente) è segnalato; non viene sostituito con
un simbolo inventato.

La nuova resa PROCESS non è identica al testo Mermaid storico:
ID, istruzioni di layout, colore e struttura delle etichette possono
differire. In particolare la direzione CORE di Process e le regole
proprietarie non vengono alterate implicitamente. I confronti automatici
non sostituiscono il confronto visivo. Le guide normative non sono
aggiornate automaticamente: le anteprime e gli output storici sono
prodotti separatamente. La rigenerazione guidata con preview/check/apply
tramite la stessa API è il gate G4, non una funzionalità già qualificata.
