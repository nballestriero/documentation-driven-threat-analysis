# DDTA — Utilizzo dell'infrastruttura di progetto

## Avvio rapido — ambiente Windows x64

L'ambiente editor è installato una volta e riutilizzato per più progetti. I
comandi seguenti si eseguono in PowerShell dalla radice della distribuzione
DDTA (nel repository, `tesiStabile`). Non richiedono archivi di collaudo
precedenti. Per l'uso autonomo delle API Python vedere le sezioni successive.

### Prima installazione

Prerequisiti: Windows x64, Python 3.11 o successivo, Node.js con npm e VS Code
con il comando `code` disponibile nel PATH. Servono accesso alla rete per
pip, npm e il Marketplace VS Code, e permessi di scrittura nella directory di
installazione. Non occorrono privilegi amministrativi per la destinazione
predefinita. Verificare i comandi prima di iniziare:

```powershell
python --version
node --version
npm --version
code --version
```

Dalla radice del framework, salvata qui in `$framework`:

```powershell
$framework = (Get-Location).Path
$scripts = Join-Path $framework 'tools\vscode-tool\scripts'
& "$scripts\Install-DDTAEditor.ps1"
```

Attendere `DDTA EDITOR INSTALLATION: PASS`. Il programma crea un ambiente
virtuale Python dedicato, installa le dipendenze dichiarate dai componenti,
controlla la compatibilità con `pip check`, compila il client TypeScript e
acquisisce il server Turtle autonomo nella versione dichiarata in
`tools/vscode-tool/editor-dependencies.json`, verificandone lo SHA256.
L'estensione del fornitore è acquisita separatamente e non viene attivata nel
profilo DDTA. La directory predefinita è `%LOCALAPPDATA%\DDTA\Editor`, fuori
dal repository. Non si installano dipendenze nei sorgenti stabili.

### Preparare un progetto di esempio da zero

L'esempio integrato riusa CORE e CRYPTOGRAPHY e permette di verificare le
funzioni di authoring e quattro motori. Creare una directory nuova, esterna
all'intero repository e all'ambiente editor; non modificare l'esempio
ufficiale. Il comando usa Python dell'installazione appena verificata:

```powershell
$installRoot = Join-Path $env:LOCALAPPDATA 'DDTA\Editor'
$installation = Get-Content -LiteralPath `
    (Join-Path $installRoot 'installation.json') -Raw | ConvertFrom-Json
$project = Join-Path $env:USERPROFILE `
    ('Documents\DDTAProjects\authoring-' + [guid]::NewGuid().ToString('N'))
& $installation.python -B `
    "$framework\tools\vscode-tool\examples\authoring-project\prepare.py" `
    $project
if ($LASTEXITCODE -ne 0) { throw 'Example preparation failed.' }
& "$scripts\Open-DDTAProject.ps1" -ProjectRoot $project -CheckOnly
& "$scripts\Open-DDTAProject.ps1" -ProjectRoot $project
```

La preparazione genera OWL, fonti normative, modello TTL/Markdown e i due
file YAML di configurazione. Il lanciatore verifica la configurazione prima
di avviare l'editor. `-CheckOnly` deve restituire `DDTA PROJECT CHECK: PASS`;
non crea directory di output né modifica le impostazioni del progetto.
L'apertura restituisce `DDTA PROJECT LAUNCH: PASS`: questo attesta il lancio,
non l'esito delle analisi o l'attivazione grafica. Autorizzare il workspace
solo se se ne considerano attendibili le fonti e il framework associato.
Aprire `model/characterization.md` o `model/probe.ttl`, osservare Problems,
provare Ctrl+Space e Hover, quindi eseguire dalla Command Palette
`DDTA: Analyze Entire Project`. Il report deve indicare modello completo,
conoscenza senza errori e i quattro motori `completed` (Contracts,
Vocabulary, SHACL, Patterns). Sono attesi anche finding didattici Contracts;
non correggerli tutti per ottenere artificialmente una prova positiva.
Verificare `nativeConforms` e `projectionComplete` per SHACL e un match per
ciascuno dei due pattern. Security non è attivo in questo esempio. Per le
prove dettagliate seguire [T01–T18](../examples/authoring-project/README.md).

