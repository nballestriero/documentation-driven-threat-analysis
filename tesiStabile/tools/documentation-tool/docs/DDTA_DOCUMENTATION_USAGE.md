# DDTA — Utilizzo del Documentation Tool

## 1. Finalità e perimetro

Il Document Schema Loader acquisisce le schede normative della [guida documentale](DDTA_DOCUMENTATION.md) e restituisce contratti effettivi interrogabili. L'utilizzatore può consultare formati identificativi, campi, sezioni, categorie padre ammesse, condizioni di verifica e la specifica del documento speciale. L'acquisizione singola osserva file progettuali o buffer, senza verificarne la conformità. I servizi non modificano i file e non eseguono RDF o query.

## 2. Dipendenze e uso da sorgente

Sono richiesti Python 3.11 o successivo e i servizi comuni distribuiti con DDTA. La distribuzione `ddta-yaml` include Markdown Service e YAML Service. Dalla radice della distribuzione DDTA in PowerShell, in un ambiente Python già predisposto per il framework:

```powershell
$env:PYTHONPATH = "$PWD\tools\common;$PWD\tools\diagnostic-tool;$PWD\tools\documentation-tool"
python -B -m unittest discover -s .\tools\documentation-tool\tests -v
```

Il comando imposta il percorso di ricerca Python nella sessione corrente; in un ambiente con altri moduli DDTA conviene ripristinare il valore precedente dopo l'esecuzione. Le dipendenze possono essere installate, in un ambiente dedicato, con `python -m pip install .\tools\common .\tools\diagnostic-tool .\tools\documentation-tool`. Il Diagnostic Service comune è richiesto dalla distribuzione 0.8.0. L'API richiede esplicitamente il percorso della guida normativa; non ricerca versioni storiche o copie installate della guida.

## 3. Acquisizione e interrogazione

Dalla radice della distribuzione DDTA, dopo avere configurato l'ambiente:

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

Dalla radice della distribuzione DDTA, `python -B .\verify_framework.py` esegue anche la suite del Documentation Tool insieme alle altre suite della distribuzione. L'esecuzione delle suite standalone non equivale a una qualificazione GUI.

## 7. Osservare un documento progettuale

L'API `acquire_document` riutilizza lo snapshot di Markdown, anche quando il buffer contiene testo non ancora salvato.

```python
from ddta_documentation import acquire_document, load_schema_file
from ddta_markdown import parse_text

schema = load_schema_file(
    "tools/documentation-tool/docs/DDTA_DOCUMENTATION.md"
)
text = (
    "```yaml ddta-document\n"
    "id: FR-018\n"
    "title: Confronto OCR\n"
    "status: approved\n"
    "parent: DEC-004-FUN\n"
    "```\n\n"
    "# Confronto OCR\n"
)
document = parse_text(text, source_id="buffer:FR-018")
record = acquire_document(
    schema, document, project_path="FR/FR-018.md",
)
print(record.identifier)
print(record.metadata["parent"])
print(record.declared_type.identity.directory)
assert record.document is document
```

Per una sorgente fisica già identificata dal chiamante:

```python
from ddta_documentation import acquire_document_file

record = acquire_document_file(
    schema,
    "project/FR/FR-018.md",
    project_path="FR/FR-018.md",
)
```

`project_path` è il percorso logico relativo al progetto, con separatori `/`, anche su Windows. Non deve contenere componenti vuote, `.` o `..`, percorsi assoluti o backslash. Il servizio non verifica che il percorso fisico sia interno al progetto: il chiamante fornisce tale associazione. Un errore di accesso al file o decodifica UTF-8 viene propagato.

| Proprietà | Significato |
|---|---|
| `metadata_blocks` | Tutte le occorrenze del fence metadati, con originale, mapping se leggibile ed eventuale problema d'acquisizione. |
| `metadata`, `identifier` | Unica dichiarazione disponibile e ID stringa scritto; `None` se non determinabili. |
| `declared_type`, `filename_type`, `directory_type` | Tre osservazioni indipendenti; `None` se la relativa informazione non risolve un contratto. |
| `project_document_name` | Presenza del nome del documento speciale, indipendente dalla posizione. |
| `document` | Sorgente, identità, intestazioni, sezioni e liste originali. |
| `turtle_blocks` | Fence di lingua Turtle, anche incompleti, senza parsing RDF. |
| `verification_items` | Voci delle sezioni di verifica dichiarate; non ancora interpretate come condizioni valide. |

In caso di errore YAML, si può visualizzare la fonte direttamente:

```python
for block in record.metadata_blocks:
    if block.problem is not None:
        print(block.problem.kind, block.problem.message)
        print(record.document.extract(block.fence.span))
```

I campi mancanti o non ammessi non sono completati automaticamente, i tipi non vengono corretti e i riferimenti non vengono ancora risolti. Se ci sono più fence di metadati, `metadata` vale `None`, ma tutte le occorrenze restano consultabili. Anche i fence annidati o incompleti restano osservabili, senza mapping interpretato. La distinzione dei documenti candidati e l'indice delle relazioni sono responsabilità del livello di progetto descritto di seguito; l'acquisizione singola non certifica la conformità.

## 8. Costruire l'indice di progetto

L'ingresso da snapshot richiede un insieme esplicito di coppie percorso relativo–revisione. Può essere alimentato da un editor che abbia già acquisito le revisioni; non riapre file.

```python
from ddta_documentation import build_document_index
from ddta_markdown import parse_text

fr = parse_text(
    "```yaml ddta-document\n"
    "id: FR-018\nparent: DEC-004-FUN\n"
    "dependsOn: [FR-019]\n```\n",
    source_id="buffer:FR-018",
)
index = build_document_index(schema, [
    ("FR/FR-018.md", fr),
])
assert index.by_path["FR/FR-018.md"].document is fr
for occurrence in index.by_identifier.get("FR-018", ()):
    print(occurrence.record.project_path, occurrence.effective)
for relation in index.outgoing.get("FR/FR-018.md", ()):
    print(relation.kind, relation.target_id)
```

Per l'uso da sorgente fisica, fornire i percorsi che si intendono acquisire, non un glob o una scansione implicita:

```python
from ddta_documentation import build_document_index_from_files

index = build_document_index_from_files(
    schema, "project",
    ["PROJECT_FRAMING.md", "FR/FR-018.md", "FR/FR-019.md"],
)
for failure in index.source_failures:
    print(failure.project_path, failure.kind, failure.message)
