# DDTA Pattern Engine

Motore generico per pattern RDF positivi. Legge schede `yaml ddta-pattern` nei cataloghi Markdown selezionati; non contiene un elenco di pattern né regole di crittografia. Il vocabolario OWL è prodotto dall'ontology-tool. La [specifica generale](../../ontologies/patterns/DDTA_PATTERNS.md) descrive semantica e limiti. Le schede `proposed` richiedono un opt-in esplicito.

## Avvio (PowerShell, dalla radice tesiStabile estratta)

```powershell
python -m pip install -r .\tools\pattern-tool\requirements.txt
python -m pip install -e .\tools\common
python -m unittest discover -s .\tools\pattern-tool\tests -v
$out = Join-Path $env:TEMP "DDTA_PATTERN_DEMO"
python .\examples\patterns\transmission\run_demo.py --out-dir $out
```

Il demo genera CORE+CRYPTOGRAPHY, esegue sei casi con due pattern e due profili, verifica i conteggi e la specializzazione e invoca il visualization-tool. Usare `--skip-render` se si desidera solo il riconoscimento. Tutti gli output vanno fuori dalla cartella sorgente. Il servizio comune Markdown e YAML (ddta-yaml 0.5.0) viene installato con il secondo comando; il parser Markdown non è più una dipendenza diretta del Pattern Engine. Per il renderer e gli altri strumenti usare le dipendenze del framework. Le dipendenze del framework sono indicate nel `requirements.txt` della radice.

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

`discover` acquisisce ogni file selezionato una sola volta tramite `ddta_markdown.parse_text`, mantenendo la lettura UTF-8 con rimozione del BOM. Seleziona i fence con info normalizzata esattamente uguale a `yaml ddta-pattern`; il comportamento preesistente ammette anche fence annidati o non chiusi, mentre un esempio racchiuso in un fence esterno non è una scheda autonoma. La validazione delle schede, le dipendenze TTL e gli errori YAML restano responsabilità del Pattern Engine. Il servizio comune non interpreta le schede.

`discover(paths)`, `resolve(registry, key, experimental=False)`, `compile_query(pattern)`, `run_pattern(pattern, project, knowledge, modules, profile=None)` sono le API di riconoscimento Python. Gli ultimi due grafi sono oggetti RDFLib distinti. I risultati contengono l'IRI del pattern e dei ruoli, fingerprint, binding e tutte le evidenze richieste. L'ID del match deriva da pattern e binding. Il [JSON Schema 0.2](result.schema.json) descrive l’unico risultato nativo corrente, senza coordinate sorgente. Il risultato integrato usa EngineResult v1 e il Source Location Service comune, come specificato sotto. L'API è sperimentale e non stabilizzata per esecuzioni concorrenti.

Il compilatore usa tutte le triple positive congiuntivamente, preserva IRI fisse e letterali e traduce i namespace generici in variabili ordinate. `distinct` produce filtri RDF per tutte le coppie. `extends` unisce strutture additive e condizioni ereditate. Il valutatore BGP adattivo cambia l'ordine dei join in RDFLib, non il linguaggio né le condizioni della query; non è un motore SPARQL alternativo completo. `rdfs-chain` applica un sottoinsieme esplicito di inferenze, non OWL completo. Negazioni, alternative, composizione indipendente e regole SECURITY sono fuori perimetro. La validazione SHACL e il confronto dei contratti sono separati dal riconoscimento. Il motore non modifica il grafo di progetto.


## Integrazione nel framework DDTA

Il Pattern Tool utilizza l’algoritmo di riconoscimento: `pattern_knowledge.acquire` acquisisce le schede e risolve i grafi attraverso le API esistenti, mentre `pattern_adapter.PatternAdapter` usa `DDTAEngine` e il contesto già catturato. Nessuna lettura dei cataloghi nel worker. L'adattatore è registrato come `patterns`; l'analisi richiede il modello completo. Si usano request 3 e result 1, senza contratti paralleli. Il risultato nativo 0.2 non contiene coordinate e non costituisce un secondo protocollo di trasporto.

Configurazione esemplificativa da aggiungere a `ddta-project.yaml` con i moduli `core` e `cryptography` disponibili e attivi e con i file locali nelle posizioni indicate (copiare anche le definizioni TTL nelle sottocartelle relative alle schede):

```yaml
patterns:
  experimental: true
  moduleSources:
    core: [patterns/DDTA_COMMUNICATION_PATTERNS.md]
    cryptography: [crypto/DDTA_CRYPTOGRAPHY_PATTERNS.md]
```

Aggiungere alla lista `engines` di `analysis-profile.yaml`:

```yaml
  - id: patterns
    enabled: true
    timeout: 60
    options:
      inference: rdfs-chain
```

`experimental: true` è un opt-in esplicito per le schede `proposed`. Con `false` sono escluse e riportate in `excludedProposed`; zero definizioni applicabili non equivale a zero match su una definizione. `patternIds`, se presente in `options`, seleziona ID già acquisiti; senza selezione si eseguono tutti. Il profilo di inferenza opzionale sostituisce quello dichiarato nelle schede. I cataloghi sono file Markdown esplicitamente selezionati, non directory; le definizioni TTL devono risiedere sotto il catalogo e non coincidere con sorgenti di modello, riferimenti, OWL o shape. Una nuova scheda nel catalogo già selezionato non richiede modifiche Python. Modifiche salvate ai cataloghi e alle definizioni note ricostruiscono solo l'artefatto Patterns; per la configurazione serve riavvio, per il reload esplicito usare il comando comune. Non si caricano i cataloghi di moduli inattivi. Un catalogo incoerente rende Patterns `incomplete`, senza bloccare gli altri motori.

`payload.patterns[]` conserva il risultato nativo per ciascun ID e `matchEvidence[]` collega `matchId` alle evidenze comuni delle triple effettivamente dichiarate. Il motore non calcola coordinate; il consumatore usa `locate(index, evidence, revision=...)` sulle revisioni del report. Le triple inferite restano nel risultato nativo, non sono finte occorrenze sorgente. Nessun match positivo è una diagnostica. `findings` è vuoto per il riconoscimento; eventuali future regole di valutazione dovranno usare il Diagnostic Service e le politiche esterne. La presentazione grafica delle occorrenze e la prova completa del client VS Code non sono ancora qualificate.
