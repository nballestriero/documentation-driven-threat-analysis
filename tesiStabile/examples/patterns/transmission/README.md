# Esempio — trasmissione generica e cifrata

## 1. Pattern e specializzazione

Leggere [PAT-COMM-01](../../../ontologies/patterns/DDTA_COMMUNICATION_PATTERNS.md), quindi [PAT-CRYPTO-TRANSMISSION-01](../../../ontologies/cryptography/DDTA_CRYPTOGRAPHY_PATTERNS.md). Il primo richiede quattro funzioni distinte, contratti, contenuto intermedio condiviso, provenienza informativa e canale con estremità Resource. Il secondo aggiunge solo cinque triple: cifratura e decifratura, Plaintext prima e dopo, Ciphertext sul percorso. Le funzioni e i contenuti restano i medesimi ruoli generici. Questi sono pattern di un percorso documentato, non progetti di sistema completi e non una specifica di sicurezza.

## 2. Casi e risultati realmente ottenuti

| Caso | TTL | CORE senza/con inferenza | CRYPTO senza/con inferenza | Interpretazione |
|---|---|---:|---:|---|
| 01 | [Generico](01_GENERIC.ttl) | 1/1 | 0/0 | Nessuna tipologia specialistica dichiarata |
| 02 | [In chiaro](02_PLAINTEXT.ttl) | 1/1 | 0/0 | Il contenuto intermedio è Plaintext |
| 03 | [Cifrato](03_ENCRYPTED.ttl) | 1/1 | 1/1 | Tipologie richieste dichiarate direttamente |
| 04 | [Inferito](04_INFERRED.ttl) | 1/1 | 0/1 | SymmetricEncryption implica Encryption con il profilo limitato |
| 05 | [Incompleto](05_BROKEN.ttl) | 0/0 | 0/0 | Manca una relazione di derivazione richiesta |
| 06 | [Misto](06_MIXED.ttl) | 1/1 | 1/1 | Sullo stesso canale è anche documentato un elemento Plaintext |

Il caso 06 mostra perché non dobbiamo interpretare il match specialistico come garanzia che tutto il traffico sia cifrato. Il caso 05 non dimostra l'inesistenza del percorso nel sistema reale. Le sei documentazioni isolate sono alternative sperimentali, non file da unire in un singolo progetto.

## 3. Grafici generati

I Mermaid sono stati generati dal DDTA visualization-tool secondo DDTA_CORE_VISUALIZATION.md, senza modifiche manuali. Aprire i file `.md` in VS Code e utilizzare il preview Mermaid. Ogni cartella contiene i due formati finali del diagramma (`.mmd` e `.md`), con icone incorporate. I file intermedi, le copie delle icone e le diagnostiche si rigenerano nella directory di output esterna al framework. La ripetizione del contenuto intermedio nei contratti è grafica: l'IRI RDF resta unico.

| Pattern o caso | Mermaid |
|---|---|
| CORE risolto | [Grafico](generated/graphs/PAT-COMM-01/05_graph.md) |
| CRYPTOGRAPHY risolto | [Grafico](generated/graphs/PAT-CRYPTO-TRANSMISSION-01/05_graph.md) |
| 01 | [Grafico](generated/graphs/01_GENERIC/05_graph.md) |
| 02 | [Grafico](generated/graphs/02_PLAINTEXT/05_graph.md) |
| 03 | [Grafico](generated/graphs/03_ENCRYPTED/05_graph.md) |
| 04 | [Grafico](generated/graphs/04_INFERRED/05_graph.md) |
| 05 | [Grafico](generated/graphs/05_BROKEN/05_graph.md) |
| 06 | [Grafico](generated/graphs/06_MIXED/05_graph.md) |

La visualizzazione dei casi usa il grafo dichiarato: il caso 04 mostra SymmetricEncryption, mentre il JSON di riconoscimento con inferenza può usare Encryption. I grafici non sono stati verificati visivamente in VS Code.

## 4. Dal TTL al JSON: caso 04

- [TTL risolto del pattern](generated/runs/04_INFERRED/rdfs-chain/PAT-CRYPTO-TRANSMISSION-01/resolved.ttl)
- [SPARQL generato](generated/runs/04_INFERRED/rdfs-chain/PAT-CRYPTO-TRANSMISSION-01/query.rq)
- [JSON senza inferenze](generated/runs/04_INFERRED/none/PAT-CRYPTO-TRANSMISSION-01/result.json)
- [JSON con inferenze](generated/runs/04_INFERRED/rdfs-chain/PAT-CRYPTO-TRANSMISSION-01/result.json)

