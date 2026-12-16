# DDTA — Utilizzo dell'infrastruttura di progetto

## 1. Requisiti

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

L’estensione di sviluppo richiede una singola cartella di progetto attendibile,
Python e le dipendenze del server. Il client TypeScript utilizza `vscode-languageclient`.
Compilare l’estensione con `npm install` e `npm run compile` in una copia di lavoro
esterna ai sorgenti stabili, con la cartella `server` sullo stesso livello di `extension`.
Le impostazioni `ddta.python` e `ddta.reportRoot` individuano
l’interprete e la destinazione dei report. Il vocabolario è selezionato nel file `ddta-project.yaml`. `DDTA: Reload Knowledge` richiama il servizio condiviso. `ddta.externalServer` identifica il binario Turtle autonomo e `ddta.externalRoot`
la directory temporanea destinata ai suoi workspace, esterna ai sorgenti. Il report
va scritto fuori dalle radici del progetto e del framework.

Aprire la cartella del progetto con `code --extensionDevelopmentPath=<extension>`
(in una sessione di sviluppo isolata). Non attivare contemporaneamente
l’estensione Turtle che registra un proprio provider. Il client DDTA associa
`.ttl` al linguaggio `turtle` e i documenti `.md` al linguaggio `markdown`.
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

Il progetto integrato corrente è preparato da `examples/authoring-project/prepare.py`, in una directory nuova esterna a `tesiStabile`. Seguire il [percorso di collaudo T01–T18](../examples/authoring-project/README.md). Il lanciatore di prova Windows fornito all'esterno del framework genera OWL, analizza il progetto via CLI, prepara una copia dell'estensione e un profilo isolato. I risultati automatici non qualificano l'interfaccia. Lasciare `ddta.startupCheck` disattivato: `DDTA: Check Test Session` è destinato soltanto all'esempio measurement-demo, non al progetto integrato. Per quel test dedicato, i buffer vengono modificati e ripristinati senza salvare. `ddta.debugTrace` è disattivato per impostazione predefinita; per cambiare il tracciamento del server ricaricare la finestra.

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


### Collaudo integrato SECURITY (SE-07 FINAL)

Nella distribuzione di verifica ricostruita, `integration/prepare_final_trial.py`
prepara una nuova directory esterna con tutti i cinque motori attivi, il
modello plate-gate `01_PLAIN.ttl` e una misura demo non conforme a SHACL.
Il lanciatore Windows della distribuzione verifica le regressioni esistenti,
compila l'estensione e configura il binario Turtle autonomo verificato secondo
`editor-dependencies.json`. Nessuna installazione dell'estensione Turtle
concorrente nella sessione editor. La prova manuale è descritta in
`integration/SE07_FINAL_README.md` nella distribuzione di verifica; non è un
sostituto del percorso T01–T18. Il comando generale non riscrive il profilo.
