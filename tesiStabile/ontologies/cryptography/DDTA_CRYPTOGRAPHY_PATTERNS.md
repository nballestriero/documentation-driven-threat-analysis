# DDTA — CRYPTOGRAPHY: pattern e analisi

**Stato:** proposta editoriale R1. Un caso di utilizzo riproducibile di SPARQL; non introduce assiomi o un motore generale di pattern. La query specialistica riprende la query non normativa CORE §18.3 e aggiunge due condizioni di dominio per restringere il riconoscimento a cifratura e decifratura.

**Evoluzione R6:** questa scheda conserva la prova SPARQL manuale. La [guida generale candidata](../patterns/DDTA_PATTERNS.md) definisce TTL generici, metadati YAML, compilazione automatica e risultati strutturati; il prototipo R6 è disponibile per il nuovo esperimento di trasmissione. Le prove manuali storiche qui sotto non sono state migrate.

## 1. PAT-CRYPTO-01 — Associazione inversa candidata

| Campo | Specifica |
|---|---|
| Identificativo candidato | PAT-CRYPTO-01 |
| Obiettivo | Riconoscere una coppia candidata di funzioni con tipologie inverse e continuità informativa documentata |
| Dipendenze | CORE e CRYPTOGRAPHY; la query usa le tipologie specialistiche Encryption e Decryption |
| Pattern riutilizzato | PAT-FUN-01 |
| Composizione | Stessi binding `forward`, `reverse`, `source`, `intermediate`, `result`; aggiunta di `t1`, `t2` e relazione inversa |
| Grafo | Progetto e vocabolari generati; la prova non richiede materializzazione OWL |
| Interpretazione | Candidati documentali di cifratura e decifratura, non prova dell'effettiva inversione o correttezza crittografica |

```sparql
PREFIX crypto: <https://w3id.org/ddta/cryptography#>
PREFIX ddta: <https://w3id.org/ddta/core#>
SELECT DISTINCT ?forward ?reverse ?source ?intermediate ?result
WHERE {
  ?forward a ddta:Function ; ddta:hasFunctionType ?t1 ;
           ddta:hasInputContract/ddta:hasContractElement ?source ;
           ddta:hasOutputContract/ddta:hasContractElement ?intermediate .
  ?reverse a ddta:Function ; ddta:hasFunctionType ?t2 ;
           ddta:hasInputContract/ddta:hasContractElement ?intermediate ;
           ddta:hasOutputContract/ddta:hasContractElement ?result .
  ?t2 (ddta:isInverseFunctionOf|^ddta:isInverseFunctionOf) ?t1 .
  ?t1 ddta:specializesFunctionType* crypto:Encryption .
  ?t2 ddta:specializesFunctionType* crypto:Decryption .
  ?intermediate ddta:isDerivedFrom ?source .
  ?result ddta:isDerivedFrom ?intermediate .
  FILTER (?forward != ?reverse)
}
ORDER BY ?forward ?reverse ?source ?intermediate ?result
```

[Query eseguibile](PAT_CRYPTO_01.rq). La struttura di base è quella di PAT-FUN-01; le condizioni aggiuntive richiedono le caratterizzazioni funzionali e la relazione `isInverseFunctionOf` fra i tipi in una delle due direzioni, oltre ai due filtri di dominio. La composizione è scritta direttamente in SPARQL. Non c'è un importatore automatico di pattern. Le ultime due condizioni limitano le tipologie a Encryption e Decryption o loro specializzazioni. Il percorso a zero o più archi ammette il tipo stesso. La query originaria del CORE §18.3, senza questi due filtri, è invece generica e può riconoscere associazioni inverse in altri domini. Il motore SPARQL non contiene logica specifica per la crittografia: la specializzazione risiede nella query.

## 2. Prove riproducibili

Generare CORE e CRYPTOGRAPHY secondo il documento principale. Dalla radice `tesiStabile`, con l'output in `$env:TEMP/DDTA_CRYPTO_REVIEW`, eseguire il piccolo script didattico Python (non un nuovo tool di produzione):

```powershell
python .\examples\cryptography\REVIEW_RUN_PATTERNS.py --knowledge "$env:TEMP\DDTA_CRYPTO_REVIEW\core.ttl" "$env:TEMP\DDTA_CRYPTO_REVIEW\cryptography.ttl"
```

