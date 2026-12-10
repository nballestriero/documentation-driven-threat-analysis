# DDTA — Sviluppo e integrazione dei motori

## 1. Responsabilità e percorso di sviluppo

Un motore realizza una capacità di analisi. Il suo nucleo specialistico mantiene API e test autonomi. L'adattatore integra tale API con l'infrastruttura DDTA; non acquisisce nuovamente i documenti né riscrive il riconoscimento specialistico. Il Template Method `DDTAEngine` esprime il ciclo comune per gli adattatori Python. Il contratto obbligatorio è invece il protocollo JSON, controllato indipendentemente dall'ereditarietà. Questa separazione riduce il codice di collegamento e favorisce la conformità del software scritto manualmente o con un LLM, senza garantire la correttezza dell'algoritmo.

Prima di implementare una capacità, consultare la [specifica architetturale](../../DDTA_VALIDATION_ARCHITECTURE.md), lo [standard di sviluppo](../../DDTA_SOFTWARE_DEVELOPMENT.md) e il [catalogo dei servizi](DDTA_COMMON_SERVICES.md). Identificare i servizi effettivamente riutilizzabili, definire i requisiti specialistici e i relativi test. Non aggiungere un'altra implementazione del parsing RDF, della classificazione, del trasporto o della localizzazione.

## 2. Contratti e confine tra processi

Gli schemi autorevoli sono [request](../ddta_engine/engine-request.schema.json), [result](../ddta_engine/engine-result.schema.json) e [manifest](../ddta_engine/engine-manifest.schema.json). Sono JSON Schema Draft 2020-12; la validazione locale richiede `jsonschema>=4.18,<5`. Le versioni correnti sono request 3 (lista artefatti obbligatoria, anche vuota), result 1 e manifest 1. La richiesta contiene un `AnalysisContext`: Snapshot documentale, KnowledgeContext, ambito e copertura. Il worker ripristina le revisioni e il registro acquisito; il motore non carica autonomamente file OWL o riferimenti. Il worker decodifica l'input mediante il codec già esistente; non riparsa Turtle. Le triple sono array di tre termini RDF strutturati (`kind`, `value` e, per i literal, `language`, `datatype`). Le chiavi duplicate e i numeri JSON non finiti sono rifiutati. Il manifest appartiene al framework fidato, non alla documentazione analizzata: il worker non costituisce una sandbox per codice non fidato.

```mermaid
sequenceDiagram
  participant M as EngineManager
  participant W as engine_worker
  participant T as DDTAEngine.run
  participant A as Adapter.analyze
  M->>W: Request v3: AnalysisContext e opzioni
  W->>W: Validazione e decode_request
  W->>T: AnalysisContext e opzioni
  T->>A: analyze(context, options)
  A-->>T: EngineOutput
  T->>T: Versione e validate_result
  T-->>W: EngineResult
  W->>W: Validazione obbligatoria del confine
  W-->>M: Risposta JSON
  M->>M: Proiezione findings e conservazione payload
```

*Figura 1 — Template Method e confine del worker. Schema Mermaid generato da ChatGPT.*

Il metodo `run()` è `@final` per l'analisi statica; Python non impedisce automaticamente un override a runtime. Il worker verifica comunque il contratto anche per adattatori che non ereditano dalla classe. Non si impone l'uso di una classe comune a ogni possibile implementazione: il protocollo resta la regola di interoperabilità. Il launcher attuale esegue moduli Python locali, non eseguibili arbitrari in altri linguaggi.

## 3. Esempio minimo eseguibile

Un adattatore dimostrativo conta le triple del modello. Non costituisce un nuovo controllo specialistico. Il nucleo è espresso solo nell'hook `analyze`; `run` aggiunge la versione e verifica l'output. I moduli `tools/common`, `tools/vscode-tool/server` e `tools/diagnostic-tool` devono essere disponibili nel percorso di importazione Python.

```python
from ddta_engine.base import DDTAEngine
from ddta_engine.result import EngineOutput, EngineResult
from ddta_workspace import AnalysisContext


class CountAdapter(DDTAEngine[AnalysisContext]):
    """Return a count without producing diagnostics."""

    def analyze(self, context: AnalysisContext, options: dict) -> EngineOutput:
        """Count distinct project triples in the selected snapshot."""
        return {
            "findings": [],
            "payload": {"triples": len(context.snapshot.graph("model"))},
        }


def analyze(context: AnalysisContext, options: dict) -> EngineResult:
    """Expose the module entry point required by the worker."""
    return CountAdapter().run(context, options)
```

Per ogni contratto software interno esiste una sola versione operativa (INT-API-05): non introdurre adattatori di retrocompatibilità. Aggiornare insieme schemi, produttori, consumatori, test e guide. La request v3 contiene sempre `knowledge.artifacts`, anche quando la lista è vuota.

Il worker richiede la funzione pubblica `analyze(context, options)` del modulo registrato. L'hook della classe restituisce `EngineOutput` (`findings`, `payload`); la funzione pubblica restituisce `EngineResult` (aggiunge `protocolVersion`). Un adattatore senza classe astratta può produrre direttamente `EngineResult`, ma non può omettere il contratto.

Per uno snapshot di tre triple, l'output del modulo è:

```json
{
  "protocolVersion": 1,
  "findings": [],
  "payload": {"triples": 3}
}
```

### Accesso alla conoscenza

