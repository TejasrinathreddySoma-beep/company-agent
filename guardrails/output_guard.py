"""Checks on everything that leaves the agent."""
import re
from .pii_redactor import redact_pii

_MD_IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
_MD_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
_URL = re.compile(r"https?://\S+", re.IGNORECASE)
_HTML = re.compile(r"</?[a-zA-Z][^>]*>")


def strip_active_content(text: str) -> str:
    """Remove images, links and HTML. A rendered image URL can leak data to another server."""
    text = _MD_IMAGE.sub("", text)
    text = _MD_LINK.sub(r"\1", text)
    text = _URL.sub("[link removed]", text)
    return _HTML.sub("", text)


def sanitize_output(text: str, *, emails: bool = True, employee_ids: bool = True) -> str:
    return redact_pii(strip_active_content(text), emails=emails, employee_ids=employee_ids).strip()


def _numbers(text: str) -> set[str]:
    return set(re.findall(r"\d+", re.sub(r"(?<=\d),(?=\d)", "", text)))


def sources_support(answer: str, evidence: list[dict]) -> bool:
    """Every number in the answer must appear in the cited excerpt. Not a full fact checker."""
    if not evidence:
        return False
    allowed = _numbers(" ".join(f"{e['source']} {e['section']} {e['text']}" for e in evidence))
    return _numbers(answer) <= allowed
