# DDTA — CRYPTOGRAPHY

**Stato:** bozza sperimentale — vocabolario minimo; specifica editoriale candidata. Le schede normative già esistenti sono abilitate nel generatore per la sperimentazione. Il vocabolario non implica garanzie di sicurezza.

## Indice

- [Parte I — Fondamenti e obiettivi](#parte-i--fondamenti-e-obiettivi)
- [Parte II — Definizione del vocabolario](#parte-ii--definizione-del-vocabolario)
- [Parte III — Caratterizzazione semantica e conoscenza riutilizzabile](#parte-iii--caratterizzazione-semantica-e-conoscenza-riutilizzabile)
- [Parte IV — Esempi integrativi](#parte-iv--esempi-integrativi-dal-progetto-ai-suggerimenti-e-alle-analisi)
- [Parte V — Generazione ed interoperabilità](#parte-v--generazione-ed-interoperabilità)

## Parte I — Fondamenti e obiettivi

### 1. Obiettivo

CRYPTOGRAPHY descrive la conoscenza crittografica di un sistema, indipendentemente dalla valutazione della sua sicurezza. Il prefisso RDF è `crypto:`. Il modulo deve poter essere utilizzato direttamente con CORE, senza richiedere SECURITY. Le eventuali dipendenze aggiuntive verranno valutate sperimentalmente.

### 1.1 Perché un modulo specialistico

L’obiettivo non è ridefinire il concetto di funzione, contratto o contenuto, ma renderne interpretabile la natura crittografica. CRYPTOGRAPHY è un caso di studio del procedimento descritto nella [guida generale](../../DDTA_DOCUMENTATION_GUIDE.md) e nel [CORE, sezioni 16–18 e 20.5–20.6](../core/DDTA_CORE.md). Il vocabolario CORE resta proprietario delle definizioni generali. CRYPTOGRAPHY aggiunge individui e associazioni di dominio; la documentazione di un progetto contiene invece le funzioni e i contenuti concreti. La dipendenza è da CORE; PROCESS e DATA possono essere selezionati quando occorre descrivere attività operative o memorizzazione, ma non sono indispensabili al vocabolario crittografico corrente.

### 1.2 Scelte progettuali e loro motivazione

| Domanda | Scelta nel modulo CRYPTOGRAPHY | Perché |
|---|---|---|
| Che cosa effettua una cifratura? | `Function` con `hasFunctionType crypto:Encryption` | La funzione conserva la stessa identità e i propri contratti |
| Come distinguere simmetrica e asimmetrica? | Individui di `FunctionType` con `specializesFunctionType` | Generalizzazione semantica senza una classe per algoritmo |
| Che cosa rappresenta un dato? | `ContentType` e `hasContentType` | La natura informativa è distinta dalla struttura del dato |
| Come riutilizzare una specifica? | Contratti di riferimento del FunctionType | Assistenza all’authoring, non imposizione al progetto |
| Come riconoscere una possibile inversione? | `isInverseFunctionOf` tra tipi, provenienza e continuità nei contratti | Un’associazione tra tipi non identifica da sola una coppia concreta |
| Come valutare la sicurezza? | Regole di analisi separate, conoscenza aggiuntiva ed evidenze | La caratterizzazione non dimostra la sicurezza |

La decisione di usare tipi anziché sottoclassi vale per questa esigenza, non per ogni specializzazione futura. Se occorrono proprietà o vincoli strutturali nuovi si può dichiarare una sottoclasse o una sottoproprietà. L’esempio di rete del CORE §20.4 illustra un caso diverso. Non occorre modificare il codice Python per ogni nuovo individuo specialistico supportato dal formato dichiarativo.

### 1.3 Procedimento riutilizzabile

Definire le domande di dominio; verificare i costrutti CORE disponibili; scegliere il meccanismo minimo; definire namespace e vocabolario; dichiarare eventuali riferimenti e assiomi; costruire esempi concreti positivi e negativi; verificare inferenza, validazione, query, confronto e visualizzazione secondo le esigenze. CRYPTOGRAPHY segue questo percorso con un vocabolario minimo, tre riferimenti di cifratura e prove di caratterizzazione e inversione. Il resto del dominio rimane aperto. I pattern estendono la capacità di riconoscere strutture senza duplicare le identità del progetto: sono descritti nella Parte III.


### 1.4 Esempio A — Estensione mediante individui

![Estensione mediante individui](figures/extension-by-individuals.svg)

*Figura — Schema concettuale generato da ChatGPT. Non è una proiezione normativa DDTA: la rappresentazione esplicita della tassonomia degli individui non è implementata in questa prova.*

`CryptographicKey` e `SymmetricKey` sono individui della stessa classe CORE; la relazione `specializesContentType` li collega senza creare una sottoclasse. Le dichiarazioni normative sono al §6.

### 1.5 Esempio B — Utilizzo della conoscenza in un progetto

Il progettista caratterizza `MessageKey` come chiave simmetrica. Il Mermaid usa il tipo inline, secondo la guida grafica CORE. La generalizzazione a `CryptographicKey` è inferibile mediante gli assiomi del CORE, ma non viene disegnata come fatto dichiarato: il renderer non è un reasoner. Il confronto con un contratto di riferimento è un controllo ulteriore. Il TTL è disponibile nell’[esempio CT-03](../../examples/cryptography/sheets/CT-03.ttl).

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    O_7c83d02eb2c81d("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>MessageKey</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasContentType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>crypto:SymmetricKey</span></div>")
    classDef DDTA_C_e3649365f865 fill:#FFFCF0,stroke:#9CA3AF,color:#9CA3AF,stroke-width:1.2px,rx:7px,ry:7px
    class O_7c83d02eb2c81d DDTA_C_e3649365f865
```

*Mermaid generato dal visualization-tool sul TTL della scheda CT-03 secondo la guida grafica CORE.*

### 2. Dominio della conoscenza crittografica

![CRYPTOGRAPHY — Dominio della conoscenza crittografica](figures/cryptography_knowledge_domain.svg)

*Figura 1 — Mappa introduttiva delle dieci famiglie di conoscenza candidate. Non costituisce una tassonomia OWL né una guida grafica normativa.*

Il perimetro comprende cifratura, hash crittografici, firme digitali, chiavi, accordo e instaurazione di chiavi (inclusi i meccanismi di incapsulamento KEM), MAC, casualità crittografica, certificati, derivazione delle chiavi e tecniche avanzate. Le famiglie non sono necessariamente disgiunte. La mappa non implica che tutte debbano essere formalizzate nella prima versione.

*Nota di provenienza: figura preesistente, conservata dalla baseline; attribuzione originaria da verificare prima della pubblicazione. La figura concettuale del §1.4 è invece generata da ChatGPT.*

### 3. Dimensioni della documentazione

| Dimensione | Domanda |
|---|---|
| Contenuti | Che cosa rappresenta l’informazione? |
| Operazioni | Quale elaborazione viene effettuata? |
| Relazioni | Quali informazioni sono coinvolte e come sono correlate? |
| Algoritmi | Quale tecnica viene utilizzata, quando è pertinente documentarla? |
| Configurazioni | Quali parametri sono rilevanti? |

Riutilizzare i costrutti esistenti prima di introdurne di nuovi. CORE fornisce già `ddta:ContentType` e `ddta:hasContentType`; le caratterizzazioni multiple sono ammesse. La caratterizzazione delle funzioni riutilizza FunctionType e hasFunctionType del CORE. Le specializzazioni sono dichiarate nel modulo specialistico e interpretate mediante le catene OWL generali del CORE. Il nome di un individuo non costituisce evidenza semantica.

### 4. Rapporto con SECURITY

La caratterizzazione di un contenuto come cifrato, firmato o sottoposto a hashing non implica una garanzia di sicurezza. Le regole di analisi possono utilizzare fatti crittografici insieme a quelli degli altri moduli; valutazioni specialistiche e motivazioni delle Decision possono rimanere testuali. Si veda [DDTA Security Analysis Methodology](../security/DDTA_SECURITY_METHODOLOGY.md).

### 5. Perimetro sperimentale

Definire le prime schede a partire da casi concreti, in particolare la negoziazione TLS. Verificare quali concetti siano già rappresentabili con CORE e quali richiedano nuovi costrutti. Definire la guida grafica normativa soltanto dopo la discussione delle schede. La sperimentazione usa i meccanismi generali CORE, non un motore crittografico.

La prova TLS resta una motivazione e un possibile caso applicativo; le prove effettivamente disponibili sono quelle descritte nella Parte IV. La [guida grafica CRYPTOGRAPHY](DDTA_CRYPTOGRAPHY_VISUALIZATION.md) è ancora candidata: associazioni specialistiche di icone e proiezioni non vanno confuse con il supporto effettivo del renderer. Non sono introdotte nuove regole grafiche con questa revisione.

## Parte II — Definizione del vocabolario

### 6. Vocabolario sperimentale minimo

Il dominio potenziale rimane aperto. Non è obiettivo DDTA catalogare algoritmi o dimostrare la loro sicurezza. I dieci gruppi della figura sono una mappa, non un obbligo di implementazione. La prova comprende caratterizzazioni funzionali e informative, con specializzazioni dirette di Encryption e CryptographicKey. I primi contratti di riferimento sono dichiarati in [DDTA_CRYPTOGRAPHY_CONTRACTS.md](DDTA_CRYPTOGRAPHY_CONTRACTS.md), da selezionare insieme a questa guida e a CORE nella generazione ontologica. Il carattere effimero è indipendente; la sua assenza non implica persistenza.

```yaml ddta-namespace
module: cryptography
prefix: crypto
namespace: https://w3id.org/ddta/cryptography#
ontologyIRI: https://w3id.org/ddta/cryptography
```

```yaml ddta-ontology
record: named-individuals
module: cryptography
status: approved
class: ddta:ContentType
individuals:
  - iri: crypto:Plaintext
    label: {en: Plaintext, it: Dato in chiaro}
  - iri: crypto:CryptographicKey
    label: {en: Cryptographic key, it: Chiave crittografica}
  - iri: crypto:SymmetricKey
    label: {en: Symmetric key, it: Chiave simmetrica}
    objectAssertions:
      - {property: ddta:specializesContentType, target: crypto:CryptographicKey}
  - iri: crypto:PublicKey
    label: {en: Public key, it: Chiave pubblica}
    objectAssertions:
      - {property: ddta:specializesContentType, target: crypto:CryptographicKey}
  - iri: crypto:PrivateKey
    label: {en: Private key, it: Chiave privata}
    objectAssertions:
      - {property: ddta:specializesContentType, target: crypto:CryptographicKey}
  - iri: crypto:Ciphertext
    label: {en: Ciphertext, it: Contenuto cifrato}
  - iri: crypto:HashDigest
    label: {en: Cryptographic hash digest, it: Digest crittografico}
  - iri: crypto:DigitalSignature
    label: {en: Digital signature, it: Firma digitale}
```

```yaml ddta-ontology
record: named-individuals
module: cryptography
status: approved
class: ddta:FunctionType
individuals:
  - iri: crypto:Encryption
    label: {en: Encryption, it: Cifratura}
    objectAssertions:
      - {property: ddta:hasReferenceInputContract, target: crypto:EncryptionReferenceInput}
      - {property: ddta:hasReferenceOutputContract, target: crypto:EncryptionReferenceOutput}
  - iri: crypto:SymmetricEncryption
    label: {en: Symmetric encryption, it: Cifratura simmetrica}
    objectAssertions:
      - {property: ddta:specializesFunctionType, target: crypto:Encryption}
      - {property: ddta:hasReferenceInputContract, target: crypto:SymmetricEncryptionReferenceInput}
      - {property: ddta:hasReferenceOutputContract, target: crypto:SymmetricEncryptionReferenceOutput}
  - iri: crypto:AsymmetricEncryption
    label: {en: Asymmetric encryption, it: Cifratura asimmetrica}
    objectAssertions:
      - {property: ddta:specializesFunctionType, target: crypto:Encryption}
      - {property: ddta:hasReferenceInputContract, target: crypto:AsymmetricEncryptionReferenceInput}
      - {property: ddta:hasReferenceOutputContract, target: crypto:AsymmetricEncryptionReferenceOutput}
  - iri: crypto:Decryption
    label: {en: Decryption, it: Decifratura}
    objectAssertions:
      - {property: ddta:isInverseFunctionOf, target: crypto:Encryption}
  - iri: crypto:Hashing
    label: {en: Cryptographic hashing, it: Hashing crittografico}
  - iri: crypto:Signing
    label: {en: Digital signing, it: Firma digitale}
```

Questi tipi caratterizzano responsabilità funzionali e natura dei contenuti senza attribuire automaticamente tipi agli output. Non attribuiscono riservatezza, integrità, autenticità o non ripudio. Una funzione di cifratura non viene confusa con una funzione generica di crittografia. La copertura dei discendenti in un contenitore integralmente cifrato rimane una futura inferenza contestuale distinta dal tipo Ciphertext.

### 6.1 Perché YAML e che cosa significa objectAssertions

YAML è il formato di authoring dichiarativo scelto per mantenere nello stesso Markdown spiegazione leggibile e definizioni elaborabili. Non è un requisito di OWL: il significato formale risiede nel RDF/OWL generato. I blocchi `yaml ddta-ontology` sono la fonte normativa; il generatore valida gli IRI, i riferimenti e i tipi delle proprietà e produce Turtle deterministico. La separazione evita di mantenere manualmente due vocabolari paralleli. Un blocco YAML senza il marcatore normativo è solo un esempio. Il codice Python interpreta lo schema generale, non deve conoscere il nome SymmetricKey.

`objectAssertions` è un campo del formato DDTA, non una proprietà RDF. All'interno della dichiarazione di un individuo permette di indicare le relazioni verso altri individui mediante coppie `property` e `target`. Il soggetto è l'IRI dell'individuo che contiene la lista. Ad esempio, sotto `crypto:SymmetricKey`:

```yaml
objectAssertions:
  - property: ddta:specializesContentType
    target: crypto:CryptographicKey
```

produce la tripla:

```turtle
crypto:SymmetricKey ddta:specializesContentType crypto:CryptographicKey .
```

Non crea la proprietà, non è una sottoclasse e non è una regola di inferenza. La proprietà è definita nel CORE; il modulo specialistico la usa. `datatypeAssertions` è invece destinato a valori letterali (ad esempio cardinalità), non a collegamenti verso individui. Una dichiarazione può contenere più asserzioni: il FunctionType SymmetricEncryption usa lo stesso meccanismo per specializzare Encryption e collegare i due contratti di riferimento. Il generatore verifica proprietà, target, domini, range e duplicati. I riferimenti si trovano nel documento dei contratti, da includere nella stessa generazione.

### 6.2 Tipologie di contenuto: un solo meccanismo

| Tipo | Significato | Specializzazione dichiarata |
|---|---|---|
| Plaintext | Dato in chiaro | — |
| CryptographicKey | Chiave crittografica | — |
| SymmetricKey | Chiave simmetrica | CryptographicKey |
| PublicKey | Chiave pubblica | CryptographicKey |
| PrivateKey | Chiave privata | CryptographicKey |
| Ciphertext | Contenuto cifrato | — |
| HashDigest | Digest crittografico | — |
| DigitalSignature | Firma digitale | — |

L'esempio B mostra il meccanismo comune. La caratterizzazione riguarda il contenuto, non la classe strutturale dell'elemento. La generalizzazione da SymmetricKey a CryptographicKey richiede la conoscenza e gli assiomi CORE: non è una deduzione basata sul nome.

### 6.3 Tipologie funzionali: un solo meccanismo

| Tipo | Responsabilità | Specializzazione / associazione |
|---|---|---|
| Encryption | Cifratura | — |
| SymmetricEncryption | Cifratura simmetrica | Encryption |
| AsymmetricEncryption | Cifratura asimmetrica | Encryption |
| Decryption | Decifratura | Inversa di Encryption |
| Hashing | Calcolo di digest | — |
| Signing | Produzione di firma | — |

I primi tre tipi hanno riferimenti espliciti di input e output. Gli altri non hanno ancora riferimenti. La funzione concreta rimane una Function con la propria identità. Il caso progressivo seguente mostra l'utilità di questa distinzione. Gli esempi individuali esercitano le schede e sono complementari al caso progressivo.

## Parte III — Caratterizzazione semantica e conoscenza riutilizzabile

### 7. Dalla tipologia alla funzione concreta

Esempio illustrativo di una dichiarazione di progetto (frammento Turtle, non parte del vocabolario):

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix crypto: <https://w3id.org/ddta/cryptography#> .
@prefix ex: <https://example.org/ddta/authoring#> .
ex:EncryptData a ddta:Function ;
    ddta:hasFunctionType crypto:SymmetricEncryption .
```

Gli assiomi CORE permettono di derivare anche `ex:EncryptData ddta:hasFunctionType crypto:Encryption`. Il tipo specialistico dichiarato non viene sostituito. La catena non attribuisce automaticamente `Ciphertext` agli output, non copia contratti e non implica che l’operazione sia stata eseguita. La generalizzazione si verifica con un reasoner appropriato; le dichiarazioni e le inferenze restano distinguibili. Per la validazione documentale CORE il regime è invece quello definito nel CORE §1.6.

### 8. Contratti di riferimento: scelta e utilizzo

La conoscenza generale sulla cifratura può suggerire ciò che una funzione dovrebbe ricevere e produrre, ma non deve confondersi con ciò che il progettista dichiara per una funzione concreta. I riferimenti del modulo sono definiti in [DDTA_CRYPTOGRAPHY_CONTRACTS.md](DDTA_CRYPTOGRAPHY_CONTRACTS.md), che espone anche i criteri per crearne di nuovi. Le tre tipologie Encryption, SymmetricEncryption e AsymmetricEncryption hanno riferimenti espliciti separati per direzione; la specializzazione precisa la natura della chiave. Non sono specifiche complete di algoritmi o protocolli. Un tipo può non avere riferimenti; un progetto può documentare contratti personalizzati.

Il confronto R3 seleziona per ciascuna direzione il riferimento disponibile più specifico; proprietari incomparabili rimangono separati. Le corrispondenze si basano su caratterizzazioni e struttura, non sul nome. La cardinalità mancante resta sconosciuta. La struttura annidata e le identità condivise devono essere conservate. Le differenze sono diagnostiche relative al riferimento, non errori SHACL né prove di vulnerabilità. La politica implementata è ancora candidata e non risolve ogni possibile caso: si consulti la [specifica R3](../../tools/ontology-tool/docs/REFERENCE_CONTRACT_COMPARISON.md).

### 9. Pattern: dalla conoscenza alla ricerca

Un pattern riconosce una configurazione di entità e relazioni già documentate; una regola di analisi valuta ulteriori condizioni su di essa. L’ontologia definisce i costrutti, SPARQL riconosce le strutture, SHACL verifica obblighi dichiarati. Un pattern non deve diventare una nuova classe OWL né imporre un vincolo a ogni progetto. Il suo risultato non prova l’esecuzione di una funzione.

Un esempio generico identifica due funzioni collegate attraverso la stessa identità RDF di un elemento di contratto e due trasformazioni informative documentate. La query CORE §18.3 aggiunge l’associazione fra le tipologie funzionali inverse ed è riutilizzabile da qualunque dominio che dichiari tipi inversi. Il pattern specialistico CRYPTOGRAPHY aggiunge a sua volta due condizioni sui tipi Encryption e Decryption: è un esempio di specializzazione della query, non del motore. Il [catalogo di pattern generici](../patterns/DDTA_FUNCTION_PATTERNS.md) e il [caso specialistico CRYPTOGRAPHY](DDTA_CRYPTOGRAPHY_PATTERNS.md) mostrano la query, il legame esplicito tra variabili, gli esempi positivi e negativi e i limiti. Questi due pattern storici sono esperimenti SPARQL manuali. La R6 introduce il motore generico con TTL e specializzazione additiva nel [nuovo esperimento di trasmissione](../../examples/patterns/transmission/README.md), senza sostituire le query storiche. Non sono introdotte nuove dichiarazioni ontologiche.

La stessa metodologia può essere applicata alle strutture operative usando PROCESS, ai trasferimenti usando DATA o a configurazioni che attraversano più moduli. Questo non significa che il confronto di contratti sia già un confronto tra processi. Un futuro riferimento operativo dovrà definire autonomamente il proprio significato e i propri criteri di corrispondenza.

## Parte IV — Esempi integrativi: dal progetto ai suggerimenti e alle analisi

### 10. Perché abbiamo introdotto i contratti di riferimento

Un autore può sapere che una funzione cifra un messaggio senza avere ancora documentato tutti gli ingressi. Il riferimento rappresenta conoscenza riutilizzabile del dominio: consente di suggerire cosa documentare e di confrontare ciò che è stato dichiarato con una specifica conosciuta. Non vogliamo imporre a tutte le funzioni una struttura identica. Una funzione può avere ingressi ulteriori o responsabilità multiple; una differenza può essere legittima. Per questo la validità rispetto al linguaggio CORE (SHACL) è separata dal confronto R3. Le decisioni sul contratto restano dell'autore; il tool non riscrive il TTL.

Il caso seguente mantiene la stessa identità `EncryptData` in cinque versioni alternative successive, da leggere separatamente (non unire i TTL). I risultati sono ottenuti realmente dal comparatore in modalità explore; i grafici sono prodotti dal renderer, che non visualizza automaticamente le diagnostiche.

#### Passo 01 — Solo caratterizzazione

Il progettista dichiara il tipo funzionale. I riferimenti disponibili possono orientare la documentazione; non vengono copiati.

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix crypto: <https://w3id.org/ddta/cryptography#> .
@prefix ex: <https://example.org/ddta/authoring#> .
ex:EncryptData a ddta:Function ; ddta:hasFunctionType crypto:SymmetricEncryption .
```

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    O_de343bfa7e8c25("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>EncryptData</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasFunctionType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>crypto:SymmetricEncryption</span></div>")
    O_8ba99679c04e72("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#909090'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#909090'>Ciphertext</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#909090'>ddta:ContentType</span></div>")
    O_f5982a286573c5("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#909090'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#909090'>Plaintext</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#909090'>ddta:ContentType</span></div>")
    O_4738b61e35c23f("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#909090'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#909090'>SymmetricKey</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#909090'>ddta:ContentType</span></div>")
    classDef DDTA_C_41f7a2acb072 fill:#F1F5F9,stroke:#909090,color:#475569,stroke-width:1px,rx:4px,ry:4px
    class O_4738b61e35c23f,O_8ba99679c04e72,O_f5982a286573c5 DDTA_C_41f7a2acb072
    classDef DDTA_C_1a97e3c85c24 fill:#FFFFFF,stroke:#374151,color:#374151,stroke-width:1.5px
    class O_de343bfa7e8c25 DDTA_C_1a97e3c85c24
```

*Mermaid generato automaticamente dal DDTA visualization-tool secondo la guida grafica CORE.*

**Risultato effettivo:** DDTA-RC-REFERENCE-AVAILABLE; DDTA-RC-REFERENCE-AVAILABLE. [JSON completo](../../examples/cryptography/authoring/PASSO01.json).

#### Passo 02 — Contratti senza caratterizzazioni

L’autore dichiara struttura e cardinalità, ma non il significato dei contenuti. I nomi non bastano per stabilire corrispondenze.

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix crypto: <https://w3id.org/ddta/cryptography#> .
@prefix ex: <https://example.org/ddta/authoring#> .
ex:EncryptData a ddta:Function ; ddta:hasFunctionType crypto:SymmetricEncryption ; ddta:hasInputContract ex:Input ; ddta:hasOutputContract ex:Output .
ex:Input a ddta:Contract ; ddta:hasContractElement ex:Message .
ex:Output a ddta:Contract ; ddta:hasContractElement ex:EncryptedMessage .
ex:Message a ddta:ContractElement ; ddta:minOccurs 1 ; ddta:maxOccurs 1 .
ex:EncryptedMessage a ddta:ContractElement ; ddta:minOccurs 1 ; ddta:maxOccurs 1 .
```

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_de343bfa7e8c25["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>EncryptData</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasFunctionType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>crypto:SymmetricEncryption</span></div>"]
        direction TB
        subgraph G_281a8cf8606454["Contracts"]
            direction LR
            subgraph O_b35c1c1ea06091["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>Input</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · INPUT</span></div>"]
                direction TB
                O_356f4f691af546("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>Message</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:ContractElement</span><span style='display:block;text-align:center;font-size:12px'>1..1</span></div>")
            end
            subgraph O_9f132008aa8e84["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>Output</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · OUTPUT</span></div>"]
                direction TB
                O_8761ba4eaf716f("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>EncryptedMessage</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:ContractElement</span><span style='display:block;text-align:center;font-size:12px'>1..1</span></div>")
            end
        end
    end
    O_8ba99679c04e72("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#909090'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#909090'>Ciphertext</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#909090'>ddta:ContentType</span></div>")
    O_f5982a286573c5("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#909090'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#909090'>Plaintext</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#909090'>ddta:ContentType</span></div>")
    O_4738b61e35c23f("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#909090'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#909090'>SymmetricKey</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#909090'>ddta:ContentType</span></div>")
    classDef DDTA_C_41f7a2acb072 fill:#F1F5F9,stroke:#909090,color:#475569,stroke-width:1px,rx:4px,ry:4px
    class O_4738b61e35c23f,O_8ba99679c04e72,O_f5982a286573c5 DDTA_C_41f7a2acb072
    classDef DDTA_C_79f0ec56fa96 fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:12px,ry:12px
    class O_9f132008aa8e84,O_b35c1c1ea06091 DDTA_C_79f0ec56fa96
    classDef DDTA_C_64f33d7120fc fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:8px,ry:8px
    class G_281a8cf8606454 DDTA_C_64f33d7120fc
    classDef DDTA_C_963300b37fb7 fill:#FFFCF0,stroke:#C6A34D,color:#9CA3AF,stroke-width:1.2px,rx:7px,ry:7px
    class O_356f4f691af546,O_8761ba4eaf716f DDTA_C_963300b37fb7
    classDef DDTA_C_bfb810e84373 fill:#FFFFFF,stroke:#374151,color:#374151,stroke-width:1.5px,rx:14px,ry:14px
    class O_de343bfa7e8c25 DDTA_C_bfb810e84373
```

*Mermaid generato automaticamente dal DDTA visualization-tool secondo la guida grafica CORE.*

**Risultato effettivo:** due hint DDTA-RC-CONTENT-TYPES-UNDOCUMENTED; nessuna attribuzione automatica. [JSON completo](../../examples/cryptography/authoring/PASSO02.json).

#### Passo 03 — Caratterizzazione dei contenuti e chiave non documentata

L’autore precisa il significato del messaggio e del risultato. Ora esiste evidenza semantica per un confronto; la chiave manca rispetto al riferimento.

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix crypto: <https://w3id.org/ddta/cryptography#> .
@prefix ex: <https://example.org/ddta/authoring#> .
ex:EncryptData a ddta:Function ; ddta:hasFunctionType crypto:SymmetricEncryption ; ddta:hasInputContract ex:Input ; ddta:hasOutputContract ex:Output .
ex:Input a ddta:Contract ; ddta:hasContractElement ex:Message .
ex:Output a ddta:Contract ; ddta:hasContractElement ex:EncryptedMessage .
ex:Message a ddta:ContractElement ; ddta:minOccurs 1 ; ddta:maxOccurs 1 .
ex:EncryptedMessage a ddta:ContractElement ; ddta:minOccurs 1 ; ddta:maxOccurs 1 .
ex:Message ddta:hasContentType crypto:Plaintext .
ex:EncryptedMessage ddta:hasContentType crypto:Ciphertext .
```

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_de343bfa7e8c25["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>EncryptData</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasFunctionType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>crypto:SymmetricEncryption</span></div>"]
        direction TB
        subgraph G_281a8cf8606454["Contracts"]
            direction LR
            subgraph O_b35c1c1ea06091["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>Input</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · INPUT</span></div>"]
                direction TB
                O_356f4f691af546("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>Message</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:ContractElement</span><span style='display:block;text-align:center;font-size:12px'>1..1</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasContentType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>crypto:Plaintext</span></div>")
            end
            subgraph O_9f132008aa8e84["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>Output</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · OUTPUT</span></div>"]
                direction TB
                O_8761ba4eaf716f("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>EncryptedMessage</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:ContractElement</span><span style='display:block;text-align:center;font-size:12px'>1..1</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasContentType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>crypto:Ciphertext</span></div>")
            end
        end
    end
    O_4738b61e35c23f("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#909090'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#909090'>SymmetricKey</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#909090'>ddta:ContentType</span></div>")
    classDef DDTA_C_41f7a2acb072 fill:#F1F5F9,stroke:#909090,color:#475569,stroke-width:1px,rx:4px,ry:4px
    class O_4738b61e35c23f DDTA_C_41f7a2acb072
    classDef DDTA_C_79f0ec56fa96 fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:12px,ry:12px
    class O_9f132008aa8e84,O_b35c1c1ea06091 DDTA_C_79f0ec56fa96
    classDef DDTA_C_64f33d7120fc fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:8px,ry:8px
    class G_281a8cf8606454 DDTA_C_64f33d7120fc
    classDef DDTA_C_963300b37fb7 fill:#FFFCF0,stroke:#C6A34D,color:#9CA3AF,stroke-width:1.2px,rx:7px,ry:7px
    class O_356f4f691af546,O_8761ba4eaf716f DDTA_C_963300b37fb7
    classDef DDTA_C_bfb810e84373 fill:#FFFFFF,stroke:#374151,color:#374151,stroke-width:1.5px,rx:14px,ry:14px
    class O_de343bfa7e8c25 DDTA_C_bfb810e84373
```

*Mermaid generato automaticamente dal DDTA visualization-tool secondo la guida grafica CORE.*

**Risultato effettivo:** DDTA-RC-MISSING. [JSON completo](../../examples/cryptography/authoring/PASSO03.json).

#### Passo 04 — Integrazione consapevole della chiave

L’autore decide che la chiave è un ingresso effettivo e la documenta. Il confronto non certifica la sicurezza.

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix crypto: <https://w3id.org/ddta/cryptography#> .
@prefix ex: <https://example.org/ddta/authoring#> .
ex:EncryptData a ddta:Function ; ddta:hasFunctionType crypto:SymmetricEncryption ; ddta:hasInputContract ex:Input ; ddta:hasOutputContract ex:Output .
ex:Input a ddta:Contract ; ddta:hasContractElement ex:Message .
ex:Output a ddta:Contract ; ddta:hasContractElement ex:EncryptedMessage .
ex:Message a ddta:ContractElement ; ddta:minOccurs 1 ; ddta:maxOccurs 1 .
ex:EncryptedMessage a ddta:ContractElement ; ddta:minOccurs 1 ; ddta:maxOccurs 1 .
ex:Message ddta:hasContentType crypto:Plaintext .
ex:EncryptedMessage ddta:hasContentType crypto:Ciphertext .
ex:Input ddta:hasContractElement ex:Key .
ex:Key a ddta:ContractElement ; ddta:hasContentType crypto:SymmetricKey ; ddta:minOccurs 1 ; ddta:maxOccurs 1 .
```

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_de343bfa7e8c25["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>EncryptData</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasFunctionType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>crypto:SymmetricEncryption</span></div>"]
        direction TB
        subgraph G_281a8cf8606454["Contracts"]
            direction LR
            subgraph O_b35c1c1ea06091["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>Input</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · INPUT</span></div>"]
                direction TB
                O_51562d53b6503b("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>Key</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:ContractElement</span><span style='display:block;text-align:center;font-size:12px'>1..1</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasContentType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>crypto:SymmetricKey</span></div>")
                O_356f4f691af546("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>Message</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:ContractElement</span><span style='display:block;text-align:center;font-size:12px'>1..1</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasContentType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>crypto:Plaintext</span></div>")
            end
            subgraph O_9f132008aa8e84["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>Output</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · OUTPUT</span></div>"]
                direction TB
                O_8761ba4eaf716f("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>EncryptedMessage</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:ContractElement</span><span style='display:block;text-align:center;font-size:12px'>1..1</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasContentType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>crypto:Ciphertext</span></div>")
            end
        end
    end
    classDef DDTA_C_79f0ec56fa96 fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:12px,ry:12px
    class O_9f132008aa8e84,O_b35c1c1ea06091 DDTA_C_79f0ec56fa96
    classDef DDTA_C_64f33d7120fc fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:8px,ry:8px
    class G_281a8cf8606454 DDTA_C_64f33d7120fc
    classDef DDTA_C_963300b37fb7 fill:#FFFCF0,stroke:#C6A34D,color:#9CA3AF,stroke-width:1.2px,rx:7px,ry:7px
    class O_356f4f691af546,O_51562d53b6503b,O_8761ba4eaf716f DDTA_C_963300b37fb7
    classDef DDTA_C_bfb810e84373 fill:#FFFFFF,stroke:#374151,color:#374151,stroke-width:1.5px,rx:14px,ry:14px
    class O_de343bfa7e8c25 DDTA_C_bfb810e84373
```

*Mermaid generato automaticamente dal DDTA visualization-tool secondo la guida grafica CORE.*

**Risultato effettivo:** nessuna diagnostica. [JSON completo](../../examples/cryptography/authoring/PASSO04.json).

#### Passo 05 — Ingresso aggiuntivo

L’autore documenta anche un parametro Nonce, senza inventare un ContentType non ancora disponibile. La differenza dal riferimento astratto non rende automaticamente invalido il progetto.

```turtle
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix crypto: <https://w3id.org/ddta/cryptography#> .
@prefix ex: <https://example.org/ddta/authoring#> .
ex:EncryptData a ddta:Function ; ddta:hasFunctionType crypto:SymmetricEncryption ; ddta:hasInputContract ex:Input ; ddta:hasOutputContract ex:Output .
ex:Input a ddta:Contract ; ddta:hasContractElement ex:Message .
ex:Output a ddta:Contract ; ddta:hasContractElement ex:EncryptedMessage .
ex:Message a ddta:ContractElement ; ddta:minOccurs 1 ; ddta:maxOccurs 1 .
ex:EncryptedMessage a ddta:ContractElement ; ddta:minOccurs 1 ; ddta:maxOccurs 1 .
ex:Message ddta:hasContentType crypto:Plaintext .
ex:EncryptedMessage ddta:hasContentType crypto:Ciphertext .
ex:Input ddta:hasContractElement ex:Key .
ex:Key a ddta:ContractElement ; ddta:hasContentType crypto:SymmetricKey ; ddta:minOccurs 1 ; ddta:maxOccurs 1 .
ex:Input ddta:hasContractElement ex:Nonce .
ex:Nonce a ddta:ContractElement ; ddta:minOccurs 1 ; ddta:maxOccurs 1 .
```

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_de343bfa7e8c25["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>EncryptData</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasFunctionType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>crypto:SymmetricEncryption</span></div>"]
        direction TB
        subgraph G_281a8cf8606454["Contracts"]
            direction LR
            subgraph O_b35c1c1ea06091["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>Input</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · INPUT</span></div>"]
                direction TB
                O_51562d53b6503b("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>Key</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:ContractElement</span><span style='display:block;text-align:center;font-size:12px'>1..1</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasContentType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>crypto:SymmetricKey</span></div>")
                O_356f4f691af546("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>Message</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:ContractElement</span><span style='display:block;text-align:center;font-size:12px'>1..1</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasContentType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>crypto:Plaintext</span></div>")
                O_87f251ab9871f6("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>Nonce</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:ContractElement</span><span style='display:block;text-align:center;font-size:12px'>1..1</span></div>")
            end
            subgraph O_9f132008aa8e84["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>Output</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · OUTPUT</span></div>"]
                direction TB
                O_8761ba4eaf716f("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>EncryptedMessage</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:ContractElement</span><span style='display:block;text-align:center;font-size:12px'>1..1</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasContentType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>crypto:Ciphertext</span></div>")
            end
        end
    end
    classDef DDTA_C_79f0ec56fa96 fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:12px,ry:12px
    class O_9f132008aa8e84,O_b35c1c1ea06091 DDTA_C_79f0ec56fa96
    classDef DDTA_C_64f33d7120fc fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:8px,ry:8px
    class G_281a8cf8606454 DDTA_C_64f33d7120fc
    classDef DDTA_C_963300b37fb7 fill:#FFFCF0,stroke:#C6A34D,color:#9CA3AF,stroke-width:1.2px,rx:7px,ry:7px
    class O_356f4f691af546,O_51562d53b6503b,O_8761ba4eaf716f,O_87f251ab9871f6 DDTA_C_963300b37fb7
    classDef DDTA_C_bfb810e84373 fill:#FFFFFF,stroke:#374151,color:#374151,stroke-width:1.5px,rx:14px,ry:14px
    class O_de343bfa7e8c25 DDTA_C_bfb810e84373
```

*Mermaid generato automaticamente dal DDTA visualization-tool secondo la guida grafica CORE.*

**Risultato effettivo:** DDTA-RC-ADDITIONAL-INPUT. [JSON completo](../../examples/cryptography/authoring/PASSO05.json).

### 10.1 Ottenere, leggere e utilizzare il risultato strutturato del confronto

Il comparatore non estrae un JSON già presente nel TTL: elabora il grafo RDF del progetto insieme alla conoscenza specialistica, applica i criteri di confronto e serializza il risultato in JSON. Il Mermaid è invece una rappresentazione grafica del progetto; non è l’ingresso del comparatore. Il principio generale è spiegato nella [guida DDTA, Risultati strutturati degli strumenti](../../DDTA_DOCUMENTATION_GUIDE.md#risultati-strutturati-degli-strumenti).

**Riproduzione dei passi 03 e 04.** Dalla radice `tesiStabile`, generare i vocabolari e lanciare il comparatore sulla medesima funzione prima e dopo l’integrazione della chiave. I report vengono salvati in una directory temporanea, non nei sorgenti. In Windows PowerShell il comando `Set-Content -Encoding UTF8` può aggiungere un BOM, gestito da `Get-Content` nella lettura successiva.

```powershell
$tool = '.\tools\ontology-tool\ontology_from_md.py'
$compare = '.\tools\ontology-tool\compare_reference_contracts.py'
$out = Join-Path $env:TEMP 'DDTA_CRYPTO_JSON_REVIEW'
New-Item -ItemType Directory -Force -Path $out | Out-Null
python $tool --source '.\ontologies\core\DDTA_CORE.md' --source '.\ontologies\cryptography\DDTA_CRYPTOGRAPHY.md' --source '.\ontologies\cryptography\DDTA_CRYPTOGRAPHY_CONTRACTS.md' --generate --output-dir $out
if ($LASTEXITCODE -ne 0) { throw 'Ontology generation failed' }
foreach ($step in @('03','04')) {
    $result = python $compare --project ".\examples\cryptography\authoring\PASSO$step.ttl" --knowledge "$out\core.ttl" "$out\cryptography.ttl" --function 'https://example.org/ddta/authoring#EncryptData' --mode explore
    if ($LASTEXITCODE -ne 0) { throw "Comparison failed: $step" }
    $result | Set-Content -LiteralPath "$out\PASSO$step.json" -Encoding UTF8
}
Get-Content "$out\PASSO03.json" -Raw
```

**Estratto effettivo del passo 03.** I valori seguenti provengono dal report originale; sono stati omessi alcuni campi e il confronto di output per brevità. Non è lo schema completo dell'API.

```json
{
  "function": "https://example.org/ddta/authoring#EncryptData",
  "mode": "explore",
  "diagnosticPolicy": {"id": "DDTA-DESIGN", "version": 1},
  "comparisons": [
    {
      "direction": "input",
      "reference": "https://w3id.org/ddta/cryptography#SymmetricEncryptionReferenceInput",
      "matches": [
        {
          "referencePath": [
            "https://w3id.org/ddta/cryptography#SymmetricEncryptionReferenceSource"
          ],
          "concretePath": [
            "https://example.org/ddta/authoring#Message"
          ],
          "evidence": "compatibleContentType"
        }
      ]
    }
  ],
  "diagnostics": [
    {
      "code": "DDTA-RC-MISSING",
      "severity": "warning",
      "policy": "DDTA-DESIGN",
      "classificationStatus": "classified",
      "subject": "https://w3id.org/ddta/cryptography#SymmetricEncryptionReferenceKey",
      "evidence": {
        "referencePath": [
          "https://w3id.org/ddta/cryptography#SymmetricEncryptionReferenceKey"
        ]
      },
      "location": null,
      "conditionalOnReference": true,
      "adoptionAsserted": false,
      "direction": "input",
      "concrete": "https://example.org/ddta/authoring#Input"
    }
  ]
}
```

| Campo | Interpretazione nel caso concreto |
|---|---|
| `function`, `mode` | Identificano EncryptData e il confronto esplorativo |
| `diagnosticPolicy`, `policy`, `classificationStatus` | Identificano la politica applicata e la classificazione |
| `reference`, `direction` | Identificano il riferimento di ingresso selezionato |
| `referencePath`, `concretePath` in `matches` | L’elemento sorgente del riferimento trova una corrispondenza nel messaggio concreto |
| `evidence: compatibleContentType` | La corrispondenza è supportata dalla caratterizzazione semantica, non dal nome |
| `DDTA-RC-MISSING`, `subject` | Non è stata trovata una corrispondenza supportata per la chiave attesa |
| `conditionalOnReference: true`, `adoptionAsserted: false` | La segnalazione è relativa al riferimento, non impone la sua adozione |
| `location: null` | Il motore non conosce ancora la posizione nel testo sorgente |

**Utilizzo pratico da parte di un altro programma.** PowerShell può leggere il report come dati, senza interpretare il campo testuale `message`:

```powershell
$r03 = Get-Content "$out\PASSO03.json" -Raw | ConvertFrom-Json
$r04 = Get-Content "$out\PASSO04.json" -Raw | ConvertFrom-Json
$r03.diagnostics | Where-Object { $_.code -eq 'DDTA-RC-MISSING' } | Select-Object code, severity, direction, subject, concrete
"Passo 03: $(@($r03.diagnostics).Count) diagnostiche"
"Passo 04: $(@($r04.diagnostics).Count) diagnostiche"
```

Risultato atteso: una diagnostica al passo 03 e zero al passo 04. Il report del passo 04 contiene anche la corrispondenza fra `SymmetricEncryptionReferenceKey` e `Key`. Un’applicazione può mostrare la segnalazione e indicare il contratto concreto da esaminare; dopo una decisione del progettista può rieseguire il confronto. Zero diagnostiche non dimostra conformità generale o sicurezza. Per evidenziare automaticamente la riga in VS Code occorrerà un adapter che associ le IRI ai sorgenti: non è una funzione già disponibile.

### 11. Perché abbiamo introdotto i pattern

Il confronto dei contratti risponde a una domanda locale: come è documentata una funzione rispetto a un riferimento? Non risponde a domande che attraversano più funzioni. Quando il progetto cresce, occorre individuare automaticamente le strutture rilevanti senza conoscere in anticipo gli IRI delle funzioni. Un pattern è una struttura dichiarativa riutilizzabile; il motore genera una query che restituisce le identità effettive trovate nel grafo, da sottoporre eventualmente a una regola di analisi. Le prove storiche qui sotto usano ancora SPARQL scritto a mano. Qui PAT-FUN-01 cerca continuità informativa e PAT-CRYPTO-01 restringe il risultato usando la conoscenza delle tipologie inverse. Il pattern non aggiunge triple e non è un vincolo SHACL. Le due versioni seguenti sono alternative dello stesso esempio.

#### Passo 06 — Prima della provenienza completa

Tre funzioni sono documentate; manca la provenienza del risultato della decifratura. La struttura ricercata non è riconosciuta.

```turtle
# Non-normative reproducible regression fixture for provenance and inverse types.
# Keep with test_provenance_and_inverse.py; not a production system model.
# Static illustrative experiment; no runtime or security claims.
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix crypto: <https://w3id.org/ddta/cryptography#> .
@prefix ex: <https://example.org/ddta/inverse-experiment#> .

ex:EncryptA a ddta:Function ; ddta:hasFunctionType crypto:Encryption ;
    ddta:hasInputContract ex:InputA ; ddta:hasOutputContract ex:OutputA .
ex:EncryptB a ddta:Function ; ddta:hasFunctionType crypto:Encryption ;
    ddta:hasInputContract ex:InputB ; ddta:hasOutputContract ex:OutputB .
ex:DecryptA a ddta:Function ; ddta:hasFunctionType crypto:Decryption ;
    ddta:hasInputContract ex:DecryptInputA ; ddta:hasOutputContract ex:DecryptOutputA .

ex:InputA a ddta:Contract ; ddta:hasContractElement ex:MessageA, ex:KeyA .
ex:OutputA a ddta:Contract ; ddta:hasContractElement ex:MessageA1 .
ex:InputB a ddta:Contract ; ddta:hasContractElement ex:MessageB, ex:KeyB .
ex:OutputB a ddta:Contract ; ddta:hasContractElement ex:MessageB1 .
ex:DecryptInputA a ddta:Contract ; ddta:hasContractElement ex:MessageA1, ex:KeyA .
ex:DecryptOutputA a ddta:Contract ; ddta:hasContractElement ex:MessageA2 .

ex:MessageA a ddta:ContractElement .
ex:MessageB a ddta:ContractElement .
ex:KeyA a ddta:ContractElement .
ex:KeyB a ddta:ContractElement .
ex:MessageA1 a ddta:ContractElement ; ddta:isDerivedFrom ex:MessageA .
ex:MessageB1 a ddta:ContractElement ; ddta:isDerivedFrom ex:MessageB .
ex:MessageA2 a ddta:ContractElement .
```

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_37f63135e3d7d0["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>DecryptA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasFunctionType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>crypto:Decryption</span></div>"]
        direction TB
        subgraph G_bc7ca34fde5948["Contracts"]
            direction LR
            subgraph O_2cfcfdc74d7012["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>DecryptInputA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · INPUT</span></div>"]
                direction TB
                O_a404d5fb76bae1("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>KeyA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
                O_e8f943466311ea("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>MessageA1</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
            end
            subgraph O_4645b532aa5d82["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>DecryptOutputA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · OUTPUT</span></div>"]
                direction TB
                O_026863184e60ee("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>MessageA2</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
            end
        end
    end
    subgraph O_2f83453ae122a9["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>EncryptA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasFunctionType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>crypto:Encryption</span></div>"]
        direction TB
        subgraph G_37068643dcdd15["Contracts"]
            direction LR
            subgraph O_589f50ed3ab2f3["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>InputA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · INPUT</span></div>"]
                direction TB
                O_f9c7da032c265e("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>KeyA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
                O_33f4a4309c79a8("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>MessageA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
            end
            subgraph O_f42bb1b473f82f["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>OutputA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · OUTPUT</span></div>"]
                direction TB
                O_efeee4911fa390("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>MessageA1</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
            end
    G_4e9c8680bd673b(["isDerivedFrom"])
    O_efeee4911fa390 --- G_4e9c8680bd673b --> O_33f4a4309c79a8
        end
    end
    subgraph O_eab451bdff6845["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>EncryptB</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasFunctionType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>crypto:Encryption</span></div>"]
        direction TB
        subgraph G_22f0e182ccbc21["Contracts"]
            direction LR
            subgraph O_67770dac489888["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>InputB</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · INPUT</span></div>"]
                direction TB
                O_d110e2e14b1f2e("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>KeyB</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
                O_41d22004b162bb("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>MessageB</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
            end
            subgraph O_20cc7beca7821f["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>OutputB</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · OUTPUT</span></div>"]
                direction TB
                O_356510b49bd8f6("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>MessageB1</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
            end
    G_89d0f83142a011(["isDerivedFrom"])
    O_356510b49bd8f6 --- G_89d0f83142a011 --> O_41d22004b162bb
        end
    end
    classDef DDTA_C_77f933282724 fill:#EFF6FF,stroke:#2563EB,color:#2563EB,rx:12px,ry:12px
    class G_4e9c8680bd673b,G_89d0f83142a011 DDTA_C_77f933282724
    classDef DDTA_C_79f0ec56fa96 fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:12px,ry:12px
    class O_20cc7beca7821f,O_2cfcfdc74d7012,O_4645b532aa5d82,O_589f50ed3ab2f3,O_67770dac489888,O_f42bb1b473f82f DDTA_C_79f0ec56fa96
    classDef DDTA_C_64f33d7120fc fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:8px,ry:8px
    class G_22f0e182ccbc21,G_37068643dcdd15,G_bc7ca34fde5948 DDTA_C_64f33d7120fc
    classDef DDTA_C_e3649365f865 fill:#FFFCF0,stroke:#9CA3AF,color:#9CA3AF,stroke-width:1.2px,rx:7px,ry:7px
    class O_026863184e60ee,O_33f4a4309c79a8,O_356510b49bd8f6,O_41d22004b162bb,O_a404d5fb76bae1,O_d110e2e14b1f2e,O_e8f943466311ea,O_efeee4911fa390,O_f9c7da032c265e DDTA_C_e3649365f865
    classDef DDTA_C_bfb810e84373 fill:#FFFFFF,stroke:#374151,color:#374151,stroke-width:1.5px,rx:14px,ry:14px
    class O_2f83453ae122a9,O_37f63135e3d7d0,O_eab451bdff6845 DDTA_C_bfb810e84373
    linkStyle 0,1 stroke:#2563EB,stroke-width:1.8px,stroke-dasharray:6 4
    linkStyle 2,3 stroke:#2563EB,stroke-width:1.8px,stroke-dasharray:6 4
```

*Mermaid generato automaticamente dal DDTA visualization-tool secondo la guida grafica CORE.*

**Risultato effettivo:** PAT_FUN_01: 0 risultati; PAT_CRYPTO_01: 0 risultati. [JSON completo](../../examples/cryptography/authoring/PASSO06.json).

#### Passo 07 — Dopo la dichiarazione della provenienza

La provenienza è esplicitata. Il pattern individua la coppia EncryptA–DecryptA e non EncryptB. Non prova che il valore originale sia recuperato.

```turtle
# Non-normative reproducible regression fixture for provenance and inverse types.
# Keep with test_provenance_and_inverse.py; not a production system model.
# Static illustrative experiment; no runtime or security claims.
@prefix ddta: <https://w3id.org/ddta/core#> .
@prefix crypto: <https://w3id.org/ddta/cryptography#> .
@prefix ex: <https://example.org/ddta/inverse-experiment#> .

ex:EncryptA a ddta:Function ; ddta:hasFunctionType crypto:Encryption ;
    ddta:hasInputContract ex:InputA ; ddta:hasOutputContract ex:OutputA .
ex:EncryptB a ddta:Function ; ddta:hasFunctionType crypto:Encryption ;
    ddta:hasInputContract ex:InputB ; ddta:hasOutputContract ex:OutputB .
ex:DecryptA a ddta:Function ; ddta:hasFunctionType crypto:Decryption ;
    ddta:hasInputContract ex:DecryptInputA ; ddta:hasOutputContract ex:DecryptOutputA .

ex:InputA a ddta:Contract ; ddta:hasContractElement ex:MessageA, ex:KeyA .
ex:OutputA a ddta:Contract ; ddta:hasContractElement ex:MessageA1 .
ex:InputB a ddta:Contract ; ddta:hasContractElement ex:MessageB, ex:KeyB .
ex:OutputB a ddta:Contract ; ddta:hasContractElement ex:MessageB1 .
ex:DecryptInputA a ddta:Contract ; ddta:hasContractElement ex:MessageA1, ex:KeyA .
ex:DecryptOutputA a ddta:Contract ; ddta:hasContractElement ex:MessageA2 .

ex:MessageA a ddta:ContractElement .
ex:MessageB a ddta:ContractElement .
ex:KeyA a ddta:ContractElement .
ex:KeyB a ddta:ContractElement .
ex:MessageA1 a ddta:ContractElement ; ddta:isDerivedFrom ex:MessageA .
ex:MessageB1 a ddta:ContractElement ; ddta:isDerivedFrom ex:MessageB .
ex:MessageA2 a ddta:ContractElement ; ddta:isDerivedFrom ex:MessageA1 .
```

```mermaid
%%{init: {"htmlLabels":true,"theme":"base","layout":"elk"}}%%
flowchart TB
    subgraph O_37f63135e3d7d0["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>DecryptA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasFunctionType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>crypto:Decryption</span></div>"]
        direction TB
        subgraph G_bc7ca34fde5948["Contracts"]
            direction LR
            subgraph O_2cfcfdc74d7012["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>DecryptInputA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · INPUT</span></div>"]
                direction TB
                O_a404d5fb76bae1("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>KeyA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
                O_e8f943466311ea("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>MessageA1</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
            end
            subgraph O_4645b532aa5d82["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>DecryptOutputA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · OUTPUT</span></div>"]
                direction TB
                O_026863184e60ee("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>MessageA2</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
            end
    G_2d84facbd3dad3(["isDerivedFrom"])
    O_026863184e60ee --- G_2d84facbd3dad3 --> O_e8f943466311ea
        end
    end
    subgraph O_2f83453ae122a9["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>EncryptA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasFunctionType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>crypto:Encryption</span></div>"]
        direction TB
        subgraph G_37068643dcdd15["Contracts"]
            direction LR
            subgraph O_589f50ed3ab2f3["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>InputA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · INPUT</span></div>"]
                direction TB
                O_f9c7da032c265e("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>KeyA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
                O_33f4a4309c79a8("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>MessageA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
            end
            subgraph O_f42bb1b473f82f["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>OutputA</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · OUTPUT</span></div>"]
                direction TB
                O_efeee4911fa390("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>MessageA1</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
            end
    G_4e9c8680bd673b(["isDerivedFrom"])
    O_efeee4911fa390 --- G_4e9c8680bd673b --> O_33f4a4309c79a8
        end
    end
    subgraph O_eab451bdff6845["<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#374151'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#374151'>EncryptB</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#374151'>ddta:Function</span><span style='display:block;border-top:1px solid #909090;margin-top:5px;padding-top:4px;font-size:12px;color:#64748B'>hasFunctionType</span><span style='display:block;margin:3px;padding:3px 8px;border:1px solid #909090;border-radius:4px;background:#F1F5F9;color:#475569;font-size:12px'>crypto:Encryption</span></div>"]
        direction TB
        subgraph G_22f0e182ccbc21["Contracts"]
            direction LR
            subgraph O_67770dac489888["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>InputB</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · INPUT</span></div>"]
                direction TB
                O_d110e2e14b1f2e("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>KeyB</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
                O_41d22004b162bb("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>MessageB</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
            end
            subgraph O_20cc7beca7821f["<img src='data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHdpZHRoPSIyOCIgaGVpZ2h0PSIyOCIgdmlld0JveD0iMCAwIDI4IDI4IiBmaWxsPSJub25lIiBzdHJva2U9IiNDNkEzNEQiIHN0cm9rZS13aWR0aD0iMS44IiBzdHJva2UtbGluZWNhcD0icm91bmQiIHN0cm9rZS1saW5lam9pbj0icm91bmQiPjxwYXRoIGQ9Ik03IDIuN2gxMGw1IDV2MTcuNUg3YTIgMiAwIDAgMS0yLTJWNC43YTIgMiAwIDAgMSAyLTJaIi8+PHBhdGggZD0iTTE3IDIuN3Y1aDVNOSAxM2g4TTkgMTdoNE0xNC41IDIxbDIgMiA0LTQiLz48L3N2Zz4=' width='27' height='27'/><div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#C6A34D'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#C6A34D'>OutputB</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#C6A34D'>ddta:Contract · OUTPUT</span></div>"]
                direction TB
                O_356510b49bd8f6("<div style='display:inline-block;text-align:center;white-space:nowrap;line-height:1.4;padding:8px 12px;background:transparent;opacity:1;color:#9CA3AF'><span style='display:block;text-align:center;font-size:17px;font-weight:700;color:#9CA3AF'>MessageB1</span><span style='display:block;text-align:center;font-size:12px;font-weight:400;color:#9CA3AF'>ddta:ContractElement</span></div>")
            end
    G_89d0f83142a011(["isDerivedFrom"])
    O_356510b49bd8f6 --- G_89d0f83142a011 --> O_41d22004b162bb
        end
    end
    classDef DDTA_C_77f933282724 fill:#EFF6FF,stroke:#2563EB,color:#2563EB,rx:12px,ry:12px
    class G_2d84facbd3dad3,G_4e9c8680bd673b,G_89d0f83142a011 DDTA_C_77f933282724
    classDef DDTA_C_79f0ec56fa96 fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:12px,ry:12px
    class O_20cc7beca7821f,O_2cfcfdc74d7012,O_4645b532aa5d82,O_589f50ed3ab2f3,O_67770dac489888,O_f42bb1b473f82f DDTA_C_79f0ec56fa96
    classDef DDTA_C_64f33d7120fc fill:#FFF8DE,stroke:#C6A34D,color:#C6A34D,stroke-width:1.5px,rx:8px,ry:8px
    class G_22f0e182ccbc21,G_37068643dcdd15,G_bc7ca34fde5948 DDTA_C_64f33d7120fc
    classDef DDTA_C_e3649365f865 fill:#FFFCF0,stroke:#9CA3AF,color:#9CA3AF,stroke-width:1.2px,rx:7px,ry:7px
    class O_026863184e60ee,O_33f4a4309c79a8,O_356510b49bd8f6,O_41d22004b162bb,O_a404d5fb76bae1,O_d110e2e14b1f2e,O_e8f943466311ea,O_efeee4911fa390,O_f9c7da032c265e DDTA_C_e3649365f865
    classDef DDTA_C_bfb810e84373 fill:#FFFFFF,stroke:#374151,color:#374151,stroke-width:1.5px,rx:14px,ry:14px
    class O_2f83453ae122a9,O_37f63135e3d7d0,O_eab451bdff6845 DDTA_C_bfb810e84373
    linkStyle 0,1 stroke:#2563EB,stroke-width:1.8px,stroke-dasharray:6 4
    linkStyle 2,3 stroke:#2563EB,stroke-width:1.8px,stroke-dasharray:6 4
    linkStyle 4,5 stroke:#2563EB,stroke-width:1.8px,stroke-dasharray:6 4
```

*Mermaid generato automaticamente dal DDTA visualization-tool secondo la guida grafica CORE.*

**Risultato effettivo:** PAT_FUN_01: 1 risultati; PAT_CRYPTO_01: 1 risultati. [JSON completo](../../examples/cryptography/authoring/PASSO07.json).

#### 11.1 Risultati dei pattern e loro utilizzo

I [risultati del passo 07](../../examples/cryptography/authoring/PASSO07.json) sono un esempio di serializzazione didattica dei binding SPARQL: per ogni file `.rq` è presente una lista di righe, ciascuna con cinque IRI nell’ordine `forward`, `reverse`, `source`, `intermediate`, `result`. Il passo 06 contiene liste vuote. Non è lo stesso schema del comparatore: non contiene diagnostiche, ma identità selezionate dalla query. Un programma può utilizzare queste identità per recuperare contratti o altre evidenze e condurre analisi ulteriori, senza conoscere anticipatamente i nomi delle funzioni. L’assenza di righe non è un errore né prova che il comportamento reale non esista.

### 12. Come studiare le decisioni del comparatore

La prova progressiva non esaurisce le decisioni del comparatore. Per riprendere la revisione, usare la [specifica tecnica](../../tools/ontology-tool/docs/REFERENCE_CONTRACT_COMPARISON.md) e le [regole dei riferimenti](DDTA_CRYPTOGRAPHY_CONTRACTS.md). La suite `test_reference_comparison.py` contiene le verifiche di regressione.

| Decisione | Utilità concreta |
|---|---|
| Riferimento più specifico per direzione | Suggerire SymmetricKey anziché la sola CryptographicKey |
| Nessun contratto / nessun tipo / nessuna sovrapposizione | Distinguere disponibilità, mancanza di evidenza e differenza; non inventare corrispondenze |
| Tipo più specifico compatibile | Riutilizzare la gerarchia dichiarata, non i nomi |
| Obbligatorio mancante e facoltativo assente | Segnalare una lacuna relativa al riferimento senza imporre gli opzionali |
| Cardinalità | Confrontare intervalli noti; assente significa sconosciuto, non infinito |
| Elementi aggiuntivi | Segnalare differenze e copertura rispetto ad altri riferimenti selezionati |
| Ambiguità | Conservare alternative invece di scegliere arbitrariamente |
| Struttura annidata e identità condivise | Non confondere contenuti in posizioni diverse o individui distinti |
| Tipi multipli | Conservare riferimenti incomparabili separati, non fonderli |
| Limite di ricerca | Restituire non risolto, non una scelta parziale |

Questi criteri sono politiche implementate da revisionare, non nuovi assiomi OWL. Explore ed explicit mantengono le stesse regole di ammissibilità; le differenze sono warning condizionati al riferimento nella politica predefinita, non errori normativi. L’adattatore Contracts è disponibile nel framework comune; il collaudo grafico VS Code è distinto. Per studiare i singoli casi, leggere il JSON completo, individuare i percorsi e le identità che giustificano la diagnostica e decidere se la politica è adeguata; non basta contare i warning.

Per i pattern, leggere dopo il passo 07 il [pattern generico](../patterns/DDTA_FUNCTION_PATTERNS.md) e quello [specialistico](DDTA_CRYPTOGRAPHY_PATTERNS.md). Il risultato positivo restituisce forward=EncryptA, reverse=DecryptA, source=MessageA, intermediate=MessageA1, result=MessageA2. Si può usare questa riga per selezionare la parte del progetto da analizzare; eventuali regole di sicurezza sono ancora da definire. Le query storiche sono eseguibili direttamente; la R6 dispone anche di un motore generico per strutture TTL e specializzazioni additive. La composizione di pattern indipendenti resta futura. PROCESS e DATA potranno fornire ulteriori strutture da riconoscere senza modificare il significato del pattern corrente.

## Parte V — Generazione ed interoperabilità

### 13. Riproduzione delle prove

Eseguire i comandi dalla radice `tesiStabile` della copia di revisione. Conservare le dipendenze indicate nei file `requirements.txt` degli strumenti; non modificare l’ambiente Python senza necessità. I risultati vanno nella directory temporanea, non nei sorgenti.

```powershell
$tool = '.\tools\ontology-tool\ontology_from_md.py'
$core = '.\ontologies\core\DDTA_CORE.md'
$crypto = '.\ontologies\cryptography\DDTA_CRYPTOGRAPHY.md'
$contracts = '.\ontologies\cryptography\DDTA_CRYPTOGRAPHY_CONTRACTS.md'
$out = Join-Path $env:TEMP 'DDTA_CRYPTO_REVIEW'
python $tool --source $core --source $crypto --source $contracts --validate-only
python $tool --source $core --source $crypto --source $contracts --generate --output-dir $out
python $tool --source $core --source $crypto --source $contracts --check --output-dir $out
```

Risultato atteso per la baseline: 15 classi, 2 datatype property, 30 object property e 29 individui nei moduli selezionati. I due TTL generati sono `core.ttl` e `cryptography.ttl`. La revisione editoriale non deve cambiarli semanticamente o byte per byte.

Esportazione degli Shape CORE e validazione della prova didattica (SHACL senza inferenza, secondo CORE):

```powershell
$project = '.\examples\cryptography\REFERENCE_CONTRACT_EXAMPLE.ttl'
$env:PYTHONPATH = (Resolve-Path .\tools\shacl-tool).Path
python -B -m ddta_shacl export --source "core=$core" --vocabulary "$out\core.ttl" --vocabulary "$out\cryptography.ttl" --output "$out\core.shacl.ttl"
python -B -m ddta_shacl validate --source "core=$core" --vocabulary "$out\core.ttl" --vocabulary "$out\cryptography.ttl" --data $project --output "$out\report.ttl"
```

Questo controllo non esegue il confronto dei contratti. Eventuali obblighi documentali CORE sono indipendenti dal riferimento specialistico. Il confronto si esegue separatamente:

```powershell
$compare = '.\tools\ontology-tool\compare_reference_contracts.py'
python $compare --project $project --knowledge "$out\core.ttl" "$out\cryptography.ttl" --function 'https://example.org/ddta/review#EncryptData' --mode explicit
python $compare --project $project --knowledge "$out\core.ttl" "$out\cryptography.ttl" --function 'https://example.org/ddta/review#EncryptWithoutKey' --mode explicit
```

Il JSON riporta riferimenti selezionati, corrispondenze e diagnostiche; nessun file del progetto viene modificato. La prova di inversione è riproducibile con la query e il comando del documento dei pattern specialistici.

Per la visualizzazione del progetto utilizzare le regole CORE effettivamente supportate, senza presupporre che la guida grafica specialistica candidata sia già implementata. Le caratterizzazioni inline richiedono la dichiarazione della classe dei tipi nel grafo di ingresso. Nel caso didattico si aggiunge al grafo di visualizzazione una piccola proiezione delle dichiarazioni di tipo del vocabolario generato (`VISUALIZATION_TYPES.ttl`); non sono nuove asserzioni di progetto. Non si introduce l'intero vocabolario nel grafo da rappresentare, che contiene anche strutture prive di regole grafiche pertinenti.

```powershell
python .\tools\visualization-tool\scripts\pipeline.py --guides-md .\ontologies\core\DDTA_CORE_VISUALIZATION.md --ttl $project .\examples\cryptography\VISUALIZATION_TYPES.ttl --out-dir "$out\viz"
```

L’output grafico descrive soltanto i fatti del grafo di ingresso. Le figure illustrative non sono proiezioni normative. Per la regressione del generatore, entrare in `tools/ontology-tool` ed eseguire `python -m unittest discover -s tests -p "test_*.py" -v`. Il controllo SHACL con dati richiede anche pySHACL; il reasoning OWL è un’operazione distinta e richiede un reasoner appropriato.

### 14. Stato e limiti

Vocabolario, riferimenti e confronto sono presenti e testati; le query SPARQL sono utilizzabili direttamente. Il motore per pattern TTL e specializzazioni additive è integrato nel framework comune. La composizione di pattern indipendenti, le associazioni grafiche specialistiche candidate, i riferimenti operativi e il collaudo grafico VS Code restano distinti e non sono dichiarati completati. Nessun risultato del caso didattico stabilisce la sicurezza di un sistema.
