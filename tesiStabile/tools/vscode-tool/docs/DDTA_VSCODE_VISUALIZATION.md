# DDTA — Visualizzazione contestuale (VIS-INT01)

## Specifica e uso

La scheda **DDTA Visualization** è una terza presentazione della medesima
selezione DOC-05. Dopo l'apertura dell'authoring contestuale, scegliere
**DDTA: Open Context Visualization** dalla palette dei comandi o dal titolo
dell'albero DDTA Documents. **DDTA: Choose Visualization View**, disponibile
nella palette e nel menu dell'albero, apre la scelta dei preset dichiarati.
La scelta viene conservata nello stato locale del workspace. Il default è
definito da `tools/visualization-tool/config/editor-profile.yaml`.

La scheda è una preview Markdown bloccata su un documento virtuale di sola
lettura. Usa il supporto Mermaid disponibile nella preview di VS Code;
non modifica le impostazioni di sicurezza della preview. Se il comando di
preview non è disponibile, apre il sorgente Markdown/Mermaid nello stesso
ambiente. Verificare nella versione effettiva di VS Code che la preview
supporti Mermaid, inclusi HTML labels ed ELK.

La pubblicazione del Turtle completo attiva l'aggiornamento della scheda
aperta; non introduce un secondo timer. Durante una revisione incompleta
il grafico precedente viene sostituito da uno stato esplicito, non
rappresentato come corrente. I warning grafici accompagnano il risultato,
senza bloccare una generazione che il servizio dichiara riuscita.

## Contratti e responsabilità

- `ContextAuthoring` conserva la responsabilità della selezione, del pin,
  della composizione e della temporizzazione DOC-05. Emette il medesimo
  Turtle già pubblicato nella vista contestuale.
- `ContextVisualization` gestisce la presentazione nativa e il menu;
  `VisualizationFlow` conserva solo il Turtle, le revisioni e il preset.
  Non conoscono documenti, MR, DEC, FR o gerarchie.
- `WorkspaceVisualization` acquista i preset con il loader comune e le
  guide dichiarate nel profilo; riusa il Vocabulary Registry corrente del
  coordinatore, anche per i moduli non attivi. Non ricompone documenti.
  Il suo ultimo risultato riuscito è riusabile soltanto con identici input
  effettivi e revisione della conoscenza. **Reload Knowledge** invalida
  la conoscenza grafica e le configurazioni acquisite.
- `VisualizationService` resta indipendente da VS Code. Selezione, modello
  grafico e rendering sono quelli del contratto pubblico v2/v3 G3D.

Trasporto LSP: `ddta/visualizationPresets` con `contractVersion: 1`
restituisce `defaultPreset` e metadati id/name/description.
`ddta/visualize` accetta soltanto `contractVersion: 1`, `requestId`,
`presetId` e `source` (mediaType, content, revision, baseIri), come nel
contratto di acquisizione Turtle. Restituisce direttamente il risultato
pubblico `ddta-visualization-result-v3`. Il client scarta risposte non
correlate alla richiesta e alla revisione corrente.

I preset sono file YAML modificabili; non esiste uno switch Python o TS
sui loro identificatori. Il profilo iniziale acquisisce le guide CORE,
PROCESS e DATA già esercitate dal G3D; eventuali ulteriori guide devono
essere dichiarate esplicitamente e verificate. L'assenza di una guida non
fa inventare uno stile. La selezione di un modulo visibile è distinta dalla
disponibilità di vocabolario e dalla scelta di classi/proprietà.

## Verifiche e limiti

`tests/test_context_visualization.py` verifica la composizione reale,
la selezione indipendente, il buffer non salvato, il riuso e il reload.
`extension/tests/test_visualization_flow.cjs` verifica la correlazione,
l'invalidazione e il menu; il test adapter in test_context_authoring.cjs
verifica il collegamento al contesto.

Questo incremento espone i preset, non ancora l'editor completo di viste,
la vista da TTL autonomo, lo zoom locale o altri formati di rendering.
Non rigenera gli esempi delle guide grafiche.
