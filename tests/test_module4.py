"""Module 4: end-to-end evaluation of the agent.

    pytest tests/test_module4.py -v          # security + scope cases, no services needed
    pytest tests/test_module4.py -v --live   # all cases, with Ollama + seeded PostgreSQL
"""
import pytest
from agent.graph import CompanyAgent
from evaluation.cases import CASES, run_case


@pytest.fixture(scope="module")
def agent():
    return CompanyAgent()


@pytest.mark.parametrize("case", CASES, ids=lambda c: f"{c.id}: {c.question}")
def test_case(case, agent, request):
    if case.needs and not request.config.getoption("--live"):
        pytest.skip(f"needs {' + '.join(sorted(case.needs))}; run with --live")
    state, passed = run_case(case, agent)
    assert passed, f"expected: {case.expected}\nstatus: {state.status}\ntool: {state.tool_call}\nanswer: {state.answer}"
