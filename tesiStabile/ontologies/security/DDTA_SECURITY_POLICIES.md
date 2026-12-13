# DDTA — Politiche di sicurezza associate a pattern (candidata R4 — chiarimenti R4.1)

## 1. Intento e responsabilità

Il progettista può richiedere un goal puntualmente con `security:requiresGoal` su un'entità ammessa, oppure dichiarare una politica che si applica alle occorrenze di un pattern. La politica non è un nuovo individuo OWL, non modifica il contratto e non aggiunge triple `requiresGoal` al progetto. Il Pattern Engine riconosce le strutture; il consumatore SECURITY interpreta i binding e verifica i goal. La conoscenza specialistica continua a rispettare SEC-EXT-01–08. Le due modalità sono additive: nessuna politica annulla i goal puntuali. Non si introduce priorità o negazione dei requisiti.

## 2. Regole proposte

| ID | Regola |
|---|---|
| SEC-POL-01 | Una politica identifica un pattern risolto, un SecurityGoal dichiarato e un ambito. L'identità della politica è unica nel catalogo. |
| SEC-POL-02 | Tutti i binding selezionati sono valutati; `where` confronta ruoli con IRI concrete. Un filtro vuoto seleziona tutte le occorrenze. |
| SEC-POL-03 | `transit` delimita il transito del payload sul canale associato ai ruoli; `path` verifica tutti i punti del percorso univoco fra le porte, estremi inclusi. |
| SEC-POL-04 | Gli effetti già acquisiti a monte sono considerati; le protezioni contestuali restano locali. Non si inferiscono proprietà da `isDerivedFrom` senza la semantica specialistica. |
| SEC-POL-05 | Conservare policy ID, match ID, binding, punti, goal, evidenze e stato. Distinguere riconosciuto, copertura non riconosciuta, percorso irrisolto e nessun match. Nessuno di questi stati è una prova di sicurezza reale. |
| SEC-POL-06 | Nuove regole e pattern conformi sono acquisiti senza modificare il motore dei pattern. Una nuova regola non deve richiedere modifiche al valutatore per gli ambiti già supportati. |

## 3. Formato dichiarativo candidato

Il file YAML è una lista di record. Campi obbligatori: `id`, `pattern` (ID del catalogo), `goal` (IRI assoluta di un SecurityGoal), `where` (mappa ruolo IRI -> IRI concreta, anche vuota), `scope`. L'ambito contiene `kind`, `start` e `end`; le porte contengono `operation` (ruolo), `direction` (`output` all'inizio, `input` alla fine), `element` (ruolo). Per `transit` è obbligatorio anche `channel` (ruolo) e l'elemento deve essere lo stesso ai due estremi. Per `path` non si dichiara `channel`: il percorso viene ricostruito dal modello. I nomi dei ruoli sono IRI complete, non label; nessuna duplicazione della struttura TTL nel YAML. Esempi operativi: [POLICIES.yaml](../../examples/policies/POLICIES.yaml) e [LONG_PATH.yaml](../../examples/policies/LONG_PATH.yaml). Il validatore rifiuta campi sconosciuti, ID duplicati, goal non dichiarati, pattern/ruoli sconosciuti e ambiti sintatticamente invalidi. La validità semantica delle porte e del percorso viene verificata in valutazione, non dimostrata dalla sola sintassi.

## 4. Applicazione dinamica delle politiche durante l'evoluzione del progetto

Una politica non identifica un elenco statico di elementi da proteggere. Definisce un insieme di occorrenze attraverso un pattern e gli eventuali filtri sui suoi ruoli. Ogni nuova analisi della documentazione valuta la politica sui binding riconosciuti nella revisione corrente. Un nuovo scambio conforme alla struttura del pattern ricade automaticamente nel suo ambito, senza aggiungere una dichiarazione puntuale `requiresGoal` al nuovo elemento. La politica rimane una sorgente dichiarativa distinta dal modello funzionale; non viene riscritto il grafo del progettista. Le eventuali richieste puntuali rimangono valide indipendentemente dalla politica.

### 4.1 Esempio verificato: nuova comunicazione tra CameraBoundary e ProcessingBoundary

