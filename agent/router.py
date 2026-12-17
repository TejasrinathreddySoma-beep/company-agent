"""Route incoming requests: employee data (MCP) or policy documents (RAG)."""
import re

_EMPLOYEE = re.compile("|".join((
    r"\bE\d{3,}\b",
    r"\b(create|raise|open|log|file|submit)\b.*\bticket\b",
    r"\bticket\s*(#|no\.?|number)?\s*\d+",
    r"\bstatus of\b.*\bticket\b",
    r"\b(IT|HR)[- ]?\d{4,}\b",
    r"\bmy (leave balance|department|designation|role|profile|details|employee)",
    r"\bwhich department am i\b",
    r"\bwhat('s| is) my email\b",
    r"\bhow many .*\b(leaves?|leave days)\b.*\b(do i have|left|remaining|have i got)\b",
)), re.IGNORECASE | re.DOTALL)


def route_request(text: str) -> str:
    return "employee" if _EMPLOYEE.search(text) else "policy"
