# Plate Gate — esempio di progettazione assistita con DDTA

Plate Gate illustra la costruzione progressiva della documentazione di un sistema di controllo automatico degli accessi veicolari mediante riconoscimento delle targhe. L'esempio accompagna il lettore dalla definizione del problema alle decisioni progettuali, alla rappresentazione semantica, ai controlli e all'analisi di sicurezza.

Il [Diario di bordo](diario/DDTA_DIARIO_DI_BORDO_PLATE_GATE.md) documenta lo studio applicativo e il raffinamento del framework e costituisce il riferimento per riprodurre le attività dell'esempio. Presenta le motivazioni delle scelte, l'uso degli strumenti, i risultati effettivamente ottenuti e i limiti delle valutazioni.

## Organizzazione

- `project/`: radice del nuovo progetto documentale DDTA. Contiene i documenti progettuali, le configurazioni e le fonti specifiche richieste dal progetto. I documenti sono introdotti nel percorso in cui diventano necessari; le categorie e i percorsi rispettano i contratti documentali vigenti.
- `diario/`: documentazione dello studio applicativo, esterna al modello di progetto. Le eventuali figure specifiche di Plate Gate sono conservate in `diario/immagini/`. Le figure concettuali generali sono presentate nell'[introduzione al framework](../../DDTA_INTRODUCTION.md).
- I file `DDTA_TARGA_COSTRUZIONE_PROGRESSIVA.md`, `PASSO15_DATA.ttl` e `PASSO16_DATA.ttl` sono l'esempio semantico progressivo già presente nella distribuzione. Rimangono consultabili e nei percorsi utilizzati dalle verifiche esistenti; non sono input del nuovo progetto.

## Utilizzo

Per seguire il diario dall'inizio, creare un nuovo progetto esterno con
`New-DDTAProject.ps1` secondo la procedura del diario. Per riprodurre lo
stato già distribuito dell'esempio, preparare invece una copia esterna
di `project/`. La radice da aprire nell'editor DDTA è la directory di lavoro,
non la directory che contiene l'intero esempio. Il launcher ufficiale richiede che progetto e installazione dell'editor siano esterni agli alberi sorgente. Questo mantiene separati i file definitivi della distribuzione, i materiali dello studio e l'ambiente in cui si riproducono le attività.

Il `frameworkRoot` della configurazione distribuita è relativo a `project/`.
Il comando di creazione calcola il riferimento della nuova copia; in una
copia del progetto distribuito occorre adeguarlo alla distribuzione installata; non
si trasferiscono percorsi locali o le impostazioni VS Code generate dal lanciatore
nei file distribuiti.

La copia distribuita rappresenta la configurazione raggiunta al primo
modello RDF di MR-001: CORE è dichiarato e attivo. Prima di aprire una
copia esterna di `project/`, generare `owl/core.ttl` nella copia di lavoro
secondo [la procedura del diario](diario/DDTA_DIARIO_DI_BORDO_PLATE_GATE.md#diario-mr001-attivazione-core).
Il Turtle OWL è un artefatto derivato dalla guida normativa CORE, non una
seconda fonte normativa conservata nell'esempio. Se si ripercorrono invece
le attività dall'inizio con `New-DDTAProject.ps1`, attivare CORE soltanto
quando si passa alla formalizzazione RDF.

Per installazione, prerequisiti e apertura fare riferimento alla [guida d'uso VS Code](../../tools/vscode-tool/docs/DDTA_VSCODE_USAGE.md). La preparazione del progetto e le operazioni specifiche sono illustrate nei capitoli del diario in corrispondenza della loro introduzione.
