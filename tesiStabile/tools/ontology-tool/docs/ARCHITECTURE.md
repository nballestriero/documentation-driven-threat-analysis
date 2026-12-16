# Ontology Markdown Tool — Specifica tecnica

## 1. Obiettivo e perimetro

Questo documento descrive un'applicazione Python indipendente dalla posizione dei documenti: valida schede ontologiche dichiarate in Markdown e può convertirle in RDF/OWL serializzato come Turtle leggibile. È pensato come una libreria mantenibile, eseguibile da CLI e riutilizzabile da altri programmi.

**Regola operativa:** validazione senza scrittura per impostazione predefinita; generazione esclusivamente con `--generate` e destinazione esplicita. Il programma non modifica i Markdown. Il modulo `trace.py` analizza il codice tramite AST senza eseguirlo e senza creare una mappa normativa del CORE.

## 2. Struttura e dipendenze

| File | Funzione | Dipendenza esterna principale |
|---|---|---|
| `ontology_from_md.py` | Richiama `cli.main()` | — |
| `ddta_ontology/cli.py` | Argomenti, help, errori, codici di uscita | `argparse` (standard) |
| `config.py` | Namespace dei moduli, configurazione runtime | PyYAML tramite `yaml_support` |
| `source.py` | Cerca MD, estrae i blocchi normativi | `ddta_markdown` |
| `yaml_support.py` | Parsing YAML sicuro e chiavi univoche | `PyYAML` |
| `models.py` | Struttura dati `Record` | `dataclasses` |
| `schema.py` | Campi, stati, tipi, QName, riferimenti incrociati | RDFLib (`URIRef`) |
| `rdf_builder.py` | Grafo RDF/OWL per modulo | `RDFLib` |
| `turtle.py` | Serializer deterministico, sezioni per classe | `RDFLib` |
| `workflow.py` | Coordinamento, output in memoria, scrittura e confronto | `RDFLib` |
| `trace.py` | Estrae funzioni/call/argomenti dal codice | `ast` (standard) |
| `function_model.yaml` | Descrizione logica DDTA candidata | Nessuna esecuzione diretta |

Ogni funzione pubblica contiene una docstring con parametri, ritorni e limiti; le funzioni con prefisso `_` sono ausiliarie interne. Il pacchetto espone l'API principale tramite `__init__.py`.

## 3. Come vengono selezionati i moduli

Un modulo **non** è una cartella e **non** deriva dal nome del file. L'identità è il campo `module` nelle schede YAML. I file possono trovarsi ovunque e più file possono contribuire a un modulo. La configurazione dei namespace è separata dalla selezione dei documenti.

```mermaid
flowchart TD
    A[CLI --source e --source-dir] --> B[discover_documents]
    B --> C[Snapshot Markdown con fence normativi]
    C --> D[load_document per ogni snapshot]
    D --> E[Record con campo module]
    D --> F[Namespace inline facoltativi]
    G[ontology-tool.yaml oppure --config] --> H[combine_config]
    F --> H
    E --> I[validate_records]
    H --> I
    I --> J[ValidationResult: records, modules, counts, config]
```

### Namespace

Il registro predefinito è distribuito anche come risorsa interna al pacchetto, così resta disponibile dopo una normale installazione Python. `ontology-tool.yaml` può mappare `modules.<nome>.prefix` e `modules.<nome>.namespace`. Oppure un Markdown può dichiarare:

````markdown
```yaml ddta-namespace
module: example
prefix: example
namespace: https://example.org/ontology/example#
ontologyIRI: https://example.org/ontology/example
```
````

`ontologyIRI` è opzionale; se omesso, l'IRI dell'ontologia si ottiene dal namespace senza il `#` o `/` finale. Eventuali definizioni duplicate devono coincidere esattamente. I prefissi standard `rdf:`, `rdfs:`, `owl:` e `xsd:` sono già disponibili e non possono essere ridefiniti come moduli applicativi.

Una nuova classe/proprietà deve usare il prefisso del proprio modulo; può riferirsi ad altre classi dichiarate nei Markdown selezionati tramite i loro prefissi. I riferimenti esterni non definiti non sono completati automaticamente.

## 4. Flussi operativi

### 4.1 Validazione (modalità predefinita)

```mermaid
sequenceDiagram
    actor User
    participant CLI as cli.main
    participant WF as workflow.validate_documents
    participant Source as source.load_document
    participant Schema as schema.validate_records
    User->>CLI: --source-dir directory
    CLI->>CLI: discover_documents(files, dirs)
    CLI->>WF: validate_documents(documents, fileSpecs)
    loop Per ogni snapshot selezionato
        WF->>Source: load_document(document)
        Source-->>WF: records, namespaceSpecs
    end
    WF->>WF: combine_config(fileSpecs, namespaceSpecs)
    WF->>Schema: validate_records(records, config)
    Schema-->>WF: counts oppure OntologySourceError
    WF-->>CLI: ValidationResult oppure errore
    CLI-->>User: VALIDATION OK oppure ERROR
    Note over CLI: Nessun Turtle scritto
```

### 4.2 Generazione su richiesta

