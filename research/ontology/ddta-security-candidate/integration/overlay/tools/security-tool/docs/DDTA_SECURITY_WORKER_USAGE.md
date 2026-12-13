# DDTA — Utilizzo del SECURITY Worker

## 1. Prerequisiti

Usare una distribuzione DDTA contenente `tools/security-tool`, i servizi comuni, Ontology/Contracts, Patterns, Diagnostics, Vocabulary e l'infrastruttura VS Code. Le dipendenze Python sono quelle documentate dai componenti (in particolare RDFLib, PyYAML, jsonschema, markdown-it-py e pyparsing). Per la registrazione e l'analisi globale SECURITY non è richiesta un'istanza del worker SHACL. Il profilo di progetto deve selezionare conoscenza SECURITY compatibile mediante `ddta-project.yaml`: modulo OWL attivo, riferimenti specialistici, `security.semanticsManifest` e, facoltativamente, `security.policySources` e il catalogo Patterns. I percorsi normativi sono relativi al progetto. La sola disponibilità del worker nel manifest non lo attiva.

## 2. Profilo esplicito

Aggiungere al profilo di analisi, conservando eventuali altre voci desiderate:

```yaml
engines:
  - id: security
    enabled: true
    timeout: 60
    options:
      diagnosticPolicy: design
```

Il timeout in secondi è un limite configurato del coordinatore, non una durata garantita. `evaluationPolicy` può selezionare un ID esplicito, per esempio `DDTA-IDEAL-COVERAGE` o `DDTA-DUAL-TRANSIT-EXPERIMENTAL` quando entrambi sono presenti nel catalogo. Senza questa opzione viene usato il default dichiarato. `diagnosticPolicy: review` seleziona la seconda classificazione distribuita, senza cambiare la conoscenza semantica. `enabled: false` evita l'esecuzione. Il solo profilo SECURITY non richiede di abilitare i worker Contracts o Patterns: l'interprete utilizza le loro API necessarie in modo diretto.

## 3. Selezione di un processo

Per valutare anche i candidati strutturali di un singolo processo, aggiungere al profilo:

```yaml
engines:
  - id: security
    enabled: true
    timeout: 60
    options:
      diagnosticPolicy: design
      processIri: "urn:ddta:function-use:P"
```

L'IRI è quello del processo nel modello (l'esempio si riferisce ai fixture `examples/paths/*FUNCTION_USE.ttl`), non il nome del file, il nome locale o un prefisso da espandere. Per un progetto diverso, indicare un suo processo effettivo. Omettere il campo per tornare alla sola analisi globale; non usare un valore nullo. Non è prevista una scansione automatica di tutti i processi. Entrambe le politiche mantengono lo stesso significato dei profili globali.

Con il processo selezionato, `engines[].result` contiene l'envelope nativo dei percorsi. Consultare `modelAnalysis.payload` per la valutazione globale e `paths[].analysis.payload` per la valutazione locale, se disponibile. Le aspettative funzionali sono in `paths[].functionalUse.hypothesis.payload`, quando esiste l'ipotesi. La proprietà `topologyComplete` descrive la completezza strutturale, non la fattibilità delle condizioni. `completed` del worker indica soltanto conclusione tecnica. Un identificatore che non individua un processo genera `failed`, senza fallback. I prefissi incompleti del processo valido sono osservazioni, non prove di vulnerabilità.

## 4. Esecuzione senza interfaccia grafica

Con `$framework` impostato alla radice della distribuzione, `$project` alla radice del progetto e `$output` a una directory esterna a entrambi:

```powershell
$previous = $env:PYTHONPATH
try {
    $env:PYTHONPATH = "$framework\tools\vscode-tool\server;$framework\tools\common"
    python -B -m ddta_workspace.cli --project $project --output $output
} finally {
    $env:PYTHONPATH = $previous
}
```

L'opzione `--profile` della CLI consente di usare un profilo esplicito alternativo. La CLI pubblica report JSON e Markdown tramite il servizio generale. Nel report `engines[].id` vale `security`; `status` distingue `completed`, `disabled`, `incomplete`, `failed`, `unavailable` e `timeout` secondo il coordinatore. Con `completed` nel profilo globale, `engines[].result.payload` contiene le evidenze e le valutazioni, `engines[].result.issues` le osservazioni. Nel profilo con processo consultare la struttura descritta nella sezione 3. In entrambi i profili `engines[].findings` contiene le diagnostiche comuni; `diagnostic.evaluationScope` distingue il livello e, se pertinente, il percorso. Il codice di uscita tecnico non equivale a un certificato di sicurezza. I goal non dimostrati possono essere findings in una esecuzione tecnicamente conclusa.

Per l'API Python, dopo aver acquisito un contesto completo con `ContextResolver`, usare `EngineManager(framework_root=framework).run(context, EngineRequest('security', options={}))`. Non leggere direttamente i file per ricostruire il modello: i buffer e la conoscenza catturata sono le sorgenti del contesto.

## 5. Esempio concettuale

Una rappresentazione di targa con requisito Confidentiality, protetta secondo le dichiarazioni sia dalla trasformazione sia dal canale, può risultare `covered` nel profilo ideale. Nel modello senza le due protezioni il requisito può risultare `notDemonstrated`. La classificazione design produce un warning, review un error, per il codice `SEC-GOAL-NOT-DEMONSTRATED`. L'identità delle evidenze e la valutazione restano indipendenti dalla classificazione. Un requisito di pattern non applicabile conserva `noMatch`: non viene automaticamente interpretato come violazione.

[Specifica](DDTA_SECURITY_WORKER.md) · [Implementazione](DDTA_SECURITY_WORKER_INTERNALS.md)
