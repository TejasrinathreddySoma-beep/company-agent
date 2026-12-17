"""MCP server for employee information.

Security model
- The signed-in employee comes from EMPLOYEE_ID in this process's environment, which the
  application sets when it starts the server. The LLM and the chat text cannot change it.
- Every tool compares the requested employee_id with that identity before touching the
  database. Ticket lookups are additionally scoped to the owner in SQL.
- Only these five fixed operations exist. There is no tool that runs SQL.
"""
import os

from database import connection as db


def _deny(employee_id: str) -> dict | None:
    signed_in = os.environ.get("EMPLOYEE_ID", "").strip().upper()
    if not signed_in:
        return {"error": "No employee is signed in."}
    if str(employee_id).strip().upper() != signed_in:
        return {"error": "Access denied: you can only access your own records."}
    return None


def _me() -> str:
    return os.environ["EMPLOYEE_ID"].strip().upper()


def get_employee_details(employee_id: str) -> dict:
    """Get the signed-in employee's name, department, designation and email."""
    return _deny(employee_id) or db.fetch_employee(_me()) or {"error": "Employee not found."}


def get_leave_balance(employee_id: str) -> dict:
    """Get the signed-in employee's remaining casual, sick and earned leave days."""
    if denied := _deny(employee_id):
        return denied
    row = db.fetch_leave_balance(_me())
    if not row:
        return {"error": "No leave record found."}
    return {**row, "total": row["casual_leave"] + row["sick_leave"] + row["earned_leave"]}


def get_employee_department(employee_id: str) -> dict:
    """Find which department the signed-in employee belongs to."""
    if denied := _deny(employee_id):
        return denied
    row = db.fetch_employee(_me())
    if not row:
        return {"error": "Employee not found."}
    return {"employee_id": row["employee_id"], "department": row["department"]}


def get_ticket_status(ticket_id: int) -> dict:
    """Check the status of one of the signed-in employee's support tickets, by ticket number."""
    if not os.environ.get("EMPLOYEE_ID", "").strip():
        return {"error": "No employee is signed in."}
    missing = {"error": "No ticket with that number was found under your account."}
    if not 0 < ticket_id < 2**31:
        return missing
    # Same message whether it doesn't exist or belongs to someone else.
    return db.fetch_ticket(ticket_id, _me()) or missing


def create_ticket(employee_id: str, category: str, description: str) -> dict:
    """Create a support ticket for the signed-in employee. category must be HR or IT."""
    if denied := _deny(employee_id):
        return denied
    category, description = category.strip().upper(), description.strip()
    if category not in {"HR", "IT"}:
        return {"error": "Category must be HR or IT."}
    if not 5 <= len(description) <= 2000:
        return {"error": "Please describe the problem in 5 to 2000 characters."}
    return db.insert_ticket(_me(), category, description)


TOOLS = [get_employee_details, get_leave_balance, get_employee_department,
         get_ticket_status, create_ticket]


def run() -> None:
    from mcp.server.mcpserver import MCPServer
    server = MCPServer("employee-info")
    for tool in TOOLS:
        server.tool()(tool)
    # stdio when the app launches this as a subprocess; HTTP when it runs as its own service (Docker).
    if os.environ.get("MCP_TRANSPORT", "stdio") == "streamable-http":
        server.run(transport="streamable-http", host=os.environ.get("MCP_HOST", "127.0.0.1"),
                   port=int(os.environ.get("MCP_PORT", "8000")))
    else:
        server.run()


if __name__ == "__main__":
    run()
