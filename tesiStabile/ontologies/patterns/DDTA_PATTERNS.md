# DDTA — Standard generale dei pattern

**Stato — integrazione candidata:** il motore generico, il compilatore TTL→SPARQL e la specializzazione additiva sono integrati nel contesto comune (§12–13). JSON Schema nativo 0.2; collaudo grafico e motore di sicurezza restano futuri. Le query SPARQL manuali sono esempi distinti dal motore generico.

## 1. Scopo e principi

Un pattern descrive una configurazione riconoscibile di entità e relazioni usando il medesimo vocabolario della documentazione DDTA. Il TTL del pattern è anche un esempio didattico di applicazione delle ontologie. La sua rappresentazione grafica deve essere ottenuta dal visualization-tool a partire dal TTL risolto, secondo le guide grafiche pertinenti, senza introdurre convenzioni implicite nel renderer.

Un pattern non è un vincolo obbligatorio, un contratto di riferimento, una regola di sicurezza o una trasformazione del progetto. Il suo riconoscimento non introduce automaticamente nuove asserzioni nel progetto. Una nuova scheda conforme ai costrutti supportati deve essere acquisibile ed eseguibile senza modifiche Python dedicate al dominio o al singolo pattern. Nuovi operatori generali potranno richiedere estensioni esplicite dello standard e del motore.

## 2. Fonti e responsabilità

| Artefatto | Responsabilità |
|---|---|
| Markdown | Descrizione, scopo, limiti, esempi positivi e negativi |
| `yaml ddta-pattern` | Identità, categoria, modulo, dipendenze, specializzazione, ruoli e politica di elaborazione |
| TTL | Struttura positiva del pattern, con identità generiche e termini ontologici fissi |
| TTL risolto | Unione deterministica delle strutture ereditate e locali |
| SPARQL | Interrogazione derivata dal TTL risolto e dalle condizioni dichiarative supportate |
| Mermaid | Rappresentazione generata dal visualization-tool |
| JSON | Occorrenze, binding, evidenze, stato di esecuzione e riferimenti sorgente |

Il TTL di pattern è separato dai grafi del progetto e della conoscenza: non deve essere caricato in essi come se descrivesse individui reali. YAML non duplica le triple, ma ne stabilisce l'interpretazione.

## 3. Dichiarazione candidata

Esempio minimo illustrativo, non ancora una scheda eseguibile dal tool. I nomi e gli IRI sono riservati all'esempio; `PAT-COMM-01` è un identificativo proposto.

```yaml
record: pattern
id: PAT-COMM-01
iri: https://w3id.org/ddta/patterns#PAT-COMM-01
module: core
category: communication
status: proposed
requires: [core]
definition:
  format: turtle
  file: PAT_COMM_01.ttl
variables:
  namespace: https://example.org/ddta/pattern/comm01#
inference: none
```

`id` è un identificativo leggibile, `iri` è l'identità stabile e referenziabile dall'esterno; il registro deve rifiutare duplicati. `module` identifica il responsabile, `category` serve per selezione e organizzazione, `requires` identifica i moduli ontologici necessari; `definition.file` è relativo al documento che contiene la scheda. `status` distingue una proposta da una definizione approvata. `inference` seleziona un profilo esplicito, non una deduzione implicita del motore. `variables.namespace` identifica i ruoli generici; per estensioni si ereditano i namespace del genitore. Nuovi namespace devono essere dichiarati senza ambiguità. Nella prima versione le variabili possono essere tutte restituite; un'eventuale proiezione esplicita sarà definita successivamente. Questi campi sono implementati sperimentalmente in R6; gli esempi di questa guida sono intenzionalmente in blocchi `yaml` non normativi per non duplicare le schede nei cataloghi.

La scoperta dei blocchi avviene nei documenti Markdown selezionati dal progetto, senza elenco Python di pattern. Dipendenze mancanti, cicli, identificativi duplicati, file mancanti o sintassi non supportata sono errori di configurazione, non zero corrispondenze. Un pattern proposto è eseguibile soltanto in modalità sperimentale esplicita.

## 4. Dal TTL alla query

Frammento didattico minimale: riconosce i ruoli d'uso di un canale, non il percorso informativo completo. Non costituisce un progetto CORE completo (ad esempio non specifica gli endpoint del canale).

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix pat: <https://example.org/ddta/pattern/comm01#> .

