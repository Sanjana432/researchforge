# Three-minute demo

1. Start the app. Keep **Synthetic demo** and **Demo** selected.
2. Click **Load demo question**, then **Start research**.
3. Explain that the three documents are synthetic architecture/experiment/operations notes. Their observations are demo data, not independently sourced claims.
4. Open **Evidence ledger**. Pick `[E1]` and inspect its exact quote, source ID and offsets.
5. Open **Sources** and compare that quote to the captured source text.
6. Open **Workflow**. Show the five executed LangGraph stages and their timings.
7. Open **Review and export**. Inspect citation coverage and check claims against their evidence. Download the report and full run JSON.
8. Ask an unrelated question such as “subatomic neutrino spectroscopy”. The run has no supported findings and report export is disabled.
9. Optionally select live web search and configured model credentials. This performs actual external requests and may incur charges.

## Interview discussion

Explain why a bounded graph is easier to debug than an open-ended agent loop, why exact source spans are useful, how malformed model reviews fail closed, and why valid references are not the same as verified facts.
