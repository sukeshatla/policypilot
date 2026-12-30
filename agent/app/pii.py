"""Defense-in-depth PII patterns. The backend masks first; the agent checks and scrubs again."""
import re

PATTERNS = {
    "SSN": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "PHONE": re.compile(r"(?<!\d)\(?\d{3}\)?[-. ]\d{3}[-. ]\d{4}(?!\d)"),
    "EMAIL": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
    "DATE": re.compile(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b|\b\d{4}-\d{2}-\d{2}\b"),
    "MEMBER_ID": re.compile(r"\bMBR-\d+\b"),
}


def find_pii(text: str) -> list[str]:
    return [name for name, pat in PATTERNS.items() if pat.search(text or "")]


def scrub(text: str) -> str:
    out = text or ""
    for name, pat in PATTERNS.items():
        out = pat.sub(f"[{name}]", out)
    return out
