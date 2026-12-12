"""Generate an annotated mixed lesson. No external media or models required beyond OCR."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

from adf.engine import ingest
from adf.store import Project
from benchmarks.run import word_edits

CHANGES = {0: "VECTOR SUM", 200: "VECTOR MAP", 400: "VECTOR SUM", 1000: "VECTOR SET"}
RIGHT = "MATRIX SIZE"
PROMO = "Please subscribe!"
CAPTION = "The operator changes briefly."


def generate(root: Path) -> list[Path]:
    font = ImageFont.truetype("DejaVuSans.ttf", 44)
    overlay = ImageFont.truetype("DejaVuSans.ttf", 31)
    left = ""
    for n in range(16):
        left = CHANGES.get(n * 100, left)
        img = Image.new("RGB", (1280, 640), "white")
        draw = ImageDraw.Draw(img)
        draw.text((64, 240), left, font=font, fill="black")
        draw.text((820, 240), RIGHT, font=font, fill="black")
        draw.text((64, 558), PROMO, font=overlay, fill="black")
        img.save(root / f"state{n}.png")
    movie = root / "lecture.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-framerate",
            "10",
            "-i",
            str(root / "state%d.png"),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-crf",
            "14",
            str(movie),
        ],
        check=True,
    )
    cue = root / "lecture.srt"
    cue.write_text(f"1\n00:00:00,170 --> 00:00:00,380\n{CAPTION}\n", encoding="utf-8")
    unrelated = root / "elsewhere.vtt"
    unrelated.write_text("WEBVTT\n\n00:00.100 --> 00:00.800\nWrong lesson\n", encoding="utf-8")
    return [movie, cue, unrelated]


def evaluate(project: Project, source: int) -> dict:
    images = [r for r in project.timeline(source) if r["kind"] == "image"]
    seen = sorted({r["start_ms"] for r in images})
    matched = []
    for stamp in CHANGES:
        near = [ms for ms in seen if abs(ms - stamp) <= 75]
        if near:
            matched.append(abs(min(near, key=lambda ms: abs(ms - stamp)) - stamp))
    errors = chars = discarded = rejected = 0
    tracks: dict[str, set[int]] = {"left": set(), "right": set(), "promo": set()}
    for stamp, left in CHANGES.items():
        rows = [r for r in images if abs(r["start_ms"] - stamp) <= 75]
        by_area = {}
        for row in rows:
            loc = project.detail(row["id"])["locator"]
            if "crop" not in loc:
                continue
            x, y, *_ = loc["crop"]
            area = "promo" if y > 450 else "right" if x >= 640 else "left"
            tracks[area].add(loc["track"])
            by_area.setdefault(area, []).append(row)
        for area, ref in (("left", left), ("right", RIGHT)):
            found = by_area.get(area, [])
            observed = " ".join(r["excerpt"] for r in found)
            errors += word_edits(list(ref), list(observed))
            chars += len(ref)
            discarded += int(not found or any(r["state"] in ("rejected", "blocked") for r in found))
        rejected += int(any(r["state"] == "rejected" for r in by_area.get("promo", [])))
    return {
        "sample_ms": seen,
        "expected_changes": len(CHANGES),
        "matched_changes": len(matched),
        "max_timestamp_error_ms": max(matched, default=None),
        "technical_characters": chars,
        "character_edits": errors,
        "technical_missing_or_rejected": discarded,
        "promotions_rejected": rejected,
        "tracks": {k: sorted(v) for k, v in tracks.items()},
    }


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        root = Path(folder)
        with Project(root / "project") as db:
            job = ingest(db, generate(root))
            if job["errors"]:
                raise RuntimeError(db.sources())
            source = db.sources("lecture.mp4")[0]["id"]
            print(json.dumps(evaluate(db, source), indent=2))
