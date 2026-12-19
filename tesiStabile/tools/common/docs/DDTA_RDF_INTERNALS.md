# DDTA — Interni del servizio RDF

Il package `ddta_rdf` non importa Workspace, Documentation Tool o motori.
L'API pubblica costituisce una Facade. I moduli hanno responsabilità distinte:

| Modulo | Responsabilità |
|---|---|
| `regions` | Osservazioni condivise della forma di fence e proiezione degli intervalli originali; nessun parsing RDF |
| `parser` | Adapter delle produzioni RDFLib; emissione del grafo, occorrenze verificate e recupero conservativo |
| `acquisition` | Coordinamento dei contributi per regione e gestione dei risultati incompleti |
| `models` | Immutable Snapshot, provenienza e materializzazione di copie dei grafi |

`acquire_source` accetta per Dependency Injection lo snapshot Markdown già
acquisito e ne verifica la corrispondenza del testo. Il percorso assoluto
fornito dal chiamante determina l'IRI base. Nessuna cache o revisione globale.
Il parser crea un grafo distinto per regione. L'adattatore delle produzioni
RDFLib verifica l'appartenenza delle occorrenze al grafo e la validità degli
intervalli. Un fallimento dell'adattatore riprova la sintassi con RDFLib
ordinario, senza inventare coordinate. Se anche il parser ordinario rifiuta
la regione, il prefisso concluso osservato dal parser viene riparsato
rigorosamente e trasferito soltanto come dato di editing.

Il Workspace usa un Adapter sottile: mantiene ruoli model/knowledge,
versioni, rifiuto dei CR isolati nel Markdown, soppressione delle occorrenze
semantiche per un documento incompleto e conversione LSP. `rdf_source` nel
record locale conserva il contributo originale; non attraversa il protocollo
dei worker. La materializzazione dei grafi del Workspace usa la funzione
comune, dopo aver verificato il ruolo e la completezza dei documenti.
Lo Structure Validator usa `inspect_fence` soltanto per i fatti strutturali
condivisi, applicando le proprie regole e classificazioni.

| Requisiti | Verifiche permanenti |
|---|---|
| RDF-01 | test_existing_markdown, test_raw_markdown_and_ttl, test_shape_policy |
| RDF-02 | test_duplicate_triples_and_exact_spans, test_independent_scopes, test_complex_provenance |
| RDF-03 | test_adapter_fallback, test_incomplete, test_empty_exception_still_incomplete; regressioni Workspace |
| RDF-04 | test_immutable_and_graph_copy |
| RDF-05 | test_invalid_inputs, test_existing_markdown |

Non sono responsabilità di questo package l'indicizzazione di progetto, la
selezione di documenti, la classificazione diagnostica, la provenienza
documentale delle viste o la visualizzazione.

## Query Service ed Export Service

`query.py` e `export.py` sono due Adapter indipendenti di RDFLib,
esposti dalla medesima Facade `ddta_rdf`. Entrambi ricevono triple, non percorsi, documenti o indici.
L’export può ricevere anche i binding effettivi delle regioni acquisiti. `query.py` prepara la query
mediante RDFLib e visita ricorsivamente l'algebra tradotta con una
lista esplicita di operatori locali supportati. Non analizza il testo
con regex per riconoscere parole riservate. La qualificazione delle
versioni RDFLib deve mantenere le verifiche di questo confine; un
operatore sconosciuto viene rifiutato. Il risultato CONSTRUCT viene
confrontato con le asserzioni di ingresso prima di pubblicarlo.
La provenienza di una tripla già asserita non è una dimostrazione
della derivazione dei binding SPARQL.

`export.py` materializza una copia indipendente, usa il serializzatore
Turtle standard e riparsa soltanto il testo appena generato in memoria.
Il confronto per isomorfismo evita di confondere i nomi dei blank node
con il loro significato. Un'alterazione lessicale di un termine RDF
può impedire l'esportazione; non viene sostituita silenziosamente.
La serializzazione non è un formato canonico di scambio stabile tra versioni RDFLib. Le API non assumono
responsabilità di scrittura su disco, rendering o gestione delle risorse.

Le verifiche RDF-Q01–03 e RDF-E01–02 sono in
`ddta_rdf/tests/test_query_export.py`, comprendendo query locali, rifiuto
prima della valutazione, risultati vuoti, nuovi termini e triple
sintetizzate, esportazione con blank node, datatype, lingua e Unicode,
e serializzazioni non equivalenti.

## DOC-05C — RDF-E03

Il parser usa grafi regionali senza namespace preinstallati; il fallback
ordinario ha lo stesso comportamento. Il contributo chiuso e valido
conserva `namespace_bindings` come tupla ordinata di coppie prefisso/IRI
effettivi. Non rappresenta la storia delle direttive e non serve alla
risoluzione delle triple già acquisite. Nessun binding da regioni invalide
o aperte. `serialize_turtle` riceve opzionalmente questi binding; ordina
le coppie, usa un alias per namespace e in caso di collisione assegna
suffissi numerici senza occupare alias esplicitamente offerti. Canonicalizza
i blank node soltanto nel grafo distaccato con RDFLib; inserisce le triple
in ordine stabile e delega la resa al serializzatore standard. Resta
obbligatorio l'isomorfismo rispetto alle triple originali. La forma
letterale esatta del sorgente non è un contratto di esportazione.
I test RDF-E03 sono in test_acquisition.py e test_query_export.py.
