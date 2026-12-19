# DDTA Documentation Tool

Il Document Schema Loader acquisisce i contratti documentali dichiarati nella guida normativa e li rende disponibili attraverso un'API Python, senza dipendenze dall'editor o dai motori RDF.

- [Specifica e metodologia](docs/DDTA_DOCUMENTATION.md), inclusi i requisiti DS-01–DS-16, DI-01–DI-15, DV-S01–DV-S14, DV-R01–DV-R11, DN-01–DN-07, DL-01–DL-07, NT-01–NT-07 e DP-01–DP-08, DG-01–DG-15.
- [Guida di utilizzo](docs/DDTA_DOCUMENTATION_USAGE.md).
- [Guida interna](docs/DDTA_DOCUMENTATION_INTERNALS.md), con la matrice di tracciabilità.

Il componente (versione 0.8.0) acquisisce la specifica normativa, costruisce un indice immutabile dei documenti progettuali, anche incompleti, da un perimetro di sorgenti esplicito e offre API di interrogazione e risoluzione delle identità osservate. Lo Structure Validator verifica sia il singolo documento sia la struttura del progetto nel perimetro dichiarato, distinguendo conformità, violazioni e controlli non valutabili. La classificazione delle violazioni usa il Diagnostic Service comune.

- [Catalogo dei codici strutturali](diagnostics/catalog.yaml).
- [Politica strutturale di riferimento](diagnostics/default-policy.yaml), da selezionare esplicitamente.

Il Relations Validator opera indipendentemente dallo Structure Validator: verifica risoluzione, compatibilità dichiarativa del padre, autoriferimenti e cicli gerarchici, aggrega gli esiti e mantiene la sufficienza del perimetro distinta dalle violazioni. I finding possono essere classificati con il Diagnostic Service comune, attraverso una politica relazionale esplicita.

- [Catalogo dei codici relazionali](diagnostics/relations-catalog.yaml).
- [Politica relazionale di riferimento](diagnostics/relations-default-policy.yaml), da selezionare esplicitamente.

La generazione, la navigazione e l'integrazione nell'editor rimangono responsabilità distinte dai validatori standalone. Il componente non mantiene una copia operativa dei contratti documentali in JSON o Python.

Il servizio di navigazione esplicita riusa l'indice, la risoluzione e i vincoli individuali per percorrere gerarchie e dipendenze, con direzione e profondità esplicite e fonti originali. Non esegue la validazione di progetto né introduce archi RDF. La selezione metodologica riusa questa base; il generatore usa lo stesso schema normativo. La composizione Turtle è un servizio distinto, realizzato tramite le API descritte di seguito.

Il servizio di composizione delle selezioni unisce selezioni per percorso e visite già eseguite sulla stessa revisione, conserva tutte le evidenze e applica filtri dichiarativi per categoria senza modificare le visite. La natura dei documenti e le relative prospettive sono una dimensione distinta.

Il linguaggio normativo corrente conserva: dominio delle nature, strategie locali o ereditarie e prospettive dichiarative. Le dichiarazioni dei documenti di progetto non cambiano. Il loader acquisisce i nuovi contratti per il servizio di risoluzione e l'applicazione delle prospettive.


Il servizio di risoluzione della natura determina la natura effettiva tramite le regole dichiarate e i
padri utilizzabili osservati nella vista di navigazione. Mantiene esiti
immutabili, cause di mancata risoluzione e provenienza delle catene.
Non modifica la struttura, la validazione o la selezione; l'applicazione
dei profili metodologici è distinta.


Il servizio di prospettiva combina una selezione esplicita e
le nature effettive sulla medesima vista. Le prospettive dichiarate
distinguono documenti primari, contestuali, di natura non risolta e il
documento speciale. Ogni ascendente contestuale conserva i riferimenti
ai primari che ne richiedono la presenza. Sono riusabili tramite API
Python senza editor, scrittura sul filesystem o grafica; la composizione RDF rimane un servizio distinto.


Il linguaggio normativo v3 include una regola facoltativa di costruzione
degli identificativi. L'API `generation_domain` qualifica le alternative e
le relative chiavi di progressione usando esclusivamente la guida corrente,
senza consultare il progetto o riservare identificativi. Il suggerimento
assistito riusa questo contratto; la generazione Markdown resta distinta.


`suggest_identifiers` propone il prossimo ordinale basandosi sul Document
Index completo e sulle chiavi dichiarate, incluse le evidenze concorrenti
e i nomi file. Le alternative non sono prenotazioni di identità. Il servizio
segnala esplicitamente perimetro insufficiente, dominio non interpretabile
ed esaurimento e conserva i riferimenti entranti alle proposte.


`generate_document` e `generate_project_document` costruiscono scheletri
Markdown in memoria, dai campi dell'autore e dal contratto corrente.
Condividono le regole dei metadati con lo Structure Validator e riacquisiscono
una sola volta il nuovo testo per preservarne le informazioni originali.
Le H2 obbligatorie e le scelte facoltative guidano il documento;
non vengono inventate condizioni di verifica, prosa o triple.
Il risultato `DocumentDraft` è distinto dalla scrittura fisica e
dalla validazione dell'intero progetto.

La versione 0.8.0 comprende le API standalone di generazione e
suggerimento. Le prove permanenti verificano anche il flusso integrato
guida → proposta → scelta → bozza → nuovo indice → validatori, compresa
l'estensione dichiarativa. Non costituiscono qualificazione dell'editor.

Il Turtle Context Builder compone la selezione o la prospettiva in un grafo
RDF di sola lettura (copia indipendente), mantenendo provenienza per tripla,
ruoli, revisione e limiti di copertura. Usa il servizio comune `ddta_rdf`.
Le API `compose_document_context` e `compose_project_context` non eseguono
validazione, discovery, query SPARQL o visualizzazione. La modalità progetto
accetta anche TTL autonomi dichiarati dal chiamante.

`select_turtle_view` proietta il contesto intero o una query CONSTRUCT
locale conservativa, mantenendo provenienze e copertura. `export_turtle_view`
restituisce Turtle autonomo verificato dal servizio RDF comune; il
Visualization Tool potrà riceverlo senza interpretare i documenti
originali. L'integrazione nell'editor è separata.

## Selezione contestuale (DOC-05B)

Le API `build_document_tree`, `select_default_context` e `select_tree_documents` operano sulla navigazione acquisita. Riutilizzano la risoluzione e la selezione esistenti, senza acquisire nuovamente sorgenti. Il risultato `DocumentSelection` resta indipendente da RDF, composizione testuale, LSP ed editor. Cfr. DOC05-C01–C03 nella specifica e le guide di uso e interne.


## DOC-05C — Esportazione Turtle leggibile

DOC-05C: la resa Turtle naturale usa il servizio RDF comune RDF-E03; nessun serializzatore documentale né dipendenza dal Visualization Tool.
