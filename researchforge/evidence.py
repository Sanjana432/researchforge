"""Extract exact source spans, then audit citation syntax and coverage."""
import re
from .models import Evidence, words


def collect_evidence(sources, question, per_source=3):
    query = words(question)
    evidence = []
    for source in sources:
        candidates = []
        for match in re.finditer(r"[^\n.!?]+(?:[.!?](?=\s|$)|$)", source.content):
            quote = match[0].strip()
            if len(quote) < 25:
                continue
            # Long unpunctuated text is bounded, while preserving an exact span.
            quote = quote[:700]
            start = match.start() + len(match[0]) - len(match[0].lstrip())
            overlap = len(query & words(quote))
            if overlap:
                candidates.append((overlap, start, quote))
        candidates.sort(key=lambda x: (-x[0], x[1]))
        for _, start, quote in candidates[:per_source]:
            evidence.append(Evidence(f"E{len(evidence)+1}", source.id, quote, start, start+len(quote)))
    return evidence


def audit_evidence(evidence, sources):
    lookup = {s.id: s for s in sources}
    errors, seen = [], set()
    for item in evidence:
        if item.id in seen:
            errors.append(f"Duplicate evidence identifier {item.id}.")
        seen.add(item.id)
        source = lookup.get(item.source_id)
        if source is None or item.start < 0 or item.end <= item.start or source.content[item.start:item.end] != item.quote:
            errors.append(f"{item.id} does not match an exact source span.")
    return errors


def audit_report(report, evidence, sources):
    errors = audit_evidence(evidence, sources)
    allowed = {e.id for e in evidence}
    citations = re.findall(r"\[(E\d+)\]", report)
    invalid = sorted(set(citations) - allowed)
    if invalid:
        errors.append("Unknown evidence citations: " + ", ".join(invalid))
    if re.search(r"\[S\d+\]", report):
        errors.append("Use evidence IDs [E#], not source IDs [S#].")
    prose = [line.strip() for line in report.splitlines() if line.strip() and not line.lstrip().startswith("#")]
    cited = sum(bool(re.search(r"\[E\d+\]", line)) for line in prose)
    for index, line in enumerate(prose, 1):
        if not re.search(r"\[E\d+\]", line):
            errors.append(f"Report paragraph {index} has no evidence citation.")
    if not prose:
        errors.append("Report contains no findings.")
    if not evidence:
        errors.append("No relevant evidence found; narrow the question or add sources.")
    return {"passed": not errors, "errors": errors,
            "citation_coverage": round(cited / len(prose), 3) if prose else 0,
            "cited_evidence": len(set(citations) & allowed), "evidence_count": len(evidence)}