### Aprire un proprio progetto

Un progetto è una cartella indipendente dal framework, non una sottocartella
del repository o dell'installazione. Il lanciatore non genera un progetto
vuoto e non sceglie automaticamente i moduli o i motori. Preparare i file
sorgente e i seguenti file nella radice del progetto:

| File | Responsabilità | Chi lo configura |
|---|---|---|
| `ddta-project.yaml` | Identità, framework, fonti, ontologie e conoscenza normativa | Autore del progetto |
| `analysis-profile.yaml` | Motori, attivazione, timeout e opzioni | Autore del progetto |
| `.vscode/settings.json` | Impostazioni tecniche VS Code; cinque chiavi DDTA gestite dal lanciatore | Lanciatore e utente per le altre impostazioni |
| `installation.json` | Contratto dell'ambiente attivo, nella directory di installazione (non nel progetto) | Installatore |

Per esempio, per un progetto minimale con sola ontologia CORE, copiare il
TTL CORE generato dall'Ontology Tool in `owl/core.ttl`, predisporre almeno
un documento sotto `model/` e creare `ddta-project.yaml` (sostituire il
percorso del framework con quello effettivo):

```yaml
project: my-project
frameworkRoot: 'C:/path/to/tesiStabile'
model:
  - model/*.ttl
  - model/*.md
knowledge: []
ontologyModules:
  core: owl/core.ttl
activeModules: [core]
```

Un esempio minimale di `analysis-profile.yaml` con Vocabulary attivo:

```yaml
engines:
  - id: vocabulary
    enabled: true
    timeout: 60
    options:
      controlledNamespaces:
        - 'https://w3id.org/ddta/core#'
```

Il `frameworkRoot` risolto deve coincidere con quello dell'installazione;
i glob sono relativi alla radice del progetto. Le fonti devono esistere
per poter effettuare l'analisi: il controllo preliminare verifica la lettura
strutturale delle configurazioni, non certifica la completezza o conformità
semantica. Per attivare altre ontologie, SHACL, Patterns o Security seguire
le rispettive guide e la sezione 2 di questo documento. I motori disponibili
sono registrati in `server/engines.json`, non nel lanciatore.

### Uso quotidiano e aggiornamento

Con `$scripts` come sopra e `$project` impostato al percorso del progetto:

```powershell
& "$scripts\Open-DDTAProject.ps1" -ProjectRoot $project
```

Per riaprire lo stesso progetto, chiudere la precedente finestra DDTA e
ripetere il comando. Non vengono effettuati download, compilazioni o
installazioni. Il lanciatore aggiorna le impostazioni soltanto se necessario;
`settingsChangeRequired: false` indica che erano già allineate. Non modifica
le fonti o le configurazioni semantiche. Conserva le altre chiavi di
`settings.json`, ma riserializza il JSON quando deve modificarlo: non conserva
necessariamente la formattazione. Attualmente accetta soltanto un oggetto
JSON rigoroso, senza commenti JSONC, virgole finali o chiavi duplicate.

Per aggiornare l'ambiente, chiudere tutte le finestre DDTA, aggiornare i
sorgenti del framework e poi eseguire:

```powershell
& "$scripts\Install-DDTAEditor.ps1" -Update
& "$scripts\Open-DDTAProject.ps1" -ProjectRoot $project
```