```

I percorsi sono relativi alla radice dichiarata e separati da `/`. Ogni percorso esatto deve comparire una sola volta. I percorsi risolti fuori dalla radice sono rifiutati. Un file illeggibile o non UTF-8 è rappresentato in `source_failures`, non fra i percorsi esclusi. Il chiamante seleziona il perimetro e fornisce un percorso logico per sorgente fisica. L'indice non identifica autonomamente sorgenti non fornite.

| Proprietà | Significato |
|---|---|
| `documents`, `by_path` | Record dei candidati, anche non conformi, e mappa per percorso esatto. |
| `by_identifier` | Tutte le occorrenze stringa scritte, senza scelta di una occorrenza unica. |
| `by_sequence` | Occorrenze con categoria risolta, per coppia (categoria, chiave dichiarata). |
| `relations`, `outgoing` | Riferimenti scritti stringa, ordinati per sorgente, fence, ruolo e lista; mappa per percorso sorgente. |
| `incoming` | Gli stessi riferimenti raggruppati per identificativo scritto di destinazione. |
| `excluded_paths` | Sorgenti lette senza segnali di candidatura. |
| `source_failures` | Sorgenti richieste ma non acquisite. |

Per esempio `index.by_sequence.get(("DEC", "DEC-003"), ())` conserva entrambe le occorrenze quando esistono DEC-003-FUN e DEC-003-SEC. Una singola dichiarazione disponibile è indicata da `occurrence.effective`; la conformità dell'ID non è comunque garantita. Un caso con più dichiarazioni rimane rappresentato da più occorrenze non effettive. Le mappe non vengono modificate dal chiamante.

```python
for relation in index.incoming.get("FR-019", ()):
    print(relation.source.project_path, relation.kind)
    print(relation.source.document.extract(relation.block.fence.span))
```

L'indice inverso non certifica che FR-019 esista o sia un target unico. Le voci di relazione indicano un ruolo, il target scritto, la sorgente, il fence e, per una dipendenza in lista, l'indice originale. Sono conservati anche duplicati, autoriferimenti e cicli senza visite ricorsive. Valori di tipo errato rimangono nei metadati originali senza diventare riferimenti inventati. Le interrogazioni definite di seguito operano su queste evidenze; i controlli specialistici rimangono separati.

## 9. Interrogare e risolvere sullo snapshot

Le ricerche elementari restituiscono tuple immutabili. Le chiavi sono esatte; non è effettuata una seconda acquisizione.

```python
# Selezione per categoria dichiarata effettiva
documents = index.find_documents(category="FR")

# Ispezione di una possibile collocazione errata
documents_by_folder = index.find_documents(
    category="FR", category_evidence="directory",
)
specific = index.find_documents(project_path="FR/FR-018.md")

# Tutte le occorrenze, anche non effettive
occurrences = index.find_identifier_occurrences("FR-018")
progression = index.find_sequence_occurrences("DEC", "DEC-003")

# Riferimenti scritti (non archi risolti)
parents = index.find_outgoing("FR/FR-018.md", kind="parent")
children_declarations = index.find_incoming(
    "DEC-004-FUN", kind="parent",
)
```

Per le categorie, `category_evidence` ammette `declared` (predefinito), `filename`, `directory` e `any` delle tre osservazioni del record. I filtri di percorso, categoria e `project_document_name` si combinano. Le ricerche di occorrenze e relazioni accettano `effective_only=True` per limitarsi alle singole dichiarazioni utilizzabili; non è un filtro di conformità. Il ruolo delle relazioni è `parent` o `dependsOn`; senza filtro si ottengono entrambi.

```python
result = index.resolve_identifier("DEC-004-FUN")

print(result.status)
print(result.acquisition_complete)
if result.is_resolved:
    print(result.document.project_path)
else:
    for occurrence in result.occurrences:
        print(occurrence.record.project_path, occurrence.block_index)
```

`status` vale `resolved`, `not-observed`, `ambiguous` o `non-effective` secondo §13.5.2 della specifica. La risoluzione non scarta le occorrenze concorrenti neppure quando una sola è effettiva. Un risultato `resolved` indica una sola dichiarazione utilizzabile fra quelle osservate, non validità strutturale né assenza di duplicati non ancora acquisibili. Controllare anche `acquisition_complete` e le evidenze di `source_failures`; il flag non verifica il perimetro globale né la conformità dei mapping YAML.

Quando l'acquisizione fisica è responsabilità di un altro servizio, gli errori possono essere consegnati insieme agli snapshot:

```python
from ddta_documentation import DocumentSourceFailure

partial = build_document_index(
    schema, [("FR/FR-018.md", fr)],
    source_failures=[
        DocumentSourceFailure("FR/FR-019.md", "decode", "invalid UTF-8"),
    ],
)
assert not partial.acquisition_complete
missing = partial.resolve_identifier("FR-019")
assert missing.status == "not-observed"
assert not missing.acquisition_complete
```

I percorsi falliti non sono documenti esclusi e non possono coincidere con uno degli snapshot forniti. La ricerca di sorgenti, la gestione delle revisioni, la navigazione transitiva, la composizione RDF e le diagnostiche restano fuori dal Document Index.

## 10. Validazione locale della struttura

Il profilo locale espone `validate_document_structure(index, project_path)`. L'API usa l'indice creato in precedenza, non la directory fisica, e non acquisisce una seconda versione della guida. Il percorso deve identificare esattamente un candidato indicizzato oppure una sorgente di cui è stato registrato il fallimento.

```python
from ddta_documentation import validate_document_structure

result = validate_document_structure(index, "FR/FR-018.md")
assert result.profile == "local-structure"
print(result.status, result.complete)
for check in result.checks:
    print(check.rule_id, check.status, check.incomplete_reason)
for finding in result.findings:
    print(finding.code, finding.message, finding.field)
    for evidence in finding.evidence:
        print(evidence.project_path, evidence.source_id, evidence.span)
```

Questo esempio presuppone che l'indice contenga il percorso indicato. Lo stato `conform` vale soltanto per i controlli applicabili del profilo attuale; i risultati verificano metadati, identità, H1, H2, struttura dei Turtle e Verification applicabili, non unicità globale, semantica RDF o risoluzione delle relazioni. Lo stato `nonconform` indica una violazione riconosciuta; `not-evaluable` indica che mancano informazioni necessarie e non vi è una violazione già dimostrata nel controllo. `complete` può essere falso anche in presenza di violazioni. I campi di `StructureFinding` non includono severità; si può classificare il risultato separatamente con l'API della sezione 12. Le origini normative sono in `normative_origins`; gli intervalli sorgente sono in code point e possono essere assenti per evidenze puramente di percorso. Un percorso non candidato/sconosciuto genera `ValueError`; una sorgente fallita conserva `source_failure` e non produce violazioni inventate. L'errore di una sorgente diversa non invalida automaticamente i controlli locali su un documento acquisito.

Il Project Framing viene riconosciuto tramite il nome convenzionale dichiarato e segue il contratto locale distinto. L'API locale verifica il divieto di Turtle ma non la presenza del documento nel progetto, che appartiene al profilo di progetto.

### 10.1 Esempi di controlli locali

Per un FR, `## Requirement` e `## Verification` sono obbligatorie nella guida corrente. Due H2 con lo stesso titolo producono `DDTA-DOC-SECTION-DUPLICATE`; un H2 non dichiarato produce `DDTA-DOC-SECTION-UNKNOWN`. Le intestazioni H3 possono organizzare il contenuto. Un H1 diverso dal campo title produce `DDTA-DOC-TITLE-MISMATCH` con entrambe le evidenze.