pat:FunTA a ddta:CommunicationFunction ;
    ddta:usesChannelForOutput pat:Channel .
pat:FunRB a ddta:CommunicationFunction ;
    ddta:usesChannelForInput pat:Channel .
pat:Channel a ddta:CommunicationChannel .
```

Il compilatore interpreta gli IRI nel namespace delle variabili come segnaposto, gli altri IRI e i letterali come costanti RDF. Predicati e classi restano fissi; nella prima versione si escludono predicati variabili e blank node per evitare interpretazioni implicite. Ogni tripla diventa una condizione congiuntiva; la stessa IRI generica diventa sempre la stessa variabile. Nomi SPARQL generati in maniera stabile, senza collisioni anche fra namespace diversi. L'ordine delle triple non ha significato; la serializzazione generata e l'ordinamento dei binding devono essere deterministici. Una possibile query leggibile equivalente è:

```sparql
PREFIX ddta: <https://w3id.org/ddta/core#>
SELECT DISTINCT ?FunTA ?FunRB ?Channel
WHERE {
  ?FunTA a ddta:CommunicationFunction ;
      ddta:usesChannelForOutput ?Channel .
  ?FunRB a ddta:CommunicationFunction ;
      ddta:usesChannelForInput ?Channel .
  ?Channel a ddta:CommunicationChannel .
}
ORDER BY ?FunTA ?FunRB ?Channel
```

La corrispondenza è congiuntiva, non un confronto fra nomi o un confronto di grafi per uguaglianza: il progetto può contenere altre triple. Ruoli diversi possono corrispondere allo stesso individuo salvo condizione esplicita di distinzione. La R6 supporta `distinct`: una lista di gruppi di IRI complete di ruoli, trasformati in tutte le coppie `FILTER (!sameTerm(...))`. È disuguaglianza dei termini RDF, non una prova OWL di individui distinti. Negazione, alternative, condizioni numeriche, proprietà opzionali e percorsi non sono espressi dal semplice TTL positivo: non vanno inferiti dal compilatore; richiedono costrutti espliciti da definire e testare. Le query manuali R4 rimangono prove sperimentali separate.

## 5. Specializzazione e composizione

Il primo esempio completo da sviluppare è un pattern CORE di trasferimento informativo: `FunA` produce contenuto, `FunTA` lo trasmette, `FunRB` lo riceve, `FunB` lo usa. I contratti, gli elementi e la continuità informativa, i ruoli del canale e gli endpoint necessari devono essere espressi con le proprietà CORE effettive. Non si presume che il contenuto sia in chiaro.

Il pattern specialistico di trasmissione cifrata aggiunge soltanto conoscenza, riferendosi alle IRI generiche del pattern CORE. Esempio di metadati (il nome `PAT-CRYPTO-TRANSMISSION-01` è provvisorio per non sovrascrivere l'esistente PAT-CRYPTO-01, relativo all'associazione inversa candidata):

```yaml
record: pattern
id: PAT-CRYPTO-TRANSMISSION-01
iri: https://w3id.org/ddta/patterns#PAT-CRYPTO-TRANSMISSION-01
module: cryptography
category: communication
status: proposed
extends: PAT-COMM-01
requires: [core, cryptography]
definition:
  format: turtle
  file: PAT_CRYPTO_TRANSMISSION_01.ttl
inference: none
```

Frammento illustrativo del delta, da applicare solo quando il pattern CORE completo avrà definito questi ruoli:

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix pat: <https://example.org/ddta/pattern/comm01#> .
@prefix crypto: <https://w3id.org/ddta/cryptography#> .
pat:FunA ddta:hasFunctionType crypto:Encryption .
pat:FunB ddta:hasFunctionType crypto:Decryption .
pat:SourceData ddta:hasContentType crypto:Plaintext .
pat:TransmittedData ddta:hasContentType crypto:Ciphertext .
pat:DestinationData ddta:hasContentType crypto:Plaintext .
```

L'estensione è additiva: niente cancellazioni o sostituzioni; può introdurre nuovi ruoli e triple. Le dipendenze sono acicliche; la risoluzione conserva le IRI complete, unisce le triple e produce un TTL risolto, utilizzabile sia per la query sia per il Mermaid. A parità di grafo e profilo, ogni match specializzato proiettato sui ruoli del genitore è un match del genitore. La composizione di pattern indipendenti (allineamento esplicito dei ruoli e join) rimane da progettare; non basta unire namespace diversi assumendo identità basate sui nomi locali. Non si impone l'esclusività della cifratura sull'intero canale: l'assenza di altri percorsi in chiaro richiede un controllo separato.

