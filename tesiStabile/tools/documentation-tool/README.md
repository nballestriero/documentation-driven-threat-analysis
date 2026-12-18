# DDTA Documentation Tool

Il Document Schema Loader acquisisce i contratti documentali dichiarati nella guida normativa e li rende disponibili attraverso un'API Python, senza dipendenze dall'editor o dai motori RDF.

- [Specifica e metodologia](docs/DDTA_DOCUMENTATION.md), inclusi i requisiti DS-01–DS-14, DI-01–DI-15, DV-S01–DV-S14, DV-R01–DV-R11, DN-01–DN-07, DL-01–DL-07, NT-01–NT-07 e DP-01–DP-08.
- [Guida di utilizzo](docs/DDTA_DOCUMENTATION_USAGE.md).
- [Guida interna](docs/DDTA_DOCUMENTATION_INTERNALS.md), con la matrice di tracciabilità.

Il componente (versione 0.5.0) acquisisce la specifica normativa, costruisce un indice immutabile dei documenti progettuali, anche incompleti, da un perimetro di sorgenti esplicito e offre API di interrogazione e risoluzione delle identità osservate. Lo Structure Validator verifica sia il singolo documento sia la struttura del progetto nel perimetro dichiarato, distinguendo conformità, violazioni e controlli non valutabili. La classificazione delle violazioni usa il Diagnostic Service comune.

- [Catalogo dei codici strutturali](diagnostics/catalog.yaml).
- [Politica strutturale di riferimento](diagnostics/default-policy.yaml), da selezionare esplicitamente.

Il Relations Validator opera indipendentemente dallo Structure Validator: verifica risoluzione, compatibilità dichiarativa del padre, autoriferimenti e cicli gerarchici, aggrega gli esiti e mantiene la sufficienza del perimetro distinta dalle violazioni. I finding possono essere classificati con il Diagnostic Service comune, attraverso una politica relazionale esplicita.

- [Catalogo dei codici relazionali](diagnostics/relations-catalog.yaml).
- [Politica relazionale di riferimento](diagnostics/relations-default-policy.yaml), da selezionare esplicitamente.

La generazione, la navigazione e l'integrazione nell'editor rimangono responsabilità distinte dai validatori standalone. Il componente non mantiene una copia operativa dei contratti documentali in JSON o Python.

Il servizio di navigazione esplicita (DOC-04B1) riusa l'indice, la risoluzione e i vincoli individuali per percorrere gerarchie e dipendenze, con direzione e profondità esplicite e fonti originali. Non esegue la validazione di progetto né introduce archi RDF. La selezione metodologica riusa questa base; la generazione e la composizione Turtle restano passi successivi.

Il servizio di composizione (DOC-04B2.1) unisce selezioni per percorso e visite già eseguite sulla stessa revisione, conserva tutte le evidenze e applica filtri dichiarativi per categoria senza modificare le visite. La natura dei documenti e le relative prospettive sono una dimensione distinta.

DOC-04B2.2a aggiorna il linguaggio normativo alla versione 2: dominio delle nature, strategie locali o ereditarie e prospettive dichiarative. Le dichiarazioni dei documenti di progetto non cambiano. Il loader acquisisce i nuovi contratti per il servizio di risoluzione e l'applicazione delle prospettive.


DOC-04B2.2b risolve la natura effettiva tramite le regole dichiarate e i
padri utilizzabili osservati nella vista di navigazione. Mantiene esiti
immutabili, cause di mancata risoluzione e provenienza delle catene.
Non modifica la struttura, la validazione o la selezione; l'applicazione
dei profili metodologici è distinta.


Il servizio di prospettiva (DOC-04B2.2c) combina una selezione esplicita e
le nature effettive sulla medesima vista. Le prospettive dichiarate
distinguono documenti primari, contestuali, di natura non risolta e il
documento speciale. Ogni ascendente contestuale conserva i riferimenti
ai primari che ne richiedono la presenza. Sono riusabili tramite API
Python senza editor, scrittura sul filesystem, composizione RDF o grafica.
