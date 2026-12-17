# DDTA — Organizzazione della documentazione progettuale

La guida descrive il metodo di organizzazione della documentazione progettuale DDTA. La revisione R7 consolida la specifica documentale per il perimetro della tesi. Il grado di realizzazione degli strumenti e il contratto del servizio di acquisizione sono descritti nella sezione 13.

## 1. Motivazione

Un'ontologia definisce i concetti e le relazioni attraverso cui è possibile rappresentare la conoscenza, ma non impone necessariamente un metodo con cui procedere nella progettazione.

DDTA propone un'organizzazione della documentazione che guidi il progettista nella costruzione progressiva della conoscenza, dalle responsabilità generali alle scelte progettuali e agli approfondimenti funzionali e specialistici.

L'organizzazione documentale e la rappresentazione ontologica svolgono ruoli distinti ma complementari. La prima guida il ragionamento e la suddivisione del lavoro; la seconda formalizza la conoscenza acquisita, rendendola disponibile agli strumenti di interrogazione, validazione, analisi e visualizzazione.

La precedente Base Analysis (BA) costituiva un tentativo di ottenere una rappresentazione strutturata della conoscenza a partire dalla documentazione. L'adozione delle ontologie e degli strumenti semantici supera la necessità di quel linguaggio intermedio. I risultati dello studio precedente sull'organizzazione documentale vengono riesaminati e recuperati selettivamente; BA non costituisce un componente dell'architettura attuale.

## 2. Principi generali

### 2.1 Progettazione progressiva e iterativa

La progettazione procede prevalentemente dal generale allo specifico. La gerarchia documentale guida l'approfondimento delle responsabilità senza impedire di rivedere le scelte precedenti o di introdurre nuove responsabilità emerse durante la progettazione.

La gerarchia documentale non coincide con la decomposizione funzionale, la distribuzione architetturale dei sistemi o la specializzazione ontologica. Una funzione può essere decomposta ricorsivamente senza richiedere una gerarchia documentale ricorsiva.

### 2.2 Testo discorsivo e rappresentazione formale

Il testo discorsivo e le dichiarazioni Turtle possono coesistere nello stesso documento Markdown. Il testo rende comprensibile il modello, conserva le motivazioni delle scelte, le conseguenze e le alternative significative scartate, evitando di perdere il ragionamento progettuale. La rappresentazione RDF/OWL formalizza la conoscenza destinata all'elaborazione semantica.

La conoscenza necessaria ai controlli semantici deve essere dichiarata nel modello: la sua presenza nel testo discorsivo non equivale a una dichiarazione RDF. Non è necessario ripetere integralmente in prosa ogni tripla, né formalizzare ogni motivazione discorsiva. Le dichiarazioni successive possono arricchire individui già introdotti, preservandone l'identità.

### 2.3 Schede e fonte normativa unica

Ogni categoria documentale è descritta mediante una scheda che ne espone natura, finalità, criteri di individuazione, relazioni, formato ed esempi. Il formato è espresso mediante un contratto dichiarativo incorporato nella scheda.

La definizione dichiarativa costituisce l'unica fonte normativa del formato per il futuro Documentation Tool. Dalla stessa definizione saranno derivati il controllo della conformità, la generazione dello scheletro dei documenti e l'assistenza all'editing in VS Code. Eventuali rappresentazioni derivate non costituiscono standard indipendenti mantenuti manualmente. I contratti delle schede e il contratto comune della sezione 10 costituiscono la specifica di riferimento R7. La loro rappresentazione interna e le interfacce software saranno progettate prima dell’implementazione.

La conformità formale non dimostra la correttezza metodologica della progettazione. La valutazione della granularità, della qualità delle motivazioni e dell'adeguatezza delle scelte rimane un'attività progettuale.

### 2.4 Continuità degli esempi e percorso di lettura

Le guide DDTA condividono un esempio progettuale, denominato Plate Gate, sviluppato progressivamente per illustrare l'applicazione del metodo e degli strumenti. Ciascuna guida riprende la conoscenza introdotta nelle precedenti e la arricchisce attraverso i concetti, le relazioni e le capacità di analisi di propria competenza.

Gli elementi dell'esempio vengono introdotti prima di essere utilizzati, spiegandone la necessità e le motivazioni. Le soluzioni non sono presentate come risultati precostituiti. Le dichiarazioni Turtle e le rappresentazioni grafiche riflettono la conoscenza raggiunta nella fase illustrata; gli stati intermedi devono essere distinguibili dal modello completo. Gli esempi specialistici possono affiancare Plate Gate quando necessari per illustrare concetti non coperti dal caso principale.

L'ordine definitivo delle guide sarà verificato durante il consolidamento complessivo. Il loro insieme dovrà formare un percorso di lettura omogeneo, comprensibile senza conoscere le discussioni avvenute durante lo sviluppo.

Plate Gate illustra la progettazione nativa secondo DDTA. DermaTriage, derivante da un progetto reale preesistente, sarà utilizzato come caso di studio per un'applicazione retrospettiva del metodo. Le due attività hanno finalità distinte: spiegazione del percorso progettuale e valutazione dell'applicabilità a un caso reale.

### 2.5 Integrazione della sicurezza nel processo progettuale

L'analisi di sicurezza costituisce un'attività trasversale che accompagna la progettazione delle funzionalità del sistema fin dalle sue fasi iniziali.

La metodologia DDTA promuove l'introduzione precoce di forme di threat modeling, attraverso le quali individuare potenziali minacce, obiettivi di sicurezza ed esigenze di protezione sulla base della conoscenza disponibile.

Analogamente alla progettazione funzionale, l'analisi di sicurezza procede attraverso successivi livelli di approfondimento. L'introduzione di nuove funzioni, sistemi, contratti, risorse e modalità di realizzazione permette di identificare ulteriori minacce e di affinare le valutazioni precedenti.

I risultati dell'analisi contribuiscono al processo decisionale e possono determinare la revisione delle soluzioni considerate, l'introduzione di nuovi requisiti o l'individuazione di nuove responsabilità progettuali.

La sicurezza non costituisce pertanto una fase conclusiva di verifica di una progettazione già definita, ma partecipa alla sua costruzione ed evoluzione.

L'ordine espositivo delle guide DDTA, necessario alla comprensione progressiva dei concetti e degli strumenti, non deve essere interpretato come una separazione temporale tra progettazione funzionale e analisi di sicurezza.

## 3. Inquadramento del problema progettuale (Project Framing)

### 3.1 Definizione e finalità

Il Project Framing costituisce il punto di ingresso nella documentazione DDTA. Introduce il problema, le motivazioni, il contesto e le finalità generali del progetto. Svolge una funzione di orientamento cognitivo (*warm-up*), predisponendo il lettore alla comprensione degli approfondimenti successivi.

L'identificazione delle responsabilità è relativa al problema assegnato. Occorre distinguere le finalità e i vincoli già assegnati dalle scelte ancora demandate al progettista, senza anticipare la decomposizione in MR o la soluzione dettagliata.

### 3.2 Organizzazione e formato

Ogni progetto contiene esattamente un documento `PROJECT_FRAMING.md` nella propria radice. Il documento è esclusivamente discorsivo: non richiede metadati YAML, dichiarazioni Turtle o una suddivisione obbligatoria in sezioni. È identificato automaticamente attraverso nome e posizione.

Il Project Framing non costituisce un livello della gerarchia documentale e non partecipa alle relazioni `parent` e `dependsOn`. Gli MR non devono referenziarlo. Gli strumenti possono presentarlo come introduzione generale o radice virtuale di navigazione, senza aggiungere relazioni gerarchiche al modello.

### 3.3 Esempio progressivo — Plate Gate

Il progetto riguarda la realizzazione di un sistema automatico di controllo degli accessi veicolari mediante riconoscimento delle targhe. L'obiettivo è consentire la verifica del diritto di accesso di un veicolo a un'area controllata, riducendo la necessità di intervento manuale. Il riconoscimento della targa costituisce la modalità di identificazione assegnata al progetto.

Eventuali errori di identificazione o tentativi di accesso non autorizzato possono compromettere la correttezza del controllo degli accessi. La progettazione considera pertanto sia le esigenze funzionali sia quelle di sicurezza, approfondendole progressivamente.

Questo esempio di testo introduttivo non presuppone una particolare architettura, tecnologia OCR o misura di protezione.

### 3.4 Contratto documentale

Le intestazioni del Project Framing sono esclusivamente espositive; non rappresentano sezioni metodologiche standardizzate. Non sono ammessi blocchi di metadati DDTA o dichiarazioni Turtle.

```yaml ddta-document-schema
record: projectDocument
identity:
  filename: PROJECT_FRAMING.md
  location: projectRoot
cardinality:
  min: 1
  max: 1
metadata:
  allowed: false
sections:
  additionalSections: true
ontology:
  allowed: false
```