Lo script usa RDFLib, esegue entrambe le query, verifica l'unica riga attesa e prova due varianti in memoria: rimozione della provenienza (nessun match per entrambe) e rimozione della dichiarazione di tipo inverso (il pattern generico rimane riconosciuto, quello specialistico no). I file sorgente non vengono modificati. La variante negativa dimostra la differenza tra la struttura generica e l'ulteriore conoscenza specialistica, non l'inesistenza di un comportamento reale.

## 3. Distinzione dalla regola di analisi

Dopo il riconoscimento si potrebbe valutare la compatibilità dei parametri o la presenza di evidenze di autenticazione, a seconda del caso. Queste regole non sono qui formalizzate. `isInverseFunctionOf` non attesta che una particolare decifratura recuperi il messaggio; `isDerivedFrom` non ripristina automaticamente le caratterizzazioni originarie; l'identità RDF condivisa è un fatto documentale, non una prova dell'uguaglianza dei valori a runtime. Eventuali osservazioni di sicurezza richiedono un criterio documentato e ulteriori evidenze.

## 4. Estensioni future

Un pattern di protocollo potrebbe combinare comunicazioni, trasformazioni, passi operativi e memorizzazione attraverso CORE, PROCESS e DATA. Diffie-Hellman è un esempio concettuale nel CORE §20.6, non un pattern di protocollo completo già implementato. La metodologia resta la medesima: definire struttura e variabili, legare esplicitamente le identità condivise, specificare i grafi e la politica di inferenza, testare casi positivi e negativi, separare il riconoscimento dalla verifica di sicurezza. Non è stato deciso un formalismo generale dei pattern operativi o dei processi di riferimento.


## PAT-CRYPTO-TRANSMISSION-01 — Trasmissione cifrata

Specializzazione additiva: caratterizza le due trasformazioni e i tre contenuti. Non dimostra sicurezza, compatibilità delle chiavi o esclusività della cifratura.

```yaml ddta-pattern
record: pattern
id: PAT-CRYPTO-TRANSMISSION-01
iri: https://w3id.org/ddta/patterns#PAT-CRYPTO-TRANSMISSION-01
module: cryptography
category: communication
status: proposed
extends: PAT-COMM-01
requires: [core, cryptography]
definition:
  format: turtle
  file: patterns/PAT_CRYPTO_TRANSMISSION_01.ttl
inference: none
```

### Lettura del nuovo pattern

Il delta aggiunge cinque triple e riutilizza le IRI di ruolo del genitore. Il motore genera un TTL di 45 triple (40 ereditate, 5 aggiunte). Non duplichiamo la query CORE. Il profilo `rdfs-chain` può riconoscere una cifratura caratterizzata direttamente come SymmetricEncryption tramite la catena di proprietà dichiarata nel CORE. La caratterizzazione Ciphertext del contenuto intermedio è esplicita, non derivata dalla sola tipologia della funzione.

- [TTL delta specialistico](patterns/PAT_CRYPTO_TRANSMISSION_01.ttl)
- [TTL risolto](../../examples/patterns/transmission/generated/runs/03_ENCRYPTED/none/PAT-CRYPTO-TRANSMISSION-01/resolved.ttl)
- [SPARQL generato](../../examples/patterns/transmission/generated/runs/03_ENCRYPTED/none/PAT-CRYPTO-TRANSMISSION-01/query.rq)
- [Mermaid generato dal visualization-tool](../../examples/patterns/transmission/generated/graphs/PAT-CRYPTO-TRANSMISSION-01/05_graph.md)
- [JSON con evidenza inferita](../../examples/patterns/transmission/generated/runs/04_INFERRED/rdfs-chain/PAT-CRYPTO-TRANSMISSION-01/result.json)

I sei casi di prova sono descritti nell'[esperimento completo](../../examples/patterns/transmission/README.md). Il pattern riconosce il percorso cifrato dichiarato e non esclude un percorso aggiuntivo in chiaro. La completezza dei contratti (in particolare la chiave) va valutata separatamente: il delta opzionale KEYS_EXTENSION.ttl completa il caso simmetrico al livello del contratto di cifratura di riferimento, senza cambiare il pattern. Non dimostra compatibilità o distribuzione reale delle chiavi né sicurezza.
