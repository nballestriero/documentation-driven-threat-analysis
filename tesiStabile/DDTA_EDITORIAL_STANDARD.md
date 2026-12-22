# DDTA — Standard editoriale della documentazione

<a id="editoriale-finalita-e-perimetro"></a>

## Finalità e perimetro

Lo standard disciplina la forma, l'organizzazione e la consultazione dei
documenti della distribuzione Documentation-Driven Threat Analysis (DDTA).
Si propone di rendere la conoscenza accessibile, riconoscibile e riutilizzabile
da soggetti con competenze e responsabilità differenti, preservando la
distinzione tra principi metodologici, definizioni normative, comportamento
del software ed esperienze applicative.

Il Markdown costituisce il formato sorgente. Un documento deve poter essere
consultato autonomamente e riutilizzato in una pubblicazione più ampia,
senza dipendere dalla posizione assegnatagli in tale pubblicazione, dal nome
del repository o dalla macchina dell'autore. La presentazione in LaTeX,
PDF o HTML è distinta dalla redazione e dalla gestione delle fonti.

Lo standard si applica alla documentazione del framework, comprese le
specifiche ontologiche, le guide degli strumenti e i materiali didattici.
Non sostituisce le regole del [metodo documentale DDTA](tools/documentation-tool/docs/DDTA_DOCUMENTATION.md)
per i documenti del sistema da progettare, né gli schemi delle dichiarazioni
formali, né le [convenzioni di sviluppo software](tools/DDTA_SOFTWARE_DEVELOPMENT.md).
In caso di prescrizioni specifiche sul formato interpretato dagli strumenti,
queste prevalgono sulle convenzioni editoriali.

## Indice navigabile