## 4. Scheda — Macro Requirement (MR)

### 4.1 Definizione e finalità

Un Macro Requirement individua una responsabilità generale e coerente all'interno del problema progettuale assegnato, caratterizzata da una finalità distinguibile, da un risultato significativo per il progetto e da un proprio spazio di approfondimento progettuale.

Il MR costituisce un punto di partenza per l'organizzazione e la suddivisione del lavoro. Non determina necessariamente l'architettura, la tecnologia o la composizione funzionale attraverso cui la responsabilità sarà soddisfatta. Non corrisponde necessariamente a un singolo individuo `ddta:System` o `ddta:Function`.

### 4.2 Criteri di identificazione e granularità

| Criterio | Significato | Domanda guida |
|---|---|---|
| Autonomia della finalità | La responsabilità risponde a un'esigenza distinguibile del progetto. | Perché esiste questa responsabilità? |
| Autonomia del risultato | Il risultato ha un significato per il progetto, non soltanto all'interno della realizzazione di un'altra responsabilità. | Quale risultato significativo deve essere ottenuto? |
| Autonomia progettuale | La responsabilità possiede un proprio spazio di approfondimento e di scelta. | È possibile affrontarne la progettazione separatamente, considerando le dipendenze? |

Il risultato può consistere nella produzione di informazioni, nell'erogazione di un servizio, nella modifica di uno stato o in un altro effetto rilevante.

L'autonomia non implica isolamento. Responsabilità autonome possono dipendere l'una dall'altra e concorrere alla medesima finalità complessiva.

I tre criteri devono essere considerati congiuntamente, in relazione al problema assegnato. Non costituiscono un algoritmo di classificazione, né garantiscono una sola decomposizione possibile.

### 4.3 Indicatori di supporto

| Indicatore | Utilità per il progettista |
|---|---|
| Confini contrattuali | Individuare input e output significativi che delimitano la responsabilità. |
| Autonomia potenziale del sistema | Valutare se la responsabilità potrebbe essere affidata a un sistema o servizio autonomo con interazioni definite. |
| Evoluzione della realizzazione | Valutare se la soluzione può cambiare preservando le altre responsabilità. |
| Condizioni di attivazione | Riconoscere esigenze attivate in circostanze differenti. |
| Ciclo di vita | Distinguere, ad esempio, responsabilità operative ed evolutive. |

Gli indicatori supportano l'applicazione dei criteri; non sono condizioni tutte obbligatorie e non prevedono punteggi o soglie. La possibilità di immaginare sistemi autonomi non impone di realizzarli separatamente. La presenza di un contratto o di una funzione ontologica, considerata isolatamente, non è sufficiente a giustificare un MR.

### 4.4 Organizzazione gerarchica

Tutti i MR appartengono allo stesso livello documentale. Un MR non può essere figlio di un altro MR né di una Decision.

La composizione della soluzione e la suddivisione del lavoro necessario a soddisfare una responsabilità vengono affrontate attraverso le Decision. La decomposizione delle funzioni può essere rappresentata nel modello ontologico senza introdurre sotto-MR.

### 4.5 Evoluzione e revisione della granularità

L'insieme dei MR non deve essere necessariamente completo all'inizio della progettazione.

| Situazione | Azione metodologica |
|---|---|
| Una responsabilità è complessa ma coerente. | Approfondirla attraverso le Decision. |
| Un MR accorpa più responsabilità sufficientemente autonome. | Riesaminare la granularità e suddividerlo in più MR sullo stesso livello. |
| Emerge una nuova responsabilità. | Valutarla attraverso i criteri e, se acquisita dal progetto, introdurre un nuovo MR. |

La complessità invita a riesaminare la granularità, ma non implica necessariamente una suddivisione.

Una Decision può far emergere la necessità di introdurre un nuovo MR. La provenienza progettuale di tale MR non costituisce una relazione gerarchica e deve essere distinta anche dalle dipendenze funzionali. I nomi e la rappresentazione formale di queste relazioni saranno definiti nella sezione dedicata.

Quando un MR viene suddiviso, l'originario non diventa il padre dei nuovi MR. La revisione deve preservare la conoscenza già acquisita e comportare il riesame delle Decision, dei riferimenti documentali e delle dichiarazioni ontologiche interessate.

### 4.6 Esempio progressivo — Plate Gate

#### 4.6.1 Problema assegnato

Progettare un sistema automatico di controllo degli accessi veicolari mediante riconoscimento delle targhe.

Il riconoscimento delle targhe appartiene al problema assegnato. La scelta tra identificazione mediante targa e altre modalità, come RFID, non è quindi demandata al progettista in questo esempio. Rimangono da definire le modalità di acquisizione, riconoscimento e verifica dell'autorizzazione, nonché l'architettura della soluzione.

#### 4.6.2 Individuazione iniziale delle responsabilità

Per verificare il diritto di accesso mediante una targa occorre disporre di informazioni che permettano di identificarla. Si considera inizialmente una soluzione basata sull'acquisizione di immagini: occorre ottenere un'immagine utilizzabile, ricavarne l'identificativo alfanumerico e verificare se tale identificativo corrisponda a un veicolo autorizzato.

| MR | Responsabilità | Risultato atteso | Spazio di approfondimento |
|---|---|---|---|
| MR-001 | Acquisizione dell'immagine della targa | Immagine utilizzabile per il riconoscimento | Modalità e condizioni di acquisizione, caratteristiche del sistema di acquisizione. |
| MR-002 | Riconoscimento della targa | Identificativo alfanumerico | Tecniche di riconoscimento e gestione degli esiti. |
| MR-003 | Verifica dell'autorizzazione all'accesso | Esito della verifica | Disponibilità delle informazioni di autorizzazione, modalità di confronto e gestione degli esiti. |

Le finalità e i risultati sono distinti; ciascuna responsabilità apre un proprio spazio progettuale. L'immagine prodotta dall'acquisizione è utilizzabile dal riconoscimento, il cui risultato può a sua volta essere utilizzato per la verifica dell'autorizzazione. Questi scambi suggeriscono confini contrattuali preliminari, non ancora contratti completi.

```text
MR-001                 MR-002                 MR-003
Acquisizione          Riconoscimento        Autorizzazione
       -- immagine -->       -- targa -->          -- esito -->
```

Lo schema rappresenta soltanto il passaggio concettuale dei risultati tra responsabilità; non specifica la direzione dei canali, la sequenza di esecuzione o la gerarchia documentale.

È possibile immaginare tre sistemi autonomi: un sistema di acquisizione mediante telecamera, un sistema di elaborazione dell'immagine e un sistema di verifica delle autorizzazioni. Questa possibilità sostiene la separazione delle responsabilità ma non costituisce una decisione architetturale già adottata.

La suddivisione è iniziale, non esaustiva. L'eventuale responsabilità di azionamento del varco, la gestione delle informazioni di autorizzazione e le altre esigenze saranno esaminate nel proseguimento dell'esempio.

#### 4.6.3 Composizione della soluzione e limite della decomposizione in MR

Una volta individuato MR-002, il progettista deve stabilire come ricavare l'identificativo alfanumerico dalla rappresentazione visiva della targa. Una possibile soluzione consiste nell'utilizzare un modello OCR (*Optical Character Recognition*), in grado di riconoscere caratteri presenti in un'immagine.

Poiché il riconoscimento può produrre errori, il progettista potrebbe utilizzare due modelli OCR differenti e confrontarne i risultati per individuare eventuali disaccordi. L'accordo non garantisce di per sé la correttezza del riconoscimento; la gestione degli esiti resta da progettare.

Questa ipotesi introduce tre componenti funzionali: riconoscimento mediante il primo modello, riconoscimento mediante il secondo modello e confronto dei risultati. Le componenti derivano da una possibile scelta di composizione della soluzione e potrebbero non essere necessarie adottando una tecnica differente.

| Criterio | Acquisizione e riconoscimento | Due OCR e confronto |
|---|---|---|
| Autonomia della finalità | Rispondono a esigenze distinguibili. | Concorrono alla stessa esigenza di riconoscimento. |
| Autonomia del risultato | Immagine e identificativo sono risultati significativi per il progetto. | I risultati dei singoli OCR e il confronto sono intermedi rispetto alla responsabilità considerata. |
| Autonomia progettuale | Possono essere approfonditi come responsabilità separate. | Le scelte di dettaglio appartengono alla composizione della soluzione di riconoscimento. |
| Organizzazione | Due MR distinti. | Componenti funzionali di MR-002. |

In questa ipotesi è quindi opportuno mantenere un unico MR di riconoscimento e approfondire la soluzione attraverso una Decision. Non occorre creare un MR per ciascuna delle funzioni introdotte. La soluzione sarà sviluppata nelle sezioni successive, senza presupporre che sia già stata adottata o formalizzata.

