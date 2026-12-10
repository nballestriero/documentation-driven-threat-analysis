# DDTA — Architettura interna e algoritmi della classificazione diagnostica

## 1. Finalità e ambito

La guida descrive l'architettura interna, le strutture dati e gli algoritmi del Diagnostic Tool. La [specifica funzionale](DIAGNOSTIC_CLASSIFICATION.md) definisce i comportamenti attesi; la [guida di utilizzo](DIAGNOSTIC_CLASSIFICATION_USAGE.md) descrive le modalità di accesso all'API pubblica. Il presente documento illustra l'implementazione di tali comportamenti attraverso l'ordine delle chiamate, i dati scambiati e la gestione degli errori.

Il Diagnostic Tool non riconosce le situazioni diagnostiche: riceve dal chiamante un dizionario già costruito e vi aggiunge o aggiorna i metadati di classificazione. È una dipendenza riutilizzabile, non un motore di analisi. Gli esempi utilizzano i codici convenzionali `A` e `B`, indipendenti da qualsiasi dominio specialistico.

## 2. Organizzazione dei sorgenti e interfaccia

La struttura relativa del componente è:

```text
tools/diagnostic-tool/
├── ddta_diagnostics/
│   ├── __init__.py
│   └── policy.py
├── tests/test_policy.py
├── docs/
└── pyproject.toml
```

`__init__.py` espone l'interfaccia pubblica importando i simboli definiti in `policy.py`. Non implementa gli algoritmi. `policy.py` contiene l'intera logica. `pyproject.toml` dichiara Python >= 3.11 e PyYAML >= 6.0, < 7; non è richiesta alcuna libreria RDF.

| Simbolo pubblico | Ruolo |
|---|---|
| `load_catalog(source)` | Legge e valida il catalogo; restituisce `frozenset[str]`. |
| `load_policy(source, *, catalog)` | Legge e valida la politica; restituisce `Policy`. |
| `classify(finding, policy)` | Aggiorna e restituisce lo stesso `Finding`. |
| `PolicySource` | Alias per `str \| Path \| dict[str, Any]`. |
| `Policy` | `TypedDict` che descrive i quattro campi della politica. |
| `Finding` | Alias per `dict[str, Any]`. |
| `LEVELS` | Insieme immutabile delle quattro severità ammesse. |

I simboli `_read`, `_UniqueLoader` e `_mapping` sono dettagli interni, non API pubbliche. Il prefisso `_` è una convenzione Python, non un meccanismo che vieta tecnicamente l'accesso.

## 3. Ordine delle chiamate e flussi dati

![Sequenza delle API](figures/diagnostic-classification-internals/01-sequenza-api.svg)

*Figura 1 — Sequenza delle chiamate e valori intermedi. Schema illustrativo generato da ChatGPT, indipendente dal renderer DDTA. Blu: funzioni della libreria; grigio: dati; verde: risultato classificato.*

La sequenza è orchestrata dal software chiamante: `load_catalog` non invoca `load_policy`, e `load_policy` non invoca `classify`. Il catalogo è necessario per validare la politica, ma non viene passato a `classify`. Una politica validata può essere riutilizzata per classificare molti finding.

Esempio completo, eseguibile dopo l'installazione della libreria descritta nella guida di utilizzo:

```python
from ddta_diagnostics import load_catalog, load_policy, classify

catalog_source = {"codes": ["A", "B"]}
policy_source = {
    "record": "diagnostic-policy",
    "id": "EXAMPLE",
    "version": 1,
    "severity": {"A": "warning"},
}

catalog = load_catalog(catalog_source)
policy = load_policy(policy_source, catalog=catalog)
finding = {"code": "A", "evidence": {"count": 1}}
result = classify(finding, policy)
print(result)
```

I valori intermedi sono:

| Passo | Input | Output |
|---|---|---|
| 1 | `catalog_source` | `frozenset({"A", "B"})` (ordine non significativo) |
| 2 | `policy_source`, `catalog` | Dizionario con `record`, `id`, `version`, `severity` invariati |
| 3 | `finding`, `policy` | Lo stesso dizionario `finding`, arricchito |

Risultato (rappresentato in più righe per leggibilità):

```python
{
    "code": "A",
    "evidence": {"count": 1},
    "policy": "EXAMPLE",
    "severity": "warning",
    "classificationStatus": "classified",
}
```

