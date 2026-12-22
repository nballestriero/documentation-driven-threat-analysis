# DDTA — Diario di bordo: progettazione di Plate Gate

*Studio applicativo e raffinamento del framework DDTA*

<a id="1-introduzione"></a>
<a id="diario-introduzione"></a>

## Introduzione

Il presente studio applicativo illustra l'utilizzo del framework DDTA
attraverso la progettazione progressiva di Plate Gate, un sistema automatico
di controllo degli accessi veicolari mediante riconoscimento delle targhe.

Il percorso presuppone la conoscenza delle finalità e dei principi generali
presentati nell'[introduzione al framework DDTA](../../../DDTA_INTRODUCTION.md).
Le metodologie, i concetti ontologici e gli strumenti vengono approfonditi
nel momento in cui il problema progettuale ne richiede l'utilizzo, attraverso
il collegamento alle rispettive fonti documentali.

Lo studio documenta la costruzione della documentazione, la formulazione
delle decisioni, la rappresentazione semantica della conoscenza e
l'applicazione delle metodologie di analisi di sicurezza.

## Indice navigabile

- [Introduzione](#diario-introduzione)
  - [Finalità del caso applicativo](#diario-finalita)
  - [Modalità di esposizione del percorso applicativo](#diario-modalita)
- [Preparazione e organizzazione del percorso](#diario-preparazione)
  - [Materiali dell'esempio](#diario-materiali)
  - [Orientarsi nella documentazione DDTA](#diario-orientamento)
  - [Preparazione dell'ambiente](#diario-ambiente)
  - [Creazione del progetto di lavoro](#diario-creazione)
  - [Configurazione iniziale del progetto](#diario-configurazione)
  - [Apertura della copia di lavoro](#diario-apertura)
  - [Criteri di esposizione degli incrementi](#diario-incrementi)
- [Avvio della progettazione: inquadramento del problema](#diario-framing)
  - [Creazione guidata del documento](#diario-framing-creazione)
  - [Inquadramento e scelte ancora aperte](#diario-framing-contenuto)
  - [Verifica e risultato](#diario-framing-verifica)
  - [Riesame del Framing e conoscenza implicita](#diario-framing-riesame)
  - [Il ciclo di vita nell’identificazione delle responsabilità](#diario-framing-ciclo-vita)
- [Prima responsabilità: acquisizione dell’immagine della targa](#diario-mr001)
  - [Identificazione e delimitazione](#diario-mr001-identificazione)
  - [Formalizzazione progressiva](#diario-mr001-formalizzazione)
  - [Verifica documentale e sintattica](#diario-mr001-verifica)
  - [Generazione e attivazione di CORE](#diario-mr001-attivazione-core)
  - [Prima visualizzazione di MR-001](#diario-mr001-visualizzazione)
- [Seconda responsabilità: riconoscimento della targa](#diario-mr002)
  - [Composizione funzionale](#diario-mr002-composizione)
  - [Riutilizzo del contratto dell’immagine](#diario-mr002-riuso)
  - [Verifica dei documenti e preparazione del riesame grafico](#diario-mr002-verifica)
  - [Riesame nell’editor e selezione contestuale](#diario-mr002-riesame-contesto)
- [Riferimenti](#diario-riferimenti)

<a id="11-obiettivi-della-dimostrazione"></a>
<a id="diario-finalita"></a>

### Finalità del caso applicativo

Plate Gate costituisce il caso applicativo principale attraverso il quale
viene illustrato e valutato l'utilizzo del framework DDTA, a partire
dall'esempio utilizzato nello studio del metodo e delle ontologie.
Il percorso ne riconsidera la progettazione a partire dal problema,
contribuendo al raffinamento e al consolidamento del framework.

La progettazione viene sviluppata a partire dall'inquadramento del problema,
introducendo progressivamente le responsabilità del sistema, le decisioni
progettuali, i requisiti e le relative rappresentazioni semantiche.

Durante il percorso vengono documentate:

- le informazioni utilizzabili per l'analisi di sicurezza nelle diverse
  fasi della progettazione;
- le modalità di acquisizione, organizzazione e riutilizzo della
  conoscenza progettuale;
- le verifiche e le analisi rese possibili dalle informazioni disponibili;
- l'applicazione di differenti metodologie di analisi alla conoscenza acquisita;
- le conseguenze dei risultati delle analisi sulle successive decisioni progettuali;
- le eventuali limitazioni metodologiche, semantiche e software riscontrate.

Le evidenze raccolte contribuiscono alla valutazione degli
[obiettivi generali di DDTA](../../../DDTA_INTRODUCTION.md#introduzione-motivazione-e-obiettivi),
senza presupporre la completezza del framework o la generalizzabilità
dei risultati ottenuti.

<a id="12-finalità-didattica-e-fondamenti-progettuali"></a>
<a id="diario-modalita"></a>

### Modalità di esposizione del percorso applicativo

Il percorso documenta la progettazione progressiva di Plate Gate attraverso
l'applicazione e la revisione delle metodologie, delle ontologie e degli
strumenti DDTA.

Per ciascun approfondimento vengono illustrate le esigenze progettuali,
le operazioni effettuate, le motivazioni delle scelte, le analisi condotte
e i risultati ottenuti.

I riferimenti alla documentazione DDTA consentono di approfondire i concetti
utilizzati e di riprodurre le attività descritte.

Quando pertinenti, vengono richiamati i
[fondamenti cognitivi e pedagogici](../../../DDTA_INTRODUCTION.md#introduzione-fondamenti-cognitivi-pedagogici)
e i [principi di sicurezza](../../../DDTA_INTRODUCTION.md#introduzione-integrazione-sicurezza)
che motivano le scelte metodologiche e le funzionalità degli strumenti,
distinguendo le motivazioni progettuali dalle evidenze effettivamente
ottenute durante lo studio. La
[catena DDTA](../../../DDTA_INTRODUCTION.md#introduzione-catena-ddta)
fornisce un riferimento per collocare le attività in relazione tra loro.

Le difficoltà incontrate, le limitazioni individuate e le eventuali
modifiche apportate al framework costituiscono parte integrante del percorso.

<a id="5-come-utilizzare-il-percorso"></a>
<a id="diario-preparazione"></a>

## Preparazione e organizzazione del percorso

<a id="51-materiali-dellesempio"></a>
<a id="diario-materiali"></a>

### Materiali dell'esempio

La distribuzione DDTA conserva l'esempio nella directory `examples/plate-gate/`. Il materiale dello studio applicativo è organizzato separatamente dal progetto:

- `project/` contiene i documenti del sistema da progettare, le configurazioni e le fonti specifiche.
- `diario/` contiene il presente documento e i materiali specifici dello studio, incluse le eventuali figure relative a Plate Gate e gli artefatti necessari alla riproduzione delle attività.

La separazione impedisce che esempi illustrativi, grafici, testo del diario o modelli cumulativi precedenti siano acquisiti come dichiarazioni del nuovo progetto. L'ambito effettivo è determinato dalla configurazione del progetto, non dalla sola posizione fisica dei file.

I documenti progettuali conservano le decisioni e le dichiarazioni relative a Plate Gate. Il diario spiega come esse vengono formulate, utilizzate e verificate. Le guide normative DDTA definiscono invece i formati, i concetti e i contratti degli strumenti. Questa distinzione permette di consultare le fonti appropriate senza duplicarne integralmente i contenuti.

<a id="diario-orientamento"></a>

#### Orientarsi nella documentazione DDTA

Il [README della distribuzione](../../../README.md) offre i principali
punti di ingresso. Lo [standard editoriale della documentazione DDTA](../../../DDTA_EDITORIAL_STANDARD.md)
distingue le famiglie documentali, le relative responsabilità e le
convenzioni comuni di forma e organizzazione. Il lettore può utilizzarlo
per comprendere come esplorare il repository e scegliere la fonte più
pertinente alla domanda che sta affrontando.

In particolare:

- Per comprendere le finalità, i principi generali e la relazione tra
  progettazione e sicurezza, consultare
  [DDTA — Introduzione al framework](../../../DDTA_INTRODUCTION.md).
- Per comprendere i principi e i formati del metodo documentale, consultare
  [DDTA — Organizzazione della documentazione progettuale](../../../tools/documentation-tool/docs/DDTA_DOCUMENTATION.md).
- Per approfondire il linguaggio ontologico e i criteri di estensione,
  consultare la [guida di documentazione ed estensione delle ontologie](../../../DDTA_DOCUMENTATION_GUIDE.md)
  e le specifiche dei moduli.
- Per comprendere strumenti, contratti e manutenzione, consultare le tre
  tipologie di documenti elencate nella [sezione sulla documentazione software dello standard editoriale](../../../DDTA_EDITORIAL_STANDARD.md#documentazione-software):
  specifica software, guida d'uso e guida interna. Ad esempio, per VS Code si
  vedano la [specifica](../../../tools/vscode-tool/docs/DDTA_VSCODE.md),
  la [guida d'uso](../../../tools/vscode-tool/docs/DDTA_VSCODE_USAGE.md) e
  la [guida interna](../../../tools/vscode-tool/docs/DDTA_VSCODE_INTERNALS.md).

I rimandi alle guide nei singoli incrementi consentono di consultare le
informazioni pertinenti senza dover riprodurre integralmente i contenuti
delle fonti.

<a id="52-preparazione-dellambiente"></a>
<a id="diario-ambiente"></a>

### Preparazione dell'ambiente

Seguire la [guida d'uso VS Code — Prima installazione](../../../tools/vscode-tool/docs/DDTA_VSCODE_USAGE.md#prima-installazione) per predisporre l'editor. Per inizializzare il progetto, consultare [Creare un nuovo progetto](../../../tools/vscode-tool/docs/DDTA_VSCODE_USAGE.md#creare-un-nuovo-progetto). Per comprendere i file necessari, consultare [Aprire un proprio progetto](../../../tools/vscode-tool/docs/DDTA_VSCODE_USAGE.md#aprire-un-proprio-progetto). Il progetto utilizzato dal lettore deve essere una copia di lavoro esterna al repository e all'installazione dell'editor, in conformità ai controlli del launcher ufficiale.

La preparazione distingue i file distribuiti, indipendenti dalla collocazione della distribuzione, dalle impostazioni locali. Per la riproduzione integrale di un progetto distribuito si prepara una copia esterna; per ripercorrere lo studio dall'inizio si inizializza invece un nuovo progetto mediante il comando riportato di seguito. Questa è la procedura utilizzata per lo studio applicativo di Plate Gate.

<a id="diario-creazione"></a>

#### Creazione del progetto di lavoro

Dalla radice della distribuzione DDTA (la directory che contiene `tools/` e
`ontologies/`), dopo l'installazione dell'editor, eseguire:

```powershell
$framework = (Get-Location).Path
$scripts = Join-Path $framework 'tools\vscode-tool\scripts'
$project = Join-Path $env:USERPROFILE 'Documents\DDTAProjects\plate-gate'
& "$scripts\New-DDTAProject.ps1" -ProjectRoot $project
```

La directory di destinazione non deve esistere. Attendere
`DDTA PROJECT CREATE: PASS`: il comando genera e verifica le due
configurazioni, senza creare documenti o avviare l'editor. Il nome
`plate-gate` deriva dalla directory scelta. Non è necessario copiare o
compilare a mano i file iniziali; è comunque importante comprenderne il
contenuto prima di procedere.

<a id="diario-configurazione"></a>

#### Configurazione iniziale del progetto

`ddta-project.yaml`:

```yaml
project: plate-gate
frameworkRoot: ../../..
model:
  - PROJECT_FRAMING.md
  - MR/*.md
  - DEC/*.md
  - FR/*.md
  - SR/*.md
knowledge: []
documentation:
  scope: complete
```

La [guida d'uso VS Code — Configurazione del progetto](../../../tools/vscode-tool/docs/DDTA_VSCODE_USAGE.md#configurazione-del-progetto) descrive i campi del manifest in termini generali. Nel caso Plate Gate assumono il seguente significato:

| Campo | Scelta per Plate Gate |
| --- | --- |
| `project` | Identificare il progetto senza stabilirne ancora identità RDF o architettura. |
| `frameworkRoot` | Collegare il progetto alla distribuzione DDTA corrente. Il riferimento distribuito è relativo. |
| `model` | Selezionare Project Framing e le categorie documentali previste. Le cartelle possono essere ancora vuote; i documenti vengono introdotti progressivamente. |
| `knowledge` | Non selezionare ancora fonti di riferimento specifiche. |
| `documentation.scope` | Attivare il servizio documentale sul perimetro completo della documentazione corrente, non dichiarare la progettazione conclusa. |

Per comprendere le conseguenze della scelta `complete` rispetto a `partial`, si veda la [guida d'uso VS Code — Attivazione esplicita dei servizi documentali](../../../tools/vscode-tool/docs/DDTA_VSCODE_USAGE.md#attivazione-esplicita-dei-servizi-documentali). Il lettore interessato al comportamento del validatore può approfondire nella [guida d'uso del Documentation Tool, §11 — Validazione strutturale di progetto](../../../tools/documentation-tool/docs/DDTA_DOCUMENTATION_USAGE.md#11-validazione-strutturale-di-progetto).

Nella directory di esempio `examples/plate-gate/project/`, il riferimento `../../..` individua la radice della distribuzione. Non dipende dal suo nome, dal nome di un repository o dall'account di una persona. Nell'inizializzazione della copia di lavoro, il comando calcola invece il riferimento appropriato alla collocazione effettiva del framework installato: relativo quando possibile, assoluto quando necessario. Il valore generato localmente può quindi differire da quello mostrato. Non trasferire al progetto distribuito riferimenti specifici della macchina.

`analysis-profile.yaml`:

```yaml
engines: []
```

La [guida d'uso VS Code — Profilo di analisi](../../../tools/vscode-tool/docs/DDTA_VSCODE_USAGE.md#profilo-di-analisi) descrive l'attivazione dei motori. La lista inizialmente vuota non richiede analisi ai motori registrati. Il servizio documentale resta attivo attraverso la configurazione del progetto. Le ontologie e i motori di analisi verranno selezionati quando saranno pertinenti ai documenti introdotti.

<a id="diario-apertura"></a>

#### Apertura della copia di lavoro

Dopo la creazione, esaminare i due file prodotti. Il comando di inizializzazione
ha già effettuato il controllo strutturale e di compatibilità; se si desidera
ripeterlo dopo aver modificato la configurazione usare `-CheckOnly`.
Per aprire il nuovo progetto:

```powershell
& "$scripts\Open-DDTAProject.ps1" -ProjectRoot $project
```

Il risultato atteso è `DDTA PROJECT LAUNCH: PASS`. Un esito positivo della
creazione e del lancio non equivale a una verifica delle analisi.

All'apertura il lanciatore crea o aggiorna `.vscode/settings.json` con le impostazioni gestite necessarie al collegamento con l'installazione locale. La distinzione rispetto ai file progettuali è descritta nella [guida d'uso VS Code — Impostazioni editor](../../../tools/vscode-tool/docs/DDTA_VSCODE_USAGE.md#impostazioni-editor). Per la riapertura di un progetto o l'allineamento dopo un aggiornamento della distribuzione si veda [Uso quotidiano e aggiornamento](../../../tools/vscode-tool/docs/DDTA_VSCODE_USAGE.md#uso-quotidiano-e-aggiornamento).

L'esempio viene costruito senza precompilare tutte le decisioni o anticipare la soluzione completa. Le conoscenze già disponibili nelle ontologie e nelle guide DDTA possono essere consultate e riutilizzate, ma le scelte specifiche di Plate Gate devono essere motivate nel punto in cui vengono introdotte.

<a id="53-struttura-dei-capitoli-operativi"></a>
<a id="diario-incrementi"></a>

### Criteri di esposizione degli incrementi

Gli incrementi del percorso documentano, quando pertinenti, gli elementi seguenti, senza imporre una struttura uniforme a ogni capitolo:

1. **Problema progettuale:** la domanda da affrontare e le informazioni disponibili.
2. **Utilizzo del framework:** operazioni e strumenti, documenti sorgente, selezioni e impostazioni necessarie per riprodurre l'attività.
3. **Evidenze:** risultati effettivamente prodotti, relativi alla revisione analizzata.
4. **Ragionamento e decisioni:** interpretazione dei risultati, alternative, assunzioni e motivazioni delle scelte.
5. **Principi applicati:** motivazioni metodologiche, di sicurezza, cognitive o pedagogiche pertinenti all'attività.
6. **Verifica e limiti:** condizioni osservate, aspetti non valutati, eventuali anomalie e domande da affrontare nel passo successivo.

Le verifiche funzionali e semantiche sono distinte dalle interpretazioni del progettista. In particolare, si conserva la distinzione tra un esito osservato, un'interpretazione, un'ipotesi e un aspetto non ancora valutato. Quando appropriato si riportano comandi e risultati riproducibili, diagrammi effettivamente generati e riferimenti alle revisioni dei documenti.

Le figure e i grafici prodotti durante lo studio riportano la propria origine
secondo le [convenzioni dello standard editoriale](../../../DDTA_EDITORIAL_STANDARD.md#editoriale-convenzioni-di-rappresentazione).

<a id="6-avvio-della-progettazione-inquadramento-del-problema"></a>
<a id="diario-framing"></a>

## Avvio della progettazione: inquadramento del problema

La progettazione di Plate Gate prende avvio dall'identificazione del
problema e delle finalità assegnate. La
[guida documentale — Project Framing](../../../tools/documentation-tool/docs/DDTA_DOCUMENTATION.md#doc-inquadramento-del-problema-progettuale-project-framing)
definisce il contratto del documento iniziale, distinto dalle categorie
MR, DEC, FR e SR.

<a id="diario-framing-creazione"></a>

### Creazione guidata del documento

Nella copia di lavoro di Plate Gate aperta in VS Code è stato utilizzato
il comando `DDTA: Create Document`, secondo la
[procedura di creazione guidata nell'editor](../../../tools/vscode-tool/docs/DDTA_VSCODE_USAGE.md#creazione-guidata-nelleditor):

1. Aprire la palette dei comandi con `Ctrl+Shift+P` e scegliere
   `DDTA: Create Document`.
2. Selezionare `PROJECT_FRAMING.md`.
3. Immettere il titolo «Plate Gate — Inquadramento del progetto».
4. Terminare la richiesta delle sezioni aggiuntive lasciando vuoto il
   campo `Additional section name (empty to finish)`.
5. Esaminare la bozza generata e confermare con `Create document`.

Il generatore propone il nome e la posizione stabiliti dal contratto;
non impone una suddivisione in sezioni e non introduce metadati DDTA o
Turtle. Il contenuto discorsivo viene redatto dal progettista nel file
creato. Il [PROJECT_FRAMING.md](../project/PROJECT_FRAMING.md) del
progetto distribuito conserva la versione corrente. La prima
formulazione e le ragioni della revisione sono riportate di seguito.

<a id="diario-framing-contenuto"></a>

### Inquadramento e scelte ancora aperte

La prima formulazione, riportata qui per documentare il punto di partenza,
è stata la seguente:

> Il progetto riguarda la realizzazione di un sistema automatico di
> controllo degli accessi veicolari mediante riconoscimento delle targhe.
> L'obiettivo è consentire la verifica del diritto di accesso di un veicolo
> a un'area controllata, riducendo la necessità di intervento manuale.
> Il riconoscimento della targa costituisce la modalità di identificazione
> del veicolo assegnata al progetto.
>
> Eventuali errori di identificazione o tentativi di accesso non autorizzato
> possono compromettere la correttezza del controllo degli accessi.
> La progettazione considera pertanto sia le esigenze funzionali sia
> quelle di sicurezza, approfondendole progressivamente.

Da questo testo emergono i seguenti elementi:

| Elemento | Conoscenza acquisita |
| --- | --- |
| Problema | Controllare gli accessi veicolari a un'area controllata. |
| Finalità | Verificare il diritto di accesso del veicolo. |
| Vincolo assegnato | Identificare il veicolo mediante il riconoscimento della targa. |
| Motivazione | Ridurre la necessità di intervento manuale. |
| Esigenza di sicurezza | Considerare le conseguenze di errori di identificazione e di accessi non autorizzati. |

La scelta di utilizzare la targa è parte del problema assegnato, non
una decisione ricavata dagli strumenti di analisi. Il numero dei sistemi,
la distribuzione negli ambienti, le modalità tecniche di riconoscimento
e le misure di protezione non sono ancora stabiliti. Non è stato
costruito un modello RDF e non sono state ancora individuate le
responsabilità mediante gli MR.

L'inquadramento iniziale costituisce un'applicazione del principio
degli [organizzatori anticipati](../../../DDTA_INTRODUCTION.md#introduzione-fondamenti-cognitivi-pedagogici):
presenta il contesto comune prima dell'approfondimento delle
responsabilità e delle soluzioni. Si tratta di una motivazione
progettuale, non di una misura della comprensione del lettore.
L'esplicitazione delle possibili conseguenze degli errori già in questa
fase è inoltre coerente con
[l'integrazione precoce della sicurezza](../../../DDTA_INTRODUCTION.md#introduzione-integrazione-sicurezza),
senza anticipare una specifica analisi delle minacce.

<a id="diario-framing-verifica"></a>

### Verifica e risultato

Nella prova funzionale in VS Code è stata confermata la creazione guidata
del documento e verificata la sua collocazione nella radice del progetto.
Il contenuto iniziale è stato concordato dal progettista.

In una verifica automatica separata, il primo testo concordato è stato
acquisito come unica sorgente di progetto in un indice documentale con
contratto vigente e ambito `complete`. I validatori di struttura e
relazioni hanno restituito entrambi lo stato `conform`, senza finding.
Il controllo negativo, in assenza del documento, ha restituito
`DDTA-DOC-PROJECT-DOCUMENT-MISSING`.

La verifica riguarda esclusivamente la conformità documentale: non
dimostra la correttezza o la sicurezza della futura soluzione. Il
Framing è volutamente privo di dichiarazioni semantiche; le analisi
ontologiche saranno applicate agli approfondimenti che introducono
conoscenza formalizzata.

<a id="diario-framing-riesame"></a>

### Riesame del Framing e conoscenza implicita

La prima formulazione era formalmente conforme. Nell'avviare
l'identificazione degli MR, tuttavia, il confronto sul significato del
testo ha fatto emergere informazioni che non erano state esplicitate.

Il riconoscimento della targa era dichiarato nel problema assegnato,
ma il documento non indicava che i veicoli arrivassero presso un
varco fisico dotato di una telecamera. Un lettore che disponesse
soltanto del testo poteva interpretare l'acquisizione delle immagini
come una scelta progettuale ancora da compiere. Il progettista
ha invece precisato che la presenza del varco e della telecamera
apparteneva già al contesto operativo dell'esempio.

Il confronto è proseguito chiarendo l'origine delle informazioni
necessarie alla verifica delle autorizzazioni e il perimetro del sistema:
la verifica avviene mediante una base di dati interna e Plate Gate
comprende il comando di apertura del varco. Queste precisazioni non
stabiliscono la tecnologia del database, l'architettura dei sistemi,
la tecnica di riconoscimento o la modalità di attuazione del comando.

**Riesame delle informazioni del problema assegnato**

| Aspetto | Prima formulazione | Precisazione concordata |
| --- | --- | --- |
| Contesto operativo | Area controllata | Varco fisico con telecamera per acquisire immagini delle targhe. |
| Verifica del diritto di accesso | Fonte delle autorizzazioni non esplicitata | Confronto con informazioni conservate in una base di dati interna. |
| Perimetro del sistema | Verifica del diritto di accesso | Incluso il comando di apertura per il transito autorizzato. |

Il testo iniziale è stato quindi riesaminato e la nuova formulazione
concordata è la seguente:

> Il progetto riguarda la realizzazione di un sistema automatico di
> controllo degli accessi veicolari mediante riconoscimento delle targhe.
> L'obiettivo è consentire l'accesso autorizzato dei veicoli a un'area
> controllata, riducendo la necessità di intervento manuale.
>
> Il contesto operativo prevede la presenza di un varco fisico presso
> il quale è installata una telecamera destinata all'acquisizione
> delle immagini delle targhe dei veicoli in arrivo.
>
> Il diritto di accesso viene verificato confrontando l'identificativo
> della targa riconosciuta con le informazioni sulle autorizzazioni
> conservate in una base di dati interna al sistema.
>
> Il sistema comprende l'emissione del comando di apertura del varco
> per consentire il transito dei veicoli autorizzati.
>
> Eventuali errori di identificazione, verifiche errate delle
> autorizzazioni o comandi di apertura impropri possono compromettere
> la correttezza e la sicurezza del controllo degli accessi.

La versione corrente è conservata nel
[documento progettuale](../project/PROJECT_FRAMING.md); la prima
formulazione rimane nel diario per rendere osservabile la motivazione
della revisione, non come sorgente aggiuntiva del modello.

L'episodio mostra una difficoltà concreta della comunicazione della
conoscenza: chi conosce già il contesto può lasciare implicite
informazioni che un interlocutore, con conoscenze ed esperienze
differenti, non può ricavare dal solo testo. Il confronto delle
interpretazioni consente di rendere esplicita questa conoscenza.
Il passaggio agli MR diventa quindi anche un'occasione di riesame
del problema assegnato. Il documento iniziale conforme non era
necessariamente completo dal punto di vista informativo.

Questo costituisce una motivazione per
[affiancare testo discorsivo e rappresentazione formale](../../../DDTA_INTRODUCTION.md#introduzione-documentazione-e-semantica).
Negli approfondimenti successivi il progettista dovrà rendere
esplicite le entità e le relazioni destinate all'elaborazione semantica:
una scelta non espressa non può essere trattata come una dichiarazione
RDF. La formalizzazione non recupera automaticamente la conoscenza
implicita e non garantisce la completezza del modello; testo e
rappresentazione formale sono complementari. Il Framing conserva la
propria natura discorsiva e non introduce ancora dichiarazioni Turtle.

Il caso documenta l'applicazione dei principi di esternalizzazione
della conoscenza, revisione iterativa e integrazione precoce della
sicurezza. La precisazione del perimetro rende ora pertinente anche
il rischio di verifica errata delle autorizzazioni o di comando
improprio di apertura. Non sono state condotte misure cognitive
né analisi semantiche di sicurezza in questa fase.

La verifica automatica è stata ripetuta sul testo revisionato:
i controlli di struttura e relazioni hanno restituito entrambi
lo stato `conform`, senza finding. L'esito conferma la conformità
documentale della revisione, non la completezza del problema.

<a id="diario-framing-ciclo-vita"></a>

### Il ciclo di vita nell'identificazione delle responsabilità

Il riesame preliminare delle responsabilità di Plate Gate si era
inizialmente concentrato sulle attività svolte in relazione al
transito di un veicolo: acquisizione delle immagini, riconoscimento
della targa, verifica dell'autorizzazione e comando di apertura del
varco. Considerando un diverso momento del ciclo di vita, il
progettista ha rilevato che il sistema deve anche essere predisposto
per poter operare e che occorre poter aggiornare le risorse software
necessarie al suo funzionamento.

È quindi emersa un'ulteriore esigenza: il progetto deve comprendere
il reperimento, l'installazione e l'aggiornamento delle risorse
software. Le modalità di distribuzione, acquisizione, installazione
e aggiornamento e le eventuali misure di protezione saranno
approfondite attraverso le Decision pertinenti. Non si presume che
Plate Gate svolga autonomamente queste attività: possono essere
coinvolti altri sistemi, strumenti o figure responsabili.

Il Framing revisionato nel passo precedente è stato mantenuto e
integrato con il seguente paragrafo:

> Il progetto comprende inoltre il reperimento, l'installazione e
> l'aggiornamento delle risorse software necessarie al funzionamento
> del sistema.

Il [documento progettuale corrente](../project/PROJECT_FRAMING.md)
contiene tale integrazione. Le attività di funzionamento operativo
già individuate non sono state modificate.

Questa esigenza evidenzia come la disponibilità e l'integrità delle
risorse software siano questioni che possono emergere anche rispetto
all'acquisizione, alla predisposizione e all'aggiornamento del sistema.
Non si tratta ancora di risultati di un'analisi di minacce e non
sono state selezionate misure di protezione.

L'aggiornamento è un concetto generale e non presuppone che la
soluzione utilizzi modelli ML. Se saranno adottati modelli
addestrabili, potranno emergere esigenze specifiche di adattamento,
riaddestramento, valutazione ed eventuale adozione delle nuove
versioni. Il riaddestramento non implica automaticamente
l'aggiornamento del modello in esercizio. Tali responsabilità non
vengono introdotte anticipatamente mediante una scelta di tecnologia.

La [prospettiva del ciclo di vita](../../../DDTA_INTRODUCTION.md#introduzione-ciclo-vita)
è coerente con il riferimento di ingegneria della sicurezza NIST
SP 800-160 e con l'approccio specialistico STRIDE-AI, che analizza
gli asset lungo il ciclo di vita ML
([Mauri e Damiani, 2022](../../../DDTA_INTRODUCTION.md#bib-mauri-damiani-2022)).
Il caso di studio adotta il criterio generale di considerare
momenti differenti del ciclo di vita per individuare responsabilità
altrimenti trascurate; non applica ancora STRIDE-AI né un modello
di ciclo di vita obbligatorio.

La responsabilità candidata relativa al reperimento, all'installazione
e all'aggiornamento sarà valutata secondo i criteri di autonomia
previsti per gli MR. La scelta di organizzarla in uno o più MR
resta da motivare, senza attribuire preventivamente identificativi
definitivi. La verifica automatica della revisione integrata del
Framing ha restituito lo stato `conform` per struttura e relazioni,
senza finding.

<a id="diario-mr001"></a>

## Prima responsabilità: acquisizione dell'immagine della targa

<a id="diario-mr001-identificazione"></a>

### Identificazione e delimitazione

A partire dal Project Framing, si individuano preliminarmente quattro
responsabilità connesse all'esercizio del sistema: acquisizione delle
immagini, riconoscimento della targa, verifica dell'autorizzazione
ed emissione del comando di apertura. Le esigenze di reperimento,
installazione e aggiornamento delle risorse software sono considerate
anch'esse, senza stabilirne anticipatamente la suddivisione in MR.

La prima responsabilità viene esaminata applicando i
[criteri di identificazione e granularità degli MR](../../../tools/documentation-tool/docs/DDTA_DOCUMENTATION.md#doc-scheda-macro-requirement-mr-criteri-di-identificazione-e-granularita).

| Criterio | Applicazione a MR-001 |
|---|---|
| Autonomia della finalità | Ottenere una rappresentazione visiva della targa utilizzabile dal riconoscimento. |
| Autonomia del risultato | L'immagine è un risultato significativo per il progetto, indipendentemente dalla tecnica di riconoscimento adottata. |
| Autonomia progettuale | Le modalità, le condizioni e la qualità dell'acquisizione possono essere approfondite separatamente. |

La trasmissione delle immagini viene considerata una funzione di
supporto alla disponibilità del risultato dell'acquisizione, non
un MR autonomo a questo livello di analisi. Restano esclusi
riconoscimento, verifica delle autorizzazioni e comando di apertura.

Il documento [MR-001 — Acquisizione dell'immagine della targa](../project/MR/MR-001.md)
utilizza le sezioni Intent, Context e Scope secondo il
[contratto documentale degli MR](../../../tools/documentation-tool/docs/DDTA_DOCUMENTATION.md#doc-scheda-macro-requirement-mr-formato-e-contratto-documentale).
Il formato può essere predisposto mediante il comando
`DDTA: Create Document`, descritto nella
[guida d'uso VS Code — Creazione guidata nell'editor](../../../tools/vscode-tool/docs/DDTA_VSCODE_USAGE.md#creazione-guidata-nelleditor).
Nel caso di studio il documento predisposto viene introdotto nella
copia di lavoro con il percorso relativo `MR/MR-001.md`.

<a id="diario-mr001-formalizzazione"></a>

### Formalizzazione progressiva

Il testo dell'MR consente già di costruire una rappresentazione
RDF preliminare. Al primo livello si era ipotizzato un sistema
logico di acquisizione genericamente denominato
`PlateAcquisitionSystem`. Il riesame del Framing permette invece
di identificare direttamente la telecamera, che fa parte del
contesto assegnato. Il modello la rappresenta come `CameraSystem`,
senza descriverne componenti, tecnologia o interfacce.

Si utilizza il vocabolario CORE: le relazioni illustrate nelle
schede [System](../../../ontologies/core/DDTA_CORE.md#ddta-core-02)
e [Function](../../../ontologies/core/DDTA_CORE.md#ddta-core-03)
consentono di distinguere l'acquisizione, funzione primaria,
dalla trasmissione, funzione di supporto. Quest'ultima è
dichiarata come [CommunicationFunction](../../../ontologies/core/DDTA_CORE.md#ddta-core-12).

La formulazione dei [Contract](../../../ontologies/core/DDTA_CORE.md#ddta-core-07)
e degli [elementi contrattuali](../../../ontologies/core/DDTA_CORE.md#ddta-core-08)
rende esplicita una distinzione significativa tra `Plate`, la
targa fisica oggetto dell'acquisizione, e `PlateImage`, la sua
rappresentazione informativa. Gli elementi contrattuali descrivono
i requisiti applicabili, non particolari targhe o immagini
realmente acquisite. Si dichiara la presenza minima di un elemento
mediante `minOccurs`, senza fissarne il limite superiore.
Il contratto di uscita dell'acquisizione è riutilizzato per
l'ingresso e l'uscita della trasmissione, poiché non sono ancora
stati identificati requisiti contrattuali differenti.

La distinzione tra targa fisica e immagine digitale è rilevante
anche per l'analisi di sicurezza: le possibili alterazioni riguardano
entità differenti. Non è però ancora un risultato di un'analisi
di sicurezza.

La scelta del livello di dettaglio è intenzionale. L'elemento
`Plate` rappresenta la targa osservata dall'ottica, non una targa
fisica trasferita attraverso un'interfaccia software.
`PlateImage` rappresenta l'immagine prodotta. A questo livello
non occorre descrivere il percorso ottico, il sensore, la formazione
del segnale o gli algoritmi interni di elaborazione dell'immagine.

La telecamera potrebbe essere un prodotto acquistato da un
fornitore terzo, del quale non si dispone necessariamente di una
descrizione completa del funzionamento interno. È quindi possibile
trattarla come un sistema a scatola nera al livello di astrazione
adottato, rappresentandone le capacità, i contratti e, quando
definite, le interfacce rilevanti per l'integrazione e l'analisi
di sicurezza. Non si presume che la telecamera sarà acquistata
né che l'attuale descrizione sia già sufficiente per tutte le
analisi. Se dallo studio emergono esigenze ulteriori (per esempio,
informazioni sulle dipendenze software, sulle modalità di
aggiornamento o sulle garanzie offerte dal fornitore), esse devono
essere acquisite e documentate; la mancanza di visibilità interna
non dimostra l'assenza di rischi. In questa fase la distinzione tra
`Plate` e `PlateImage` è ritenuta sufficiente a descrivere il
risultato atteso della funzione senza imporne la realizzazione.

La necessità della comunicazione è nota, ma non lo sono ancora
le risorse che ne costituiscono le estremità. Per questo non viene
dichiarato un individuo di
[CommunicationChannel](../../../ontologies/core/DDTA_CORE.md#ddta-core-13).
Il CORE richiede per ciascun canale una sorgente e una destinazione.
La relativa descrizione verrà introdotta quando le informazioni
saranno disponibili attraverso gli approfondimenti progettuali.
La mancata dichiarazione del canale non ne implica l'assenza
nella futura soluzione.

Questi passaggi illustrano l'esternalizzazione progressiva della
conoscenza: la formalizzazione rende discutibili sia le informazioni
acquisite sia quelle non ancora disponibili. In particolare,
consente di distinguere ciò che è noto, ciò che viene assunto come
scelta progettuale e ciò che resta da stabilire. Non si introduce
una struttura RDF obbligatoria per tutti gli MR né si confonde
il modello preliminare con l'architettura definitiva.

<a id="diario-mr001-verifica"></a>

### Verifica documentale e sintattica

Nell'ambiente di preparazione, la verifica della struttura e delle
relazioni dei documenti correnti ha restituito lo stato `conform`,
senza finding. Il blocco Turtle è sintatticamente valido e
contiene 17 triple. Il documento è mantenuto nello stato
`underReview` in vista del riesame nell'ambiente di lavoro.
La verifica non attesta la completezza funzionale, la conformità
della futura realizzazione o la sicurezza del sistema.

<a id="diario-mr001-attivazione-core"></a>

### Generazione e attivazione di CORE

Il progetto era stato creato senza ontologie attive, configurazione
sufficiente per la redazione discorsiva del Project Framing. Al primo
tentativo di visualizzare MR-001, l'editor ha restituito il messaggio
`No graphics guides for the available project vocabulary`.
La guida grafica CORE era disponibile nella distribuzione, ma il
vocabolario del progetto non conteneva il modulo corrispondente.
La sola presenza del prefisso `ddta:` nel Turtle non attiva l'ontologia.

Il passaggio alla rappresentazione formale richiede la selezione
esplicita della conoscenza normativa pertinente. Per MR-001 è
sufficiente CORE: non occorre ancora attivare PROCESS, DATA o gli
altri moduli specialistici. La procedura è descritta nella
[guida d'uso VS Code — Prima attivazione di un'ontologia](../../../tools/vscode-tool/docs/DDTA_VSCODE_USAGE.md#prima-attivazione-di-unontologia)
e utilizza servizi distinti, riutilizzati dall'editor.

Dalla sessione PowerShell in cui `$framework` identifica la radice
della distribuzione DDTA e `$project` la radice del progetto indipendente,
si esegue il comando dell'[Ontology Tool](../../../tools/ontology-tool/README.md#comandi-principali):

```powershell
python -B "$framework\tools\ontology-tool\ontology_from_md.py" `
    --source "$framework\ontologies\core\DDTA_CORE.md" `
    --generate `
    --output-dir "$project\owl"
```

L'Ontology Tool valida le dichiarazioni normative nella guida CORE
e genera il file `owl/core.ttl` nella copia di lavoro. La fonte
autorevole rimane il Markdown ontologico; il Turtle generato può
essere rigenerato attraverso il medesimo strumento. Non si aggiunge
l'OWL generato ai glob dei documenti di modello o di riferimento.

Il manifest `ddta-project.yaml` viene integrato con le dichiarazioni:

```yaml
ontologyModules:
  core: owl/core.ttl
activeModules:
  - core
```

Il primo campo identifica il vocabolario disponibile e il secondo
seleziona i moduli attivi. Il percorso dell'OWL è relativo alla
radice del progetto, come previsto dal
[contratto di configurazione della conoscenza normativa](../../../tools/vscode-tool/docs/DDTA_VSCODE_USAGE.md#conoscenza-normativa-esplicita).
Anche la copia distribuita del manifest di Plate Gate conserva
questa scelta; per riprodurla si genera l'OWL nella copia di lavoro
prima dell'apertura dell'editor. Il file generato non viene
duplicato nella distribuzione dell'esempio.

Dopo il salvataggio del manifest, si ricarica la finestra mediante
`Developer: Reload Window`. Il Vocabulary Registry acquisisce le
dichiarazioni OWL configurate e ne rende disponibile il vocabolario
all'assistenza alla scrittura e ai servizi che lo utilizzano.
Il Visualization Tool associa a tale vocabolario le
[regole grafiche CORE](../../../ontologies/core/DDTA_CORE_VISUALIZATION.md).
Il suo input progettuale è il Turtle contestuale pubblicato dal
servizio di composizione documentale, non la prosa dei documenti
né l'albero di selezione.

Il profilo `analysis-profile.yaml` rimane invariato con
`engines: []`: la visualizzazione del modello non richiede
l'abilitazione di uno dei motori di analisi. Al termine di questa
operazione il progetto dispone della conoscenza necessaria per
la prima formalizzazione. Nel percorso effettivamente seguito
l'attivazione è stata completata dopo la stesura di MR-001, in
seguito al tentativo di visualizzazione. Per una nuova applicazione
la si colloca prima della scrittura del primo blocco Turtle, così
da rendere disponibile da subito l'assistenza basata sul vocabolario.

<a id="diario-mr001-visualizzazione"></a>

### Prima visualizzazione di MR-001

Con MR-001 come documento di contesto, nella palette dei comandi
si selezionano `DDTA: Open Contextual Authoring` e
`DDTA: Open Context Visualization`. La vista completa mostra il
modello RDF corrente; il pannello delle selezioni consente di
consultare e modificare la rappresentazione delle classi e delle
relazioni senza alterare il Turtle.

La prima prova nell'ambiente di lavoro Windows/VS Code ha avuto
esito positivo dopo l'attivazione di CORE. La schermata mostra
l'unica ontologia disponibile, le sue 15 classi selezionate e il
risultato nella vista completa, con stato aggiornato.

![Schermata di VS Code con la vista completa di MR-001: pannello delle classi CORE, sistema CameraSystem, funzione primaria AcquirePlateImage, funzione di supporto SendPlateImage e rispettivi contratti di ingresso e uscita.](immagini/MR001_VISUALIZATION_CORE_VISTA_COMPLETA.png)

*Prima visualizzazione di MR-001 in Plate Gate. Grafico generato dal DDTA
Visualization Tool a partire dal Turtle contestuale e dalle regole grafiche
CORE, preset Vista completa; schermata acquisita durante la prova
funzionale del 22 dicembre 2026 e fornita dall'autore del caso di studio.*

La composizione rende distinguibili il sistema telecamera, le sue
funzioni e i ruoli di ingresso e uscita dei contratti. `PlateImageContract`
compare in tre posizioni: uscita dell'acquisizione, ingresso della
trasmissione e uscita della trasmissione. Si tratta di tre occorrenze
grafiche contestuali della stessa identità RDF, non di tre contratti
distinti. La cardinalità minima è mostrata nelle rispettive occorrenze
degli elementi contrattuali. Non viene introdotto alcun canale
di comunicazione, in accordo con lo stato del modello.
La disposizione spaziale degli elementi non rappresenta una
sequenza di esecuzione non dichiarata nel Turtle.

L'affiancamento della rappresentazione grafica alla documentazione
testuale consente al progettista di accedere alla conoscenza attraverso
forme rappresentative differenti. Questa scelta si ispira alla teoria
della doppia codifica di Paivio e alla teoria cognitiva dell'apprendimento
multimediale di Mayer, presentate nei
[fondamenti relativi alle rappresentazioni verbali e visuospaziali](../../../DDTA_INTRODUCTION.md#introduzione-rappresentazioni-verbali-visuospaziali).

Nel caso Plate Gate, la disposizione spaziale del sistema, delle
funzioni e dei contratti rende osservabile la composizione funzionale
e permette di riconoscere i ruoli di ingresso e uscita dei contratti.
Nella lettura delle dichiarazioni RDF tali relazioni richiedono
la consultazione delle rispettive asserzioni. L'organizzazione
spaziale è coerente con gli studi di Larkin e Simon sulle
rappresentazioni diagrammatiche, richiamati nella medesima sezione
dell'introduzione.

La possibilità di alternare la descrizione testuale, la rappresentazione
formale RDF e la visualizzazione grafica risponde quindi all'esigenza
di supportare differenti operazioni di comprensione, esplorazione
e riesame della conoscenza progettuale. Il selettore permette di
variare la prospettiva; la rappresentazione corrente va sempre
interpretata in relazione alle selezioni applicate.

La schermata riporta due diagnostiche di visualizzazione, il cui
dettaglio non è visibile perché il pannello è chiuso. L'esito
attesta la disponibilità e la resa della vista completa in questa
prova, non la validazione delle altre viste, l'assenza di
diagnostiche o la sicurezza del sistema.

<a id="diario-mr002"></a>

## Seconda responsabilità: riconoscimento della targa

<a id="diario-mr002-composizione"></a>

### Composizione funzionale

Il risultato dell'acquisizione, rappresentato dal contratto
dell'immagine, costituisce l'ingresso del riconoscimento.
Applicando i [criteri di identificazione degli MR](../../../tools/documentation-tool/docs/DDTA_DOCUMENTATION.md#doc-scheda-macro-requirement-mr-criteri-di-identificazione-e-granularita),
la finalità del riconoscimento è distinta da quella dell'acquisizione
e il suo risultato, l'identificativo alfanumerico, è significativo
per la verifica del diritto di accesso. La progettazione delle
tecniche di riconoscimento costituisce un ulteriore spazio di
approfondimento. Queste considerazioni giustificano una seconda
responsabilità autonoma.

Nel documento [MR-002 — Riconoscimento della targa](../project/MR/MR-002.md)
si introduce `PlateRecognitionSystem`, un secondo sistema logico
distinto da `CameraSystem`. La funzione primaria
`RecognizePlateNumber` ricava l'identificativo della targa
dall'immagine. Le funzioni di supporto `ReceivePlateImage` e
`SendPlateNumber` descrivono rispettivamente la ricezione
dell'immagine e la trasmissione dell'identificativo per la
successiva verifica.

L'identificativo è descritto come stringa alfanumerica, senza
stabilire a questo livello una codifica, un formato o una
lunghezza. Il requisito di presenza minima di un elemento
`PlateNumber` riguarda il risultato atteso del riconoscimento.
La gestione dei casi in cui non sia possibile ricavare tale
risultato rimane da progettare. Non si introduce ancora una
particolare tecnica OCR, né si presume un numero di modelli o
una specifica piattaforma di esecuzione. La separazione dei
sistemi è una scelta di organizzazione logica; non determina
da sola la loro collocazione fisica.

<a id="diario-mr002-riuso"></a>

### Riutilizzo del contratto dell'immagine

`PlateImageContract` è già dichiarato in
[MR-001](../project/MR/MR-001.md). Nella funzione di ricezione e
nell'ingresso del riconoscimento se ne riutilizza lo stesso IRI,
senza duplicare il contratto o i suoi elementi. Come descritto
nella [guida relativa ai collegamenti documentali](../../../tools/documentation-tool/docs/DDTA_DOCUMENTATION.md#doc-gerarchie-e-relazioni-trasversali-collegamento-automatico-con-la-conoscenza-progettuale),
la conoscenza che collega i due documenti è ricavabile dalle
asserzioni RDF condivise. Non si aggiunge una relazione
`dependsOn` al solo scopo di ripetere tale associazione.

Il nuovo `PlateNumberContract` è utilizzato anche in ingresso e
in uscita dalla funzione di trasmissione dell'identificativo,
secondo la stessa scelta di rappresentazione adottata per
l'immagine. La condivisione di un contratto non dichiara di per
sé un collegamento di comunicazione, uno scambio avvenuto o
una sequenza temporale.

Il progettista ha scelto di rinviare la descrizione dei canali
alle Decision di integrazione dei sistemi, dopo aver individuato
le responsabilità e le capacità funzionali pertinenti negli MR.
Il modello corrente descrive che cosa deve essere comunicato
e quali funzioni offrono le relative capacità. Le modalità di
collegamento e quelle di realizzazione potranno essere deliberate
progressivamente. Questa scelta riguarda il percorso applicativo,
non impone un ordine rigido per tutti i progetti DDTA.

<a id="diario-mr002-verifica"></a>

### Verifica dei documenti e preparazione del riesame grafico

Il riesame del secondo MR consente di consultare congiuntamente
le due responsabilità e il relativo modello semantico. Con
`MR-002.md` come documento di contesto, si apre l'authoring
contestuale e si includono nella selezione MR-001 e MR-002.
L'esportazione del Turtle contestuale alimenta il componente
di visualizzazione indipendente. Nella vista completa il
riesame riguarda entrambi i sistemi, le loro funzioni e i
contratti condivisi, senza introdurre canali non dichiarati.

Nell'ambiente di preparazione, la struttura documentale e le
relazioni dei documenti correnti sono conformi, senza finding.
Il Turtle composto conserva 34 triple distinte e la generazione
Mermaid ha esito positivo con tutti e quattro i preset distribuiti.
La prova automatica conferma la conservazione del grafo dopo
l’esportazione Turtle e la provenienza della dichiarazione del
contratto dell’immagine da MR-001. Sono presenti diagnostiche
informative relative alle occorrenze grafiche di identità RDF
condivise, non errori di generazione. La prova
nell'interfaccia VS Code del progetto di lavoro resta distinta
da questa verifica automatica. MR-002 è predisposto con stato
`underReview` per il riesame.

<a id="diario-mr002-riesame-contesto"></a>

### Riesame nell'editor e selezione contestuale

Nell'ambiente di lavoro Windows/VS Code, il progettista ha
aggiunto MR-002 alla selezione documentale che comprendeva
MR-001. La rappresentazione grafica si è aggiornata coerentemente
con la nuova selezione. È stata quindi eseguita una seconda prova:
deselezionando MR-001, gli elementi visualizzati grazie alle sue
dichiarazioni sono scomparsi dal grafico.

Le due operazioni non richiedono la riscrittura manuale del
Turtle composto né la produzione di un diagramma manuale.
Il servizio di composizione documentale seleziona le asserzioni
dei documenti inclusi e pubblica il corrispondente Turtle;
il Visualization Tool rielabora tale input mantenendo
l'indipendenza dal selettore documentale, secondo il principio
descritto nella [guida relativa alla composizione RDF e alle
proiezioni grafiche](../../../tools/documentation-tool/docs/DDTA_DOCUMENTATION.md#doc-composizione-e-selezione-della-conoscenza-composizione-rdf-e-proiezioni-grafiche).

Una verifica automatica complementare, eseguita nell'ambiente
di preparazione con gli stessi documenti, ha confrontato il
Turtle delle selezioni:

| Selezione | Triple distinte | Risultato |
|---|---:|---|
| MR-001 e MR-002 | 34 | Include le asserzioni di entrambi i documenti. |
| Solo MR-002 | 17 | Esclude le asserzioni apportate da MR-001. |
| Ripristino della selezione iniziale | 34 | Restituisce lo stesso Turtle della prima selezione. |

Nella seconda configurazione i riferimenti a `PlateImageContract`
scritti in MR-002 rimangono nel grafo, mentre la dichiarazione
del suo tipo e della sua composizione, contenute esclusivamente
in MR-001, non fanno parte del Turtle selezionato. L'esclusione
da una vista non cancella le dichiarazioni dai documenti
sorgente e non dimostra l'inesistenza delle entità nella
soluzione complessiva.

Questa operazione è distinta dalla selezione delle classi e
relazioni nel pannello del Visualization Tool: la selezione
documentale determina la conoscenza messa a disposizione del
componente, mentre la configurazione grafica stabilisce la
proiezione di tale conoscenza. La separazione consente di
consultare una responsabilità singolarmente o insieme alle
responsabilità connesse.

La possibilità di passare tra i due contesti è utilizzata
come supporto di focalizzazione e riesame: la vista circoscritta
permette di concentrarsi sulla responsabilità corrente, mentre
la vista composta permette di recuperare le informazioni
condivise e considerare le interdipendenze. Non si presume
che l'esclusione di un documento sia sempre appropriata, in
particolare per analisi che richiedono una conoscenza più
ampia del sistema.

Il confronto tra i due contesti offre un primo esempio della distinzione
tra responsabilità funzionali e informazioni che le collegano. Il
contratto dell'immagine, consultabile nelle due responsabilità,
costituirà un riferimento per approfondire le modalità di comunicazione
e le esigenze di protezione dell'informazione. Il canale non è ancora
dichiarato: non è quindi possibile concludere, sulla sola base della
rappresentazione corrente, come avvenga lo scambio o quali protezioni
siano adottate. Il riesame non ha ancora comportato l'applicazione
di metodologie di analisi di sicurezza. Nei passaggi successivi il
rapporto fra prospettive di consultazione, domande progettuali e
valutazioni tecniche sarà documentato quando pertinente, secondo i
[criteri di valutazione dello studio](../../../DDTA_INTRODUCTION.md#introduzione-valutazione-e-limiti).

L'esito funzionale confermato dal progettista riguarda
l'aggiornamento della visualizzazione mediante aggiunta ed
esclusione dei documenti. Il ripristino deterministico del
Turtle è stato verificato automaticamente nell'ambiente di
preparazione; non viene attribuito alla prova nell'editor
un esito ulteriore rispetto a quello riportato.

<a id="diario-riferimenti"></a>

## Riferimenti

- [DDTA — Introduzione al framework](../../../DDTA_INTRODUCTION.md), inclusa la [bibliografia generale](../../../DDTA_INTRODUCTION.md#introduzione-bibliografia).
- [DDTA — Organizzazione della documentazione progettuale](../../../tools/documentation-tool/docs/DDTA_DOCUMENTATION.md).
- [DDTA — Standard editoriale della documentazione](../../../DDTA_EDITORIAL_STANDARD.md).
- [DDTA — Guida d'uso VS Code](../../../tools/vscode-tool/docs/DDTA_VSCODE_USAGE.md).