## 6. Inferenze e livelli di conoscenza

Il reasoner è separato dal riconoscimento. Un pattern CORE può riconoscere una funzione specializzata; il pattern CRYPTOGRAPHY può aggiungere condizioni sui FunctionType e ContentType. Con un profilo di inferenza esplicito, le gerarchie di classi e le relazioni di specializzazione dei tipi, secondo gli assiomi effettivi, possono rendere riconoscibili triple non dichiarate direttamente. Il profilo, il reasoner e la sua versione, la conoscenza selezionata e il grafo analizzato devono essere registrati. Il profilo `none` usa le triple dichiarate; ulteriori profili saranno definiti e verificati. Non si deve assumere che ogni reasoner implementi tutti gli assiomi OWL del progetto. Il grafo del vocabolario non deve fornire individui generici del pattern né occorrenze spurie; distinguere il contesto di reasoning dalle entità di progetto ammissibili per i binding. L'origine dichiarata/inferita delle triple deve essere tracciabile ove disponibile; non inventare una prova di derivazione se il reasoner non la produce.

## 7. Contratto dei risultati JSON e interoperabilità editor

Il formato DDTA rimane indipendente da VS Code. API e CLI serializzano risultati versionati, non testo da interpretare. L'adattatore editor converte solo le diagnostiche pertinenti in oggetti del Language Server Protocol (LSP); un'occorrenza positiva non è un warning. Il formato del comparatore resta invariato; EngineResult v1 costituisce la busta comune.

Esempio illustrativo, non risultato di una reale esecuzione:

```json
{
  "schemaVersion": "0.2",
  "pattern": "https://w3id.org/ddta/patterns#PAT-COMM-01",
  "status": "executed",
  "inference": "none",
  "matchCount": 1,
  "matches": [
    {
      "id": "example-match-01",
      "bindings": {
        "https://example.org/ddta/pattern/comm01#FunTA": {
          "termType": "NamedNode", "value": "https://example.org/project#Send"
        },
        "https://example.org/ddta/pattern/comm01#FunRB": {
          "termType": "NamedNode", "value": "https://example.org/project#Receive"
        },
        "https://example.org/ddta/pattern/comm01#Channel": {
          "termType": "NamedNode", "value": "https://example.org/project#Channel"
        }
      },
      "evidence": [
        {
          "subject": "https://example.org/project#Send",
          "predicate": "https://w3id.org/ddta/core#usesChannelForOutput",
          "object": {"termType": "NamedNode", "value": "https://example.org/project#Channel"},
          "origin": "asserted"
        }
      ]
    }
  ],
  "diagnostics": []
}
```

L'evidenza è mostrata in forma parziale a scopo didattico; il risultato reale deve conservare tutte le triple richieste dal match, o dichiarare esplicitamente le evidenze non disponibili. Conservare IRI complete, tipi RDF, datatype e lingua dei letterali quando pertinenti, identità dei ruoli, identificativo del pattern e dipendenze risolte. Gli ID delle occorrenze saranno derivati deterministicamente da pattern e binding canonici, non casuali. Registrare inoltre fingerprint del grafo e delle definizioni, versioni dei motori e snapshot dei documenti. Il risultato nativo non contiene coordinate. Le evidenze comuni sono fornite dall’adattatore e risolte dal Source Location Service; le inferenze non hanno coordinate inventate. JSON Schema 0.2 è l’unica versione nativa corrente. La presentazione grafica delle occorrenze resta successiva.

Stati da distinguere: esecuzione completata con zero match; esecuzione completata con match; errore di configurazione; errore di esecuzione; analisi annullata o incompleta. Zero match non significa inesistenza reale né violazione. Non presentare risultati parziali come completi.

### 7.1 Diagnostiche e adattatore LSP

