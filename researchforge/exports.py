import csv
from io import StringIO


def report_markdown(result):
    status = "passed" if result["review"]["passed"] else "needs review"
    lines = [f"# ResearchForge · {result['question']}", "", f"Mode: {result['mode']} · Audit: {status}", "",
             "Citation checks verify references and captured spans. They do not independently establish factual truth.", "",
             result["report"], "", "## Evidence ledger", ""]
    for item in result["evidence"]:
        lines.append(f"- [{item['id']}] [{item['source_id']}] {item['quote']}")
    lines += ["", "## Sources", ""]
    for source in result["sources"]:
        lines += [f"- [{source['id']}] {source['title']} — {source['url']}",
                  f"  Captured: {source['retrieved_at']} · Type: {source['kind']} · SHA-256: {source['content_sha256']}"]
    lines += ["", "## Audit findings", ""] + (result["review"]["errors"] or ["No mechanical audit errors."])
    lines += ["", "## Run warnings", ""] + (result["warnings"] or ["None."])
    return "\n".join(lines)+"\n"


def ledger_csv(result):
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["evidence_id", "source_id", "quote", "start", "end"])
    for item in result["evidence"]:
        cells = [item[k] for k in ("id", "source_id", "quote", "start", "end")]
        writer.writerow(["'"+str(c) if str(c).startswith(("=", "+", "-", "@", "\t", "\r")) else c for c in cells])
    return output.getvalue()
