# DDTA — Utilizzo dell'infrastruttura di progetto

## Avvio rapido — ambiente Windows x64

L'ambiente editor è installato una volta e riutilizzato per più progetti. I
comandi seguenti si eseguono in PowerShell dalla radice della distribuzione
DDTA (la cartella che contiene `tools/` e `ontologies/`). Non richiedono archivi di collaudo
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

### Creare un nuovo progetto

Dopo la prima installazione, predisporre un progetto documentale con il
comando seguente. La directory deve essere nuova, esterna al repository
del framework e all'installazione; le eventuali directory padre mancanti
vengono create.

```powershell
$project = Join-Path $env:USERPROFILE 'Documents\DDTAProjects\my-project'
& "$scripts\New-DDTAProject.ps1" -ProjectRoot $project
```

Il nome della directory è l'identificativo iniziale del progetto; è possibile
specificarne uno diverso con `-ProjectName`. Il comando genera unicamente
`ddta-project.yaml` e `analysis-profile.yaml` a partire dai template
in `tools/vscode-tool/templates/document-project/`. Imposta automaticamente
`frameworkRoot` rispetto alla directory del progetto quando possibile,
altrimenti usa il percorso assoluto (ad esempio per unità Windows diverse).
Il template attiva i servizi documentali con `scope: complete`, seleziona
`PROJECT_FRAMING.md` e i glob MR, DEC, FR e SR, ma non crea tali documenti.
La conoscenza, i moduli ontologici e la lista dei motori sono inizialmente
non selezionati. Non vengono creati report, copie dell'ontologia o
impostazioni VS Code.

`DDTA PROJECT CREATE: PASS` attesta la creazione e il superamento del
controllo preliminare canonico dell'editor già installato, non l'esecuzione
di analisi. Il comando rifiuta una directory esistente, anche vuota,
e un'installazione incompatibile; non usa una modalità di sovrascrittura.
In caso di errore esaminare la diagnostica prima di riprovare.

Per aprire il progetto appena creato:

```powershell
& "$scripts\Open-DDTAProject.ps1" -ProjectRoot $project
```

L'apertura configura le sole impostazioni tecniche gestite. Usare
`DDTA: Create Document` per introdurre Project Framing e, quando pertinenti,
i documenti successivi. Non è necessario copiare file da un esempio né
generare anticipatamente ontologie o avviare motori.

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

### Esempio documentale progressivo: Plate Gate

Per costruire un progetto iniziando dalla sola documentazione, seguire il
[percorso Plate Gate](../../../examples/plate-gate/diario/DDTA_DIARIO_DI_BORDO_PLATE_GATE.md).
I due file di configurazione iniziali consentono di attivare i servizi documentali
anche in assenza di ontologie, dichiarazioni Turtle e richieste ai motori.
I file distribuiti sono riferimenti riproducibili; l'authoring si svolge in una
copia esterna.

### Aprire un proprio progetto

