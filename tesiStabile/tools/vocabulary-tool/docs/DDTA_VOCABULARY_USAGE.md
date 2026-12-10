# DDTA — Utilizzo del registro ontologico

## Installazione ed esecuzione

Dalla cartella `<DDTA_ROOT>/tools/vocabulary-tool`, installare le dipendenze in un ambiente Python dedicato con `python -m pip install -r requirements.txt`. La CLI accetta file Turtle locali. Non carica ontologie da Internet. Il chiamante seleziona esplicitamente le sorgenti e i moduli attivi.

```powershell
python -m ddta_vocabulary.cli --ontology core=examples/core.ttl --ontology extension=examples/extension.ttl --active core --output vocabulary.json
```

Il report contiene sette IRI disponibili e cinque attivi. Per attivare entrambi i moduli aggiungere `--active extension` e utilizzare un nuovo percorso di output. La CLI rifiuta la sovrascrittura. Se non è indicato `--active`, nessun modulo è attivo. Un esito zero certifica l'estrazione, non la conformità di un progetto.

## API Python

```python
from rdflib import Graph
from ddta_vocabulary.api import OntologySource, load_vocabulary

sources = [
    OntologySource("core", "examples/core.ttl",
                   Graph().parse("examples/core.ttl", format="turtle")),
    OntologySource("extension", "examples/extension.ttl",
                   Graph().parse("examples/extension.ttl", format="turtle")),
]
registry = load_vocabulary(sources)
active = registry.select_modules(["core"])
assert len(active.lookup("urn:demo:core:Function")) == 1
assert not active.lookup("urn:demo:extension:Encryption")
assert active.lookup("urn:demo:extension:Encryption", active_only=False)
assert active.report()["activeCount"] == 5
```

`search(fragment, category=...)` ricerca nomi locali; `lookup` usa l'IRI completo. `graph()` restituisce una copia RDF dei contributi attivi. `graph(active_only=False)` include tutti i moduli. Per conoscere dominio, range e gerarchie consultare il grafo o i metadati del report; non interpretare una lista RDF come testo.

## Test

```powershell
python -B -m unittest discover -s tests -v
```

## Controllo delle dichiarazioni del progetto

Il registro resta utilizzabile autonomamente con la CLI precedente. Il riconoscitore usa un grafo di progetto già disponibile e il registro acquisito esplicitamente:

```python
from ddta_vocabulary.validation import recognize

findings = recognize(project_graph, active, ["urn:demo:core:", "urn:demo:extension:"])
```

Il riconoscitore richiede anche il package `tools/diagnostic-tool` e le sue dipendenze (PyYAML); il registro di sola estrazione non richiede questo package. `findings` contiene le evidenze non classificate. L'adattatore integrato applica le policy e il contratto di trasporto DDTA. Nel profilo `analysis-profile.yaml` aggiungere, preservando le altre voci:

```yaml
engines:
  - id: vocabulary
    enabled: true
    timeout: 30
    options:
      controlledNamespaces:
        - "https://w3id.org/ddta/core#"
        - "https://w3id.org/ddta/cryptography#"
```

I prefissi sono esemplificativi; usare quelli delle ontologie realmente controllate. L'OWL disponibile e i moduli attivi sono dichiarati in `ddta-project.yaml`, non derivati da queste opzioni. `policy` può essere un oggetto con `record`, `id`, `version` e `severity` secondo DG-CFG. L'adattatore usa il profilo predefinito se l'opzione è assente. Le classi/proprietà sconosciute non sono confuse con nuovi individui. `catalogDirty` impedisce il controllo del catalogo disponibile fino al reload. La CLI di progetto e il worker condividono la medesima registrazione; non è necessario avviare VS Code. Per i comandi e il report vedere `DDTA_VSCODE_USAGE.md`. Il comando grafico dedicato all'attivazione del Vocabulary non è parte del presente controllo; usare il profilo esplicito.
