# DDTA — Markdown Service

## 1. Finalità e confini

Il servizio acquisisce la struttura sintattica di un documento Markdown e restituisce una rappresentazione immutabile, interrogabile e indipendente dal parser. Il chiamante può condividere il risultato per una stessa versione del testo. Il servizio non gestisce cache, buffer, filesystem watcher, semantica YAML/RDF, regole documentali, diagnostiche o aggregazioni di progetto. Utilizza CommonMark attraverso markdown-it-py; non implementa un parser alternativo.

## 2. Modello pubblico

`MarkdownDocument` conserva il testo originale, l'eventuale identificazione della sorgente e collezioni ordinate immutabili di `Heading`, `Section`, `FencedBlock` e `ListItem`. Le intestazioni conservano livello, titolo e intervallo. Le sezioni sono delimitate dalla successiva intestazione di livello uguale o superiore nello stesso contesto strutturale, oppure dalla fine del contesto. Il contenuto diretto precede la prima sottosezione; quello completo comprende le sottosezioni. Le liste conservano ordine, annidamento, tipo e numero quando applicabile. Le intestazioni e gli elementi annidati conservano il contesto, senza essere confusi con elementi al livello principale.

Un fence conserva info string (`raw_info`, originale del parser prima del trim, e `info`, senza spazi esterni), linguaggio, delimitatore, stato di chiusura, contesto, testo interpretato e intervalli di blocco, apertura, contenuto e chiusura (assente se non chiuso). L'originale si estrae dal sorgente. Nessun identificatore DDTA è speciale per questo servizio. Un fence illustrato dentro un altro fence non è un elemento autonomo.

## 3. Localizzazione

`SourceSpan` usa offset Python in code point Unicode, zero-based, inizio incluso e fine esclusa, riferiti a un testo preciso. Non usa byte o coordinate UTF-16. `SourceMap` collega offset del contenuto interpretato al sorgente originale, anche in presenza di indentazione, annidamento e CRLF. Le posizioni sintetiche senza corrispondenza esatta non ricevono coordinate inventate. Una posizione fuori dominio è un errore. L'originale resta intatto. La conversione LSP è esterna. La mappa opera sugli offset Unicode del contenuto interpretato di ogni fence. `to_source(offset)` restituisce l'inizio del carattere sorgente corrispondente; a fine input restituisce la fine dell'intervallo del contenuto fisico, anche per blocchi vuoti o non chiusi. `to_source_span(span)` restituisce l'intervallo sorgente minimo che contiene tutti i caratteri selezionati: può includere prefissi strutturali o indentazioni intermedie rimossi dal parser. Non rappresenta una selezione discontinua. Per un intervallo vuoto usa la conversione del punto. Una posizione sintetica, o un intervallo che comprende caratteri sintetici, restituisce `None`; non viene approssimata la posizione. Una terminazione CRLF normalizzata in LF corrisponde all'intero intervallo originale di due caratteri. CR e il carattere nullo sostituito dal parser conservano la corrispondenza con il carattere originale. Le posizioni fuori dominio sono rifiutate. La mappa è legata allo snapshot e non può essere usata per localizzare una versione diversa del testo.

## 4. Requisiti e verifiche funzionali

Gli identificativi V sono locali al requisito; i riferimenti dei test assumono la forma `MD-Fxx:Vnn` o `MD-LOC-xx:Vnn`. I casi operano sulle API pubbliche e sugli output osservabili, non sui token del parser. Le fixture sono sorgenti di prova, non aspettative prodotte dall'algoritmo sotto test.

| Requisito | Verification | Risultato osservabile |
|---|---|---|
| MD-F01 | V01 | Il file UTF-8 è acquisito senza conversione delle terminazioni di riga. |
| MD-F02 | V01 | Il testo in memoria è acquisito senza accesso al filesystem. |
| MD-F03 | V01 | File e buffer con testo uguale restituiscono struttura e contenuti equivalenti, salvo identità sorgente. |
| MD-F04 | V01 | Livelli, titoli, ordine e sezioni sono riconosciuti; titoli ripetuti non vengono eliminati. |
| MD-F04 | V02 | Titoli apparenti dentro fence non diventano intestazioni. |
| MD-F05 | V01 | La ricerca per info string e linguaggio seleziona i fence corretti nell'ordine sorgente. |
| MD-F05 | V02 | Backtick, tilde e fence illustrativi sono distinti secondo CommonMark. |
| MD-F05 | V03 | La stringa informativa del parser prima del trim e quella normalizzata sono entrambe conservate. |
| MD-F06 | V01 | Le quattro combinazioni di inclusione intestazione/sottosezioni restituiscono gli intervalli originali attesi. |
| MD-F07 | V01 | Il testo originale e gli estratti conservano formattazione e terminazioni. |
| MD-F08 | V01 | Gli intervalli degli elementi identificano esattamente il testo originale. |
| MD-F09 | V01 | La mappa converte posizioni relative anche quando il contenuto è normalizzato. |
| MD-F10 | V01 | Un fence aperto è acquisito e identificato come non chiuso. |
| MD-F10 | V02 | Documento vuoto e documento senza fence sono acquisibili. |
| MD-F11 | V01 | Documento, elementi e collezioni pubbliche non sono modificabili. |
| MD-F12 | V01 | Liste ordinate e non ordinate, elementi e annidamento sono riconosciuti. |
| MD-F13 | V01 | CLI e API restituiscono contenuti equivalenti per le stesse selezioni. |
| MD-LOC-01 | V01 | Uno span valido estrae esattamente la sottostringa attesa; span invalidi sono rifiutati. |
| MD-LOC-02 | V01 | Gli intervalli delle intestazioni individuano il testo originale. |
| MD-LOC-03 | V01 | Gli intervalli diretti e completi delle sezioni corrispondono al sorgente. |
| MD-LOC-04 | V01 | Apertura, contenuto e chiusura dei fence sono distinti. |
| MD-LOC-05 | V01 | Una posizione relativa non normalizzata si riconduce al carattere sorgente. |
| MD-LOC-06 | V01 | LF e CRLF conservano offset corretti; la normalizzazione non altera l'originale. |
| MD-LOC-07 | V01 | Unicode non-BMP e accenti mantengono offset Python corretti. |
| MD-LOC-08 | V01 | Fence indentati e annidati conservano contesto e corrispondenza delle posizioni. |
| MD-LOC-09 | V01 | Il blocco incompleto non possiede un delimitatore finale fittizio. |
| MD-LOC-10 | V01 | Posizioni sintetiche sono distinguibili da posizioni esatte; quelle fuori dominio sono rifiutate. |

## 5. Vincoli architetturali e qualità

Facade, Adapter e Immutable Snapshot separano l'API dal parser; nessun albero sintattico duplicato, cache o integrazione LSP autonoma. Applicare PEP 8/257/484, docstring Google con riferimenti ai requisiti e test funzionali durevoli. I consumatori conservano le proprie politiche: ad esempio l'attuale workspace accetta soltanto fence Turtle top-level a colonna zero. L'acquisizione generica di un fence annidato non implica la sua ammissibilità semantica. La migrazione conserva i comportamenti verificati; nessuna implementazione parallela definitiva.

## 6. Interfaccia terminale

La CLI è di sola lettura e usa le API pubbliche. Supporta ispezione, selezione dei fence ed estrazione di una sezione. L'estrazione conserva il contenuto scelto senza aggiungere caratteri; una selezione ambigua deve essere esplicitamente risolta, non scelta arbitrariamente. Le viste di ispezione sono destinate alla lettura umana; per integrazioni software si utilizza l'API Python. Il servizio non esegue validazioni semantiche.
