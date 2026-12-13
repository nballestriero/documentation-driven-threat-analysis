# Targa — revisione della sicurezza (R3)

Quattro versioni alternative della stessa specifica funzionale, da caricare separatamente. La sorgente del caso resta il RunningStore della camera, aggiunta illustrativa R2. Non è una traccia runtime. `PlateTransitPayload` è il ruolo informativo stabile della trasmissione nelle quattro versioni. Il goal Confidentiality è dichiarato sul payload, non sul canale. L’analisi mostra tutte le occorrenze pertinenti; il tunnel protegge solo il transito. Le versioni cifrate aggiungono funzioni ideali e un input chiave astratto; la distribuzione della chiave non è modellata.

Schemi generati da ChatGPT a partire dai risultati effettivi R3; non sono il rendering normativo del Visualization Tool.

| Variante | Protezioni della rappresentazione al transito | Protezioni contestuali | Goal al transito |
|---|---:|---:|---|
| `01_PLAIN.ttl` | 0 | 0 | Nessuna copertura riconosciuta |
| `02_ENCRYPTED.ttl` | 1 | 0 | Contributo riconosciuto |
| `03_TUNNEL.ttl` | 0 | 1 | Contributo riconosciuto |
| `04_BOTH.ttl` | 1 | 1 | Contributo riconosciuto |

## 01_PLAIN

```mermaid
flowchart TD
    N0["CameraImageStore — stored<br/>StoredPlateImage<br/>R=0, C=0"]
    N1["ReadPlateImageStep — output<br/>PlateTransitPayload<br/>R=0, C=0"]
    N0 --> N1
    N2["ReadPlateImage — output<br/>PlateTransitPayload<br/>R=0, C=0"]
    N1 --> N2
    N3["SendPlateImage — input<br/>PlateTransitPayload<br/>R=0, C=0"]
    N2 --> N3
    N4["SendPlateImage — output<br/>PlateTransitPayload<br/>R=0, C=0"]
    N3 --> N4
    N5["CameraToProcessingChannel — transit<br/>PlateTransitPayload<br/>R=0, C=0"]
    N4 --> N5
    N6["ReceivePlateImage — input<br/>PlateTransitPayload<br/>R=0, C=0"]
    N5 --> N6
    N7["ReceivePlateImage — output<br/>PlateTransitPayload<br/>R=0, C=0"]
    N6 --> N7
    N8["RecognizePlateNumber — input<br/>PlateTransitPayload<br/>R=0, C=0"]
    N7 --> N8
    N9["RecognizePlateNumber — output<br/>PlateNumber<br/>R=0, C=0"]
    N8 --> N9
```

R = numero di effetti della rappresentazione riconosciuti; C = numero di goal protetti dal contesto. Non sono misure di sicurezza.

| Punto | Elemento | R | C | Goal richiesto sul payload |
|---|---|---:|---:|---|
| CameraImageStore — stored | StoredPlateImage | 0 | 0 | — |
| ReadPlateImageStep — output | PlateTransitPayload | 0 | 0 | Nessuna copertura riconosciuta |
| ReadPlateImage — output | PlateTransitPayload | 0 | 0 | Nessuna copertura riconosciuta |
| SendPlateImage — input | PlateTransitPayload | 0 | 0 | Nessuna copertura riconosciuta |
| SendPlateImage — output | PlateTransitPayload | 0 | 0 | Nessuna copertura riconosciuta |
| CameraToProcessingChannel — transit | PlateTransitPayload | 0 | 0 | Nessuna copertura riconosciuta |
| ReceivePlateImage — input | PlateTransitPayload | 0 | 0 | Nessuna copertura riconosciuta |
| ReceivePlateImage — output | PlateTransitPayload | 0 | 0 | Nessuna copertura riconosciuta |
| RecognizePlateNumber — input | PlateTransitPayload | 0 | 0 | Nessuna copertura riconosciuta |
| RecognizePlateNumber — output | PlateNumber | 0 | 0 | — |

## 02_ENCRYPTED

