# DDTA Documentation Tool

Il Document Schema Loader acquisisce i contratti documentali dichiarati nella guida normativa e li rende disponibili attraverso un'API Python, senza dipendenze dall'editor o dai motori RDF.

- [Specifica e metodologia](docs/DDTA_DOCUMENTATION.md), inclusi i requisiti DS-01–DS-10 e DI-01–DI-15, DV-S01–DV-S14 e DV-R01–DV-R11.
- [Guida di utilizzo](docs/DDTA_DOCUMENTATION_USAGE.md).
- [Guida interna](docs/DDTA_DOCUMENTATION_INTERNALS.md), con la matrice di tracciabilità.

Il componente (versione 0.4.0) acquisisce la specifica normativa, costruisce un indice immutabile dei documenti progettuali, anche incompleti, da un perimetro di sorgenti esplicito e offre API di interrogazione e risoluzione delle identità osservate. Lo Structure Validator verifica sia il singolo documento sia la struttura del progetto nel perimetro dichiarato, distinguendo conformità, violazioni e controlli non valutabili. La classificazione delle violazioni usa il Diagnostic Service comune.

- [Catalogo dei codici strutturali](diagnostics/catalog.yaml).
- [Politica strutturale di riferimento](diagnostics/default-policy.yaml), da selezionare esplicitamente.

Il Relations Validator opera indipendentemente dallo Structure Validator: verifica risoluzione, compatibilità dichiarativa del padre, autoriferimenti e cicli gerarchici, aggrega gli esiti e mantiene la sufficienza del perimetro distinta dalle violazioni. I finding possono essere classificati con il Diagnostic Service comune, attraverso una politica relazionale esplicita.

- [Catalogo dei codici relazionali](diagnostics/relations-catalog.yaml).
- [Politica relazionale di riferimento](diagnostics/relations-default-policy.yaml), da selezionare esplicitamente.

La generazione, la navigazione e l'integrazione nell'editor non fanno parte dei validatori standalone. Il componente non mantiene una copia operativa dei contratti documentali in JSON o Python.
