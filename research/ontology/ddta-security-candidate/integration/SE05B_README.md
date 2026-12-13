# SE-05B — Localizzazione delle diagnostiche SECURITY

## Obiettivo e perimetro

Baseline: checkpoint `3e542fc` e delta SE-05A R1 (244 test in 19 suite).
SE-05B verifica che i finding di SECURITY siano già consumabili dalla pipeline
comune di localizzazione. Non introduce un nuovo motore, non modifica il
valutatore, il classificatore, le ontologie, i servizi comuni o il Language
Server. Il delta contiene esclusivamente questa guida, la suite di test e
l'aggiornamento del README del candidato.

## Contratti software riutilizzati

1. `ddta_security.diagnostics.diagnose`: accetta il grafo di progetto asserito
   e un risultato semantico appartenente a quel progetto. Produce il
   `EngineResult` comune v1 con `semanticEvidence` (DG-EVD), classificazione
   esterna (DG-CLS) e payload originale.
2. `ddta_workspace.engine_results.project_findings`: valida il contratto
   comune e proietta i finding, senza interpretare il payload specialistico.
3. `ddta_workspace.workspace.ProjectIndex`: mantiene i contributi RDF dei
   documenti Markdown/Turtle, le occorrenze e la revisione del sorgente.
4. `ddta_workspace.source_locator.locate`: applica VS-LOC-01–08 ai riferimenti
   RDF e alle occorrenze della revisione corrispondente. Non usa i nomi locali
   come chiavi e non interpreta la semantica dei SecurityGoal.
5. `ddta_workspace.lsp_server.Server.publish`: usa le posizioni restituite
   dal localizzatore, converte la severità comune nei livelli LSP e conserva
   il finding completo nel campo `data`; aggiunge `relatedInformation` per
   le occorrenze correlate. Le revisioni obsolete non vengono pubblicate.
6. `ddta_workspace.reports.write_report`: conserva i finding nel report
   anche quando manca una posizione utilizzabile nell'editor.

Questi componenti esistono già nella baseline e nell'overlay del candidato.
Il confine tra motore e servizi comuni è il contratto semantico, non un
numero di riga calcolato da SECURITY. Il classificatore non prende decisioni
semantiche e il localizzatore non prende decisioni di severità.

## Granularità effettiva delle posizioni

| Situazione | Evidenza primaria | Contesto e limiti |
| --- | --- | --- |
| Requisito asserito | Predicato della tripla `requiresGoal` | Tutte le occorrenze effettive nei sorgenti di progetto |
| Requisito inferito | Istanza target | Non viene ricostruita una prova di inferenza né attribuita una tripla non asserita |
| Requisito da pattern | Istanza target | Operazioni/scope associati, metadati di politica, pattern e match preservati; non si localizza il file YAML della politica |
| Percorso PROCESS | Requisito o target secondo i casi precedenti | Risorse dei passi selezionati e delle operazioni pertinenti, con identificativo e contesto del percorso; non si attribuisce automaticamente una criticità alla condizione o a una specifica transizione |
| Occorrenza non recuperabile ma contributo noto | Ancora a livello di documento | Messaggio `[Document-level]`, non una posizione esatta inventata |
| Nessun contributo localizzabile | Nessuna posizione precisa | Il finding rimane nel report; se esiste un documento di contesto il publisher può indicare esplicitamente tale contesto |
| Revisione del documento cambiata | Nessuna pubblicazione obsoleta | Nuova valutazione e nuova localizzazione sulla revisione corrente |

Le posizioni identificano dichiarazioni documentali. Non provano che un
percorso sia eseguibile o che una vulnerabilità esista a runtime. Resta
valida la separazione tra stato semantico, politica di severità e posizione.

## Matrice di verifica

La suite usa il grafo asserito restituito dal vero indice di progetto e la
conoscenza catturata dal servizio comune. Usa l'analisi SECURITY reale,
`diagnose`, la proiezione del protocollo, il localizzatore e il publisher LSP
reali. L'envelope aggregato viene composto dal test con le revisioni attive,
replicando il formato del manager. Non viene eseguito un worker SECURITY
registrato né un client VS Code: l'attivazione completa resta SE-07.

| Test | Verifica |
| --- | --- |
| `test_exact_markdown_and_related` | Predicato esatto dentro Markdown, entità correlate, immutabilità del risultato |
| `test_duplicate_and_knowledge_isolation` | Occorrenze in Markdown e TTL; la stessa tripla nel grafo knowledge non riceve la diagnostica project |
| `test_policy_independent_position` | Design/Review cambiano solo la severità pertinente, non le coordinate né il payload |
| `test_revision_and_relocation` | Rifiuto degli intervalli e dei risultati obsoleti; ricalcolo dopo modifica non salvata |
| `test_pattern_anchors` | Riferimenti a risorse effettive, metadati match/policy preservati |
| `test_path_scope_and_context` | Diagnostica funzionale del ramo FALSE, passi del ramo corretto localizzabili; nessuna attribuzione al ramo TRUE |
| `test_inferred_requirement` | Materializzazione reale RDFS di una sottoproprietà di `requiresGoal` in un fixture; nessuna estensione ontologica distribuita |
| `test_document_level_fallback` | Fault injection nel parser delle posizioni; il grafo resta disponibile e il ripiego è esplicito |
| `test_unlocated_evidence_preserved` | Fault injection al confine del publisher (assenza della sorgente di un finding valido), nessuna coordinata inventata, conservazione nel report JSON |

Eseguire `python -B integration/test_se05b.py` in un candidato ricostruito.
La nuova suite comprende 9 prove; la regressione cumulativa attesa è di
253 test in 20 suite. `reproduce.py --run-tests` scopre la suite senza
modifiche.

## Attività successive

SE-05C: verificare quali issue già prodotte dal motore devono diventare
finding e completare catalogo, politiche e documentazione, senza aggiungere
ragionamento. SE-07: collegare il worker SECURITY al profilo di analisi e
verificare la pipeline con l'attivazione nell'editor. Non è stato eseguito
un test manuale dell'interfaccia VS Code in SE-05B.
