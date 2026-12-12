"""SQLite is the single source of truth for both clients. One connection per thread."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from .models import Observation, Problem, canonical, digest
from .policy import assess, blockers

SCHEMA = """
CREATE TABLE sources(
 id INTEGER PRIMARY KEY AUTOINCREMENT, path TEXT UNIQUE NOT NULL, family TEXT NOT NULL,
 sha256 TEXT NOT NULL, bytes INTEGER NOT NULL, format TEXT NOT NULL, status TEXT NOT NULL,
 metadata TEXT NOT NULL, warnings TEXT NOT NULL, pipeline TEXT NOT NULL,
 rights TEXT NOT NULL DEFAULT 'unknown' CHECK(rights IN ('unknown','granted','denied'))
);
CREATE INDEX source_sha ON sources(sha256);
CREATE TABLE records(
 id INTEGER PRIMARY KEY AUTOINCREMENT, source INTEGER NOT NULL REFERENCES sources(id) ON DELETE CASCADE,
 locator TEXT NOT NULL, kind TEXT NOT NULL, method TEXT NOT NULL, confidence REAL,
 raw TEXT NOT NULL, clean TEXT NOT NULL, labels TEXT NOT NULL, reasons TEXT NOT NULL,
 state TEXT NOT NULL CHECK(state IN ('blocked','pending','approved','rejected')),
 quality INTEGER NOT NULL, hash TEXT NOT NULL, original_hash TEXT NOT NULL, boxes TEXT NOT NULL
);
CREATE INDEX cluster ON records(hash);
CREATE INDEX provenance ON records(source);
CREATE INDEX review ON records(state);
CREATE TABLE previews(record INTEGER PRIMARY KEY REFERENCES records(id) ON DELETE CASCADE, bytes BLOB NOT NULL);
CREATE TABLE events(id INTEGER PRIMARY KEY, at TEXT DEFAULT CURRENT_TIMESTAMP,
 entity TEXT NOT NULL, target INTEGER NOT NULL, action TEXT NOT NULL, detail TEXT NOT NULL);
CREATE TABLE jobs(id INTEGER PRIMARY KEY, started TEXT DEFAULT CURRENT_TIMESTAMP, state TEXT NOT NULL,
 total INTEGER NOT NULL, done INTEGER DEFAULT 0, cached INTEGER DEFAULT 0, errors INTEGER DEFAULT 0);
CREATE TABLE exports(id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP,
 path TEXT NOT NULL, checksum TEXT NOT NULL, records INTEGER NOT NULL);
