# DDTA — Introduzione al framework

<a id="introduzione-finalita-e-perimetro"></a>

## Finalità e perimetro

Documentation-Driven Threat Analysis (DDTA) è un framework metodologico e
software per la costruzione progressiva della conoscenza progettuale e
il suo utilizzo nell'analisi di sicurezza dei sistemi. La documentazione
costituisce il punto di partenza del processo: conserva la descrizione del
problema, le responsabilità, le decisioni, i requisiti e le motivazioni,
e rende esplicita, mediante dichiarazioni semantiche, la conoscenza
destinata all'elaborazione automatica.

Il framework persegue due obiettivi complementari: anticipare il ragionamento
sulla sicurezza rispetto alla realizzazione del software e rendere
utilizzabile una conoscenza progettuale condivisa nell'applicazione di
metodologie di analisi differenti. Si rivolge alle figure coinvolte nella
progettazione e nella valutazione di sistemi, senza sostituire le loro
responsabilità decisionali né presumere la completezza della conoscenza
disponibile.

L'introduzione presenta le motivazioni, i principi generali, l'articolazione
del framework e il percorso di consultazione della documentazione.
Le definizioni formali, i contratti software e le procedure operative
rimangono nelle rispettive specifiche.

## Indice navigabile

- [Finalità e perimetro](#introduzione-finalita-e-perimetro)
- [Motivazione e obiettivi](#introduzione-motivazione-e-obiettivi)
- [La persona e la conoscenza progettuale](#introduzione-persona-e-conoscenza)
- [Fondamenti cognitivi e pedagogici](#introduzione-fondamenti-cognitivi-pedagogici)
  - [Rappresentazioni verbali e visuospaziali](#introduzione-rappresentazioni-verbali-visuospaziali)
  - [Livelli di dettaglio e prospettive differenti](#introduzione-livelli-prospettive)
- [Documentazione e rappresentazione semantica](#introduzione-documentazione-e-semantica)
- [Integrazione della sicurezza nel processo progettuale](#introduzione-integrazione-sicurezza)
  - [Prospettiva del ciclo di vita](#introduzione-ciclo-vita)
- [Integrazione di metodologie di analisi differenti](#introduzione-integrazione-metodologie)
- [La catena DDTA](#introduzione-catena-ddta)
- [Articolazione del framework](#introduzione-articolazione-framework)
- [Continuità degli esempi e percorso di lettura](#introduzione-continuita-esempi)
- [Valutazione e limiti](#introduzione-valutazione-e-limiti)
- [Riferimenti](#introduzione-riferimenti)
  - [Bibliografia](#introduzione-bibliografia)

<a id="introduzione-motivazione-e-obiettivi"></a>

## Motivazione e obiettivi

La progettazione di un sistema richiede di acquisire, organizzare e
rivedere conoscenze di natura diversa. Le finalità assegnate, le
responsabilità funzionali, le scelte architetturali, i comportamenti e
le condizioni di sicurezza emergono con livelli di approfondimento
differenti. Le informazioni necessarie per una valutazione possono
essere distribuite tra più documenti e mutare durante la progettazione.

Se la documentazione è utilizzata esclusivamente come artefatto
descrittivo, le informazioni pertinenti all'analisi devono essere
individuate, interpretate e riorganizzate quando si intende effettuare
una verifica. La perdita del contesto o delle motivazioni, la presenza
di assunzioni non esplicitate e la difficoltà di ricomporre informazioni
distribuite possono rendere più difficile comprendere le implicazioni
delle decisioni.

DDTA affronta il problema considerando la documentazione anche come
sorgente strutturata di conoscenza. La formalizzazione non sostituisce
la descrizione discorsiva: ne rende utilizzabili per l'elaborazione
semantica gli elementi che è possibile e opportuno dichiarare.

Il primo obiettivo consiste nel verificare la fattibilità di
un'anticipazione dell'analisi di sicurezza (*shift left*) attraverso
la conoscenza acquisita già durante la progettazione. Il secondo
consiste nel verificare la possibilità di integrare metodologie di
analisi differenti mediante una rappresentazione comune e servizi
riusabili, preservando la specificità delle rispettive classificazioni,
assunzioni e finalità.

<a id="introduzione-persona-e-conoscenza"></a>

## La persona e la conoscenza progettuale

La persona costituisce il soggetto centrale del processo progettuale.
I portatori di interesse esprimono esigenze, i responsabili organizzativi
e decisionali stabiliscono priorità e valutano alternative, i progettisti
definiscono le responsabilità e le soluzioni, gli analisti esaminano i rischi
e le proprietà di sicurezza, i realizzatori e i verificatori interpretano
gli obblighi e le evidenze pertinenti alle rispettive attività.

Le competenze e le esigenze informative di queste figure non coincidono
necessariamente. L'organizzazione progressiva della conoscenza, dal
generale al particolare, risponde sia alle esigenze di scomposizione del
problema progettuale sia alla necessità di rendere le informazioni
accessibili a destinatari con livelli di conoscenza e competenze differenti.

| Figura | Esempio di esigenza informativa |
| --- | --- |
| Committente | Comprendere quali esigenze soddisferà il sistema. |
| Management | Valutare decisioni, alternative e conseguenze. |
| Progettista | Comprendere responsabilità, architettura e requisiti. |
| Analista di sicurezza | Identificare minacce, protezioni, assunzioni e lacune. |
| Sviluppatore | Consultare obblighi funzionali, contratti e comportamenti. |
| Verificatore | Individuare condizioni di verifica, requisiti ed evidenze. |

Queste esigenze sono illustrative, non esclusive. La stessa persona può
ricoprire più ruoli e ogni figura può avere necessità di approfondire
qualsiasi parte della conoscenza progettuale. Le viste non sono assegnate
rigidamente ai ruoli. La distinzione tra esigenze dei portatori di interesse
e prospettive di descrizione trova un riferimento concettuale nella
descrizione delle architetture ([ISO/IEC/IEEE 42010:2022](#bib-iso-42010-2022)),
senza che ciò implichi una dichiarazione di conformità a tale standard.

DDTA propone un ambiente nel quale le figure coinvolte possano contribuire,
secondo le rispettive responsabilità, alla costruzione e alla revisione
di una conoscenza progettuale condivisa, preservando la tracciabilità delle
esigenze, delle decisioni e delle relative motivazioni.

La persona non è un agente ideale dotato di conoscenza completa, attenzione
illimitata e capacità di elaborazione indefinita. Anche una figura esperta
opera con risorse limitate di tempo, memoria di lavoro e attenzione, in
condizioni che possono includere affaticamento, distrazioni e difficoltà
percettive. Può non disporre di informazioni rilevanti e può commettere
errori nella ricerca, nella selezione e nell'interpretazione della conoscenza.

DDTA supporta il ragionamento della persona senza sostituirlo. Un suggerimento
può richiamare un elemento del vocabolario; una rappresentazione grafica può
aiutare a seguire le relazioni; una diagnostica può evidenziare una divergenza
rispetto a una regola dichiarata. L'interpretazione delle informazioni,
il riconoscimento delle lacune e dell'incertezza e la responsabilità delle
decisioni rimangono in capo alle figure coinvolte.

<a id="introduzione-fondamenti-cognitivi-pedagogici"></a>

## Fondamenti cognitivi e pedagogici

La progettazione di DDTA considera sia le esigenze di elaborazione
automatica della conoscenza sia le caratteristiche e i limiti cognitivi
delle figure coinvolte nel processo progettuale. L'organizzazione della
documentazione, la disponibilità di rappresentazioni complementari,
la selezione delle informazioni e i meccanismi di riscontro sono scelte
metodologiche e tecnologiche informate da contributi della psicologia
cognitiva, delle neuroscienze cognitive e della pedagogia.

Tali contributi orientano la progettazione del framework, senza costituire
oggetto di una specifica validazione sperimentale nell'ambito del presente
studio.

### Risorse cognitive

La letteratura sulla memoria di lavoro considera le limitate risorse che
permettono di mantenere e utilizzare informazioni per guidare il
comportamento ([Cowan, 2001](#bib-cowan-2001);
[D'Esposito e Postle, 2015](#bib-desposito-postle-2015)).
La teoria del carico cognitivo costituisce un ulteriore riferimento
([Sweller, 1988](#bib-sweller-1988)).

Queste considerazioni motivano la selezione contestuale, la ricomposizione
documentale e la consultazione delle relazioni pertinenti, con l'obiettivo
di non richiedere alla persona di mantenere mentalmente tutte le informazioni
distribuite nei documenti.

### Organizzazione della conoscenza

Il ricorso a supporti esterni può modificare le esigenze di elaborazione
di un compito (*cognitive offloading*;
[Risko e Gilbert, 2016](#bib-risko-gilbert-2016)).
DDTA rende esplicita e consultabile una parte della conoscenza progettuale,
conservando identità, dipendenze, motivazioni e provenienza e affidando
agli strumenti le operazioni formalizzabili e ripetibili.

L'inquadramento del problema, prima degli approfondimenti, si ispira
anche al principio degli organizzatori anticipati (*advance organizers*;
[Ausubel, 1960](#bib-ausubel-1960)). La progressione degli esempi,
senza anticipare tutte le soluzioni, è un criterio espositivo coerente
con i riferimenti allo studio degli esempi
([Renkl e Atkinson, 2003](#bib-renkl-atkinson-2003)), non un percorso
di esercitazioni né una verifica dell'apprendimento individuale.

<a id="introduzione-rappresentazioni-verbali-visuospaziali"></a>

### Rappresentazioni verbali e visuospaziali

La lettura di un testo scritto e l'osservazione di un diagramma utilizzano
entrambe la modalità sensoriale visiva, ma richiedono anche operazioni
di elaborazione differenti. Gli studi sulle modificazioni delle reti
corticali associate all'apprendimento della lettura
([Dehaene et al., 2010](#bib-dehaene-et-al-2010)) mostrano il coinvolgimento
di sistemi visivi e linguistici nella lettura; non dimostrano una
superiorità cognitiva dei diagrammi rispetto ai testi.

La teoria della doppia codifica
([Paivio, 1991](#bib-paivio-1991)) distingue sistemi rappresentativi
verbali e non verbali. La teoria cognitiva dell'apprendimento multimediale
([Mayer, 2001](#bib-mayer-2001)) considera l'elaborazione di parole
e immagini, la capacità limitata di elaborazione e il ruolo
dell'integrazione attiva delle rappresentazioni. Questi riferimenti,
sviluppati in contesti di studio della cognizione e dell'apprendimento,
motivano la disponibilità di rappresentazioni complementari in DDTA,
senza postulare una loro efficacia generalizzata nella progettazione.

La disposizione spaziale degli elementi in un diagramma può rendere
più accessibili determinate relazioni rispetto a una descrizione
sequenziale. La pertinenza e l'efficienza della rappresentazione
dipendono tuttavia dalle informazioni rappresentate e dalle operazioni
richieste dal compito
([Larkin e Simon, 1987](#bib-larkin-simon-1987)).

In DDTA il linguaggio naturale conserva il contesto, le motivazioni
e le condizioni delle scelte; la rappresentazione RDF rende esplicite
identità e relazioni elaborabili; le rappresentazioni grafiche
organizzano nello spazio gli elementi selezionati del modello.
Queste forme non contengono necessariamente tutte le stesse
informazioni. La loro complementarità è più importante di una
presunta equivalenza completa: il lettore può consultare le fonti
e alternare le rappresentazioni in funzione dell'attività svolta.

<a id="introduzione-livelli-prospettive"></a>

### Comprensione ed esplorazione: livelli di dettaglio e prospettive differenti

La rappresentazione della conoscenza progettuale non deve essere limitata
a una singola organizzazione delle informazioni. L'accesso a differenti
livelli di dettaglio e la ricomposizione delle informazioni secondo
prospettive diverse costituiscono criteri progettuali coerenti con gli studi
sulla flessibilità cognitiva ([Spiro et al., 1988](#bib-spiro-et-al-1988)),
sulle rappresentazioni multiple ([Ainsworth, 2006](#bib-ainsworth-2006))
e sull'esplorazione interattiva dell'informazione
([Shneiderman, 1996](#bib-shneiderman-1996)).

Le funzionalità di selezione contestuale, composizione documentale e
visualizzazione grafica sono concepite per consentire di osservare il
problema nel suo insieme, focalizzarsi su aspetti specifici, approfondire
informazioni pertinenti e riesaminare le relazioni da differenti punti
di vista. L'obiettivo non è ridurre indiscriminatamente la complessità
del problema, ma renderla progressivamente esplorabile.

<a id="fig-ddta-livelli-prospettive"></a>

![Due dimensioni della consultazione: approfondimento e prospettive](immagini/DDTA_LIVELLI_E_PROSPETTIVE.png)

*Livelli di dettaglio e prospettive differenti per la consultazione della conoscenza progettuale. Elaborazione concettuale condivisa; rappresentazione grafica generata con ChatGPT (OpenAI, modello GPT-6.2), 21 dicembre 2026.*

La [rappresentazione dei livelli e delle prospettive](#fig-ddta-livelli-prospettive)
distingue due dimensioni complementari: l'approfondimento progressivo,
dal contesto alle informazioni di realizzazione e verifica, e la possibilità
di consultare la conoscenza da prospettive differenti, anche allo stesso
livello di dettaglio. I livelli sono illustrativi e non introducono
ulteriori categorie documentali o una sequenza obbligatoria di progettazione.
Le prospettive possono riguardare le responsabilità funzionali, il comportamento,
i flussi informativi o la sicurezza.

Ogni vista costituisce una rappresentazione parziale o orientata della
conoscenza disponibile. Una rappresentazione sintetica può quindi non
mostrare informazioni rilevanti per altre attività. Per questo motivo DDTA
preserva il collegamento con le fonti e consente di modificare la selezione
e il livello di approfondimento senza alterare la conoscenza originale.

### Riscontro e revisione

Il riscontro formativo (*feedback*; [Shute, 2008](#bib-shute-2008))
costituisce un riferimento per le modalità di interazione durante
l'authoring: i suggerimenti e le diagnostiche consentono di riesaminare
una dichiarazione e osservare il risultato del controllo successivo.

Un supporto non è necessariamente utile in ogni circostanza. La
focalizzazione può escludere dipendenze rilevanti; un suggerimento può
essere interpretato in modo improprio; una vista sintetica può nascondere
informazioni necessarie. La persona conserva la responsabilità
dell'interpretazione e delle scelte. L'efficacia cognitiva di questi
supporti richiederebbe una verifica sperimentale distinta, come precisato
nella sezione [Valutazione e limiti](#introduzione-valutazione-e-limiti).

<a id="introduzione-documentazione-e-semantica"></a>

## Documentazione e rappresentazione semantica

Il [metodo di organizzazione della documentazione progettuale](tools/documentation-tool/docs/DDTA_DOCUMENTATION.md)
guida la costruzione della conoscenza attraverso l'inquadramento
del problema, l'identificazione delle responsabilità generali,
le decisioni progettuali e i requisiti funzionali e specialistici.
L'approfondimento è progressivo e iterativo: la revisione di una
scelta o l'emersione di una nuova responsabilità possono richiedere
la modifica della documentazione precedente.

La comunicazione mediante linguaggio naturale può presupporre conoscenze
condivise che non sono necessariamente possedute da tutti i destinatari.
Differenti competenze, esperienze e conoscenze del contesto possono
condurre a interpretazioni differenti della stessa descrizione.

DDTA affianca alla descrizione discorsiva una rappresentazione formale
mediante RDF, attraverso la quale il progettista rende espliciti gli
elementi della conoscenza destinati all'elaborazione semantica.
La formalizzazione contribuisce a evidenziare le scelte interpretative,
a stabilire identità e relazioni condivise e a rendere la conoscenza
utilizzabile dagli strumenti di analisi. Non acquisisce automaticamente
le informazioni rimaste implicite e non garantisce la completezza
del modello.

La rappresentazione ontologica descrive la conoscenza attraverso
concetti, identità e relazioni formalmente dichiarati. Le ontologie
DDTA sono articolate in moduli; il nucleo fondante comprende
[CORE](ontologies/core/DDTA_CORE.md),
[PROCESS](ontologies/process/DDTA_PROCESS.md) e
[DATA](ontologies/data/DDTA_DATA.md). I moduli specialistici possono
arricchire la conoscenza senza imporre che ogni progetto utilizzi
l'intero vocabolario disponibile.

La metodologia documentale e quella ontologica svolgono ruoli
complementari. La prima organizza il ragionamento e preserva il
contesto delle scelte; la seconda permette di elaborare la conoscenza
formalizzata, applicando le definizioni, i vincoli e le regole
pertinenti. Non si presume che ogni affermazione testuale sia
automaticamente acquisita come fatto RDF, né che ogni motivazione
debba essere formalizzata.

I documenti possono essere consultati individualmente o essere
selezionati per ricomporre un contesto. La composizione della
documentazione e la composizione delle dichiarazioni semantiche
permettono di ricondurre le informazioni alle fonti originarie.
La visualizzazione opera sulla rappresentazione Turtle prodotta,
senza dipendere dalla sua organizzazione documentale.

<a id="introduzione-integrazione-sicurezza"></a>

## Integrazione della sicurezza nel processo progettuale

L'analisi di sicurezza costituisce un'attività trasversale che accompagna la
progettazione delle funzionalità del sistema fin dalle sue fasi iniziali.
L'integrazione della sicurezza nell'ingegneria dei sistemi trova un
riferimento generale in [NIST SP 800-160 Vol. 1 Rev. 1](#bib-nist-800-160-2022).

La metodologia DDTA promuove l'introduzione precoce di forme di threat
modeling, attraverso le quali individuare potenziali minacce, obiettivi
di sicurezza ed esigenze di protezione sulla base della conoscenza
disponibile.

Le metodologie di sicurezza forniscono criteri e regole di analisi;
le modalità di organizzazione e rappresentazione della conoscenza
rispondono anche alle esigenze cognitive delle figure che le applicano.
La base semantica comune costituisce il raccordo tra questi due aspetti.
Una vista funzionale permette di consultare le responsabilità; una vista
dei contratti e delle comunicazioni consente di focalizzarsi sulle
informazioni attese, prodotte e scambiate; una vista comportamentale
può mettere in evidenza condizioni e percorsi pertinenti all'analisi.
La consultazione da prospettive differenti può suggerire nuove domande
di sicurezza senza aggiungere fatti al modello o sostituire i criteri
delle metodologie applicate. L'assenza di un elemento in una vista
non equivale alla sua assenza nel modello o nel sistema.

Analogamente alla progettazione funzionale, l'analisi di sicurezza
procede attraverso successivi livelli di approfondimento. L'introduzione
di nuove funzioni, sistemi, contratti, risorse e modalità di realizzazione
permette di identificare ulteriori minacce e di affinare le valutazioni
precedenti.

I risultati dell'analisi contribuiscono al processo decisionale e
possono determinare la revisione delle soluzioni considerate,
l'introduzione di nuovi requisiti o l'individuazione di nuove
responsabilità progettuali.

La sicurezza non costituisce pertanto una fase conclusiva di verifica
di una progettazione già definita, ma partecipa alla sua costruzione
ed evoluzione.

L'ordine espositivo delle guide DDTA, necessario alla comprensione
progressiva dei concetti e degli strumenti, non deve essere interpretato
come una separazione temporale tra progettazione funzionale e analisi
di sicurezza.

Un'analisi preliminare utilizza le dichiarazioni e le assunzioni
disponibili nel momento in cui viene eseguita. La rilevazione di
informazioni mancanti richiede un approfondimento, non equivale a
una conclusione negativa sulla sicurezza. Analogamente, le proprietà
supportate dal modello non costituiscono di per sé una dimostrazione
della sicurezza della futura implementazione. La tracciabilità delle
dichiarazioni, delle regole applicate, delle motivazioni e delle evidenze è
necessaria per riesaminare le valutazioni e ricondurle alla conoscenza
disponibile. Si distinguono i fatti dichiarati, le assunzioni di scenario e
le informazioni mancanti: una conoscenza non espressa non è necessariamente
falsa e una minaccia candidata non è necessariamente applicabile. I criteri
di valutazione rispetto allo scenario e le distinzioni tra protezione del
dato e del canale, proprietà documentate ed efficacia delle protezioni,
confine logico e confine di fiducia sono approfonditi nella
[metodologia di analisi di sicurezza](ontologies/security/DDTA_SECURITY_METHODOLOGY.md)
e nelle specifiche ontologiche pertinenti.

<a id="introduzione-ciclo-vita"></a>

### Prospettiva del ciclo di vita

L'identificazione delle responsabilità e l'analisi di sicurezza non
devono essere limitate al funzionamento operativo del sistema.
Il ciclo di vita costituisce una prospettiva complementare dalla quale
considerare le attività pertinenti alla realizzazione, acquisizione,
predisposizione, esercizio, manutenzione, evoluzione e dismissione,
in funzione del problema assegnato. Le risorse necessarie al sistema,
le modalità di reperimento, installazione e aggiornamento e le loro
dipendenze possono essere rilevanti per la progettazione anche quando
non contribuiscono direttamente alla singola operazione del sistema.

Questa impostazione è coerente con l'ingegneria della sicurezza lungo
il ciclo di vita descritta in [NIST SP 800-160 Vol. 1 Rev. 1](#bib-nist-800-160-2022).
Un riferimento specialistico è costituito da STRIDE-AI
([Mauri e Damiani, 2022](#bib-mauri-damiani-2022)), che considera gli
asset delle diverse fasi del ciclo di vita di sistemi basati su ML,
ne analizza le modalità di fallimento mediante FMEA e le collega alle
minacce e alle proprietà di sicurezza. Il ciclo di vita ML costituisce
un riferimento specialistico e non è imposto ai sistemi di ogni dominio.

L'aggiornamento di una risorsa software è un'esigenza generale.
Il riaddestramento di un modello ML è invece un'attività specialistica
che può produrre una nuova versione candidata del modello. La
produzione e la valutazione di una nuova versione si distinguono
dalla sua eventuale adozione nel sistema in esercizio.
La distinzione permette di rappresentare le esigenze generali
senza imporre a ogni progetto una determinata modalità di evoluzione.

DDTA considera le attività di ciclo di vita pertinenti al problema
senza prescrivere una sequenza uniforme di fasi o una classificazione
obbligatoria dei documenti per fase.

<a id="introduzione-integrazione-metodologie"></a>

## Integrazione di metodologie di analisi differenti

DDTA non si propone di sostituire le metodologie di threat modeling
con un'unica classificazione. La rappresentazione della conoscenza
del sistema è distinta dalle prospettive secondo cui una metodologia
individua, classifica e valuta le questioni di sicurezza.

Una volta esplicitati gli elementi progettuali, le proprietà, le
dipendenze e le condizioni rilevanti, i servizi di analisi possono
utilizzare tale conoscenza secondo configurazioni e regole pertinenti.
Il riuso non implica che categorie appartenenti a metodologie
diverse siano automaticamente equivalenti. La conoscenza comune e
le caratterizzazioni specifiche devono poter essere distinte, così
come i presupposti e i limiti di applicazione dei risultati.

STRIDE e STRIDE-AI costituiscono il riferimento per valutare la
possibilità di integrare metodologie differenti, tenendo conto dei
domini a cui si applicano. La loro integrazione è un obiettivo di
valutazione del framework: non viene assunta a priori come completa
o applicabile indistintamente a qualsiasi sistema.

<a id="introduzione-catena-ddta"></a>

## La catena DDTA

<a id="fig-ddta-catena"></a>

![La catena DDTA centrata sulle figure umane coinvolte nel progetto](immagini/DDTA_CATENA_CENTRATA_ANALISTA.png)

*Catena della progettazione e dell'analisi di sicurezza DDTA, centrata sulle figure umane coinvolte nel progetto. Elaborazione concettuale condivisa; rappresentazione grafica generata con ChatGPT (OpenAI, modello GPT-6.2), 21 dicembre 2026.*

La [catena DDTA](#fig-ddta-catena) individua dieci attività collegate
attorno alle figure umane che contribuiscono al processo progettuale.
I ruoli raffigurati non sono esaustivi e non rappresentano un'assegnazione
esclusiva delle attività. La catena è una mappa logica e non impone una
sequenza cronologica di esecuzione. La conoscenza normativa contribuisce
a tutto il percorso e la sicurezza accompagna la progettazione fin
dall'inquadramento del problema. La rivalutazione può imporre la revisione
di una decisione, di un requisito o dello stesso modello del problema.

**Attività della catena DDTA e relative finalità**

| Attività | Finalità |
| --- | --- |
| Documentazione progettuale | Acquisire e organizzare la conoscenza del sistema. |
| Composizione della conoscenza | Ricomporre le informazioni pertinenti all'attività in corso. |
| Conoscenza normativa | Utilizzare ontologie, contratti, vincoli e pattern. |
| Controlli e riconoscimento | Verificare il modello e riconoscere configurazioni significative. |
| Valutazione delle proprietà di sicurezza | Esaminare obiettivi, protezioni ed evidenze disponibili. |
| Scenario e applicabilità | Contestualizzare i risultati rispetto alle condizioni considerate. |
| Analisi metodologica | Applicare differenti metodologie di analisi di sicurezza. |
| Alternative | Individuare e valutare possibili revisioni progettuali. |
| Rivalutazione | Esaminare le conseguenze delle modifiche apportate. |
| Report | Documentare risultati, evidenze, decisioni e limiti. |

Gli strumenti di composizione documentale, visualizzazione e diagnostica
supportano più attività. Le selezioni grafiche non modificano le
dichiarazioni RDF e non definiscono automaticamente l'ambito dell'analisi.
La selezione di un sottoinsieme dei documenti richiede invece di considerare
quale conoscenza sia effettivamente presente nel Turtle utilizzato.

<a id="introduzione-articolazione-framework"></a>

## Articolazione del framework

Il framework separa le responsabilità metodologiche, ontologiche e
software, evitando che un singolo strumento incorpori implicitamente
le scelte progettuali dell'utilizzatore o di un dominio specialistico.

| Ambito | Responsabilità | Documentazione di riferimento |
| --- | --- | --- |
| Metodo documentale | Organizzare la conoscenza progettuale, le decisioni e i requisiti. | [Organizzazione della documentazione progettuale](tools/documentation-tool/docs/DDTA_DOCUMENTATION.md) |
| Modello ontologico | Definire concetti, relazioni, semantica, vincoli e meccanismi di estensione. | [Guida di documentazione ed estensione delle ontologie](DDTA_DOCUMENTATION_GUIDE.md) |
| Conoscenza e analisi di sicurezza | Esplicitare obiettivi, proprietà, effetti, condizioni e prospettive di valutazione. | [Metodologia di analisi di sicurezza](ontologies/security/DDTA_SECURITY_METHODOLOGY.md) |
| Infrastruttura di validazione | Definire le responsabilità e i contratti comuni degli strumenti di verifica e analisi. | [Architettura di validazione](tools/DDTA_VALIDATION_ARCHITECTURE.md) |
| Ambiente di authoring | Integrare i servizi di redazione, navigazione, composizione, visualizzazione e analisi. | [Infrastruttura VS Code](tools/vscode-tool/README.md) |

Il framework riusa i servizi comuni ove le responsabilità coincidono.
I motori specialistici rimangono distinti e gli strumenti di
visualizzazione non determinano l'ambito semantico dell'analisi mediante
le selezioni grafiche. Le capacità e i limiti effettivi dei componenti
sono definiti dalle rispettive specifiche e documentati dalle verifiche
pertinenti.

<a id="introduzione-continuita-esempi"></a>

## Continuità degli esempi e percorso di lettura

Le guide DDTA privilegiano l'utilizzo di esempi condivisi, sviluppati
progressivamente per illustrare l'applicazione del metodo, delle
ontologie e degli strumenti.

Plate Gate costituisce il caso applicativo principale. Il relativo
[diario di bordo](examples/plate-gate/diario/DDTA_DIARIO_DI_BORDO_PLATE_GATE.md)
documenta la costruzione progressiva del progetto e il raffinamento del
framework attraverso le esigenze che emergono nello studio applicativo.
Permette inoltre di
ricondurre gli approfondimenti delle singole guide a un contesto
progettuale comune.

Quando il caso principale non consente di rappresentare
adeguatamente una particolare esigenza metodologica, semantica o
tecnica, possono essere introdotti esempi complementari,
finalizzati all'approfondimento dello specifico problema.

Gli elementi degli esempi vengono introdotti prima di essere
utilizzati, spiegandone la necessità e le motivazioni. Le
dichiarazioni Turtle e le rappresentazioni grafiche riflettono
la conoscenza raggiunta nella fase illustrata; gli stati intermedi
si distinguono dal modello completo.

Gli esempi hanno una finalità esplicativa e non introducono
implicitamente nuovi vincoli normativi.

Le specifiche e le guide consentono di approfondire il metodo, i
concetti e gli strumenti in modo autonomo. Il percorso applicativo
riprende tali conoscenze nei momenti in cui diventano pertinenti,
collegando i passi progettuali alle rispettive fonti. Lo
[standard editoriale della documentazione](DDTA_EDITORIAL_STANDARD.md)
definisce le responsabilità delle famiglie documentali e le
convenzioni comuni di consultazione.

<a id="introduzione-valutazione-e-limiti"></a>

## Valutazione e limiti

La valutazione di DDTA riguarda la possibilità di costruire e
utilizzare progressivamente la conoscenza progettuale ai fini
dell'analisi di sicurezza e di applicare prospettive metodologiche
differenti. Le evidenze sono riferite ai casi considerati, alle
revisioni dei documenti, alla conoscenza disponibile e alle regole
effettivamente applicate.

Il percorso applicativo documenta anche il rapporto tra consultazione
della conoscenza e attività di analisi: quando una rappresentazione o
un risultato sollecita una nuova domanda di sicurezza, un approfondimento
o un riesame di una decisione, se ne esplicitano il contesto, le fonti
e le eventuali conseguenze sulla progettazione. La pertinenza tecnica
delle osservazioni viene valutata con i criteri delle metodologie
applicate, distinguendola dalle motivazioni cognitive delle scelte
di rappresentazione.

La dimostrazione della fattibilità del metodo su un caso applicativo
non equivale a una generalizzazione dei risultati a qualsiasi
sistema. Un risultato prodotto da un controllo formale non
sostituisce la verifica dell'implementazione o la valutazione
delle condizioni operative reali. L'assenza di una diagnostica
non dimostra la sicurezza del sistema.

Le scelte di organizzazione e di interazione sono motivate da
principi teorici pertinenti alla comprensione e all'esplorazione
della conoscenza. La loro efficacia cognitiva costituisce una
questione sperimentale distinta, non un risultato che si intende
dedurre dal comportamento osservato degli strumenti. La valutazione non
intende dimostrare un miglioramento delle capacità cognitive o delle
prestazioni delle figure coinvolte nella progettazione.

La responsabilità del framework è fornire una conoscenza
consultabile, tracciabile ed elaborabile e rendere espliciti
i risultati e i limiti delle verifiche. La responsabilità delle
decisioni progettuali e delle conclusioni di sicurezza rimane
alle figure che le assumono.

<a id="introduzione-riferimenti"></a>

## Riferimenti

### Documentazione DDTA

- [DDTA — Organizzazione della documentazione progettuale](tools/documentation-tool/docs/DDTA_DOCUMENTATION.md).
- [DDTA — Guida di documentazione ed estensione delle ontologie](DDTA_DOCUMENTATION_GUIDE.md).
- [DDTA — Architettura di validazione](tools/DDTA_VALIDATION_ARCHITECTURE.md).
- [DDTA — Metodologia di analisi di sicurezza](ontologies/security/DDTA_SECURITY_METHODOLOGY.md), con gli stati delle proposte e delle regole in essa dichiarati.
- [DDTA — Standard editoriale della documentazione](DDTA_EDITORIAL_STANDARD.md).
- [DDTA — Diario di bordo: progettazione di Plate Gate](examples/plate-gate/diario/DDTA_DIARIO_DI_BORDO_PLATE_GATE.md), studio applicativo del framework.

<a id="introduzione-bibliografia"></a>

### Bibliografia

<a id="bib-cowan-2001"></a>

- Cowan, N. (2001). The magical number 4 in short-term memory: A reconsideration of mental storage capacity. *Behavioral and Brain Sciences*, 24(1), 87–114. [PubMed](https://pubmed.ncbi.nlm.nih.gov/11515286/).

<a id="bib-desposito-postle-2015"></a>

- D'Esposito, M., & Postle, B. R. (2015). The cognitive neuroscience of working memory. *Annual Review of Psychology*, 66, 115–142. [DOI](https://doi.org/10.1146/annurev-psych-010814-015031).

<a id="bib-risko-gilbert-2016"></a>

- Risko, E. F., & Gilbert, S. J. (2016). Cognitive offloading. *Trends in Cognitive Sciences*, 20(9), 676–688. [DOI](https://doi.org/10.1016/j.tics.2016.07.002).

<a id="bib-sweller-1988"></a>

- Sweller, J. (1988). Cognitive load during problem solving: Effects on learning. *Cognitive Science*, 12(2), 257–285. [DOI](https://doi.org/10.1207/s15516709cog1202_4).

<a id="bib-shute-2008"></a>

- Shute, V. J. (2008). Focus on formative feedback. *Review of Educational Research*, 78(1), 153–189. [DOI](https://doi.org/10.3102/0034654307313795).

<a id="bib-renkl-atkinson-2003"></a>

- Renkl, A., & Atkinson, R. K. (2003). Structuring the transition from example study to problem solving in cognitive skill acquisition: A cognitive load perspective. *Educational Psychologist*, 38(1), 15–22. [DOI](https://doi.org/10.1207/S15326985EP3801_3).

<a id="bib-nist-800-160-2022"></a>

- Ross, R., Winstead, M., & McEvilley, M. (2022). *Engineering Trustworthy Secure Systems*. NIST SP 800-160 Vol. 1 Rev. 1. [Pubblicazione NIST](https://csrc.nist.gov/pubs/sp/800/160/v1/r1/final).

<a id="bib-ausubel-1960"></a>

- Ausubel, D. P. (1960). The use of advance organizers in the learning and retention of meaningful verbal material. *Journal of Educational Psychology*, 51(5), 267–272. [DOI](https://doi.org/10.1037/h0046669).

<a id="bib-spiro-et-al-1988"></a>

- Spiro, R. J., Coulson, R. L., Feltovich, P. J., & Anderson, D. K. (1988). *Cognitive Flexibility Theory: Advanced Knowledge Acquisition in Ill-Structured Domains*. Technical Report No. 441. [ERIC ED302821](https://eric.ed.gov/?id=ED302821).

<a id="bib-ainsworth-2006"></a>

- Ainsworth, S. (2006). DeFT: A conceptual framework for considering learning with multiple representations. *Learning and Instruction*, 16(3), 183–198. [DOI](https://doi.org/10.1016/j.learninstruc.2006.03.001).

<a id="bib-shneiderman-1996"></a>

- Shneiderman, B. (1996). The eyes have it: A task by data type taxonomy for information visualizations. *IEEE Symposium on Visual Languages*. [DOI](https://doi.org/10.1109/VL.1996.545307).

<a id="bib-iso-42010-2022"></a>

- ISO/IEC/IEEE 42010:2022. *Software, systems and enterprise — Architecture description*. [ISO](https://www.iso.org/standard/74393.html).

<a id="bib-mauri-damiani-2022"></a>

- Mauri, L., & Damiani, E. (2022). Modeling Threats to AI-ML Systems Using STRIDE. *Sensors*, 22(17), 6662. [DOI](https://doi.org/10.3390/s22176662).

<a id="bib-paivio-1991"></a>

- Paivio, A. (1991). Dual coding theory: Retrospect and current status. *Canadian Journal of Psychology*, 45(3), 255–287. [DOI](https://doi.org/10.1037/h0084295).

<a id="bib-mayer-2001"></a>

- Mayer, R. E. (2001). A cognitive theory of multimedia learning. In *Multimedia Learning* (pp. 41–62). Cambridge University Press. [DOI](https://doi.org/10.1017/CBO9781139164603.004).

<a id="bib-larkin-simon-1987"></a>

- Larkin, J. H., & Simon, H. A. (1987). Why a Diagram is (Sometimes) Worth Ten Thousand Words. *Cognitive Science*, 11(1). [DOI](https://doi.org/10.1016/S0364-0213(87)80026-5).

<a id="bib-dehaene-et-al-2010"></a>

- Dehaene, S., Pegado, F., Braga, L. W., Ventura, P., Nunes Filho, G., Jobert, A., Dehaene-Lambertz, G., Kolinsky, R., Morais, J., & Cohen, L. (2010). How learning to read changes the cortical networks for vision and language. *Science*, 330(6009), 1359–1364. [DOI](https://doi.org/10.1126/science.1194140).