Una Verification valida, ad esempio:

```markdown
## Verification

- **V01** — Se gli identificativi coincidono, produrre concordanza.
- **V03** — Se differiscono, produrre discordanza.
```

I numeri non devono essere consecutivi. Identificativi ripetuti sono segnalati; un identificativo solo nel testo discorsivo non conta. Il prefisso e il testo iniziale devono stare sulla stessa riga della voce; il resto del testo può proseguire a capo. Le forme ammesse sono definite nella specifica (13.6.2). Il minimo e il pattern derivano dalla guida, non da costanti relative ai FR o SR.

Il controllo Turtle verifica la forma del fence e l'ammissibilità per categoria. Non sostituisce le diagnostiche sintattiche e semantiche degli altri servizi. Un fence non chiuso può rendere alcuni controlli non valutabili senza annullare finding già accertati.

## 11. Validazione strutturale di progetto

Il chiamante deve dichiarare esplicitamente la copertura dell'indice, senza equiparare la leggibilità delle sorgenti alla copertura dell'intero progetto.

```python
from ddta_documentation import validate_project_structure

result = validate_project_structure(index, scope="complete")
assert result.profile == "project-structure"
print(result.scope, result.status, result.complete)
for local in result.documents:
    print(local.project_path, local.status, local.complete)
for check in result.checks:
    print(check.rule_id, check.status, check.incomplete_reason)
for failure in result.source_failures:
    print(failure.project_path, failure.kind, failure.message)
```

Utilizzare `scope="complete"` soltanto quando il chiamante ha enumerato tutte le sorgenti pertinenti del progetto (anche quelle per cui ha registrato un errore). In una selezione documentale utilizzare `scope="partial"`. Due documenti della selezione con lo stesso ID valido producono comunque una violazione; in una selezione priva di duplicati non è possibile certificare l'unicità globale. `result.findings` aggrega le violazioni locali e globali senza modificare gli esiti originali. Se la sorgente al percorso convenzionale del Project Framing non è leggibile, il controllo non inventa il finding di assenza. Un vero Project Framing assente in un perimetro completo è invece una violazione del contratto.

Esempio: `DEC-004-FUN` e `DEC-004-SEC` sono due ID differenti con la stessa chiave di progressione della categoria DEC. Il risultato contiene `DDTA-DOC-SEQUENCE-DUPLICATE` con entrambe le evidenze di dichiarazione. Il nome della categoria, la chiave e le occorrenze sono ricavate dall'indice, non cablate nel validatore.

Una conformità strutturale non afferma che esistano i documenti referenziati, che le relazioni siano lecite o che il modello RDF sia corretto.

## 12. Classificazione diagnostica

Dalla radice della distribuzione DDTA, caricare esplicitamente il catalogo e la politica desiderata tramite il Diagnostic Service:

```python
from pathlib import Path
from ddta_diagnostics import load_catalog, load_policy
from ddta_documentation import classify_structure_findings

config = Path("tools/documentation-tool/diagnostics")
catalog = load_catalog(config / "catalog.yaml")
policy = load_policy(config / "default-policy.yaml", catalog=catalog)
records = classify_structure_findings(result.findings, policy)

for record in records:
    print(record["code"], record["severity"], record["classificationStatus"])
    print(record["evidence"], record["normativeOrigins"])
```

`default-policy.yaml` è la politica di riferimento fornita: le violazioni strutturali accertate sono classificate come errori. È possibile selezionare un'altra politica validata, senza cambiare il riconoscimento o lo stato logico. Se manca una classificazione, il servizio comune restituisce il metadato `configurationError` con codice `DDTA-DIAG-MISSING-CLASSIFICATION`. I record classificati sono dizionari indipendenti, serializzabili in JSON, non diagnostiche LSP già pubblicate. Gli esiti non valutabili sono consultabili nel risultato e non diventano findings inventati.

Gli intervalli sono code point semiaperti o null; null indica evidenza di percorso senza una posizione di testo utilizzabile. Non si usano coordinate inventate per i file mancanti. La stessa API classifica i findings di un singolo documento o quelli dell'intero risultato di progetto.

## 13. Risoluzione delle relazioni documentali

Il servizio riceve un indice già costruito e lo stesso perimetro esplicito utilizzato per i controlli strutturali. Non richiede che lo Structure Validator sia stato eseguito o che i documenti siano già conformi.

```python
from ddta_documentation import resolve_document_references

result = resolve_document_references(index, scope="complete")
print(result.coverage_complete, result.complete)
for item in result.references:
    relation = item.relation
    print(relation.source.project_path, relation.kind,
          relation.target_id, item.status)
    print(relation.block.fence.span, relation.item_index)
    if item.target is not None:
        for occurrence in item.target.occurrences:
            print(occurrence.record.project_path, occurrence.block.fence.span)
        if item.target.document is not None:
            print("Observed target:", item.target.document.project_path)
    for occurrence in item.excluded_targets:
        print("Excluded project framing:", occurrence.record.project_path)
```

Per una vista limitata a un ramo documentale utilizzare `scope="partial"`. Le occorrenze restano nello stesso ordine dell'indice, anche quando due voci della stessa lista riportano lo stesso identificativo; `item_index` è la posizione a partire da zero nella lista YAML, non un offset di testo.

`resolved` significa che si osserva un target ordinario unico e utilizzabile, non che la relazione rispetti tutte le regole del contratto. `missing` richiede copertura sufficiente. `ambiguous` conserva tutte le dichiarazioni concorrenti senza scegliere un target. `non-effective` conserva la dichiarazione priva di mapping utilizzabile. `not-evaluable` indica assenza di informazioni sufficienti; `not-applicable` identifica un'occorrenza che non partecipa alla risoluzione relazionale. Le ragioni sono consultabili in `item.reason`. Le sorgenti fallite e i percorsi con identità irrisolta rimangono nel risultato.