```mermaid
flowchart TD
    N0["CameraImageStore — stored<br/>StoredPlateImage<br/>R=0, C=0"]
    N1["ReadPlateImageStep — output<br/>SourcePlateImage<br/>R=0, C=0"]
    N0 --> N1
    N2["ReadPlateImage — output<br/>SourcePlateImage<br/>R=0, C=0"]
    N1 --> N2
    N3["EncryptPlateImage — input<br/>SourcePlateImage<br/>R=0, C=0"]
    N2 --> N3
    N4["EncryptPlateImage — output<br/>PlateTransitPayload<br/>R=1, C=0"]
    N3 --> N4
    style N4 fill:#DCFCE7,stroke:#15803D,color:#111827
    N5["SendPlateImage — input<br/>PlateTransitPayload<br/>R=1, C=0"]
    N4 --> N5
    style N5 fill:#DCFCE7,stroke:#15803D,color:#111827
    N6["SendPlateImage — output<br/>PlateTransitPayload<br/>R=1, C=0"]
    N5 --> N6
    style N6 fill:#DCFCE7,stroke:#15803D,color:#111827
    N7["CameraToProcessingChannel — transit<br/>PlateTransitPayload<br/>R=1, C=0"]
    N6 --> N7
    style N7 fill:#DCFCE7,stroke:#15803D,color:#111827
    N8["ReceivePlateImage — input<br/>PlateTransitPayload<br/>R=1, C=0"]
    N7 --> N8
    style N8 fill:#DCFCE7,stroke:#15803D,color:#111827
    N9["ReceivePlateImage — output<br/>PlateTransitPayload<br/>R=1, C=0"]
    N8 --> N9
    style N9 fill:#DCFCE7,stroke:#15803D,color:#111827
    N10["DecryptPlateImage — input<br/>PlateTransitPayload<br/>R=1, C=0"]
    N9 --> N10
    style N10 fill:#DCFCE7,stroke:#15803D,color:#111827
    N11["DecryptPlateImage — output<br/>RecoveredPlateImage<br/>R=0, C=0"]
    N10 --> N11
    N12["RecognizePlateNumber — input<br/>RecoveredPlateImage<br/>R=0, C=0"]
    N11 --> N12
    N13["RecognizePlateNumber — output<br/>PlateNumber<br/>R=0, C=0"]
    N12 --> N13
```

R = numero di effetti della rappresentazione riconosciuti; C = numero di goal protetti dal contesto. Non sono misure di sicurezza.

| Punto | Elemento | R | C | Goal richiesto sul payload |
|---|---|---:|---:|---|
| CameraImageStore — stored | StoredPlateImage | 0 | 0 | — |
| ReadPlateImageStep — output | SourcePlateImage | 0 | 0 | — |
| ReadPlateImage — output | SourcePlateImage | 0 | 0 | — |
| EncryptPlateImage — input | SourcePlateImage | 0 | 0 | — |
| EncryptPlateImage — output | PlateTransitPayload | 1 | 0 | Contributo riconosciuto |
| SendPlateImage — input | PlateTransitPayload | 1 | 0 | Contributo riconosciuto |
| SendPlateImage — output | PlateTransitPayload | 1 | 0 | Contributo riconosciuto |
| CameraToProcessingChannel — transit | PlateTransitPayload | 1 | 0 | Contributo riconosciuto |
| ReceivePlateImage — input | PlateTransitPayload | 1 | 0 | Contributo riconosciuto |
| ReceivePlateImage — output | PlateTransitPayload | 1 | 0 | Contributo riconosciuto |
| DecryptPlateImage — input | PlateTransitPayload | 1 | 0 | Contributo riconosciuto |
| DecryptPlateImage — output | RecoveredPlateImage | 0 | 0 | — |
| RecognizePlateNumber — input | RecoveredPlateImage | 0 | 0 | — |
| RecognizePlateNumber — output | PlateNumber | 0 | 0 | — |

## 03_TUNNEL

```mermaid
flowchart TD
    N0["CameraImageStore — stored<br/>StoredPlateImage<br/>R=0, C=0"]
    N1["ReadPlateImageStep — output<br/>PlateTransitPayload<br/>R=0, C=0"]
    N0 --> N1
    N2["ReadPlateImage — output<br/>PlateTransitPayload<br/>R=0, C=0"]
    N1 --> N2
    N3["SendPlateImage — input<br/>PlateTransitPayload<br/>R=0, C=0"]
    N2 --> N3
    N4["SendPlateImage — output<br/>PlateTransitPayload<br/>R=0, C=0"]
    N3 --> N4
    N5["CameraToProcessingChannel — transit<br/>PlateTransitPayload<br/>R=0, C=1"]
    N4 --> N5
    style N5 fill:#DBEAFE,stroke:#2563EB,color:#111827
    N6["ReceivePlateImage — input<br/>PlateTransitPayload<br/>R=0, C=0"]
    N5 --> N6
    N7["ReceivePlateImage — output<br/>PlateTransitPayload<br/>R=0, C=0"]
    N6 --> N7
    N8["RecognizePlateNumber — input<br/>PlateTransitPayload<br/>R=0, C=0"]
    N7 --> N8
    N9["RecognizePlateNumber — output<br/>PlateNumber<br/>R=0, C=0"]
    N8 --> N9
```

R = numero di effetti della rappresentazione riconosciuti; C = numero di goal protetti dal contesto. Non sono misure di sicurezza.