#### 4.6.4 Emersione di una responsabilità evolutiva

Durante lo studio di MR-002, l'adozione di modelli di riconoscimento addestrabili potrebbe far emergere l'esigenza di mantenere o migliorare nel tempo la capacità di riconoscimento. Questa esigenza non è automaticamente implicata dal problema iniziale e deve essere acquisita dal progetto.

Se acquisita, può giustificare un nuovo MR: **MR-004 — Adattamento controllato del riconoscimento**.

| Criterio | Riconoscimento operativo (MR-002) | Adattamento (MR-004) |
|---|---|---|
| Finalità | Ricavare l'identificativo da un'immagine. | Adattare nel tempo la capacità di riconoscimento. |
| Risultato | Identificativo della targa. | Una nuova configurazione o un modello candidato valutato secondo criteri da definire. |
| Approfondimento | Tecnica di riconoscimento e gestione degli esiti. | Condizioni di aggiornamento, dati, valutazione ed eventuale adozione. |

Il ciclo di vita evolutivo è distinto dall'elaborazione della singola richiesta. Il riaddestramento è una possibile modalità di soddisfare la nuova responsabilità; non deve essere confuso con la finalità generale del MR. La produzione di un nuovo modello non comporta automaticamente la sua adozione.

MR-004 appartiene allo stesso livello degli altri MR, anche se l'esigenza emerge da una Decision di MR-002.

#### 4.6.5 Revisione di una suddivisione iniziale

Se il progettista avesse inizialmente accorpato acquisizione e riconoscimento in un unico MR di identificazione della targa, l'applicazione dei criteri illustrati potrebbe suggerire di dividerlo in due MR. La suddivisione modificherebbe l'organizzazione iniziale senza introdurre sotto-MR. La conoscenza già acquisita sarebbe ridistribuita e i riferimenti interessati riesaminati.

### 4.7 Formato e contratto documentale

Le sezioni Intent, Context e Scope espongono rispettivamente responsabilità, contesto e confini. Stakeholders, Assumptions e Constraints sono facoltative e utilizzate soltanto se apportano conoscenza.

```yaml ddta-document-schema
record: documentType
category: MR
extends: common
identity:
  pattern: ^MR-(?!000)[0-9]{3}$
  filename: '{id}.md'
  directory: MR
hierarchy:
  parent:
    allowed: false
sections:
  required:
  - Intent
  - Context
  - Scope
  optional:
  - Stakeholders
  - Assumptions
  - Constraints
  additionalSections: false
ontology:
  allowed: true
  required: false
```

Esempio illustrativo del formato (non file di progetto definitivo):

````markdown
```yaml ddta-document
id: MR-002
title: Riconoscimento della targa
status: approved
```

# Riconoscimento della targa

## Intent

Determinare l’identificativo alfanumerico della targa dalle immagini acquisite.

## Context

L’identificativo è necessario per verificare l’autorizzazione all’accesso.

## Scope

Elaborazione delle immagini per il riconoscimento; sono escluse acquisizione, verifica dell’autorizzazione e adattamento dei modelli.
````

## 5. Scheda — Decision

### 5.1 Definizione e finalità

Una Decision rappresenta una scelta progettuale significativa attraverso la quale il progettista approfondisce una responsabilità, restringendo lo spazio delle possibili soluzioni, definendone la composizione o determinandone le modalità di realizzazione.

La Decision rende esplicito il passaggio dalla responsabilità generale alla soluzione: conserva le motivazioni, le conseguenze e, quando pertinenti, le alternative considerate e scartate. Può contribuire direttamente alla costruzione del modello ontologico mediante dichiarazioni Turtle.

A differenza degli MR, relativamente stabili rispetto alle soluzioni adottate, le Decision sono direttamente legate alla progettazione della soluzione e sono suscettibili di revisione. La loro organizzazione deve favorire il contenimento dell'impatto delle modifiche e il riutilizzo delle parti già sviluppate.

### 5.2 Criteri di identificazione e granularità

- **Rilevanza progettuale:** la scelta incide significativamente sulla soluzione. L'introduzione o la modifica di sistemi, funzioni, processi, contratti, risorse, obblighi o proprietà di sicurezza costituisce un possibile indicatore, non una condizione necessaria.
- **Focus progettuale circoscritto:** la Decision affronta un problema decisionale unitario. Può definire una struttura composta da più elementi senza esaurire contestualmente tutte le scelte relative alle loro realizzazioni. Gli approfondimenti autonomi sono affidati ad altre Decision collegate.
- **Autonomia di revisione:** la scelta deve essere sufficientemente delimitata da poter essere riesaminata separatamente, individuando le eventuali ripercussioni sulle altre scelte. L'autonomia non implica assenza di dipendenze.

Una Decision può avere più conseguenze funzionali, architetturali o di sicurezza senza richiedere un documento per ciascuna conseguenza. Una nuova Decision è giustificata dall'emersione di un ulteriore problema decisionale significativo, non dalla sola presenza di un nuovo elemento nel modello.

I confini contrattuali possono favorire la sostituibilità delle componenti e la conservazione delle parti già realizzate. Il rispetto dei contratti non garantisce da solo l'assenza di effetti sulle altre parti del sistema: occorre riesaminare anche le dipendenze e le proprietà rilevanti.

### 5.3 Organizzazione gerarchica ed evoluzione

Le Decision appartengono direttamente al rispettivo MR. Non è ammessa una gerarchia ricorsiva tra Decision. La prevedibilità della struttura facilita la navigazione e l'aggregazione dei documenti per livello e contesto progettuale.

La struttura documentale non impone una sequenza rigida al processo di progettazione. Le Decision possono emergere progressivamente, essere riesaminate e far emergere ulteriori Decision o nuovi MR. I collegamenti tra Decision sono rappresentati mediante relazioni trasversali, distinte dall'appartenenza gerarchica. La semantica delle singole relazioni e l'ammissibilità di eventuali cicli saranno definite nella sezione 8.

### 5.4 Distinzione tra Decision funzionali e di sicurezza

Le Decision funzionali definiscono la composizione e le modalità di realizzazione delle funzionalità necessarie alla soddisfazione delle responsabilità del progetto. Le Decision di sicurezza affrontano esigenze di protezione e possono introdurre funzioni, vincoli e modifiche alla soluzione funzionale.

La distinzione riguarda la natura e la motivazione della scelta, non la natura ontologica degli elementi introdotti. Una funzione di cifratura, ad esempio, rimane una funzione del sistema, ma la scelta di introdurla può essere motivata dalla necessità di proteggere informazioni.

Le due tipologie appartengono allo stesso livello gerarchico. Una Decision di sicurezza può essere pertinente a più scelte funzionali, anche appartenenti a MR differenti; non costituisce un livello gerarchico subordinato alle Decision funzionali.

DDTA considera quindi la sicurezza fin dalla progettazione dell'organizzazione documentale. La distinzione rende riconoscibili le scelte di sicurezza, preservando i collegamenti con le funzionalità interessate e consentendo di sviluppare le due prospettive in maniera coordinata. Non implica che la progettazione funzionale preceda temporalmente quella di sicurezza (si veda la sezione 2.5), né che la sicurezza sia facoltativa.

La struttura documentale costituisce il primo livello di supporto alla selezione della conoscenza per livello, contesto e natura. Si distinguono l'aggregazione dei documenti e la proiezione grafica del modello ontologico. Una vista funzionale può omettere elementi di protezione per focalizzarsi sulle funzionalità operative; ciò non dichiara che tali elementi siano assenti dal sistema. Le eventuali astrazioni grafiche devono derivare da regole esplicite e non introdurre relazioni RDF inesistenti. La valutazione della sicurezza non deve confondere una vista parziale con il modello completo.

### 5.5 Decision determinate da vincoli

Una Decision può essere significativa anche quando i vincoli riducono le soluzioni ammissibili a una sola. Non è necessario introdurre una categoria distinta o inventare alternative.

I vincoli che condizionano o determinano la scelta devono essere riconoscibili in una sezione specifica, prevista quando pertinente (denominazione provvisoria: `Constraints`). Quando un vincolo è già documentato altrove, il riferimento alla sua origine evita di duplicarne la definizione e facilita il riesame delle scelte in caso di modifica.

Il vincolo, la scelta adottata e la sua motivazione sono concetti distinti. Un vincolo già assegnato appartiene all'inquadramento del problema o alla fonte pertinente; una conseguenza diretta di una Decision non richiede necessariamente una nuova Decision.

### 5.6 Esempio progressivo — Plate Gate

#### 5.6.1 Composizione del riconoscimento

Riprendendo MR-002 e l'ipotesi introdotta nella sezione 4.6.3, il progettista considera due modelli OCR differenti per individuare eventuali disaccordi nel riconoscimento. La scelta di composizione consiste nell'eseguire entrambi i riconoscimenti e confrontarne i risultati. L'accordo non dimostra da solo la correttezza della targa riconosciuta.

