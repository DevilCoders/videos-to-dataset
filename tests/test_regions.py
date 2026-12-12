import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image
from PySide6.QtWidgets import QApplication

from adf.bundle import export
from adf.desktop import Window
from adf.engine import ingest
from adf.models import Observation
from adf.regions import RegionTracker, Word, populate
from benchmarks.lesson import CAPTION, evaluate, generate


def test_crops_preserve_coordinates_and_never_split_secrets():
    image = Image.new("RGB", (800, 400), "white")
    words = [
        Word("Alpha", ("1", "1", "1"), (10, 30, 110, 60), 98),
        Word("Beta", ("1", "1", "1"), (560, 30, 690, 60), 76),
    ]
    tracker = RegionTracker()
    full = Observation("", {"start_ms": 0, "pixels": [800, 400]}, "image", "ocr")
    populate(full, words)
    parts = tracker.split(image, (1600, 800), full, words)
    assert [r.raw for r in parts] == ["Alpha", "Beta"]
    for part, word in zip(parts, words, strict=True):
        x, y, w, h, confidence = part.boxes[0]
        left, top, right, bottom = part.where["crop"]
        assert (left + 2 * x, top + 2 * y, left + 2 * (x + w), top + 2 * (y + h)) == tuple(
            2 * n for n in word.bounds
        )
        assert [right - left, bottom - top] == [2 * n for n in part.where["pixels"]]
        assert confidence == word.confidence
    assert parts[0].where["track"] != parts[1].where["track"]
    full.raw = "password: sensitive-example"
    assert tracker.split(image, image.size, full, words) == [full]
    assert not tracker.previous


@pytest.fixture(scope="module")
def mixed(tmp_path_factory):
    if not shutil.which("ffmpeg") or not shutil.which("tesseract"):
        pytest.skip("requires Tesseract English and FFmpeg")
    from adf.store import Project

    root = tmp_path_factory.mktemp("annotated")
    with Project(root / "project") as project:
        assert ingest(project, generate(root))["errors"] == 0
        source = project.sources("lecture.mp4")[0]["id"]
        yield project, source


def test_annotated_lesson(mixed):
    project, source = mixed
    result = evaluate(project, source)
    assert result["sample_ms"] == [0, 200, 400, 1000]
    assert result["matched_changes"] == 4 and result["max_timestamp_error_ms"] == 0
    assert result["technical_missing_or_rejected"] == 0
    assert result["character_edits"] <= 2
    assert result["promotions_rejected"] == 4
    tracks = result["tracks"]
    assert all(len(t) == 1 for t in tracks.values()) and len({t[0] for t in tracks.values()}) == 3
    promo = project.timeline(source, track=tracks["promo"][0])
    assert "persistent-margin" in project.detail(promo[-1]["id"])["reasons"]


def test_seek_intervals_and_cli(mixed):
    project, source = mixed
    active = project.timeline(source, at_ms=250)
    assert len(active) == 4
    (cue,) = [r for r in active if r["kind"] == "subtitle"]
    assert cue["excerpt"] == CAPTION
    assert len(project.timeline(source, at_ms=170)) == 4
    assert len(project.timeline(source, at_ms=380)) == 3
    assert not project.timeline(source, at_ms=1600)
    track = next(r["track"] for r in active if r["excerpt"] == "VECTOR MAP")
    rows = project.timeline(source, at_ms=250, track=track)
    assert len(rows) == 1 and rows[0]["start_ms"] == 200
    proc = subprocess.run(
        [
            str(Path(sys.executable).with_name("adf")),
            "--json",
            "-p",
            str(project.root),
            "timeline",
            str(source),
            "--at-ms",
            "250",
            "--track",
            str(track),
        ],
        capture_output=True,
        check=True,
    )
    assert json.loads(proc.stdout) == rows


def test_desktop_timeline(mixed, tmp_path, monkeypatch):
    project, source = mixed
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    app = QApplication.instance() or QApplication([])
    w = Window(project.root)
    w.show()
    w.go("Media Analysis")
    w.open_records.click()
    app.processEvents()
    assert w.timeline.isVisible() and len(w.grid.rows) == 13
    w.timeline.time.setValue(250)
    assert w.grid.rows == project.timeline(source, at_ms=250)
    row = next(r for r in w.grid.rows if r["excerpt"] == "VECTOR MAP")
    w.timeline.track.setCurrentIndex(w.timeline.track.findData(row["track"]))
    assert len(w.grid.rows) == 1
    assert not w.inspector.image.isNull()
    assert w.inspector.clean.toPlainText() == row["excerpt"]
    w.timeline.scope.click()
    assert len(w.grid.rows) == 4
    w.grid.selectRow(3)
    assert w.timeline.time.value() == 1000
    w.close()


def test_region_export(mixed, tmp_path):
    project, source = mixed
    row = next(r for r in project.timeline(source, at_ms=250) if r["excerpt"] == "VECTOR MAP")
    project.rights(source, "granted")
    project.decide(row["id"], "approved")
    out = tmp_path / "release"
    try:
        assert export(project, out)["evidence"] == 1
        loc = json.loads((out / "lineage.jsonl").read_text())["locator"]
        assert loc["start_ms"] == 200 and loc["track"] == row["track"]
        assert loc["frame_pixels"] == [1280, 640] and loc["crop"][2] < 640
    finally:
        project.decide(row["id"], "pending")
        project.rights(source, "unknown")


@pytest.mark.parametrize(
    "field,value",
    [("track", 0), ("crop", [0, 0, 5000, 100]), ("pixels", [1000, 30]), ("start_ms", "early")],
)
def test_bad_locations(field, value):
    from adf.bundle import validate_location
    from adf.models import Problem

    loc = {
        "frame": 10,
        "track": 1,
        "repeat_count": 1,
        "frame_pixels": [640, 360],
        "crop": [10, 20, 110, 50],
        "pixels": [100, 30],
        "start_ms": 300,
    }
    validate_location(loc)
    with pytest.raises(Problem):
        validate_location({**loc, field: value})