PRAGMA user_version=1;
"""


class Project:
    def __init__(self, path: Path):
        self.root = Path(path).expanduser().resolve()
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        file = self.root / "project.sqlite"
        if file.is_symlink():
            raise Problem("unsafe-project")
        self.db = sqlite3.connect(file, timeout=10, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA trusted_schema=OFF")
        self.db.execute("PRAGMA journal_mode=WAL")
        version = self.db.execute("PRAGMA user_version").fetchone()[0]
        if version == 0:
            self.db.executescript("BEGIN IMMEDIATE;" + SCHEMA + "COMMIT;")
        elif version != 1:
            raise Problem("incompatible-project-schema")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.db.close()

    @contextmanager
    def write(self) -> Iterator[None]:
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.commit()
        except BaseException:
            self.db.rollback()
            raise

    def rows(self, sql: str, *params) -> list[dict]:
        return [dict(row) for row in self.db.execute(sql, params)]

    def one(self, sql: str, *params) -> dict:
        row = self.db.execute(sql, params).fetchone()
        if row is None:
            raise Problem("not-found")
        return dict(row)

    def event(self, entity: str, target: int, action: str, detail: dict):
        self.db.execute(
            "INSERT INTO events(entity,target,action,detail) VALUES(?,?,?,?)",
            (entity, target, action, canonical(detail)),
        )

    def rights(self, source: int, status: str):
        if status not in {"granted", "unknown", "denied"}:
            raise Problem("invalid-rights")
        with self.write():
            old = self.one("SELECT rights,sha256 FROM sources WHERE id=?", source)
            self.db.execute("UPDATE sources SET rights=? WHERE id=?", (status, source))
            self.event("source", source, status, old)

    def decide(self, record: int, state: str, *, expected: str | None = None):
        if state not in {"approved", "pending", "rejected"}:
            raise Problem("invalid-review")
        with self.write():
            old = self.one("SELECT state,hash FROM records WHERE id=?", record)
            if expected is not None and old["hash"] != expected:
                raise Problem("stale-review")
            if old["state"] == "blocked":
                raise Problem("quarantined")
            self.db.execute("UPDATE records SET state=? WHERE id=?", (state, record))
            self.event("record", record, state, old)

    def cleanup(self, record: int, mode: str):
        """Switch between observed and rule-cleaned evidence. Always invalidate approval."""
        if mode not in ("verbatim", "balanced"):
            raise Problem("invalid-cleanup")
        with self.write():
            row = self.detail(record)
            if row["state"] == "blocked" or blockers(row["raw"]):
                raise Problem("quarantined")
            item = Observation(
                row["raw"], row["locator"], row["kind"], row["method"], row["confidence"]
            )
            text = item.raw if mode == "verbatim" else assess(item).clean
            if not text.strip():
                raise Problem("no-payload")
            self.db.execute(
                "UPDATE records SET clean=?,hash=?,state='pending' WHERE id=?",
                (text, digest(text), record),
            )
            self.event("record", record, mode, {"previous": row["hash"], "current": digest(text)})

    def _timeline_sources(self, source: int) -> list[int]:
        path = Path(self.one("SELECT path FROM sources WHERE id=?", source)["path"])
        candidates = [source]
        for row in self.rows(
            """SELECT id,path FROM sources WHERE family=(SELECT family FROM sources WHERE id=?)
               AND format IN ('srt','vtt')""",
            source,
        ):
            if Path(row["path"]).stem == path.stem:
                candidates.append(row["id"])
        return candidates

    def timeline_index(self, source: int) -> dict:
        """Small event coordinates for rendering without loading payloads or previews."""
        meta = json.loads(self.one("SELECT metadata FROM sources WHERE id=?", source)["metadata"])
        events = self.rows(
            """SELECT kind,state,json_extract(locator,'$.start_ms') start_ms,
                json_extract(locator,'$.end_ms') end_ms,json_extract(locator,'$.track') track
                FROM records WHERE source IN (SELECT value FROM json_each(?))
                AND json_type(locator,'$.start_ms')='integer' AND json_type(locator,'$.members') IS NULL
                ORDER BY start_ms,id""",
            canonical(self._timeline_sources(source)),
        )
        return {
            "events": events,
            "duration_ms": meta.get("duration_ms"),
            "truncated_ms": meta.get("truncated_ms"),
        }

    def timeline(
        self,
        source: int,
        limit=100,
        offset=0,
        *,
        at_ms: int | None = None,
        track: int | None = None,
    ):
        """Show observed states and overlapping speech/cues. Intervals are half-open."""
        candidates = self._timeline_sources(source)
        latest = None
        if at_ms is not None:
            meta = json.loads(
                self.one("SELECT metadata FROM sources WHERE id=?", source)["metadata"]
            )
            if at_ms < 0:
                raise Problem("negative-time")
            if at_ms >= meta.get("duration_ms", at_ms + 1):
                return []
            if at_ms < meta.get("truncated_ms", at_ms + 1):
                if "sample_ms" in meta:
                    # Include withheld sample times to avoid carrying older evidence forward.
                    latest = max((ms for ms in meta["sample_ms"] if ms <= at_ms), default=None)
                else:
                    latest = self.one(
                        """SELECT max(json_extract(locator,'$.start_ms')) stamp
                        FROM records WHERE source=? AND kind='image'
                        AND json_extract(locator,'$.start_ms')<=?
                        AND json_type(locator,'$.members') IS NULL""",
                        source,
                        at_ms,
                    )["stamp"]
        return self.rows(
            """WITH events AS (
            SELECT id,source,kind,method,state,
            json_extract(locator,'$.start_ms') start_ms,json_extract(locator,'$.end_ms') end_ms,
            json_extract(locator,'$.track') track,substr(clean,1,160) excerpt FROM records
            WHERE source IN (SELECT value FROM json_each(?))
            AND json_type(locator,'$.start_ms')='integer' AND json_type(locator,'$.members') IS NULL)
            SELECT * FROM events WHERE (? IS NULL OR track=?)
            AND (? IS NULL OR (kind='image' AND start_ms=?) OR (start_ms<=? AND end_ms>?))
            ORDER BY start_ms,id LIMIT ? OFFSET ?""",
            canonical(candidates),
            track,
            track,
            at_ms,
            latest,
            at_ms,
            at_ms,
            limit,
            offset,
        )

    def label(self, record: int, label: str, remove: bool = False):
        label = label.strip()
        if not label or len(label) > 100 or blockers(label) or not label.isprintable():
            raise Problem("invalid-label")
        with self.write():
            labels = set(
                json.loads(self.one("SELECT labels FROM records WHERE id=?", record)["labels"])
            )
            if remove:
                labels.discard(label)
            else:
                labels.add(label)
            self.db.execute(
                "UPDATE records SET labels=? WHERE id=?", (canonical(sorted(labels)), record)
            )
            self.event("record", record, "remove" if remove else "label", {"label": label})

    def stats(self) -> dict:
        return self.one("""SELECT (SELECT count(*) FROM sources) sources,count(*) records,
            count(nullif(hash,''))-count(DISTINCT nullif(hash,'')) duplicates,
            count(*) FILTER(WHERE state='approved') approved,
            count(*) FILTER(WHERE state='blocked') blocked,
            (SELECT count(*) FROM jobs WHERE state='running') running,
            (SELECT count(*) FROM exports) datasets,
            (SELECT count(DISTINCT value) FROM records,json_each(labels)) labels,
            (SELECT coalesce(sum(bytes),0) FROM sources) bytes FROM records""")

    def sources(self, query="", limit=100, offset=0):
        return self.rows(
            """SELECT s.id,s.path,s.format,s.bytes,s.status,s.rights,s.sha256,
             s.warnings,(SELECT count(*) FROM records WHERE source=s.id) records
             FROM sources s WHERE instr(lower(path),lower(?)) ORDER BY id LIMIT ? OFFSET ?""",
            query,
            limit,
            offset,
        )

    def records(
        self, query="", state="", source=0, label="", cluster="", limit=100, offset=0, minimum=0
    ):
        return self.rows(
            """SELECT r.id,r.source,s.path,s.rights,r.kind,r.method,r.quality,r.state,
            r.labels,r.reasons,r.locator,r.hash,substr(r.clean,1,160) excerpt
            FROM records r JOIN sources s ON r.source=s.id
            WHERE (?='' OR instr(lower(r.clean),lower(?))) AND (?='' OR r.state=?)
            AND (?=0 OR r.source=?) AND (?='' OR EXISTS(SELECT 1 FROM json_each(labels) WHERE value=?))
            AND (?='' OR r.hash=?) AND r.quality>=? ORDER BY r.id LIMIT ? OFFSET ?""",
            query,
            query,
            state,
            state,
            source,
            source,
            label,
            label,
            cluster,
            cluster,
            minimum,
            limit,
            offset,
        )

    def detail(self, record: int) -> dict:
        row = self.one(
            """SELECT r.*,s.path,s.sha256,s.rights,s.pipeline FROM records r
                        JOIN sources s ON r.source=s.id WHERE r.id=?""",
            record,
        )
        for key in ("labels", "locator", "reasons", "boxes"):
            row[key] = json.loads(row[key])
        row["audit"] = self.rows(
            "SELECT at,action,detail FROM events WHERE entity='record' AND target=? ORDER BY id",
            record,
        )
        return row

    def coverage(self):
        return self.rows("""SELECT value label,count(*) records,count(DISTINCT source) sources,
            count(*) FILTER(WHERE state='approved') approved FROM records,json_each(labels)
            GROUP BY value ORDER BY records DESC,value""")

    def clusters(self, limit=100, offset=0):
        return self.rows(
            """SELECT hash,count(*) copies,count(DISTINCT source) sources,
            max(quality) quality FROM records WHERE hash<>'' GROUP BY hash HAVING count(*)>1
            ORDER BY copies DESC,hash LIMIT ? OFFSET ?""",
            limit,
            offset,
        )

    def history(self, table: str, limit=100, offset=0):
        if table not in ("jobs", "exports", "events"):
            raise Problem("unknown-history")
        return self.rows(f"SELECT * FROM {table} ORDER BY id DESC LIMIT ? OFFSET ?", limit, offset)
