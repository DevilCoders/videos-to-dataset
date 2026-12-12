"""Disk-backed, exact threshold comparisons of token shingles for split safety."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import unicodedata
from collections import deque
from pathlib import Path

from .models import Problem

RULE = "nfkc-fold-4gram-j82-min16/v1"
HOLDOUT = "holdout"
MINIMUM = 16
THRESHOLD = 82
WIDTH = 16
MAX_SHINGLES = 131072
MAX_LINE = 8 * 1024**2


def signature(text: str) -> tuple[bytes, set[bytes]]:
    """Compare normalized token sequences, retaining punctuation and token boundaries."""
    exact = hashlib.sha256()
    shingles = set()
    window: deque[bytes] = deque(maxlen=4)
    for match in re.finditer(r"\w+|[^\w\s]", unicodedata.normalize("NFKC", text).casefold()):
        token = match[0].encode()
        # Length framing avoids ambiguous joins even for embedded controls.
        part = len(token).to_bytes(4, "big") + token
        exact.update(part)
        window.append(part)
        if len(window) == 4:
            shingles.add(hashlib.blake2b(b"".join(window), digest_size=WIDTH).digest())
            if len(shingles) > MAX_SHINGLES:
                raise Problem("shingle-limit")
    return exact.digest(), shingles


def unambiguous_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    item = dict(pairs)
    if len(item) != len(pairs):
        raise Problem("duplicate-holdout-key")
    return item


class Index:
    """One temporary index per selection. Never store source strings or benchmark paths."""

    def __init__(self) -> None:
        self.db = sqlite3.connect("")
        self.db.executescript("""
            CREATE TABLE entries(id INTEGER PRIMARY KEY, exact BLOB UNIQUE, owner TEXT,
                                 n INTEGER, grams BLOB);
            CREATE TABLE prefix(gram BLOB, entry INTEGER, PRIMARY KEY(gram,entry)) WITHOUT ROWID;
            CREATE TEMP TABLE query(gram BLOB PRIMARY KEY) WITHOUT ROWID;
        """)
        self.reference: str | None = None

    def __enter__(self) -> Index:
        return self

    def __exit__(self, *args) -> None:
        self.db.close()

    def holdout(self, path: Path | None) -> None:
        if path is None:
            return
        if path.is_symlink() or not path.is_file():
            raise Problem("invalid-holdout")
        sha = hashlib.sha256()
        rows = 0
        with path.open("rb") as stream:
            while raw := stream.readline(MAX_LINE + 1):
                if len(raw) > MAX_LINE:
                    raise Problem("holdout-row-limit")
                sha.update(raw)
                try:
                    obj = json.loads(raw.decode("utf-8"), object_pairs_hook=unambiguous_object)
                    text = obj["text"]
                    if not isinstance(text, str) or not text.strip():
                        raise Problem("invalid-holdout")
                    self.add(text, HOLDOUT)
                except (KeyError, ValueError, TypeError, RecursionError):
                    raise Problem("invalid-holdout") from None
                rows += 1
        if not rows:
            raise Problem("empty-holdout")
        self.reference = sha.hexdigest()

    def add(self, text: str, owner: str) -> set[str]:
        exact, grams = signature(text)
        known = self.db.execute("SELECT owner FROM entries WHERE exact=?", (exact,)).fetchone()
        if known:
            # The first owner is connected to all earlier matches. A normalized copy need
            # only link to that owner, except that direct benchmark hits must stay visible.
            return {known[0]}
        n = len(grams)
        matches: set[str] = set()
        prefix = []
        if n >= MINIMUM:
            # Any match with Jaccard >= t must overlap >= ceil(t*n) tokens in each
            # set. Thus the sorted prefixes of length n-ceil(t*n)+1 must intersect.
            prefix = sorted(grams)[: n * (100 - THRESHOLD) // 100 + 1]
            if owner != HOLDOUT:
                self.db.execute("DELETE FROM query")
                self.db.executemany("INSERT INTO query VALUES(?)", ((x,) for x in prefix))
                candidates = self.db.execute(
                    """SELECT owner,n,grams FROM entries WHERE
                        n*100>=? AND n*?<=? AND id IN (
                          SELECT p.entry FROM query q CROSS JOIN prefix p WHERE p.gram=q.gram
                        )""",
                    (n * THRESHOLD, THRESHOLD, n * 100),
                )
                for other, count, packed in candidates:
                    if other in matches:
                        continue
                    common = sum(
                        packed[i : i + WIDTH] in grams for i in range(0, len(packed), WIDTH)
                    )
                    if common * 100 >= THRESHOLD * (n + count - common):
                        matches.add(other)
        if HOLDOUT in matches:
            # Never let an intermediate candidate hide a direct benchmark hit.
            return matches
        row = self.db.execute(
            "INSERT INTO entries(exact,owner,n,grams) VALUES(?,?,?,?)",
            (exact, owner, n, b"".join(grams) if prefix else b""),
        )
        self.db.executemany("INSERT INTO prefix VALUES(?,?)", ((x, row.lastrowid) for x in prefix))
        return matches
