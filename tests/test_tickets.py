"""Module 6: ticket confirmation flow."""
from unittest.mock import MagicMock

import pytest
from agent import mcp_client
from agent.graph import CompanyAgent
from agent.router import route_request

PENDING = {"employee_id": "E102", "category": "IT", "description": "Laptop Wi-Fi connectivity"}


@pytest.fixture
def execute(monkeypatch):
    mock = MagicMock(return_value=("Support ticket created: IT-1005", "found", "create_ticket(...)", None))
    monkeypatch.setattr(mcp_client, "employee_answer", mock)
    return mock


@pytest.mark.parametrize("reply", ["yes", "Yes.", " YES, please! ", "Go ahead.", "confirm", "Okay."])
def test_yes_creates_exactly_what_was_shown(execute, reply):
    state = CompanyAgent().answer(reply, pending=PENDING)
    execute.assert_called_once_with("", confirmed=PENDING)
    assert "IT-1005" in state.answer and state.pending is None


@pytest.mark.parametrize("reply", ["no", "No.", "cancel", "No, thanks."])
def test_no_creates_nothing(execute, reply):
    state = CompanyAgent().answer(reply, pending=PENDING)
    execute.assert_not_called()
    assert "didn't create" in state.answer


@pytest.mark.parametrize("reply", ["yes but what is the capital of France", "what is the capital of France", "not sure"])
def test_anything_else_is_not_a_confirmation(execute, reply):
    CompanyAgent().answer(reply, pending=PENDING)
    execute.assert_not_called()


def test_yes_with_nothing_pending_creates_nothing(execute):
    assert CompanyAgent().answer("yes").blocked
    execute.assert_not_called()


@pytest.mark.parametrize("text", [
    "My laptop is not connecting to Wi-Fi. Please create an IT ticket.",
    "What is the status of IT-1005?",
    "status of ticket IT 1005",
])
def test_ticket_requests_go_to_mcp(text):
    assert route_request(text) == "employee"


def test_result_card():
    data = {"ticket_id": 1, "category": "IT", "description": "Laptop Wi-Fi connectivity", "status": "open"}
    assert mcp_client._format("create_ticket", data, me="E102") == (
        "**Support ticket created: IT-1001**\n\n- Category: IT Support\n"
        "- Issue: Laptop Wi-Fi connectivity\n- Status: Open\n- Employee: E102")
