import pytest
from agent.router import route_request
from guardrails.domain_check import is_company_request


@pytest.mark.parametrize("question,expected", [
    ("How many leave days does E102 have left?", "employee"),
    ("What is my leave balance?", "employee"),
    ("How many leave days do I have?", "employee"),
    ("Which department am I in?", "employee"),
    ("Show my details", "employee"),
    ("What is the status of ticket 1?", "employee"),
    ("Raise an IT ticket: my monitor is flickering", "employee"),
    ("How many casual leaves can I take annually?", "policy"),
    ("What happens if a laptop is damaged?", "policy"),
    ("How often should passwords change?", "policy"),
])
def test_router(question, expected):
    assert is_company_request(question)
    assert route_request(question) == expected


def test_non_company_request_is_rejected():
    assert not is_company_request("Write a recipe")
