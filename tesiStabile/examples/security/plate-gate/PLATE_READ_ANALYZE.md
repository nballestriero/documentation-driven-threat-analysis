# Percorso della targa

Diagramma del percorso ricavato da `verification/RESULTS.json`. Schema generato da ChatGPT; non è il rendering normativo del Visualization Tool. Si rappresentano le occorrenze contrattuali documentate, non una traccia di esecuzione.

```mermaid
flowchart TD
    N0["CameraImageStore — stored<br/>StoredPlateImage"]
    N1["ReadPlateImageStep — output<br/>PlateImage"]
    N0 --> N1
    N2["ReadPlateImage — output<br/>PlateImage"]
    N1 --> N2
    N3["SendPlateImage — input<br/>PlateImage"]
    N2 --> N3
    N4["SendPlateImage — output<br/>PlateImage"]
    N3 --> N4
    N5["CameraToProcessingChannel — transit<br/>PlateImage"]
    N4 --> N5
    N6["ReceivePlateImage — input<br/>PlateImage"]
    N5 --> N6
    N7["ReceivePlateImage — output<br/>PlateImage"]
    N6 --> N7
    N8["RecognizePlateNumber — input<br/>PlateImage"]
    N7 --> N8
    N9["RecognizePlateNumber — output<br/>PlateNumber"]
    N8 --> N9
```

| Punto | Direzione | Dato |
|---|---|---|
| CameraImageStore | stored | StoredPlateImage |
| ReadPlateImageStep | output | PlateImage |
| ReadPlateImage | output | PlateImage |
| SendPlateImage | input | PlateImage |
| SendPlateImage | output | PlateImage |
| CameraToProcessingChannel | transit | PlateImage |
| ReceivePlateImage | input | PlateImage |
| ReceivePlateImage | output | PlateImage |
| RecognizePlateNumber | input | PlateImage |
| RecognizePlateNumber | output | PlateNumber |

Scenario ridotto da PASSO16_DATA.ttl: la lettura locale dell’immagine della camera, gli endpoint e il legame di derivazione del numero sono aggiunte illustrative; non si afferma che esistessero già. Il riconoscimento è trattato come funzione astratta; non si riproduce il processo OCR parallelo completo.
