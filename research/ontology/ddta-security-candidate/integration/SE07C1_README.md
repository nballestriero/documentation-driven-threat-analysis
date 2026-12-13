# SE-07C1 — Gestione generica dei motori nella sessione

Delta candidato sul checkpoint `7b961eb66feec7193bcfacc8496da108a6b9b1bb`;
richiede SE-07B applicato e verificato (308/308 test, 26 suite). Nessuna
modifica a `tesiStabile`. La registrazione dichiarativa e il profilo
`analysis-profile.yaml` esistono già: non vengono sostituiti né duplicati.

- `DDTA: Manage Analysis Engines` sostituisce i due comandi Contracts.
- `ddta/listEngines` legge registro e richieste di sessione; ID, `registered`,
  `configured`, `enabled`. `configured` indica presenza nelle richieste della
  sessione, non necessariamente nel file YAML.
- `ddta/setEngineEnabled` accetta un ID e un Boolean. Preserva timeout e
  opzioni; una nuova richiesta esplicita fuori profilo usa i default esistenti.
- Il cambio invalida i job precedenti e rimuove i soli finding del motore
  interessato; non termina un worker già in corso. Il debounce e il timeout
  rimangono quelli esistenti. Il file YAML non viene riscritto.
- Le guide VS Code e Worker sono aggiornate con diagrammi Mermaid attribuiti
  a ChatGPT. Nessun comando di attivazione specialistico residuo operativo.

Verifica locale sul candidato assemblato: `test_se07c1.py` 3/3 (19,729 s),
`test_lsp.py` 4/4 (7,296 s). Il primo usa `Server.handle`, `Server.tick`,
worker SECURITY e fixture indipendente eseguiti realmente; il replay della
Future usa il risultato reale precedente per verificare la generazione.
Il secondo usa stdio e il vero worker Contracts. Il controllo sintattico
TypeScript tramite transpileModule ha restituito zero errori; non è una
compilazione con i tipi VS Code. `npm install --offline` non ha trovato
`@types/node` in cache (ENOTCACHED), perciò la compilazione completa e il
collaudo GUI rimangono aperti. Attesi 311 test in 27 suite cumulative;
regressione cumulativa ancora da eseguire su Windows. La verifica del ciclo
SECURITY con modifiche non salvate via stdio resta SE-07C2, non è attestata
in questo delta. Nessun commit, staging o push.