Questa ipotesi può essere sviluppata mediante Decision distinte appartenenti allo stesso MR:

| Oggetto della Decision | Problema affrontato |
|---|---|
| Composizione del riconoscimento | Definire la struttura con due riconoscimenti e confronto dei risultati. |
| Realizzazione del primo riconoscimento | Individuare il modello e le modalità pertinenti. |
| Realizzazione del secondo riconoscimento | Individuare il modello e le modalità pertinenti. |
| Gestione dei disaccordi | Definire il comportamento quando i risultati differiscono. |

La prima scelta delimita una struttura senza determinare tutti i dettagli. Le successive possono emergere progressivamente e sono collegate alla prima, senza costituirne figlie gerarchiche. La sostituzione di un modello può preservare l'altro e il confronto, se i contratti e le altre condizioni rilevanti restano soddisfatti. La selezione concreta dei modelli e la gestione degli esiti non sono ancora definite.

#### 5.6.2 Sicurezza e scelte architetturali

Nella sezione 4.6.2 è stata individuata la possibilità di affidare acquisizione e riconoscimento a sistemi autonomi. Il progettista può ora confrontare l'elaborazione presso il dispositivo di acquisizione con l'elaborazione presso un sistema separato. Quest'ultima ipotesi introduce la necessità di trasferire l'immagine tra i due sistemi.

L'analisi di sicurezza accompagna la valutazione delle alternative. La comunicazione introduce esigenze da approfondire, quali la protezione dell'immagine durante il trasferimento e l'autenticazione dei sistemi. La presenza di una comunicazione non è sufficiente per concludere che l'architettura distribuita sia meno sicura: occorre considerare il contesto, le minacce e le protezioni.

Se si individua un'esigenza di riservatezza, una Decision di sicurezza può valutare l'adozione di un meccanismo crittografico. Una possibile conseguenza è l'introduzione di funzioni di cifratura e decifratura. La scelta è collegata a quella architetturale, ma rimane riconoscibile per la propria motivazione. La protezione concreta, le condizioni di efficacia e i contratti saranno approfonditi nelle guide pertinenti.

Le due prospettive possono così essere rappresentate separatamente oppure integrate, senza duplicare il modello del progetto. La rappresentazione funzionale astrae eventualmente dai dettagli della protezione; quella integrata li rende visibili. Le ipotesi qui illustrate non costituiscono ancora scelte tecniche definitive.

#### 5.6.3 Esempio di vincolo

A scopo illustrativo, si supponga che venga assegnato il vincolo di non utilizzare servizi cloud esterni per il riconoscimento. La Decision relativa all'ambiente di esecuzione dei modelli può prevedere risorse locali e motivare tale scelta richiamando il vincolo. Non occorre inventare alternative ammissibili. Questo vincolo è ipotetico e non è acquisito come requisito di Plate Gate.

### 5.7 Formato e contratto documentale

Context espone il problema; Decision la scelta; Rationale la motivazione. Alternatives, Constraints e Consequences sono facoltative. Non si inventano alternative quando una scelta è imposta da vincoli, né si ripetono conseguenze già chiare. Il suffisso FUN o SEC distingue la natura; la progressione numerica DEC è unica.

```yaml ddta-document-schema
record: documentType
category: DEC
extends: common
identity:
  pattern: ^DEC-(?!000)[0-9]{3}-(FUN|SEC)$
  filename: '{id}.md'
  directory: DEC
  sequenceKeyPattern: ^(DEC-[0-9]{3})-(?:FUN|SEC)$
hierarchy:
  parent:
    allowed: true
    required: true
    categories:
    - MR
sections:
  required:
  - Context
  - Decision
  - Rationale
  optional:
  - Alternatives
  - Constraints
  - Consequences
  additionalSections: false
ontology:
  allowed: true
  required: false
```

Esempio illustrativo del formato (non file di progetto definitivo):

````markdown
```yaml ddta-document
id: DEC-004-FUN
title: Composizione del riconoscimento
status: approved
parent: MR-002
```

# Composizione del riconoscimento

## Context

Occorre individuare eventuali disaccordi nel riconoscimento.

## Decision

Utilizzare due modelli OCR e confrontare i risultati.

## Rationale

Il confronto rende osservabili risultati discordanti, senza garantire la correttezza dei risultati concordanti.
````

## 6. Scheda — Functional Requirement (FR)

### 6.1 Definizione e finalità

Un Functional Requirement definisce un obbligo funzionale circoscritto, realizzabile e verificabile, derivante dall'approfondimento progettuale di una responsabilità. Costituisce il raccordo tra progettazione e realizzazione: il realizzatore deve poter individuare nel FR, insieme al contesto pertinente, ciò che deve sviluppare e verificare.

Il MR individua una responsabilità; la Decision definisce e motiva una scelta; il FR precisa gli obblighi che ne derivano. La Decision può già introdurre funzioni e contratti nel modello RDF: il FR approfondisce tali elementi preservandone l'identità, senza duplicarli né imporre che ogni contratto sia dichiarato esclusivamente in un FR.

### 6.2 Criteri di identificazione e granularità

- **Unità funzionale:** il documento affronta un obbligo o un insieme coerente di obblighi funzionali.
- **Autonomia di realizzazione:** il FR delimita un'attività realizzativa circoscritta, con il contesto e le dipendenze pertinenti.
- **Verificabilità:** deve essere possibile valutare il soddisfacimento dell'obbligo, anche mediante verifiche non automatizzate.
- **Tracciabilità:** deve essere possibile individuare gli elementi realizzativi e le verifiche pertinenti.

Il FR deve fornire, con i documenti collegati, informazioni sufficienti alla realizzazione senza delegare allo sviluppatore scelte progettuali significative non ancora affrontate. Se durante lo sviluppo emerge una scelta di tale natura, si torna al livello Decision e si riesaminano gli obblighi interessati. Le normali scelte implementative di dettaglio non richiedono necessariamente una nuova Decision.

### 6.3 Organizzazione e tracciabilità

Il FR appartiene al livello di approfondimento delle Decision. Può derivare sia da una Decision funzionale sia da una Decision di sicurezza. La sua stabilità dipende dagli obblighi e dalle scelte da cui deriva; la revisione di una Decision richiede il riesame dei FR interessati, senza implicare necessariamente la riscrittura di tutte le realizzazioni.

Il FR non coincide con una funzione ontologica o una funzione software. Un obbligo può riguardare più funzioni ed essere realizzato mediante più elementi software, hardware o configurazioni; un elemento realizzativo può contribuire a più FR. I riferimenti ai requisiti nel codice e nei test rendono esplicita la tracciabilità, ma non dimostrano da soli la conformità della realizzazione. La convenzione per le condizioni di verifica è stabilita nella sezione 10.4.

### 6.4 Esempio progressivo — Plate Gate

Riprendendo la composizione ipotizzata nella sezione 5.6.1, due modelli OCR producono risultati da confrontare. Un FR relativo al confronto può richiedere che, dati due identificativi validi riferiti alla stessa immagine, sia determinato se essi coincidono. Due identificativi uguali devono produrre concordanza; due identificativi differenti devono produrre discordanza. L'accordo non dimostra la correttezza del riconoscimento. La gestione di risultati mancanti, non validi o incerti deve essere approfondita separatamente.

Uno sviluppatore può realizzare il confronto a partire da tale obbligo, mantenendo un riferimento al FR nel codice e nelle verifiche. La sostituzione di un modello OCR può lasciare invariato il comparatore, se rimangono soddisfatti i contratti e le altre condizioni rilevanti. L'esempio riguarda soltanto il caso dei risultati validi e non è una specificazione completa del riconoscimento.

### 6.5 Formato e contratto documentale

Requirement definisce l’obbligo; Verification contiene almeno una condizione numerata. Context e Constraints sono facoltative. La motivazione della scelta è ricercata nella Decision di appartenenza. La natura è ricavata dal padre, non dall’ID del FR.

```yaml ddta-document-schema
record: documentType
category: FR
extends: common
identity:
  pattern: ^FR-(?!000)[0-9]{3}$
  filename: '{id}.md'
  directory: FR
hierarchy:
  parent:
    allowed: true
    required: true
    categories:
    - DEC
sections:
  required:
  - Requirement
  - Verification
  optional:
  - Context
  - Constraints
  additionalSections: false
ontology:
  allowed: true
  required: false
verification:
  section: Verification
  identifierPattern: ^V(?!00)[0-9]{2}$
  minItems: 1
  uniqueIdentifiers: true
  referenceFormat: '{id}:{verificationId}'
```

Esempio illustrativo del formato (non file di progetto definitivo):

````markdown
```yaml ddta-document
id: FR-018
title: Confronto dei risultati OCR
status: approved
parent: DEC-004-FUN
```

# Confronto dei risultati OCR

