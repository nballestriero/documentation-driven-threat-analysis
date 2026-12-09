# DDTA — Utilizzo dell'infrastruttura di progetto

## 1. Requisiti

Python 3.10 o successivo, RDFLib e PyYAML. Dalla radice del componente
`<DDTA_ROOT>/tools/vscode-tool`, installare le dipendenze nell'ambiente Python
scelto (`python -m pip install -r server/requirements.txt`). Non occorre VS Code
per usare il nucleo di indicizzazione.

## 2. Configurazione e lettura

`examples/contract-project/ddta-project.yaml` seleziona i file di modello e
conoscenza con glob relativi alla radice del progetto. `frameworkRoot` identifica
il framework; il nucleo non carica automaticamente ontologie da tale radice.
Per usare una copia esterna, aggiornare il percorso. I glob devono essere
relativi e non contenere `..`. Il supporto corrente riguarda file Turtle.

Eseguire da PowerShell nella cartella del componente:

```powershell
$previous = $env:PYTHONPATH
try {
    $env:PYTHONPATH = (Resolve-Path .\server).Path
    python -B -m unittest discover -s tests -p test_workspace.py -v
} finally {
    $env:PYTHONPATH = $previous
}
```

Esempio API Python (con `server` nel percorso dei moduli):

```python
from pathlib import Path
from rdflib import URIRef
from ddta_workspace import ProjectConfig, ProjectIndex

root = Path("examples/contract-project")
index = ProjectIndex(ProjectConfig.load(root))
index.refresh()
print(index.locations(URIRef("urn:demo:Result")))
print(index.referenced_by(URIRef("urn:demo:Result")))
snapshot = index.snapshot()
assert snapshot.complete
project = snapshot.graph("model")
knowledge = snapshot.graph("knowledge")
```

Il risultato localizza `Result` in `elements.ttl` e il suo riferimento in
`contracts.ttl`. I grafi sono distinti; una loro modifica non cambia l'indice.
Non sono ancora disponibili client LSP o comandi dell’editor.

## 3. Verifica di compatibilità con Contracts

`test_contract_input.py` usa la facciata pubblica `ddta_ontology.reference_comparison.compare` e gli esempi originali. Per eseguirlo, rendere disponibili `ontology-tool` e `diagnostic-tool` nel percorso dei moduli Python, e impostare `DDTA_ONTOLOGY_TOOL` alla radice di `ontology-tool`. Verifica uguaglianza delle triple e dei risultati strutturati nei modi explore ed explicit, nonché il caso corretto nel buffer non salvato.

## 4. Analisi esplicita

Il profilo `analysis-profile.yaml` seleziona i motori e le opzioni.
Con `server` nel percorso dei moduli Python e `frameworkRoot` correttamente
configurato, eseguire:

```powershell
python -B -m ddta_workspace.cli --project $project --output $output
```

`$project` indica la radice del progetto e `$output` una directory temporanea
esterna al progetto e al framework. Il comando restituisce i percorsi del
report JSON e Markdown. Il codice di uscita segnala un’analisi incompleta o
un errore tecnico; le severità semantiche non determinano automaticamente
il blocco. I report non vengono aperti automaticamente in assenza del client.

## 5. Assistenza ontologica mediante API

`EditingService(index, schema)` riceve un indice aggiornato e un grafo OWL
esplicitamente selezionato. Il grafo può essere generato dalla documentazione
ontologica tramite Ontology Tool in una directory temporanea. La scelta delle
fonti di schema è separata dai grafi già utilizzati dal comparatore.

```python
from rdflib import Graph
from ddta_workspace.editing import EditingService

schema = Graph().parse(core_ttl, format="turtle")  # percorso del TTL generato
service = EditingService(index, schema)
path = root / "model/functions.ttl"
text = path.read_text(encoding="utf-8") + "\nex:New a d:Function ;\n d:"
for candidate in service.complete(path, text, len(text)):
    print(candidate.text, candidate.detail)
```

L'offset è un indice di caratteri Python; `start` ed `end` individuano il
frammento da sostituire. `hover(text, offset)` restituisce una descrizione
esplicita o `None`. Il chiamante aggiorna l'indice quando cambiano i buffer.
Il servizio non invoca Contracts, non modifica il testo e non attesta la
validità delle relazioni proposte. I suggerimenti derivano da classi nominate,
domain/range, sottoclassi e semplici unioni. Le costruzioni Turtle non supportate
non ricevono completamenti contestuali. La selezione automatica delle ontologie non è disponibile. Il server converte gli offset Python in posizioni LSP UTF-16.

## Sessione VS Code

L’estensione di sviluppo richiede una singola cartella di progetto attendibile,
Python e le dipendenze del server. Il client TypeScript utilizza `vscode-languageclient`.
Compilare l’estensione con `npm install` e `npm run compile` in una copia di lavoro
esterna ai sorgenti stabili, con la cartella `server` sullo stesso livello di `extension`.
Le impostazioni `ddta.python`, `ddta.schema` e `ddta.reportRoot` individuano
l’interprete, il vocabolario generato e la destinazione dei report. Il report
va scritto fuori dalle radici del progetto e del framework.

Aprire la cartella del progetto con `code --extensionDevelopmentPath=<extension>`
(in una sessione di sviluppo). Associare `.ttl` al linguaggio `turtle`.
Utilizzare `Ctrl+Space` per richiedere i completamenti e il puntatore per Hover.
La Command Palette offre `DDTA: Analyze Entire Project`, `DDTA: Enable Contracts`
e `DDTA: Disable Contracts`. La modifica dell’attivazione vale per la sessione.
Il report Markdown è aperto in anteprima. Le diagnostiche semantiche sono
ancorate al documento, non alla posizione esatta della tripla.

### Verifica della sessione di esempio

`RUN_VSCODE.ps1` attiva `ddta.startupCheck` e `ddta.debugTrace` nella copia
di prova. Il canale Output **DDTA Language Server** registra l'avvio, la
risposta del server e i risultati delle verifiche. `DDTA: Check Test Session`
ripete la prova sul modello `measurement-demo` originale, con Contracts
abilitato. La prova non cambia i buffer e verifica i provider VS Code,
non la comparsa grafica del menu. Il report viene scritto nella destinazione
temporanea configurata. Per altri progetti lasciare `ddta.startupCheck`
disattivato. `ddta.debugTrace` è disattivato per impostazione predefinita;
per cambiare il tracciamento del server ricaricare la finestra.

Il file `editor-dependencies.json` identifica la dipendenza Turtle e la versione richiesta. Il profilo di prova installa e verifica la versione esatta. `syntax-probe.ttl` è un documento di prova escluso dalle fonti del modello.
