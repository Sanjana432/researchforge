from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from researchforge.evidence import audit_evidence, audit_report, collect_evidence
from researchforge.exports import report_markdown
from researchforge.models import Evidence, canonical_url, make_source
from researchforge.sources import load_sources, search_web
from researchforge.workflow import ResearchWorkflow, save_run

RAW = (Path(__file__).resolve().parents[1]/"demo/sources.json").read_text(encoding="utf-8")
QUESTION = json.loads(RAW)["question"]


class SourceTests(unittest.TestCase):
    def test_deduplicate_canonical_urls(self):
        row = {"title":"A", "url":"https://example.com/page/#fragment", "content":"A sufficiently long source sentence about retrieval."}
        second = {**row, "url":"https://example.com/page"}
        self.assertEqual(len(load_sources(json.dumps([row, second]))), 1)

    def test_invalid_source_schema(self):
        for raw in ('[]', '{}', '[{"title":"x"}]', '{bad'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                load_sources(raw)

    def test_credentials_and_non_web_urls_rejected(self):
        for url in ("file:///etc/passwd", "https://user:password@example.com", "javascript:alert(1)"):
            with self.assertRaises(ValueError):
                canonical_url(url)

    def test_search_extraction_and_fallback(self):
        class Client:
            def search(self, **kwargs):
                return {"results":[{"title":"A", "url":"https://example.com/a", "content":"Search snippet about retrieval."}]}
            def extract(self, **kwargs):
                return {"results":[{"url":"https://example.com/a", "raw_content":"Retrieved page content about retrieval augmented generation."}]}
        sources, warnings = search_web("retrieval", client=Client())
        self.assertEqual(sources[0].kind, "web extraction")
        self.assertEqual(warnings, [])
        class FailedClient(Client):
            def extract(self, **kwargs):
                raise RuntimeError("failed")
        sources, warnings = search_web("retrieval", client=FailedClient())
        self.assertEqual(sources[0].kind, "search snippet")
        self.assertTrue(warnings)


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.sources = load_sources(RAW, "synthetic demo")
        self.evidence = collect_evidence(self.sources, QUESTION)

    def test_spans_are_exact(self):
        self.assertGreater(len(self.evidence), 3)
        self.assertEqual(audit_evidence(self.evidence, self.sources), [])

    def test_fabricated_quote_rejected(self):
        forged = replace(self.evidence[0], quote="The system is always correct.")
        self.assertTrue(audit_evidence([forged], self.sources))

    def test_duplicate_evidence_ids_rejected(self):
        self.assertTrue(audit_evidence([self.evidence[0], self.evidence[0]], self.sources))

    def test_unknown_and_missing_citations(self):
        for report in ("An uncited claim.", "A claim [E999].", "A claim [S1].", "# Just a heading"):
            self.assertFalse(audit_report(report, self.evidence, self.sources)["passed"])

    def test_unrelated_query_has_no_evidence(self):
        self.assertEqual(collect_evidence(self.sources, "subatomic neutrino spectroscopy"), [])


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.sources = load_sources(RAW, "synthetic demo")

    def test_demo_end_to_end(self):
        result = ResearchWorkflow(self.sources).run(QUESTION)
        self.assertTrue(result["review"]["passed"])
        self.assertEqual([e["agent"] for e in result["trace"]], ["Planner", "Search", "Reader", "Writer", "Critic"])
        self.assertEqual(result["writer_passes"], 1)
        self.assertIn("synthetic demo", report_markdown(result))

    def test_bounded_revision_loop(self):
        result = ResearchWorkflow(self.sources, provider=lambda *_: "Invented [E999].", max_revisions=2).run(QUESTION)
        self.assertEqual(result["writer_passes"], 3)
        self.assertFalse(result["review"]["passed"])

    def test_revision_can_repair_invalid_draft(self):
        calls = {"writer":0}
        def provider(system, user):
            if system.startswith("Audit"):
                return '{"supported":true,"issues":[]}'
            calls["writer"] += 1
            return "An uncited claim." if calls["writer"] == 1 else "Captured finding [E1]."
        result = ResearchWorkflow(self.sources, provider=provider).run(QUESTION)
        self.assertTrue(result["review"]["passed"])
        self.assertEqual(result["writer_passes"], 2)

    def test_invalid_ai_critic_verdict_fails_closed(self):
        def provider(system, user):
            return "not JSON" if system.startswith("Audit") else "Finding [E1]."
        result = ResearchWorkflow(self.sources, provider=provider, max_revisions=0).run(QUESTION)
        self.assertFalse(result["review"]["passed"])

    def test_no_evidence_stops_without_revisions(self):
        result = ResearchWorkflow(self.sources).run("subatomic neutrino spectroscopy")
        self.assertEqual(result["writer_passes"], 1)
        self.assertFalse(result["review"]["passed"])

    def test_saved_run_round_trip(self):
        result = ResearchWorkflow(self.sources).run(QUESTION)
        with tempfile.TemporaryDirectory() as folder:
            path = save_run(result, folder)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), result)

    def test_invalid_run_inputs(self):
        with self.assertRaises(ValueError):
            ResearchWorkflow(self.sources, max_revisions=4)
        with self.assertRaises(ValueError):
            ResearchWorkflow(self.sources).run("")
        with self.assertRaises(ValueError):
            ResearchWorkflow().run("retrieval")


if __name__ == "__main__":
    unittest.main()