Un progetto è una cartella indipendente dal framework, non una sottocartella
del repository o dell'installazione. Per un nuovo progetto documentale usare
[Creare un nuovo progetto](#creare-un-nuovo-progetto). Per un progetto già
configurato o per una copia di un esempio, aprire la relativa directory di
lavoro esterna. Il lanciatore non genera documenti e non sceglie
automaticamente i moduli o i motori. I file seguenti definiscono le
responsabilità della configurazione:

| File | Responsabilità | Chi lo configura |
|---|---|---|
| `ddta-project.yaml` | Identità, framework, fonti, ontologie e conoscenza normativa | Autore del progetto |
| `analysis-profile.yaml` | Motori, attivazione, timeout e opzioni | Autore del progetto |
| `.vscode/settings.json` | Impostazioni tecniche VS Code; sei chiavi gestite dal lanciatore (cinque DDTA e una Markdown) | Lanciatore e utente per le altre impostazioni |
| `installation.json` | Contratto dell'ambiente attivo, nella directory di installazione (non nel progetto) | Installatore |

#### Configurazione del progetto

Il manifest `ddta-project.yaml` contiene quattro campi obbligatori e
consente di attivare esplicitamente le capacità necessarie al progetto.

| Campo | Funzione |
|---|---|
| `project` | Identificativo testuale del progetto. Non assegna automaticamente un namespace RDF. |
| `frameworkRoot` | Radice della distribuzione DDTA utilizzata. Un percorso relativo è risolto rispetto alla radice del progetto. |
| `model` | Uno o più percorsi o glob relativi per individuare le sorgenti del modello progettuale (Markdown e Turtle). La lista deve essere non vuota, ma i file selezionati possono non esistere ancora durante l'avvio di un progetto. |
| `knowledge` | Percorsi o glob relativi per le fonti di conoscenza di riferimento selezionate esplicitamente. Può essere una lista vuota. |
| `documentation` (facoltativo) | Configura il servizio documentale; si veda [Attivazione esplicita dei servizi documentali](#attivazione-esplicita-dei-servizi-documentali). |
| `ontologyModules`, `activeModules` (facoltativi) | Dichiarano e selezionano insieme i moduli ontologici. Si veda [Conoscenza normativa esplicita](#conoscenza-normativa-esplicita). |

I percorsi sono indipendenti dalla directory corrente del terminale. Le
sorgenti non ricevono implicitamente il ruolo di modello o di conoscenza
dalla loro posizione o dal loro nome. Il medesimo file non può essere
acquisito con entrambi i ruoli. La posizione del framework non implica
il caricamento di tutte le ontologie o di tutti i motori: la configurazione
progettuale e il profilo di analisi rendono esplicite queste scelte.

Per esempio, per un progetto minimale con sola ontologia CORE, copiare il
TTL CORE generato dall'Ontology Tool in `owl/core.ttl`, predisporre almeno
un documento sotto `model/` e creare `ddta-project.yaml` (nell'esempio la distribuzione si trova nella cartella sorella `ddta/`; adattare il
percorso alla collocazione effettiva):

```yaml
project: my-project
frameworkRoot: '../ddta'
model:
  - model/*.ttl
  - model/*.md
knowledge: []
ontologyModules:
  core: owl/core.ttl
activeModules: [core]
```

Il `frameworkRoot` può essere assoluto o relativo alla radice del progetto, non alla
directory corrente del terminale. Il percorso risolto deve coincidere con quello
dell'installazione. Nei progetti di esempio distribuiti con DDTA si preferisce un
riferimento relativo, indipendente dal nome della distribuzione e dalla macchina.
Quando si prepara una copia di lavoro esterna, adattare tale riferimento
alla distribuzione installata, predisporre gli eventuali TTL normativi
richiesti secondo le istruzioni dell'esempio e verificare con `-CheckOnly`. Non trasferire al
progetto distribuito i riferimenti locali o il file `.vscode/settings.json` generato
dal lanciatore; le impostazioni tecniche vengono ricreate nella copia di lavoro.
I glob `model` e `knowledge` sono relativi alla radice del progetto. Le fonti devono esistere
per poter effettuare l'analisi: il controllo preliminare verifica la lettura
strutturale delle configurazioni, non certifica la completezza o conformità
semantica. Per attivare altre ontologie, SHACL, Patterns o Security seguire
le rispettive guide e [Conoscenza normativa esplicita](#conoscenza-normativa-esplicita).

#### Prima attivazione di un'ontologia

In un progetto avviato con il solo Project Framing, le ontologie
possono essere assenti. Prima di introdurre dichiarazioni RDF che
utilizzano il vocabolario DDTA, generare e configurare i moduli
necessari. Non è richiesta la selezione di tutti i moduli.

Per CORE, con `$framework` e `$project` corrispondenti alle radici
della distribuzione e del progetto di lavoro:

```powershell
python -B "$framework\tools\ontology-tool\ontology_from_md.py" `
    --source "$framework\ontologies\core\DDTA_CORE.md" `
    --generate `
    --output-dir "$project\owl"
```

Usare l'ambiente Python che dispone delle dipendenze dell'[Ontology Tool](../../ontology-tool/README.md#installazione).
Dopo la generazione e la verifica dell'esito positivo, integrare
`ddta-project.yaml` come nell'esempio precedente, mantenendo i
percorsi dei documenti di modello e dichiarando il modulo CORE con
`ontologyModules: {core: owl/core.ttl}` e `activeModules: [core]`.
Non duplicare questi campi se il manifest li contiene già.
Se l'OWL è già presente, usare `--check` anziché `--generate`
per confrontarlo con la fonte normativa senza modificarlo.

Salvare il manifest e ricaricare la finestra con
`Developer: Reload Window` (oppure riaprire il progetto con il
lanciatore). Il Registry acquisisce i moduli configurati; la
presenza del prefisso nel Turtle non è una selezione ontologica.
Quando il documento contiene un modello RDF, è possibile aprire
`DDTA: Open Contextual Authoring` e
`DDTA: Open Context Visualization`. Il Visualization Tool
richiede un vocabolario disponibile con almeno una guida
grafica associata. L'attivazione di un motore di analisi non è
necessaria per questa operazione.

Il [caso Plate Gate](../../../examples/plate-gate/diario/DDTA_DIARIO_DI_BORDO_PLATE_GATE.md#diario-mr001-attivazione-core)
mostra l'applicazione della procedura alla prima responsabilità
di un nuovo progetto.

#### Profilo di analisi

Il file `analysis-profile.yaml` contiene la lista `engines`: ogni voce
identifica un motore e può indicare se è abilitato, il tempo massimo di
esecuzione in secondi e le opzioni previste dal motore stesso. I motori
disponibili sono registrati in `server/engines.json`, non nel lanciatore.
La configurazione del progetto seleziona la conoscenza; il profilo
seleziona invece le richieste di analisi.

Per iniziare un progetto con i soli servizi documentali, senza richiedere
ancora l'esecuzione di motori, è valido:

```yaml
engines: []
```

L'attivazione esplicita della metodologia documentale, mediante
`documentation` in `ddta-project.yaml`, è indipendente dalla lista
dei motori. I controlli documentali rimangono disponibili. Non si
dichiara in questa fase alcuna proprietà di sicurezza del sistema.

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

#### Impostazioni editor

Il file `.vscode/settings.json` della copia di lavoro contiene le
impostazioni tecniche gestite dal lanciatore e le eventuali altre
preferenze del progetto VS Code. Può contenere percorsi specifici
dell'installazione locale. Non è un documento del modello DDTA.
Per l'aggiornamento di tali impostazioni e dell'installazione vedere
[Uso quotidiano e aggiornamento](#uso-quotidiano-e-aggiornamento).

### Uso quotidiano e aggiornamento

Con `$scripts` come sopra e `$project` impostato al percorso del progetto:

```powershell
& "$scripts\Open-DDTAProject.ps1" -ProjectRoot $project
```

Per riaprire lo stesso progetto, chiudere la precedente finestra DDTA e
ripetere il comando. Non vengono effettuati download, compilazioni o
installazioni. Il lanciatore aggiorna le impostazioni soltanto se necessario;
`settingsChangeRequired: false` indica che erano già allineate. Non modifica
le fonti o le configurazioni semantiche. La preferenza Markdown gestita
`markdown.preview.openMarkdownLinks` viene impostata a `inEditor` nel
workspace DDTA anche se prima valeva inPreview. Questo riguarda tutte
le preview Markdown di quel workspace, non la configurazione User.
Conserva le altre chiavi di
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
| `No graphics guides for the available project vocabulary` | Verificare che il manifest dichiari un vocabolario disponibile con guida grafica corrispondente. Generare e attivare CORE se pertinente, poi ricaricare la finestra; si veda [Prima attivazione di un'ontologia](#prima-attivazione-di-unontologia). |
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
Markdown/YAML/RDF (ddta-yaml 0.5.0). Dalla radice del componente
`<DDTA_ROOT>/tools/vscode-tool`, installare le dipendenze nell'ambiente Python
scelto (`python -m pip install -e ../common -r server/requirements.txt`). Non occorre VS Code
per usare il nucleo di indicizzazione.

## 2. Configurazione e lettura

`examples/contract-project/ddta-project.yaml` seleziona i file di modello e
conoscenza con glob relativi alla radice del progetto. `frameworkRoot` identifica
il framework; un percorso relativo è risolto a partire dalla radice del progetto.
Il nucleo non carica automaticamente ontologie da tale radice. Per usare una
copia esterna, aggiornare il percorso. I glob devono essere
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
le sei chiavi riportate dal controllo e invocare `code` con profilo e
estensioni isolati. Per esempio, nella sessione PowerShell dell'Avvio rapido:

```powershell
$installation = Get-Content -LiteralPath `
    (Join-Path $installRoot 'installation.json') -Raw | ConvertFrom-Json
& "$scripts\Open-DDTAProject.ps1" -ProjectRoot $project -CheckOnly
```

Le sei chiavi da riportare in `.vscode/settings.json` sono
`ddta.python`, `ddta.externalServer`, `ddta.externalRoot`,
`ddta.reportRoot`, `ddta.startupCheck` (false) e
`markdown.preview.openMarkdownLinks` (inEditor). Usare i valori assoluti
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

## Attivazione esplicita dei servizi documentali

La configurazione del progetto può includere:

```yaml
documentation:
  scope: complete
```

Omettere la chiave documentation per non adottare la metodologia
documentale. È ammesso anche scope: partial quando si desidera operare
su un perimetro incompleto. La configurazione è letta all'apertura del
progetto; per cambiarla riaprire la sessione. Non sono previste ulteriori
impostazioni o cambi automatici di scope.

Includere nelle voci model i percorsi o glob di tutti i documenti
metodologici desiderati, compreso PROJECT_FRAMING.md nella radice e
le cartelle delle categorie dichiarate nella guida. Il perimetro
complete va dichiarato soltanto quando model rappresenta l'intera
documentazione da verificare. Indica il perimetro documentale corrente,
non che il progetto sia terminato o che tutti i documenti siano conformi.
Il perimetro partial non consente di concludere, dalla sola assenza di una
violazione, che l'intero progetto rispetti i vincoli globali. Esempio di sole voci pertinenti,
da adattare al resto della configurazione esistente:

```yaml
model:
  - PROJECT_FRAMING.md
  - MR/*.md
  - DEC/*.md
  - FR/*.md
  - SR/*.md
  - model/*.ttl
documentation:
  scope: complete
```

Non copiare implicitamente le sorgenti knowledge nel modello. La guida
viene acquisita dal framework configurato, non da una copia del progetto.
Le categorie non sono cablate nel codice dell'editor: l'esempio mostra
i glob delle categorie correnti, che il progettista può estendere al
perimetro selezionato. L'endpoint di stato del server è disponibile agli
adattatori; le diagnostiche sono pubblicate mediante il meccanismo LSP
esistente. I comandi di creazione, navigazione e composizione sono disponibili.

### Diagnostiche documentali

Con il servizio attivo, le diagnostiche hanno sorgente `DDTA structure`
o `DDTA relations`. Sono aggiornate anche durante le modifiche non salvate.
Per esempio, un parent inesistente viene segnalato sul riferimento scritto
nel documento; le dichiarazioni pertinenti, se disponibili, compaiono come
informazioni correlate. La correzione rimuove il risultato non più valido.
Le politiche diagnostiche del framework determinano la severità.

Un problema di progetto senza sorgente primaria (per esempio un documento
obbligatorio assente in scope complete) è disponibile nel log LSP e
nello stato interno del servizio, non come sottolineatura su un file
estraneo. Uno span non disponibile su un documento esistente è distinto
mediante il prefisso Document-level. Le politiche o la guida modificate
sono rilette alla successiva pubblicazione o richiesta di stato; per
forzare una nuova sessione si può riaprire il progetto.

La metodologia è indipendente dai controlli semantici Turtle: un errore
di sintassi può sospendere questi ultimi secondo il comportamento già
descritto, senza impedire l'analisi documentale della parte Markdown.
Questa integrazione è verificata dal lato server; il collaudo GUI è ancora da effettuare.

### Generazione assistita

Il Language Server espone già agli adattatori il catalogo dichiarativo,
le proposte di identificativi, i riferimenti osservati e la generazione
di bozze in memoria. Per esempio, una Decision mostra le alternative
della stessa progressione e i parent ammessi dal contratto corrente.
La bozza di un FR include le sezioni obbligatorie, ma una Verification
vuota rimane incompleta; non viene inventato il testo di una condizione.

Una proposta non è una prenotazione: anche i riferimenti a identità
ancora assenti sono esposti al consumatore. Con scope partial,
l'identificativo deve essere scelto manualmente quando la proposta
automatica non è disponibile. Se durante la selezione viene modificato
un sorgente o la guida, la selezione deve essere ripetuta.
Le API di catalogo, candidati e bozza rimangono di sola lettura rispetto ai sorgenti.

### Creazione guidata nell'editor

Nel progetto attendibile con metodologia documentale attiva, aprire la
palette (Ctrl+Shift+P) e scegliere `DDTA: Create Document`.

1. Scegliere una categoria dichiarata oppure il documento di progetto, se
   non ancora osservato.
2. Scegliere una proposta di ID o immetterne uno esplicito, poi compilare
   i campi richiesti. Sono offerti i riferimenti osservati compatibili;
   è possibile immettere riferimenti manualmente.
3. Scegliere le sezioni opzionali, eventuali sezioni aggiuntive e il blocco
   Turtle se consentiti. Le sezioni obbligatorie sono generate dal servizio.
4. Esaminare il Markdown in un editor virtuale di sola lettura. Confermare
   con Create document nella notifica oppure annullare.
5. Il nuovo file viene aperto e l'indice viene aggiornato. Le diagnostiche
   restano indipendenti e possono segnalare contenuti ancora incompleti.

Il percorso è determinato dalla guida, non da una cartella scelta liberamente.
Deve essere incluso dai glob model (per esempio `**/*.md` o un glob
specifico di categoria) e non da knowledge o da sorgenti normative.
Il comando non modifica il manifest di progetto e non sovrascrive alcun file.
Un token scaduto, una collisione o una configurazione cambiata richiedono
una nuova selezione (o la riapertura del progetto per la configurazione).
In scope partial la conferma esplicita non attesta l'unicità globale.
La pubblicazione richiede un filesystem che supporti hard link (per esempio
NTFS); se non disponibile, la creazione fallisce senza sostituire file.
Il completamento dei metadati è disponibile anche durante l'editing, indipendentemente dalla selezione guidata.

### Suggerimenti durante la modifica dei metadati

Nel blocco `yaml ddta-document` di un documento ordinario si può usare
Ctrl+Space su una chiave in corso di scrittura, dopo i due punti e uno
spazio nei campi scalari, oppure dopo trattino e spazio per un elemento
di una lista di riferimenti YAML a blocchi.

Per esempio, `status: ` offre i valori dichiarati nel contratto corrente;
`parent: ` offre gli identificativi osservati compatibili con le categorie
parent ammesse. Nelle liste con uniqueItems vengono esclusi i riferimenti
già presenti. I candidati non attestano la validità complessiva delle relazioni.

I suggerimenti non inventano testo libero e non assegnano un nuovo ID
durante la modifica di un documento: per la proposta di nuovi ID si usa
Create Document. Non sono assistiti valori citati in corso di modifica,
liste YAML inline, commenti sulla riga corrente, mappe annidate o sintassi
complessa non verificabile. Nessun suggerimento metodologico in prosa,
nei fence estranei, nel Project Framing o a metodologia disattivata.
L'assistenza Turtle continua a funzionare nei rispettivi blocchi.

### Viste documentali e composizione

Il servizio server ora espone le selezioni per percorso esatto, le visite
ancestors, descendants, dependencies e dependents (con profondità
esplicita), i filtri per categoria e le prospettive della guida.
Le viste distinguono documenti primari, contestuali, non risolti ed esclusi.

La composizione RDF dispone di due modalità: documenti inclusi nella
selezione oppure tutte le sorgenti model del progetto. Entrambe possono
essere proiettate attraverso una query CONSTRUCT locale supportata dal
servizio comune. Il risultato Turtle è un testo derivato in memoria,
non un nuovo documento del modello. Le sorgenti RDF incomplete sono
escluse dalla composizione disponibile e l'utente deve esprimere opt-in
prima di ottenere un risultato parziale; lo scope documentale rimane
distinto. Non si genera Mermaid.

#### Selezionare e consultare documenti

1. Aprire Ctrl+Shift+P e scegliere **DDTA: Select Documents**.
2. Selezionare uno o più documenti per percorso. Le stesse scelte
   costituiscono i seed delle eventuali visite. Selezionare tutte le
   direzioni desiderate; lasciare vuota la scelta per una selezione diretta.
3. Per ciascuna direzione indicare una profondità (0 = solo seed,
   campo vuoto = illimitata).
4. Scegliere tutte le categorie oppure un filtro, e una prospettiva
   dichiarata oppure nessuna prospettiva. Le categorie sono filtrate
   dopo le visite. Project Framing viene mantenuto solo se già incluso
   nelle scelte; non viene aggiunto implicitamente.
5. Il riepilogo virtuale mostra percorsi, ruoli, natura, esclusioni,
   visite e riferimenti bloccati. L'editor non modifica il modello.

#### Comporre Turtle

Il trasporto DOC-05D (contractVersion=1) espone anche albero logico, default,
selezione di rami e provenienze per asserzione; il primo pannello contestuale
è disponibile in DOC-05E.1 (vedi sotto). I comandi e i dialoghi esistenti
restano disponibili, verificano nuovamente token e revisione prima di aprire
una nuova anteprima e rifiutano una risposta relativa a una cattura mutata.
Aggiornare congiuntamente server e sorgenti dell'estensione; non usare un
client precedente con il nuovo protocollo.

1. Scegliere **DDTA: Compose Turtle**.
2. Selezionare la modalità: documenti/perspettiva oppure tutte le
   sorgenti model (anche TTL autonomi).
3. Per la modalità documentale ripetere le scelte di selezione.
4. Immettere una query CONSTRUCT locale su una sola riga oppure lasciare
   vuoto per l'unione completa. La query è interpretata dal servizio RDF,
   non dall'editor.
5. Se alcune sorgenti RDF sono incomplete, controllare l'elenco della
   finestra di conferma. Si può annullare oppure autorizzare il solo RDF
   disponibile. Lo scope dichiarato e la completezza RDF restano distinti.
6. Il Turtle generato appare in un editor virtuale di sola lettura;
   accanto, un riepilogo testuale indica la revisione catturata, le
   sorgenti, gli stati, i conteggi e le regioni originali. I nomi delle
   anteprime Turtle segnalano eventuale scope partial e RDF incompleto.

#### Aprire una sorgente originale

Da una delle anteprime appena create, scegliere **DDTA: Open View Source**
e il percorso desiderato. Il comando apre il documento reale nel Workspace,
non una copia. Le anteprime non sono aggiornate automaticamente e
rimangono legate alla revisione catturata. Se la revisione è cambiata,
il comando richiede conferma per aprire il percorso corrente ancora
osservato, senza riposizionare il cursore sulla base di coordinate obsolete.
Se il percorso non è più osservato è necessario rigenerare la vista.

Non ci sono scritture automatiche, esportazione su file o report grafici.
La copia manuale del Turtle è possibile come testo; l'anteprima virtuale
non è una sorgente del progetto e non viene analizzata dal Language Server.


### DOC-05E.1 — Attivare l'authoring contestuale

Aprire un documento Markdown indicizzato DDTA, preferibilmente una
Decision. Dalla Command Palette eseguire DDTA: Open Contextual Authoring.
L'Explorer mostra la sezione DDTA Documents, con il documento corrente
distinto dai documenti inclusi automaticamente. Context.ttl appare
affiancato, in sola lettura. Cliccare un altro nodo per aprire il Markdown
originale e osservare il nuovo default; l'apertura non equivale a una spunta.
Le checkbox sono interattive da E.2 (vedi sotto). Raggiungere l'albero
dal normale Explorer se è nascosto. La vista viene invalidata subito
dopo una modifica e ricalcolata automaticamente (E.1c, vedi sotto).
Il comando rimane disponibile per un aggiornamento immediato. Non
modificare il Turtle virtuale né includerlo nelle sorgenti di progetto.

### DOC-05E.1b — Configurare il contesto iniziale

Il default è rivisto dopo il collaudo: include il documento aperto, tutti
gli antenati, i fratelli diretti e i figli diretti. Per scegliere una
politica diversa modificare il file ddta-project.yaml del progetto:

    documentation:
      scope: complete
      context:
        includeCurrent: true
        includeAncestors: true
        includeSiblings: true
        descendantsDepth: 1

Il blocco context è opzionale; quando presente richiede tutti e quattro
i campi. I primi tre sono booleani; descendantsDepth vale 0 per nessun
discendente, 1 per soli figli, 2 per figli e nipoti, null per tutti.
Per ricostruire il solo contesto esterno impostare includeCurrent: false
e descendantsDepth: 0. Le radici non sono fratelli; Project Framing
e le catene irrisolte conservano lo stato esplicito precedente.
Salvare la configurazione e riaprire la sessione DDTA (Reload Window).
Le indicazioni dell'albero distinguono corrente e incluso, anche
quando coincidono; la selezione manuale può sovrascrivere il default.

### DOC-05E.1c — Aggiornamento automatico

Dopo una modifica a un buffer o un evento sui file del workspace,
il pannello mostra immediatamente uno stato di attesa anziché il
Turtle precedente. Dopo 2 secondi dall'ultimo evento ricompone
lo snapshot corrente, anche con buffer non salvati. Il ritardo è
configurabile nelle impostazioni VS Code:

    "ddta.contextRefreshDelayMs": 2000

Il valore è espresso in millisecondi, intero tra 250 e 30000;
valori non validi usano il default. Il comando Open Contextual
Authoring forza l'aggiornamento immediato. Il cambio documento
annulla il ritardo precedente e aggiorna subito il nuovo contesto.
Se il Turtle selezionato non è valido, nessuna composizione parziale
è implicita; correggendo il sorgente il pannello si aggiorna da solo.
Una scheda di anteprima già chiusa non viene riaperta durante un
aggiornamento automatico; il comando manuale può riaprirla. La
ricarica della finestra rimane necessaria per modifiche alla
configurazione di progetto, distinta dalle modifiche dei documenti.


### DOC-05E.2 — Selezionare i documenti una sola volta

Nell'albero DDTA Documents la checkbox include o esclude soltanto il
documento corrispondente; cliccare sul nome apre invece il sorgente.
Su un nodo con figli, il menu contestuale offre DDTA: Include Document and Descendants
ed DDTA: Exclude Document and Descendants: agiscono sul nodo e su tutti i discendenti.
La descrizione branch N/M indica quanti documenti del ramo sono inclusi,
anche se la checkbox del nodo non è spuntata.

Nel menu della vista (tre puntini) usare Select All Context Documents,
Clear Context Selection o Reset Context to Default. Tutti significa tutti
i documenti indicizzati nell'albero, non tutte le sorgenti del workspace.
Reset torna alla politica in ddta-project.yaml. Una modifica manuale
ricompone immediatamente; l'editing continua a usare il ritardo E.1c
senza azzerare le spunte. La selezione sopravvive anche a un errore
Turtle temporaneo; nessuna vista RDF parziale è implicita. I percorsi
scomparsi sono rimossi e segnalati; i nuovi documenti non sono inclusi
implicitamente in modalità manuale. In modalità Follow un nuovo anchor torna al default.
Per conservare la selezione durante la navigazione usare il pin E.3.

Queste spunte costituiranno l'unica selezione documentale anche per la
vista testuale E.4; essa potrà filtrare le sezioni, senza cambiare
la selezione dei documenti o il Turtle.


### DOC-05E.3 — Bloccare e ripristinare il contesto

Nell'intestazione DDTA Documents il comando DDTA: Pin Context Selection
blocca la selezione corrente (anche vuota, purché risolta). La descrizione
della vista diventa Pinned. Aprire altri documenti non modifica le spunte
o il Turtle; il marcatore current segue invece il sorgente in modifica.
Il pin non congela i contenuti: le modifiche continuano a ricomporre il
Turtle dopo il ritardo E.1c. Si possono cambiare le checkbox, includere
rami, selezionare tutti o svuotare la selezione mentre è bloccata.

Dopo Reload Window o riapertura dello stesso progetto nello stesso
profilo VS Code, eseguire DDTA: Open Contextual Authoring: il pin
viene ripristinato e il Turtle ricomposto dai sorgenti correnti.
Se un percorso non esiste più, viene rimosso e segnalato. Non è
necessario riaprire il documento originario. Il salvataggio è locale
al workspace, non modifica Git né i file del progetto e non trasferisce
il pin tra profili/ambienti VS Code. Una configurazione persistita
incompatibile viene ignorata con avviso, senza conversione automatica.

DDTA: Unpin Context Selection oppure Reset Context to Default
in modalità Pinned cancellano il pin anche dalla persistenza e
ripristinano Follow active document, con il default del documento
corrente (o il catalogo se non c'è un sorgente attivo).


### DOC-05E.4 — Leggere insieme i documenti selezionati

Nella vista DDTA Documents usare il comando DDTA: Open Composed
Documentation (icona libro o Command Palette). La preview Markdown viene bloccata sul documento virtuale
Documentation.md e mostra una pagina con i documenti selezionati dallo stesso albero del Turtle,
nell'ordine logico della foresta. Ogni documento riporta ID/titolo e link
alla fonte. Aprire un altro sorgente non trasforma la preview nella
visualizzazione di quel solo file. Il lock del renderer è indipendente
dal pin del contesto documentale DDTA. Se la preview integrata non è disponibile per errore viene
aperto il Markdown virtuale read-only. Non sono generati file fisici.
Turtle e metadata tecnici sono omessi dalla vista testuale.

DDTA: Filter Composed Sections (menu della vista o Command Palette)
mostra i titoli di sezione osservati, con selezione multipla. Un titolo
seleziona tutte le sue occorrenze nei documenti inclusi. Reset Composed
Sections mostra di nuovo tutti i testi. Il filtro non cambia il Turtle,
le spunte o il pin e non viene persistito al Reload Window. Modifiche
ai documenti, anche non salvate, aggiornano la vista dopo il ritardo
E.1c; durante un errore Turtle la documentazione resta leggibile.
In questa prima versione le immagini e i collegamenti Markdown relativi
ai singoli sorgenti non vengono riallocati. I file originali restano
accessibili dall'albero e dai link di fonte.


#### Layout compatto

Per ridurre l'ingombro verticale, la composizione DDTA usa per default
il layout compact: titolo breve del documento collegato alla fonte,
etichette delle sezioni in grassetto e separatori fra documenti.
DDTA: Toggle Composed Documentation Layout (menu della vista o
Command Palette) alterna compact e standard senza modificare spunte,
Turtle, pin e filtri. La commutazione vale per la sessione.
Per scegliere il default persistente, impostare nelle impostazioni
VS Code ddta.composedDocumentationLayout su compact oppure standard.
Le intestazioni originali eventualmente presenti nel corpo mantengono
la resa Markdown nativa. Non vengono modificati gli stili delle altre
preview Markdown.

Il titolo/link Source deve aprire il sorgente nella stessa finestra.
Il lanciatore configura automaticamente la preferenza nativa
`markdown.preview.openMarkdownLinks` su `inEditor` nel workspace,
per aprire Markdown come tab di testo senza sostituire la composizione.
Non modifica la sicurezza del renderer né la configurazione User.
Se il collegamento non è disponibile, usare il nodo del documento
nell'albero contestuale. Non alterare le protezioni della preview.
