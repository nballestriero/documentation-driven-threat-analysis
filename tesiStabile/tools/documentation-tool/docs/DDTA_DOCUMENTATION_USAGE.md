# DDTA — Utilizzo del Documentation Tool

## 1. Finalità e perimetro

Il Document Schema Loader acquisisce le schede normative della [guida documentale](DDTA_DOCUMENTATION.md) e restituisce contratti effettivi interrogabili. L'utilizzatore può consultare formati identificativi, campi, sezioni, categorie padre ammesse, condizioni di verifica e la specifica del documento speciale. Il servizio non verifica ancora file progettuali, non li modifica e non esegue RDF o query.

## 2. Dipendenze e uso da sorgente

Sono richiesti Python 3.11 o successivo e i servizi comuni distribuiti con DDTA. La distribuzione `ddta-yaml` include Markdown Service e YAML Service. Da `tesiStabile` in PowerShell, in un ambiente Python già predisposto per il framework:

```powershell
$env:PYTHONPATH = "$PWD\tools\common;$PWD\tools\documentation-tool"
python -B -m unittest discover -s .\tools\documentation-tool\tests -v
```

Il comando imposta il percorso di ricerca Python nella sessione corrente; in un ambiente con altri moduli DDTA conviene ripristinare il valore precedente dopo l'esecuzione. Le dipendenze possono essere installate, in un ambiente dedicato, con `python -m pip install .\tools\common .\tools\documentation-tool`. L'API richiede esplicitamente il percorso della guida normativa; non ricerca versioni storiche o copie installate della guida.

## 3. Acquisizione e interrogazione

Da `tesiStabile`, dopo avere configurato l'ambiente:

```python
from ddta_documentation import load_schema_file

schema = load_schema_file(
    "tools/documentation-tool/docs/DDTA_DOCUMENTATION.md"
)
print(schema.version)
print(tuple(schema.categories))

contract = schema.category_for_id("DEC-003-FUN")
assert contract is not None
print(contract.parent.categories)
print(contract.identity.sequence_key("DEC-003-FUN"))
print(contract.identity.sequence_key("DEC-003-SEC"))
print(contract.sections.required)
print(contract.metadata["parent"].required)
```

Il contratto effettivo della Decision ammette MR come padre, la chiave è `DEC-003` in entrambi i casi, le sezioni obbligatorie sono Context, Decision e Rationale e `parent` è obbligatorio. Si tratta di interrogazioni della specifica, non di prove di esistenza o conformità dei documenti DEC-003-FUN o DEC-003-SEC.

`category_for_id()` restituisce `None` se nessun pattern ammette l'identità. In caso di corrispondenze multiple non sceglie una categoria. `sequence_key()` restituisce l'identificativo quando non è dichiarato un pattern dedicato. Rifiuta un ID non conforme e segnala come errore normativo una chiave non estraibile da un ID conforme. Non genera nuovi identificativi.

### 3.1 Snapshot Markdown disponibile

```python
from ddta_markdown import parse_text
from ddta_documentation import load_schema_document

# source contiene la revisione completa della guida normativa.
markdown = parse_text(source, source_id="guide-in-memory")
schema = load_schema_document(markdown)
assert schema.document is markdown
```

Il servizio non acquisisce nuovamente il file e non modifica il testo. Gli snapshot restituiti sono immutabili. Per ispezionare la provenienza di una scheda:

```python
contract = schema.categories["FR"]
print(contract.origin.source_id)
print(schema.document.extract(contract.origin.span))
print(schema.document.extract(contract.common_origin.span))
```

Gli intervalli sono offset Unicode semiaperti nella revisione Markdown originale. I contratti effettivi risolvono già `parent`: un campo assente dalla mappa non è ammesso. Il contratto comune conserva invece la definizione di `parent` con requisito non ancora determinato (`None`); usare la mappa effettiva per controllare i documenti.

## 4. Errori

`DocumentSchemaError` distingue un errore della guida normativa da un errore del progetto. L'eccezione espone `field`, `origin` e, quando disponibili, `related_origins`. Gli errori di lettura e decodifica del file non vengono mascherati da errori di conformità. Un errore rilevato durante l'acquisizione impedisce la restituzione dello snapshot; non è previsto un fallback a una vecchia specifica. Per espressioni regolari arbitrarie, i controlli di ambiguità effettiva e di estrazione della chiave avvengono anche durante l'interrogazione degli ID, come descritto nella specifica DS-09.

```python
from ddta_documentation import DocumentSchemaError, load_schema_file

try:
    schema = load_schema_file("tools/documentation-tool/docs/DDTA_DOCUMENTATION.md")
except DocumentSchemaError as exc:
    print(exc.field, exc.origin.source_id, exc.origin.span)
    raise
```

Il loader non decide la severità delle diagnostiche dell'editor e non fabbrica una localizzazione di una singola proprietà quando dispone soltanto dell'intervallo del fence. Eventuali coordinate nel messaggio del parser YAML sono relative al contenuto YAML, non al documento Markdown.

## 5. Estensione

Aggiungere una scheda `documentType` coerente con il linguaggio supportato, dichiarando una categoria non duplicata, un'identità e una cartella distinte, i riferimenti di gerarchia e le regole di struttura. Il loader acquisisce la scheda senza conoscere la categoria per nome. La prova automatica di estensione aggiunge una categoria sintetica in memoria, senza modificare la guida reale. Non introdurre nuove chiavi normative prima di averne definito significato, supporto e verifiche.

## 6. Verifica

Dalla radice `tesiStabile`, `python -B .\verify_framework.py` esegue anche la suite del Documentation Tool insieme alle altre suite della distribuzione. L'esecuzione locale del loader non equivale a una qualificazione GUI o dei futuri validatori.
