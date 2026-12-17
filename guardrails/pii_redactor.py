"""Stage B: PII redaction with `re`. Can be swapped for Microsoft Presidio later."""
import re

EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
PHONE = re.compile(r"(?<![\w.,])(?:(?:\+91|91|0)[- ]?)?[6-9]\d{4}[- ]?\d{5}(?!\w)")
AADHAAR = re.compile(r"(?<![\w.,])\d{4}[- ]\d{4}[- ]\d{4}(?!\w)")
PAN = re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b")
EMPLOYEE_ID = re.compile(r"\bE\d{3,}\b", re.IGNORECASE)


def redact_pii(text: str, *, emails: bool = True, employee_ids: bool = True) -> str:
    if emails:
        text = EMAIL.sub("[EMAIL]", text)
    text = AADHAAR.sub("[AADHAAR]", text)
    text = PHONE.sub("[PHONE]", text)
    text = PAN.sub("[PAN]", text)
    if employee_ids:
        text = EMPLOYEE_ID.sub("[EMPLOYEE_ID]", text)
    return text
