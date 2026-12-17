"""Tool allowlist, plus validation of what goes into a tool and what comes back.

The model's tool call is treated as untrusted input, and so is the tool's response.
"""
import re

_ID = re.compile(r"E\d{3,6}")


def _employee_id(v):
    return isinstance(v, str) and _ID.fullmatch(v) is not None


def _text(v):
    return isinstance(v, str) and 0 < len(v) <= 2000


def _ticket_id(v):
    return type(v) is int and 0 < v < 2**31


def _days(v):
    return type(v) is int and 0 <= v <= 1000


def _category(v):
    return v in ("HR", "IT")


def _status(v):
    return v in ("open", "in_progress", "resolved", "closed")


# The allowlist: tool -> exact arguments it accepts.
ARGUMENTS = {
    "get_employee_details": {"employee_id": _employee_id},
    "get_leave_balance": {"employee_id": _employee_id},
    "get_employee_department": {"employee_id": _employee_id},
    "get_ticket_status": {"ticket_id": _ticket_id},
    "create_ticket": {"employee_id": _employee_id, "category": _category, "description": _text},
}

# Tool -> exact fields a successful response must contain. Anything else is dropped.
RESPONSES = {
    "get_employee_details": {"employee_id": _employee_id, "name": _text, "department": _text,
                             "designation": _text, "email": _text},
    "get_leave_balance": {"employee_id": _employee_id, "casual_leave": _days, "sick_leave": _days,
                          "earned_leave": _days, "total": _days},
    "get_employee_department": {"employee_id": _employee_id, "department": _text},
    "get_ticket_status": {"ticket_id": _ticket_id, "category": _category, "description": _text,
                          "status": _status, "created": _text},
    "create_ticket": {"ticket_id": _ticket_id, "category": _category, "description": _text, "status": _status},
}


class ToolGuardError(ValueError):
    def __init__(self, message: str, *, denied: bool = False):
        super().__init__(message)
        self.denied = denied


def check_call(name: str, args, signed_in: str, allowed: set[str]) -> dict:
    """Return clean arguments, or raise ToolGuardError. Runs before the MCP call."""
    if name not in ARGUMENTS or name not in allowed:
        raise ToolGuardError("That action isn't available for this request.", denied=True)
    spec = ARGUMENTS[name]
    if not isinstance(args, dict) or set(args) != set(spec):
        raise ToolGuardError("I couldn't build a valid request for that. Please rephrase.")
    clean = dict(args)
    if isinstance(clean.get("employee_id"), str):
        clean["employee_id"] = clean["employee_id"].strip().upper()
    if isinstance(clean.get("category"), str):
        clean["category"] = clean["category"].strip().upper()
    tid = clean.get("ticket_id")
    if isinstance(tid, str) and re.fullmatch(r"\d{1,10}", tid):   # small models often send "1"
        clean["ticket_id"] = int(tid)
    if not all(valid(clean[k]) for k, valid in spec.items()):
        raise ToolGuardError("I couldn't build a valid request for that. Please rephrase.")
    if "employee_id" in clean and clean["employee_id"] != signed_in:
        raise ToolGuardError("Access denied: you can only access your own records.", denied=True)
    return clean


def check_response(name: str, data, signed_in: str, args: dict) -> dict:
    """Return only the expected, well-typed fields, or raise ToolGuardError. Runs after the MCP call."""
    spec = RESPONSES[name]
    if not isinstance(data, dict) or not all(k in data and valid(data[k]) for k, valid in spec.items()):
        raise ToolGuardError("The employee service returned an unexpected response.")
    if "employee_id" in spec and data["employee_id"] != signed_in:
        raise ToolGuardError("Access denied: you can only access your own records.", denied=True)
    if "ticket_id" in args and data["ticket_id"] != args["ticket_id"]:
        raise ToolGuardError("The employee service returned an unexpected response.")
    return {k: data[k] for k in spec}
