# ResearchForge

**A question. A visible workflow. An evidence trail you can inspect.**

[![Checks](https://github.com/Sanjana432/researchforge/actions/workflows/ci.yml/badge.svg)](https://github.com/Sanjana432/researchforge/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue)
![LangGraph](https://img.shields.io/badge/orchestration-LangGraph-a796ff)

A five-stage research workspace built with LangGraph, LangChain and Streamlit. It captures source snapshots, extracts exact evidence spans, writes cited briefs and checks the result through a bounded Writer–Critic loop.

## What makes it inspectable

- **Planner:** creates an explicit research procedure.
- **Search:** selects uploaded snapshots or retrieves web sources through Tavily.
- **Reader:** ranks relevant sentences and records exact character spans.
- **Writer:** composes an extractive report or a connected draft with `[E#]` references.
- **Critic:** checks citation IDs, paragraph coverage and exact source spans. Live mode adds a separate model-based support review.
- **Bounded revisions:** zero to three revisions after the initial draft; no unbounded agent loop.
- **Evidence ledger:** source URL, captured text, retrieval time, SHA-256 hash and evidence offsets.
- **Run history:** saved JSON snapshots, visible agent timing and Markdown/CSV/JSON downloads.

The demo uses **synthetic documents**, with no API keys or external search. Its Writer is extractive and its Critic is deterministic. Live mode adds actual model calls; uploaded-source mode lets you research your own captured text without a search service.

## Run locally

Use Python 3.11 or 3.12. From this repository:

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux: source .venv/bin/activate
python -m pip install -e .
streamlit run app.py
```

Click **Load demo question**, then **Start research**. Explore the report, evidence ledger, source snapshots, agent activity and audit tabs.

Terminal demo:

```bash
python -m researchforge demo
```

## Live research

```bash
python -m pip install -e ".[live]"
```

Set credentials in your shell before launching. `.env.example` documents the variables; the application does not automatically load `.env` files.

```powershell
$env:TAVILY_API_KEY="your-key"
$env:MISTRAL_API_KEY="your-key"
# Or choose Sarvam:
$env:SARVAM_API_KEY="your-key"
$env:SARVAM_MODEL="sarvam-105b"
```

Choose **Live web search**, then **Mistral** or **Sarvam** for the Writer and Critic. Sources go through Tavily; captured evidence and draft text go to the chosen model provider. Live services may charge for usage. Search, page extraction and model calls have finite request timeouts; failed requests stop the run rather than fabricating a result.

For your own documents, choose **Upload source snapshots** and provide:

```json
{"sources": [{"title": "Source title", "url": "https://example.org/document", "content": "Captured text with the facts you want to research."}]}
```

Uploaded URLs identify provenance; they are not fetched by the app. Web search first retrieves results, then attempts page extraction; failures fall back to clearly labeled search snippets.

## Workflow

```mermaid
flowchart LR
    Q[Question] --> P[Planner]
    P --> S[Search / supplied sources]
    S --> R[Reader: exact evidence spans]
    R --> W[Writer]
    W --> C[Critic: citation and source checks]
    C -->|failed and budget remains| W
    C -->|passed or budget exhausted| O[Inspectable run snapshot]
    O --> E[Report export only if audit passes]
```

See [architecture and tradeoffs](docs/architecture.md) and the [demo walkthrough](docs/demo.md).

## Tests

```bash
python -m unittest discover -s tests -v
```

Tests cover exact-span provenance, fabricated-quote rejection, source deduplication, search extraction fallback, invalid references, missing citations, revision budgets, malformed Critic responses, run persistence and a Streamlit demo flow. CI runs on Python 3.11 and 3.12. Development checks and untested integrations are recorded in [validation notes](docs/validation.md).

## Honest limits

Passing the audit means citation syntax, paragraph coverage and source-span integrity passed. Check source quality and verify that the claims follow from the cited evidence before reusing a report. Source ranking uses lexical overlap and caps results at three spans per source, so it can miss nuanced or multilingual evidence. The workspace accepts text snapshots and is designed for local, single-user use.

This is a single-user portfolio app. Local runs are stored in `data/runs/` and excluded from Git; `RESEARCHFORGE_DATA_DIR` changes the data directory. Do not deploy publicly with sensitive sources without adding access controls and retention policies.

## Resume bullet

Developed a five-stage LangGraph research workflow with LangChain model integrations, source snapshots, exact-span evidence, citation audits and bounded Writer–Critic revisions; added run traces, persistence and reproducible offline demos.

License: [MIT](LICENSE).

[Engineering walkthrough](ENGINEERING.md) covers a reproducible comparison, the expected evidence, and the model boundary.
