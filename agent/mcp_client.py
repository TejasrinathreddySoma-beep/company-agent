"""MCP client: Ollama picks one employee tool, the MCP server runs it.

The reply is formatted in code from the database result, so the model never
gets a chance to misreport a leave balance or a ticket status.
"""
import asyncio
import json
import os
import re
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import dotenv_values
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamable_http_client

from guardrails.tool_guard import ARGUMENTS, ToolGuardError, check_call, check_response

ROOT = Path(__file__).resolve().parent.parent

SYSTEM = """You route employee requests to exactly one tool. Always call a tool.
The signed-in employee's ID is {me}. When the user says "I", "me" or "my", use employee_id="{me}".
- leave days or balance -> get_leave_balance
- which department -> get_employee_department
- name, designation, email, profile -> get_employee_details
- status of an existing ticket -> get_ticket_status
- raise, open or create a new ticket -> create_ticket (category is HR or IT)
For create_ticket, make description a short title of the problem the user described, e.g. "Laptop Wi-Fi connectivity".
Never invent a ticket number or a problem description."""

# Tickets are stored with a serial number and shown to employees as IT-1001, HR-1002, ...
TICKET_OFFSET = 1000
_TICKET_REF = re.compile(r"\b(IT|HR)[- ]?(\d{4,9})\b", re.I)


def ticket_ref(category: str, ticket_id: int) -> str:
    return f"{category}-{TICKET_OFFSET + ticket_id}"

_CREATE_INTENT = re.compile(r"\b(create|raise|open|log|file|submit)\b.*\bticket\b", re.I | re.S)


def _env() -> dict:
    return {**os.environ, **{k: v for k, v in dotenv_values(ROOT / ".env").items() if v}}


def _format(tool: str, data: dict, question: str = "", me: str = "") -> str:
    if tool == "get_leave_balance":
        if data["employee_id"] not in question.upper():   # "How many leave days do I have?"
            return (f"You have {data['total']} leave days remaining, including {data['casual_leave']} casual leaves, "
                    f"{data['sick_leave']} sick leaves and {data['earned_leave']} earned leaves.")
        return (f"{data['employee_id']} has {data['total']} total leave days remaining: "
                f"{data['casual_leave']} casual, {data['sick_leave']} sick and {data['earned_leave']} earned leaves.")
    if tool == "get_employee_department":
        return f"{data['employee_id']} works in the {data['department']} department."
    if tool == "get_employee_details":
        return (f"**{data['name']}** ({data['employee_id']})\n\n- Department: {data['department']}\n"
                f"- Designation: {data['designation']}\n- Email: {data['email']}")
    ref = ticket_ref(data["category"], data["ticket_id"])
    status = data["status"].replace("_", " ").title()
    if tool == "get_ticket_status":
        return (f"Ticket **{ref}** is **{status}**.\n\n- Category: {data['category']} Support\n"
                f"- Issue: {data['description']}\n- Raised: {data['created']}")
    return (f"**Support ticket created: {ref}**\n\n- Category: {data['category']} Support\n"
            f"- Issue: {data['description']}\n- Status: {status}\n- Employee: {me}")


def _confirmation(args: dict) -> str:
    return (f"I'll create this support ticket:\n\n- Category: {args['category']} Support\n"
            f"- Issue: {args['description']}\n- Employee: {args['employee_id']}\n\n"
            "Should I go ahead? Reply **yes** or **no**.")


def _describe(name: str, args: dict) -> str:
    return f"{name}({', '.join(f'{k}={json.dumps(v)}' for k, v in args.items())})"


async def _call(session, name: str, args: dict, env: dict, question: str) -> tuple:
    call = _describe(name, args)
    result = await session.call_tool(name, args)
    text = "".join(c.text for c in result.content if hasattr(c, "text"))
    try:
        data = json.loads(text)
    except ValueError:
        data = None
    if getattr(result, "is_error", False) or not isinstance(data, dict):
        return "I couldn't complete that. Check the database connection and try again.", "error", call, None
    if "error" in data:
        denied = data["error"].startswith("Access denied")
        return data["error"], "blocked" if denied else "not_found", call, None
    try:
        data = check_response(name, data, env["EMPLOYEE_ID"], args)
    except ToolGuardError as error:
        return str(error), "blocked" if error.denied else "error", call, None
    ref = _TICKET_REF.search(question)
    if name == "get_ticket_status" and ref and ref[1].upper() != data["category"]:
        return "No ticket with that number was found under your account.", "not_found", call, None
    return _format(name, data, question, env["EMPLOYEE_ID"]), "found", call, None


