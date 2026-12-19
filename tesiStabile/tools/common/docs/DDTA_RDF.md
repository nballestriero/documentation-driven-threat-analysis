# DDTA — RDF Service

Il servizio acquisisce dichiarazioni Turtle autonome o incorporate in Markdown,
senza interpretare la semantica delle ontologie, le regole documentali o il
profilo del progetto. Il chiamante seleziona le sorgenti. Non si caricano
ontologie remote, non si applicano inferenze e non si scrivono documenti.

| ID | Requisito |
|---|---|
| RDF-01 | Acquisire testo originale in memoria; riutilizzare uno snapshot Markdown fornito. Selezionare fence con info esatta `turtle`, non annidati e a colonna zero. Conservare regioni non chiuse come incomplete; esporre i fatti di forma separatamente dalla conformità documentale. |
| RDF-02 | Analizzare ciascun blocco con contesto Turtle indipendente, IRI base della sorgente originale e blank node distinti. Conservare tutte le regioni contributrici, anche per triple duplicate o prive di coordinate puntuali. |
| RDF-03 | Distinguere errori sintattici, errori di localizzazione e contributi destinati esclusivamente all'editing. Una sorgente incompleta non fornisce un grafo semantico completo né la relativa interrogazione delle provenienze. |
| RDF-04 | Restituire snapshot immutabili e grafi indipendenti; nessuna modifica alle sorgenti. |
| RDF-05 | Conservare percorso assoluto, testo e snapshot Markdown originale. Rifiutare formati non supportati e snapshot incoerenti. L'identità opaca del Markdown appartiene al chiamante: la corrispondenza tra percorso logico del progetto e percorso assoluto è responsabilità del suo indice. |

L'acquisizione non certifica la completezza del progetto o la conformità
documentale. Un documento senza fence semantici è una sorgente RDF vuota.
Un documento può contenere RDF valido e violare comunque il contratto
documentale. Le decisioni sul perimetro di composizione appartengono ai
consumatori.

Le coordinate sono offset Python sul testo originale; ciascuna regione
identifica un intervallo contiguo. Gli intervalli puntuali vengono esposti
solo se verificabili durante il parsing. Le costruzioni RDF complesse possono
fornire solamente l'intervallo della regione. La sintassi Turtle è delegata
a RDFLib; non esiste un secondo parser DDTA.

Vedere [uso](DDTA_RDF_USAGE.md) e [interni](DDTA_RDF_INTERNALS.md).

## Selezione RDF ed esportazione

| ID | Requisito |
|---|---|
| RDF-Q01 | Eseguire esclusivamente query CONSTRUCT locali su un insieme esplicito di triple, mediante il parser e il motore SPARQL di RDFLib. Rifiutare dataset esterni, federazione, grafi nominati, funzioni personalizzate e operatori non supportati prima della valutazione. |
| RDF-Q02 | Restituire uno snapshot immutabile contenente esclusivamente triple già asserite nell'ingresso, oppure rifiutare l'intero risultato. Un risultato vuoto è valido; nessuna inferenza, espansione implicita o fallback. |
| RDF-Q03 | Separare gli errori di sintassi, capacità non supportate e valutazione dalla selezione riuscita; non modificare l'ingresso. |
| RDF-E01 | Serializzare un insieme esplicito di triple in Turtle autonomo, senza leggere o scrivere file, montare ontologie o generare grafici. |
| RDF-E02 | Verificare che il Turtle prodotto rappresenti un grafo isomorfo all'ingresso; rifiutare esportazioni non equivalenti. Non garantire identità dei byte tra versioni RDFLib. |
| RDF-E03 | Per DOC-05C conservare i binding effettivi delle regioni chiuse e valide; accettare tali metadati in esportazione, risolvere collisioni indipendentemente dall’ordine di ingresso e produrre Turtle raggruppato e stabile nel runtime RDFLib qualificato, senza alterare identità e provenienze delle asserzioni di ingresso. |

Il profilo SPARQL supporta pattern di triple e percorsi, JOIN, OPTIONAL,
UNION, MINUS, VALUES, filtri ed espressioni locali selezionate, proiezione,
limiti e ordinamento riconosciuti dall'adattatore. Non è un endpoint SPARQL
generale: SELECT/ASK/DESCRIBE/UPDATE, SERVICE, FROM, FROM NAMED, GRAPH,
EXISTS, aggregazioni e funzioni non ammesse sono rifiutati. Non costituisce
una sandbox di esecuzione per input non fidati; non impone quote di
tempo o memoria e presuppone un runtime RDFLib fidato.
