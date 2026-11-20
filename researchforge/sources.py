"""Source adapters: local snapshots or Tavily search + extraction, never arbitrary URL fetches."""
import json
import os
from .models import canonical_url, make_source


def load_sources(raw: str, kind="uploaded snapshot"):
    if len(raw.encode("utf-8")) > 5_000_000:
        raise ValueError("Source file exceeds 5 MB.")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError("Upload valid JSON containing a sources array.") from exc
    rows = data.get("sources", []) if isinstance(data, dict) else data
    if not isinstance(rows, list) or not rows:
        raise ValueError("At least one source is required.")
    if len(rows) > 20:
        raise ValueError("Use at most 20 sources per run.")
    sources, seen = [], set()
    for row in rows:
        if not isinstance(row, dict) or not {"title", "url", "content"} <= row.keys():
            raise ValueError("Every source needs title, url and content.")
        url = canonical_url(row["url"])
        if url in seen:
            continue
        seen.add(url)
        sources.append(make_source(len(sources)+1, row["title"], url, row["content"], kind,
                                   row.get("retrieved_at") if kind == "synthetic demo" else None))
    return sources


def search_web(query, max_sources=5, client=None):
    if not query.strip():
        raise ValueError("A research question is required.")
    max_sources = min(max(int(max_sources), 1), 8)
    if client is None:
        key = os.getenv("TAVILY_API_KEY")
        if not key:
            raise ValueError("Set TAVILY_API_KEY to enable live web research.")
        from tavily import TavilyClient
        client = TavilyClient(api_key=key)
    result = client.search(query=query, max_results=max_sources, search_depth="basic", include_raw_content=False)
    rows, seen = [], set()
    for item in result.get("results", []):
        try:
            url = canonical_url(item["url"])
        except (ValueError, KeyError):
            continue
        if url not in seen:
            seen.add(url)
            rows.append({"title": item.get("title", url), "url": url, "content": item.get("content", ""), "kind": "search snippet"})
    if not rows:
        raise ValueError("Search returned no usable sources.")
    warnings = []
    try:
        extracted = client.extract(urls=[r["url"] for r in rows])
        bodies = {canonical_url(r["url"]): r.get("raw_content", "") for r in extracted.get("results", [])}
        for row in rows:
            if bodies.get(row["url"]):
                row["content"] = bodies[row["url"]]
                row["kind"] = "web extraction"
            else:
                warnings.append(f"Only a search snippet was available for {row['title']}.")
    except Exception:
        warnings.append("Page extraction failed; this run uses clearly labeled search snippets.")
    sources = [make_source(i, row["title"], row["url"], row["content"], row["kind"]) for i, row in enumerate(rows, 1) if row["content"].strip()]
    if not sources:
        raise ValueError("No source text could be retrieved.")
    return sources, warnings