L'aggiornamento prepara una nuova release e pubblica il manifest attivo solo
al termine delle verifiche. Profilo, directory dei report e workspace di
servizio conservano il loro percorso. Alla prima apertura della nuova
release cambiano i percorsi gestiti di Python e del server Turtle;
`settingsChangeRequired: true` segnala la necessità di riallinearli. Le
release precedenti e quelle eventualmente incomplete non sono selezionate
automaticamente; non cancellare la release attiva. Non è previsto un comando
di rollback o pulizia automatica. Se cambia il software del framework,
aggiornare l'installazione; non aggirare il controllo del fingerprint. La
modifica della sola documentazione o dei progetti non richiede reinstallazione.

Entrambi gli script accettano `-InstallRoot` per un percorso persistente
alternativo, `-FrameworkRoot` per indicare esplicitamente la radice della
distribuzione e `-Python` per scegliere l'interprete che esegue lo script.
Usare le stesse radici per installazione e apertura. Se si cambia
`-InstallRoot`, leggere `installation.json` da quella directory anche per
preparare l'esempio. `-Update` opera su un'installazione già pubblicata,
`-CheckOnly` sul lanciatore. Non utilizzare la stessa directory di
installazione per framework differenti.

### Risoluzione dei problemi

| Sintomo | Verifica e intervento |
|---|---|
| `python`, `node`, `npm` o `code` non trovato | Installare il prerequisito e verificare PATH in una nuova PowerShell. |
| Compilazione fallita o dipendenze mancanti | Leggere l'errore di pip/npm; ripetere l'installazione o l'aggiornamento appropriato dopo la correzione. Non compilare nei sorgenti stabili. |
| Fingerprint incompatibile | Chiudere DDTA e usare `Install-DDTAEditor.ps1 -Update`; verificare che `frameworkRoot` del progetto indichi la stessa distribuzione. |
| Binario Turtle non verificato | Controllare versione e SHA256 nel manifest; ripristinare mediante l'installatore. Non sostituire il digest con quello di un binario sconosciuto. |
| Estensione Turtle concorrente | Disattivare/rimuovere l'estensione del fornitore dal solo profilo DDTA (il controllo del lanciatore richiede che non sia installata in quel profilo); lasciare invariato il profilo VS Code personale. |
| Workspace non attendibile | Verificare le fonti e autorizzarlo esplicitamente solo se fidato. |
| Settings non validi | Salvare una copia e correggere manualmente il JSON del progetto; il lanciatore non lo sovrascrive in caso di sintassi non supportata. |
| Report output must be outside source trees | Usare i percorsi esterni gestiti dal lanciatore; non impostare il report dentro progetto o framework. |
| Installazione in corso | Chiudere eventuali installatori ancora attivi. Se un arresto anomalo ha lasciato `.install.lock`, verificarne il PID e rimuoverlo soltanto quando nessun installatore è in esecuzione. |
| Editor aperto ma servizi assenti | Controllare workspace trust, finestra DDTA corretta, Output/Problems e il risultato di Analyze Entire Project; un modello sintatticamente incompleto sospende le analisi semantiche. |

Il collaudo Windows x64 ha verificato prima installazione, apertura,
analisi dei quattro motori dell'esempio, riapertura e aggiornamento a parità
di sorgenti. I test automatici simulano le utility esterne e verificano
anche rifiuto delle configurazioni non valide e pubblicazione sicura della
release; non costituiscono una qualificazione grafica generale. Le versioni
Python/npm risolte sono registrate nell'ambiente, ma la procedura non è un
build riproducibile byte per byte.

## 1. Requisiti per l'uso autonomo delle API

Python 3.11 o successivo, RDFLib, PyYAML, jsonschema e il servizio comune
Markdown/YAML (ddta-yaml 0.3.0). Dalla radice del componente
`<DDTA_ROOT>/tools/vscode-tool`, installare le dipendenze nell'ambiente Python
scelto (`python -m pip install -e ../common -r server/requirements.txt`). Non occorre VS Code
per usare il nucleo di indicizzazione.

## 2. Configurazione e lettura

