"""Incremental, cancellable batch processing with file-level atomic checkpoints."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import signal
import stat
import subprocess
import sys
import time
from collections.abc import Callable, Iterable
from importlib.metadata import version
from pathlib import Path

from filelock import FileLock, Timeout

from . import speech
from .models import MAX_INPUT, PIPELINE, Observation, Problem, canonical, digest
from .policy import assess, blockers
from .store import Project
from .vision import CONTAINERS

Check = Callable[[], bool]
Progress = Callable[[int, int, str], None]


def pipeline() -> str:
    import shutil

    binary = shutil.which("tesseract")
    engine = "none"
    if binary:
        with open(binary, "rb") as program:
            engine = hashlib.file_digest(program, "sha256").hexdigest()
    return canonical(
        {
            "version": PIPELINE,
            "video": "regions/1",
            "pdf": "mixed/1",
            "ocr": engine,
            "asr": speech.installed(),
            **{lib: version(lib) for lib in ("av", "pillow", "pypdfium2")},
        }
    )


def discover(paths: Iterable[Path], root: Path) -> list[Path]:
    found = set()

    def denied(exc):
        raise Problem("scan-permission-denied")

    for path in paths:
        path = path.expanduser().absolute()
        if path.is_symlink() or not path.exists():
            raise Problem("missing-or-linked-input")
        path = path.resolve()
        if path.is_relative_to(root):
            raise Problem("input-inside-project")
        if path.is_file():
            found.add(path)
        elif path.is_dir():
            for here, dirs, files in os.walk(path, onerror=denied):
                directory = Path(here)
                if directory == root or "manifest.adf.json" in files or "project.sqlite" in files:
                    dirs.clear()
                    continue
                dirs[:] = [
                    d for d in dirs if not d.startswith(".") and not (directory / d).is_symlink()
                ]
                for name in files:
                    item = directory / name
                    if not name.startswith(".") and not item.is_symlink() and item.is_file():
                        found.add(item)
        else:
            raise Problem("not-regular-file")

    def key(path):
        return (
            [
                part.zfill(24) if part.isdigit() else part.casefold()
                for part in re.split(r"(\d+)", str(path))
            ],
            str(path),
        )

    return sorted(found, key=key)


def fingerprint(path: Path, cancel: Check) -> tuple[str, int]:
    sha = hashlib.sha256()
    fd = os.open(
        path,
        os.O_RDONLY
        | getattr(os, "O_NOFOLLOW", 0)
        | getattr(os, "O_NONBLOCK", 0)
        | getattr(os, "O_BINARY", 0),
    )
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_INPUT:
            raise Problem("input-limit")
        while chunk := stream.read(1024**2):
            if cancel():
                raise Problem("cancelled")
            sha.update(chunk)
            if stream.tell() > MAX_INPUT:
                raise Problem("input-limit")
        return sha.hexdigest(), info.st_size


def isolated(
    path: Path, password: str | None, cancel: Check, audio_track: int | None = None
) -> dict:
    request = canonical(
        {
            "path": str(path),
            "audio_track": audio_track,
            "password": password if path.suffix.lower() == ".pdf" else None,
        }
    )
    with subprocess.Popen(
        [sys.executable, "-I", "-m", "adf.worker"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        start_new_session=os.name == "posix",
    ) as child:
        deadline = time.monotonic() + 900
        try:
            payload: bytes | None = request.encode()
            while True:
                if cancel():
                    raise Problem("cancelled")
                if time.monotonic() > deadline:
                    raise Problem("timeout")
                try:
                    output, _ = child.communicate(payload, timeout=0.25)
                    break
                except subprocess.TimeoutExpired:
                    payload = None
            if child.returncode:
                raise Problem("worker-failed")
            return json.loads(output)
        finally:
            if child.poll() is None:
                if os.name == "posix":
                    os.killpg(child.pid, signal.SIGKILL)
                else:
                    child.kill()


def save(project: Project, path: Path, sha: str, size: int, result: dict, config: str):
    db = project.db
    # Allocate new ids on replacement so stale review clients cannot approve new bytes.
    db.execute("DELETE FROM sources WHERE path=?", (str(path),))
    records = result.get("records", [])
    status = result.get("error", "ready" if records else "no-text")
    metadata = result.get("metadata", {})
    warnings = sorted(set(result.get("warnings", [])))
    src = db.execute(
        """INSERT INTO sources(path,family,sha256,bytes,format,status,metadata,warnings,pipeline)
        VALUES(?,?,?,?,?,?,?,?,?)""",
        (
            str(path),
            digest(str(path.parent)),
            sha,
            size,
            result.get("format", path.suffix.lower()[1:] or "unknown"),
            status,
            canonical(metadata),
            canonical(warnings),
            config,
        ),
    ).lastrowid
    assert src is not None
    project.event("source", src, status, {"sha256": sha})
    for observation in records:
        item = Observation(**observation)
        decision = assess(item)
        locator = canonical(item.where)
        hidden = bool(blockers(item.raw) or blockers(locator))
        if hidden:
            locator = canonical({"withheld": digest(locator)})
        key = digest(decision.clean) if not hidden and decision.clean.strip() else ""
        rid = db.execute(
            """INSERT INTO records(source,locator,kind,method,confidence,raw,clean,
            labels,reasons,state,quality,hash,original_hash,boxes) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                src,
                locator,
                item.kind,
                item.method,
                item.confidence,
                "" if hidden else item.raw,
                "" if hidden else decision.clean,
                canonical(decision.labels),
                canonical(decision.reasons + (["withheld"] if hidden else [])),
                "blocked" if hidden else decision.state,
                decision.quality,
                key,
                digest(item.raw),
                canonical([] if hidden else item.boxes),
            ),
        ).lastrowid
        if item.preview and not hidden:
            db.execute(
                "INSERT INTO previews VALUES(?,?)",
                (rid, base64.b64decode(item.preview, validate=True)),
            )