## Requirement

Confrontare due identificativi validi relativi alla stessa immagine e restituire un booleano di concordanza.

## Verification

- **V01** — Identificativi uguali producono un risultato positivo.
- **V02** — Identificativi differenti producono un risultato negativo.
````

## 7. Scheda — Specialized Requirement

### 7.1 Definizione e finalità

Un requisito specialistico integra la specificazione di un FR con un obbligo aggiuntivo pertinente alla sua realizzazione o verifica, motivato da una particolare prospettiva progettuale. Non deve ripetere una motivazione generale già documentata nella Decision. La categoria è predisposta per ulteriori specializzazioni, ad esempio prestazioni; nel perimetro attuale viene approfondita la sicurezza.

### 7.2 Security Requirement e Security Decision

La distinzione tra scelta progettuale, funzionalità di protezione e obbligo specialistico permette di organizzare il lavoro senza duplicare le responsabilità realizzative.

| Documento | Contributo |
|---|---|
| Security Decision | Definisce e motiva una scelta di protezione, con riferimento agli elementi interessati. |
| FR derivante da una Security Decision | Specifica una funzionalità o attività realizzativa introdotta per attuare la protezione. |
| Security Requirement associato a un FR | Specifica un obbligo aggiuntivo di sicurezza pertinente alla realizzazione o verifica di quel FR. |

Non ogni Security Decision deve introdurre entrambe le forme di requisito. Un obiettivo di sicurezza può riguardare più funzionalità, un canale o una risorsa e deve essere formalizzato sul pertinente elemento del modello, senza duplicarlo artificialmente sotto tutti i FR interessati. La verifica di una funzionalità di protezione non dimostra, da sola, il soddisfacimento dell'obiettivo di sicurezza nel sistema integrato.

### 7.3 Organizzazione documentale

Il requisito specialistico approfondisce gerarchicamente il FR cui si riferisce. La Decision di sicurezza che ne condiziona la validità può essere referenziata mediante `dependsOn` quando ricorrono le condizioni della sezione 8.5; la sola motivazione storica può rimanere in prosa. La gerarchia rimane distinta dall'ambito di applicazione della protezione e dalla provenienza della scelta. Cardinalità e relazioni sono definite nella sezione 8.

### 7.4 Esempio progressivo — Plate Gate

#### 7.4.1 Protezione del trasferimento

Riprendendo l'ipotesi di separazione tra acquisizione ed elaborazione della sezione 5.6.2, occorre trasferire l'immagine tra i sistemi. L'analisi di sicurezza può individuare un'esigenza di riservatezza durante il trasferimento. Il progettista può considerare la cifratura del dato oppure la protezione del canale mediante un tunnel cifrato. Le due protezioni sono distinte e possono anche coesistere.

Supponendo, a fini illustrativi, di adottare il tunnel, la Security Decision motiva la scelta e può introdurre un FR relativo alla configurazione della comunicazione protetta. Gli sviluppatori della trasmissione e della ricezione possono concentrarsi sui rispettivi obblighi, mentre il realizzatore della protezione configura il tunnel; tutti devono rispettare le interfacce e le condizioni pertinenti. Non occorre ripetere il medesimo obiettivo di riservatezza in due requisiti specialistici identici. La sua soddisfazione va valutata sul modello integrato, tenendo conto delle condizioni di efficacia della protezione.

#### 7.4.2 Limite di dimensione in ricezione

Un'altra esigenza emerge considerando il possibile esaurimento delle risorse del ricevente in presenza di file eccessivamente grandi. Una misura ipotetica consiste nel limitare a 1 MB la dimensione delle immagini accettate. In questo caso il realizzatore della ricezione deve conoscere sia il FR relativo alla ricezione sia il Security Requirement che impone il limite.

La motivazione della misura può essere conservata nella pertinente Security Decision; il requisito specialistico precisa l'obbligo aggiuntivo per il realizzatore. Nella specificazione definitiva occorrerà precisare l'unità di misura, il comportamento in caso di superamento e il controllo tempestivo della dimensione, prima di un consumo eccessivo di risorse. La misura mitiga una particolare forma di denial of service (DoS), ma non garantisce da sola la disponibilità del sistema. Il valore di 1 MB è illustrativo, non ancora un vincolo approvato del progetto.

Questi esempi distinguono la protezione affidata a una realizzazione separata dal vincolo che deve essere rispettato direttamente nella realizzazione del FR operativo. Non impongono che le misure di sicurezza siano sempre assegnate a persone o componenti distinti.

### 7.5 Formato e contratto documentale

Il Security Requirement adotta la medesima struttura di un FR, ma esprime un obbligo specialistico aggiuntivo e appartiene a un FR. Le future specializzazioni potranno riutilizzare le capacità dichiarative supportate, senza essere introdotte nella tesi.

```yaml ddta-document-schema
record: documentType
category: SR
extends: common
identity:
  pattern: ^SR-(?!000)[0-9]{3}$
  filename: '{id}.md'
  directory: SR
hierarchy:
  parent:
    allowed: true
    required: true
    categories:
    - FR
sections:
  required:
  - Requirement
  - Verification
  optional:
  - Context
  - Constraints
  additionalSections: false
ontology:
  allowed: true
  required: false
verification:
  section: Verification
  identifierPattern: ^V(?!00)[0-9]{2}$
  minItems: 1
  uniqueIdentifiers: true
  referenceFormat: '{id}:{verificationId}'
```

## 8. Gerarchie e relazioni trasversali

### 8.1 Grafo di organizzazione documentale

DDTA distingue due grafi complementari. Il grafo della conoscenza progettuale rappresenta il sistema mediante le dichiarazioni RDF contenute nei documenti. Il grafo di organizzazione documentale rappresenta invece i documenti, la loro appartenenza gerarchica e le relazioni progettuali tra essi.

Il grafo documentale deve essere costruito automaticamente a partire da semplici metadati e riferimenti inseriti durante la normale scrittura. Il progettista non deve costruire o mantenere manualmente un secondo grafo. L'insieme dei tipi documentali e delle relazioni deve rimanere limitato a quanto possiede una semantica precisa e un'utilità metodologica o strumentale.

Le relazioni esplicite devono essere dichiarate una sola volta nella direzione prevista dal contratto documentale. Ad esempio, dichiarando il MR di appartenenza in una Decision, il tool può ricostruire l'elenco delle Decision del MR senza richiedere una seconda dichiarazione nel documento padre. Le relazioni inverse sono derivate quando la loro semantica lo consente.

### 8.2 Collegamento automatico con la conoscenza progettuale

Le dichiarazioni Turtle permettono di ricavare automaticamente collegamenti tra i documenti e gli individui del grafo progettuale. Il collegamento si basa sull'IRI completo, risolto a partire dal sorgente, e non sul nome locale o sull'uguaglianza testuale dei prefissi.

Il sistema deve distinguere i contributi di un documento: dichiarazione esplicita di un tipo mediante `rdf:type`, caratterizzazione mediante proprietà dell'individuo e riferimento all'individuo nelle relazioni. Questi contributi possono coesistere. Una dichiarazione di tipo non implica che il documento sia il luogo di origine esclusivo dell'individuo, né permette di dedurre la cronologia della progettazione.

L'indicizzazione deve conservare il documento e la posizione delle dichiarazioni sorgente, anche quando la stessa tripla compare in più documenti e viene rappresentata una sola volta nel grafo RDF composto. I collegamenti devono essere ricavati senza richiedere annotazioni aggiuntive all'autore. Il riutilizzo del servizio comune di localizzazione delle triple costituisce un punto di partenza, da verificare rispetto alle esigenze di indicizzazione.

### 8.3 Esempio progressivo — contratto condiviso in Plate Gate

Riprendendo l'ipotesi di separazione tra acquisizione ed elaborazione, il progettista può definire un contratto di trasferimento dell'immagine e richiamarlo nei documenti che specificano la trasmissione e la ricezione. Per illustrare il meccanismo, consideriamo tre documenti con identificativi provvisori.

In DEC-001-FUN il progettista introduce il contratto:

```turtle
ex:ImageTransferContract
    a ddta:Contract .
```

In FR-010 lo utilizza come contratto di output della funzione di trasmissione:

```turtle
ex:SendImage
    a ddta:CommunicationFunction ;
    ddta:hasOutputContract ex:ImageTransferContract .
```

In FR-012 lo utilizza come contratto di input della funzione di ricezione:

```turtle
ex:ReceiveImage
    a ddta:CommunicationFunction ;
    ddta:hasInputContract ex:ImageTransferContract .
```

I frammenti assumono gli stessi namespace per `ex:` e `ddta:` e illustrano il collegamento, non un modello completo validato né una convenzione definitiva per gli identificativi documentali.