`examples/contract-project/ddta-project.yaml` seleziona i file di modello e
conoscenza con glob relativi alla radice del progetto. `frameworkRoot` identifica
il framework; il nucleo non carica automaticamente ontologie da tale radice.
Per usare una copia esterna, aggiornare il percorso. I glob devono essere
relativi e non contenere `..`. Il supporto riguarda file Turtle e Markdown selezionati esplicitamente.

Eseguire da PowerShell nella cartella del componente:

```powershell
$previous = $env:PYTHONPATH
try {
    $env:PYTHONPATH = (@((Resolve-Path .\server).Path, (Resolve-Path ..\common).Path) -join [IO.Path]::PathSeparator)
    python -B -m unittest discover -s tests -p test_workspace.py -v
} finally {
    $env:PYTHONPATH = $previous
}
```

Esempio API Python (con `server` e `../common` nel percorso dei moduli):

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
L’API di indicizzazione è utilizzabile anche senza avviare il client LSP.

### Conoscenza normativa esplicita

Per selezionare più moduli utilizzare un file `ddta-project.yaml` con le dichiarazioni aggiuntive seguenti. I percorsi sono relativi alla radice del progetto e identificano OWL Turtle già generati o forniti; l'esempio presuppone che tali file esistano nella copia di lavoro.

```yaml
project: measurement-demo
frameworkRoot: ../../../..
model:
  - model/*.ttl
  - model/*.md
knowledge:
  - knowledge/global/*.ttl
ontologyModules:
  core: owl/core.ttl
  process: owl/process.ttl
  cryptography: owl/cryptography.ttl
activeModules: [core, cryptography]
moduleKnowledge:
  cryptography:
    - knowledge/cryptography/*.ttl
    - knowledge/cryptography/*.md
```

`ontologyModules` e `activeModules` devono comparire insieme. Il catalogo è non vuoto, mentre la selezione può essere vuota. I moduli disponibili sono riconosciuti anche se inattivi. Le sorgenti OWL non devono ricadere nei glob di `model` o `knowledge`. `knowledge` è globale; `moduleKnowledge` include solo le fonti dei moduli attivi. Non usare un glob globale che includa anche i riferimenti di moduli inattivi. Il `frameworkRoot` identifica anche il Vocabulary Tool. Nessun `owl:imports` viene risolto o seguito automaticamente. Se il progetto non dichiara moduli, la vista OWL è vuota. Anche un singolo file OWL si seleziona mediante `ontologyModules` e `activeModules`.

```python
from ddta_workspace import ContextResolver, KnowledgeService

service = KnowledgeService(index.config)
context = ContextResolver(index, service).resolve("project")
assert context.knowledge is not None and context.knowledge_error is None
print(context.knowledge.revision, context.knowledge.active_modules)
ontology = context.knowledge.ontology_graph()
references = context.knowledge.reference_graph()
```

La revisione identifica il contenuto catturato. Le copie dei grafi possono essere modificate dal chiamante senza alterare la conoscenza condivisa. Il caricamento di un nuovo OWL attivo avviene al rilevamento della modifica del file; `DDTA: Reload Knowledge` forza il ricaricamento dei file OWL e aggiorna i riferimenti da disco preservando i buffer aperti. Se il caricamento fallisce, l'editing conserva l'ultima conoscenza valida e le analisi risultano incomplete. Un OWL inattivo modificato rende il catalogo disponibile non aggiornato (`catalogDirty` nel responso `ddta/health`); ricaricare prima di consultare il nuovo catalogo. Il Vocabulary Validator, se abilitato nel profilo, resta `incomplete` fino al reload; Contracts può usare la vista attiva valida. Il profilo esplicito `vocabulary` e le opzioni `controlledNamespaces` sono descritti in [DDTA_VOCABULARY_USAGE.md](../../vocabulary-tool/docs/DDTA_VOCABULARY_USAGE.md). Cambi al file di configurazione richiedono riavvio della sessione. Non sono ancora generati automaticamente OWL da Markdown; SHACL e Patterns possono essere acquisiti esplicitamente nel contesto.

