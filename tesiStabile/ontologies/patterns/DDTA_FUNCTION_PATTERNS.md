# DDTA — Pattern funzionali generici

**Stato:** proposta editoriale R1, non ontologia normativa. Le query storiche sono SPARQL nativo; in questa prova non si utilizza il motore generico R6. I campi della scheda sono una convenzione candidata.

**Evoluzione R6:** questa scheda conserva la prova SPARQL manuale. La [guida generale candidata](DDTA_PATTERNS.md) definisce TTL generici, metadati YAML, compilazione automatica e risultati strutturati; il prototipo R6 è disponibile per il nuovo esperimento di trasmissione. Le prove manuali storiche qui sotto non sono state migrate.

## 1. Scopo e meccanismo

Un pattern cerca una struttura descritta usando identità e proprietà del nucleo fondante. Il risultato è un insieme di binding, non un nuovo fatto RDF. Si può applicare sul grafo dichiarato oppure su un grafo con inferenze esplicitamente selezionate: i due risultati vanno distinti. Un pattern non è una validazione di completezza né una valutazione automatica di sicurezza.

## 2. PAT-FUN-01 — Due trasformazioni con continuità informativa

| Campo | Specifica |
|---|---|
| Identificativo candidato | PAT-FUN-01 |
| Obiettivo | Riconoscere due funzioni distinte che documentano due trasformazioni consecutive dello stesso elemento intermedio |
| Dipendenze | CORE; nessun vocabolario specialistico necessario |
| Grafo | Progetto RDF; tipi e proprietà espliciti, nessuna inferenza richiesta per il caso di prova |
| Variabili | `forward`, `reverse` (nomi convenzionali: prima e seconda funzione), `source`, `intermediate`, `result` |
| Risultato | Una riga per configurazione distinta |
| Limiti | Elementi diretti di contratto; nessuna semantica di ordine di esecuzione, inversione, trasferimento via store o equivalenza dei valori |

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
SELECT DISTINCT ?forward ?reverse ?source ?intermediate ?result
WHERE {
  ?forward a ddta:Function ;
    ddta:hasInputContract/ddta:hasContractElement ?source ;
    ddta:hasOutputContract/ddta:hasContractElement ?intermediate .
  ?reverse a ddta:Function ;
    ddta:hasInputContract/ddta:hasContractElement ?intermediate ;
    ddta:hasOutputContract/ddta:hasContractElement ?result .
  ?intermediate ddta:isDerivedFrom ?source .
  ?result ddta:isDerivedFrom ?intermediate .
  FILTER (?forward != ?reverse)
}
ORDER BY ?forward ?reverse ?source ?intermediate ?result
```

[Query eseguibile](PAT_FUN_01.rq). Il caso di prova è [EXPERIMENT_INVERSE_FUNCTION_TYPES.ttl](../../examples/cryptography/EXPERIMENT_INVERSE_FUNCTION_TYPES.ttl). Pur utilizzando caratterizzazioni crittografiche, la query generica non le esamina. Risultato atteso: EncryptA, DecryptA, MessageA, MessageA1, MessageA2 (IRI del namespace `https://example.org/ddta/inverse-experiment#`). EncryptB non appare perché non condivide l'elemento intermedio documentato con DecryptA. Se si rimuove la provenienza `MessageA2 isDerivedFrom MessageA1` in una copia, il risultato diventa vuoto. Questo esempio negativo non prova l'assenza del flusso reale.

## 3. Riutilizzo da parte di un dominio specialistico

Una specializzazione può imporre ulteriori condizioni sulle stesse variabili. [PAT-CRYPTO-01](../cryptography/DDTA_CRYPTOGRAPHY_PATTERNS.md) aggiunge il legame tra le tipologie funzionali inverse e restringe il risultato a cifratura e decifratura o loro specializzazioni. La composizione in questa prima prova è esplicita nella query SPARQL completa; nessun import automatico di query, nessuna sintassi YAML per pattern. Il futuro motore dovrà conservare le identità delle variabili e distinguere mancata corrispondenza, incompletezza e risultato non risolto.

## 4. Creare un nuovo pattern

Scrivere una scheda analoga, individuando le triple necessarie, esplicitando i moduli richiesti e i binding di uscita. Costruire un caso positivo e uno negativo che differiscano per una condizione significativa. Eseguire la query e confrontare l'insieme dei binding attesi; dichiarare la politica di inferenza. Per comporre più strutture, identificare le variabili condivise e usare join SPARQL espliciti. Non trasformare il pattern in un vincolo obbligatorio a meno che tale obbligo sia definito separatamente e approvato. Una categoria di pattern relativa a PROCESS o DATA segue lo stesso procedimento, con dipendenze e semantica pertinenti.