- [Finalità e perimetro](#editoriale-finalita-e-perimetro)
- [Famiglie documentali](#editoriale-famiglie-documentali)
- [Organizzazione della distribuzione](#editoriale-organizzazione-della-distribuzione)
- [Struttura comune](#struttura-comune)
- [Modelli documentali](#editoriale-modelli-documentali)
- [Convenzioni di rappresentazione](#editoriale-convenzioni-di-rappresentazione)
- [Editing e manutenzione editoriale](#editoriale-editing-e-manutenzione-editoriale)
- [Pubblicazione editoriale](#pubblicazione-editoriale)
- [Verifica e adozione progressiva](#editoriale-verifica-e-adozione-progressiva)

<a id="editoriale-famiglie-documentali"></a>

## Famiglie documentali

La famiglia individua la responsabilità prevalente del documento e orienta
il lettore sulla natura delle informazioni che vi trova. I documenti con
più responsabilità esplicite possono riunirle quando questo preserva la
coerenza della fonte; non sono necessarie copie distinte dello stesso
contenuto.

| Famiglia | Responsabilità | Esempio nella distribuzione |
| --- | --- | --- |
| Documento metodologico | Definire principi, concetti, finalità e procedura di applicazione del metodo. | [Introduzione al framework](DDTA_INTRODUCTION.md); [Organizzazione della documentazione progettuale](tools/documentation-tool/docs/DDTA_DOCUMENTATION.md) |
| Documento architetturale | Esplicitare l'architettura generale, le responsabilità e le relazioni tra componenti. | [Architettura di validazione](tools/DDTA_VALIDATION_ARCHITECTURE.md) |
| Specifica ontologica | Definire il vocabolario, la semantica, i vincoli e le dipendenze di un modulo. | [Ontologia CORE](ontologies/core/DDTA_CORE.md) |
| Specifica grafica | Definire le regole di rappresentazione di elementi e relazioni di un modulo. | [Regole grafiche CORE](ontologies/core/DDTA_CORE_VISUALIZATION.md) |
| Specifica software | Definire gli impegni funzionali, i requisiti e i contratti di un componente. | [Specifica dell'infrastruttura VS Code](tools/vscode-tool/docs/DDTA_VSCODE.md) |
| Guida d'uso | Descrivere prerequisiti, operazioni, ingressi, uscite e interpretazione dei risultati. | [Guida d'uso VS Code](tools/vscode-tool/docs/DDTA_VSCODE_USAGE.md) |
| Guida interna | Descrivere componenti, responsabilità, algoritmi, scelte e manutenzione. | [Guida interna VS Code](tools/vscode-tool/docs/DDTA_VSCODE_INTERNALS.md) |
| Standard e convenzioni | Stabilire regole trasversali applicabili a più documenti o componenti. | [Guida allo sviluppo software](tools/DDTA_SOFTWARE_DEVELOPMENT.md) |
| Percorso applicativo e didattico | Mostrare progressivamente l'uso del framework, il ragionamento progettuale, le evidenze e i limiti. | [Diario di bordo Plate Gate](examples/plate-gate/diario/DDTA_DIARIO_DI_BORDO_PLATE_GATE.md) |

Le specifiche di contratti, pattern, politiche ed effetti di sicurezza
appartengono alla documentazione normativa della conoscenza. La loro
articolazione segue gli schemi e le convenzioni specialistiche di riferimento,
senza duplicare la definizione nei documenti metodologici o nelle guide
software.

I file `README.md` svolgono una funzione di orientamento: introducono la
directory, indicano i punti di ingresso e rinviano alle fonti. I materiali
di verifica correnti consentono di consultare e riprodurre le evidenze di test.
Non costituiscono un secondo corpus normativo né uno storico delle revisioni.

<a id="editoriale-organizzazione-della-distribuzione"></a>

## Organizzazione della distribuzione

La [radice della distribuzione](README.md) offre l'accesso alla documentazione
trasversale. Le cartelle mantengono distinte le fonti secondo la loro
responsabilità.

| Posizione | Contenuto |
| --- | --- |
| Radice | Orientamento generale, standard e guide trasversali. |
| `ontologies/<modulo>/` | Specifiche ontologiche, conoscenza specialistica, regole grafiche e risorse del modulo. |
| `tools/<componente>/docs/` | Documentazione tecnica del componente. |
| `tools/common/docs/` | Specifiche e guide dei servizi condivisi. |
| `examples/<caso>/` | Esempi e percorsi applicativi, con separazione tra sorgenti del progetto e materiali didattici. |

La posizione fisica non introduce dipendenze ontologiche o software. In
particolare l'ordine di lettura non coincide necessariamente con l'ordine di
utilizzo dei componenti o con quello delle attività di progettazione.
La collocazione di ciascun documento resta leggibile indipendentemente
dall'eventuale organizzazione di una pubblicazione.

<a id="struttura-comune"></a>

## Struttura comune

### Titolo, sezioni e riferimenti

- Un documento esteso ha un unico titolo principale, espresso con un livello
  Markdown H1. Per i documenti del framework si adotta la forma
  `DDTA — Titolo del documento`. I README e i documenti di progetto
  mantengono le rispettive convenzioni di identificazione.
- Le sezioni usano H2 e le sottosezioni H3, H4 e successivi seguendo la
  gerarchia, senza salti di livello. Non si simulano titoli mediante grassetto
  o dimensioni tipografiche.
- I titoli presentano l'argomento con formulazioni informative e
  preferibilmente nominali. I documenti estesi devono prevedere un indice
  navigabile iniziale, con profondità proporzionata alla loro struttura;
  si usano collegamenti interni funzionanti. L'indice viene ricavato dalle
  intestazioni e mantenuto coerente con esse; la generazione e l'aggiornamento
  saranno automatizzati. Durante l'adozione progressiva si conserva la
  numerazione esistente e si possono introdurre indici Markdown collegati
  ad ancoraggi stabili, senza imporre una rinumerazione manuale.
- I documenti nuovi o normalizzati non inseriscono numeri editoriali nei
  titoli. Numerazione, ordine e profondità pubblicabile dipendono dalla
  pubblicazione. Gli identificativi semantici, dei requisiti, dei documenti
  di progetto e dei casi di test non sono numeri editoriali e si conservano.
- Le procedure conservano l'ordine logico delle operazioni mediante liste
  ordinate, quando l'ordine è significativo.
- I riferimenti ad altre sezioni usano il titolo o un identificativo stabile
  e un collegamento. Per le sezioni che devono essere riferibili in modo
  indipendente dal titolo si può usare un ancoraggio esplicito, univoco nel
  documento, nella forma già adottata dalle guide DDTA:
  `<a id="identificativo-sezione"></a>`. Gli ancoraggi non dipendono dal
  numero di pagina, capitolo o sezione. Non si rinominano ancoraggi esistenti
  senza verificare e aggiornare tutti i riferimenti.

Gli esempi e le guide di un modulo adottano le ulteriori convenzioni già
definite nella [guida di documentazione ed estensione delle ontologie](DDTA_DOCUMENTATION_GUIDE.md).
La migrazione dei riferimenti numerati già presenti avviene insieme alla
verifica degli utilizzatori, non mediante una sostituzione indiscriminata.

### Lingua e stile

La documentazione discorsiva adotta prevalentemente l'italiano, con i
termini tecnici inglesi quando sono denominazioni consolidate o
identificativi necessari. Non si traducono nomi di classi, proprietà,
opzioni di configurazione o simboli del codice. Le citazioni e i titoli
bibliografici mantengono la lingua originale.

Si privilegia uno stile formale, chiaro e prevalentemente al presente.
Le definizioni e le regole si formulano in modo preciso; le indicazioni
operative specificano prerequisiti, azioni, esiti attesi e limiti. Le
proposizioni obbligatorie usano espressioni come «deve»; le raccomandazioni
si distinguono dalle possibilità e dagli aspetti non ancora supportati.

Ogni documento identifica la finalità e il perimetro all'inizio. Il testo
evita riferimenti contingenti al lavoro giornaliero, al nome di un utente
o di un repository, alle esigenze di una specifica tesi o a revisioni
operative non pertinenti. Il diario può esporre la successione logica
degli incrementi e le date delle evidenze quando sono significative per la
riproducibilità. I metadati e gli identificativi di versione previsti dai
contratti restano invariati; lo storico è conservato dal sistema di controllo
delle versioni, non mediante copie dei documenti correnti.

### Autorità e stato delle informazioni

Si distingue la conoscenza normativa (definizioni, dichiarazioni, requisiti
e contratti) dalla loro spiegazione, dagli esempi illustrativi, dalle proposte
e dalle osservazioni sperimentali. Gli stati approvati, esistenti e proposti
sono quelli definiti dalle fonti normative; un esempio o la pubblicazione
di un documento non modifica lo stato delle dichiarazioni.

Una specifica definisce il comportamento atteso. Il codice e i test sono
l'evidenza del comportamento effettivamente implementato. Se una guida
descrittiva contraddice l'implementazione, si verifica il codice e si
corregge l'incongruenza; se la divergenza riguarda un requisito approvato,
la si registra come scostamento da risolvere, senza promuovere
silenziosamente il comportamento del codice a nuovo requisito.

<a id="editoriale-modelli-documentali"></a>

## Modelli documentali

I modelli specificano responsabilità e ordine di lettura consigliato.
Le indicazioni rappresentano sezioni tematiche, non un elenco di titoli
obbligatori: si omettono le parti non pertinenti e si aggregano o
suddividono le sezioni secondo le esigenze del documento. Le convenzioni
più specifiche già adottate rimangono valide.

### Documenti metodologici

- Finalità e perimetro.
- Fondamenti teorici e concettuali.
- Principi metodologici.
- Modello concettuale e procedura di applicazione.
- Esempi e interpretazione.
- Limiti e condizioni di applicabilità.
- Riferimenti.

### Documenti architetturali

- Finalità e perimetro.
- Contesto, principi e vincoli architetturali.
- Componenti, confini e responsabilità.
- Contratti, dipendenze e flussi.
- Scelte architetturali e motivazioni.
- Estendibilità, verifiche e limiti.
- Riferimenti.

### Specifiche ontologiche e conoscenza specialistica

Per le guide ontologiche di modulo si conserva la struttura in cinque parti
definita dalla [guida di documentazione ed estensione delle ontologie](DDTA_DOCUMENTATION_GUIDE.md#organizzazione-comune):

- Fondamenti e obiettivi.
- Definizione del vocabolario.
- Caratterizzazione semantica ed estendibilità.
- Esempi integrativi.
- Generazione ed interoperabilità.

Le schede conservano la struttura prevista dalla guida specialistica:
identificazione, definizione, relazioni, semantica, vincoli e dichiarazioni
formali; interrogazioni ed esempi quando pertinenti. Non si sostituiscono le
convenzioni delle schede con il modello generico di una specifica software.
I documenti specialistici dei contratti, pattern, politiche ed effetti
seguono i rispettivi schemi, con riferimenti alla specifica ontologica.

### Specifiche grafiche

- Finalità, ambito e fonti semantiche.
- Principi e convenzioni grafiche.
- Regole per le classi, le relazioni e le composizioni.
- Esempi delle rappresentazioni e loro interpretazione.
- Rigenerazione deterministica, verifiche e limiti.
- Riferimenti.

Le rappresentazioni grafiche non introducono nuova semantica ontologica.
Le regole dichiarative e gli esempi rigenerabili seguono il contratto del
Visualization Tool.

<a id="documentazione-software"></a>
### Documentazione software

Per ogni componente significativo si mantengono tre responsabilità e tre
documenti conformi alla [guida allo sviluppo software](tools/DDTA_SOFTWARE_DEVELOPMENT.md#2-documentazione).

| Documento | Denominazione convenzionale | Articolazione |
| --- | --- | --- |
| Specifica | `COMPONENT.md` | Finalità e perimetro; responsabilità; requisiti; contratti e interfacce; comportamento; diagnostiche e condizioni di errore; criteri di accettazione; riferimenti. |
| Guida d'uso | `COMPONENT_USAGE.md` | Finalità e perimetro; prerequisiti; installazione e configurazione; utilizzo; esempi; interpretazione dei risultati; risoluzione dei problemi; riferimenti. |
| Guida interna | `COMPONENT_INTERNALS.md` | Finalità e perimetro; architettura; componenti e responsabilità; modelli e contratti dati; flussi di elaborazione; scelte progettuali; estensione e manutenzione; test e tracciabilità; riferimenti. |

Il nome convenzionale identifica la responsabilità del file; i titoli
restano discorsivi. I riferimenti a requisiti e contratti sono condivisi
tra le guide e non vengono ridefiniti con semantiche differenti. La guida
d'uso non duplica gli algoritmi, la guida interna non ripete integralmente
le istruzioni utente. La matrice dei requisiti, delle implementazioni e
dei test segue le convenzioni software esistenti.

### Standard e convenzioni

- Finalità e perimetro.
- Principi e regole generali.
- Convenzioni specifiche e loro condizioni di applicabilità.
- Criteri di conformità, verifica e gestione delle eccezioni.
- Riferimenti.

### Percorsi applicativi e didattici

- Finalità del percorso e presentazione del sistema di esempio.
- Principi metodologici e motivazioni pertinenti.
- Preparazione dell'ambiente e orientamento alle fonti.
- Incrementi riproducibili: domanda progettuale, utilizzo degli strumenti,
  evidenze, decisioni motivate, principi applicati, verifica e limiti.
- Considerazioni conclusive e riferimenti.

Il percorso segue lo sviluppo delle conoscenze e non anticipa le soluzioni.
L'esempio distribuito, la copia di lavoro e la documentazione didattica
sono distinti. Le istruzioni rimandano alle guide nei punti in cui servono,
evitando di riprodurle integralmente.

<a id="editoriale-convenzioni-di-rappresentazione"></a>

## Convenzioni di rappresentazione

### Tabelle, figure e didascalie

Le tabelle riportano intestazioni informative, unità quando necessarie
e terminologia coerente. Non si impiegano tabelle o spazi ripetuti per
simulare impaginazioni; si preferiscono strutture Markdown leggibili.
Tabelle significative riferite nel testo hanno un titolo o una didascalia
testuale riconoscibile immediatamente prima o dopo la tabella.

Le figure sono richiamate nel testo e accompagnate da una descrizione
alternativa significativa e una didascalia immediatamente successiva.
La didascalia identifica il contenuto e, quando pertinente, l'origine,
la configurazione o la revisione delle fonti. I file delle immagini sono
conservati con riferimenti relativi. Si preferiscono formati vettoriali
per diagrammi ed elementi grafici, quando disponibili, e immagini
raster leggibili alle dimensioni di pubblicazione.

Le figure generate mediante un modello di IA dichiarano esplicitamente
il fornitore, il modello effettivamente noto e, quando disponibile, la data.
Le figure costruite dal Visualization Tool a partire dal Turtle sono
attribuite al componente e alle regole pertinenti; non sono attribuite a
un modello di IA. I diagrammi di architettura software restano distinti
dai diagrammi ontologici. Le numerazioni editoriali delle figure e
delle tabelle sono assegnate dalla pubblicazione, non dal file sorgente.

### Blocchi di codice e dichiarazioni formali

I frammenti di codice usano i blocchi delimitati Markdown con il linguaggio
appropriato; simboli, identificativi e percorsi nel testo sono distinguibili
mediante codice in linea. Le procedure indicano la directory di lavoro e
i prerequisiti; i percorsi dipendenti dall'ambiente sono rappresentati con
variabili. Gli esiti attesi sono distinti dagli esiti effettivamente
osservati.

I Markdown interpretati dai componenti possono includere, tra gli altri,
blocchi `yaml ddta-document-schema`, `yaml ddta-ontology`,
`yaml ddta-visualization` e `turtle`, nonché marcatori associati a
esempi e regioni formali. I relativi delimitatori, identificativi,
campi, schema, ordine quando significativo e semantica devono essere
preservati. Non si spostano, riformattano o convertono automaticamente
regioni interpretate senza verificare il contratto del consumatore.
Non si introduce un front matter editoriale obbligatorio nei documenti
senza analizzarne prima l'effetto sui lettori esistenti.

### Fonti e bibliografia

Le citazioni distinguono il riferimento documentale interno da quello
bibliografico esterno. Le affermazioni scientifiche e teoriche che
dipendono da fonti riportano riferimenti verificabili. Le voci bibliografiche
seguono un'impostazione coerente: autore o ente, anno, titolo, sede di
pubblicazione e DOI o URL quando disponibili. Si conservano le identità
bibliografiche indipendentemente dalla numerazione finale; nella redazione
si possono usare richiami autore–anno e collegamenti alla voce bibliografica.
Un eventuale formato strutturato comune dei riferimenti sarà definito con
il contratto dello strumento di pubblicazione. Non si introducono
riferimenti inesistenti o non pertinenti.

### Portabilità e collegamenti

I collegamenti a documenti e risorse interni sono relativi al documento
che li contiene. Non si inseriscono percorsi locali assoluti, nomi
di account, URL temporanei dell'editor o riferimenti a risorse presenti
soltanto nell'ambiente dell'autore. I file del progetto di esempio
distribuito non conservano impostazioni tecniche locali. Le fonti esterne
usano collegamenti persistenti quando disponibili.

<a id="editoriale-editing-e-manutenzione-editoriale"></a>

## Editing e manutenzione editoriale

Gli strumenti di editing e qualità della documentazione del framework
hanno responsabilità distinte dalle attività della metodologia DDTA
e non costituiscono dipendenze dei motori di analisi del progetto.
Si prevedono tre capacità complementari, da implementare separatamente:

| Strumento previsto | Responsabilità |
| --- | --- |
| Documentation Quality Tool | Controllare collegamenti, ancoraggi, didascalie, completezza, nomenclatura, organizzazione, portabilità e conformità della distribuzione. |
| Document Editing Tool | Generare e aggiornare indici e numerazioni, gestire riferimenti e proporre normalizzazioni editoriali. |
| Publication Tool | Selezionare, comporre e ordinare i documenti per la pubblicazione, assegnando la presentazione finale. |

I controlli devono poter essere eseguiti indipendentemente dalla
pubblicazione. Le modifiche proposte dall'editing sono esplicite,
consultabili in anteprima o mediante diff e applicate soltanto su
richiesta dell'autore. Non si eliminano automaticamente risorse o file.
I componenti riutilizzano i servizi comuni pertinenti, senza
duplicarne i lettori o attribuire loro responsabilità metodologiche.
Queste capacità costituiscono attività previste, non funzioni dichiarate
già implementate.

<a id="pubblicazione-editoriale"></a>

## Pubblicazione editoriale

La responsabilità del futuro strumento di pubblicazione DDTA consiste
nel comporre documenti selezionati senza alterare le sorgenti. L'ordine,
la numerazione e le scelte di presentazione sono parametri della singola
pubblicazione. Lo stesso documento può essere consultato nella distribuzione
o incluso in una raccolta, in un manuale o in un'opera accademica.

Lo strumento dovrà gestire la gerarchia dei titoli, gli indici, la numerazione
di sezioni, figure e tabelle, le citazioni, i riferimenti incrociati e
la risoluzione delle risorse rispetto alla rispettiva sorgente. Dovrà
preservare il significato dei blocchi formali e decidere la loro
presentazione attraverso configurazioni dichiarate. Un collegamento a un
documento non incluso non deve diventare implicitamente un riferimento
a una sezione interna inesistente: il suo trattamento è parte della
configurazione della pubblicazione.

La generazione LaTeX e PDF e l'eventuale esportazione HTML sono
obiettivi di pubblicazione, non funzionalità dichiarate già disponibili.
Formato del catalogo editoriale, sintassi definitiva dei riferimenti
bibliografici strutturati e strumenti di composizione saranno definiti
prima della loro implementazione. Non si introduce oggi uno schema
editoriale parallelo alle dichiarazioni normative DDTA.

<a id="editoriale-verifica-e-adozione-progressiva"></a>

## Verifica e adozione progressiva

Lo standard si applica ai nuovi documenti editoriali e guida la revisione
di quelli esistenti. La documentazione viene consolidata quando serve al
percorso applicativo o alla manutenzione del componente, evitando
riscritture generalizzate e inutili. I nomi convenzionali e le strutture
esistenti si modificano soltanto dopo aver verificato le dipendenze.
I riferimenti numerati dei documenti non ancora revisionati rimangono
operativi fino alla rispettiva migrazione.

| Verifica | Criterio |
| --- | --- |
| Identità e responsabilità | Titolo, finalità e famiglia sono riconoscibili; il contenuto non duplica la fonte normativa. |
| Struttura e leggibilità | Gerarchia coerente, sezioni pertinenti, testo, figure e tabelle leggibili. |
| Portabilità | Collegamenti locali e relativi ancoraggi risolvibili; nessun percorso personale nella distribuzione. |
| Autorità ed evidenze | Regole, proposte, esempi e risultati sono distinguibili; affermazioni e attribuzioni verificabili. |
| Integrità formale | Schemi, identificativi, marcatori e dichiarazioni interpretati sono preservati oppure modificati secondo il rispettivo contratto e verificati. |
| Coerenza con l'implementazione | Procedure e comportamenti descritti sono controllati sul codice corrente e con le verifiche pertinenti. |
| Pubblicabilità | Il contenuto non dipende da numeri editoriali fissi o da uno specifico layout di stampa. |

Per le modifiche a documenti consumati dagli strumenti si confrontano
le dichiarazioni formali prima e dopo l'intervento e si ripetono i test
pertinenti. Si verifica esplicitamente l'integrità dei collegamenti e
delle risorse; la prova di equivalenza semantica non sostituisce il
controllo funzionale. Eventuali modifiche intenzionali ai contratti sono
distinte dagli interventi puramente editoriali.

La revisione non dimostra l'efficacia cognitiva delle scelte editoriali.
La leggibilità, l'orientamento e la riproducibilità sono criteri di
progettazione e verifica documentale, non misure sperimentali delle
prestazioni di chi utilizza il framework.
