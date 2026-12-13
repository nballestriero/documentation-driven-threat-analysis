# DDTA — Uso condizionale delle Function (FUNCTIONAL_PATHS_R1)

Stato: revisione candidata successiva a PROCESS_PATHS_CONSOLIDATION_R1,
verificata in Windows con 172 prove. Questa revisione non installa i file
nel repository stabile, non promuove le schede SECURITY candidate e non
introduce classi o proprietà OWL.

## 1. Decisione e riferimenti normativi

La scelta tra alternative è operativa. Gli Step, non le Function, sono
membri del processo. Le Function rimangono la sede degli effetti funzionali
ideali attesi sul contratto al corretto completamento. La catena documentata
`Step → process:invokesProcess → Process → ddta:realizesFunction → Function`
consente di contestualizzare l'uso previsto delle Function in ogni percorso.
Vedere DDTA_PROCESS.md §§9.1–9.3 (in particolare l'interrogazione «Ricostruire
la funzione realizzata da un passo e i contenuti del relativo contratto di
output»); DDTA_CORE.md §§7 e 14. `realizesFunction` ha cardinalità 0..* e
non prova conformità. `invokesProcess` è un richiamo previsto, non un evento
né un vincolo di attesa. `hasSubProcess` e `hasSubFunction` non implicano
richiamo. Non si introduce una caratterizzazione funzionale degli Step.

## 2. Due servizi, due responsabilità

Il servizio comune `ddta_process_paths.resolve_function_uses(graph, path)`
restituisce una tupla di `FunctionUse` immutabili, uno per call site diretto
nell'ordine di visita locale. Il chiamante passa lo stesso grafo asserito o
materializzato usato per `enumerate_paths`. Un processo senza Function
esplicita produce `undeclared`; più associazioni legittime producono
`multiple`, mantenendo gli IRI ma non assegnando loro un ordine interno;
un target non valido produce `invalid-target` (nessuna scelta arbitraria,
nessun identificativo di blank node esposto). `single` indica una sola
Function dichiarata e tipizzata, non un completamento osservato. Nessuna
ricorsione o appiattimento di processi invocati. Il servizio non importa
SECURITY e non modifica il grafo.

L'adattatore `ddta_security.functional_paths.analyze_functional_path`
è consumato da `analyze_paths`. Il risultato mantiene tre sezioni distinte:

| Sezione | Contenuto |
|---|---|
| `modelAnalysis` | Analisi funzionale descrittiva globale, invariata |
| `paths[].analysis` | Analisi locale degli Step e degli accessi DATA, invariata |
| `paths[].functionalUse` | Nuovo: invocazioni dirette, interfacce ed eventuale ipotesi funzionale |

`functionalUse.calls[].interfaces` riporta Function, contratti input/output,
`idealEffects` e `expectedEvidenceIds`. Questi ultimi puntano al payload
**globale**, non al payload locale degli Step; le coperture derivate sono
collegate attraverso `originEvidence`. Sono aspettative documentali al
corretto completamento, non evidenze dell'esecuzione di una chiamata.
`completion`, `runtimeEffectState` e il campo già presente
`invokedProcessEffects` conservano `unknown`.

L'eventuale `functionalUse.hypothesis` è separata e contiene payload, problemi
irrisolti e archi informativi documentali. Le premesse sono: completamento
conforme delle Function selezionate, rispetto delle precedenze funzionali
esplicite e corrispondenze informative documentate. Si selezionano le sole
Function dei richiami diretti, i loro contratti e le dichiarazioni pertinenti;
si conservano le precedenze e le appartenenze funzionali ai sistemi già
presenti. L'interprete riusa SEC-R2/R5/R6, il comparatore originale sul
grafo di progetto asserito e il servizio di proiezione delle occorrenze sul
grafo ristretto. Non si aggiungono triple, non si modifica il catalogo,
non si converte l'ordine degli Step in `mustPrecede` e non si assume
propagazione di effetti attraverso `isDerivedFrom`. Canali e Store sono
fuori da questa ipotesi funzionale diretta e restano separati. La selezione
non riscrive il progetto né modifica l'analisi globale. La conoscenza
specialistica non è fissata in Python: una prova usa OTHER_KNOWLEDGE.ttl.

Il profilo dell'ipotesi richiede un candidato locale con tutti i richiami
associati univocamente a Function distinte, nessun partecipante indeterminato
e nessuna precedenza funzionale inversa rispetto all'ordine di visita dei
call site. Una precedenza non allineata è un limite conservativo del profilo,
non una contraddizione runtime dimostrata. Prefissi incompleti, associazioni
multiple o mancanti, e richiami ripetuti della stessa Function non ricevono
l'ipotesi composta. I record dei call site rimangono disponibili. Non si
inferiscono gli effetti degli Step ordinari non caratterizzati, dei richiami
annidati, del chiamante o di attività esterne. I cicli e le invocazioni
ricorsive mantengono i limiti del servizio strutturale; l'ipotesi diretta non
è una prova di terminazione. La topologia interna del callee può essere
indocumentata: la sua interfaccia funzionale esprime comunque un'aspettativa,
non una prova che sia realizzata. Per ispezionare tutte le definizioni
raggiungibili si usa `enumerate_composition`, senza combinare i rami locali
come se costituissero una sola esecuzione.

## 3. Esperimento riproducibile

