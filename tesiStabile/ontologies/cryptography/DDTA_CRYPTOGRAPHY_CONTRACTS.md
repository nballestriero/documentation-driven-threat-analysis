# DDTA — CRYPTOGRAPHY: contratti di riferimento

**Stato:** riferimenti iniziali in YAML normativo, da revisionare. Non è una specifica di sicurezza né un catalogo di algoritmi.

## 1. Perimetro

Tre riferimenti per la responsabilità funzionale di cifratura, al livello astratto della trasformazione di un contenuto con una chiave. Il contratto generico include la chiave; quello specialistico ne precisa il tipo. I contratti e gli elementi hanno identità RDF proprie. Non sono contratti concreti del progetto. Ogni direzione ha un solo contratto. Le cardinalità 1..1 si riferiscono agli elementi logici, non alla lunghezza in byte o al numero di blocchi crittografici.

| FunctionType | Input | Output |
|---|---|---|
| Encryption | Plaintext, CryptographicKey | Ciphertext |
| SymmetricEncryption | Plaintext, SymmetricKey | Ciphertext |
| AsymmetricEncryption | Plaintext, PublicKey | Ciphertext |

Parametri di modalità (nonce, IV, dati associati, tag, padding), configurazione e rappresentazione del ciphertext non sono ancora specificati: questa è una proposta di riferimento a livello astratto, non una specifica completa di AES, RSA o AEAD. I futuri riferimenti più specifici dovranno dichiarare gli elementi pertinenti. Una chiave pubblica non implica autenticità; nessun riferimento implica riservatezza o corretta implementazione.

### 1.1 Perché un contratto di riferimento

Il riferimento appartiene alla conoscenza specialistica, non al progetto. Il CORE prevede `hasReferenceInputContract` e `hasReferenceOutputContract` da FunctionType, facoltative e al più una per direzione. La funzione concreta utilizza invece `hasInputContract` e `hasOutputContract`. Non si usa il medesimo IRI per identificare un contratto di riferimento e il contratto concreto. La presenza del riferimento non costituisce adozione implicita né obbligo SHACL. Si confrontano le specifiche logiche, non i byte del messaggio o le esecuzioni.

### 1.2 Procedimento per definire altri riferimenti

Individuare la responsabilità funzionale; distinguere ciò che è comune e ciò che è specifico; individuare i contenuti necessari e i loro tipi; definire gli elementi con identità proprie, struttura diretta e cardinalità motivate; dichiarare eventuali identità condivise riutilizzando lo stesso IRI dove è effettivamente la medesima entità logica; associare il contratto al tipo e alla direzione appropriati. Un minimo zero indica facoltatività; un valore assente è sconosciuto, non infinito. Una specializzazione può precisare o aggiungere informazioni: non si eredita automaticamente il contratto di un genitore. Non introdurre valori di cardinalità o tipi per colmare informazioni non conosciute.

### 1.3 Come interpretare il confronto

| Situazione | Comportamento R3 / limite |
|---|---|
| Contratto concreto assente | Suggerisce disponibilità del riferimento |
| Contratto senza caratterizzazioni | Suggerimento dei tipi di riferimento, senza attribuzione automatica |
| Nessuna sovrapposizione semantica | Warning predefinito `NO-SEMANTIC-OVERLAP`, non incompatibilità dimostrata |
| Tipo concreto più specifico | Compatibile quando copre le caratterizzazioni richieste |
| Obbligatorio mancante | `MISSING`, quando il confronto è pertinente e la struttura consente di identificarlo |
| Elemento facoltativo assente | Ammesso |
| Elemento aggiuntivo | Differenza riferita alla direzione; copertura rispetto ad altri riferimenti riportata separatamente |
| Cardinalità conosciuta diversa | Verifica dell’inclusione nell’intervallo del riferimento |
| Cardinalità assente | Sconosciuta, non illimitata |
| Corrispondenze concorrenti | Ambiguità conservata; niente scelta basata sui nomi |
| Struttura o identità condivisa diversa | Diagnostica specifica quando sostenuta dalle evidenze |

Le regole di confronto non sono assiomi OWL; non asseriscono `owl:sameAs`, adozione, nuove tipologie o correzioni automatiche. Il comparatore usa una ricerca limitata delle corrispondenze e può restituire risultati non risolti. La [specifica tecnica](../../tools/ontology-tool/docs/REFERENCE_CONTRACT_COMPARISON.md) espone la politica effettiva e i limiti, inclusa la gestione dei riferimenti incomparabili e delle identità attraverso proprietari differenti. Gli esempi e i comandi sono nel [documento principale](DDTA_CRYPTOGRAPHY.md), Parte V.

## 2. Dichiarazioni normative YAML

Selezionare questo documento insieme a CORE e DDTA_CRYPTOGRAPHY.md nella generazione. I collegamenti dei FunctionType sono dichiarati nella guida CRYPTOGRAPHY, evitando duplicati di IRI. Gli elementi e i contratti sono dichiarati qui. I datatype delle cardinalità provengono dal range delle proprietà CORE. Il generatore unico esporta RDF/OWL; nessun estrattore separato.

### Contract

