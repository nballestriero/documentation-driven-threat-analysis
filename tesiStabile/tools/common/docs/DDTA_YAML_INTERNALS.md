# DDTA — Interni del servizio YAML

## Responsabilità e scelta architetturale

`ddta_yaml.loader` riusa il parser e i costruttori di PyYAML. Il solo algoritmo aggiunto è la costruzione controllata di una mappa. L'API `load_yaml` agisce da Facade di caricamento: crea una singola istanza `_StrictLoader`, acquisisce il documento e dispone del loader in `finally`. Il costruttore personalizzato è registrato esclusivamente sulla sottoclasse, non su `yaml.SafeLoader` globale.

Le opzioni sono dati espliciti del chiamante (strategia parametrica, non gerarchia di classi). `_mapping` applica la stessa implementazione per entrambe le politiche. La scelta di costruzione immediata o differita è passata a `construct_object(deep=...)`. Non si usa `flatten_mapping`: il merge YAML potrebbe nascondere la provenienza delle dichiarazioni e non appartiene al profilo. Nessuna conoscenza specialistica o import di altri motori entra in `ddta_yaml`.

Gli adattatori esistenti di dominio (per esempio `ddta_ontology.yaml_support.load_yaml`) traducono l'errore comune nel contratto pubblico del loro motore. Un errore non hashable precedentemente propagato come `TypeError` da alcuni consumatori è un `YAMLKeyError(ValueError)` esplicito. I messaggi di chiave duplicata e i tipi di eccezione pubblici dei quattro motori restano invariati per i casi ordinari. SECURITY usa il servizio direttamente senza importare il parser di Patterns; il riuso della funzione IRI e dei servizi RDF di Patterns resta distinto.

```mermaid
flowchart TD
    A[Consumatore: contenuto YAML e opzioni] --> B[load_yaml]
    B --> C[_StrictLoader / PyYAML SafeLoader]
    C --> D[_mapping: costruisce e verifica chiavi]
    D -->|Valido| E[Valore Python]
    D -->|Chiave invalida| F[YAMLKeyError]
    E --> G[Validazione di dominio]
    F --> H[Adattamento errore di dominio]
```

Diagramma architetturale illustrativo realizzato da ChatGPT; non è un grafo ontologico generato dal Visualization Tool.

## Algoritmo

1. Verificare che `key_policy` ed `eager` appartengano al contratto.
2. Inizializzare un loader locale e chiedere un singolo documento.
3. Per ogni nodo mappa, costruire ciascuna chiave secondo la modalità scelta. Rifiutare i tipi non ammessi prima di inserire la chiave; confrontare con le chiavi già presenti nel dizionario.
4. Costruire il valore e inserirlo solo dopo il controllo. Le mappe annidate usano il medesimo costruttore. Restituire l'oggetto costruito, o propagare l'errore.
5. Rilasciare lo stato del loader anche quando il caricamento fallisce. Non modificare la sorgente o le strutture del chiamante.

Il controllo aggiunge, per le chiavi ordinarie, un costo medio costante di ricerca per voce, oltre al parsing e alla costruzione PyYAML. Non è un'ottimizzazione di prestazioni: l'obiettivo è un solo algoritmo da mantenere e verificare. Alias YAML validi possono condividere identità Python; in modalità differita una sequenza ricorsiva può essere costruita. In modalità immediata PyYAML la rifiuta. Il servizio non promette copie profonde o oggetti immutabili.

## Tracciabilità

| Requisiti | Implementazione | Prove dedicate |
|---|---|---|
| YAML-01,06 | `load_yaml`, `_StrictLoader` | `test_inputs_and_stream`, `test_safe_and_single_document`, `test_isolation` |
| YAML-02 | `_mapping` | `test_duplicates_and_coordinates`, `test_nested_and_normalized_duplicates` |
| YAML-03 | `_mapping`, `YAMLKeyError` | `test_key_policy`, `test_unhashable` |
| YAML-04 | `_mapping`, SafeLoader | `test_merge_key` |
| YAML-05 | `_StrictLoader.eager`, `_mapping` | `test_aliases_and_construction` |
| YAML-06 | `load_yaml` | `test_options`, `test_isolation` |
| Adattatori | Ontology, Patterns, SHACL, Diagnostic e SECURITY | `test_ontology_adapter`, `test_pattern_adapter`, `test_shacl_adapter`, `test_diagnostic_adapter`, `test_security_adapter` |

I test unitari del servizio e le prove degli adattatori verificano sia accettazione sia rifiuto. La regressione dei consumatori verifica gli output effettivi, incluse le dichiarazioni RDF generate e le analisi. Le policy specifiche e le strutture YAML di ciascun motore rimangono documentate nelle rispettive specifiche.
