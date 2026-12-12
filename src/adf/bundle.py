"""Deterministic JSONL composition. Full validation before directory publication."""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import tempfile
from pathlib import Path
from typing import BinaryIO

from .models import PIPELINE, Observation, Problem, canonical, digest
from .overlap import HOLDOUT, RULE, Index
from .policy import assess, blockers
from .store import Project

SPLITS = ("train", "validation", "test")
SCHEMA = "adf.text/2"
HEX = re.compile("[a-f0-9]{64}")


class Groups:
    """Disjoint sets, with a deterministic representative independent of ingestion order."""

    def __init__(self):
        self.parents: dict[str, str] = {}

    def find(self, key):
        root = self.parents.setdefault(key, key)
        while self.parents[root] != root:
            root = self.parents[root]
        while key != root:
            parent = self.parents[key]
            self.parents[key] = root
            key = parent
        return root

    def join(self, a, b):
        x, y = sorted((self.find(a), self.find(b)))
        self.parents[y] = x


def split_for(group: str) -> str:
    slot = int(group[:8], 16) % 100
    return "train" if slot < 90 else "validation" if slot < 95 else "test"


def require(condition):
    if not condition:
        raise Problem("invalid-dataset")


SELECTION = """SELECT r.id,r.hash,r.source,s.family,s.sha256,
           s.rights,r.method,r.quality FROM records r JOIN sources s ON r.source=s.id
           WHERE r.state='approved' AND r.quality>=? AND
           (?='' OR EXISTS (SELECT 1 FROM json_each(r.labels) WHERE value=?))"""


def parameters(label: str, minimum: int) -> tuple[int, str, str]:
    if not 0 <= minimum <= 100 or blockers(label):
        raise Problem("invalid-filter")
    return minimum, label, label


def compose(project: Project, label: str = "", minimum: int = 0) -> dict:
    """Preview selection. Export independently re-checks rights under its transaction."""
    return project.one(
        """SELECT count(*) observations,count(DISTINCT hash) examples,
        count(DISTINCT source) sources, count(DISTINCT source) FILTER(WHERE rights!='granted') missing_rights
        FROM ("""
        + SELECTION
        + ")",
        *parameters(label, minimum),
    )


def stage_selection(project: Project, label: str, minimum: int):
    db = project.db
    db.execute("DROP TABLE IF EXISTS temp.selection")
    db.execute("CREATE TEMP TABLE selection AS " + SELECTION, parameters(label, minimum))
    db.execute("CREATE INDEX temp.hash_order ON selection(hash)")


def audit(project: Project, *, label="", minimum=0, holdout: Path | None = None) -> dict:
    """Read-only preflight of approved examples. Never return reference content."""
    with Index() as index:
        index.holdout(holdout)
        variants = hits = examples = 0
        sample_ids: list[int] = []
        sql = (
            """SELECT r.id,r.clean FROM records r JOIN
             (SELECT min(id) id,hash FROM ("""
            + SELECTION
            + """) GROUP BY hash) x ON r.id=x.id
             ORDER BY x.hash"""
        )
        for row in project.db.execute(sql, parameters(label, minimum)):
            examples += 1
            related = index.add(row["clean"], str(row["id"]))
            if HOLDOUT in related:
                hits += 1
                if len(sample_ids) < 20:
                    sample_ids.append(row["id"])
            elif related:
                variants += 1
        return {
            "examples": examples,
            "variants": variants,
            "holdout_hits": hits,
            "hit_record_ids": sample_ids,
            "reference_sha256": index.reference,
            "rule": RULE,
        }