Le diagnostiche dei validatori o delle future regole di valutazione devono contenere codice stabile, severità, messaggio, origine, identità coinvolte, evidenze, eventuali riferimenti a pattern e posizioni. Le occorrenze dei pattern possono essere mostrate tramite hover, navigazione o vista dedicata. L'adattatore LSP usa URI del documento e range, severità numerica LSP (1 errore, 2 warning, 3 information, 4 hint), code, source, message, relatedInformation e data per collegare il report DDTA. Gli intervalli LSP sono a base zero; l'adattatore rispetta la codifica delle posizioni negoziata (UTF-16 di default). Se manca una posizione attendibile, mostrare il risultato a livello di progetto senza inventare una riga. Non attribuire una tripla inferita a una riga che non la contiene; collegare le premesse quando disponibili. Code actions possono aprire la scheda o proporre una modifica solo quando esiste una regola dichiarata pertinente.

## 8. Editing continuo in VS Code: progetto futuro

L'estensione VS Code (client) avvia un Language Server locale, che coordina gli strumenti DDTA tramite API o CLI. Non è necessario avviare un nuovo processo Python per ogni carattere: preferire un servizio persistente con cache, cancellazione e richieste versionate. La configurazione del workspace deve indicare file di progetto, ontologie, guide, pattern e profilo di reasoning; nessuna scansione indiscriminata dell'intero disco.

| Evento | Comportamento proposto |
|---|---|
| Apertura del workspace/documento (`didOpen`) | Caricamento configurazione e prima analisi |
| Modifica (`didChange`) | Sincronizzare buffer non salvato; dopo debounce, ad esempio 500 ms configurabili, controllare sintassi e analisi leggere |
| Salvataggio (`didSave`) | Eseguire anche controlli più costosi secondo configurazione |
| Modifica di ontologie, pattern, altri file del progetto | Invalidare dipendenze e rieseguire le analisi interessate |
| Comando esplicito DDTA | Analisi completa del progetto, riproducibile anche da CLI |

Il server deve leggere i buffer in memoria, non soltanto il file salvato, e comporre lo snapshot coerente del progetto multifile. Se Turtle o YAML è temporaneamente incompleto, pubblicare diagnostica sintattica e sospendere analisi semantiche dipendenti; non mostrare falsi esiti di sicurezza. Annullare o ignorare risultati relativi a revisioni superate; invalidare diagnostiche obsolete. Cache delle ontologie, pattern risolti e query per fingerprint; profili di analisi veloce e completa. Il reasoning e i controlli pesanti possono essere rinviati al salvataggio o a comando. Nessuna scrittura automatica dei sorgenti.

