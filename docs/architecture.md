# Architecture and tradeoffs

The workflow is an actual compiled LangGraph `StateGraph`, not a sequence of UI labels. Nodes return explicit state updates. The Critic routes back to the Writer only when evidence exists, the audit failed and the configured revision budget remains. A three-revision budget permits at most four Writer passes. The graph recursion limit is 30.

Planner, Search and Reader are deterministic/tool-based stages. Live mode uses separate Writer and Critic model calls. The baseline uses no LLM and returns exact selected evidence. This distinction is visible in the app and saved run metadata.

Source adapters normalize HTTP(S) provenance URLs, remove fragments and deduplicate equivalent paths. URL query strings remain because they may identify different documents. Uploaded sources are never fetched. Live search and extraction go through Tavily rather than a general-purpose local URL fetcher. Each source is capped at 30,000 characters; each run at 20 sources.

The Reader ranks sentence spans using overlap with the question. Evidence records include a source ID, exact quote and zero-based character offsets into the captured source text. The Critic verifies these spans and checks report citation IDs and coverage. The method favors inspectability over recall; it is not semantic entailment verification.

In live mode the independent Critic request receives the report and evidence and returns a validated JSON verdict. Invalid verdicts fail closed. This supplements mechanical checks but cannot prove factual accuracy. Both calls treat source text as untrusted data; the system does not give models tool execution or access to credentials.

Runs persist full source snapshots, evidence and trace metadata in JSON. A temporary write followed by replacement avoids partial snapshots. Exported Markdown appends the evidence ledger and provenance details. The UI blocks report download after a failed audit; full run JSON remains available for diagnosis.

## Extension points

`ResearchWorkflow` accepts source objects, a search callback and a `provider(system, user)` callback. This makes orchestration testable with controlled failures and allows additional providers without changing graph logic. Production work would add source quality scoring, access controls, semantic entailment evaluation, contradiction detection, durable job execution and monitoring.

## References

- [LangGraph Graph API](https://docs.langchain.com/oss/python/langgraph/graph-api)
- [LangChain Mistral integration](https://docs.langchain.com/oss/python/integrations/chat/mistralai)
- [Tavily SDK](https://docs.tavily.com/sdk/python/reference)
- [Sarvam chat API](https://docs.sarvam.ai/api-reference/chat/chat-completions-v1)