L'adattatore riceve la conoscenza mediante Dependency Injection. Il Facade `context.knowledge` espone `ontology_graph()`, `reference_graph()`, `comparison_graph()`, `vocabulary.lookup(iri, active_only=...)` e `active_modules`. `context.snapshot.graph("model")` restituisce le triple del progetto. Le API di grafo restituiscono copie indipendenti; la revisione è catturata dal coordinatore. `comparison_graph()` è una composizione OWL più riferimenti per il comparatore esistente, non una seconda fonte della conoscenza. Non confondere `snapshot.graph("knowledge")` (contributi di riferimento indicizzati) con l'OWL attivo. Per SHACL usare `context.knowledge.artifact("shacl")` e le copie `graph()` / `metadata()`. Il coordinatore non invoca il motore se manca la conoscenza richiesta; la precondizione è dichiarata nel manifest. Per Patterns usare `context.knowledge.artifact("patterns")`: i grafi risolti e i metadati preservano l’appartenenza delle triple a ciascun pattern. Il motore non rilegge le guide, le shape o i cataloghi/definizioni TTL.

## 4. Registrazione e profilo

Il manifest fidato `<DDTA_ROOT>/tools/vscode-tool/server/engines.json` contiene le registrazioni. `importRoots` è un elenco facoltativo di directory risolte rispetto al manifest (o percorsi assoluti esplicitamente autorizzati dal manutentore). Il manager non importa direttamente i motori. Per un modulo `count_adapter.py` in `tools/example-tool`, aggiungere una voce al manifest preservando le altre registrazioni:

```json
{
  "module": "count_adapter",
  "requiresFullModel": true,
  "importRoots": ["../../example-tool"]
}
```

La chiave della voce nel dizionario `engines` è, ad esempio, `count`. Non è il nome del modulo né un codice diagnostico. Il progetto seleziona la registrazione nel proprio `analysis-profile.yaml`:

```yaml
engines:
  - id: count
    enabled: true
    timeout: 30
    options: {}
```

`requiresFullModel` è il requisito di copertura documentale; non attiva ontologie. `requiresFreshCatalog: true` è una precondizione opzionale per i motori che distinguono termini noti ma inattivi da sconosciuti. Il coordinatore blocca solo i motori che la dichiarano quando il catalogo disponibile è obsoleto. `requiredKnowledge: ["shacl"]` esprime la necessità di un artefatto normativo valido. La mancanza o l’errore produce `incomplete` per il solo motore dipendente. Nessun controllo specialistico viene introdotto nel worker comune. Le opzioni sono parametri JSON del motore. Un motore disabilitato non è importato; un percorso mancante rende indisponibile il solo motore richiesto. La registrazione è ricaricata quando si costruisce l'EngineManager; la configurazione delle importazioni ontologiche è distinta.

## 5. Diagnostiche e risultato specialistico

Un finding contiene `diagnostic`, con `code`, `severity` e `message`, e facoltativamente `contextResource`. I motori usano il Diagnostic Tool per la classificazione e il suo formato `semanticEvidence` per l'evidenza RDF; il localizzatore non riceve coordinate prodotte dal motore. L'associazione tripla–sorgente è già un servizio condiviso: il motore restituisce `semanticEvidence` con il grafo e il termine pertinente, DDTA usa `locate(index, evidence, revision=...)` sulle occorrenze originali. Non scrivere un parser o una ricerca testuale nel motore. Usare il codec comune `ddta_diagnostics.rdf.rdf_term` per convertire termini RDFLib in evidenze; il codec non calcola coordinate. Per dichiarazioni mancanti usare l'evidenza semantica prevista e un ancoraggio reale, non una tripla inventata. I componenti con accesso all'indice possono richiedere esplicitamente posizioni; il worker non ricalcola posizioni e non richiede accesso alla UI. Il payload è un oggetto JSON specialistico, non una seconda struttura interpretata dal coordinatore. Il report conserva il payload nel campo `result`. Uno stato operativo `completed` significa che l'analisi è stata eseguita, non che il modello è conforme.

## 6. Criteri di accettazione e test

| Requisito | Implementazione | Verifica automatica |
|---|---|---|
| INT-API-01/02 | `DDTAEngine`, `EngineResult`, `ContractsAdapter` | `test_native_projection`, `test_template`, `test_contracts_and_buffer` |
| INT-API-03 | schemi JSON, `validate_result`, `decode_json`, worker | `test_invalid_result`, `test_invalid_request`, `test_evidence`, `test_strict_json` |
| INT-API-04 | `load_registry`, `importRoots`, worker e proiezione uniforme | `test_manifest`, `test_independent_native_diagnostics` |
| KC-01–08 | `KnowledgeService`, `KnowledgeContext`, `AnalysisContext`, `locate` | `test_knowledge_context` e `test_worker_protocol` |
| VS-MOD-01/02/03 | `EngineManager` | `test_isolation` |
| VS-RC-01 | API Contracts invariata | `test_contracts_and_buffer`, `test_baseline_equivalence` |

Oltre ai test del contratto, un nuovo motore deve verificare i propri requisiti specialistici. Il test di integrazione registra un adattatore indipendente tramite manifest, verifica la localizzazione delle due diagnostiche, l'isolamento di un risultato malformato e l'invarianza degli hash dei file centrali. Si distingue la prova LSP automatizzata dal collaudo grafico nell'applicazione VS Code. Un nuovo tipo di input non già previsto richiede un'estensione esplicita della specifica, non una lettura autonoma di file impliciti.

Il Pattern Adapter è un esempio concreto di payload senza diagnostiche: il riconoscimento non è un errore. Le evidenze delle occorrenze usano il contratto `SemanticEvidence` e il localizzatore comune; nessuna posizione viene calcolata dall’adattatore.
