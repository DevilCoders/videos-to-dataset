"""Conservative, reversible triage. No automatic release decisions."""

import re
from dataclasses import dataclass

from .models import Observation

SENSITIVE = re.compile(
    r"(?i)-----BEGIN [^-\n]*PRIVATE KEY|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|"
    r"\b(?:password|passwd|secret|api[ _-]?key|access[ _-]?token|token|authorization|set-cookie|cookie|private[ _-]?key)"
    r"""["']?\s*[:=]\s*\S|\bbearer\s+\S+|\b(?:gh[pousr]_|sk-|github_pat_)[\w-]{12,}|"""
    r"[^\s@]{1,128}@[^\s@]{1,128}\.\w{2,}|://[^/\s:]+:[^/\s]+@|"
    r"\b(?:\d{1,3}\.){3}\d{1,3}\b"
)
RESTRICTED = re.compile(
    r"(?i)\b(?:ransomware|shellcode|credential stuffing|password spraying|reverse shell|"
    r"exploit payload|malware evasion|keylogger|credential dumping)\b"
)
PROMO = re.compile(
    r"(?i)^[ \t]*(?:(?:please |don't forget to )?(?:like (?:and|&) )?subscribe"
    r"(?: now| to (?:my|our|the|this) channel)?|"
    r"(?:this (?:video|episode|lesson) is )?sponsored by [\w .&-]{1,60}|"
    r"follow me on (?:twitter|instagram|youtube)|thanks for watching|hit the bell)[!. \t]*$"
)
STRUCTURES = {
    "code": r"(?m)^[ \t]*(?:def |class |function |import |#include |const |fn )\w+",
    "terminal": r"(?m)^(?:\$ |>>> |PS [^>\n]{1,100}> )",
    "math": r"\\(?:frac|sum|int|sqrt)\b|[∫∑√≈⇒]",
    "log": r"(?m)^\[?\d{4}-\d\d-\d\d[T ]\d\d:|\b(?:ERROR|WARN|INFO|DEBUG)\b",
    "security": r"\b(?:CVE-\d{4}-\d{4,}|CWE-\d+|firewall|cryptography|incident response)\b",
    "protocol": r"(?m)^HTTP/\d|^Content-Type:",
    "hex": r"(?m)^[0-9a-f]{4,16}:?\s+(?:[0-9a-f]{2} ){3,}",
    "table": r"(?m)^\|.+\|.+\|",
}


def blockers(text: str) -> list[str]:
    reasons = []
    if SENSITIVE.search(text):
        reasons.append("sensitive")
    if RESTRICTED.search(text):
        reasons.append("restricted")
    if re.search(r"[\x00-\x08\x0b\x0e-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]", text):
        reasons.append("unsafe-control")
    return reasons


@dataclass(frozen=True)
class Decision:
    clean: str
    labels: list[str]
    reasons: list[str]
    state: str
    quality: int


def assess(item: Observation) -> Decision:
    raw = item.raw
    normalized = raw.replace("\r\n", "\n").replace("\r", "\n")
    labels = sorted(
        {item.kind}
        | {k for k, pattern in STRUCTURES.items() if re.search(pattern, normalized, re.IGNORECASE)}
    )
    clean = normalized if item.kind in ("code", "table", "notebook") else normalized.strip("\n")
    hard = blockers(raw)
    reasons = list(item.issues)
    if not clean.strip():
        reasons.append("no-text")
        hard.append("no-payload")
    if "\ufffd" in raw:
        reasons.append("encoding")
    if item.confidence is not None and item.confidence < 0.80:
        reasons.append("uncertain-ocr")
    if item.method == "ocr":
        reasons.append("verify-ocr")
    promo = False
    if (
        item.kind in ("text", "subtitle", "slide", "page", "image", "speech")
        and not set(labels).intersection({"code", "table", "terminal", "hex", "log"})
        and "```" not in clean
        and "~~~" not in clean
    ):
        lines = clean.split("\n")
        start, end = 0, len(lines)
        while start < end and PROMO.fullmatch(lines[start]):
            start += 1
        while end > start and PROMO.fullmatch(lines[end - 1]):
            end -= 1
        if start == end:
            promo = True
            reasons.append("promotion")
        elif start or end < len(lines):
            candidate = "\n".join(lines[start:end]).strip("\n")
            if candidate.strip():
                clean = candidate
                reasons.append("promotion-edges")
    score = round(100 * (item.confidence if item.confidence is not None else 1))
    score = max(0, score - 10 * len(reasons))
    state = "blocked" if hard else "rejected" if promo else "pending"
    return Decision(clean, labels, reasons + hard, state, 0 if hard else score)