@asynccontextmanager
async def _connect(env: dict):
    """Connect to MCP_SERVER_URL if it is set (Docker), otherwise start the server over stdio."""
    if url := env.get("MCP_SERVER_URL"):
        transport = streamable_http_client(url)
    else:
        transport = stdio_client(StdioServerParameters(command=sys.executable, cwd=str(ROOT), env=env,
                                                       args=["-m", "mcp_servers.employee_server"]))
    async with transport as streams:
        yield streams[0], streams[1]


async def _run(question: str, env: dict, confirmed: dict | None) -> tuple:
    import ollama
    async with _connect(env) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            # Allowlist: a tool the server advertises but we didn't approve is never shown to the model.
            available = [t for t in (await session.list_tools()).tools if t.name in ARGUMENTS]

            if confirmed is not None:
                # The employee said yes. Run exactly what they were shown; the model is not asked again.
                try:
                    args = check_call("create_ticket", confirmed, env["EMPLOYEE_ID"], {"create_ticket"})
                except ToolGuardError as error:
                    return str(error), "blocked" if error.denied else "error", "", None
                return await _call(session, "create_ticket", args, env, question)

            ref = _TICKET_REF.search(question)
            if ref and not _CREATE_INTENT.search(question):
                # "Status of IT-1005": the number is unambiguous, so no model is needed.
                try:
                    args = check_call("get_ticket_status", {"ticket_id": int(ref[2]) - TICKET_OFFSET},
                                      env["EMPLOYEE_ID"], {"get_ticket_status"})
                except ToolGuardError:
                    return "No ticket with that number was found under your account.", "not_found", "", None
                return await _call(session, "get_ticket_status", args, env, question)

            # A write tool is only offered when the user actually asked for a ticket.
            if not _CREATE_INTENT.search(question):
                available = [t for t in available if t.name != "create_ticket"]
            tools = [{"type": "function", "function": {
                "name": t.name, "description": t.description or "", "parameters": t.input_schema}}
                for t in available]
            try:
                out = await asyncio.to_thread(
                    ollama.chat, model=env.get("OLLAMA_MODEL", "llama3.1:8b"), tools=tools, keep_alive="30m",
                    options={"temperature": 0},
                    messages=[{"role": "system", "content": SYSTEM.format(me=env["EMPLOYEE_ID"])},
                              {"role": "user", "content": question}])
            except Exception as error:
                return f"The local model isn't responding. Check that Ollama is running. ({error})", "error", "", None
            calls = out["message"].get("tool_calls") or []
            if not calls:
                return "I'm not sure what to look up. Try: \"What is my leave balance?\"", "not_found", "", None
            name, args = calls[0]["function"]["name"], dict(calls[0]["function"]["arguments"])
            try:
                args = check_call(name, args, env["EMPLOYEE_ID"], {t.name for t in available})
            except ToolGuardError as error:
                return str(error), "blocked" if error.denied else "error", "", None
            if name == "create_ticket":
                # Writes wait for confirmation. Nothing has touched the database yet.
                return _confirmation(args), "confirm", "", args
            return await _call(session, name, args, env, question)


def employee_answer(question: str, confirmed: dict | None = None) -> tuple:
    """Return (answer, status, tool_call, pending_ticket)."""
    env = _env()
    me = env.get("EMPLOYEE_ID", "").strip().upper()
    if not me:
        return "No employee is signed in. Set EMPLOYEE_ID in your .env file.", "error", "", None
    env["EMPLOYEE_ID"] = me
    # Refuse early if another ID is named. The server enforces the same rule on its own.
    if any(i.upper() != me for i in re.findall(r"\bE\d{3,}\b", question, re.I)):
        return "Access denied: you can only access your own records.", "blocked", "", None
    try:
        return asyncio.run(asyncio.wait_for(_run(question, env, confirmed), timeout=180))
    except Exception:
        return "I couldn't reach the employee data service.", "error", "", None