def select(project: Project, label: str, minimum: int, holdout: Path | None):
    db = project.db
    stage_selection(project, label, minimum)
    if not db.execute("SELECT 1 FROM selection").fetchone():
        raise Problem("no-approved-records")
    if db.execute("SELECT 1 FROM selection WHERE rights!='granted'").fetchone():
        raise Problem("training-rights-required")
    groups = Groups()
    previous = None
    for row in db.execute("SELECT hash,family,sha256 FROM selection ORDER BY hash"):
        groups.join(row["sha256"], "folder:" + row["family"])
        if previous and previous["hash"] == row["hash"]:
            groups.join(previous["sha256"], row["sha256"])
        previous = row
    with Index() as index:
        index.holdout(holdout)
        # One representative per exact digest suffices after the exact-family joins.
        for row in db.execute("""SELECT r.clean,s.sha256 FROM records r
             JOIN sources s ON s.id=r.source
             JOIN (SELECT hash,min(id) id FROM selection GROUP BY hash) x ON x.id=r.id ORDER BY x.hash"""):
            matches = index.add(row["clean"], row["sha256"])
            if HOLDOUT in matches:
                raise Problem("benchmark-overlap")
            for other in matches:
                groups.join(row["sha256"], other)
        return groups, index.reference


def line(value):
    return (canonical(value) + "\n").encode()


