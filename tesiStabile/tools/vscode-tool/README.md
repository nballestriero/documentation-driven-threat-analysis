# DDTA — VS Code Tool

Infrastruttura comune di authoring e analisi. Documenti:
[Specifica](docs/DDTA_VSCODE.md), [Installazione e utilizzo](docs/DDTA_VSCODE_USAGE.md),
[Architettura interna](docs/DDTA_VSCODE_INTERNALS.md),
[Visualizzazione contestuale](docs/DDTA_VSCODE_VISUALIZATION.md).

## Avvio rapido (Windows x64)

Dalla radice della distribuzione DDTA (la cartella che contiene `tools/` e `ontologies/`), con
Python 3.11+, Node.js, npm e VS Code disponibili:

```powershell
$scripts = Join-Path (Get-Location).Path 'tools\vscode-tool\scripts'
& "$scripts\Install-DDTAEditor.ps1"
# Per un nuovo progetto documentale (directory ancora inesistente):
$project = Join-Path $env:USERPROFILE 'Documents\DDTAProjects\my-project'
& "$scripts\New-DDTAProject.ps1" -ProjectRoot $project
# Per aprire il nuovo progetto o un progetto gia configurato:
& "$scripts\Open-DDTAProject.ps1" -ProjectRoot $project
```

Installare una sola volta; creare ogni progetto soltanto alla sua inizializzazione.
Per le aperture successive usare soltanto `Open-DDTAProject.ps1`. Dopo una modifica del software del framework, chiudere
le finestre DDTA e usare `Install-DDTAEditor.ps1 -Update`. La
[guida di utilizzo](docs/DDTA_VSCODE_USAGE.md) spiega prerequisiti,
creazione di un esempio da zero, configurazione dei progetti, verifica
`-CheckOnly`, percorsi alternativi e risoluzione dei problemi.

## Componenti

`server/ddta_workspace` contiene il nucleo indipendente di gestione del progetto.
`tests/` contiene i test; `examples/` gli esempi permanenti. Il client VS Code e
il server LSP integrano i servizi di authoring e analisi.
L’analisi esplicita usa gli adattatori dei motori abilitati (Contracts, Vocabulary, SHACL, Patterns, Security) in processi separati e produce report JSON e Markdown. Le prove modificabili e gli output temporanei restano fuori
dal framework.

Il servizio `editing.py` offre completamento e hover su un vocabolario OWL
selezionato, senza avviare motori o modificare i documenti.

Il servizio Turtle esterno è un processo subordinato: non è un provider VS Code
concorrente. Le fonti selezionate possono essere file `.ttl` o documenti `.md`
con blocchi Turtle. Il filtro dei candidati RDF usa gli IRI, non le etichette.
L’esempio `examples/authoring-smoke/authoring.md` illustra le prove incrociate.

Il [progetto integrato di authoring](examples/authoring-project/README.md) riusa CORE e CRYPTOGRAPHY, con i quattro motori e prove TTL/Markdown. Preparare una nuova copia esterna mediante `prepare.py`; non modificare gli esempi ufficiali.

La metodologia documentale è attivabile esplicitamente nel profilo
progettuale mediante `documentation: {scope: complete}` oppure
`{scope: partial}`. L'assenza mantiene l'uso ontologico e semantico
indipendente. L'adattatore condivide gli snapshot Workspace e la guida
dichiarativa, espone lo stato interno e integra la pubblicazione delle
diagnostiche dei due validatori indipendenti nel Language Server unico.
La qualificazione GUI resta da completare.

Il comando `DDTA: Create Document` riutilizza i contratti, i candidati e
le bozze del Documentation Tool. L'autore conferma un'anteprima di sola
lettura prima della creazione esclusiva del file. Nessuna riserva di ID.

Per la procedura e i limiti vedere [la guida d'uso](docs/DDTA_VSCODE_USAGE.md).

Durante l'editing, Ctrl+Space nel blocco metadati DDTA propone chiavi,
valori dichiarati e riferimenti compatibili con il contratto corrente;
l'assistenza opera solo nei contesti semplici verificabili e lascia
inalterati i completamenti Turtle.

Le API server di navigazione, prospettive e composizione RDF sono
collegate ai comandi DDTA dell'editor.

`DDTA: Select Documents` presenta le selezioni e le visite documentali;
`DDTA: Compose Turtle` apre Turtle derivato e riepilogo delle evidenze;
`DDTA: Open View Source` permette di aprire una sorgente originale da
una di queste anteprime. I risultati sono virtuali e di sola lettura.