## 3. Verifica di compatibilità con Contracts

`test_contract_input.py` usa la facciata pubblica `ddta_ontology.reference_comparison.compare` e gli esempi originali. Per eseguirlo, rendere disponibili `ontology-tool` e `diagnostic-tool` nel percorso dei moduli Python, e impostare `DDTA_ONTOLOGY_TOOL` alla radice di `ontology-tool`. Verifica uguaglianza delle triple e dei risultati strutturati nei modi explore ed explicit, nonché il caso corretto nel buffer non salvato.

## 4. Analisi esplicita

Il profilo `analysis-profile.yaml` seleziona i motori e le opzioni.
Con `server` e `../common` nel percorso dei moduli Python e `frameworkRoot` correttamente
configurato, eseguire:

```powershell
python -B -m ddta_workspace.cli --project $project --output $output
```

`$project` indica la radice del progetto e `$output` una directory temporanea
esterna al progetto e al framework. Il comando restituisce i percorsi del
report JSON e Markdown. Il codice di uscita segnala un’analisi incompleta o
un errore tecnico; le severità semantiche non determinano automaticamente
il blocco. I report non vengono aperti automaticamente in assenza del client. Il manifest fidato del framework `tools/vscode-tool/server/engines.json` registra i motori; il profilo di progetto li attiva. In una distribuzione isolata dell’estensione, copiare la directory `tools/common` accanto a `server` (non nel progetto); `frameworkRoot` continua a identificare la sorgente del manifest e delle dipendenze del worker.

## 5. Assistenza ontologica mediante API

`EditingService(index, schema)` riceve un indice aggiornato e un grafo OWL
esplicitamente selezionato. Il grafo può essere generato dalla documentazione
ontologica tramite Ontology Tool in una directory temporanea. Questa è l'API autonoma per test o uso esplicito. Nel server LSP `EditingService.set_knowledge()` riceve invece la stessa vista attiva di `ContextResolver`/Contracts; non apre uno schema indipendente.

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

La procedura ordinaria è l'Avvio rapido. Per diagnosi o sviluppo, il client
TypeScript usa `vscode-languageclient`; va compilato in una copia esterna
ai sorgenti con `npm install` (oppure `npm ci` se è presente il lockfile)
e `npm run compile`. La copia contiene `extension`, `server` e `common`
allo stesso livello, oltre a `editor-dependencies.json`. Le dipendenze
Python e i worker devono essere coerenti con il framework. Il server Turtle
è un processo subordinato, non un provider VS Code concorrente.

Per esaminare la configurazione tecnica prodotta dal lanciatore usare
`-CheckOnly`, che stampa i percorsi, le impostazioni gestite e gli argomenti
di avvio senza scriverli. La procedura manuale equivalente, utilizzando
un'installazione già verificata, consiste nel leggere il manifest, impostare
le cinque chiavi riportate dal controllo e invocare `code` con profilo e
estensioni isolati. Per esempio, nella sessione PowerShell dell'Avvio rapido:

```powershell
$installation = Get-Content -LiteralPath `
    (Join-Path $installRoot 'installation.json') -Raw | ConvertFrom-Json
& "$scripts\Open-DDTAProject.ps1" -ProjectRoot $project -CheckOnly
```

Le cinque chiavi da riportare in `.vscode/settings.json` sono
`ddta.python`, `ddta.externalServer`, `ddta.externalRoot`,
`ddta.reportRoot` e `ddta.startupCheck` (false). Usare i valori assoluti
mostrati dal controllo, preservando le altre impostazioni; per le due
radici di output creare le directory indicate, esterne al progetto e al
framework. Non copiare letteralmente percorsi di un'altra installazione.
Quindi, soltanto dopo avere verificato configurazione e percorsi:

```powershell
& $installation.code `
    --user-data-dir $installation.editorProfile `
    --extensions-dir $installation.editorExtensions `
    --new-window `
    "--extensionDevelopmentPath=$($installation.extension)" `
    $project
```