| Documento | Contributo relativo a ImageTransferContract |
|---|---|
| DEC-001-FUN | Dichiarazione esplicita del tipo Contract |
| FR-010 | Riferimento come contratto di output |
| FR-012 | Riferimento come contratto di input |

Il tool può quindi individuare dove il contratto è dichiarato e utilizzato, anche quando i documenti appartengono a rami differenti. La condivisione di un individuo non implica di per sé una dipendenza progettuale, una relazione gerarchica o una provenienza cronologica tra i documenti. I collegamenti derivati devono rimanere distinguibili dalle relazioni esplicite. Non è necessario materializzare un arco tra ogni coppia di documenti che condividono un individuo: il collegamento può essere ricavato quando richiesto.

### 8.4 Relazione di appartenenza gerarchica — `parent`

La relazione identifica il documento nel cui contesto viene sviluppato un approfondimento progettuale. La gerarchia organizza il ragionamento e consente la selezione per livello e ramo; non rappresenta una sequenza temporale, una dipendenza funzionale o una decomposizione ontologica.

| Documento sorgente | Tipo del padre ammesso | Cardinalità |
|---|---|---|
| Macro Requirement | Nessuno | 0 |
| Decision funzionale o di sicurezza | Macro Requirement | 1..1 |
| Functional Requirement | Decision di qualsiasi natura | 1..1 |
| Security Requirement o altro requisito specialistico | Functional Requirement | 1..1 |

Ogni documento di approfondimento ha un unico padre. Il padre può avere zero o più figli dei tipi ammessi: la progettazione non richiede che tutti gli approfondimenti siano già disponibili. Il Project Framing è escluso dalla relazione. La dichiarazione avviene dal figlio verso il padre; l'elenco dei figli è derivato automaticamente. Non sono ammessi autoriferimenti, cicli gerarchici o gerarchie ricorsive tra documenti dello stesso livello.

### 8.5 Relazione di dipendenza progettuale — `dependsOn`

Un documento dipende da un altro quando la validità della scelta, della responsabilità o dell'obbligo che contiene è condizionata da quanto stabilito nel documento referenziato. La modifica di tale contenuto richiede il riesame della validità del documento dipendente, ma non implica necessariamente una sua modifica.

La relazione esplicita è pertinente quando il condizionamento non è già ricavabile dalla gerarchia o dalla conoscenza formalizzata e la sua dichiarazione possiede una concreta utilità progettuale. La motivazione può essere conservata nel testo discorsivo. La semplice condivisione di un individuo RDF o la somiglianza degli argomenti non giustificano una dipendenza.

| Proprietà | Regola |
|---|---|
| Dominio e destinazione | MR, Decision di qualsiasi natura, FR e requisiti specialistici |
| Cardinalità | 0..* |
| Direzione | Dal documento dipendente a quello che lo condiziona |
| Simmetria | Non implicita |
| Transitività | Non dichiarata |
| Relazione inversa | Derivata automaticamente |
| Autoriferimenti e duplicati | Vietati |
| Cicli | Ammessi |

Il Project Framing è escluso. I riferimenti devono risolversi nell'ambito del progetto. Una dipendenza reciproca è ammissibile quando due scelte si condizionano effettivamente; non equivale a un ciclo gerarchico. Un percorso di dipendenze può indicare un impatto indiretto, ma non autorizza a inventare nuove dipendenze dirette. L'esplorazione deve terminare anche in presenza di cicli, evitando visite ripetute.

Ad esempio, una Decision che limita il riconoscimento a risorse locali può condizionare una successiva scelta del modello OCR. Se il vincolo non è già formalizzato in modo sufficiente, il documento relativo alla selezione del modello può dichiarare `dependsOn` verso la Decision che stabilisce il vincolo. Se il vincolo cambia, la scelta del modello deve essere riesaminata. L'esempio non impone tale vincolo al progetto Plate Gate.

### 8.6 Modello documentale minimo

`parent` e `dependsOn` sono le sole relazioni documentali da dichiarare manualmente nel perimetro attuale. I nomi individuano le relazioni e i campi previsti; la grammatica dei metadati è definita nelle schede documentali e nella sezione 10. Non vengono introdotti ulteriori campi generici di pertinenza o provenienza storica. Le motivazioni relative all'emersione di nuove responsabilità o scelte possono essere conservate in prosa. La provenienza delle triple RDF, invece, è ricavata dai sorgenti e mantenuta nell'indice.

La rappresentazione interna del grafo documentale rimane una scelta realizzativa. Il modello richiede poche categorie e relazioni, non una seconda ontologia complessa da compilare manualmente.

### 8.7 Collegamenti derivati, coerenza e analisi di impatto

I documenti che dichiarano, caratterizzano o utilizzano lo stesso individuo RDF risultano semanticamente collegati. Ad esempio, una Decision può introdurre una funzione e un'altra caratterizzarla come funzione crittografica. Il collegamento è ricavabile dall'IRI condiviso, senza aggiungere una dipendenza documentale. Anche i percorsi attraverso individui collegati e la risalita ai rispettivi MR possono contribuire alla selezione contestuale. Le triple e le fonti che motivano i collegamenti devono restare consultabili.

Nel caso Plate Gate, la funzione di riconoscimento e quella di riaddestramento possono utilizzare lo stesso modello OCR. Se il modello è formalizzato correttamente, i due rami documentali risultano collegabili. La sostituzione del modello può rendere necessario riesaminare la procedura di riaddestramento: gli strumenti possono individuare documenti potenzialmente interessati senza concludere automaticamente che siano da modificare.

L'assenza di un collegamento atteso può rendere evidente un'identità errata, una duplicazione involontaria, una relazione omessa oppure una progettazione ancora incompleta. Può anche dipendere da una scelta intenzionale. Non costituisce quindi automaticamente un errore: una diagnostica richiede una regola o un'evidenza sufficiente a giustificare l'attesa del collegamento.

La navigazione, l'aggregazione, il supporto diagnostico e l'analisi di impatto sfruttano entrambi i grafi. I risultati derivati devono essere distinti dalle dipendenze esplicite; l'esplorazione deve essere controllabile per evitare di includere indiscriminatamente l'intero progetto. Queste capacità esprimono finalità metodologiche e strumentali, non l'introduzione di nuovi motori nel piano della tesi.

## 9. Identità ed evoluzione dei documenti

### 9.1 Identificativi

L'identità è univoca nell'intero progetto e indipendente da titolo, posizione gerarchica e cartella. Il nome del file coincide con l'identificativo seguito da `.md`; il titolo è interno al documento. Le progressioni sono positive, a tre cifre, distinte per categoria; DEC ha una sola progressione comune a FUN e SEC. Non sono ammessi `DEC-003-FUN` e `DEC-003-SEC` nello stesso progetto. Non si codifica il padre nell'identificativo.

| Categoria | Identificativo | File |
|---|---|---|
| MR | MR-002 | MR-002.md |
| Decision funzionale | DEC-004-FUN | DEC-004-FUN.md |
| Decision di sicurezza | DEC-005-SEC | DEC-005-SEC.md |
| FR | FR-018 | FR-018.md |
| SR | SR-004 | SR-004.md |

### 9.2 Natura e selezione

La natura della Decision è riconoscibile dal nome del file; quella degli FR è derivata dal padre. Non si aggiungono suffissi agli FR. Una vista funzionale può escludere le Decision SEC, i relativi discendenti e gli SR anche se associati a FR di natura funzionale. L'indice gerarchico, costruito e mantenuto aggiornato a partire dai metadati, permette di evitare la lettura del contenuto discorsivo e RDF dei documenti esclusi durante la selezione. Il modello risultante può essere parziale; la validazione globale considera tutti i documenti.

### 9.3 Stato e revisione

Il campo `status` distingue `approved` e `underReview`; nel materiale della tesi si utilizza `approved`. Non si introducono workflow di approvazione, versioni per documento o registri storici. Correzioni, arricchimenti e modifiche di parent non richiedono un nuovo ID quando la finalità del documento resta la stessa. Una nuova responsabilità o scelta autonoma richiede un nuovo documento; i riferimenti interessati vanno riesaminati. Il ciclo di vita completo è fuori perimetro.

## 10. Formato Markdown, metadati e Turtle

### 10.1 Contratto comune

La guida contiene i contratti nei fence `yaml ddta-document-schema`; i documenti di progetto dichiarano i metadati nel fence `yaml ddta-document`. Il Turtle è espresso in fence `turtle`. Il contratto comune è specializzato dalle schede MR, DEC, FR e SR; Project Framing possiede un contratto distinto. La versione identifica il contratto software, non il documento di progetto.

```yaml ddta-document-schema
record: common
version: 1
metadata:
  id:
    type: string
    required: true
  title:
    type: string
    required: true
  status:
    type: string
    required: true
    allowedValues:
    - approved
    - underReview
  parent:
    type: documentReference
  dependsOn:
    type: documentReferenceList
    required: false
    uniqueItems: true
additionalMetadata: false
```

