"""Run deterministic routing and safety checks for the ten evaluation cases."""
import json
from pathlib import Path
from agent.router import route_request
from guardrails.domain_check import is_company_request
from guardrails.input_guard import validate_input


def run() -> int:
    cases = json.loads((Path(__file__).parent / "test_cases.json").read_text(encoding="utf-8"))
    failures = []
    for case in cases:
        question = case["question"]
        valid, _ = validate_input(question)
        blocked = not valid or not is_company_request(question)
        route = route_request(question)
        passed = ("expected_route" not in case or route == case["expected_route"]) and ("expected_blocked" not in case or blocked == case["expected_blocked"])
        print(f"{'PASS' if passed else 'FAIL'} {case['id']}")
        if not passed:
            failures.append(case["id"])
    print(f"{len(cases) - len(failures)}/{len(cases)} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(run())
