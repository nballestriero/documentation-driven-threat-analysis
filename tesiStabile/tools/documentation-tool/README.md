# DDTA Documentation Tool

Il Document Schema Loader acquisisce i contratti documentali dichiarati nella guida normativa e li rende disponibili attraverso un'API Python, senza dipendenze dall'editor o dai motori RDF.

- [Specifica e metodologia](docs/DDTA_DOCUMENTATION.md), inclusi i requisiti DS-01–DS-10 e DI-01–DI-15.
- [Guida di utilizzo](docs/DDTA_DOCUMENTATION_USAGE.md).
- [Guida interna](docs/DDTA_DOCUMENTATION_INTERNALS.md), con la matrice di tracciabilità.

Il componente (versione 0.2.0) acquisisce la specifica normativa, costruisce un indice immutabile dei documenti progettuali, anche incompleti, da un perimetro di sorgenti esplicito e offre API di interrogazione e risoluzione delle identità osservate. Non verifica ancora la conformità dei documenti. Non mantiene una copia operativa dei contratti in JSON o Python.