def checksum(path: Path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_bundle(
    project: Project, folder: Path, label: str, minimum: int, shard_size: int, holdout: Path | None
):
    groups, reference = select(project, label, minimum, holdout)
    db = project.db
    counts = dict.fromkeys(SPLITS, 0)
    files = {}
    streams: dict[str, BinaryIO] = {}
    previous = None
    evidence = 0
    sql = """SELECT r.hash,r.clean,r.raw,r.original_hash,r.kind,r.method,r.locator,r.labels,r.quality,
           r.confidence,s.sha256,s.pipeline,s.rights,s.status FROM selection x
           JOIN records r ON r.id=x.id JOIN sources s ON r.source=s.id ORDER BY x.hash,
           (x.method IN ('ocr','asr')),x.quality DESC,s.sha256,r.locator,r.original_hash,r.kind,r.labels"""
    try:
        with (folder / "lineage.jsonl").open("xb") as side:
            for row in db.execute(sql):
                text = row["clean"]
                if (
                    blockers(text)
                    or blockers(row["raw"])
                    or blockers(row["locator"])
                    or blockers(row["labels"])
                ):
                    raise Problem("sensitivity-check-failed")
                require(
                    row["hash"] == digest(text)
                    and digest(row["raw"]) == row["original_hash"]
                    and row["status"] == "ready"
                    and text.strip()
                )
                observation = Observation(
                    row["raw"],
                    json.loads(row["locator"]),
                    row["kind"],
                    row["method"],
                    row["confidence"],
                )
                require(text in (row["raw"], assess(observation).clean))
                group = groups.find(row["sha256"])
                split = split_for(group)
                first = row["hash"] != previous
                if first:
                    if counts[split] % shard_size == 0:
                        if split in streams:
                            streams[split].close()
                        filename = f"{split}-{counts[split] // shard_size:06}.jsonl"
                        streams[split] = (folder / filename).open("xb")
                    streams[split].write(line({"id": row["hash"], "text": text}))
                    counts[split] += 1
                    previous = row["hash"]
                side.write(
                    line(
                        {
                            "id": row["hash"],
                            "source": row["sha256"],
                            "original": row["original_hash"],
                            "locator": json.loads(row["locator"]),
                            "canonical": first,
                            "group": group,
                            "split": split,
                            "kind": row["kind"],
                            "method": row["method"],
                            "quality": row["quality"],
                            "confidence": row["confidence"],
                            "labels": json.loads(row["labels"]),
                            "pipeline": json.loads(row["pipeline"]),
                            "rights": row["rights"],
                            "state": "approved",
                        }
                    )
                )
                evidence += 1
    finally:
        for stream in streams.values():
            stream.close()
    for path in folder.iterdir():
        files[path.name] = checksum(path)
    manifest = {
        "schema": SCHEMA,
        "overlap": {"rule": RULE, "reference_sha256": reference},
        "counts": counts,
        "evidence": evidence,
        "files": files,
        "filters": {"label": label, "minimum": minimum},
        "shard_size": shard_size,
    }
    (folder / "manifest.adf.json").write_bytes(line(manifest))
    db.execute("DROP TABLE temp.selection")


def lines(path):
    with path.open("rb") as stream:
        while raw := stream.readline(8 * 1024**2):
            require(raw.endswith(b"\n"))
            obj = json.loads(raw)
            require(isinstance(obj, dict) and line(obj) == raw)
            yield obj


def validate(folder: Path, *, holdout: Path | None = None) -> dict:
    try:
        with Index() as index:
            index.holdout(holdout)
            return _validate(folder, index)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
        raise Problem("invalid-dataset") from None


def validate_location(loc: dict) -> None:
    for key in ("track", "repeat_count", "frame", "audio_track", "page", "pdf_image"):
        if key in loc:
            require(type(loc[key]) is int and loc[key] > 0)
    if "start_ms" in loc:
        require(type(loc["start_ms"]) is int)
    if "end_ms" in loc:
        require(type(loc["end_ms"]) is int and loc["end_ms"] >= loc["start_ms"])
    if "pixels" in loc:
        require(
            isinstance(loc["pixels"], list)
            and len(loc["pixels"]) == 2
            and all(type(n) is int and n > 0 for n in loc["pixels"])
        )
    if {"track", "crop", "frame_pixels"}.intersection(loc):
        require(
            {"track", "crop", "frame_pixels", "frame", "pixels", "start_ms", "repeat_count"}
            <= loc.keys()
        )
        require(isinstance(loc["crop"], list) and isinstance(loc["frame_pixels"], list))
        x, y, right, bottom = loc["crop"]
        w, h = loc["frame_pixels"]
        require(all(type(n) is int for n in loc["crop"] + loc["frame_pixels"]))
        require(0 <= x < right <= w and 0 <= y < bottom <= h)
        require(loc["pixels"][0] <= right - x and loc["pixels"][1] <= bottom - y)
    if "pdf_bounds" in loc:
        require(
            {"pdf_image", "page", "pixels"} <= loc.keys() and isinstance(loc["pdf_bounds"], list)
        )
        x, y, right, top = loc["pdf_bounds"]
        require(all(type(n) in (float, int) for n in loc["pdf_bounds"]) and x < right and y < top)


def _validate(folder, index: Index):
    manifest = folder / "manifest.adf.json"
    require(all(p.is_file() and not p.is_symlink() for p in folder.iterdir()))
    require(manifest.stat().st_size <= 32 * 1024**2)
    raw = manifest.read_bytes()
    meta = json.loads(raw)
    require(line(meta) == raw)
    filters = meta["filters"]
    require(
        set(filters) == {"label", "minimum"}
        and isinstance(filters["label"], str)
        and not blockers(filters["label"])
        and type(filters["minimum"]) is int
        and 0 <= filters["minimum"] <= 100
    )
    require(
        isinstance(meta["files"], dict)
        and type(meta["evidence"]) is int
        and all(type(n) is int and n >= 0 for n in meta["counts"].values())
    )
    keys = {"schema", "counts", "evidence", "files", "filters", "shard_size"}
    legacy = meta["schema"] == "adf.text/1"
    if legacy:
        require(set(meta) == keys)
    else:
        require(meta["schema"] == SCHEMA and set(meta) == keys | {"overlap"})
        require(
            set(meta["overlap"]) == {"rule", "reference_sha256"} and meta["overlap"]["rule"] == RULE
        )
        reference = meta["overlap"]["reference_sha256"]
        if reference is not None:
            require(HEX.fullmatch(reference))
            if index.reference != reference:
                raise Problem("matching-holdout-required")
    require(
        set(meta["counts"]) == set(SPLITS)
        and type(meta["shard_size"]) is int
        and 1 <= meta["shard_size"] <= 1_000_000
    )
    require(set(meta["files"]) == {p.name for p in folder.iterdir()} - {manifest.name})
    require("lineage.jsonl" in meta["files"])
    ids = {}
    counts = dict.fromkeys(SPLITS, 0)
    for name, sha in sorted(meta["files"].items()):
        path = folder / name
        require(checksum(path) == sha)
        if name == "lineage.jsonl":
            continue
        require(re.fullmatch(r"(train|validation|test)-\d{6}\.jsonl", name))
        split = name.split("-")[0]
        before = counts[split]
        for obj in lines(path):
            require(name == f"{split}-{counts[split] // meta['shard_size']:06}.jsonl")
            require(
                set(obj) == {"id", "text"} and obj["text"].strip() and not blockers(obj["text"])
            )
            key = digest(obj["text"])
            require(obj["id"] == key and key not in ids)
            matches = index.add(obj["text"], split)
            if HOLDOUT in matches:
                raise Problem("benchmark-overlap")
            if matches - {split}:
                raise Problem("cross-split-overlap")
            ids[key] = split
            counts[split] += 1
        require(counts[split] > before)
    require(ids and counts == meta["counts"])
    seen = set()
    sources: dict[str, str] = {}
    families: dict[str, str] = {}
    evidence = 0
    for obj in lines(folder / "lineage.jsonl"):
        require(
            set(obj)
            == {
                "id",
                "source",
                "original",
                "locator",
                "canonical",
                "group",
                "split",
                "kind",
                "method",
                "quality",
                "confidence",
                "labels",
                "pipeline",
                "rights",
                "state",
            }
        )
        require(
            obj["rights"] == "granted"
            and obj["state"] == "approved"
            and not blockers(canonical(obj))
        )
        require(all(HEX.fullmatch(obj[k]) for k in ("group", "source", "original")))
        require(
            isinstance(obj["locator"], dict)
            and obj["locator"]
            and isinstance(obj["pipeline"], dict)
            and obj["pipeline"].get("version") == PIPELINE
            and set(obj["locator"]).intersection(
                {
                    "lines",
                    "page",
                    "start_ms",
                    "image",
                    "cell",
                    "paragraph",
                    "slide_part",
                    "sheet_part",
                }
            )
        )
        validate_location(obj["locator"])
        require(isinstance(obj["labels"], list) and all(isinstance(s, str) for s in obj["labels"]))
        require(
            isinstance(obj["kind"], str) and obj["method"] in {"native", "structured", "ocr", "asr"}
        )
        require(type(obj["quality"]) is int and 0 <= obj["quality"] <= 100)
        require(obj["confidence"] is None or 0 <= obj["confidence"] <= 1)
        require(
            obj["quality"] >= filters["minimum"]
            and (not filters["label"] or filters["label"] in obj["labels"])
        )
        key = obj["id"]
        require(families.setdefault(key, obj["group"]) == obj["group"])
        require(ids[key] == obj["split"] == split_for(obj["group"]))
        require(sources.setdefault(obj["source"], obj["group"]) == obj["group"])
        require(obj["canonical"] is (key not in seen))
        seen.add(key)
        evidence += 1
    require(all(sources.get(group) == group for group in sources.values()))
    require(seen == ids.keys() and evidence == meta["evidence"])
    return meta


def export(
    project: Project,
    destination: Path,
    *,
    label="",
    minimum=0,
    shard_size=10000,
    holdout: Path | None = None,
) -> dict:
    if destination.exists() or destination.is_symlink():
        raise Problem("destination-exists")
    if not 1 <= shard_size <= 1_000_000:
        raise Problem("invalid-shard-size")
    destination = destination.absolute()
    destination.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".adf-", dir=destination.parent))
    try:
        with project.write():
            write_bundle(project, stage, label, minimum, shard_size, holdout)
            meta = validate(stage, holdout=holdout)
            if destination.exists():
                raise Problem("destination-exists")
            project.db.execute(
                "INSERT INTO exports(path,checksum,records) VALUES(?,?,?)",
                (
                    str(destination),
                    checksum(stage / "manifest.adf.json"),
                    sum(meta["counts"].values()),
                ),
            )
            os.rename(stage, destination)
        return meta
    finally:
        if stage.exists():
            shutil.rmtree(stage)