```mermaid
sequenceDiagram
    actor User
    participant CLI as cli.main
    participant WF as workflow.generate_turtle
    participant RDF as rdf_builder.build_graph
    participant TTL as turtle.stable_turtle
    participant FS as workflow.write_outputs
    User->>CLI: --generate --output-dir DIR
    CLI->>CLI: validate_documents(documents, config)
    CLI->>WF: generate_turtle(ValidationResult)
    loop Per modulo rilevato
        WF->>RDF: build_graph(records, module, config)
        RDF-->>WF: Graph
        WF->>TTL: stable_turtle(graph, module, records, config)
        TTL-->>WF: Turtle UTF-8 in memoria
        WF->>WF: RDFLib parse + isomorphic
    end
    WF-->>CLI: GenerationResult
    CLI->>FS: write_outputs(result, DIR, paths)
    FS-->>CLI: elenco di percorsi .ttl
    CLI-->>User: WROTE file per modulo
```

La verifica `isomorphic` conferma che il testo Turtle serializzato conserva il medesimo grafo RDF, anche con espressioni anonime `owl:unionOf`. La forma testuale raggruppa classi e proprietà secondo l'owner YAML, ma l'ordine non ha significato semantico RDF.

### 4.3 Confronto dei Turtle esistenti

```mermaid
sequenceDiagram
    actor User
    participant CLI as cli.main
    participant WF as workflow.generate_turtle
    participant Check as workflow.check_outputs
    User->>CLI: --check --output-dir DIR
    CLI->>CLI: validate_documents(documents, config)
    CLI->>WF: generate_turtle(validation)
    WF-->>CLI: GenerationResult in memoria
    CLI->>Check: check_outputs(result, DIR)
    Check->>Check: Confronto byte per byte
    Check-->>CLI: OK oppure errore
    CLI-->>User: CHECK OK oppure ERROR
    Note over Check: Nessun file modificato
```

### 4.4 Mappa statica delle chiamate Python

```mermaid
flowchart LR
    A[--export-call-map FILE.json] --> B[trace.collect_call_map]
    B --> C[ast.parse dei moduli Python]
    C --> D[Funzioni e parametri]
    C --> E[Chiamate statiche e argomenti testuali]
    D --> F[JSON tecnico]
    E --> F
    F --> G[trace.export_call_map]
    G --> H[FILE.json]
```

L'AST non ricostruisce il runtime, non risolve tutte le chiamate dinamiche e non equivale a `ddta:hasSubFunction`.

### 4.5 Comportamento in caso di errore

```mermaid
flowchart TD
    A[Input Markdown] --> B{Parsing YAML e namespace validi?}
    B -->|No| X[ERROR codice 1]
    B -->|Si| C{Schede e riferimenti validi?}
    C -->|No| X
    C -->|Si| D{Richiesta generazione?}
    D -->|No| V[VALIDATION OK]
    D -->|Si| E{Round trip RDF equivalente?}
    E -->|No| X
    E -->|Si| F[Scrittura esplicita dei file]
    F --> G[WROTE module.ttl]
```

Gli errori CLI prima dell'avvio (`--generate` senza destinazione, opzioni conflittuali) restituiscono codice `2`, secondo il comportamento di `argparse`.

## 5. API pubblica

| Funzione | Parametri | Risultato | Scrive file? |
|---|---|---|---|
| `discover_documents(files, directories)` | Liste di `Path` | `list[MarkdownDocument]` | No |
| `validate_documents(documents, file_specs)` | Snapshot e registrazioni | `ValidationResult` | No |
| `discover_sources(files, directories)` | Liste di `Path` | `list[Path]` | No |
| `load_config_file(path)` | YAML esterno oppure `None` | `dict[str, ModuleSpec]` | No |
| `validate_sources(paths, file_specs)` | Percorsi MD e registrazioni | `ValidationResult` | No |
| `generate_turtle(validation)` | `ValidationResult` | `GenerationResult` | No |
| `check_outputs(result, dir)` | Turtle in memoria e directory | Eccezione se diversi | No |
| `write_outputs(result, dir, paths)` | Risultato e destinazione | `list[Path]` | **Sì** |
| `collect_call_map(package_dir=None)` | Package Python | Dizionario compatibile JSON | No |
| `export_call_map(destination, package_dir=None)` | Percorso JSON | `Path` | **Sì** |

Esempio di integrazione con un altro programma Python:

```python
from pathlib import Path
from ddta_ontology import (
    discover_documents, load_config_file, validate_documents,
    generate_turtle, write_outputs,
)

documents = discover_documents([], [Path('my-ontologies')])
config = load_config_file(Path('ontology-tool.yaml'))
validated = validate_documents(documents, config)
print(validated.modules)

# Solo se si desidera generare:
result = generate_turtle(validated)
written = write_outputs(result, Path('my-generated-output'), list(validated.paths))
```

## 6. Contratto di validazione