Il codice B è catalogato ma non classificato. Questa omissione è ammessa al caricamento; gli effetti sulla classificazione sono descritti nella sezione 7.

## 4. Lettura comune: `_read` e controllo delle chiavi YAML

![Lettura delle configurazioni](figures/diagnostic-classification-internals/02-lettura.svg)

*Figura 2 — Percorsi interni per dizionario e file. Schema illustrativo generato da ChatGPT, indipendente dal renderer DDTA.*

Entrambe le funzioni di caricamento chiamano `_read(source)`. Il codice effettivo è:

```python
def _read(source: PolicySource) -> Any:
    """Read a YAML file or use an already supplied dictionary."""
    if isinstance(source, (str, Path)):
        with Path(source).open(encoding="utf-8") as stream:
            return yaml.load(stream, Loader=_UniqueLoader)
    return source
```

Una stringa è interpretata come percorso, non come testo YAML. `with` chiude il file al termine della lettura anche in presenza di eccezioni. Un dizionario in memoria viene restituito senza copia; i controlli sulla sua forma spettano alle funzioni chiamanti.

La classe `_UniqueLoader` impedisce la sovrascrittura silenziosa delle chiavi YAML. Una chiave duplicata in un file YAML potrebbe far perdere una classificazione precedente se venisse sovrascritta silenziosamente. La classe deriva da `yaml.SafeLoader` e registra `_mapping` come costruttore delle mappe. Il nucleo della funzione è:

```python
result: dict[Any, Any] = {}
for key, value in node.value:
    name = loader.construct_object(key)
    if name in result:
        raise ValueError(f"Duplicate policy key: {name}")
    result[name] = loader.construct_object(value)
return result
```

Per `codes: [A]` seguito da una seconda chiave `codes: [B]`, il primo passaggio inserisce `codes`; il secondo trova la chiave già presente e solleva `ValueError`. Nessun catalogo viene restituito. Il controllo si applica anche alle mappe annidate, come `severity`. Non può recuperare duplicati già persi durante la costruzione di un dizionario Python.

`_read` non intercetta errori di apertura o sintassi: li propaga al chiamante. Il caricatore YAML non valida il significato della politica; questa è una responsabilità di `load_policy`.

## 5. Validazione del catalogo: `load_catalog`

Requisiti: DG-CFG-01, DG-CFG-03.

Dopo `_read`, la funzione verifica che il dato sia un dizionario con la sola chiave `codes`, che il valore sia una lista e che ogni elemento sia una stringa non vuota dopo `strip()`. Infine confronta la lunghezza della lista con quella dell'insieme dei suoi elementi.

```python
codes = data["codes"]
if not isinstance(codes, list) or not all(
    isinstance(code, str) and code.strip() for code in codes
):
    raise ValueError("Invalid diagnostic catalog codes")
if len(set(codes)) != len(codes):
    raise ValueError("Duplicate diagnostic catalog code")
return frozenset(codes)
```

| Dato `codes` | Controllo | Esito |
|---|---|---|
| `["A", "B"]` | 2 elementi, 2 distinti | `frozenset({"A", "B"})` |
| `["A", "A"]` | 2 elementi, 1 distinto | `ValueError` |
| `[" "]` | Stringa vuota dopo `strip()` | `ValueError` |
| `"A"` | Non è una lista | `ValueError` |
| `[]` | Nessun elemento invalido o duplicato | `frozenset()` |

`strip()` serve al controllo di non-vuotezza: il codice originale non viene normalizzato. L'insieme è immutabile e non conserva un ordine contrattuale. Questo evita che il chiamante aggiunga accidentalmente un codice al catalogo già validato e consente ricerche di appartenenza mediamente costanti.

## 6. Validazione della politica: `load_policy`

Requisiti: DG-CFG-02, DG-CFG-03, DG-CLS-02.

La firma effettiva è `load_policy(source: PolicySource, *, catalog: set[str] | frozenset[str]) -> Policy`. Il simbolo `*` obbliga a passare `catalog` per nome. La funzione riceve il catalogo dal chiamante; non lo ricarica e non assume alcun catalogo predefinito.

