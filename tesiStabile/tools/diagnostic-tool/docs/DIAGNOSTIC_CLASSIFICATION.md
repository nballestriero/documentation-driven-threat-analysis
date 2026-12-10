# DDTA — Specifica della classificazione diagnostica

## 1. Responsabilità, confini e riutilizzo

La libreria assegna una severità a una situazione già riconosciuta da un motore. Non interpreta ontologie, non esegue controlli semantici e non decide il blocco operativo. I cataloghi e le politiche appartengono ai motori che li utilizzano. Un nuovo dominio, codice o politica conforme allo schema non richiede una modifica del classificatore. L’API è descritta nella [guida di utilizzo](DIAGNOSTIC_CLASSIFICATION_USAGE.md); l’implementazione nella [guida interna](DIAGNOSTIC_CLASSIFICATION_INTERNALS.md).

Il Diagnostic Tool è una libreria condivisa e indipendente: il Contract Comparator la utilizza come dipendenza, ma non ne è il proprietario. Ogni altro motore può utilizzare la stessa API pubblica fornendo il proprio catalogo, la propria politica e i finding riconosciuti. Non è necessario importare il comparatore dei contratti per utilizzare la libreria.

![Figura 1 — Flussi distinti di validazione e classificazione](figures/diagnostic-classification/01-flussi.svg)

*Figura 1 — Flussi distinti di validazione e classificazione. Schema didattico generato da ChatGPT, indipendente dal renderer DDTA.*


### 1.1 Esempio di riutilizzo

Il comparatore dei contratti può riconoscere un elemento obbligatorio mancante; un motore di pattern può riconoscere una situazione strutturale di interesse. Entrambi possono delegare la classificazione alla stessa libreria, senza condividere le rispettive regole di riconoscimento. L'integrazione con i pattern è un esempio di riutilizzo possibile, non una funzionalità attribuita al motore attuale.

![Figura 2 — Dipendenze software; tratteggio per le integrazioni future](figures/diagnostic-classification/02-dipendenze.svg)

*Figura 2 — Dipendenze software; tratteggio per le integrazioni future. Schema didattico generato da ChatGPT, indipendente dal renderer DDTA.*


### 1.2 Consolidamento della dipendenza

La libreria, la sua specifica e le sue interfacce pubbliche vengono revisionate e approvate come componente autonomo. Quando un nuovo motore utilizza una versione già consolidata, si verificano il suo catalogo, le sue politiche e la sua integrazione mediante test; non si ripete la revisione della libreria e delle sue guide. La revisione della dipendenza si riapre soltanto in presenza di errori, nuovi requisiti effettivi o cambiamenti delle interfacce o del comportamento concordato.

## 2. Modello dati

Un catalogo contiene esclusivamente `codes`, lista di stringhe non vuote e univoche. Una politica contiene esattamente `record: diagnostic-policy`, `id` non vuoto, `version` intero positivo (non booleano), `severity` dizionario da codice catalogato a `hint`, `information`, `warning` o `error`. Non è prevista ereditarietà. Una politica incompleta è valida al caricamento; l’errore emerge quando si incontra un finding non classificato. La selezione della politica predefinita è responsabilità del motore, non della libreria.

Il finding è un dizionario con chiave `code`; evidenze e altre proprietà appartengono al chiamante. Il classificatore restituisce lo stesso dizionario aggiornando soltanto i metadati `severity`, `policy`, `classificationStatus`, `configurationError`. Il chiamante deve passare una politica validata, e conservare separatamente il catalogo se necessita di verificare la provenienza del finding.

## 3. Esempi di validazione e classificazione

### 3.1 Validare il catalogo (DG-CFG-01, DG-CFG-03)

Il motore fornisce il catalogo: la libreria non decide quali situazioni il motore possa riconoscere. Esempio ridotto, con due codici del comparatore:

```yaml
codes:
  - DDTA-RC-MISSING
  - DDTA-RC-CARDINALITY
```

La validazione restituisce l'insieme dei due codici. Se lo stesso codice compare due volte, oppure un codice è una stringa vuota, la configurazione viene rifiutata. Il catalogo non contiene né severità né evidenze. Anche un file non leggibile o chiavi YAML duplicate impediscono il caricamento.