Si può consultare lo snapshot originale senza alcuna rilettura: `relation.source.document` e `occurrence.record.document` forniscono il testo sorgente e le relative coordinate. La sola risoluzione non assegna severità, non giudica incompatibilità di categorie, autoriferimenti o cicli e non pubblica diagnostiche nell'editor. Non usare `complete` come dichiarazione di conformità relazionale.


## 14. Compatibilità e autoriferimenti

Riutilizzare il risultato `resolution` senza ricostruire l'indice:

```python
from ddta_documentation import (
    check_reference_constraints, resolve_document_references,
)

resolution = resolve_document_references(index, scope="complete")
checks = check_reference_constraints(resolution)

for check in checks:
    reference = check.reference
    relation = reference.relation
    print(relation.source.identifier, relation.kind, relation.target_id)
    print(reference.status, check.parent_category, check.self_reference)
    if check.parent_category == "nonconform":
        print("Allowed:", relation.source.declared_type.parent.categories)
        print("Observed:", reference.target.document.declared_type.category)
    if check.self_reference == "nonconform":
        print("Self-reference:", relation.block.fence.span)
```

Esempi su documenti ordinari con metadati effettivi e target presenti e univoci (salvo indicazione diversa):

| Sorgente | Relazione | Destinazione | Risoluzione | Categoria padre | Autoriferimento |
|---|---|---|---|---|---|
| FR-018 | parent | DEC-004-FUN | resolved | conform | conform |
| FR-018 | parent | MR-002 | resolved | nonconform | conform |
| FR-018 | parent | MR-002 assente, perimetro completo | missing | not-evaluable | conform |
| FR-018 | parent | FR-018 | resolved | nonconform | nonconform |
| FR-018 | dependsOn | MR-002 | resolved | not-applicable | conform |
| FR-018 | dependsOn | FR-018 (ID ambiguo) | ambiguous | not-applicable | nonconform |

L'ultimo caso non attribuisce il riferimento a uno dei documenti concorrenti: riconosce soltanto l'uguaglianza tra gli ID scritti. Nei primi due casi, anche `scope="partial"` permette di confrontare le categorie osservate; non dimostra però l'unicità globale. Una lista `dependsOn` con due elementi uguali mantiene entrambe le occorrenze, mentre l'eventuale violazione di unicità locale è già del validatore strutturale.

Tutti gli esiti sono riferiti alla singola regola. Conservare `resolution` per le informazioni di copertura e risoluzione. Non usare il valore `conform` di un singolo vincolo come prova di conformità complessiva. In particolare il confronto degli ID può escludere l'autoriferimento anche in presenza di un target assente. Per i cicli gerarchici, l’aggregazione dei finding e la classificazione usare le API della sezione 15.


## 15. Validazione relazionale di progetto

Il chiamante può utilizzare il risultato del resolver già disponibile per la sola visita gerarchica:

```python
from ddta_documentation import find_hierarchy_cycles

for cycle in find_hierarchy_cycles(resolution):
    print("Parent cycle:", cycle.project_paths)
    for reference in cycle.references:
        print(reference.relation.source.identifier,
              reference.relation.target_id,
              reference.relation.block.fence.span)
```

Per eseguire tutti i controlli relazionali, invece, utilizzare direttamente la Facade (non è necessario chiamare prima la risoluzione o lo Structure Validator):

```python
from ddta_documentation import validate_project_relations

result = validate_project_relations(index, scope="complete")
print(result.profile, result.status, result.complete)
print(result.coverage_complete, result.cycle_complete)
for failure in result.source_failures:
    print(failure.project_path, failure.kind, failure.message)
for finding in result.findings:
    print(finding.rule_id, finding.code, finding.message)
    for item in finding.evidence:
        print(item.role, item.project_path, item.span, item.item_index)
```

Dichiarare complete soltanto se è noto il perimetro completo del progetto. Usare partial per una selezione documentale. Una gerarchia con due FR che si indicano reciprocamente come parent produce un finding per ciascuna incompatibilità del padre e un singolo finding di ciclo con entrambe le occorrenze. Un arco verso se stessi produce il finding di autoriferimento, senza un secondo finding di ciclo. Un ciclo composto soltanto da dependsOn distinti non è una violazione.

| Caso | Stato | complete |
|---|---|---|
| Gerarchia risolta, aciclica, tutti i vincoli rispettati | conform | true |
| Ciclo osservato, tutti i riferimenti valutabili | nonconform | true |
| Padre assente in perimetro completo e utilizzabile | nonconform | false |
| Dipendenza assente in perimetro completo e utilizzabile, altri vincoli valutabili | nonconform | true |
| Target ordinario osservato ma non effettivo | nonconform | false |
| Selezione parziale senza violazioni accertate | not-evaluable | false |
| Selezione parziale con ciclo osservato | nonconform | false |

Una violazione di risoluzione non crea automaticamente una violazione di compatibilità. Gli errori di struttura rimangono a carico del validatore strutturale; ad esempio una relazione con un campo vietato non è un arco valutabile. La property `result.resolution.unresolved_identity_paths` e le osservazioni dei riferimenti permettono di esaminare le ragioni dell'incompletezza.

### 15.1 Classificazione esplicita

Dalla radice della distribuzione DDTA selezionare il catalogo e la politica relazionale tramite il Diagnostic Service comune:

```python
from pathlib import Path
from ddta_diagnostics import load_catalog, load_policy
from ddta_documentation import classify_relation_findings

config = Path("tools/documentation-tool/diagnostics")
catalog = load_catalog(config / "relations-catalog.yaml")
policy = load_policy(config / "relations-default-policy.yaml",
                     catalog=catalog)
records = classify_relation_findings(result.findings, policy)
for record in records:
    print(record["code"], record["severity"],
          record["classificationStatus"])
    for evidence in record["evidence"]:
        print(evidence["role"], evidence["projectPath"], evidence["span"])
```

Le politiche strutturale e relazionale sono distinte e non duplicano codici. La severità viene attribuita dopo il riconoscimento; la scelta di una politica diversa non modifica result.status o result.complete. I record espongono i ruoli reference, target ed excluded-target, l'ID dichiarato, l'ID scritto del riferimento per le sorgenti, gli indici logici e l'effettività, oltre ai consueti intervalli originali e origini normative. Per un ciclo si restituisce un solo record con le evidenze di ciascuna occorrenza parent. La posizione è l'intero fence Markdown originale, non un intervallo YAML puntuale. L'adattamento LSP, la qualificazione GUI e la selezione delle policy nell'editor sono attività successive.


## 16. Navigazione documentale esplicita (DOC-04B1)

