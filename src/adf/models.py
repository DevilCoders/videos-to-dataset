"""Wire contract used by isolated adapters. Raw observations never contain model suggestions."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any

PIPELINE = "adf/1"
MAX_INPUT = 8 * 1024**3
MAX_TEXT = 16 * 1024**2
MAX_RECORDS = 20_000
MAX_RESULT = 48 * 1024**2


def canonical(obj: object) -> str:
    return json.dumps(
        obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    )


def digest(value: str | bytes) -> str:
    return hashlib.sha256(value.encode() if isinstance(value, str) else value).hexdigest()


class Problem(Exception):
    """Fixed, safe reason code. Never forward a parser exception or input to logs."""


@dataclass
class Observation:
    raw: str
    where: dict[str, Any]
    kind: str = "text"
    method: str = "native"
    confidence: float | None = None
    preview: str = ""
    boxes: list[list[int]] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)


@dataclass
class Extraction:
    format: str
    records: list[Observation] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)

    def add(self, item: Observation) -> None:
        if len(self.records) >= MAX_RECORDS or len(item.raw) > 1024**2:
            raise Problem("record-limit")
        self.records.append(item)