Il lanciatore ordinario è preferibile perché verifica il contratto e
aggiorna le impostazioni in modo coerente. Non installare l'estensione
Turtle concorrente nel profilo DDTA. Aprire una sola cartella attendibile;
il client associa `.ttl` a `turtle` e `.md` a `markdown`.
Utilizzare `Ctrl+Space` per richiedere i completamenti e il puntatore per Hover.
La Command Palette offre `DDTA: Analyze Entire Project` e
`DDTA: Manage Analysis Engines`. Selezionare un motore per invertire il suo
stato di attivazione nella sessione. La lista è ricavata da `engines.json`,
non da nomi incorporati nel client. Il file `analysis-profile.yaml` resta la
configurazione persistente: selezione iniziale, timeout e opzioni. Il comando
non lo riscrive; al riavvio si ripristina il profilo. Un motore registrato ma
assente dal profilo è inizialmente disattivato; l'attivazione esplicita usa
le opzioni vuote e il timeout predefinito di `EngineRequest` (30 s).
Un motore configurato ma non registrato può essere disattivato, non attivato.
Il comando di analisi globale usa la selezione corrente della sessione.
Il report Markdown è aperto in anteprima. Le diagnostiche semantiche con evidenze verificabili sono ancorate al termine RDF coinvolto; se la posizione non è disponibile viene indicata esplicitamente la localizzazione documentale o il contesto di analisi.

### Verifica della sessione di esempio

Il progetto integrato corrente si prepara e si apre seguendo l'Avvio rapido;
il [percorso T01–T18](../examples/authoring-project/README.md) approfondisce le
prove. I risultati automatici non qualificano l'interfaccia. Lasciare
`ddta.startupCheck` disattivato: `DDTA: Check Test Session` è destinato soltanto
all'esempio measurement-demo, non al progetto integrato. Per quel test dedicato,
i buffer vengono modificati e ripristinati senza salvare. `ddta.debugTrace` è
disattivato per impostazione predefinita; per cambiare il tracciamento del server
ricaricare la finestra.

Il file `editor-dependencies.json` identifica il server autonomo e la versione
richiesta. Per Windows x64 viene verificato anche lo SHA256 del binario.
L’installazione della relativa estensione, se necessaria per recuperare il
binario, avviene in una directory delle dipendenze separata dal profilo editor.
Il server restituisce la versione durante `initialize`; una versione diversa
non viene considerata disponibile. Il profilo di prova riusa soltanto gli
asset dichiarativi di linguaggio disponibili, senza attivare l’estensione.
Nella sessione isolata sono disattivati i suggerimenti nativi di parole e
snippet per Turtle e Markdown, anche fuori dalle regioni Turtle; il normale
editing Markdown strutturale non viene sostituito dal servizio DDTA.

### Dichiarazioni Turtle in un documento Markdown

Aggiungere al campo `model` o `knowledge` del file `ddta-project.yaml` il
percorso relativo del documento. Per esempio, un modello distribuito fra file
Turtle e un Markdown selezionato:

```yaml
model:
  - model/*.ttl
  - model/authoring.md
knowledge:
  - knowledge/*.ttl
```

Il documento selezionato contiene dichiarazioni in blocchi di codice con
info string esattamente `turtle`. Le fence sono a colonna zero, non annidate,
e ciascun blocco dichiara i prefissi necessari. Non includere come fonte un
manuale che contiene frammenti Turtle puramente illustrativi. Per esempio,
una fence `text` può mostrare un frammento senza indicizzarlo. Una fence Turtle
non chiusa rende incompleta l’analisi; il suo contenuto resta disponibile al
completamento. Non è previsto il supporto ai blocchi annidati o indentati.