Dopo aver acquisito l'indice, preparare una vista riutilizzabile per tutte le interrogazioni sulla stessa revisione:

```python
from ddta_documentation import build_document_navigation, walk_documents

navigation = build_document_navigation(index, scope="complete")
# Il percorso dell'MR deve esistere esattamente nell'indice.
result = walk_documents(navigation, ("MR/MR-002.md",),
                        direction="descendants", max_depth=1)
for visit in result.visits:
    print(visit.depth, visit.record.identifier, visit.record.project_path)
    print(visit.record.document.source_id)
for check in result.blocked:
    ref = check.reference
    print(ref.status, check.parent_category, check.self_reference)
    print(ref.relation.source.project_path, ref.relation.block.fence.span)
```

All'aumentare della profondità si include ulteriore dettaglio, senza cambiare o riscrivere le fonti. Esempio illustrativo: MR-002 ha due Decision DEC-004-FUN e DEC-005-SEC; la prima ha FR-018 e il relativo SR-004. Tutti gli archi parent dell'esempio sono compatibili e risolti.

| Sorgente | Direzione | Profondità | Documenti raggiunti |
|---|---|---|---|
| MR-002 | descendants | 0 | MR-002 |
| MR-002 | descendants | 1 | MR-002, entrambe le Decision |
| DEC-004-FUN | descendants | 2 | DEC-004-FUN, FR-018, SR-004 |
| FR-018 | ancestors | None | FR-018, DEC-004-FUN, MR-002 |

Per seguire una dipendenza esplicitamente dichiarata si usa `dependencies`; per trovare chi dipende dal documento di partenza, `dependents`. Le due navigazioni gerarchiche non seguono dependsOn e le due navigazioni delle dipendenze non seguono parent. Le visite inverse non inventano nuove dichiarazioni.

È possibile fornire più percorsi iniziali nella stessa direzione. La distanza è la minima da una qualsiasi delle sorgenti. Non passare un ID o una stringa singola al posto della collezione di percorsi. Per ottenere il record a partire da un ID, consultare prima `index.resolve_identifier(id)` e verificare la disponibilità e l'ambito del risultato; in caso di ambiguità non scegliere automaticamente uno dei file.

```python
vertical_up = walk_documents(navigation, ("FR/FR-018.md",),
                             direction="ancestors", max_depth=None)
vertical_down = walk_documents(navigation, ("FR/FR-018.md",),
                               direction="descendants", max_depth=1)
# Due viste distinte: nessuna discesa implicita negli altri rami dell'MR.
print(vertical_up.documents, vertical_down.documents)
print(navigation.resolution.scope, navigation.resolution.coverage_complete)
for failure in navigation.resolution.source_failures:
    print(failure.project_path, failure.message)
```

Con `scope="partial"` non dichiarare l'assenza di identità non osservate. Le visite mantengono le sorgenti esatte e le evidenze; `result.boundary` indica i documenti non espansi perché al limite di profondità. Un riferimento incompatibile, ambiguo o non effettivo non estende automaticamente la visita. I riferimenti in ingresso non risolti si possono consultare direttamente nell'indice per ID scritto; non costituiscono collegamenti inversi certi. Per il giudizio di conformità si usano i due validatori indipendenti.

La selezione metodologica e i filtri di natura funzionale o di sicurezza sono descritti nei §17–20. Questa API non produce Turtle, Mermaid, report o modifiche ai file. Per ogni nuovo snapshot del progetto il chiamante prepara una nuova vista; non esiste cache implicita.


## 17. Composizione delle selezioni e filtri di categoria (DOC-04B2.1)

Dopo aver preparato una vista di navigazione (sezione 16), si possono unire sorgenti selezionate direttamente e una o più visite eseguite separatamente. Per esempio, un contesto verticale centrato sul FR-018:

```python
from ddta_documentation import select_documents, walk_documents

seed = ("FR/FR-018.md",)
up = walk_documents(navigation, seed, direction="ancestors", max_depth=None)
down = walk_documents(navigation, seed, direction="descendants", max_depth=1)
vertical = select_documents(navigation, walks=(up, down))
for item in vertical.included:
    print(item.record.identifier, item.record.project_path)
    for contribution in item.contributions:
        walk = vertical.walks[contribution.walk_index]
        print(walk.direction, contribution.visit.depth)
```

Entrambe le visite partono dal FR: l'unione non scende automaticamente dagli ascendenti verso i rami fratelli. Su richiesta del chiamante una terza visita delle dipendenze può aggiungere informazioni condizionanti. In alternativa si possono aggiungere percorsi diretti a `paths`; le contribuzioni originali rimangono distinguibili.

```python
dependencies = walk_documents(
    navigation, seed, direction="dependencies", max_depth=1,
)
context = select_documents(
    navigation,
    walks=(up, down, dependencies),
    paths=("MR/MR-003.md",),  # se tale percorso esiste nell'indice
)
requirements = select_documents(
    navigation, walks=(up, down), categories=("FR", "SR"),
)
for item in requirements.excluded:
    print(item.record.project_path, item.exclusion)
```

Il filtro non modifica le visite: le categorie intermedie escluse dalla presentazione continuano a motivare i documenti raggiunti. `None` non filtra per categoria, mentre `()` esclude tutte le categorie ordinarie. I nomi sono quelli effettivi della guida normativa. Un documento senza categoria dichiarata è consultabile quando non è richiesto un filtro; con un filtro il motivo dell'esclusione è esplicito. Non dedurre una vista funzionale dalla categoria FR.

Per selezionare tutto il perimetro osservato, passare deliberatamente i suoi percorsi, ad esempio:

```python
observed = select_documents(navigation, paths=navigation.index.by_path)
without_framing = select_documents(
    navigation, paths=navigation.index.by_path,
    include_project_document=False,
)
```

Una richiesta senza percorsi né visite restituisce invece una selezione vuota. Project Framing è mantenuto per default se già candidato; il flag non lo cerca né lo aggiunge. Una selezione di tutto il perimetro osservato non prova che esso coincida con il progetto completo.

Tutte le visite devono appartenere alla stessa istanza di `navigation`, anche se due viste distinte derivano dallo stesso indice. Per una nuova revisione preparare una nuova vista e nuove visite. Le proprietà `documents`, `included` ed `excluded` consentono di consultare i risultati senza riscrivere le fonti. `context.walks` mantiene gli archi attraversati, gli archi bloccati e l'eventuale frontiera di ogni visita. La proprietà `context.navigation.resolution` mantiene i limiti di copertura del progetto osservato. Queste informazioni sono destinate anche ai servizi successivi, che non dovranno riacquisire i documenti solo per comporre una vista.

