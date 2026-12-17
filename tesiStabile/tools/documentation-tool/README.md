# DDTA Documentation Tool

Il Document Schema Loader acquisisce i contratti documentali dichiarati nella guida normativa e li rende disponibili attraverso un'API Python, senza dipendenze dall'editor o dai motori RDF.

- [Specifica e metodologia](docs/DDTA_DOCUMENTATION.md), inclusi i requisiti DS-01–DS-10 e DI-01–DI-15 e DV-S01–DV-S14.
- [Guida di utilizzo](docs/DDTA_DOCUMENTATION_USAGE.md).
- [Guida interna](docs/DDTA_DOCUMENTATION_INTERNALS.md), con la matrice di tracciabilità.

Il componente (versione 0.3.0) acquisisce la specifica normativa, costruisce un indice immutabile dei documenti progettuali, anche incompleti, da un perimetro di sorgenti esplicito e offre API di interrogazione e risoluzione delle identità osservate. Lo Structure Validator verifica sia il singolo documento sia la struttura del progetto nel perimetro dichiarato, distinguendo conformità, violazioni e controlli non valutabili. La classificazione delle violazioni usa il Diagnostic Service comune.

- [Catalogo dei codici strutturali](diagnostics/catalog.yaml).
- [Politica strutturale di riferimento](diagnostics/default-policy.yaml), da selezionare esplicitamente.

Il Relations Validator, la generazione, la navigazione e l'integrazione nell'editor non fanno parte del validatore strutturale. Il componente non mantiene una copia operativa dei contratti documentali in JSON o Python.