### 3.2 Validare la politica (DG-CFG-02)

La seconda operazione riceve il catalogo già validato e la politica scelta dal chiamante. Esempio ridotto:

```yaml
record: diagnostic-policy
id: DDTA-DESIGN
version: 1
severity:
  DDTA-RC-MISSING: warning
  DDTA-RC-CARDINALITY: warning
```

La libreria verifica struttura, identificativo, versione e livelli ammessi, oltre all'appartenenza dei codici della politica al catalogo. Non riceve il finding in questa fase. Una politica valida viene restituita al chiamante, che la potrà usare per classificare più finding.

![Figura 3 — Esiti della validazione della politica](figures/diagnostic-classification/03-validazione.svg)

*Figura 3 — Esiti della validazione della politica. Schema didattico generato da ChatGPT, indipendente dal renderer DDTA.*

| Modifica rispetto all'esempio | Esito | Motivazione |
|---|---|---|
| `DDTA-RC-MISSING: critical` | Rifiutata | Livello non ammesso |
| `UNKNOWN: warning` | Rifiutata | Codice non catalogato |
| `version: 0` | Rifiutata | Versione non positiva |
| Eliminare `DDTA-RC-MISSING` dalla mappa | Accettata | Una politica può essere incompleta |

### 3.3 Classificare un finding (DG-CLS-01, DG-CLS-03)

Il motore ha riconosciuto un elemento atteso mancante. Per isolare il comportamento della libreria, usiamo un finding minimo costruito a scopo didattico; il campo `evidence` è un esempio di dato del chiamante, non uno schema imposto dal classificatore.

```json
{
  "code": "DDTA-RC-MISSING",
  "evidence": {
    "expected": "urn:example:Temperature"
  }
}
```

La classificazione con DDTA-DESIGN restituisce:

```json
{
  "code": "DDTA-RC-MISSING",
  "evidence": {
    "expected": "urn:example:Temperature"
  },
  "policy": "DDTA-DESIGN",
  "severity": "warning",
  "classificationStatus": "classified"
}
```

La politica alternativa DDTA-REVIEW assegna `error` allo stesso codice. Il risultato mantiene codice ed evidenze:

```json
{
  "code": "DDTA-RC-MISSING",
  "evidence": {
    "expected": "urn:example:Temperature"
  },
  "policy": "DDTA-REVIEW",
  "severity": "error",
  "classificationStatus": "classified"
}
```

![Figura 4 — Due chiamate separate con la stessa evidenza e politiche diverse](figures/diagnostic-classification/04-classificazione.svg)

*Figura 4 — Due chiamate separate con la stessa evidenza e politiche diverse. Schema didattico generato da ChatGPT, indipendente dal renderer DDTA.*


La severità non determina da sola se interrompere un'operazione: questa decisione resta al chiamante.

### 3.4 Politica incompleta (DG-CLS-02, DG-CLS-03)

Una politica contenente soltanto `DDTA-RC-CARDINALITY: warning` supera il caricamento. Se arriva il finding `DDTA-RC-MISSING`, la classificazione restituisce:

```json
{
  "code": "DDTA-RC-MISSING",
  "evidence": {
    "expected": "urn:example:Temperature"
  },
  "policy": "DDTA-DESIGN",
  "severity": "error",
  "classificationStatus": "missing",
  "configurationError": {
    "code": "DDTA-DIAG-MISSING-CLASSIFICATION",
    "message": "Add a severity classification for DDTA-RC-MISSING to DDTA-DESIGN."
  }
}
```

L'errore indica una classificazione mancante, non una nuova evidenza sul contratto. Aggiungendo la voce `DDTA-RC-MISSING: warning`, validando nuovamente la politica e riclassificando lo stesso finding, si ottiene il risultato della sezione 3.3: il metadato `configurationError` viene rimosso. Non serve modificare il Python.

## 4. Comportamento e requisiti