```yaml ddta-ontology
record: named-individuals
module: cryptography
status: approved
class: ddta:Contract
individuals:
  - iri: crypto:AsymmetricEncryptionReferenceInput
    label:
      en: AsymmetricEncryptionReferenceInput
      it: AsymmetricEncryptionReferenceInput
    objectAssertions:
      - property: ddta:hasContractElement
        target: crypto:AsymmetricEncryptionReferenceKey
      - property: ddta:hasContractElement
        target: crypto:AsymmetricEncryptionReferenceSource
  - iri: crypto:AsymmetricEncryptionReferenceOutput
    label:
      en: AsymmetricEncryptionReferenceOutput
      it: AsymmetricEncryptionReferenceOutput
    objectAssertions:
      - property: ddta:hasContractElement
        target: crypto:AsymmetricEncryptionReferenceResult
  - iri: crypto:EncryptionReferenceInput
    label:
      en: EncryptionReferenceInput
      it: EncryptionReferenceInput
    objectAssertions:
      - property: ddta:hasContractElement
        target: crypto:EncryptionReferenceKey
      - property: ddta:hasContractElement
        target: crypto:EncryptionReferenceSource
  - iri: crypto:EncryptionReferenceOutput
    label:
      en: EncryptionReferenceOutput
      it: EncryptionReferenceOutput
    objectAssertions:
      - property: ddta:hasContractElement
        target: crypto:EncryptionReferenceResult
  - iri: crypto:SymmetricEncryptionReferenceInput
    label:
      en: SymmetricEncryptionReferenceInput
      it: SymmetricEncryptionReferenceInput
    objectAssertions:
      - property: ddta:hasContractElement
        target: crypto:SymmetricEncryptionReferenceKey
      - property: ddta:hasContractElement
        target: crypto:SymmetricEncryptionReferenceSource
  - iri: crypto:SymmetricEncryptionReferenceOutput
    label:
      en: SymmetricEncryptionReferenceOutput
      it: SymmetricEncryptionReferenceOutput
    objectAssertions:
      - property: ddta:hasContractElement
        target: crypto:SymmetricEncryptionReferenceResult
```

### ContractElement

```yaml ddta-ontology
record: named-individuals
module: cryptography
status: approved
class: ddta:ContractElement
individuals:
  - iri: crypto:AsymmetricEncryptionReferenceKey
    label:
      en: AsymmetricEncryptionReferenceKey
      it: AsymmetricEncryptionReferenceKey
    objectAssertions:
      - property: ddta:hasContentType
        target: crypto:PublicKey
    datatypeAssertions:
      - property: ddta:minOccurs
        value: 1
      - property: ddta:maxOccurs
        value: 1
  - iri: crypto:AsymmetricEncryptionReferenceResult
    label:
      en: AsymmetricEncryptionReferenceResult
      it: AsymmetricEncryptionReferenceResult
    objectAssertions:
      - property: ddta:hasContentType
        target: crypto:Ciphertext
    datatypeAssertions:
      - property: ddta:minOccurs
        value: 1
      - property: ddta:maxOccurs
        value: 1
  - iri: crypto:AsymmetricEncryptionReferenceSource
    label:
      en: AsymmetricEncryptionReferenceSource
      it: AsymmetricEncryptionReferenceSource
    objectAssertions:
      - property: ddta:hasContentType
        target: crypto:Plaintext
    datatypeAssertions:
      - property: ddta:minOccurs
        value: 1
      - property: ddta:maxOccurs
        value: 1
  - iri: crypto:EncryptionReferenceKey
    label:
      en: EncryptionReferenceKey
      it: EncryptionReferenceKey
    objectAssertions:
      - property: ddta:hasContentType
        target: crypto:CryptographicKey
    datatypeAssertions:
      - property: ddta:minOccurs
        value: 1
      - property: ddta:maxOccurs
        value: 1
  - iri: crypto:EncryptionReferenceResult
    label:
      en: EncryptionReferenceResult
      it: EncryptionReferenceResult
    objectAssertions:
      - property: ddta:hasContentType
        target: crypto:Ciphertext
    datatypeAssertions:
      - property: ddta:minOccurs
        value: 1
      - property: ddta:maxOccurs
        value: 1
  - iri: crypto:EncryptionReferenceSource
    label:
      en: EncryptionReferenceSource
      it: EncryptionReferenceSource
    objectAssertions:
      - property: ddta:hasContentType
        target: crypto:Plaintext
    datatypeAssertions:
      - property: ddta:minOccurs
        value: 1
      - property: ddta:maxOccurs
        value: 1
  - iri: crypto:SymmetricEncryptionReferenceKey
    label:
      en: SymmetricEncryptionReferenceKey
      it: SymmetricEncryptionReferenceKey
    objectAssertions:
      - property: ddta:hasContentType
        target: crypto:SymmetricKey
    datatypeAssertions:
      - property: ddta:minOccurs
        value: 1
      - property: ddta:maxOccurs
        value: 1
  - iri: crypto:SymmetricEncryptionReferenceResult
    label:
      en: SymmetricEncryptionReferenceResult
      it: SymmetricEncryptionReferenceResult
    objectAssertions:
      - property: ddta:hasContentType
        target: crypto:Ciphertext
    datatypeAssertions:
      - property: ddta:minOccurs
        value: 1
      - property: ddta:maxOccurs
        value: 1
  - iri: crypto:SymmetricEncryptionReferenceSource
    label:
      en: SymmetricEncryptionReferenceSource
      it: SymmetricEncryptionReferenceSource
    objectAssertions:
      - property: ddta:hasContentType
        target: crypto:Plaintext
    datatypeAssertions:
      - property: ddta:minOccurs
        value: 1
      - property: ddta:maxOccurs
        value: 1
```

## 3. Utilizzo e limiti

Il riferimento più specifico disponibile è preferito per direzione; nessuna fusione automatica. Il progettista può usare contratti personalizzati. Nessun tipo viene attribuito automaticamente agli elementi concreti non caratterizzati. La generalizzazione riguarda soltanto le caratterizzazioni già dichiarate. Il confronto non costituisce una prova di sicurezza.

Esempio di generazione: selezionare esplicitamente DDTA_CORE.md, DDTA_CRYPTOGRAPHY.md e questo documento nell’Ontology Tool.
