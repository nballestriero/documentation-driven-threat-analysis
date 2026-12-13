# DDTA — Utilizzo del servizio YAML

## Dipendenze e importazione

Il servizio richiede Python 3.11+ e PyYAML 6. È disponibile in `tools/common/ddta_yaml`; non richiede RDFLib, ontologie, motori o editor. Dal percorso `tesiStabile`:

```powershell
python -m pip install -e .\tools\common
```

In alternativa, per eseguire i sorgenti senza installazione, includere la directory `tools/common` in `PYTHONPATH`. I worker e il verificatore del framework impostano già i percorsi comuni. L'installazione dei package Ontology Tool e Diagnostic Tool include il package locale `ddta-yaml` come dipendenza esplicita: installare i package locali insieme, secondo le rispettive guide. Non è necessario installare il servizio separatamente per il runner candidato con i percorsi configurati.

## API

```python
from ddta_yaml import YAMLKeyError, load_yaml

record = load_yaml("module: core\nstatus: approved\n", key_policy="string")
assert record == {"module": "core", "status": "approved"}

try:
    load_yaml("status: approved\nstatus: proposed\n", key_policy="string")
except YAMLKeyError as exc:
    assert exc.reason == "duplicate"
    assert exc.key == "status"
    assert (exc.line, exc.column) == (2, 1)
```

`load_yaml(source, *, key_policy="hashable", eager=False)` accetta il contenuto, non un nome file. Il valore restituito può essere una mappa, lista, scalare o altro tipo SafeLoader; la validazione del formato è responsabilità del chiamante. Il documento vuoto restituisce `None`.

```python
from pathlib import Path
from ddta_yaml import load_yaml

with Path("policy.yaml").open(encoding="utf-8-sig") as stream:
    value = load_yaml(stream, key_policy="string")
    assert not stream.closed
```

Il chiamante sceglie la codifica, l'origine e il contesto dell'errore. Per la normale configurazione documentale con soli nomi testuali scegliere `string`. Quando un contratto ammette chiavi Python hashable scegliere `hashable`. Per un profilo che richiede costruzione immediata degli oggetti annidati scegliere `eager=True`.

## Consumatori

| Componente | Politica | Costruzione | Errore di dominio |
|---|---|---|---|
| Ontology Tool | `hashable` | immediata | `OntologySourceError` |
| Patterns Tool | `string` | differita | `ConfigError` |
| SHACL, caricamento delle trasformazioni | `hashable` | differita | `ValueError` per chiavi invalide |
| Diagnostic Tool | `hashable` | differita | `ValueError` per chiavi invalide |
| SECURITY, cataloghi e SEC-POL | `string` | differita | `ValueError`; contesto del file per i cataloghi |

Le eccezioni sintattiche PyYAML sono adattate secondo il contratto di ciascuna API. Le mappe ottenute non sono un modello DDTA validato. Il servizio non salva o aggiorna dichiarazioni.
