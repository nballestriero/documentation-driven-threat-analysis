# SE-07 FINAL — Collaudo conclusivo dell'integrazione

Delta sul candidato SE-07C1, checkpoint `7b961eb66feec7193bcfacc8496da108a6b9b1bb`.
Nessun file operativo o ontologia modificati. Due nuovi test, una preparazione
riproducibile, allineamento delle guide. Il pacchetto non promuove `tesiStabile`
e non esegue staging/commit/push. Baseline Windows SE-07C1: 311/311 in 27 suite,
confermata due volte. Attesi 313 test in 28 suite dopo il delta.

## Risultati locali

- `test_automatic_stdio`: PASS (1 test, 40,362 s nella versione finale).
  Usa server e worker reali; le tre pubblicazioni automatiche precedono
  qualsiasi richiesta esplicita nella relativa revisione. Solo dopo la
  pubblicazione della correzione si richiede il report, che conferma SECURITY
  completed e tutti i goal covered. Il finding Vocabulary indipendente evita
  di confondere l'invalidazione immediata con una nuova analisi completata.
  Verifica anche disattivazione/riattivazione, range esatto e profilo/file
  persistenti invariati. Nessun server Turtle esterno/GUI in questa prova.
- `test_five_engine_profile`: prova incompleta locale, non PASS. Prima
  esecuzione: quattro motori completed, SHACL incomplete (pyshacl assente).
  Dopo invalidazione della politica SECURITY: tre peer completed, risultati
  Contracts/Vocabulary/Patterns invariati tranne la revisione normativa,
  SECURITY e SHACL incomplete. Il test richiede esplicitamente pyshacl per
  certificare la prova positiva e termina con errore se manca. La fixture
  SHACL demo e la misura negativa consentono di verificare un risultato
  nativo non conforme, non la qualificazione del catalogo CORE.
- Non rieseguita localmente la regressione cumulativa completa, né il nuovo
  build TypeScript: ambiente privo di pyshacl/owlrl e dipendenze npm. Il
  lanciatore Windows accorpa tali verifiche, senza altre microrevisioni.

## Lanciatore Windows

Dopo APPLY, eseguire `RUN_FINAL.ps1 -RepoRoot <TESI> -OpenInVSCode` dalla
cartella del pacchetto. Usa una nuova radice temporanea, ricostruisce il
candidato, esegue tutti i test cumulativi e le suite native, prepara il
progetto e installa/compila le dipendenze npm nella copia temporanea. Non
modifica i sorgenti stabili. Richiede Python con le dipendenze già stabilite,
Node/npm e VS Code sulla PATH per il collaudo grafico. La regressione nativa
considera separatamente l'unico skip intenzionale del caso senza pyshacl
(`test_missing_pyshacl_is_not_certification`, verificato in un ambiente senza
la dipendenza durante SE-06C4). Non vengono accettati altri skip o errori.

Il server Turtle autonomo Windows x64 viene individuato nella cartella
standard delle estensioni VS Code o fornito con `-TurtleServer <exe>`. Se non
reperibile e `-OpenInVSCode` è richiesto, il lanciatore tenta di recuperare la
versione esatta già prevista dal manifest, in una directory temporanea delle
sole dipendenze. Non installa tale estensione nel profilo di collaudo. Il
binario deve corrispondere al SHA-256 dichiarato. Il lanciatore non modifica
il comportamento del client o del server Turtle e non certifica la GUI.
Senza `-OpenInVSCode` esegue i test e compila, senza recuperare il binario.

## Prova manuale unica in VS Code

Il progetto temporaneo aperto contiene `model/plate.ttl`,
`model/shacl-probe.ttl`, profilo con cinque motori attivi e regole demo.
Accettare la fiducia del workspace temporaneo solo se ne sono stati verificati
origine e hash. Non usare il comando Check Test Session (measurement-demo).

| Prova | Azione | Risultato atteso |
|---|---|---|
| F01 | Aprire `model/plate.ttl`, Ctrl+Shift+M | Diagnostiche DDTA security su modello in chiaro; eventuali altre diagnostiche indipendenti |
| F02 | Manage Analysis Engines, selezionare security | Le diagnostiche SECURITY spariscono, SHACL nel file shacl-probe resta; elenco mostra Disabled |
| F03 | Ripetere selezione security | Diagnostiche SECURITY ricompaiono; stato Enabled |
| F04 | Sostituire il buffer plate.ttl con il contenuto del file esterno `trial-reference/04_BOTH.ttl`, senza salvare | I finding SECURITY del modello in chiaro scompaiono dopo la nuova analisi; il file salvato rimane invariato |
| F05 | Analyze Entire Project | Report JSON/Markdown esterno: cinque completed, goal SECURITY covered, SHACL nativeConforms false e projectionComplete true, risultati Contracts e Patterns disponibili |
| F06 | Annullare la sostituzione del buffer, aggiungere una riga di commento prima di sec:requiresGoal, senza salvare | La violazione ritorna e l'intervallo segue la nuova riga |
| F07 | Ripristinare il buffer senza salvare e riaprire la finestra | Profilo persistente con tutti e cinque attivi, modello originale |

Il comando di attivazione è generico, non modificare `engines.json` per questa
prova. La cartella trial-reference è fuori dal progetto e dal glob dei modelli;
non aggiungere le due versioni al modello contemporaneamente. `completed`
indica esecuzione completata, non conformità o sicurezza runtime. Le shape
sono dimostrative e candidate; la loro non conformità è intenzionale.
Annotare gli esiti osservati, non quelli attesi. La promozione in `tesiStabile`
resta subordinata al collaudo effettivo.