Il risultato con inferenza contiene 18 binding e 45 evidenze. La corrispondenza del ruolo FunA è PrepareMessage. L'unica evidenza inferita richiesta da questo pattern è:

```json
{
  "subject": "https://example.org/ddta/transmission#PrepareMessage",
  "predicate": "https://w3id.org/ddta/core#hasFunctionType",
  "object": {
    "termType": "NamedNode",
    "value": "https://w3id.org/ddta/cryptography#Encryption"
  },
  "origin": "inferred"
}
```

Il JSON non attribuisce una riga di sorgente alla tripla inferita; il servizio condiviso localizza soltanto le evidenze dichiarate, non la tripla inferita. Il match positivo non costituisce una diagnostica. I report JSON sono nella cartella `generated/runs`, organizzata per caso, profilo e pattern. Le copie identiche di TTL risolti e query sono conservate soltanto nei percorsi collegati dalla documentazione e nel caso supplementare; il comando di riproduzione rigenera tutti gli output. [Riepilogo](generated/summary.json).

## 5. Riconoscimento e contratti: la chiave

Il percorso cifrato è riconoscibile anche se non sono documentati tutti gli elementi attesi dal contratto di cifratura. Per mostrare come si completa la specifica del caso simmetrico al livello del contratto, aggiungere [KEYS_EXTENSION.ttl](KEYS_EXTENSION.ttl) a 04_INFERRED.ttl: una chiave logica SymmetricKey condivisa fra gli input e cardinalità dichiarate. I file base e il delta vanno caricati insieme solo in questa prova opzionale. Non si introduce la chiave nel pattern del percorso, perché la completezza del contratto è una verifica indipendente.

Nel test supplementare il pattern ha ancora un match ([JSON](generated/keys_extension/result.json)) e il comparatore della funzione PrepareMessage non ha emesso diagnostiche ([JSON](generated/keys_extension/contract_comparison.json)). Questo non dimostra la distribuzione o disponibilità effettiva della chiave, la correttezza della decifratura o la sicurezza. Non è stato svolto un controllo SHACL completo.

## 6. Riproduzione e verifica

Dalla radice tesiStabile, con i requisiti installati (vedere [README del tool](../../../tools/pattern-tool/README.md)):

```powershell
$out = Join-Path $env:TEMP ('DDTA_PATTERN_' + [Guid]::NewGuid().ToString('N'))
python .\examples\patterns\transmission\run_demo.py --out-dir $out
Get-Content "$out\summary.json" -Raw
code -r "$out\graphs\PAT-COMM-01\05_graph.md"
code -r "$out\graphs\PAT-CRYPTO-TRANSMISSION-01\05_graph.md"
```

La prova supplementare è riproducibile con questi comandi:

```powershell
$case = '.\examples\patterns\transmission'
python .\tools\pattern-tool\pattern_engine.py `
  --catalog .\ontologies\patterns .\ontologies\cryptography `
  --pattern PAT-CRYPTO-TRANSMISSION-01 `
  --project "$case\04_INFERRED.ttl" "$case\KEYS_EXTENSION.ttl" `
  --knowledge "$out\knowledge\core.ttl" "$out\knowledge\cryptography.ttl" `
  --module core --module cryptography --experimental --inference rdfs-chain `
  --out-dir "$out\keys_extension"
python .\tools\ontology-tool\compare_reference_contracts.py `
  --project "$case\04_INFERRED.ttl" "$case\KEYS_EXTENSION.ttl" `
  --knowledge "$out\knowledge\core.ttl" "$out\knowledge\cryptography.ttl" `
  --function 'https://example.org/ddta/transmission#PrepareMessage' --mode explore
```

I 24 report dei sei casi e il report supplementare sono verificati rispetto allo schema JSON corrente (0.2) dalla suite Pattern Tool. La riproduzione genera 72 file TTL/SPARQL/JSON per i sei casi, oltre a otto grafici e alle relative diagnostiche. Le informazioni sulle identità condivise sono conservate. La prova di aggiunta di un nuovo pattern senza modifiche Python è compresa nei test del tool. I risultati sono di un prototipo, non misure di scalabilità o una certificazione di sicurezza.