def ingest(
    project: Project,
    paths: Iterable[Path],
    *,
    password: str | None = None,
    force=False,
    audio_track: int | None = None,
    cancel: Check = lambda: False,
    progress: Progress = lambda *_: None,
) -> dict:
    try:
        with FileLock(project.root / "ingest.lock", timeout=0):
            return _batch(project, paths, password, force, cancel, progress, audio_track)
    except Timeout:
        raise Problem("ingestion-already-running") from None


def _batch(project, paths, password, force, cancel, progress, audio_track):
    db = project.db
    files = discover(paths, project.root)
    if not files:
        raise Problem("no-inputs")
    config = pipeline()
    other = json.loads(config)
    other.pop("video")
    other["asr"] = None
    pdf_config = canonical(other)
    other.pop("pdf")
    no_speech = canonical(other)
    db.execute("UPDATE jobs SET state='interrupted' WHERE state='running'")
    job = db.execute("INSERT INTO jobs(state,total) VALUES('running',?)", (len(files),)).lastrowid
    state = "interrupted"
    try:
        for i, path in enumerate(files):
            if cancel():
                raise Problem("cancelled")
            progress(i, len(files), path.name)
            ext = path.suffix.lower()[1:]
            if ext in CONTAINERS or ext == "zip":
                active = config
            elif ext == "pdf":
                active = pdf_config
            else:
                active = no_speech
            choice = audio_track if ext in CONTAINERS else None
            sha = ""
            size = 0
            cached = False
            try:
                sha, size = fingerprint(path, cancel)
                if ext in CONTAINERS:
                    if choice is None:
                        # Keep explicit track choices when resuming an unchanged file.
                        prior = db.execute(
                            "SELECT pipeline FROM sources WHERE path=? AND sha256=? AND status IN ('ready','no-text')",
                            (str(path), sha),
                        ).fetchone()
                        if prior:
                            choice = json.loads(prior["pipeline"]).get("audio_track")
                    if choice is not None:
                        active = canonical({**json.loads(config), "audio_track": choice})
                cached = not force and bool(
                    db.execute(
                        """SELECT 1 FROM sources WHERE path=? AND sha256=?
                    AND pipeline=? AND status IN ('ready','no-text')""",
                        (str(path), sha, active),
                    ).fetchone()
                )
                result = {} if cached else isolated(path, password, cancel, choice)
                if not cached and fingerprint(path, cancel) != (sha, size):
                    raise Problem("source-changed")
            except Problem as exc:
                if str(exc) == "cancelled":
                    raise
                result = {"error": str(exc)}
            except OSError:
                result = {"error": "io-error"}
            except (ValueError, RecursionError):
                result = {"error": "invalid-worker-result"}
            with project.write():
                if not cached:
                    previous = db.execute(
                        """SELECT id FROM sources WHERE path=? AND sha256=?
                          AND status IN ('ready','no-text')""",
                        (str(path), sha),
                    ).fetchone()
                    if previous and result.get("error") and result["error"] != "source-changed":
                        project.event(
                            "source",
                            previous["id"],
                            "retry-failed",
                            {"reason": result["error"], "track": choice},
                        )
                    else:
                        save(project, path, sha, size, result, active)
                db.execute(
                    "UPDATE jobs SET done=done+1,cached=cached+?,errors=errors+? WHERE id=?",
                    (int(cached), int("error" in result), job),
                )
        state = "complete"
        progress(len(files), len(files), "")
    except (Problem, KeyboardInterrupt) as exc:
        if str(exc) == "cancelled" or isinstance(exc, KeyboardInterrupt):
            state = "cancelled"
        else:
            raise
    finally:
        db.execute("UPDATE jobs SET state=? WHERE id=?", (state, job))
    return project.one("SELECT * FROM jobs WHERE id=?", job)