| ID | Requisito | Implementazione | Test in `tests/test_policy.py` |
|---|---|---|---|
| DG-CFG-01 | Catalogo dichiarativo indipendente, struttura e unicità dei codici validate | `load_catalog` | `test_catalog_validation`, `test_new_catalog` |
| DG-CFG-02 | Politica validata contro il catalogo fornito, senza default implicito | `load_policy` | `test_policy_validation`, `test_new_catalog` |
| DG-CFG-03 | Rifiutare YAML con chiavi duplicate e file non leggibili | `_UniqueLoader`, `_read` | `test_file_and_duplicate_keys` |
| DG-CLS-01 | Classificare per codice tramite la politica, senza regole specifiche del motore | `classify` | `test_policy_switch`, `test_new_catalog` |
| DG-CLS-02 | Assenza di classificazione: error, codice da aggiungere, evidenze preservate | `classify` | `test_missing_and_repair` |
| DG-CLS-03 | Modificare solo metadati diagnostici; nuova classificazione rimuove l’errore precedente | `classify` | `test_missing_and_repair`, `test_policy_switch` |

Il codice mancante genera `configurationError.code: DDTA-DIAG-MISSING-CLASSIFICATION` e un messaggio contenente il codice e la politica da completare. È un metadato di configurazione, non un finding ricorsivo da classificare. Codici sconosciuti nella politica, livelli non ammessi, forma non valida o lettura impossibile causano eccezioni. Un finding con codice non presente nella mappa riceve il medesimo fallback `error`, anche se il chiamante non lo ha registrato: non viene ignorato. L’API non valida tutti i campi arbitrari delle evidenze e non controlla il blocco operativo.

## 5. Evidenze semantiche comuni (DG-EVD)

`semanticEvidence` è un campo additivo opzionale del finding. È un elenco di record che il motore produce nel momento del riconoscimento; non sostituisce `evidence` specialistico né attribuisce severità o posizioni. Il classificatore non lo interpreta e lo conserva inalterato. Lo standard riguarda le informazioni RDF effettivamente coinvolte, non l'interfaccia utente.

| Campo | Valori e significato |
|---|---|
| `kind` | `resource`: identità coinvolta; `triple`: affermazione osservata; `missing`: relazione o corrispondenza attesa, da ancorare al soggetto. |
| `graph` | `project` oppure `knowledge`; non intercambiabili. |
| `subject` | Termine RDF serializzato. |
| `predicate` | IRI della proprietà, obbligatorio per `triple` e `missing`. |
| `object` | Termine RDF osservato, obbligatorio per `triple`. |
| `focus` | `subject`, `predicate` o `object`, obbligatorio per `triple`. |
| `role` | `primary` (default) o `context` (evidenza esplicativa, non segnalazione autonoma). |
| `description` | Descrizione facoltativa prodotta dal riconoscitore. |

Un termine RDF è `{kind: iri, value: <IRI>}`, `{kind: blank, value: <identificatore>}` oppure `{kind: literal, value: <forma lessicale>, datatype: <IRI o null>, language: <lingua o null>}`. Gli identificatori blank sono validi nello snapshot che li ha prodotti; non costituiscono identificatori permanenti. `missing` non significa che la proprietà non abbia alcun oggetto: può indicare che nessun oggetto costituisce la corrispondenza richiesta. Il motore conserva il dettaglio specialistico della corrispondenza in `evidence`. Non si costruisce una tripla concreta sostituendo l'IRI del riferimento.

| ID | Requisito |
|---|---|
| DG-EVD-01 | Modello dati indipendente da editor e motori. |
| DG-EVD-02 | Identità RDF e metadati dei letterali preservati. |
| DG-EVD-03 | Ruolo del grafo esplicito. |
| DG-EVD-04 | Più evidenze e distinzione primaria/contesto. |
| DG-EVD-05 | Aspettative mancanti senza inventare triple. |
| DG-EVD-06 | Classificazione indipendente dalle evidenze. |
| DG-EVD-07 | Compatibilità additiva con i finding preesistenti. |

Il modulo opzionale `ddta_diagnostics.rdf` offre `rdf_term(term)` per serializzare i termini RDFLib nel contratto DG-EVD-01/02. I consumatori che già usano RDFLib riutilizzano questo codec; il nucleo di policy e il validatore di evidenza restano indipendenti dalla libreria RDF. Il codec non attribuisce posizione, provenienza o severità.
