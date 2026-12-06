# DDTA — CRYPTOGRAPHY

**Stato:** bozza sperimentale R2 — vocabolario minimo. Le schede normative sono abilitate nel generatore per la sperimentazione; nessuna valutazione di sicurezza è implicita.

## 1. Obiettivo

CRYPTOGRAPHY descrive la conoscenza crittografica di un sistema, indipendentemente dalla valutazione della sua sicurezza. Il prefisso RDF è `crypto:`. Il modulo deve poter essere utilizzato direttamente con CORE, senza richiedere SECURITY. Le eventuali dipendenze aggiuntive verranno valutate sperimentalmente.

## 2. Dominio della conoscenza crittografica

![CRYPTOGRAPHY — Dominio della conoscenza crittografica](figures/cryptography_knowledge_domain.svg)

*Figura 1 — Mappa introduttiva delle dieci famiglie di conoscenza candidate. Non costituisce una tassonomia OWL né una guida grafica normativa.*

Il perimetro comprende cifratura, hash crittografici, firme digitali, chiavi, accordo e instaurazione di chiavi (inclusi i meccanismi di incapsulamento KEM), MAC, casualità crittografica, certificati, derivazione delle chiavi e tecniche avanzate. Le famiglie non sono necessariamente disgiunte. La mappa non implica che tutte debbano essere formalizzate nella prima versione.

## 3. Dimensioni della documentazione

| Dimensione | Domanda |
|---|---|
| Contenuti | Che cosa rappresenta l’informazione? |
| Operazioni | Quale elaborazione viene effettuata? |
| Relazioni | Quali informazioni sono coinvolte e come sono correlate? |
| Algoritmi | Quale tecnica viene utilizzata, quando è pertinente documentarla? |
| Configurazioni | Quali parametri sono rilevanti? |

Riutilizzare i costrutti esistenti prima di introdurne di nuovi. CORE fornisce già `ddta:ContentType` e `ddta:hasContentType`; le caratterizzazioni multiple sono ammesse. La caratterizzazione delle funzioni riutilizza FunctionType e hasFunctionType del CORE. Le specializzazioni sono dichiarate nel modulo specialistico e interpretate mediante le catene OWL generali del CORE. Il nome di un individuo non costituisce evidenza semantica.

## 4. Rapporto con SECURITY

La caratterizzazione di un contenuto come cifrato, firmato o sottoposto a hashing non implica una garanzia di sicurezza. Le regole di analisi possono utilizzare fatti crittografici insieme a quelli degli altri moduli; valutazioni specialistiche e motivazioni delle Decision possono rimanere testuali. Si veda [DDTA Security Analysis Methodology](../security/DDTA_SECURITY_METHODOLOGY.md).

## 5. Sperimentazione prevista

Definire le prime schede a partire da casi concreti, in particolare la negoziazione TLS. Verificare quali concetti siano già rappresentabili con CORE e quali richiedano nuovi costrutti. Definire la guida grafica normativa soltanto dopo la discussione delle schede. La sperimentazione usa i meccanismi generali CORE, non un motore crittografico.


## 6. Vocabolario sperimentale minimo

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

## 7. Prima prova

L’estensione generica del formato `named-individuals` accetta il campo opzionale `objectAssertions` (lista di coppie `property` / `target`). Il generatore controlla l’esistenza degli IRI, la categoria Object Property, la compatibilità di dominio e range e i duplicati. Non richiede una modifica del generatore per ogni nuovo dominio.

La generalizzazione OWL può essere eseguita sul grafo congiunto del vocabolario e del progetto dopo la validazione documentale. I fatti derivati devono rimanere distinguibili da quelli dichiarati. Il renderer non esegue inferenze.

`examples/cryptography/EXPERIMENT_FUNCTION_TYPES.ttl` conserva il caso di tre funzioni e un contratto superiore con elementi riutilizzati: ora verifica che la sola caratterizzazione funzionale non attribuisca tipi ai loro output. La prova non modifica gli esempi TLS esistenti.

## 8. Seconda prova — provenienza e tipologie inverse

La conoscenza specialistica `crypto:Decryption ddta:isInverseFunctionOf crypto:Encryption` riutilizza la proprietà generale del CORE. Non viene assegnata una tipologia di output automatica a Decryption: il contenuto recuperato dipende dalla trasformazione originaria e dalle condizioni di inversione. Nessuna inferenza di tipo Plaintext o di recupero delle caratterizzazioni originarie viene effettuata automaticamente.

Il caso `examples/cryptography/EXPERIMENT_INVERSE_FUNCTION_TYPES.ttl` documenta due funzioni di cifratura e una di decifratura; gli elementi di output sono collegati alle loro sorgenti informative tramite `isDerivedFrom`. La chiave compare nei contratti ma non come sorgente del messaggio trasformato. L'identità RDF dell'elemento cifrato intermedio è riutilizzata tra output e input. La query illustrativa nella sezione 18 della guida CORE, eseguita sul modello e sul vocabolario generato, identifica la coppia candidata EncryptA–DecryptA; EncryptB non è selezionata nello specifico caso. Questo non prova la correttezza della decifratura o l'effettivo recupero del dato; non è un'analisi di sicurezza. La continuità attraverso letture e scritture e il reasoning sul recupero dei tipi rimangono da sviluppare.