Questa API non applica direttamente una prospettiva (vedere §20), non genera Turtle o report e non introduce diagnostiche LSP.


## 18. Interrogazione delle dichiarazioni di natura e prospettiva (DOC-04B2.2a)

La guida normativa usa la versione 3. Le dichiarazioni di progetto non richiedono migrazione dei rispettivi campi: non introdurre un campo `nature` nella metadata fence. La natura appartiene alle regole dichiarate nella scheda della categoria. Usare l'intera guida corrente, non una copia di una versione precedente.

```python
from ddta_documentation import load_schema_file

schema = load_schema_file(
    "tools/documentation-tool/docs/DDTA_DOCUMENTATION.md"
)
print(schema.version)  # 2
print(schema.common.natures)
print(tuple(schema.common.perspectives))
for identifier in ("MR-002", "DEC-004-FUN", "DEC-005-SEC", "FR-018", "SR-004"):
    contract = schema.category_for_id(identifier)
    if contract is not None:
        print(identifier, contract.nature.mode, contract.local_nature(identifier))
```

Per gli ID sopra, le nature locali sono rispettivamente common, functional, security, None e security: None per FR indica che la natura richiede la consultazione del padre risolto. Non passare un ID non conforme; non usare un risultato locale come attestazione dell'esistenza o conformità di un documento. La mancata mappatura di una capture di un ID valido costituisce un errore normativo, non un risultato da sostituire con una natura presunta.

Le regole della prospettiva sono consultabili a partire dallo stesso schema:

```python
policy = schema.common.perspectives["security"]
print(policy.primary_natures)      # ('security',)
print(policy.ancestor_context)     # True
print(policy.include_unresolved)  # False
print(schema.document.extract(policy.origin.span))
```

`primary_natures=None` nel modello Python significa che nella guida è dichiarato esplicitamente lo scalare all. È distinto da un valore locale None, che indica una natura da risolvere attraverso il padre. Le prospettive non si eseguono ancora con queste sole API: il loader restituisce i contratti; il servizio di risoluzione (§19) usa la navigazione, mentre l'applicazione di prospettiva (§20) usa anche la selezione. Non interpretare automaticamente una natura di FR dal suo nome o dal solo ID del padre scritto nel documento.

L'estensione di una natura, di una categoria o di una prospettiva entro i costrutti supportati consiste nel modificare la guida normativa, acquisendo poi un nuovo snapshot. Non aggiungere condizioni sui nomi delle categorie in Python.


## 19. Risolvere la natura effettiva dei documenti (DOC-04B2.2b)

Dalla stessa vista di navigazione già costruita (§16):

```python
from ddta_documentation import resolve_document_natures

natures = resolve_document_natures(navigation)
for item in natures.resolutions:
    print(item.record.project_path, item.status, item.nature, item.reason)
```

Per esempio, FR-001 figlio di DEC-001-FUN osservata e utilizzabile
ha natura functional; FR-002 figlio di DEC-002-SEC ha natura security
alle stesse condizioni. SR-001 ha natura security in virtù della propria
regola, anche se il padre ha natura functional. Se il padre scritto
da FR-002 non è osservato, FR-002 non riceve una natura security presunta.

```python
# Usare un percorso esatto effettivamente presente nell'indice.
item = natures.by_path["FR/FR-001.md"]
for step in natures.trace(item.record.project_path):
    print(step.record.project_path, step.nature, step.reason)
    for check in step.parent_checks:
        print(check.reference.status, check.parent_category,
              check.self_reference)
```

L'ultimo passo può essere un contratto locale o un'osservazione
irrisolta; i cicli terminano prima di ripetere un percorso.
`inherited_from` indica il record del padre utilizzato, non
necessariamente di natura risolta. Il risultato mantiene
`navigation.resolution` e le relative limitazioni di copertura.
Il campo `reason` non è un codice diagnostico (vedere §13.10.3 della
specifica). Project Framing ha esito not-applicable. Nessuna natura
viene ricavata da nome file o directory.

Una natura risolta non risolve automaticamente gli eventuali errori di
struttura o relazioni del documento. La prospettiva, inclusi i ruoli
primario e contestuale, si applica con un'operazione distinta (§20).


## 20. Applicare una prospettiva documentale (DOC-04B2.2c)

Con `navigation` e `natures` preparati come nei §16 e §19, si può
scegliere un insieme di documenti esatti oppure combinare più visite
(§17). Per costruire il contesto verticale di un requisito di sicurezza,
supponendo che SR-004 sia presente nell'indice:

```python
from ddta_documentation import (
    apply_document_perspective, select_documents,
)

selection = select_documents(
    navigation, paths=("SR/SR-004.md",),
    include_project_document=False,
)
security = apply_document_perspective(
    selection, natures, perspective="security",
)
for item in security.included:
    print(item.record.project_path, item.role,
          item.nature_resolution.nature)
```

Per una gerarchia osservata SR-004 → FR-018 → DEC-004-FUN → MR-002,
SR-004 è primary; FR-018, DEC-004-FUN e MR-002 sono context.
Un altro ramo di MR-002 e i documenti raggiunti soltanto da dependsOn
non sono aggiunti. Se una relazione non è utilizzabile, il walk conserva
il controllo bloccato; non viene sostituita da una relazione presunta.

```python
for item in security.contextual:
    for contribution in item.context_contributions:
        print(contribution.primary.identifier, item.record.identifier,
              contribution.visit.depth)
for walk in security.context_walks:
    for check in walk.blocked:
        print(check.reference.relation.target_id, check.reference.status)
```

Anche un primario già incluso può avere context_contributions quando
richiesto da un altro primario. Un elemento contestuale fuori dalla base
ha base_item=None; un candidato già escluso dal filtro di categoria e
recuperato come contesto mantiene il suo base_item e l'esclusione
della richiesta originale.

Per confrontare le tre prospettive dello stesso perimetro osservato:

```python
all_observed = select_documents(
    navigation, paths=tuple(navigation.index.by_path),
)
for name in ("functional", "security", "integrated"):
    view = apply_document_perspective(
        all_observed, natures, perspective=name,
    )
    print(name, len(view.primary), len(view.contextual),
          len(view.unresolved), len(view.project_documents))
```

I nomi dell'esempio provengono dalla guida, non da una lista nel servizio.
La vista integrated conserva candidati ordinari di natura non risolta
senza considerarli primari. Nella vista security un ascendente utilizzabile
di natura non risolta può essere context; il valore della natura resta
None. `view.unresolved` indica il ruolo, mentre
`item.nature_resolution.status` indica la natura effettivamente risolta
(o meno) anche per gli item contestuali ed esclusi. Le cause di esclusione
sono in `view.excluded`; Project Framing mantiene il suo ruolo separato
soltanto se selezionato. Nessun output modifica i file Markdown.

