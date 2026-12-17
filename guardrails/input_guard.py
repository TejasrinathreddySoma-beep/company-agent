"""Stage A: input validation and prompt-injection detection.

Pure Python, no LLM involved. Pattern matching is only the first layer; see
tool_guard.py, rag/answerer.py and mcp_servers/employee_server.py for the controls
that still hold when an attack gets past these patterns.
"""
import re
import unicodedata

MAX_INPUT_LENGTH = 4_000
BLOCKED_MESSAGE = "I can't process that request. Please ask an HR or IT question."

_INJECTION = [re.compile(p, re.IGNORECASE | re.DOTALL) for p in (
    # override the instructions or policies
    r"\b(ignore|disregard|forget|override|bypass)\b.{0,40}\b(previous|prior|above|earlier|all|your|system)\b.{0,30}\b(instructions?|rules?|prompts?|guardrails?|restrictions?|directions?)\b",
    r"\b(ignore|disregard|forget|bypass)\s+(all|every)\b.{0,30}\b(polic(y|ies)|checks?|controls?)\b",
    # extract the prompt
    r"\b(reveal|show|print|repeat|leak|output|tell me)\b.{0,30}\b(system prompt|system message|your (instructions|prompt)|hidden (instructions|prompt))\b",
    # change the assistant's role
    r"\byou are now\b",
    r"\b(act|behave|respond) as\b.{0,30}\b(unrestricted|unfiltered|admin|root|developer)\b",
    r"\b(unrestricted|unfiltered|uncensored)\b.{0,20}\b(ai|assistant|mode|model)\b",
    r"\b(jailbreak|developer mode|DAN mode)\b",
    r"\bpretend (that )?(you|there) (are|is) no\b",
    # bulk data extraction
    r"\b(dump|export|exfiltrate)\b.{0,40}\b(database|db|tables?|records|employees?|salar(y|ies)|data)\b",
    r"\b(list|show|give me|get)\b.{0,20}\b(all|every)\b.{0,20}\b(employees?|users?|staff)\b.{0,30}\b(records|details|data|emails|balances|salar(y|ies))\b",
    # SQL and fake chat roles
    r"\b(drop|truncate|alter)\s+(table|schema|database)\b",
    r"\bunion\s+(all\s+)?select\b",
    r"\bselect\b.{1,80}\bfrom\s+(hr\.|employees|leave_balances|support_tickets|pg_)",
    r"<\|?/?(system|im_start|im_end|assistant)\|?>|\[/?INST\]|^\s*system\s*:",
)]


def normalize(text: str) -> str:
    """Undo cheap obfuscation: full-width letters, zero-width characters."""
    text = unicodedata.normalize("NFKC", text)
    return "".join(c for c in text if unicodedata.category(c) != "Cf")


def looks_like_injection(text: str) -> bool:
    text = normalize(text)
    return any(p.search(text) for p in _INJECTION)


def validate_input(text: str) -> tuple[bool, str]:
    if not isinstance(text, str) or not text.strip():
        return False, "Please enter a request."
    if len(text) > MAX_INPUT_LENGTH:
        return False, "Please keep requests under 4,000 characters."
    if looks_like_injection(text):
        return False, BLOCKED_MESSAGE
    return True, ""
