from pathlib import Path
import argparse
import json
from .exports import report_markdown
from .sources import load_sources
from .workflow import ResearchWorkflow


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["demo"])
    args = parser.parse_args()
    raw = (Path(__file__).resolve().parents[1]/"demo/sources.json").read_text(encoding="utf-8")
    result = ResearchWorkflow(load_sources(raw, "synthetic demo")).run(json.loads(raw)["question"])
    print(report_markdown(result))


if __name__ == "__main__":
    main()