`examples/paths/CONDITIONAL_FUNCTION_USE.ttl` contiene F e il suo processo P,
una decisione XOR `UseEncryption`, due catene di Step ordinari e sei callee
con le rispettive Function. I callee sono deliberatamente descritti solo
attraverso l'interfaccia funzionale (nessun passo interno inventato); il
contratto di output della funzione generale F e la conformità completa
alla sua specifica non sono oggetto di questo esperimento. La condizione
non viene valutata. In TRUE, FC applica l'effetto alla rappresentazione
Ciphertext; F1 e F2 documentano la medesima identità in input/output e le
precedenze funzionali FC→F1→F2→FD sono esplicite. FD è inversa e documenta
un output Recovered derivato dalla rappresentazione Ciphertext. Nel ramo
FALSE, FA e FB operano sui dati alternativi, senza nuovo effetto dichiarato.

Schema esplicativo (generato da ChatGPT; non è il rendering normativo del
Visualization Tool):

```mermaid
flowchart TD
  F[Function F]
  subgraph P[Process P]
    Q{Step Choice}
    Q -->|TRUE| SC[Step SC]
    Q -->|FALSE| SA[Step SA]
    SC --> S1[Step S1] --> S2[Step S2] --> SD[Step SD] --> Z[END_PROCESS]
    SA --> SB[Step SB] --> Z
  end
  P -. realizesFunction .-> F
  SC -. invokesProcess .-> PC[Process PC]
  S1 -. invokesProcess .-> P1[Process P1]
  S2 -. invokesProcess .-> P2[Process P2]
  SD -. invokesProcess .-> PD[Process PD]
  SA -. invokesProcess .-> PA[Process PA]
  SB -. invokesProcess .-> PB[Process PB]
  PC -. realizesFunction .-> FC[Function FC]
  P1 -. realizesFunction .-> F1[Function F1]
  P2 -. realizesFunction .-> F2[Function F2]
  PD -. realizesFunction .-> FD[Function FD]
  PA -. realizesFunction .-> FA[Function FA]
  PB -. realizesFunction .-> FB[Function FB]
```

Risultati realmente generati (`*FUNCTION_USE_RESULT.json`):

| Variante | Ramo | Function richiamate (associazioni) | Applicazioni riconosciute | Rimozioni riconosciute |
|---|---|---|---:|---:|
| CONDITIONAL | TRUE | FC, F1, F2, FD | 1 | 1 |
| CONDITIONAL | FALSE | FA, FB | 0 | 0 |
| COMMON_ENCRYPTION | TRUE | FC, F1, F2, FD | 1 | 1 |
| COMMON_ENCRYPTION | FALSE | FC, FA, FB | 1 | 0 |
| WRONG_BRANCH | TRUE | FC, F1, F2 | 1 | 0 |
| WRONG_BRANCH | FALSE | FA, FB, FD | 0 | 0 |

Nell'ultima variante il payload globale riconosce una rimozione sulla catena
CORE documentata, ma le due ipotesi locali non la riconoscono: l'origine e
la rimozione sono in alternative distinte. L'osservazione SEC-R5 irrisolta
nel ramo FALSE non dimostra l'impossibilità della decifratura (il dato
potrebbe essere stato cifrato altrove). L'assenza di evidenza non è prova di
assenza di protezione. Nella variante COMMON_ENCRYPTION, l'evidenza riguarda
l'output Ciphertext di FC anche nel ramo FALSE, non l'output indipendente
di FB. L'analisi non prescrive automaticamente l'uso o l'eliminazione di FD.
La rimozione riferisce l'originEvidence originaria e il target di output
Recovered, non cancella la protezione storica di Ciphertext. La valutazione
della disponibilità effettiva di una proprietà in ogni punto e dei goal
richiesti rimane da completare in SE-04; le ipotesi sono una base per tale
valutazione.

## 4. Riproduzione e verifica

```powershell
python .\integration\test_functional_paths.py
python .\integration\run_process_composition.py `
    .\examples\paths\CONDITIONAL_FUNCTION_USE.ttl `
    --process urn:ddta:function-use:P --function-uses
$trial = Join-Path $env:TEMP ("ddta-functional-paths-" + [guid]::NewGuid().ToString("N"))
python .\integration\prepare.py $trial
foreach ($name in 'CONDITIONAL_FUNCTION_USE','COMMON_ENCRYPTION_FUNCTION_USE','WRONG_BRANCH_FUNCTION_USE') {
    python .\integration\run_se03.py $trial `
        ".\examples\paths\$name.ttl" --process urn:ddta:function-use:P
}
```

Sono 19 nuove prove (5 del servizio comune, 14 dell'adattatore con catalogo
reale). Coprono selezione, criterio, isolamento, assenza di relazioni,
ambiguità/associazioni multiple, ripetizioni, prefissi, identità, controprove
sulle precedenze, corrispondenza dei dati, protezione non ereditata da una
rappresentazione derivata, copertura, funzione realizzata da processi diversi,
conoscenza specialistica alternativa, determinismo e immutabilità. Le
regressioni sono eseguite separatamente; vedere i log in `verification`.
Nessuna prova live dell'editor è inclusa in questa revisione.

## 5. Promozione e passi successivi

Dopo la verifica Windows, definire e applicare il delta di promozione nel
repository TESI: distinguere la promozione del servizio comune dalla
conoscenza SECURITY ancora candidata. Non copiare l'intero pacchetto nella
baseline, non sostituire i file stabili senza verificare la versione locale,
non includere automaticamente nel commit artefatti temporanei, log o altre
modifiche del progettista. Completare il commit/push della revisione approvata
prima di SE-04 (valutazione funzionale dei SecurityGoal), poi SE-05–08 e caso
di studio progressivo. Il pacchetto R1 non esegue Git e non modifica la
baseline. L'estensione live di SECURITY rimane una fase successiva.
