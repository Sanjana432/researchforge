from pathlib import Path
import json
import os
import streamlit as st
from researchforge.exports import ledger_csv, report_markdown
from researchforge.providers import make_provider
from researchforge.sources import load_sources, search_web
from researchforge.workflow import ResearchWorkflow, save_run

ROOT = Path(__file__).resolve().parent
DATA = Path(os.getenv("RESEARCHFORGE_DATA_DIR", str(ROOT/"data")))
DEMO = (ROOT/"demo/sources.json").read_text(encoding="utf-8")
st.set_page_config(page_title="ResearchForge · Evidence workspace", page_icon="◈", layout="wide")

with st.sidebar:
    st.title("◈ ResearchForge")
    st.caption("From question to evidence-backed brief.")
    source_mode = st.selectbox("Research sources", ["Synthetic demo", "Upload source snapshots", "Live web search"])
    model_mode = st.selectbox("Writer and Critic", ["Demo", "Mistral", "Sarvam"])
    max_sources = st.slider("Live source budget", 1, 8, 5, disabled=source_mode != "Live web search")
    revisions = st.slider("Maximum revisions", 0, 3, 1)
    st.caption("One initial draft plus this many revisions. Live AI uses your selected provider; web search uses Tavily.")
    st.divider()
    if st.button("Load demo question", width="stretch"):
        st.session_state.question = json.loads(DEMO)["question"]
    history = sorted((DATA/"runs").glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True)[:15]
    if history:
        chosen = st.selectbox("Saved runs", [None]+history, format_func=lambda p: "Choose a run…" if p is None else p.stem)
        if st.button("Open saved run", disabled=chosen is None):
            st.session_state.result = json.loads(chosen.read_text(encoding="utf-8"))
    st.caption("Run snapshots are saved locally. This app is designed for trusted, single-user use.")

st.title("Research you can inspect.")
st.write("A visible plan, captured sources, exact evidence spans and a bounded review loop.")
question = st.text_area("Research question", key="question", height=90, placeholder="What tradeoffs should a support team consider when choosing retrieval augmented generation or fine tuning?")
uploaded = None
if source_mode == "Synthetic demo":
    st.info("The demo uses three synthetic documents. Its examples and findings are not external research.")
elif source_mode == "Upload source snapshots":
    uploaded = st.file_uploader("Sources JSON (title, url and content per source)", type=["json"])
    st.download_button("Download example source format", DEMO, "example-sources.json", "application/json")
else:
    st.caption("Live search captures web content through Tavily. Full-page extraction can fall back to labeled search snippets.")

if st.button("Start research", type="primary"):
    try:
        provider = make_provider(model_mode)
        if source_mode == "Synthetic demo":
            sources = load_sources(DEMO, "synthetic demo")
            workflow = ResearchWorkflow(sources, provider=provider, max_revisions=revisions)
        elif source_mode == "Upload source snapshots":
            if uploaded is None:
                raise ValueError("Upload source snapshots first.")
            sources = load_sources(uploaded.getvalue().decode("utf-8-sig"))
            workflow = ResearchWorkflow(sources, provider=provider, max_revisions=revisions)
        else:
            workflow = ResearchWorkflow(search=lambda q: search_web(q, max_sources), provider=provider, max_revisions=revisions)
        with st.status("Running research workflow…", expanded=True) as progress:
            st.write("Planning → Search → Reader → Writer → Critic")
            result = workflow.run(question)
            save_run(result, DATA/"runs")
            st.session_state.result = result
            progress.update(label="Research finished", state="complete")
    except (ValueError, UnicodeDecodeError) as exc:
        st.error(str(exc))
    except ImportError:
        st.error('Install live integrations with: pip install -e ".[live]"')
    except Exception:
        st.error("The run failed. Check provider credentials, quotas and connectivity. Previously saved runs are available in the sidebar.")

result = st.session_state.get("result")
if result is None:
    st.markdown("### A clear trail from question to claim")
    st.write("Explore the demo, inspect the source snapshots, and see exactly which evidence each finding references.")
    st.stop()

st.subheader(result["question"])
columns = st.columns(4)
for col, label, value in zip(columns, ["Sources captured", "Evidence spans", "Citation coverage", "Writer passes"],
                             [len(result["sources"]), len(result["evidence"]), f"{result['review']['citation_coverage']:.0%}", result["writer_passes"]]):
    col.metric(label, value)
st.caption(f"{result['mode']} · Run {result['run_id']}")
if any(s["kind"] == "synthetic demo" for s in result["sources"]):
    st.warning("This run uses synthetic demo sources. Do not present these findings as real research.")
for warning in result["warnings"]:
    st.warning(warning)

report_tab, ledger_tab, sources_tab, agents_tab, audit_tab = st.tabs(["Report", "Evidence ledger", "Sources", "Agent activity", "Audit & export"])
with report_tab:
    if not result["review"]["passed"]:
        st.warning("This draft needs review. Report export is disabled until the audit passes.")
    st.markdown(result["report"])

with ledger_tab:
    source_lookup = {s["id"]: s for s in result["sources"]}
    for item in result["evidence"]:
        with st.container(border=True):
            source = source_lookup[item["source_id"]]
            st.markdown(f"**[{item['id']}] {source['title']}**")
            st.write(item["quote"])
            st.caption(f"Source {item['source_id']} · character span {item['start']}–{item['end']} · {source['kind']}")

with sources_tab:
    for source in result["sources"]:
        with st.expander(f"[{source['id']}] {source['title']}"):
            st.write(source["url"])
            st.caption(f"Captured {source['retrieved_at']} · {source['kind']} · SHA-256 {source['content_sha256']}")
            st.text(source["content"])

with agents_tab:
    for index, step in enumerate(result["plan"], 1):
        st.write(f"{index}. {step}")
    st.dataframe(result["trace"], width="stretch", hide_index=True)
    st.caption("Planner, Search and Reader use explicit rules and tools. Live mode adds separate Writer and Critic model calls. Demo Writer is extractive; demo Critic performs mechanical checks.")

with audit_tab:
    if result["review"]["passed"]:
        st.success("Citation and exact-span checks passed.")
    else:
        st.error("Audit needs review.")
        for error in result["review"]["errors"]:
            st.write(f"• {error}")
    st.caption("A valid citation can still support an incorrect inference. Mechanical checks do not establish factual truth; the live Critic also provides a model-based support review.")
    st.download_button("Download report Markdown", report_markdown(result), "research-report.md", "text/markdown", disabled=not result["review"]["passed"])
    st.download_button("Download evidence CSV", ledger_csv(result), "evidence.csv", "text/csv")
    st.download_button("Download full run JSON", json.dumps(result, ensure_ascii=False, indent=2), "research-run.json", "application/json")