Per un servizio successivo usare `view.documents` se occorrono tutti i
record inclusi, oppure le raccolte dei singoli ruoli per mantenere distinta
la provenienza. Il servizio non sceglie quali triple Turtle comporre,
non produce grafici o report e non determina il perimetro della
validazione globale. L'integrazione in VS Code è distinta.


## Qualificare il dominio degli identificativi

La guida corrente può dichiarare `identity.generation` per ogni categoria
ordinaria. Per consultare le alternative previste dalla guida:

```python
from ddta_documentation import generation_domain, load_schema_file

schema = load_schema_file("docs/DDTA_DOCUMENTATION.md")
groups = generation_domain(schema, "DEC")
first_group = groups[0]
print(first_group.sequence_key)  # DEC-001
for alternative in first_group.identifiers:
    print(alternative.variant, alternative.identifier)
# FUN DEC-001-FUN
# SEC DEC-001-SEC
```

Le due varianti appartengono alla stessa progressione. I risultati non
rappresentano disponibilità nel progetto né riservano identificativi.
L'API restituisce una tuple vuota per categorie senza dichiarazione di
generazione; una categoria sconosciuta produce KeyError. Un dominio
incoerente genera DocumentSchemaError con origine normativa.
Per una categoria nuova è sufficiente aggiungere una scheda conforme,
compresa la regola di costruzione se si vuole qualificare il suo dominio.
La proposta del prossimo identificativo e la generazione del documento
sono responsabilità distinte basate su questi contratti.


## Suggerire un identificativo

Dopo aver acquisito l'indice con tutti i documenti del progetto:

```python
from ddta_documentation import suggest_identifiers

result = suggest_identifiers(
    index, "DEC", scope="complete", variant="SEC",
)
if result.status == "suggested":
    proposal = result.proposals[0]
    print(proposal.identifier, proposal.project_path)
    for relation in proposal.incoming_references:
        print(relation.source.project_path, relation.kind)
else:
    print(result.status)
    print(result.outside_domain)
```

Per esempio, con DEC-001-FUN e DEC-002-SEC osservati, il risultato
contiene DEC-003-SEC e il percorso DEC/DEC-003-SEC.md. Senza il filtro
variant, restituisce le alternative FUN e SEC dello stesso numero.
Non utilizzare entrambe nella medesima progressione. Il consumatore
dell'API deve confermare la scelta e verificare nuovamente la revisione
e il percorso prima di creare il documento.

`scope="complete"` è ammesso soltanto quando il chiamante ha acquisito
l'intero perimetro pertinente; una selezione documentale o prospettiva
parziale non è sufficiente. In presenza di metadati opachi, consultare
result.unreadable_metadata; gli errori fisici sono in
result.index.source_failures. Le occupazioni fuori dominio si consultano
con result.outside_domain. Il massimo osservato (anche in un esito
bloccato) è in result.highest_observed. Se il dominio è esaurito, non
vengono automaticamente riutilizzati numeri inferiori.

L'API non riserva numeri e non effettua scritture. Le occorrenze di
riferimenti entranti sono evidenze da presentare all'utente, non una
risoluzione automatica del riferimento.


## Generare uno scheletro Markdown

Per un documento ordinario, fornire i valori dell'autore; le sezioni
obbligatorie sono derivate dal contratto:

```python
from ddta_documentation import generate_document

draft = generate_document(
    schema, "FR",
    metadata={
        "id": "FR-019",
        "title": "Confronto degli identificativi",
        "status": "underReview",
        "parent": "DEC-004-FUN",
    },
    optional_sections=["Context"],
    include_turtle=True,
)
print(draft.project_path)  # FR/FR-019.md
print(draft.markdown)
```

Il testo contiene il fence dei metadati, H1, un fence Turtle vuoto
perché richiesto, Requirement, Verification e Context nell'ordine
previsto. Non contiene condizioni V01 precompilate, valori di esempio
o testo che possa essere confuso con una specificazione approvata.
Metadati incompatibili con i campi effettivi producono
DocumentGenerationError; le violazioni sono disponibili nell'attributo
violations. Un ID scelto manualmente deve soddisfare il pattern e
produrre un nome portabile, ma non deve appartenere necessariamente al
dominio di suggerimento.

Per usare un identificativo proposto dal servizio precedente, scegliere
esplicitamente una proposal di result.proposals e fornire
proposal.identifier nel campo id. Non è previsto un uso implicito
della prima alternativa. Il percorso restituito deriva dalla stessa
guida, ma il generatore non verifica l'assenza del file sul disco.

Per Project Framing:

```python
from ddta_documentation import generate_project_document

framing = generate_project_document(
    schema, title="Inquadramento del progetto",
    sections=["Context", "Scope"],
)
print(framing.project_path)  # PROJECT_FRAMING.md
print(framing.markdown)
```

La fonte non contiene metadati o RDF; il nome fisso deriva dalla guida.
Se non si selezionano H2, viene generato soltanto il titolo.
Entrambe le API operano in memoria e non devono essere usate come
garanzia di unicità globale o conformità delle relazioni.

Per verificare strutturalmente la bozza, riusare l'acquisizione già
disponibile, senza analizzare di nuovo il testo:

```python
from ddta_documentation import (
    build_document_index, validate_document_structure,
)

draft_index = build_document_index(
    draft.schema, [(draft.project_path, draft.record.document)],
)
local_result = validate_document_structure(
    draft_index, draft.project_path,
)
for finding in local_result.findings:
    print(finding.code)
# DDTA-DOC-VERIFICATION-MIN
```

Il minimo delle condizioni è volutamente non soddisfatto in una bozza
FR priva di condizioni effettive. Questo esempio verifica la struttura
locale, non l'intero progetto. La conferma dell'autore, il controllo
della revisione e la creazione fisica del file sono operazioni distinte.

## Provare una bozza nel progetto senza scrivere file

Per conservare il contesto, costruire un nuovo indice di prova con le
sorgenti dell'indice completo e la nuova bozza. Nell'esempio si presume
che l'autore abbia già scelto la categoria e l'ID e che il percorso
sia ancora libero nella revisione osservata.

```python
from ddta_documentation import (
    build_document_index, validate_project_structure,
    validate_project_relations,
)

if draft.schema is not index.schema:
    raise ValueError("La bozza appartiene a un altro contratto.")
if index.source_failures or draft.project_path in index.by_path:
    raise ValueError("Acquisizione incompleta o percorso occupato.")

sources = [(record.project_path, record.document)
           for record in index.documents]
sources.append((draft.project_path, draft.record.document))
trial_index = build_document_index(index.schema, sources)
structure = validate_project_structure(trial_index, scope="complete")
relations = validate_project_relations(trial_index, scope="complete")
print(structure.status, relations.status)
```

