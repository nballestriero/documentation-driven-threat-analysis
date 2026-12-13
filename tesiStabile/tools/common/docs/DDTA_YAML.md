# DDTA — Caricamento YAML comune

Il servizio `ddta_yaml` acquisisce un singolo documento YAML e restituisce il valore Python costruito con PyYAML SafeLoader. La sua responsabilità è sintattica e strutturale: non interpreta ontologie, schede, pattern, politiche diagnostiche o guide grafiche. Il consumatore valida successivamente il significato dei dati.

## Requisiti

| ID | Requisito verificabile |
|---|---|
| YAML-01 | Accettare testo, byte o stream leggibile; costruire un singolo documento con SafeLoader. Nessuna apertura implicita di file, esecuzione di tag Python non sicuri o accesso a servizi esterni. |
| YAML-02 | Rifiutare ogni chiave ripetuta nelle mappe costruite dal servizio, anche annidate. Il confronto usa le chiavi Python costruite da PyYAML, non la grafia del token: `true` e `1` collidono con la politica hashable. |
| YAML-03 | `key_policy="hashable"` ammette chiavi hashable; `key_policy="string"` richiede stringhe. La politica vale a ogni livello. Chiavi non ammissibili e non hashable producono un errore esplicito. |
| YAML-04 | Non appiattire le mappe tramite la chiave YAML di merge `<<`. Rifiutare costruzioni e tag non supportati dal profilo. Le chiavi testuali quotate `"<<"` sono invece comuni stringhe. |
| YAML-05 | `eager` seleziona la costruzione annidata immediata o differita di PyYAML. Entrambe applicano lo stesso algoritmo di controllo delle chiavi. Le differenze di alias ricorsivi sono esplicite; non si promette un albero aciclico nel profilo differito. |
| YAML-06 | Isolare ogni caricamento. Non alterare SafeLoader globale, non trattenere una cache di documenti, non chiudere stream di proprietà del chiamante. Restituire il valore nativo Python o un errore; la validazione della struttura di dominio resta separata. |

## Errori

`YAMLKeyError` è un `ValueError` con `reason` (`duplicate`, `non-string`, `unhashable`), `key`, `line` e `column`. Le coordinate sono a base uno e riferite al nodo chiave di PyYAML nell'input; non sono coordinate del file Markdown esterno. Per gli alias il parser può riusare il nodo ancorato e la posizione della sua definizione: non usare queste coordinate come localizzazione esatta dell'occorrenza alias. Gli errori sintattici o di costruzione di PyYAML restano `yaml.YAMLError`. Opzioni non valide producono `ValueError`. Le API di dominio possono adattare tali errori ai propri contratti, senza reimplementare il parsing.

Il controllo delle chiavi riguarda le mappe effettivamente costruite dal servizio; i tipi standard YAML/PyYAML diversi da una mappa, ad esempio insiemi, non diventano implicitamente mappe normative. Il consumatore verifica tipo, campi, cardinalità, relazioni e semantica. SafeLoader non è una sandbox con limiti di memoria, profondità o tempo. I chiamanti selezionano gli input e gestiscono i limiti di risorse. Non usare il servizio come validatore completo di dati avversari.

## Contratti collegati

Il servizio applica i principi di riuso e indipendenza di `../../DDTA_SOFTWARE_DEVELOPMENT.md` §§1, 3, 4. Il catalogo comune elenca l'API. Vedere [utilizzo](DDTA_YAML_USAGE.md) e [interni](DDTA_YAML_INTERNALS.md).
