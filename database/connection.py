"""PostgreSQL access for the employee MCP server.

Every query is a fixed string with %s placeholders. Values are passed separately,
and nothing here accepts SQL from the caller.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def get_connection():
    import psycopg
    dsn = os.environ.get("DATABASE_URL")
    if not dsn:
        raise RuntimeError("DATABASE_URL is not configured")
    return psycopg.connect(dsn, connect_timeout=5)


def initialize_database() -> None:
    schema = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")
    with get_connection() as connection:
        connection.execute(schema)


def _one(query: str, params: tuple) -> dict | None:
    from psycopg.rows import dict_row
    with get_connection() as connection, connection.cursor(row_factory=dict_row) as cursor:
        cursor.execute(query, params)
        return cursor.fetchone()


def fetch_employee(employee_id: str) -> dict | None:
    return _one("SELECT employee_id, name, department, designation, email "
                "FROM hr.employees WHERE employee_id = %s", (employee_id,))


def fetch_leave_balance(employee_id: str) -> dict | None:
    return _one("SELECT employee_id, casual_leave, sick_leave, earned_leave "
                "FROM hr.leave_balances WHERE employee_id = %s", (employee_id,))


def fetch_ticket(ticket_id: int, owner_id: str) -> dict | None:
    # Ownership is part of the WHERE clause: someone else's ticket is never read at all.
    return _one("SELECT ticket_id, category, description, status, "
                "to_char(created_at, 'DD Mon YYYY') AS created "
                "FROM hr.support_tickets WHERE ticket_id = %s AND employee_id = %s",
                (ticket_id, owner_id))


def insert_ticket(employee_id: str, category: str, description: str) -> dict:
    return _one("INSERT INTO hr.support_tickets (employee_id, category, description) "
                "VALUES (%s, %s, %s) RETURNING ticket_id, category, description, status",
                (employee_id, category, description))