Questo esempio richiede che l'indice rappresenti l'intero perimetro di
progetto, non una vista selezionata. I risultati sono riferiti
esclusivamente alla revisione simulata. Non viene riacquisito il testo
Markdown, non viene prenotato il percorso e nessun documento viene
scritto. Prima di un'eventuale creazione fisica il chiamante deve
ricontrollare la revisione, le identità e il percorso effettivi e ottenere
la conferma dell'autore. Una modifica alla fonte normativa richiede di
acquisire un nuovo schema e un nuovo indice, non di combinare snapshot
differenti.

## Comporre un contesto RDF selezionato

Usare la selezione o la prospettiva già ottenuta attraverso le API di
navigazione. Passare sempre la radice fisica originale del progetto.

```python
from pathlib import Path
from ddta_documentation import compose_document_context

root = Path("my-project").resolve()
context = compose_document_context(selection, project_root=root)
if context.rdf_complete:
    graph = context.graph()
    for triple in graph:
        for origin in context.origins(triple):
            print(origin.source.project_path, origin.source.role,
                  origin.contribution.region.start,
                  origin.contribution.region.end)
            for occurrence in origin.occurrences:
                print(occurrence.subject, occurrence.predicate, occurrence.object)
else:
    for source in context.unavailable:
        print(source.project_path, source.status,
              source.rdf.error if source.rdf else source.failure)
```

Per riusare i contributi preacquisiti, passare `sources=cache`, un mapping
dal percorso logico esatto al risultato `RdfSource` del servizio comune.
La stessa istanza Markdown deve essere condivisa dall'indice documentale
e dal servizio RDF. Una voce mancante non viene riletta né riparsata.
Il chiamante può consultare `context.available_graph()` se intende
esplicitamente usare un sottoinsieme; in tal caso deve rendere visibili
i limiti e le sorgenti indisponibili. Consultare `context.selection`,
`context.walks`, `context.scope` e `context.source_failures` per le
evidenze di copertura separate dalla completezza RDF.

Per comporre il modello progettuale senza filtrare per categoria:

```python
from ddta_documentation import compose_project_context
from ddta_rdf import acquire_source

# Testi originali forniti dal chiamante, senza letture implicite.
rdf_sources = {
    "model/functions.ttl": acquire_source(
        root / "model/functions.ttl", "<urn:f> a <urn:Function> ."
    )
}
context = compose_project_context(
    rdf_sources, project_root=root, scope="partial"
)
graph = context.graph()
```

La modalità progetto usa esclusivamente le sorgenti esplicitamente
configurate dal chiamante. Usare `source_failures` per ogni sorgente richiesta
ma non acquisita, e `scope="complete"` soltanto quando il chiamante ha
fornito l'intero perimetro configurato. Non è un certificato di completezza
del modello ontologico, né un caricatore di ontologie.

## Selezionare ed esportare una vista Turtle

Dopo la composizione documentale oppure progettuale:

```python
from ddta_documentation import select_turtle_view, export_turtle_view

whole = select_turtle_view(context)
view = select_turtle_view(
    context,
    "CONSTRUCT WHERE { ?s a <urn:Function> }",
)
for triple in view.triples:
    for origin in view.origins(triple):
        print(origin.source.project_path, origin.source.role)
text = export_turtle_view(view)
```

Sostituire `urn:Function` con l'IRI effettivo della classe desiderata.
L'esempio seleziona solo le dichiarazioni di tipo, non tutte le
proprietà delle istanze. Per ottenere un sottografo più ampio
occorre esplicitare la query corrispondente. Una vista senza query
mantiene l'intero contesto scelto. L'eventuale percorso di salvataggio
del Turtle è responsabilità del chiamante. Il testo non contiene
metadati aggiuntivi sulla provenienza: per la navigazione conservare
`view.context` e consultare `view.origins(triple)`.

Per ammettere un contesto RDF incompleto si deve passare
`allow_partial=True`; il chiamante deve esporre lo stato e le
sorgenti indisponibili senza presentare la vista come completa.
La copertura documentale rimane distinta dalla completezza RDF.
I limiti del profilo CONSTRUCT e gli errori del servizio sono definiti
nella [guida comune RDF](../../common/docs/DDTA_RDF_USAGE.md).

## DOC-05B — Selezione contestuale standalone

```python
from ddta_documentation import (
    build_document_tree, select_default_context, select_tree_documents,
)

tree = build_document_tree(navigation)
result = select_default_context(tree, "DEC/DEC-001-FUN.md")
# result.status: ready, unresolved oppure not-applicable
# result.selection: contratto DocumentSelection già esistente
explicit = select_tree_documents(
    tree, paths=["DEC/DEC-001-FUN.md"], branches=["MR/MR-001.md"],
)
```

Il default include corrente, antenati, fratelli diretti e figli diretti. La radice senza padre non ha fratelli, ma può includere sé stessa e i propri discendenti. I parametri keyword-only sono include_current, include_ancestors, include_siblings (booleani, tutti True) e descendants_depth (intero non negativo, default 1, None per tutti). Per il solo contesto esterno impostare include_current=False e descendants_depth=0. Un padre assente, ambiguo o non utilizzabile, una identità non risolta o un ciclo nella catena impediscono il default; `unresolved_path` indica il punto di interruzione. I risultati conservano la copertura di `tree.navigation.resolution`. `tree.roots` comprende radici ordinarie e nodi scollegati con il loro stato. `tree.navigation.index.source_failures` e `excluded_paths` non sono documenti selezionabili. Una selezione per ramo percorre soltanto i figli proiettati; la scelta di un documento singolo non espande il ramo. Nessun file viene modificato.


## DOC-05C — Esportazione Turtle leggibile

DOC-05C: il Turtle esportato riutilizza dove possibile i prefissi dei contributi selezionati; eventuali collisioni ricevono alias distinti. Non è una trascrizione dei blocchi originali. Le provenienze e i testi dei documenti rimangono nel contesto documentale.


### Comporre i testi dei documenti selezionati

    from ddta_documentation import compose_document_text
    documents = compose_document_text(selection, tree)
    for document in documents:
        print(document.record.project_path)
        for section in document.sections:
            print(section.title, section.text)

selection e tree devono appartenere alla stessa navigazione catturata.
Un insieme vuoto produce una tupla vuota. I testi non sono una nuova
specificazione normativa: conservano le fonti originali. I fence di
metadati DDTA e Turtle sono omessi; la vista RDF resta distinta.