Il server aggrega validazione sintattica, controlli delle dichiarazioni, SHACL, comparatore di contratti e riconoscimento pattern; ognuno conserva la sua semantica. Il client può pubblicare diagnostiche nel pannello Problems (push `textDocument/publishDiagnostics` oppure pull `textDocument/diagnostic`, scelta da effettuare nell'implementazione). Hover, completamenti, navigazione e code actions sono capacità successive. Per completamenti sono necessarie interrogazioni contestuali e un indice di simboli: un pattern riconosciuto non è da solo un motore di autocompletamento.

Riferimenti tecnici ufficiali: [VS Code Language Server Extension Guide](https://code.visualstudio.com/api/language-extensions/language-server-extension-guide), [Programmatic Language Features](https://code.visualstudio.com/api/language-extensions/programmatic-language-features), [Language Server Protocol](https://microsoft.github.io/language-server-protocol/). Questa sezione è una proposta di architettura, non una estensione già disponibile.

## 9. Requisiti futuri per SECURITY e analisi contestuale

Le identità di pattern e occorrenze devono permettere a regole esterne di riferirsi alle configurazioni riconosciute. La conoscenza sulle debolezze, sulle mitigazioni e sull'equivalenza funzionale è separata dai pattern. Esempio: PatA è debole rispetto a S, PatA1 è una alternativa funzionalmente equivalente entro condizioni definite e affronta S; ChannelT può mitigare S nell'ambito pertinente. Se le evidenze mostrano una mitigazione sufficiente nel contesto, la sostituzione con PatA1 potrebbe essere non necessaria. Distinguere debolezza intrinseca, mitigazione contestuale, rischio residuo, informazioni insufficienti, requisiti di difesa in profondità e costi. La cifratura in transito non protegge automaticamente dati agli endpoint. Non dedurre sicurezza da un mancato match né assenza di una protezione dalla sua mancata documentazione. STRIDE sarà una metodologia dichiarativa applicativa, non una dipendenza del motore dei pattern. Non si definiscono ora proprietà SECURITY o trasformazioni del grafo.

## 10. Criteri di accettazione ed estensione

1. Revisionare questa guida e approvare i costrutti minimi. Mantenere identificativi stabili delle prove.
2. Definire il TTL CORE completo di comunicazione e il delta CRYPTOGRAPHY di trasmissione cifrata, verificando contratti e continuità informativa; creare casi positivi, in chiaro e incompleti.
3. Implementare scoperta YAML, validazione, risoluzione delle dipendenze e compilazione generica delle triple in SPARQL. Definire condizioni di distinzione e test di collisioni, costanti, identità condivise, cicli e file mancanti.
4. Generare TTL risolti e Mermaid con gli strumenti DDTA; verificare la resa senza modifiche manuali agli output. Generare query e JSON riproducibili, con comandi CLI documentati.
5. Verificare inferenze dichiarate versus materializzate; testare che il pattern specializzato non produca risultati estranei al genitore. Conservare risultati negativi e distinguere errori da zero match.
6. Aggiungere un nuovo pattern non conosciuto preventivamente dal motore, senza cambiare Python; verificare hash del codice, binding attesi, output deterministici e assenza di scritture nei sorgenti.
7. Definire JSON Schema, API e source map; prototipo editor minimo con analisi su apertura/modifica/salvataggio, test su buffer non salvati e risultati obsoleti. Successivamente completare composizione indipendente e riesaminare PROCESS e DATA; SECURITY e metodologie di analisi restano successive.

## 11. Guide collegate e stato corrente

- [Pattern funzionali](DDTA_FUNCTION_PATTERNS.md): esempio con query SPARQL manuale.
- [Pattern CRYPTOGRAPHY](../cryptography/DDTA_CRYPTOGRAPHY_PATTERNS.md): associazione inversa candidata, non il nuovo pattern di trasmissione cifrata.
- [Guida documentale](../../DDTA_DOCUMENTATION_GUIDE.md): risultati strutturati e authoring (provvisoria).

Le definizioni acquisibili dal motore sono nei cataloghi collegati al §12; le query manuali non sono schede operative.


## 12. Implementazione e perimetro effettivo

- [Pattern CORE comunicativo](DDTA_COMMUNICATION_PATTERNS.md) e [specializzazione CRYPTOGRAPHY](../cryptography/DDTA_CRYPTOGRAPHY_PATTERNS.md): schede `yaml ddta-pattern` effettivamente acquisibili.
- [Pattern-tool](../../tools/pattern-tool/README.md): CLI, API Python, requisiti, formato e limiti.
- [Esperimento completo](../../examples/patterns/transmission/README.md): sei TTL concreti, due modalità di inferenza, risultati e grafici generati.

La scoperta utilizza il servizio comune `ddta_markdown` per selezionare i fence con stringa informativa normalizzata `yaml ddta-pattern`. YAML valida i campi e rifiuta chiavi duplicate. `extends` ammette un genitore; eredita namespace, condizioni di distinzione e dipendenze; i moduli sono uniti. Il motore verifica le classi e proprietà fisse contro il vocabolario OWL generato. Il catalogo è scelto dall’utente; nessuna tabella di pattern nel codice. La CLI autonoma seleziona un pattern con `--pattern`; l’adattatore integrato esegue il catalogo selezionato o gli ID esplicitamente richiesti. Le dipendenze sono controllate in risoluzione del pattern selezionato. I moduli forniti sono dichiarati esplicitamente con `--module` dal chiamante; la verifica di una mappatura modulo→IRI formale resta futura.

I ruoli sono individui RDF nominati (IRI), non letterali né blank node. Le classi e i predicati devono essere fissi, le proprietà dichiarate come OWL ObjectProperty o DatatypeProperty. I letterali nelle triple di pattern possono essere costanti. IRI di ruolo multiple con lo stesso nome locale non collidono perché la query usa variabili numerate per IRI ordinate. `distinct` è ereditato. Un risultato non deve contenere individui del vocabolario come ruoli del progetto. Il TTL risolto è una serializzazione Turtle ordinata di triple a IRI estese; non viene aggiunto al grafo concreto.

`none` interroga soltanto le triple del progetto. `rdfs-chain` è un profilo limitato, non un reasoner OWL completo: espande sottoclassi e sottoproprietà nominate, proprietà transitive e catene di proprietà dichiarate nel vocabolario fornito; parte da fatti del progetto e utilizza il vocabolario come contesto per le catene. Non implementa domain/range, sameAs, inconsistenze, classi anonime, restrizioni esistenziali né una chiusura OWL RL generale. Non dimostra correttezza o sicurezza. È possibile sostituirlo in futuro con un profilo di reasoning più ampio esplicitamente definito. Il parametro CLI `--inference` può scegliere il profilo per l'esperimento; il risultato registra quello effettivo.

La query generata è SPARQL standard positivo (BGP, SELECT DISTINCT, FILTER, ORDER BY). Per evitare prodotti cartesiani nell'ordine statico di RDFLib, il motore usa un valutatore BGP generico che sceglie adattivamente la tripla con meno candidati secondo gli indici RDF. Non cambia la semantica dei filtri o della query; test di confronto con SPARQL standard su piccoli grafi inclusi. Questo è un prototipo locale a esecuzione serializzata, non un servizio concorrente o un'implementazione per grafi di grandi dimensioni.

JSON 0.2 registra l'IRI del pattern, profilo, antenati, fingerprint dei grafi e della definizione, binding, evidenze per tutte le triple richieste e origine asserted/inferred. La scelta dei nomi dei file sorgente e i loro hash sono registrati dalla CLI; il risultato nativo non contiene coordinate, delegate al servizio comune. Le evidenze inferite non hanno una traccia di prova completa. Le diagnostiche di esecuzione distinguono errori e zero match, senza produrre warning di sicurezza. Il JSON Schema è implementato, non ancora un protocollo LSP. Estensione di più pattern indipendenti, condizioni negative, alternative e trasformazioni automatiche restano da studiare.

Il visualization-tool continua a ricevere un TTL risolto. Per renderizzare tipi specialistici si aggiunge una proiezione delle dichiarazioni di tipo effettive estratte dall'ontologia generata; questa proiezione serve esclusivamente al renderer e non introduce condizioni nel pattern. I grafici sono generati senza modificarne manualmente il Mermaid. Le occorrenze grafiche multiple di uno stesso ContractElement preservano l'identità RDF. La verifica grafica visiva resta da effettuare in VS Code.


## 13. Regole di integrazione DDTA (PAT-INT)

| ID | Regola normativa | Verifica automatica |
|---|---|---|
| PAT-INT-01 | Acquisizione esplicita per modulo attivo; unicità delle identità, ruoli dei file disgiunti, opt-in per `proposed`. | `test_selection_and_isolation`, test autonomi YAML/TTL |
| PAT-INT-02 | KnowledgeContext cattura i grafi risolti, la provenienza e gli hash; separa l'appartenenza delle triple a ciascun pattern e trasporta il tutto senza riparsing nel worker. | `test_native_equivalence_and_transport` |
| PAT-INT-03 | Adapter e Template Method comuni, request 3 unica, result 1, equivalenza completa del risultato nativo con la API esistente. Nessun accesso autonomo ai cataloghi nel worker. | `test_native_equivalence_and_transport` |
| PAT-INT-04 | Riconoscimento distinto da diagnostica; evidenze RDF dichiarate per il localizzatore comune, inferenze conservate senza posizione fittizia. | `test_location_and_model_edit` |
| PAT-INT-05 | Revisione coerente, riuso su modifica del modello, reload mirato di cataloghi/definizioni, errore selettivo e riparazione. | `test_saved_dependency_reload_and_repair`, `test_selection_and_isolation` |
| PAT-INT-06 | Nuove schede senza modifiche Python e motori eseguiti indipendentemente sullo stesso snapshot. | `test_new_card_and_joint_profile`, `test_joint_shacl_profile` (richiede pySHACL) |

Le regole si aggiungono senza mutare l'algoritmo di riconoscimento positivo. La configurazione è descritta nel [README del tool](../../tools/pattern-tool/README.md). L'artefatto `patterns` contiene l'unione dei grafi e l'appartenenza per pattern, non una congiunzione di tutte le definizioni. In assenza di artefatto valido non si certifica alcuna esecuzione. La localizzazione delle evidenze è una responsabilità vincolante dell'infrastruttura comune, non del motore. I risultati positivi non devono essere trasformati in warning per ottenere coordinate. La classificazione degli eventuali futuri rilievi avverrà attraverso il Diagnostic Service.
