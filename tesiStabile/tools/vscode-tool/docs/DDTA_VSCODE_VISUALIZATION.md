# DDTA — Visualizzazione contestuale (VIS-INT01 / VIS-INT02)

## Specifica e uso

Con **DDTA: Open Contextual Authoring**, selezionare i documenti nel
medesimo albero DOC-05. **DDTA: Open Context Visualization** (palette o
titolo dell'albero) apre una sola scheda DDTA Visualization affiancata
al sorgente, nello stesso VS Code. Non occorrono browser esterni,
impostazioni manuali di sicurezza o estensioni Mermaid del Marketplace.

Le schede in alto corrispondono ai preset dichiarativi del profilo;
**Personalizzata** permette di conservare una configurazione separata.
Tutti i preset sono modificabili localmente: il punto accanto al nome
indica una modifica rispetto alla configurazione di partenza.
**Ripristina preset** elimina le modifiche della scheda attiva;
**Copia in Personalizzata** copia la configurazione della scheda corrente
nella scheda Personalizzata, sostituendone quella precedente. Il preset
originale non cambia. Le modifiche non scrivono nei file YAML e sono
conservate nel workspace, indipendentemente dal contesto documentale.

La colonna Elementi visibili permette di selezionare:
- intere ontologie, indipendentemente dalla selezione delle classi;
- classi e proprietà (Relazioni), raggruppate per ontologia;
- elementi cercandone nome o IRI.

Le classi e proprietà appartenenti ad un modulo escluso mantengono le
loro selezioni per una successiva riattivazione del modulo. Disattivare
PROCESS non disattiva le classi di CORE denominate Process o ProcessStep.
Il vocabolario proviene dal Registry, anche per moduli non attivi nella
vista e per i quali non è stata acquisita una guida. Gli elementi ambigui
o non selezionabili nel contratto sono indicati e non editabili.
Le selezioni di classi iniziali riflettono l'eventuale espansione delle
sottoclassi del preset; alla prima modifica esplicita di una classe
l'insieme effettivo viene convertito in un filtro esatto per consentire
la modifica della singola classe senza imporre scelte gerarchiche.
Restano invariati i parametri del preset non esposti dalla UI (incluso
il tipo di proiezione). Il reset recupera il preset dichiarativo corrente.

Il diagramma occupa il resto della scheda. Si può comprimere la colonna
dei controlli, ingrandire/ridurre il grafico o adattarlo alla larghezza.
**Riferimento** apre la preview Markdown del medesimo artefatto per
confrontare la resa con il precedente VIS-INT01; non è una seconda
composizione né un secondo servizio. **DDTA: Choose Visualization View**
rimane un'alternativa da tastiera.

La pubblicazione del Turtle completo attiva l'aggiornamento della scheda
aperta attraverso il timer DOC-05 esistente. Le sole modifiche grafiche
sono accorpate in un breve intervallo (120 ms); non modificano il Turtle
o la selezione dei documenti. In presenza di Turtle incompleto il grafico
obsoleto viene rimosso; le risposte non più attuali sono scartate.
Le diagnostiche grafiche accompagnano il risultato, senza bloccare un
rendering dichiarato riuscito dal servizio.

## Contratti e responsabilità

- ContextAuthoring conserva selezione, pin, composizione e temporizzazione
  DOC-05; pubblica solamente il Turtle e la sua revisione.
- ContextVisualization gestisce il ciclo di vita della scheda VS Code,
  l'adattatore del pannello, la persistenza e l'anteprima di riferimento.
  VisualizationState conserva le configurazioni e gli override locali;
  VisualizationFlow coordina la richiesta, le revisioni e il risultato.
  Non conoscono documenti, MR, DEC, FR o gerarchie documentali.
- WorkspaceVisualization riusa il loader comune, il profilo grafico,
  il Vocabulary Registry corrente e la risoluzione dei filtri di classe
  del Visualization Tool. La cache vale per identici input effettivi e
  revisione della conoscenza. Reload Knowledge invalida questi dati.
- VisualizationService conserva il contratto pubblico v2/v3 G3D e la
  stessa selezione, proiezione, costruzione e generazione declarativa.
- Il pannello gestisce i controlli; il backend grafico locale riceve solo
  il Mermaid in un iframe sandboxed senza accesso al bridge VS Code. Il
  bundle include Mermaid e ELK con versioni fissate e lockfile. Il
  bootstrap riceve dal processo dell'estensione esclusivamente script
  e stile installati, senza richiedere risorse locali dall'iframe opaco.
  La CSP limita script, stili e immagini locali/data, impedendo
  connessioni esterne. Non sono attivate azioni click dichiarate nei
  diagrammi. L'interfaccia distingue attesa del renderer (15 secondi)
  e attesa del disegno (30 secondi); una scadenza mostra una diagnostica
  di presentazione e la possibilità di usare Riferimento.

Trasporto LSP interno, versione 2 (sostituisce integralmente v1):
- ddta/visualizationViews: richiesta con contractVersion; restituisce
  revisione della conoscenza, defaultPreset, preset e configurazioni,
  limiti effettivi di classe e catalogo delle ontologie/termini.
- ddta/visualize: contractVersion, requestId, source (mediaType, content,
  revision, baseIri), configuration (view, render), knowledgeRevision.
  Il risultato è direttamente ddta-visualization-result-v3.
  Le richieste sulla conoscenza obsoleta vengono rifiutate.
- La persistenza locale è distinta dal contratto LSP e ha una propria
  versione. Le configurazioni dei preset provengono dal profilo e dai
  file YAML, non da switch sugli identificatori in Python o TypeScript.

## Verifiche e limiti

Le prove automatiche verificano composizione reale, selezioni
indipendenti, vocabolario specialistico, caricamento e invalidazione,
reset, copia e persistenza, risposte obsolete e adattatore della scheda
(tests/test_context_visualization.py, extension/tests/test_visualization_*.cjs,
extension/tests/test_context_authoring.cjs).

Il motore non introduce dipendenze semantiche fra moduli nella scelta
grafica e non inventa regole alternative. Una nuova guida si acquisisce
esplicitamente nel profilo e si verifica come in G3D. Non vengono
rigenerati gli esempi delle guide in questo incremento. Lo zoom è
della vista intera, non una vista di dettaglio semantico; non include
selezione per istanza, editor di query, vista da Turtle autonomo o SVG
come artefatto pubblico. Il backend browser impone limiti di un milione
di caratteri Mermaid e 2000 archi; un errore grafico rimane separato
dalle diagnostiche del servizio. I diagrammi molto grandi possono
richiedere ingrandimento e scorrimento. Il collaudo effettivo del pannello
rimane necessario sulla versione di VS Code utilizzata.