| Punto | Elemento | R | C | Goal richiesto sul payload |
|---|---|---:|---:|---|
| CameraImageStore — stored | StoredPlateImage | 0 | 0 | — |
| ReadPlateImageStep — output | PlateTransitPayload | 0 | 0 | Nessuna copertura riconosciuta |
| ReadPlateImage — output | PlateTransitPayload | 0 | 0 | Nessuna copertura riconosciuta |
| SendPlateImage — input | PlateTransitPayload | 0 | 0 | Nessuna copertura riconosciuta |
| SendPlateImage — output | PlateTransitPayload | 0 | 0 | Nessuna copertura riconosciuta |
| CameraToProcessingChannel — transit | PlateTransitPayload | 0 | 1 | Contributo riconosciuto |
| ReceivePlateImage — input | PlateTransitPayload | 0 | 0 | Nessuna copertura riconosciuta |
| ReceivePlateImage — output | PlateTransitPayload | 0 | 0 | Nessuna copertura riconosciuta |
| RecognizePlateNumber — input | PlateTransitPayload | 0 | 0 | Nessuna copertura riconosciuta |
| RecognizePlateNumber — output | PlateNumber | 0 | 0 | — |

## 04_BOTH

```mermaid
flowchart TD
    N0["CameraImageStore — stored<br/>StoredPlateImage<br/>R=0, C=0"]
    N1["ReadPlateImageStep — output<br/>SourcePlateImage<br/>R=0, C=0"]
    N0 --> N1
    N2["ReadPlateImage — output<br/>SourcePlateImage<br/>R=0, C=0"]
    N1 --> N2
    N3["EncryptPlateImage — input<br/>SourcePlateImage<br/>R=0, C=0"]
    N2 --> N3
    N4["EncryptPlateImage — output<br/>PlateTransitPayload<br/>R=1, C=0"]
    N3 --> N4
    style N4 fill:#DCFCE7,stroke:#15803D,color:#111827
    N5["SendPlateImage — input<br/>PlateTransitPayload<br/>R=1, C=0"]
    N4 --> N5
    style N5 fill:#DCFCE7,stroke:#15803D,color:#111827
    N6["SendPlateImage — output<br/>PlateTransitPayload<br/>R=1, C=0"]
    N5 --> N6
    style N6 fill:#DCFCE7,stroke:#15803D,color:#111827
    N7["CameraToProcessingChannel — transit<br/>PlateTransitPayload<br/>R=1, C=1"]
    N6 --> N7
    style N7 fill:#DCFCE7,stroke:#2563EB,stroke-width:3px,color:#111827
    N8["ReceivePlateImage — input<br/>PlateTransitPayload<br/>R=1, C=0"]
    N7 --> N8
    style N8 fill:#DCFCE7,stroke:#15803D,color:#111827
    N9["ReceivePlateImage — output<br/>PlateTransitPayload<br/>R=1, C=0"]
    N8 --> N9
    style N9 fill:#DCFCE7,stroke:#15803D,color:#111827
    N10["DecryptPlateImage — input<br/>PlateTransitPayload<br/>R=1, C=0"]
    N9 --> N10
    style N10 fill:#DCFCE7,stroke:#15803D,color:#111827
    N11["DecryptPlateImage — output<br/>RecoveredPlateImage<br/>R=0, C=0"]
    N10 --> N11
    N12["RecognizePlateNumber — input<br/>RecoveredPlateImage<br/>R=0, C=0"]
    N11 --> N12
    N13["RecognizePlateNumber — output<br/>PlateNumber<br/>R=0, C=0"]
    N12 --> N13
```

R = numero di effetti della rappresentazione riconosciuti; C = numero di goal protetti dal contesto. Non sono misure di sicurezza.

| Punto | Elemento | R | C | Goal richiesto sul payload |
|---|---|---:|---:|---|
| CameraImageStore — stored | StoredPlateImage | 0 | 0 | — |
| ReadPlateImageStep — output | SourcePlateImage | 0 | 0 | — |
| ReadPlateImage — output | SourcePlateImage | 0 | 0 | — |
| EncryptPlateImage — input | SourcePlateImage | 0 | 0 | — |
| EncryptPlateImage — output | PlateTransitPayload | 1 | 0 | Contributo riconosciuto |
| SendPlateImage — input | PlateTransitPayload | 1 | 0 | Contributo riconosciuto |
| SendPlateImage — output | PlateTransitPayload | 1 | 0 | Contributo riconosciuto |
| CameraToProcessingChannel — transit | PlateTransitPayload | 1 | 1 | Contributo riconosciuto |
| ReceivePlateImage — input | PlateTransitPayload | 1 | 0 | Contributo riconosciuto |
| ReceivePlateImage — output | PlateTransitPayload | 1 | 0 | Contributo riconosciuto |
| DecryptPlateImage — input | PlateTransitPayload | 1 | 0 | Contributo riconosciuto |
| DecryptPlateImage — output | RecoveredPlateImage | 0 | 0 | — |
| RecognizePlateNumber — input | RecoveredPlateImage | 0 | 0 | — |
| RecognizePlateNumber — output | PlateNumber | 0 | 0 | — |

## Regressione e consultazione esterna

La sostituzione del tipo EncryptedChannel con PlainChannel mantiene il goal richiesto. Nella variante 03_TUNNEL scompare il contributo al transito; nella variante 04_BOTH rimane quello della rappresentazione. La query esterna per la lacuna di 01_PLAIN restituisce MessageEncryption ed EncryptedTunnels come candidati; non implica applicabilità. Vedere `verification/R3_RESULTS.json`.
