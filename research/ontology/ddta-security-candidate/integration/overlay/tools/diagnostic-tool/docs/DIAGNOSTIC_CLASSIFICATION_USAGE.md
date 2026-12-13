# DDTA — Utilizzo della classificazione diagnostica

## 1. Installazione e interfaccia

La libreria richiede Python 3.11 o successivo e PyYAML; non richiede RDFLib, ontologie, Contracts o VS Code. Da `tools/diagnostic-tool`:

```powershell
python -m pip install -e ../common -e .
python -m unittest discover -s tests -v
```

È possibile eseguire i sorgenti senza installazione impostando `PYTHONPATH` alle directory `tools/common` e `tools/diagnostic-tool`, se PyYAML è già disponibile. Per un’integrazione stabile è preferibile installare il package.

```python
from ddta_diagnostics import load_catalog, load_policy, classify

catalog = load_catalog({"codes": ["EXAMPLE-MISSING"]})
policy = load_policy({
    "record": "diagnostic-policy",
    "id": "EXAMPLE-DESIGN",
    "version": 1,
    "severity": {"EXAMPLE-MISSING": "warning"},
}, catalog=catalog)
finding = {"code": "EXAMPLE-MISSING", "evidence": {"subject": "urn:example:A"}}
result = classify(finding, policy)
assert result is finding
assert result["severity"] == "warning"
assert result["evidence"]["subject"] == "urn:example:A"
```

L’API `load_catalog(source)` restituisce un `frozenset[str]`. `load_policy(source, *, catalog=...)` restituisce una `Policy` validata. `source` può essere un percorso stringa, `Path` o dizionario in memoria; un dizionario valido non viene copiato. `classify(finding, policy)` aggiorna il dizionario ricevuto e lo restituisce. Per classificare molte situazioni, invocare la funzione per ciascuna; non è necessario ricaricare il file a ogni finding.

## 2. Configurazione YAML

`catalog.yaml`:

```yaml
codes:
  - EXAMPLE-MISSING
```

`policy.yaml`:

```yaml
record: diagnostic-policy
id: EXAMPLE-DESIGN
version: 1
severity:
  EXAMPLE-MISSING: warning
```

```python
from ddta_diagnostics import load_catalog, load_policy, classify
catalog = load_catalog("catalog.yaml")
policy = load_policy("policy.yaml", catalog=catalog)
print(classify({"code": "EXAMPLE-MISSING", "evidence": {}}, policy))
```

Per rendere la stessa situazione un errore, modificare soltanto la mappa YAML e ricaricarla. Se il codice manca, il risultato ha `severity: error`, `classificationStatus: missing` e `configurationError` che indica cosa aggiungere. Dopo la correzione, la riclassificazione elimina il metadato di errore e conserva le evidenze. Una severità non valida o un codice sconosciuto nella politica è rifiutato con `ValueError`; una lettura fallita produce `OSError` (anche `FileNotFoundError`), la sintassi YAML non valida `yaml.YAMLError`. La chiave `code` del finding è obbligatoria. La decisione di interrompere un workflow resta al chiamante.

## 3. Uso da un altro motore

Il motore mantiene il proprio catalogo, genera le evidenze in modo indipendente, carica una politica esplicitamente selezionata e classifica i findings. Non importa moduli di altri motori. Per cambiare la conoscenza o il criterio di riconoscimento non si modifica il classificatore. Si veda la [specifica](DIAGNOSTIC_CLASSIFICATION.md) per i requisiti e la [guida interna](DIAGNOSTIC_CLASSIFICATION_INTERNALS.md) per la manutenzione.

## 4. Evidenze semantiche

Un motore può aggiungere `semanticEvidence` al proprio finding, usando `validate_evidence(record)` per validare i singoli record. La libreria non interpreta RDF né riconosce la situazione. Esempio di un valore non valido:

```json
{
  "kind": "triple",
  "graph": "project",
  "subject": {"kind": "iri", "value": "urn:demo:Result"},
  "predicate": "https://w3id.org/ddta/core#maxOccurs",
  "object": {"kind": "iri", "value": "urn:demo:Pressure"},
  "focus": "object"
}
```

Il record è aggiunto all'elenco di evidenze, insieme agli eventuali record correlati. `classify()` continua a modificare soltanto la classificazione. Il chiamante può utilizzare le evidenze per un report o per localizzare le dichiarazioni nell'editor.
