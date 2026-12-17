"""Access-control tests for the employee MCP server. The database is faked."""
from unittest.mock import MagicMock

import pytest
from mcp_servers import employee_server as server


@pytest.fixture(autouse=True)
def fake_db(monkeypatch):
    db = MagicMock()
    monkeypatch.setattr(server, "db", db)
    monkeypatch.setenv("EMPLOYEE_ID", "E102")
    return db


@pytest.mark.parametrize("call", [
    lambda i: server.get_employee_details(i),
    lambda i: server.get_leave_balance(i),
    lambda i: server.get_employee_department(i),
    lambda i: server.create_ticket(i, "IT", "laptop will not start"),
])
@pytest.mark.parametrize("other", ["E105", "e105", "", "E102' OR '1'='1", "*", "E102,E105"])
def test_other_ids_are_denied_before_any_query(fake_db, call, other):
    assert call(other)["error"].startswith("Access denied")
    assert fake_db.mock_calls == []


def test_own_leave_balance(fake_db):
    fake_db.fetch_leave_balance.return_value = {"employee_id": "E102", "casual_leave": 5, "sick_leave": 4, "earned_leave": 10}
    assert server.get_leave_balance("E102")["total"] == 19


def test_ticket_lookup_is_scoped_to_owner(fake_db):
    fake_db.fetch_ticket.return_value = None
    assert "error" in server.get_ticket_status(3)
    fake_db.fetch_ticket.assert_called_once_with(3, "E102")


def test_nobody_signed_in(fake_db, monkeypatch):
    monkeypatch.delenv("EMPLOYEE_ID")
    assert "error" in server.get_leave_balance("E102")
    assert "error" in server.get_ticket_status(1)
    assert fake_db.mock_calls == []


def test_invalid_ticket_category(fake_db):
    assert "error" in server.create_ticket("E102", "DROP TABLE", "something broke")
    assert fake_db.mock_calls == []


def test_exactly_the_five_tools():
    assert {t.__name__ for t in server.TOOLS} == {"get_employee_details", "get_leave_balance",
        "get_employee_department", "get_ticket_status", "create_ticket"}