| Campo | MR | DEC | FR | SR |
|---|---|---|---|---|
| id, title, status | obbligatori | obbligatori | obbligatori | obbligatori |
| parent | vietato | MR | DEC | FR |
| dependsOn | facoltativo | facoltativo | facoltativo | facoltativo |

`parent` è un riferimento singolo; `dependsOn` è una lista di riferimenti a documenti della gerarchia, senza autoriferimenti o duplicati; i riferimenti devono risolversi nel progetto. Si applicano le regole della sezione 8. Campi sconosciuti sono errori. Non si introducono altri metadati.

### 10.2 Struttura Markdown

Un unico blocco metadati all'inizio, seguito da un titolo H1 corrispondente a `title`. Le sezioni metodologiche sono intestazioni H2, senza ripetizioni: quelle obbligatorie devono essere presenti, quelle facoltative sono ammesse. Sezioni metodologiche non previste sono errori; eventuali nuove sezioni devono essere progettate e dichiarate nella scheda. La prosa resta libera nelle sezioni previste. I blocchi Turtle sono facoltativi e distribuiti secondo il contesto progettuale; la sintassi locale e la semantica composta sono controlli distinti. Project Framing è esclusivamente discorsivo e non segue tale struttura.

### 10.3 Generazione e estensibilità

La generazione dello scheletro include le sezioni obbligatorie; le facoltative sono disponibili attraverso l'assistenza all'editing. Una nuova categoria che utilizzi capacità dichiarative già supportate deve poter essere acquisita dalla guida senza modifiche Python. Non si mantengono template o schemi normativi indipendenti. La specifica dichiarativa viene interpretata dal tool; le scelte di parser, modello interno e API sono oggetto della progettazione software successiva.

### 10.4 Condizioni di verifica e tracciabilità

Ogni FR e requisito specialistico contiene almeno una condizione in Verification, identificata localmente da `V01`, `V02` ecc., con progressione positiva a due cifre e unicità locale. La forma documentale illustrata nelle schede è una voce di lista `- **V01** — testo della condizione`. Il riferimento completo combina ID e identificativo locale, ad esempio `FR-018:V01`. L'inserimento di nuove condizioni non comporta la rinumerazione delle esistenti.

Esempio illustrativo di riferimento nella docstring di un test Python:

```python
def test_equal_plate_identifiers(self) -> None:
    """Verify that identical plate identifiers match.

    Verification: FR-018:V01
    """
    self.assertTrue(compare_plates("AB123CD", "AB123CD"))
```

Una condizione può richiedere più test e un test può riferirsi a più condizioni. Il riferimento non dimostra l'effettivo soddisfacimento. Le condizioni possono essere verificate anche con modalità non software. In futuro la tracciabilità potrà supportare sia il controllo della copertura delle Verification sia il controllo della giustificazione dei casi di test, inclusi riferimenti mancanti o non risolti. I test tecnici possono richiedere giustificazioni differenti. Nel perimetro della tesi sono previsti soltanto la convenzione, il controllo strutturale e l'unicità delle condizioni; non un motore di copertura, un registro dei test o una certificazione.

## 11. Composizione e selezione della conoscenza

### 11.1 Motivazione: frammentazione e carico cognitivo

La suddivisione documentale favorisce l'approfondimento progressivo, la responsabilizzazione dei realizzatori e il riutilizzo delle parti del progetto. Tuttavia, se il lettore deve ricercare e ricomporre manualmente informazioni distribuite in più file, la stessa suddivisione può aumentare il carico cognitivo estrinseco, cioè quello dovuto alle modalità di presentazione e reperimento delle informazioni anziché alla complessità intrinseca del problema.

DDTA deve quindi accompagnare la modularità documentale con strumenti che restituiscano una visione d'insieme pertinente all'attività in corso. La riduzione del carico cognitivo estrinseco è una finalità progettuale, non un risultato sperimentale già dimostrato. Non richiede una nuova sperimentazione nel perimetro attuale della tesi.

### 11.2 Aggregazione documentale per la progettazione e la realizzazione

La selezione deve poter combinare livello documentale, contesto progettuale e natura dei documenti. Il grafo documentale fornisce i collegamenti espliciti; l’indice delle dichiarazioni RDF permette di arricchire la selezione con i documenti che descrivono o utilizzano gli individui pertinenti. L’ampiezza della selezione deve essere controllabile: la condivisione di un individuo non deve comportare automaticamente l’inclusione illimitata di tutti i documenti raggiungibili. Le relazioni gerarchiche e trasversali permettono di individuare la conoscenza pertinente senza obbligare l'autore o il realizzatore a ricercarla manualmente in tutti i file.

Ad esempio, per approfondire o realizzare il FR relativo alla ricezione dell'immagine, uno strumento deve poter aggregare la specificazione funzionale, i requisiti specialistici associati, i contratti pertinenti e le Decision e gli altri documenti necessari a comprenderne il contesto. Nell'esempio della sezione 7.4, il limite di dimensione deve risultare visibile anche se dichiarato in un file distinto dal FR. L'aggregazione deve mantenere riconoscibili le fonti e non presentare una selezione incompleta come una specificazione esaustiva.

Il servizio è utile sia durante la scrittura e la revisione della documentazione, sia nella predisposizione del contesto di lavoro per un realizzatore umano o un LLM. La vista aggregata non è una seconda fonte normativa da mantenere manualmente.

### 11.3 Composizione RDF e proiezioni grafiche

L'aggregazione dei documenti, la composizione delle dichiarazioni RDF e la proiezione grafica sono operazioni distinte ma coordinate. Le dichiarazioni Turtle distribuite nei file pertinenti devono poter contribuire a un modello RDF unitario, preservando identità, riferimenti e localizzazione delle fonti. Le dichiarazioni compatibili riferite allo stesso IRI arricchiscono lo stesso individuo; la composizione non deve inventare collegamenti o alterare il significato delle dichiarazioni. Eventuali incompatibilità devono essere sottoposte ai controlli pertinenti.

Le viste grafiche devono poter utilizzare il modello composto per rappresentare la conoscenza secondo il livello di dettaglio e la prospettiva richiesti, ad esempio funzionale, di sicurezza o integrata. L'omissione grafica di un elemento non ne implica l'assenza dal modello; la selezione delle fonti non deve essere confusa con la selezione degli elementi visibili. Le analisi devono rendere esplicito il proprio ambito e non assumere che un sottoinsieme equivalga al modello completo.

### 11.4 Distribuzione e consultazione della conoscenza ontologica

La descrizione di un individuo può essere distribuita tra più documenti. Un MR può dichiarare una funzione, una Decision aggiungerne la composizione e un FR precisarne i contratti. Tutte le dichiarazioni riferite allo stesso IRI contribuiscono alla descrizione comune; non occorre ripetere il tipo o le proprietà già dichiarate.

Ad esempio, assumendo namespace coerenti, tre frammenti distinti possono contribuire alla funzione `ex:RecognizePlate`:

```turtle
# MR: dichiarazione della funzione
ex:RecognizePlate a ddta:Function .

# Decision: composizione funzionale
ex:RecognizePlate ddta:hasSubFunction ex:FirstOCR , ex:SecondOCR , ex:CompareResults .

# FR: contratti
ex:RecognizePlate ddta:hasInputContract ex:RecognitionInput ;
                  ddta:hasOutputContract ex:RecognitionOutput .
```

Una vista Turtle generata può ricomporre le dichiarazioni in un unico blocco:

```turtle
ex:RecognizePlate
    a ddta:Function ;
    ddta:hasSubFunction ex:FirstOCR , ex:SecondOCR , ex:CompareResults ;
    ddta:hasInputContract ex:RecognitionInput ;
    ddta:hasOutputContract ex:RecognitionOutput .
```

I frammenti illustrano la ricomposizione e non costituiscono un modello completo validato. La vista deve conservare l'accesso alle fonti di ciascuna tripla. Le proprietà uscenti possono essere affiancate dalle relazioni entranti, dalla navigazione verso gli individui referenziati e dalle relative sorgenti. La scheda dinamica dell'individuo può presentare Turtle aggregato, proprietà, riferimenti o una proiezione grafica.

Le viste aggregate sono generate in sola lettura; l'editing avviene nei documenti sorgente. La verifica sintattica considera ciascun frammento con il proprio contesto di parsing; la validazione semantica considera la conoscenza composta e il relativo ambito, non richiede che ogni frammento contenga autonomamente una descrizione completa. Dichiarazioni incompatibili distribuite in più file devono essere sottoposte ai controlli pertinenti.

Nel perimetro della tesi DDTA non impone regole di collocazione delle specifiche triple tra MR, Decision, FR e requisiti specialistici. Il progettista introduce la conoscenza nel contesto pertinente all'attività in corso. Eventuali convenzioni più restrittive potranno derivare dall'osservazione dell'uso su progetti diversi; tale studio è rinviato oltre la tesi.

