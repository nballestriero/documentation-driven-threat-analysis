# FUNCTIONAL_PATHS_R1 — verifica Windows del 13 dicembre 2026

Fonte: output PowerShell fornito dall'autore del progetto. SHA-256 del
pacchetto: `D397109DEC7B860C4E3C70DD31A3A29CD17A71925267B3203509C187BBB0C613`.

| Suite | Test superati |
|---|---:|
| coverage_authoring | 8 |
| coverage_execution | 10 |
| functional_paths | 19 |
| process_consolidation | 8 |
| se02 | 35 |
| se03 | 11 |
| se032 | 8 |
| se032b | 8 |
| se033 | 16 |
| se034 | 9 |
| se035a | 12 |
| se035b | 10 |
| se035c | 13 |
| se035d | 6 |
| stage041 | 18 |
| **Totale** | **191** |

Le 15 suite sono concluse con OK. La composizione dell'esempio riconosce le
invocazioni dei due rami; i processi richiamati sono volutamente non
elaborati internamente (missing-initial-step). Non è una dimostrazione del
completamento di una funzione o della disponibilità runtime della proprietà.
La prova live VS Code resta aperta. Questo resoconto non contiene l'intero
log locale né dichiara una verifica del repository dopo la promozione.