Aprire `model/authoring.md` e seguire le prove A–E. Il primo blocco contiene
la dichiarazione concreta di `Result`: la modifica da `Pressure` a
`Temperature` senza salvare aggiorna l’analisi Contracts. Il secondo blocco
verifica suggerimenti, Hover, posizioni e sintassi. La diagnostica sintattica
è localizzata nella regione; le diagnostiche Contracts utilizzano le evidenze RDF e possono evidenziare i termini specifici. Gli esercizi non verificano ancora il
completamento specialistico basato sui Reference Contracts.

## Verifica degli errori sintattici (WP02)

In una copia di prova del progetto integrato, sostituire un prefisso valido usato in una tripla con un prefisso non dichiarato. Problems deve mostrare l’errore di parsing nella posizione verificabile; le diagnostiche semantiche del modello incompleto vengono sospese. Spostare la tripla e controllare che la posizione segua la modifica. Ripristinare il prefisso senza salvare: l’errore sintattico scompare e le diagnostiche semantiche applicabili ricompaiono. Il range può evidenziare un solo carattere; una posizione non verificabile è segnalata a livello documentale. La presenza di un errore sintattico non implica la perdita del completamento tollerante.

Con `DDTA: Manage Analysis Engines` è possibile disattivare e riattivare singolarmente i motori nella sessione, senza riscrivere il profilo su disco. Nel WP02 sono stati verificati direttamente Vocabulary, Security e Contracts. Il contatore Problems può eccedere le righe visibili quando più finding proiettano diagnostiche sovrapposte (WP02-BUG-03); consultare il report strutturato per distinguere le evidenze. Il difetto è non bloccante e resta aperto.

## Verifica delle posizioni semantiche

Nel documento modificabile `examples/authoring-smoke/authoring.md` sono riportati gli esercizi F–K. La mappa segue anche modifiche non salvate di soli spazi, indentazione e a capo. Dopo il debounce e la nuova analisi, controllare che il range evidenzi lo stesso termine nella nuova posizione. L'analisi non modifica la severità; con la politica di design `INVALID-STRUCTURE` può essere un hint, quindi verificare anche la finestra Problems e il testo selezionato, non soltanto il colore della sottolineatura. In presenza di evidenze multiple, ogni posizione primaria mostra la stessa diagnostica e collega le altre posizioni. Le evidenze di contesto nel riferimento non producono un secondo errore. Un blocco sintatticamente incompleto non conserva la mappa precedente. Le strutture anonime complesse possono ancora richiedere una localizzazione documentale.


Per attivare il candidato SHACL seguire [la configurazione SHACL](../../shacl-tool/docs/DDTA_SHACL_USAGE.md): aggiungere le shape selezionate a `ddta-project.yaml` e il motore `shacl` al profilo. Il report JSON distingue l’errore per componente (`knowledgeComponents`), la conformità nativa e la completezza della proiezione. Il collaudo grafico WP02 ha verificato la conoscenza normativa attiva, la scomparsa della violazione dopo una correzione non salvata e la permanenza delle diagnostiche SECURITY indipendenti. Vedere il [Collaudo WP02](DDTA_WP02_QUALIFICATION.md).


Per attivare Patterns seguire [la configurazione del tool](../../pattern-tool/README.md#integrazione-nel-framework-ddta). Il profilo usa `id: patterns`; il report JSON contiene i risultati nativi e le evidenze dei match. Le occorrenze non vengono pubblicate come errori in Problems. Nel WP02 sono stati verificati i match nel report e il loro impiego in SECURITY; l’interfaccia di navigazione delle occorrenze non è qualificata da tali prove.


### Collaudo integrato SECURITY

Il [Collaudo WP02](DDTA_WP02_QUALIFICATION.md) documenta anche l'integrazione
SECURITY con il modello plate-gate e le diagnostiche indipendenti. Il progetto
di esempio T01–T18 non abilita Security. Per un progetto con Security occorre
configurare esplicitamente le fonti e il profilo secondo le guide del motore;
installazione e apertura dell'editor seguono la stessa procedura ordinaria.
Il comando generale di analisi non riscrive il profilo.
