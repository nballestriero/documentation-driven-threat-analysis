# Percorso della configurazione OCR

Diagramma del percorso ricavato da `verification/RESULTS.json`. Schema generato da ChatGPT; non è il rendering normativo del Visualization Tool. Si rappresentano le occorrenze contrattuali documentate, non una traccia di esecuzione.

```mermaid
flowchart TD
    N0["OCRConfigurationStableStore — stored<br/>OCRRetrainingConfigurationFile"]
    N1["ReadOCRConfigurationStep — output<br/>OCRConfigurationTransferData"]
    N0 --> N1
    N2["WriteOCRConfigurationStep — input<br/>OCRConfigurationTransferData"]
    N1 --> N2
    N3["OCRRunningStore — stored<br/>OCRRetrainingConfigurationRuntime"]
    N2 --> N3
```

| Punto | Direzione | Dato |
|---|---|---|
| OCRConfigurationStableStore | stored | OCRRetrainingConfigurationFile |
| ReadOCRConfigurationStep | output | OCRConfigurationTransferData |
| WriteOCRConfigurationStep | input | OCRConfigurationTransferData |
| OCRRunningStore | stored | OCRRetrainingConfigurationRuntime |

L’overlay `CONFIGURATION_CONTRACTS.ttl` aggiunge il contratto condiviso alla lettura/scrittura già presenti nella baseline. `PASSO16_DATA_REVIEW.ttl` contiene il modello originale seguito dall’overlay, pronto per la lettura.
