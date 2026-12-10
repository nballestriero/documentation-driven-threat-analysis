# DDTA — VS Code Tool

Infrastruttura comune di authoring e analisi. Documenti:
[Specifica](docs/DDTA_VSCODE.md), [Utilizzo del nucleo](docs/DDTA_VSCODE_USAGE.md),
[Architettura interna](docs/DDTA_VSCODE_INTERNALS.md).

`server/ddta_workspace` contiene il nucleo indipendente di gestione del progetto.
`tests/` contiene i test; `examples/` gli esempi permanenti. Il client VS Code e
il server LSP integrano i servizi di authoring e analisi.
L’analisi esplicita usa gli adattatori dei motori abilitati (Contracts, Vocabulary, SHACL, Patterns) in processi separati e produce report JSON e Markdown. Le prove modificabili e gli output temporanei restano fuori
dal framework.

Il servizio `editing.py` offre completamento e hover su un vocabolario OWL
selezionato, senza avviare motori o modificare i documenti.

Il servizio Turtle esterno è un processo subordinato: non è un provider VS Code
concorrente. Le fonti selezionate possono essere file `.ttl` o documenti `.md`
con blocchi Turtle. Il filtro dei candidati RDF usa gli IRI, non le etichette.
L’esempio `examples/authoring-smoke/authoring.md` illustra le prove incrociate.

Il [progetto integrato di authoring](examples/authoring-project/README.md) riusa CORE e CRYPTOGRAPHY, con i quattro motori e prove TTL/Markdown. Preparare una nuova copia esterna mediante `prepare.py`; non modificare gli esempi ufficiali.
