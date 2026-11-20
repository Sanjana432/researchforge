# Development validation

Validated on Windows with Python 3.12.14 on 2026-11-20.

- 17 automated tests cover the core workflow and a Streamlit demo run, including saved results.
- The actual LangGraph compiled workflow ran end to end on synthetic source snapshots.
- The terminal demo produced a report with nine evidence spans and passed the mechanical audit.
- Mocked provider tests cover invalid citations, successful revision, malformed Critic output and exhaustion of the revision budget.
- Tavily search/extraction behavior was tested using a controlled fake client. Live Tavily requests and paid Mistral/Sarvam model calls were not exercised; no real-web research quality benchmark is claimed.
- GitHub Actions is configured for Python 3.11 and 3.12. Its remote status is visible on the repository’s Actions page.

`constraints-tested.txt` records the shared development environment, including optional integrations from both projects. It is a constraints file, not a list of mandatory dependencies. Use `pip install -e . -c constraints-tested.txt` to constrain relevant packages; add `[live]` for live integrations.
