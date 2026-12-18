# DDTA SHACL — Guida di utilizzo

## 1. Ambiente

Da `<DDTA_ROOT>/tools/shacl-tool`, Python con RDFLib, pyparsing e il servizio comune ddta_markdown. pySHACL è indispensabile per la verifica completa e le prove dinamiche. `requirements.txt` dichiara gli intervalli di compatibilità delle dipendenze; i log di verifica registrano le versioni effettivamente utilizzate. Non installare o aggiornare automaticamente le dipendenze di altri tool. Per estrazione, verifica e generazione strutturale installare il servizio comune (distribuzione ddta-yaml 0.5.0) `python -m pip install -e ../common` oppure includere `tools/common` in `PYTHONPATH`.

## 2. Estrazione e verifica

```powershell
python -B -m ddta_shacl extract --source demo=examples/demo/DEMO.md
python -B -m ddta_shacl check --source demo=examples/demo/DEMO.md --vocabulary examples/demo/vocabulary.ttl
python -B -m ddta_shacl test --source demo=examples/demo/DEMO.md --vocabulary examples/demo/vocabulary.ttl --cases examples/demo/cases.json
```

`extract` raccoglie i blocchi anche invalidi. `check` verifica e cataloga le shape. `test` richiede un controllo statico completo prima di eseguire le prove. Ripetere `--source MODULE=PATH` per selezionare più sorgenti; una directory include ricorsivamente i `.md` (non decide il modulo dal nome). Ripetere `--vocabulary PATH` per più TTL già generati. `--static-only` consente un audit parziale senza Meta-SHACL: non produce una certificazione e restituisce 1. Senza `--vocabulary` la verifica dei riferimenti è non eseguita. La CLI scrive JSON su stdout o su `--output FILE.json` esplicito esterno alle directory sorgenti; non modifica le guide. Codici: 0 estrazione riuscita o verifica completa riuscita, 1 non conformità o verifica incompleta, 2 errore input. Il report include la selezione, i blocchi, le regole parseabili, le non conformità e gli stati della verifica; `test` aggiunge risultati e copertura. Gli errori del profilo sono attualmente messaggi tecnici inglesi distinti dai messaggi bilingui delle shape.

### Esportazione e validazione RDF autonoma

```powershell
python -B -m ddta_shacl export --source demo=examples/demo/DEMO.md --vocabulary examples/demo/vocabulary.ttl --output "$env:TEMP/ddta-shapes.ttl"
python -B -m ddta_shacl validate --source demo=examples/demo/DEMO.md --vocabulary examples/demo/vocabulary.ttl --data project.ttl --output "$env:TEMP/ddta-native-report.ttl"
```

`project.ttl` è il modello da verificare. Entrambi i comandi richiedono verifica completa del profilo, vocabolario esplicito e un nuovo output `.ttl`; non accettano `--static-only`. `validate` usa `execute_native`, lo stesso runtime dell'adattatore, senza inferenza OWL; conserva il report nativo con tutte le severità. Il codice di uscita è 1 per violazioni bloccanti, 0 per esito senza violazioni bloccanti (warning/info restano nel report), 2 per errore di input. Questa modalità autonoma non è una classificazione DDTA: le policy configurabili restano nel Diagnostic Service del framework. La verifica del profilo non equivale alla qualificazione dinamica dell'intero catalogo.

## 3. Nuova regola

Inserire un blocco `turtle ddta-shacl` nella guida proprietaria. Usare un IRI distinto per ciascun controllo primario; dichiarare target, severità e messaggi in due lingue. Utilizzare il generatore strutturale per i costrutti OWL contemplati dal profilo, evitando di duplicare i controlli; usare SHACL esplicito per le condizioni non derivabili. Aggiungere i casi dichiarativi. Il file `examples/demo/DEMO.md` contiene due forme: proprietà SHACL Core e query SHACL-SPARQL, con `?path`/`?value`. Il vocabolario dimostrativo è separato. Non è una modifica normativa CORE.

`cases.json` contiene `cases`: array di oggetti `id`, `rule` (IRI completo), `data` (Turtle), `expected` (array di proiezioni esatte). Esempio di caso negativo:

```json
{
  "id": "integer-invalid",
  "rule": "urn:demo:IntegerDatatype",
  "data": "@prefix demo: <urn:demo:> . demo:One a demo:Measurement ; demo:amount demo:Wrong .",
  "expected": [{
    "focusNode": "<urn:demo:One>",
    "resultPath": "<urn:demo:amount>",
    "value": "<urn:demo:Wrong>",
    "sourceShape": "<urn:demo:IntegerDatatype>",
    "sourceConstraintComponent": "<http://www.w3.org/ns/shacl#DatatypeConstraintComponent>",
    "resultSeverity": "<http://www.w3.org/ns/shacl#Violation>",
    "messages": {"it": "La misura deve essere un intero.", "en": "The measurement must be an integer."}
  }]
}
```

Il caso positivo ha lo stesso target, valore valido ed `expected: []`. Usare `null` per un campo facoltativo assente. I termini N3 sono completi; per esempio `"1"^^<http://www.w3.org/2001/XMLSchema#integer>` (virgolette opportunamente escape in JSON). La proiezione di confronto non sostituisce il report RDF, che è conservato. `messageModes` indica il numero di risultati bilingui nativi (`native`) e quelli con attribuzione linguistica recuperata univocamente dal catalogo (`recovered-from-rule`). Con pySHACL 0.31.0 il caso SPARQL può richiedere tale recupero. Testi mancanti, ambigui o binding non disponibili restano errori; vedere SH-MSG-03. Il confronto non è esaustivo per strutture anonime e path complessi. Vedere lo standard §4 per l'applicabilità e la copertura.

## 4. API

```python
from pathlib import Path
from rdflib import Graph
from ddta_shacl import Source, extract, inspect, load_cases, run_cases

blocks = extract([Source("demo", Path("examples/demo/DEMO.md"))])
vocabulary = Graph().parse("examples/demo/vocabulary.ttl", format="turtle")
verification = inspect(blocks, vocabulary)
if verification.ok:
    report = run_cases(verification, vocabulary,
                       load_cases(Path("examples/demo/cases.json")))
```

Non attivare il candidato soltanto perché il parsing riesce. `Inspection.ok` attesta le verifiche statiche richieste dal profilo implementato, non l'esito dei casi dinamici. Per l'esecuzione di progetto e le diagnostiche DDTA vedere la configurazione di integrazione in fondo alla guida.

## 5. Test

```powershell
python -B -m unittest discover -s tests -v
```

Le prove marcate come saltate per assenza di pySHACL non sono pass. Eseguire anche il comando `test` sul demo per ottenere il report completo, leggibile e riproducibile.


## Generazione strutturale autonoma

Il componente richiede anche PyYAML. Dalla directory `<DDTA_ROOT>/tools/shacl-tool`:

```powershell
python -B -m ddta_shacl.generate_cli --ontology demo=examples/structural/vocabulary.ttl --rules standard/owl_to_shacl.yaml --output generated-demo
```

La directory di output deve essere nuova. Gli output sono `generated.ttl` (SHACL derivato) e `generation.json` (catalogo, digest, inventario, esiti). Ripetere `--ontology MODULE=FILE.ttl` per i moduli e le dipendenze selezionati; la CLI non risolve importazioni e non scarica risorse. L'opzione `--static-only` omette Meta-SHACL e produce un esito incompleto. Codici di uscita: 0 profilo generato verificato, 1 errore d'ingresso o generazione, 2 verifica incompleta/non conforme (o sintassi CLI errata). La copertura parziale non rende non conformi le shape effettivamente generate e non equivale a validazione completa del progetto.

```python
from pathlib import Path
from rdflib import Graph
from ddta_shacl.structural_generator import OntologySource, load_rules, generate

source = Path("examples/structural/vocabulary.ttl")
result = generate(
    [OntologySource("demo", str(source), Graph().parse(source))],
    load_rules(Path("standard/owl_to_shacl.yaml")),
)
print(result.report())
print(result.turtle())
```

L'API non scrive file. Il chiamante verifica `result.inspection.ok` prima di utilizzare il grafo. I blocchi associati alle regole in `result.inspection.rules` sono utilizzabili con `inspect` anche insieme a blocchi espliciti estratti. Il catalogo specifico conserva la provenienza OWL; righe 0 dei blocchi sintetici e `sourceRange: null` non rappresentano posizioni reali.

### Prova di estendibilità

La fixture `examples/structural/vocabulary.ttl` contiene quattro proprietà, una specializzazione, una sottoproprietà, una disgiunzione e un assioma FunctionalProperty non trasformato dal profilo. La suite `test_structural_generator.py` aggiunge temporaneamente una trasformazione dichiarativa `TEST-FUNCTIONAL`, verifica la nuova shape e controlla che gli hash Python non cambino. La trasformazione di prova non è parte della politica normativa.

