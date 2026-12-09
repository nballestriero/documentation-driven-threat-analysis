# DDTA Pattern Engine — prototipo 0.1 (R6)

Motore generico per pattern RDF positivi. Legge schede `yaml ddta-pattern` nei cataloghi Markdown selezionati; non contiene un elenco di pattern né regole di crittografia. Il vocabolario OWL è prodotto dall'ontology-tool. La [specifica generale](../../ontologies/patterns/DDTA_PATTERNS.md) descrive semantica e limiti. Questa è una revisione sperimentale, non una release approvata.

## Avvio (PowerShell, dalla radice tesiStabile estratta)

```powershell
python -m pip install -r .\tools\pattern-tool\requirements.txt
python -m unittest discover -s .\tools\pattern-tool\tests -v
$out = Join-Path $env:TEMP "DDTA_PATTERN_R6"
python .\examples\patterns\transmission\run_demo.py --out-dir $out
```

Il demo genera CORE+CRYPTOGRAPHY, esegue sei casi con due pattern e due profili, verifica i conteggi e la specializzazione e invoca il visualization-tool. Usare `--skip-render` se si desidera solo il riconoscimento. Tutti gli output vanno fuori dalla cartella sorgente. I requisiti del renderer e dell'ontology-tool (rdflib, PyYAML, MarkdownIt) sono inclusi. È stato testato con Python 3.13, RDFLib 7.5.0 su Linux; i comandi Windows non sono stati eseguiti in questo ambiente.

### Una singola analisi

Dopo il demo (oppure generare prima i due vocabolari con l'ontology-tool):

```powershell
$one = Join-Path $out "single"
python .\tools\pattern-tool\pattern_engine.py `
    --catalog .\ontologies\patterns .\ontologies\cryptography `
    --pattern PAT-CRYPTO-TRANSMISSION-01 `
    --project .\examples\patterns\transmission\04_INFERRED.ttl `
    --knowledge "$out\knowledge\core.ttl" "$out\knowledge\cryptography.ttl" `
    --module core --module cryptography `
    --experimental --inference rdfs-chain --out-dir $one
$r = Get-Content "$one\result.json" -Raw | ConvertFrom-Json
$r.matchCount
$r.matches[0].bindings
$r.matches[0].evidence | Where-Object origin -eq 'inferred'
code -r "$one\query.rq"
```

Risultato atteso: una occorrenza. Togliendo `--inference rdfs-chain` si usa il profilo `none` della scheda e il conteggio è zero. `--module` dichiara i moduli forniti, non scopre autonomamente il loro IRI; i termini del pattern sono verificati nel grafo OWL. `--experimental` è obbligatorio per i pattern proposed, anche ereditati. `--catalog` accetta file o directory; la scoperta è ricorsiva nei soli percorsi selezionati. Un errore restituisce JSON con `status` differente da executed e exit code 1. Nessuna corrispondenza è un'esecuzione riuscita con exit code 0. I file `resolved.ttl`, `query.rq` e `result.json` sono scritti soltanto se indicato `--out-dir`. Non riutilizzare i file di output di un'esecuzione fallita come risultati correnti.

## API e formato

`discover(paths)`, `resolve(registry, key, experimental=False)`, `compile_query(pattern)`, `run_pattern(pattern, project, knowledge, modules, profile=None)` sono il primo punto di integrazione Python. Gli ultimi due grafi sono oggetti RDFLib distinti. I risultati contengono l'IRI del pattern e dei ruoli, fingerprint, binding e tutte le evidenze richieste. L'ID del match deriva da pattern e binding. Le posizioni sono vuote, poiché non esiste ancora una source map. Il [JSON Schema 0.1](result.schema.json) descrive il formato effettivo (inclusi gli errori); non è un formato LSP. Per VS Code servirà un adattatore e un servizio persistente con snapshot e cancellazione, secondo DDTA_PATTERNS.md. L'API è sperimentale e non stabilizzata per esecuzioni concorrenti.

Il compilatore usa tutte le triple positive congiuntivamente, preserva IRI fisse e letterali e traduce i namespace generici in variabili ordinate. `distinct` produce filtri RDF per tutte le coppie. `extends` unisce strutture additive e condizioni ereditate. Il valutatore BGP adattivo cambia l'ordine dei join in RDFLib, non il linguaggio né le condizioni della query; non è un motore SPARQL alternativo completo. `rdfs-chain` applica un sottoinsieme esplicito di inferenze, non OWL completo. Negazioni, alternative, composizione indipendente e regole SECURITY sono fuori perimetro. La validazione SHACL e il confronto dei contratti sono separati dal riconoscimento. Il motore non modifica il grafo di progetto.
