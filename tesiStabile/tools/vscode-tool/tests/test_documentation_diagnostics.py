"""Integration of independent documentary findings with versioned LSP output."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from ddta_documentation import validate_project_structure
from ddta_workspace.diagnostic_projection import project_document_findings
from ddta_workspace.lsp_server import Server
from ddta_workspace.positions import offset
from test_documentation_workspace import FRAMEWORK, MR

DEC = "DEC/DEC-001-FUN.md"
FRAMING = "PROJECT_FRAMING.md"
DUPLICATE = "model/duplicate.md"
MISSING = "DDTA-DOC-REFERENCE-MISSING"
DUP = "DDTA-DOC-ID-DUPLICATE"
SECTION = "DDTA-DOC-SECTION-MISSING"
FRAMING_MISSING = "DDTA-DOC-PROJECT-DOCUMENT-MISSING"


def document(identifier: str, parent: str = "", sections: str = "") -> str:
    """Create real metadata with intentionally selectable section omissions."""
    return (
        "```yaml ddta-document\n"
        f"id: {identifier}\ntitle: T 😀\nstatus: approved\n"
        + (f"parent: {parent}\n" if parent else "")
        + "```\n# T 😀\n\n"
        + sections
        + "\n```turtle\n<urn:a> <urn:p> <urn:b> .\n```\n"
    )


class DocumentationDiagnosticTests(unittest.TestCase):
    """Exercise native validation and coordinator publication without GUI."""

    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        for directory in ("MR", "DEC", "model"):
            (self.root / directory).mkdir()
        self.mr = self.root / MR
        self.dec = self.root / DEC
        self.mr.write_text(document("MR-001", sections="## Intent\nText\n"),
                           encoding="utf-8")
        self.dec.write_text(document("DEC-001-FUN", "MR-999"), encoding="utf-8")
        (self.root / FRAMING).write_text("# Project\n", encoding="utf-8")
        self.data = {
            "project": "demo", "frameworkRoot": str(FRAMEWORK),
            "model": ["MR/*.md", "DEC/*.md", "model/*", FRAMING],
            "knowledge": [], "documentation": {"scope": "complete"},
        }
        (self.root / "analysis-profile.yaml").write_text("engines: []\n")
        self.server = self.open_server()
        self.adapter = self.server.documentation_diagnostics
        # Policy and guide mutations never touch the permanent framework.
        self.policy = self.root / "policies"
        shutil.copytree(self.adapter.policy_root, self.policy)
        self.adapter.policy_root = self.policy
        self.guide = self.root / "normative.md"
        self.guide.write_bytes(self.server.documentation.guide.read_bytes())
        self.server.documentation.guide = self.guide

    def open_server(self) -> Server:
        """Create an independent actual coordinator for a declared profile."""
        (self.root / "ddta-project.yaml").write_text(json.dumps(self.data),
                                                   encoding="utf-8")
        server = Server(self.root, self.root.parent / "ddta-test-output")
        self.addCleanup(server.pool.shutdown)
        return server

    def collect(self):
        return self.adapter.collect(self.server.index.snapshot(),
                                    self.server.open_uris)

    @staticmethod
    def codes(grouped, path):
        return {item["code"] for item in grouped.get(path, [])}

    def notifications(self, server=None):
        """Collect exactly the notifications sent by the LSP coordinator."""
        messages = []
        server = server or self.server
        server.notify = lambda method, params: messages.append((method, params))
        return messages

    def test_both_validators(self) -> None:
        """VS-DOCS-06: confirmed findings from independent native passes."""
        grouped, status = self.collect()
        self.assertIn(SECTION, self.codes(grouped, self.mr))
        self.assertIn(MISSING, self.codes(grouped, self.dec))
        self.assertEqual(status["validation"]["structure"]["status"], "evaluated")
        self.assertEqual(status["validation"]["relations"]["status"], "evaluated")
        for diagnostic in grouped[self.dec]:
            self.assertIn(diagnostic["source"], ("DDTA structure", "DDTA relations"))
            self.assertEqual(diagnostic["code"], diagnostic["data"]["code"])
            self.assertTrue(diagnostic["data"]["normativeOrigins"])

    def test_related_duplicate_and_ambiguous_target(self) -> None:
        """VS-DOCS-07: multiple structure primaries and reference-only relation."""
        duplicate = self.root / DUPLICATE
        duplicate.write_text(document("MR-001"), encoding="utf-8")
        self.dec.write_text(document("DEC-001-FUN", "MR-001"), encoding="utf-8")
        self.server.index.refresh()
        grouped, _ = self.collect()
        for primary, other in ((self.mr, duplicate), (duplicate, self.mr)):
            item = next(d for d in grouped[primary] if d["code"] == DUP)
            self.assertIn(other.as_uri(), {r["location"]["uri"]
                                           for r in item["relatedInformation"]})
        ambiguous = "DDTA-DOC-REFERENCE-AMBIGUOUS"
        item = next(d for d in grouped[self.dec] if d["code"] == ambiguous)
        self.assertEqual({r["location"]["uri"] for r in item["relatedInformation"]},
                         {self.mr.as_uri(), duplicate.as_uri()})
        self.assertNotIn(ambiguous, self.codes(grouped, self.mr))
        self.assertNotIn(ambiguous, self.codes(grouped, duplicate))

    def test_exact_utf16_and_client_uri(self) -> None:
        """VS-DOCS-07: spans are projected from the original unsaved buffer."""
        text = document("DEC-001-FUN", "MR-999").replace("\n", "\r\n")
        self.server.index.update_buffer(self.dec, text, 4)
        alias = self.dec.as_uri().replace("DEC-001", "DEC%2D001")
        self.server.open_uris[self.dec] = alias
        grouped, _ = self.collect()
        item = next(d for d in grouped[self.dec] if d["code"] == MISSING)
        evidence = item["data"]["evidence"][0]["span"]
        self.assertEqual(offset(text, item["range"]["start"]), evidence["start"])
        self.assertEqual(offset(text, item["range"]["end"]), evidence["end"])
        messages = self.notifications()
        self.server.publish()
        params = next(p for m, p in messages if m == "textDocument/publishDiagnostics"
                      and p["uri"] == alias)
        self.assertEqual(params["version"], 4)

    def test_live_correction_and_clearing(self) -> None:
        """VS-DOCS-08: corrected unsaved references disappear immediately."""
        messages = self.notifications()
        uri = self.dec.as_uri()
        self.server.handle("textDocument/didOpen", {"textDocument": {
            "uri": uri, "version": 1, "text": self.dec.read_text()}}, None)
        first = [p for m, p in messages if m == "textDocument/publishDiagnostics"
                 and p["uri"] == uri][-1]
        self.assertIn(MISSING, {d["code"] for d in first["diagnostics"]})
        messages.clear()
        text = document("DEC-001-FUN", "MR-001")
        self.server.handle("textDocument/didChange", {
            "textDocument": {"uri": uri, "version": 2},
            "contentChanges": [{"text": text}]}, None)
        last = [p for m, p in messages if m == "textDocument/publishDiagnostics"
                and p["uri"] == uri][-1]
        self.assertEqual(last["version"], 2)
        self.assertNotIn(MISSING, {d["code"] for d in last["diagnostics"]})
        self.assertIn("MR-999", self.dec.read_text())
        self.server.handle("textDocument/didClose", {"textDocument": {
            "uri": uri}}, None)
        self.assertIn(MISSING, self.codes(self.collect()[0], self.dec))

    def test_missing_framing_has_no_fictitious_location(self) -> None:
        """VS-DOCS-07: project-level evidence is retained and logged once."""
        (self.root / FRAMING).unlink()
        self.server.index.refresh()
        grouped, status = self.collect()
        self.assertNotIn(self.root / FRAMING, grouped)
        findings = status["validation"]["structure"]["unlocatedFindings"]
        self.assertIn(FRAMING_MISSING, {d["code"] for d in findings})
        messages = self.notifications()
        self.server.publish()
        self.server.publish()
        logs = [p for m, p in messages if m == "window/logMessage"
                and FRAMING_MISSING in p["message"]]
        self.assertEqual(len(logs), 1)
        self.assertFalse(any(p["uri"] == (self.root / FRAMING).as_uri()
                             for m, p in messages
                             if m == "textDocument/publishDiagnostics"))

    def test_policy_update_independent(self) -> None:
        """VS-DOCS-09: external severity changes without a new source revision."""
        grouped, _ = self.collect()
        revision = self.server.index.revision
        policy = self.policy / "relations-default-policy.yaml"
        text = policy.read_text(encoding="utf-8")
        self.assertIn(f"{MISSING}: error", text)
        policy.write_text(text.replace(f"{MISSING}: error", f"{MISSING}: warning"),
                          encoding="utf-8")
        grouped2, _ = self.collect()
        self.assertEqual(self.server.index.revision, revision)
        self.assertEqual(grouped[self.mr], grouped2[self.mr])
        finding = next(d for d in grouped2[self.dec] if d["code"] == MISSING)
        self.assertEqual(finding["severity"], 2)
        self.assertEqual(finding["data"]["severity"], "warning")

    def test_invalid_policy_independent_and_repair(self) -> None:
        """VS-DOCS-09: malformed structure policy cannot hide relations."""
        first, _ = self.collect()
        policy = self.policy / "default-policy.yaml"
        original = policy.read_bytes()
        policy.write_text("invalid: [")
        grouped, status = self.collect()
        self.assertNotIn(SECTION, self.codes(grouped, self.mr))
        self.assertIn(MISSING, self.codes(grouped, self.dec))
        self.assertEqual(status["validation"]["structure"]["status"], "unavailable")
        self.assertEqual(status["validation"]["relations"]["status"], "evaluated")
        policy.write_bytes(original)
        self.assertEqual(self.collect()[0], first)

    def test_cache_and_detached_records(self) -> None:
        """VS-DOCS-08/09: unchanged revisions do not rerun passes."""
        grouped, _ = self.collect()
        original = deepcopy(grouped)
        grouped[self.mr][0]["data"]["evidence"].clear()
        with patch("ddta_documentation.validate_project_structure",
                   side_effect=AssertionError), patch(
                       "ddta_documentation.validate_project_relations",
                       side_effect=AssertionError):
            second, status = self.collect()
        self.assertEqual(second, original)
        self.assertEqual(status["validation"]["structure"]["status"], "evaluated")
        self.assertEqual(status["validation"]["relations"]["status"], "evaluated")

    def test_schema_edit_invalidates_passes(self) -> None:
        """VS-DOCS-08: changed guide invalidates results at same source revision."""
        before, _ = self.collect()
        self.guide.write_text("# Invalid guide", encoding="utf-8")
        grouped, status = self.collect()
        self.assertTrue(before)
        self.assertFalse(grouped)
        self.assertEqual(status["status"], "unavailable")

    def test_parse_error_and_document_diagnostics_coexist(self) -> None:
        """VS-DOCS-10: no weakening of strict semantic Turtle acquisition."""
        self.server.index.update_buffer(
            self.dec, document("DEC-001-FUN", "MR-999").replace("<urn:p>", "bad:p"), 1)
        messages = self.notifications()
        self.server.publish()
        output = [p for m, p in messages if m == "textDocument/publishDiagnostics"
                  and p["uri"] == self.dec.as_uri()][-1]
        codes = {d["code"] for d in output["diagnostics"]}
        self.assertIn("DDTA-PARSE", codes)
        self.assertIn(MISSING, codes)
        with self.assertRaises(ValueError):
            self.server.index.snapshot().graph("model")

    def test_partial_scope_no_invented_absence(self) -> None:
        """VS-DOCS-06: native coverage logic controls negative evidence."""
        self.data["documentation"] = {"scope": "partial"}
        (self.root / FRAMING).unlink()
        server = self.open_server()
        grouped, status = server.documentation_diagnostics.collect(
            server.index.snapshot(), {})
        self.assertNotIn(MISSING, self.codes(grouped, self.dec))
        self.assertIn(SECTION, self.codes(grouped, self.mr))
        self.assertFalse(status["validation"]["relations"]["complete"])
        self.assertEqual(status["validation"]["structure"]["unlocatedFindings"], [])

    def test_disabled_no_document_policy_load(self) -> None:
        """VS-DOCS-10: disabled service never loads the policy or emits findings."""
        del self.data["documentation"]
        server = self.open_server()
        messages = self.notifications(server)
        with patch.object(server.documentation_diagnostics, "_evaluate",
                          side_effect=AssertionError):
            server.publish()
            status = server.handle("ddta/documentationStatus", {}, 1)
        self.assertEqual(status["status"], "disabled")
        self.assertFalse(any("DDTA-DOC-" in str(p) for _, p in messages))

    def test_projection_rejects_mismatched_evidence(self) -> None:
        """VS-DOCS-07: foreign identities or out-of-range spans never anchor."""
        capture = self.server.documentation.capture(self.server.index.snapshot())
        grouped, _ = self.collect()
        item = deepcopy(next(d["data"] for d in grouped[self.dec]
                             if d["code"] == MISSING))
        for evidence in item["evidence"]:
            evidence["sourceId"] = "foreign"
        projected, unlocated = project_document_findings(
            capture, self.root, "DDTA relations", [item], {})
        self.assertFalse(projected)
        self.assertEqual(unlocated, [item])

    def test_actual_native_codes_equivalent(self) -> None:
        """VS-DOCS-06: no new rules are recognized by the adapter."""
        capture = self.server.documentation.capture(self.server.index.snapshot())
        native = validate_project_structure(capture.index, scope=capture.scope)
        grouped, status = self.collect()
        codes = {d["code"] for items in grouped.values() for d in items
                 if d["source"] == "DDTA structure"}
        codes.update(d["code"] for d in
                     status["validation"]["structure"]["unlocatedFindings"])
        self.assertEqual(codes, {f.code for f in native.findings})

    def test_existing_semantic_publication_preserved(self) -> None:
        """VS-DOCS-10: both kinds are aggregated; stale RDF results suppressed."""
        messages = self.notifications()
        knowledge = self.server.knowledge.current
        self.assertIsNotNone(knowledge)
        results = {
            "revision": self.server.index.revision,
            "knowledgeRevision": knowledge.revision,
            "engines": [{
                "id": "contracts", "status": "completed",
                "findings": [{"diagnostic": {
                    "code": "TEST-SEMANTIC", "severity": "warning",
                    "subject": "urn:a", "message": "Semantic observation",
                }}],
            }],
        }
        self.server.publish(results)
        def last_codes():
            params = [p for m, p in messages if m == "textDocument/publishDiagnostics"
                      and p["uri"] == self.dec.as_uri()][-1]
            return {d["code"] for d in params["diagnostics"]}
        self.assertIn("TEST-SEMANTIC", last_codes())
        self.assertIn(MISSING, last_codes())
        messages.clear()
        self.server.index.update_buffer(self.dec, document(
            "DEC-001-FUN", "MR-999").replace("<urn:p>", "bad:p"), 1)
        self.server.publish(results)
        self.assertNotIn("TEST-SEMANTIC", last_codes())
        self.assertIn("DDTA-PARSE", last_codes())
        self.assertIn(MISSING, last_codes())

    def test_error_clears_previous_publications(self) -> None:
        """VS-DOCS-08/09: prior document diagnostics cannot survive bad guide."""
        messages = self.notifications()
        self.server.publish()
        messages.clear()
        self.guide.write_text("# Invalid guide", encoding="utf-8")
        self.server.publish()
        for path in (self.mr, self.dec):
            params = [p for m, p in messages if m == "textDocument/publishDiagnostics"
                      and p["uri"] == path.as_uri()][-1]
            self.assertEqual(params["diagnostics"], [])
        self.assertTrue(any("documentation unavailable" in p["message"]
                            for m, p in messages if m == "window/logMessage"))

    def test_stdio_documentation_active(self) -> None:
        """VS-DOCS-10: real server process imports configured document runtime."""
        import os
        from queue import Queue
        import subprocess
        import sys
        from threading import Thread
        from time import monotonic
        from ddta_workspace.lsp_server import receive

        tools = FRAMEWORK / "tools"
        env = dict(os.environ, PYTHONPATH=os.pathsep.join(map(str, (
            tools / "vscode-tool/server", tools / "common",
        ))))
        process = subprocess.Popen(
            [sys.executable, "-B", "-m", "ddta_workspace.lsp_server",
             "--project", str(self.root), "--output",
             str(self.root.parent / "ddta-test-output")],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            env=env, cwd=self.root,
        )
        messages = Queue()

        def read():
            while (message := receive(process.stdout)) is not None:
                messages.put(message)

        reader = Thread(target=read, daemon=True)
        reader.start()

        def send(method, params=None, request_id=None):
            message = {"jsonrpc": "2.0", "method": method, "params": params or {}}
            if request_id is not None:
                message["id"] = request_id
            content = json.dumps(message).encode()
            process.stdin.write(f"Content-Length: {len(content)}\r\n\r\n".encode()
                                + content)
            process.stdin.flush()

        def wait(predicate):
            deadline = monotonic() + 25
            while monotonic() < deadline:
                message = messages.get(timeout=max(0.01, deadline - monotonic()))
                if predicate(message):
                    return message
            self.fail("Expected document notification not received")

        try:
            send("initialize", request_id=1)
            self.assertIn("capabilities", wait(lambda m: m.get("id") == 1)["result"])
            send("initialized")
            wait(lambda m: any(d["code"] == MISSING for d in
                               m.get("params", {}).get("diagnostics", [])))
            send("textDocument/didOpen", {"textDocument": {
                "uri": self.dec.as_uri(), "version": 1, "text": self.dec.read_text()
            }})
            send("textDocument/didChange", {
                "textDocument": {"uri": self.dec.as_uri(), "version": 2},
                "contentChanges": [{"text": document("DEC-001-FUN", "MR-001")}],
            })
            response = wait(lambda m: m.get("method") == "textDocument/publishDiagnostics"
                            and m["params"].get("version") == 2
                            and m["params"]["uri"] == self.dec.as_uri())
            self.assertNotIn(MISSING, {d["code"] for d in response["params"]["diagnostics"]})
            send("ddta/documentationStatus", request_id=2)
            status = wait(lambda m: m.get("id") == 2)["result"]
            self.assertEqual(status["validation"]["relations"]["findings"], 0)
            send("shutdown", request_id=3)
            wait(lambda m: m.get("id") == 3)
            send("exit")
            self.assertEqual(process.wait(timeout=10), 0)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()
            process.stdin.close()
            reader.join(timeout=3)
            process.stdout.close()
