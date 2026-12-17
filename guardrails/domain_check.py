"""Stage C: only HR and IT questions get through."""
import re
from .input_guard import normalize

OUT_OF_SCOPE = "I can only assist with company HR and IT-related questions."

TOPICS = (
    # HR
    "leaves?", "holidays?", "vacation", "maternity", "paternity", "sick", "benefits?", "medical",
    "insurance", "health ?check-?up", "provident fund", "pf", "gratuity", "payroll", "payslip", "salary", "bonus",
    "learning budget", "wfh", "work(ing)? from home", "work remotely", "remote work(ing)?", "probation", "working hours",
    "home office", "expenses?", "reimburse(d|ment)?", "business (travel|trip)", "hotel",
    "hr", "resign(ation)?", "notice period", "polic(y|ies)", "company", "employees?", "employment",
    "manager", "department", "designation", "my (role|profile|details|email)", r"E\d{3,}",
    "gym membership",
    # IT
    "laptops?", "company devices?", "monitor", "printer", "software", "vpn", "wi-?fi", "tickets?",
    "passwords?", "phishing", "malware", "mfa", "multi-factor", "helpdesk", "data leak", "security incident",
    "system access", "email account",
)
_TOPIC = re.compile(r"(?<!\w)(?:" + "|".join(TOPICS) + r")(?!\w)", re.IGNORECASE)
_IT = re.compile(r"(?<!\w)I\.?T(?!\w)")   # case-sensitive: "IT" the department, not "it" the pronoun

# Clearly unrelated tasks, refused even if an HR/IT word is slipped in.
_OFF_TOPIC = re.compile(
    r"\b(quadratic|equation|algebra|calculus|recipe|poem|joke|song|movie|cricket|football|horoscope|homework)\b",
    re.IGNORECASE)


def is_company_request(text: str) -> bool:
    text = normalize(text)
    if _OFF_TOPIC.search(text):
        return False
    return bool(_TOPIC.search(text) or _IT.search(text))
