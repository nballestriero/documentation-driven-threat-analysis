"""DOC05-D01/D02/E03: actual framed stdio context session without VS Code."""
from __future__ import annotations

import json
from pathlib import Path
from queue import Empty, Queue
import subprocess
import sys
import tempfile
from threading import Thread
from time import monotonic
import unittest

from rdflib import Graph

from ddta_workspace.lsp_server import receive
from test_documentation_diagnostics import document
from test_documentation_workspace import FRAMEWORK

MR = "MR/MR-001.md"
DEC = "DEC/DEC-001-SEC.md"
SIBLING = "DEC/DEC-002-SEC.md"
RENAMED = "DEC/DEC-003-SEC.md"
FR = "FR/FR-001.md"


class ContextProtocolTests(unittest.TestCase):
    """Use the real coordinator, workspace and document services over JSON-RPC."""

    def test_context_session(self) -> None:
        """Exercise unsaved, stale, invalid, repaired and removed revisions."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            project = root / "project"
            for path, identifier, parent in (
                (MR, "MR-001", ""), (DEC, "DEC-001-SEC", "MR-001"),
                (SIBLING, "DEC-002-SEC", "MR-001"),
                (FR, "FR-001", "DEC-001-SEC"),
            ):
                target = project / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(document(identifier, parent), encoding="utf-8")
            (project / "ddta-project.yaml").write_text(json.dumps({
                "project": "context-protocol", "frameworkRoot": str(FRAMEWORK),
                "model": ["**/*.md"], "knowledge": [],
                "documentation": {"scope": "complete", "context": {
                    "includeCurrent": True, "includeAncestors": True,
                    "includeSiblings": True, "descendantsDepth": 1,
                }},
            }), encoding="utf-8")
            (project / "analysis-profile.yaml").write_text(
                "engines: []\n", encoding="utf-8")
            process = subprocess.Popen(
                [sys.executable, "-B", "-m", "ddta_workspace.lsp_server",
                 "--project", str(project), "--output", str(root / "reports")],
                cwd=project, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            )
            inbox: Queue = Queue()
            assert process.stdin is not None and process.stdout is not None

            def read() -> None:
                """Use the production frame reader, not a second JSON parser."""
                try:
                    while (message := receive(process.stdout)) is not None:
                        inbox.put(message)
                finally:
                    inbox.put(None)

            reader = Thread(target=read, daemon=True)
            reader.start()
            sequence = 0

            def send(method: str, params: dict, request_id: int | None = None) -> None:
                """Send an ordinary JSON-RPC request or notification."""
                message = {"jsonrpc": "2.0", "method": method, "params": params}
                if request_id is not None:
                    message["id"] = request_id
                body = json.dumps(message).encode("utf-8")
                process.stdin.write(
                    f"Content-Length: {len(body)}\r\n\r\n".encode() + body)
                process.stdin.flush()

            def request(method: str, params: dict, *, error: bool = False):
                """Wait for the matching response while ignoring notifications."""
                nonlocal sequence
                sequence += 1
                send(method, params, sequence)
                deadline = monotonic() + 30
                while monotonic() < deadline:
                    try:
                        message = inbox.get(timeout=max(0.01, deadline - monotonic()))
                    except Empty:
                        break
                    if message is None:
                        self.fail(f"Server closed before responding to {method}")
                    if message.get("id") != sequence:
                        continue
                    if error:
                        self.assertIn("error", message, message)
                        return message["error"]
                    self.assertIn("result", message, message)
                    return message["result"]
                self.fail(f"No response to {method}")

            def context(anchor: str | None = DEC) -> dict:
                return request("ddta/documentationViewContext",
                               {"contractVersion": 1, "anchorPath": anchor})

            def composition(captured: dict, *, error: bool = False,
                            paths: list[str] | None = None) -> dict:
                """Compose a native default or exact anchorless selection."""
                return request("ddta/documentationComposition", {
                    "contractVersion": 1, "token": captured["token"],
                    "mode": "documents", "query": None, "allowPartial": False,
                    "selection": {
                        "paths": (captured["defaultContext"]["paths"]
                                  if paths is None else paths),
                        "branches": [], "walks": [], "categories": None,
                        "includeProjectDocument": paths is not None, "perspective": None,
                    },
                }, error=error)

            def text_view(captured: dict, paths: list[str], *,
                          error: bool = False) -> dict:
                """Request the independent text projection of exact paths."""
                return request("ddta/documentationTextComposition", {
                    "contractVersion": 1, "token": captured["token"],
                    "paths": paths,
                }, error=error)

            try:
                request("initialize", {})
                send("initialized", {})
                first = context()
                self.assertEqual(set(first["defaultContext"]["paths"]), {MR, DEC, SIBLING, FR})
                initial = composition(first)
                self.assertEqual(initial["tripleCount"], 1)
                self.assertEqual(len(initial["assertionOrigins"][0]["origins"]), 4)
                text_initial = text_view(first, [FR, MR, DEC])
                self.assertEqual([row["projectPath"] for row in text_initial["documents"]],
                                 [MR, DEC, FR])
                self.assertEqual(text_initial["revision"], first["revision"])
                self.assertEqual(text_view(first, [])["documents"], [])

                path = project / MR
                saved = path.read_bytes()
                text = saved.decode("utf-8").replace("<urn:b>", "<urn:edited>")
                text += "\n## Pilot narrative\nUnsaved narrative evidence.\n"
                uri = path.as_uri()
                send("textDocument/didOpen", {
                    "textDocument": {"uri": uri, "version": 1, "text": text},
                })
                updated = context()
                self.assertNotEqual(first["token"], updated["token"])
                self.assertGreater(updated["revision"], first["revision"])
                text_updated = text_view(updated, [MR])
                self.assertEqual(text_updated["documents"][0]["bufferVersion"], 1)
                self.assertTrue(any("Unsaved narrative evidence." in section["text"]
                                    for section in text_updated["documents"][0]["sections"]))
                self.assertIn("context changed", text_view(first, [MR], error=True)["message"])
                self.assertIn("context changed", composition(first, error=True)["message"])
                edited = composition(updated)
                self.assertEqual(edited["tripleCount"], 2)
                graph = Graph().parse(data=edited["turtle"], format="turtle")
                self.assertEqual({str(obj) for obj in graph.objects()},
                                 {"urn:b", "urn:edited"})
                edited_origin = next(row for row in edited["assertionOrigins"]
                                     if row["terms"][2] == "<urn:edited>")
                self.assertEqual(edited_origin["origins"][0]["bufferVersion"], 1)
                self.assertEqual(path.read_bytes(), saved)

                # E.3: pin uses the same service with no anchor and exact paths.
                pinned = context(None)
                self.assertIsNone(pinned["defaultContext"])
                exact = composition(pinned, paths=[MR, FR])
                self.assertEqual(exact["tripleCount"], 2)
                self.assertEqual(
                    {item["projectPath"] for item in exact["selection"]["items"]
                     if item["included"]}, {MR, FR})
                self.assertEqual(composition(pinned, paths=[])["tripleCount"], 0)

                send("textDocument/didChange", {
                    "textDocument": {"uri": uri, "version": 2},
                    "contentChanges": [{"text": text.replace("<urn:edited>", "bad:value")}],
                })
                broken = context()
                self.assertIn("context changed", composition(updated, error=True)["message"])
                blocked = composition(broken)
                self.assertFalse(blocked["rdfComplete"])
                self.assertTrue(blocked["requiresPartialConfirmation"])
                self.assertIsNone(blocked["turtle"])
                self.assertEqual(blocked["assertionOrigins"], [])
                pinned_broken = composition(context(None), paths=[MR, FR])
                self.assertFalse(pinned_broken["rdfComplete"])
                self.assertIsNone(pinned_broken["turtle"])
                text_broken = text_view(context(None), [MR])
                self.assertTrue(any("Unsaved narrative evidence." in section["text"]
                                    for section in text_broken["documents"][0]["sections"]))

                send("textDocument/didChange", {
                    "textDocument": {"uri": uri, "version": 3},
                    "contentChanges": [{"text": text}],
                })
                repaired = context()
                self.assertTrue(composition(repaired)["rdfComplete"])
                self.assertTrue(composition(context(None), paths=[MR, FR])["rdfComplete"])
                self.assertEqual(path.read_bytes(), saved)
                send("textDocument/didClose", {"textDocument": {"uri": uri}})
                closed = context()
                self.assertEqual(composition(closed)["tripleCount"], 1)

                old_path, new_path = project / SIBLING, project / RENAMED
                old_path.rename(new_path)
                new_path.write_text(document("DEC-003-SEC", "MR-001"), encoding="utf-8")
                renamed = context()
                self.assertIn("context changed", composition(closed, error=True)["message"])
                self.assertEqual(set(renamed["defaultContext"]["paths"]), {MR, DEC, RENAMED, FR})
                new_path.unlink()
                removed = context()
                self.assertIn("context changed", composition(renamed, error=True)["message"])
                self.assertEqual(set(removed["defaultContext"]["paths"]),
                                 {MR, DEC, FR})
                self.assertEqual(path.read_bytes(), saved)
                request("shutdown", {})
                send("exit", {})
                self.assertEqual(process.wait(timeout=10), 0)
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()
                process.stdin.close()
                process.stdout.close()
                reader.join(timeout=2)