```powershell
python -B -m unittest discover -s tests -p test_structural_generator.py -v
```

L'esecuzione dinamica richiede pySHACL. Un test saltato non dimostra conformità dinamica.


### Prova delle unioni di classi

La fixture `examples/structural/binary_union.ttl` dichiara dominio e range come unioni binarie di classi, una sottoclasse e una sottoproprietà. Il profilo genera sei shape: due controlli di natura RDF e quattro controlli disgiuntivi (dominio e range della proprietà e della sottoproprietà).

```powershell
python -B -m ddta_shacl.generate_cli --ontology demo=examples/structural/binary_union.ttl --rules standard/owl_to_shacl.yaml --output generated-union
python -B -m unittest discover -s tests -p test_binary_union.py -v
```

Il catalogo riporta `contextAxiom` per il collegamento `owl:unionOf` acquisito. I binding anonimi sono rappresentati con etichette canoniche, non con le etichette testuali del file sorgente. Confrontare `generated.ttl` e `generation.json` fra esecuzioni indipendenti sul medesimo input e metadati. L'inventario `inventory-covered` non equivale a una verifica completa di un progetto.

`tests/fixtures/ternary_union_extension.yaml` contiene una trasformazione di arità tre usata esclusivamente dai test. La suite la aggiunge al profilo attraverso l'API, verifica la nuova shape e l'invarianza degli hash Python. Per adottare una nuova trasformazione nel profilo normativo si aggiunge il relativo record al file `standard/owl_to_shacl.yaml`, con le prove statiche e dinamiche. I casi non supportati continuano a essere segnalati; i controlli espliciti sono indipendenti.


## Uso nel progetto DDTA

In `ddta-project.yaml`, aggiungere alla configurazione esistente la selezione esplicita, con i file effettivamente presenti nella radice di progetto (copia delle guide normative e OWL generati). Esempio CORE:

```yaml
ontologyModules:
  core: owl/core.ttl
activeModules: [core]
shacl:
  mode: candidate
  generate: true
  moduleSources:
    core: [normative/DDTA_CORE.md]
```

`generate: true` usa il profilo fidato del framework `tools/shacl-tool/standard/owl_to_shacl.yaml`; `false` usa solo le shape esplicite. `qualified` richiede anche `cases: normative/cases.json`, una suite dichiarativa completa conforme al formato §3. La modalità candidate non attesta qualificazione. Non includere OWL o guide SHACL nei glob `model`/`knowledge`. I moduli inattivi non sono acquisiti. In `analysis-profile.yaml` aggiungere alle registrazioni esistenti:

```yaml
engines:
  - id: shacl
    enabled: true
    timeout: 60
    options:
      language: it
```

`options.policy` accetta una politica JSON conforme al Diagnostic Tool; default nel package `ddta_shacl`. L’acquisizione delle shape avviene fuori dal worker; salvare una modifica normativa e ricaricare la conoscenza. Il modello non salvato è supportato; il buffer della guida normativa non è acquisito prima del salvataggio. In caso di errore il report espone `knowledgeComponents.shacl` e il motore risulta `incomplete`; Contracts e Vocabulary rimangono utilizzabili se i loro prerequisiti sono soddisfatti. La revisione grafica VS Code è distinta dai test automatici. Il [collaudo WP02](../../vscode-tool/docs/DDTA_WP02_QUALIFICATION.md) verifica il candidato nel progetto integrato, non la qualificazione completa delle shape.

Gli individui specialistici dichiarati nelle fonti normative attive (per esempio un `ContentType`) possono soddisfare i vincoli di classe senza ripetere la loro dichiarazione nel modello. Un valore sconosciuto o di tipo incompatibile può invece generare `SHACL-VIOLATION` sulla proprietà vincolata; un individuo estraneo presente soltanto nei riferimenti non diventa automaticamente un target. Configurare esplicitamente le fonti e i moduli attivi: la semplice dichiarazione di un prefisso Turtle non li attiva. Le regressioni permanenti sono `test_shacl_reference_knowledge.py` e `test_shacl_scoped_runtime.py`; il primo esercita anche l'infrastruttura di progetto e richiede le relative dipendenze del framework. Eseguire la verifica integrata dalla radice con `python -B verify_framework.py`.
