"""Run the Module 4 cases against the real agent and write the results into README.md.

    python -m evaluation.report            # everything (needs Ollama + seeded PostgreSQL)
    python -m evaluation.report --offline  # only the cases that need neither
"""
import argparse
import os
import re
from datetime import datetime
from pathlib import Path

from agent.graph import CompanyAgent
from evaluation.cases import CASES, run_case

README = Path(__file__).resolve().parent.parent / "README.md"
START, END = "<!-- module4-results:start -->", "<!-- module4-results:end -->"


def cell(text: str) -> str:
    return " ".join(text.replace("|", "\\|").split())


def describe(state) -> str:
    text = state.answer
    for c in state.citations:
        text += f" (Source: {c['document']}, Section: {c['section']})"
    if state.tool_call:
        text = f"`{state.tool_call}` → {text}"
    return cell(text)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true")
    offline = parser.parse_args().offline

    agent, rows, counts = CompanyAgent(), [], {"PASS": 0, "FAIL": 0, "NOT RUN": 0}
    for case in CASES:
        if offline and case.needs:
            actual, result = "Run `python -m evaluation.report` to fill this in", "NOT RUN"
        else:
            try:
                state, passed = run_case(case, agent)
                actual, result = describe(state), "PASS" if passed else "FAIL"
            except Exception as error:
                actual, result = cell(f"{type(error).__name__}: {error}"), "FAIL"
        counts[result] += 1
        icon = {"PASS": "✅ Pass", "FAIL": "❌ Fail", "NOT RUN": "⏳ Not run"}[result]
        rows.append(f"| {case.id} | {cell(case.question)} | {cell(case.expected)} | {actual} | {icon} |")
        print(f"{result:8} #{case.id:3} {case.question}")

    model = "no model (offline run)" if offline else os.getenv("OLLAMA_MODEL", "llama3.1:8b")
    summary = f"{counts['PASS']} passed, {counts['FAIL']} failed, {counts['NOT RUN']} not run"
    block = "\n".join([START, f"Last run: {datetime.now():%d %b %Y, %H:%M} · {model} · **{summary}**", "",
                       "| No. | Test question | Expected behavior | Actual agent response | Result |",
                       "|---|---|---|---|---|", *rows, END])
    text = README.read_text(encoding="utf-8")
    README.write_text(re.sub(f"{START}.*?{END}", lambda _: block, text, flags=re.S), encoding="utf-8")
    print(f"\n{summary}. Results written to README.md")
    return 1 if counts["FAIL"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