Dopo `_read`, verifica esattamente i campi `record`, `id`, `version`, `severity`. Controlla che `record` valga `diagnostic-policy`, che `id` sia una stringa non vuota, che `version` sia un intero positivo e che `severity` sia un dizionario. `type(policy["version"]) is int` esclude esplicitamente `True` e `False`, che in Python sono anche istanze di `int`.

La seconda parte controlla ogni voce della mappa:

```python
for code, level in policy["severity"].items():
    if code not in catalog:
        raise ValueError(f"Unknown diagnostic code in policy: {code}")
    if not isinstance(level, str) or level not in LEVELS:
        raise ValueError(f"Invalid severity for {code}: {level}")
return cast(Policy, policy)
```

Con `catalog = frozenset({"A", "B"})`, la voce `A: warning` passa entrambi i controlli. `C: warning` fallisce il primo; `A: critical` fallisce il secondo. Una mappa vuota passa: non esiste un controllo che richieda una voce per ogni codice catalogato.

`Policy` è un `TypedDict`: aiuta gli strumenti di analisi statica a conoscere le chiavi e i tipi. `cast(Policy, policy)` non esegue conversioni o validazioni a runtime: le verifiche precedenti sono indispensabili. Se la sorgente è un dizionario, il risultato è lo stesso oggetto (`policy is policy_source` è vero). Il chiamante deve quindi evitare modifiche non validate e richiamare `load_policy` dopo una riparazione della configurazione.

## 7. Algoritmo di classificazione: `classify`

Requisiti: DG-CLS-01, DG-CLS-02, DG-CLS-03.

![Rami della classificazione](figures/diagnostic-classification-internals/03-classificazione.svg)

*Figura 3 — Due rami della funzione. Schema illustrativo generato da ChatGPT, indipendente dal renderer DDTA.*

Il corpo effettivo della funzione, senza docstring, è:

```python
code = finding["code"]
finding["policy"] = policy["id"]
if code in policy["severity"]:
    finding.update(
        severity=policy["severity"][code], classificationStatus="classified",
    )
    # Classification may be reapplied to the same finding after a repair.
    finding.pop("configurationError", None)
else:
    finding.update(
        severity="error",
        classificationStatus="missing",
        configurationError={
            "code": "DDTA-DIAG-MISSING-CLASSIFICATION",
            "message": f"Add a severity classification for {code} to {policy['id']}.",
        },
    )
return finding
```

### 7.1 Percorso normale

Nell'esempio della sezione 3, il finding ha codice A. Dopo la lettura del codice, la funzione aggiunge `policy: EXAMPLE`. La ricerca di A nella mappa restituisce `warning`. `update` aggiunge o sovrascrive i metadati; `pop(..., None)` elimina un eventuale errore precedente senza sollevare un'eccezione se il campo non esiste. `return finding` restituisce l'oggetto ricevuto.

```python
assert result is finding
assert result["severity"] == "warning"
assert result["classificationStatus"] == "classified"
assert result["evidence"] == {"count": 1}
```

### 7.2 Classificazione mancante e riparazione

Il chiamante produce ora un finding B. La politica iniziale contiene solo A.

```python
other = {"code": "B", "evidence": {"count": 2}}
evidence = other["evidence"]
classify(other, policy)
```

Risultato:

```python
{
    "code": "B",
    "evidence": {"count": 2},
    "policy": "EXAMPLE",
    "severity": "error",
    "classificationStatus": "missing",
    "configurationError": {
        "code": "DDTA-DIAG-MISSING-CLASSIFICATION",
        "message": "Add a severity classification for B to EXAMPLE.",
    },
}
```

Il ramo non solleva un'eccezione: restituisce il finding con un errore di configurazione. Il chiamante può correggere la politica e riclassificare:

```python
repaired_source = {**policy_source, "severity": {"A": "warning", "B": "hint"}}
repaired = load_policy(repaired_source, catalog=catalog)
classify(other, repaired)
assert other["severity"] == "hint"
assert other["classificationStatus"] == "classified"
assert "configurationError" not in other
assert other["evidence"] is evidence
```

Non è necessario ripetere l'analisi del motore: le evidenze non sono state modificate. La stessa logica di fallback si applica anche a un codice non catalogato, se non presente nella mappa: `classify` non riceve il catalogo e non può distinguere le due situazioni. La provenienza del finding resta responsabilità del chiamante.

