# DDTA — integrazione SECURITY R2 (tappa 04.1 corretta)

Stato: candidato separato, non installato. Sostituisce integralmente `DDTA_SECURITY_INTEGRATION_R1`; non richiede la sua applicazione. Base: `DDTA_SECURITY_REVIEW_R4_1`.
La tappa 04.1 integra l'acquisizione della conoscenza. Non è ancora il Security Engine definitivo (04.2), né la verifica live dell'estensione VS Code (04.4–05).

## Decisioni e responsabilità

- Nessun nuovo costrutto OWL. Le schede R4.1 corrette in Integration R2 sono le sorgenti. SEC-02 ammette anche Contract nel dominio di `requiresGoal`; `referenceTarget` ammetteva già Contract e ContractElement. SEC-EXT-07, entrambi i validatori, il proiettore di revisione e le prove LSP sono allineati. I goal e gli effetti non si propagano implicitamente tra contratto e parti. Vedere `examples/contract-scope/CONTRACT_SCOPE.md`. Il generatore esistente produce le copie di prova; il passaggio da `proposed` a `approved` avviene **solo nelle copie temporanee** perché il generatore non acquisisce le schede candidate.
- `KnowledgeContext` conserva i grafi OWL e i riferimenti selezionati, fra cui gli overlay. La configurazione usa le già esistenti `ontologyModules`, `activeModules`, `moduleKnowledge` e `patterns`.
- La nuova sezione facoltativa `security` di `ddta-project.yaml` seleziona i file YAML di politica. `policySources: []` è ammesso per i soli goal puntuali. Non richiede Patterns in quel caso.
- Il servizio `ddta_security.knowledge.acquire` valida SEC-EXT e SEC-POL, usa i ruoli dei pattern già acquisiti, conserva le politiche e gli hash delle sorgenti. Il grafo dell'artefatto `security` è vuoto: non duplica il grafo OWL o gli overlay. Le politiche sono metadati immutabili del contesto, non asserzioni aggiunte al progetto.
- L'artefatto usa lo stesso meccanismo versionato e di trasporto dei componenti esistenti (KC-07/08, INT-API-04). Errori di una policy o violazioni semantiche degli overlay invalidano solo l'artefatto SECURITY; gli altri motori non sono bloccati per questo motivo. Un riferimento TTL non parsabile continua invece a rendere incompleto il contesto condiviso, come nella baseline.
- Una modifica al solo modello non ricostruisce la conoscenza. Le modifiche salvate ai file YAML di politica vengono intercettate dal watcher YAML già presente nell'estensione e ricaricate dal server. Si riacquisisce SECURITY anche quando cambiano ontologie, riferimenti o pattern. I buffer YAML non salvati non sono analizzati.
- L'EditingService e il suo algoritmo non sono stati modificati. I test inviano richieste al Language Server con buffer TTL incompleti e verificano i suggerimenti dal vocabolario e dai riferimenti attivi. Una classe o una proprietà suggerita resta una candidata, non implica correttezza semantica o permesso di dichiararla nel modello.

## Configurazione candidata

```yaml
security:
  policySources:
    - normative/policies/POLICIES.yaml
    - normative/policies/LONG_PATH.yaml
```

Il progetto di prova attiva i cinque moduli, seleziona gli overlay `crypto-security.ttl` e `context-types.ttl` mediante `moduleKnowledge.security`, e i tre pattern CORE già definiti in R4.1. Le politiche sono esplicitamente selezionate, non cercate tramite scansione indiscriminata. I percorsi devono essere locali, relativi al progetto, YAML, univoci; gli ID delle politiche sono univoci anche fra file diversi. Una configurazione errata viene rifiutata. L'aggiunta di una policy valida non richiede modifiche Python.

## File candidati

L'overlay non modifica i file in `baseline/`. `prepare.py` copia la baseline in un nuovo workspace e applica l'overlay esclusivamente alla copia.

| File (relativo alla copia del framework) | Scopo |
|---|---|
| `tools/security-tool/ddta_security/specialist.py` | Riutilizzo della validazione specialistica R3, senza dipendenza dal verificatore storico |
| `tools/security-tool/ddta_security/policies.py` | Riutilizzo del parser e validatore delle politiche R4, input testuale |
| `tools/security-tool/ddta_security/knowledge.py` | Acquisizione, verifica dipendenze, provenienza |
| `tools/vscode-tool/server/ddta_workspace/workspace.py` | Configurazione esplicita |
| `tools/vscode-tool/server/ddta_workspace/knowledge.py` | Acquisizione di artefatto SECURITY e ricaricamento |
| `tools/vscode-tool/server/ddta_workspace/lsp_server.py` | Inoltro delle notifiche di modifica dei file policy |

I motori Contracts, Patterns, Vocabulary e SHACL, il protocollo worker, il codice TypeScript dell'estensione, l'EditingService, il comparatore e il riconoscitore di pattern rimangono invariati. I verificatori R2–R4 sono mantenuti nel pacchetto come fonti di regressione; quello R3 è stato aggiornato per la correzione e il risultato aggregato separato. Non fanno parte del nuovo motore.

## Riproduzione

Dalla radice del pacchetto (Python e dipendenze del framework già installate):

```powershell
python .\review\verify.py
python .\review\verify_r3.py
python .\review\verify_r4.py
python .\integration\test_stage041.py
# Suite completa preesistente, facoltativa per la verifica locale:
python .\integration\run_regressions.py
$trial = Join-Path (Split-Path -Parent (Get-Location).Path) ("security-stage041-" + [guid]::NewGuid().ToString("N"))
python .\integration\prepare.py $trial
code -r "$trial\project\ddta-project.yaml"
```

Il test crea e rimuove un workspace temporaneo. `prepare.py` crea un workspace consultabile separatamente, non lo installa. Il progetto ha un profilo per i motori esistenti; non registra ancora un motore SECURITY. Per i risultati automatici vedere `verification/REPORT_INTEGRATION_R2.md` e i log associati.

## Stop e passi successivi

04.2: portare il reasoning lineare esistente e la valutazione delle politiche in un Security Engine autonomo, riusando la conoscenza acquisita. 04.3: registrare il motore e classificare/localizzare le diagnostiche tramite i servizi generali. 04.4–05: verificare realmente l'estensione in VS Code su Windows, compresi inserimento/modifica/rimozione di una comunicazione, attivazione selettiva e completamento. I test automatici del server qui svolti anticipano 04.5 ma non sostituiscono la prova live. Solo dopo l'approvazione faremo un pacchetto di promozione con controllo della baseline e git diff, commit e push. Nessuno sviluppo di attori o Threat Modeling in questa revisione.
