# DDTA CRYPTOGRAPHY — Guida grafica (proposta)

## 1. Icone specialistiche

Le icone sono estratte dalla [figura del dominio](figures/cryptography_knowledge_domain.svg), conservando geometria, tratto e colore. Sono risorse grafiche, non individui RDF né garanzie di sicurezza.

| Famiglia | Icona | File | Tipi associati |
|---|---|---|---|
| Cifratura | ![Cifratura](icons/lock.svg) | `icons/lock.svg` | `crypto:Encryption`, `crypto:Ciphertext` |
| Hash crittografici | ![Hash crittografici](icons/hash.svg) | `icons/hash.svg` | `crypto:Hashing`, `crypto:HashDigest` |
| Firme digitali | ![Firme digitali](icons/file-check.svg) | `icons/file-check.svg` | `crypto:Signing`, `crypto:DigitalSignature` |
| Chiavi crittografiche | ![Chiavi crittografiche](icons/key.svg) | `icons/key.svg` | `crypto:PrivateKey`, `crypto:PublicKey`, `crypto:SymmetricKey`, `crypto:EphemeralKey` (tipi candidati, non ancora nel vocabolario) |
| Accordo sulle chiavi | ![Accordo sulle chiavi](icons/arrow-left-right.svg) | `icons/arrow-left-right.svg` | Non ancora definito |
| MAC | ![MAC](icons/fingerprint.svg) | `icons/fingerprint.svg` | Non ancora definito |
| Casualità crittografica | ![Casualità crittografica](icons/shuffle.svg) | `icons/shuffle.svg` | Non ancora definito |
| Certificati | ![Certificati](icons/file-badge.svg) | `icons/file-badge.svg` | Non ancora definito |
| Derivazione delle chiavi | ![Derivazione delle chiavi](icons/workflow.svg) | `icons/workflow.svg` | Non ancora definito |
| Tecniche avanzate | ![Tecniche avanzate](icons/shield.svg) | `icons/shield.svg` | Non ancora definito |

## 2. Proiezione candidata

Mantenere l'icona della classe CORE e aggiungere l'icona specialistica accanto al QName della caratterizzazione inline-reference (hasFunctionType o hasContentType). Applicare la stessa associazione ai tipi dichiarati e derivati presenti nel grafo di ingresso. Non dedurre tipi dai nomi, non inferire garanzie, non propagare icone ai discendenti. Caratterizzazioni multiple conservano tutte le etichette; ciascuna usa la propria icona quando disponibile. In assenza di associazione mantenere la rappresentazione CORE.

## 3. Associazioni dichiarative candidate

La tabella sopra definisce le sei associazioni iniziali per i tipi esistenti. La famiglia delle chiavi ha quattro associazioni grafiche approvate per tipi candidati; le altre sei famiglie hanno asset disponibili, ma nessun tipo assegnato. La futura sintassi YAML e il supporto generico del renderer devono essere verificati prima di promuovere questa bozza a guida normativa. Non sono presenti blocchi YAML eseguibili né modifiche al toolkit.

Il renderer dovrà risolvere l'IRI del tipo e il percorso relativo dell'asset nella guida specialistica, senza condizioni hardcoded sul namespace crypto. La figura introduttiva resta invariata.


## 4. Convenzione grafica approvata — chiavi crittografiche

Utilizzare una sola icona base (`icons/key.svg`), conservandone geometria e colore. I pedici in basso a destra sono caratterizzazioni componibili, non nuove icone normative né garanzie di sicurezza. La convenzione grafica è approvata; i quattro individui di vocabolario sotto riportati sono ancora candidati.

| ContentType candidato | Pedice | Dimensione |
|---|---|---|
| `crypto:PrivateKey` | Pr | Tipologia |
| `crypto:PublicKey` | Pu | Tipologia |
| `crypto:SymmetricKey` | S | Tipologia |
| `crypto:EphemeralKey` | E | Ciclo di vita |

Ordine: tipologia prima, ciclo di vita dopo, separatore virgola senza spazi. Non introdurre `LongTermKey` o `LT`. L'assenza di `E` non implica una chiave permanente, persistente o non effimera. Non dedurre caratterizzazioni dal nome dell'individuo. Il colore non distingue le tipologie. Conservare tutte le etichette RDF delle caratterizzazioni; per uno stesso elemento raggruppare graficamente i pedici della chiave in un'unica icona. Non propagare la caratterizzazione ad altri elementi. L'icona della classe CORE rimane invariata.

### 4.1 Esempi grafici non normativi

Gli SVG in `figures/key-notation/` sono anteprime statiche della convenzione, non asset aggiuntivi richiesti dal renderer. La composizione futura deve utilizzare l'unico SVG base e i pedici dichiarati.

| Esempio | Anteprima | Pedice |
|---|---|---|
| Chiave generica | ![Chiave generica](figures/key-notation/key-generic.svg) | — |
| Chiave privata | ![Chiave privata](figures/key-notation/key-private.svg) | Pr |
| Chiave pubblica | ![Chiave pubblica](figures/key-notation/key-public.svg) | Pu |
| Chiave simmetrica | ![Chiave simmetrica](figures/key-notation/key-symmetric.svg) | S |
| Chiave effimera | ![Chiave effimera](figures/key-notation/key-ephemeral.svg) | E |
| Chiave privata effimera | ![Chiave privata effimera](figures/key-notation/key-private-ephemeral.svg) | Pr,E |
| Chiave pubblica effimera | ![Chiave pubblica effimera](figures/key-notation/key-public-ephemeral.svg) | Pu,E |
| Chiave simmetrica effimera | ![Chiave simmetrica effimera](figures/key-notation/key-symmetric-ephemeral.svg) | S,E |

### 4.2 Requisiti per il futuro renderer

La guida specialistica dovrà dichiarare l'associazione IRI → icona base, gruppo di composizione, pedice e ordinamento. Il renderer dovrà risolvere tali dichiarazioni genericamente, senza conoscere i significati crittografici dei pedici né contenere condizioni sul namespace. Le caratterizzazioni esplicite e derivate presenti nel grafo sono trattate allo stesso modo. La composizione non sostituisce i riferimenti inline né la loro identità RDF. Eventuali tipologie multiple incompatibili richiederanno una verifica semantica separata; il renderer non dovrà sopprimere arbitrariamente alcun tipo.

La sintassi YAML eseguibile, il supporto nel renderer, gli individui ontologici delle chiavi e i test di regressione sono rinviati a un incremento successivo. Questa revisione non modifica CORE, CRYPTOGRAPHY ontologico o il toolkit.