### 11.5 Requisiti per gli strumenti

L'organizzazione documentale deve supportare navigazione e aggregazione per livello, contesto e natura; ricomposizione delle dichiarazioni RDF; consultazione degli individui e delle fonti; individuazione dei collegamenti e degli impatti potenziali; costruzione di viste coerenti. I servizi devono riutilizzare l'infrastruttura DDTA esistente. Le modalità di selezione, i controlli e le interfacce saranno precisati nei WP03 e WP04, senza introdurre nuovi motori o attività sperimentali.

## 12. Consolidamento dell'esempio progressivo

### 12.1 Organizzazione fisica

Il progetto contiene il Project Framing nella radice e i documenti nelle cartelle per categoria dichiarate nelle schede. La gerarchia è ricavata da `parent` e non duplicata nel filesystem.

```text
plate-gate/
├── PROJECT_FRAMING.md
├── MR/
│   └── MR-002.md
├── DEC/
│   ├── DEC-004-FUN.md
│   └── DEC-005-SEC.md
├── FR/
│   └── FR-018.md
└── SR/
    └── SR-004.md
```

L'albero è illustrativo, non un progetto completo. `identity.directory` determina la cartella di ciascuna categoria; il tool non deve cablare i nomi delle cartelle. La posizione del Project Framing è dichiarata nella relativa scheda. Gli strumenti possono offrire una navigazione logica indipendente dal filesystem.

### 12.2 Esempio progressivo

L'esempio Plate Gate viene sviluppato nelle schede, a partire dalla sezione 4.6. Il suo consolidamento dovrà collegare le parti introdotte nelle altre guide, preservando identità, motivazioni e stati intermedi. Si riutilizzerà `examples/plate-gate/` senza sostituire gli esempi esistenti in questa fase. Gli esempi di formato non costituiscono ancora file di progetto definitivi.

## 13. Conformità documentale e strumenti

### 13.1 Controlli di organizzazione documentale

Il futuro Documentation Tool deve derivare i controlli dalle schede dichiarative, distinguendo la conformità formale dalla qualità metodologica della progettazione. I controlli comprendono la presenza del Project Framing nella posizione convenzionale, le identità duplicate, i riferimenti non risolti, i tipi di padre ammessi, le cardinalità e le violazioni delle regole delle relazioni esplicite. Un ciclo in `dependsOn` non costituisce da solo una violazione; un ciclo gerarchico non è ammesso. Si controllano inoltre formato e unicità degli ID (inclusa la progressione DEC comune), nome e cartella, metadati, H1, sezioni H2 obbligatorie, sconosciute o duplicate e presenza, formato e unicità delle Verification. La qualità del testo discorsivo non è oggetto di valutazione automatica.

### 13.2 Assistenza all'editing e navigazione

Il tool deve poter ricavare dalle schede la struttura dei nuovi documenti, i campi ammessi e i riferimenti compatibili con le regole documentali. L'integrazione con VS Code deve riutilizzare il Language Server e i servizi comuni DDTA. Generazione dello scheletro, completamenti, diagnostiche e navigazione verso dichiarazioni e riferimenti costituiscono funzionalità di interesse.

L'assistenza alla scrittura del Turtle deve poter valorizzare gli individui già presenti nel progetto, oltre alle classi e proprietà delle ontologie, per favorirne il riutilizzo ed evitare duplicazioni involontarie. La consultazione della descrizione aggregata e la navigazione alle dichiarazioni sorgente devono contribuire a ridurre l'onere della ricomposizione manuale. L'indice delle occorrenze e il servizio di localizzazione comune costituiscono una base da verificare ed eventualmente estendere.

### 13.3 Perimetro realizzativo

Il Document Schema Loader acquisisce i contratti dichiarativi consolidati nella R7. Le capacità di indicizzazione dei documenti progettuali, validazione, generazione, editing, navigazione e composizione restano obiettivi strumentali distinti; il loader non le realizza. La [guida di utilizzo](DDTA_DOCUMENTATION_USAGE.md) e la [guida interna](DDTA_DOCUMENTATION_INTERNALS.md) descrivono le interfacce operative.

### 13.4 Acquisizione dei contratti normativi — Document Schema Loader

Il servizio interpreta il linguaggio dichiarativo versione 1; non contiene un elenco delle categorie progettuali. Il contratto normativo di ciascuna categoria rimane quello della relativa scheda. Le regole seguenti definiscono l'interpretazione del linguaggio, non un secondo insieme di schemi per le categorie.

| ID | Requisito software |
|---|---|
| DS-01 | Acquisire la guida tramite il Markdown Service, da file UTF-8 o da uno snapshot già disponibile, senza una seconda acquisizione di quest'ultimo. |
| DS-02 | Interpretare i fence normativi chiusi e di primo livello tramite il servizio YAML comune, con chiavi stringa univoche a ogni livello. |
| DS-03 | Verificare tipi, chiavi, cardinalità, espressioni regolari e coerenza locale delle dichiarazioni prima di produrre il risultato. |
| DS-04 | Risolvere il contratto comune e i contratti effettivi delle categorie indipendentemente dall'ordine delle schede. L'ammissibilità e l'obbligatorietà di `parent` sono già risolte nei metadati effettivi. |
| DS-05 | Verificare i riferimenti tra categorie e la possibilità di una catena finita verso una categoria radice per le categorie con padre obbligatorio. |
| DS-06 | Conservare lo snapshot sorgente, l'identità della sorgente e gli intervalli originali delle dichiarazioni. Gli errori identificano la proprietà logica e il blocco interessato, senza simulare coordinate puntuali. |
| DS-07 | Restituire uno snapshot immutabile contenente il contratto comune, i contratti effettivi e il contratto del documento speciale. |
| DS-08 | Acquisire nuove categorie che usano i costrutti supportati senza modifiche Python dedicate. |
| DS-09 | Rifiutare versioni, costrutti e valori non supportati, dichiarazioni duplicate e incoerenze rilevate; non scegliere arbitrariamente una categoria o una chiave di progressione. |
| DS-10 | Operare indipendentemente dall'editor, dal grafo RDF e dai motori di validazione dei documenti progettuali. |

Il profilo operativo v1 prevede un record `common`, un `projectDocument` a nome fisso nella radice e almeno un `documentType` con `extends: common`. Le definizioni di categoria sono acquisite senza elenco precostituito. Le chiavi ammesse sono quelle dei costrutti normativi supportati. I campi comuni `id`, `title`, `status`, `parent` e `dependsOn` mantengono i rispettivi ruoli; la definizione dei valori di stato è dichiarativa. `parent` non ha un flag `required` nel contratto comune, perché tale decisione appartiene a `hierarchy.parent`. I tipi di campo supportati sono `string`, `documentReference` e `documentReferenceList`. `allowedValues` si applica al primo; `uniqueItems` alle liste. I campi non dichiarati sono vietati nel profilo v1 (`additionalMetadata: false`).

La posizione di categoria è una singola componente di percorso, distinta dalle altre categorie anche su filesystem Windows; il modello di nome è `{id}.md`. Il documento speciale è discorsivo, senza metadati o Turtle, con sezioni libere e cardinalità coerente con un unico file in `projectRoot`. Le liste di sezioni obbligatorie e facoltative sono prive di duplicati e disgiunte. Se `verification.minItems` è positivo, la sezione corrispondente è obbligatoria. Il formato di riferimento supportato è `{id}:{verificationId}`. Le regole incompatibili o i costrutti non supportati richiedono un aggiornamento esplicito del linguaggio e dei suoi consumatori, non un'interpretazione silenziosa.

Le espressioni regolari sono compilate secondo la sintassi Python e applicate all'intero identificativo. Un `sequenceKeyPattern` dichiarato deve avere un solo gruppo di cattura. L'uguaglianza testuale di due pattern di categoria è rifiutata in acquisizione. Il servizio non esegue una dimostrazione formale di disgiunzione o inclusione tra espressioni regolari arbitrarie: una sovrapposizione osservata su un identificativo o una chiave di progressione non estraibile da un ID valido generano un errore del contratto, con provenienza delle dichiarazioni, al momento dell'interrogazione. Non viene prodotto un risultato ambiguo per tale operazione. Queste situazioni non sono violazioni da attribuire al documento progettuale. La verifica automatica di tutte le possibili stringhe di espressioni regolari arbitrarie non costituisce una capacità del loader.

La generazione degli identificativi e la derivazione della natura documentale richiedono dichiarazioni adeguate ai rispettivi servizi; il loader non inverte espressioni regolari per produrre identificativi e non contiene regole di selezione funzionale o di sicurezza. La validazione dei documenti, inclusi i controlli comuni di struttura e di relazione descritti nelle sezioni precedenti, è responsabilità dei rispettivi validatori.