L'input riconosciuto è un fence Markdown con info-string originale, prima del trim, *esatta* `yaml ddta-ontology`. I record correnti sono `class`, `object-properties`, `datatype-properties` e `named-individuals`. Il campo `status` deve essere `approved` ove previsto. Il generatore controlla le chiavi ammesse e obbligatorie, i label e le definizioni bilingui, gli IRI, `subClassOf`, `disjointWith`, `subPropertyOf`, `domain`, `range`, `unionOf` e i riferimenti fra record.

La CLI condivide gli snapshot tra selezione e validazione, senza un secondo parsing; le API per percorsi restano disponibili per operazioni indipendenti.

Tutte le schede selezionate vengono validate in un unico vocabolario: la risoluzione delle dipendenze è globale, mentre il Turtle viene serializzato un modulo alla volta. Questo permette un modulo esteso che introduce proprietà il cui `owner` è una classe dichiarata in un altro modulo, senza creare una nuova definizione di quella classe.

**Non viene eseguita una validazione integrale di tutto il Markdown.** SHACL, matrici, spiegazioni e blocchi esempio rimangono fuori dall'ambito dell'implementazione corrente. Le regole OWL più avanzate, i record nuovi e altri schemi di label richiederanno estensioni controllate.

## 7. Sicurezza delle operazioni e riproducibilità

- L'input YAML viene interpretato con SafeLoader e chiavi duplicate rifiutate.
- Durante la validazione non vengono creati o modificati file.
- La CLI non sceglie automaticamente una directory di output.
- La scrittura viene rifiutata se la destinazione coincide con la directory di un Markdown sorgente selezionato.
- Con `--check` i file esistenti vengono solo letti.
- Il serializer produce contenuto deterministico per lo stesso insieme di dichiarazioni e namespace; gli input sono ordinati indipendentemente dall'ordine delle cartelle.
- Un errore di I/O durante la scrittura multipla non costituisce una transazione atomica: il risultato può richiedere una nuova generazione. Non usare la cartella delle specifiche normative come destinazione dei TTL sperimentali.

## 8. Estensione del sistema

Per aggiungere una nuova ontologia nel **formato già supportato** basta aggiungere uno o più `.md` con il campo `module` e un binding del relativo namespace. Non occorre cambiare `config.py`, `workflow.py` o il serializer. Il programma genera automaticamente `nome-modulo.ttl`.

Se la nuova ontologia usa un modello di record diverso (per esempio nuovi tipi OWL non previsti), questo è un ampliamento della grammatica, distinto dall'aggiunta di un modulo: andranno aggiornati schema, builder, serializer e test.

## 9. Test e manutenzione

Dalla radice del framework, `python -B verify_framework.py` esegue tutte le suite con i percorsi delle dipendenze condivise. Per la sola suite ontologica, dalla directory `tools/ontology-tool`:

```powershell
$env:PYTHONPATH = @((Resolve-Path '..\common').Path, (Resolve-Path '..\diagnostic-tool').Path, (Resolve-Path '..\shacl-tool').Path) -join [IO.Path]::PathSeparator
python -B -m unittest discover -s tests -v
```

I test SHACL utilizzano le API pubbliche dello SHACL Tool, non un estrattore o un runtime dell'Ontology Tool.

I test inclusi usano documenti temporanei e una quarta ontologia di esempio: validano namespace inline, namespace da configurazione, più file per modulo, riferimenti incrociati, rifiuto di IRI duplicate e stato non approvato, determinismo RDF, assenza di scrittura in validazione e confronto non distruttivo. Per un test aggiuntivo con un corpus Markdown esterno si può impostare la variabile `DDTA_TEST_DOCS` al percorso di quella cartella; non è necessario per il normale utilizzo.

## 10. Rappresentazione futura del codice

`function_model.yaml` dichiara una **vista logica candidata** basata sui concetti `System`, `Function`, `Contract` e `ContractElement`. `trace.py` crea una **vista tecnica** del codice Python tramite AST. La corrispondenza fra le due non è un'assunzione automatica di `hasSubFunction` o di altre relazioni normative. Per i diagrammi futuri sono preservati il nome delle funzioni, le firme, gli argomenti testuali e le chiamate individuabili staticamente.

### Disgiunzione tra classi

Il campo opzionale `disjointWith` in un record `class` accetta un singolo QName di una classe dichiarata nelle sorgenti selezionate, diverso dalla classe stessa. Genera un assioma `owl:disjointWith`; non occorre dichiarare la relazione inversa. Non modifica il conteggio delle classi o proprietà. Il generatore valida la struttura, non esegue un reasoner OWL.

## Comparatore di riferimento e classificazione

Il comparatore possiede una propria [specifica](REFERENCE_CONTRACT_COMPARISON.md), [guida esterna](REFERENCE_CONTRACT_COMPARISON_USAGE.md) e [guida interna](REFERENCE_CONTRACT_COMPARISON_INTERNALS.md). La classificazione usa l’API del [Diagnostic Tool](../../diagnostic-tool/docs/DIAGNOSTIC_CLASSIFICATION.md); i cataloghi e le politiche dei contratti rimangono nel package ontologico. Le [convenzioni comuni di sviluppo](../../DDTA_SOFTWARE_DEVELOPMENT.md) si applicano ai due componenti.