### 7.3 Identità degli oggetti e precondizioni

Il classificatore modifica soltanto i quattro metadati riservati (`policy`, `severity`, `classificationStatus`, `configurationError`). Non copia la politica o l'evidenza, non interpreta i dati arbitrari e non decide se interrompere un'operazione. Per conservare una versione non classificata del dizionario si può passare `finding.copy()`; una copia superficiale condivide comunque le strutture annidate. Per isolarle anche da altre modifiche del chiamante si può usare `copy.deepcopy`.

La funzione assume un finding con chiave `code` utilizzabile nella ricerca e una politica validata. Non è un validatore generale di finding: una chiave `code` assente produce `KeyError`. Non si tratta dello stesso caso di una classificazione mancante per un codice presente.

## 8. Errori, costo e limiti

| Situazione | Dove emerge | Comportamento |
|---|---|---|
| File inesistente | `_read` | `FileNotFoundError` |
| YAML sintatticamente invalido | `_read` / PyYAML | `yaml.YAMLError` |
| Chiave YAML duplicata | `_mapping` | `ValueError` |
| Catalogo o politica non validi | API di caricamento | `ValueError` |
| Codice senza severità | `classify` | Finding con stato `missing` |
| Finding privo di `code` | `classify` | `KeyError` (precondizione violata) |

Con n codici e m classificazioni, i controlli sui dati Python richiedono tempo mediamente O(n) per il catalogo e O(m) per la politica (catalogo già caricato); il parsing YAML ha un costo aggiuntivo dipendente dal documento. Il catalogo usa O(n) memoria. La classificazione richiede mediamente O(1) ricerche e aggiornamenti nella mappa, trascurando il costo della costruzione del messaggio e la lunghezza delle stringhe. Non attraversa le evidenze. Non ci sono inferenze, ereditarietà delle politiche o dipendenze da motori specialistici.

## 9. Test e manutenzione

La suite di test verifica la corrispondenza tra le regole della specifica funzionale e il comportamento delle API pubbliche, sia per le configurazioni in memoria sia per quelle caricate da file YAML. Le verifiche comprendono i casi nominali, le configurazioni non valide, la riclassificazione e la conservazione delle evidenze e dell'identità dell'oggetto restituito.

| Comportamento verificato | Test esistente in `tests/test_policy.py` | Requisiti |
|---|---|---|
| Catalogo valido e duplicati | `test_catalog_validation` | DG-CFG-01 |
| Politiche con severità o metadati invalidi | `test_policy_validation` | DG-CFG-02 |
| File mancante e chiavi duplicate | `test_file_and_duplicate_keys` | DG-CFG-03 |
| Cambiare severità senza modificare evidenze | `test_policy_switch` | DG-CLS-01, DG-CLS-03 |
| Correggere una politica incompleta | `test_missing_and_repair` | DG-CLS-02, DG-CLS-03 |
| Usare codici di un motore esterno | `test_new_catalog` | DG-CFG-01, DG-CFG-02, DG-CLS-01 |

Dalla cartella `tools/diagnostic-tool` del framework, in un ambiente Python con PyYAML disponibile:

```powershell
python -m unittest discover -s tests -v
```

I test non importano Contracts né RDFLib. Gli esempi di questa guida integrano i test esistenti, ma non costituiscono nuovi test automatici del package. Per manutenere il componente si preservano le API pubbliche e i riferimenti DG. Un nuovo codice diagnostico richiede soltanto configurazione nel motore; una modifica dello schema o della semantica della classificazione richiede invece revisione della specifica, implementazione e test.

## Evidenze semantiche

`ddta_diagnostics/evidence.py` dichiara `RdfTerm`, `SemanticEvidence`, `GraphRole`, `Focus`, `EvidenceRole` e `validate_evidence()`. Il modulo non importa RDFLib, non accede al filesystem e non conosce i codici di un dominio. Valida struttura, discriminanti, metadati dei letterali, ruolo e focus, senza normalizzare i termini. Non verifica la presenza della tripla nel grafo: questa responsabilità appartiene al produttore e al consumatore del relativo snapshot. `policy.py` rimane invariato. `test_evidence.py` verifica i record validi, il rifiuto delle strutture non conformi e l'invarianza durante la riclassificazione (DG-EVD-01–07).