La politica `A-TO-B` in `examples/policies/POLICIES.yaml` seleziona `PAT-BOUNDARY-PAIR-01`, vincola `FromBoundary` e `ToBoundary` rispettivamente a CameraBoundary e ProcessingBoundary, richiede Confidentiality e adotta l'ambito `transit`. Nella variante `04_BOTH.ttl`, lo scambio dell'immagine beneficia di due contributi riconosciuti. Per isolare la politica, il verificatore R4 rimuove le dichiarazioni puntuali `requiresGoal` dalla sola copia in memoria del progetto. Successivamente incorpora `NEW_COMMUNICATION.ttl`, che dichiara SendStatus, ReceiveStatus, StatusPayload e StatusChannel di tipo PlainChannel. La politica non viene modificata.

| Revisione del progetto | Occorrenze selezionate dalla politica A-TO-B | Esito riconosciuto |
|---|---|---|
| Scambio immagine | Scambio immagine | Copertura al transito riconosciuta |
| Aggiunta dello scambio di stato | Scambio immagine e scambio di stato | Copertura immagine; copertura stato non riconosciuta |
| StatusChannel caratterizzato come EncryptedChannel | Entrambi gli scambi | Copertura al transito riconosciuta per entrambi |

Le prove sono riproducibili dalla radice del pacchetto con `python .\review\verify_r4.py` e con `python .\review\verify_r4.py --case 04_BOTH --add-communication`. I risultati conservati in `verification/R4_RESULTS.json` documentano gli esiti di R4. Nessuna dichiarazione puntuale aggiuntiva è richiesta per StatusPayload. Il risultato è riferito al transito, non all'intero percorso o alla sicurezza dell'implementazione.

### 4.2 Responsabilità e generalizzazione

Il Pattern Engine riconosce le strutture e restituisce i binding; SECURITY seleziona le occorrenze e valuta il goal nell'ambito dichiarato usando la conoscenza specialistica. La diagnosi deve conservare l'identità della politica e del match, i ruoli concreti, le evidenze e le revisioni della conoscenza e del progetto. Una politica che non trova match non equivale a una verifica superata: occorre distinguere assenza di occorrenze, descrizione incompleta e percorso irrisolto. Non si presume che un canale privo di protezioni riconosciute sia effettivamente insicuro.

Nell'integrazione con l'editor, la nuova analisi deve essere avviata sulla revisione corrente del progetto (anche sui buffer non salvati secondo il normale ciclo del Language Server). Quando uno scambio viene aggiunto, modificato o eliminato, le corrispondenze e le diagnostiche devono essere aggiornate, senza conservare risultati obsoleti. Questo è un criterio di accettazione dell'integrazione, non un comportamento VS Code già verificato in R4.

Il principio è più generale di SECURITY: un pattern identifica un ambito strutturale riutilizzabile da analisi indipendenti. Altri motori potranno applicare controlli architetturali, organizzativi o di qualità alle occorrenze del medesimo pattern, purché definiscano le rispettive regole e interfacce. Non si attribuisce al Pattern Engine la responsabilità di valutare tali regole e non si introduce ora un motore universale di politiche.

## 5. Confini

Il CORE definisce `Boundary`, `hasBoundary` ed `encloses`. Si può selezionare la coppia A/B con `where`, oppure tutte le coppie distinte con `where: {}`. Il pattern candidato associa l'endpoint sorgente direttamente ad A e quello destinazione direttamente a B. È una condizione positiva: non prova che una risorsa non appartenga anche ad altri confini, né che il canale attraversi un trust boundary. Non inferisce fiducia, isolamento, appartenenza esclusiva o annidamento transitivo. Il progettista seleziona esplicitamente le coppie rilevanti. La futura selezione di tutti i trust boundary richiede una caratterizzazione o una policy che li identifichi; non si introduce una nuova classe per anticiparla. A→B è direzionale; B→A è una regola distinta o rientra nella selezione generale.

## 6. Limiti e integrazione successiva

Il consumatore R4 usa `project_path` e `analyze` di R2/R3: solo percorsi lineari univoci, elementi radice, canale univoco e relazioni di successione documentate. Non garantisce enumerazione esaustiva di percorsi o provenienze con relazioni mancanti, cicli, rami, composizione di elementi o confini sovrapposti. Una mancata corrispondenza non autorizza un risultato conforme; una lacuna riconosciuta non dimostra l'assenza reale di protezioni. I risultati sono JSON di revisione, non diagnostiche EngineResult. Il catalogo è caricato esplicitamente, il formato YAML non è ancora integrato in KnowledgeContext, la severità resta da affidare al Diagnostic Service, la localizzazione al Source Location Service. Nessun aggiornamento del Language Server in R4. Nessuna consultazione esterna nuova: mapping e prove R3 restano disponibili. Il prossimo passo è l'integrazione nel framework, non un ampliamento OWL.
