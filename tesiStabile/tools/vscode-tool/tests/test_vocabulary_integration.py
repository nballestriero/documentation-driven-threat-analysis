"""Exercise the registered Vocabulary adapter without a graphical editor."""
from dataclasses import replace
import unittest

from ddta_engine.base import DDTAEngine
from ddta_vocabulary.adapter import VocabularyAdapter
from ddta_workspace.analysis import EngineManager, EngineRequest
from ddta_workspace.lsp_server import FrozenResolver
from ddta_workspace.source_locator import locate
import test_knowledge_context


class VocabularyIntegrationTests(unittest.TestCase):
    """VOC-VAL-05/06: real worker, policy, evidence and freshness gate."""

    def setUp(self) -> None:
        fixture = test_knowledge_context.KnowledgeContextTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.fixture = fixture
        self.manager = EngineManager()
        self.request = EngineRequest("vocabulary", options={
            "controlledNamespaces": ["urn:demo:"]})

    def test_registered_worker_and_location(self) -> None:
        """VOC-VAL-05: common template and exact source ranges after an edit."""
        f = self.fixture
        self.assertTrue(issubclass(VocabularyAdapter, DDTAEngine))
        text = "@prefix d: <urn:demo:> .\nd:X a d:InactiveClass ; d:Unknown 5 ."
        f.server.index.update_buffer(f.model, text, 1)
        context = f.resolver.resolve()
        result = self.manager.run(context, self.request)
        self.assertEqual(result["status"], "completed", result)
        self.assertEqual(result["protocolVersion"], 1)
        findings = {row["diagnostic"]["code"]: row["diagnostic"]
                    for row in result["findings"]}
        self.assertEqual(set(findings), {"VOC-UNKNOWN-TERM", "VOC-INACTIVE-TERM"})
        for code, expected in (("VOC-UNKNOWN-TERM", "d:Unknown"),
                               ("VOC-INACTIVE-TERM", "d:InactiveClass")):
            locations = locate(f.server.index, findings[code]["semanticEvidence"],
                               revision=context.snapshot.revision)
            self.assertEqual(len(locations), 1)
            self.assertEqual(locations[0].path, f.model)
            start, end = locations[0].span
            self.assertEqual(text[start:end], expected)
        f.server.index.update_buffer(f.model, "\n" + text, 2)
        with self.assertRaisesRegex(ValueError, "stale"):
            locate(f.server.index, findings["VOC-UNKNOWN-TERM"]["semanticEvidence"],
                   revision=context.snapshot.revision)

    def test_policy_and_isolation(self) -> None:
        """VOC-VAL-05: policy changes severity without changing recognition."""
        f = self.fixture
        f.server.index.update_buffer(f.model,
            "<urn:x> a <urn:demo:InactiveClass> .", 1)
        ctx = f.resolver.resolve()
        normal = self.manager.run(ctx, self.request)
        policy = {"record": "diagnostic-policy", "id": "TEST", "version": 1,
                  "severity": {"VOC-INACTIVE-TERM": "hint"}}
        altered = self.manager.run(ctx, replace(self.request, options={
            **self.request.options, "policy": policy}))
        a, b = [item["findings"][0]["diagnostic"] for item in (normal, altered)]
        self.assertEqual(a["severity"], "warning")
        self.assertEqual(b["severity"], "hint")
        self.assertEqual(a["semanticEvidence"], b["semanticEvidence"])
        missing = self.manager.run(ctx, replace(self.request, options={
            **self.request.options, "policy": {**policy, "severity": {}}}))
        self.assertEqual(missing["findings"][0]["diagnostic"]["classificationStatus"], "missing")
        self.assertEqual(self.manager.run(ctx, replace(self.request, enabled=False))["status"], "disabled")
        self.assertEqual(self.manager.run(ctx, EngineRequest("vocabulary"))["status"], "failed")
        self.assertEqual(self.manager.run(ctx, EngineRequest("contracts"))["status"], "completed")

    def test_dirty_catalog_and_reload(self) -> None:
        """VOC-VAL-06: old findings invalidated; unrelated engine stays usable."""
        f = self.fixture
        before = f.server.generation
        f.extra.write_text(f.extra.read_text(encoding="utf-8") +
                           "\n<urn:demo:New> a <http://www.w3.org/2002/07/owl#Class> .\n",
                           encoding="utf-8")
        f.watch(f.extra)
        self.assertGreater(f.server.generation, before)
        self.assertTrue(f.server.catalog_dirty)
        ctx = FrozenResolver(f.server.index, f.service,
                             catalog_dirty=f.server.catalog_dirty).resolve()
        self.assertEqual(self.manager.run(ctx, self.request)["status"], "incomplete")
        self.assertEqual(self.manager.run(ctx, EngineRequest("contracts"))["status"], "completed")
        f.server.handle("ddta/reloadKnowledge", {}, 1)
        ctx = FrozenResolver(f.server.index, f.service,
                             catalog_dirty=f.server.catalog_dirty).resolve()
        self.assertFalse(ctx.catalog_dirty)
        self.assertEqual(self.manager.run(ctx, self.request)["status"], "completed")

    def test_joint_profile_and_correction(self) -> None:
        """VOC-VAL-05: simultaneous independent results and selective correction."""
        f = self.fixture
        original = f.model.read_text(encoding="utf-8")
        text = original + '\n<urn:demo:Measure> <urn:demo:Unknown> "value" .\n'
        f.server.index.update_buffer(f.model, text, 1)
        context = f.resolver.resolve()
        contracts = EngineRequest("contracts")
        standalone = self.manager.run(context, contracts)
        profile = self.manager.analyze(f.resolver, (contracts, self.request))
        c, v = profile["engines"]
        self.assertEqual(c["status"], "completed", c)
        self.assertEqual(v["status"], "completed", v)
        self.assertEqual(c["result"], standalone["result"])
        self.assertTrue(c["findings"])
        self.assertTrue(any(row["diagnostic"].get("term") == "urn:demo:Unknown"
                            for row in v["findings"]))
        f.server.index.update_buffer(f.model, original, 2)
        corrected = self.manager.analyze(f.resolver, (contracts, self.request))
        c2, v2 = corrected["engines"]
        self.assertEqual(c2["status"], "completed", c2)
        self.assertEqual(v2["status"], "completed", v2)
        self.assertFalse(any(row["diagnostic"].get("term") == "urn:demo:Unknown"
                             for row in v2["findings"]))
