import json
import shutil
import subprocess

import pytest
from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen.canvas import Canvas

from adf.engine import ingest


def make_slide(path, text):
    img = Image.new("RGB", (900, 360), "white")
    font = ImageFont.truetype("DejaVuSans.ttf", 54)
    ImageDraw.Draw(img).text((70, 130), text, font=font, fill="black")
    img.save(path)


def encrypted(tmp_path, secret):
    src = tmp_path / "plain.pdf"
    doc = Canvas(str(src))
    doc.drawString(40, 400, "Matrix multiplication")
    doc.save()
    dest = tmp_path / "locked.pdf"
    writer = PdfWriter(clone_from=PdfReader(src))
    writer.encrypt(secret, algorithm="AES-256")
    writer.write(dest)
    return dest


def test_encrypted_pdf(project, tmp_path):
    secret = "test-key-word-905"
    path = encrypted(tmp_path, secret)
    before = path.read_bytes()
    for password, expected in [
        (None, "password-required"),
        ("incorrect", "wrong-password"),
        (secret, "ready"),
    ]:
        ingest(project, [path], password=password)
        assert project.sources()[0]["status"] == expected
    r = project.detail(1)
    assert r["clean"] == "Matrix multiplication" and r["method"] == "native"
    assert r["rights"] == "unknown" and path.read_bytes() == before
    assert all(secret.encode() not in p.read_bytes() for p in project.root.glob("project.sqlite*"))


@pytest.mark.skipif(not shutil.which("tesseract"), reason="requires Tesseract English")
def test_image_scan(project, tmp_path):
    img = tmp_path / "notes.png"
    make_slide(img, "VECTOR ALGEBRA")
    path = tmp_path / "scan.pdf"
    doc = Canvas(str(path))
    doc.drawImage(str(img), 10, 100, width=540, height=216)
    doc.save()
    assert ingest(project, [img, path])["errors"] == 0
    assert project.stats()["duplicates"] == 1
    for rid in (1, 2):
        r = project.detail(rid)
        assert r["method"] == "ocr" and r["raw"] == "VECTOR ALGEBRA"
        assert len(r["boxes"]) == 2 and r["confidence"] > 0
        assert (
            project.one("SELECT length(bytes) size FROM previews WHERE record=?", rid)["size"] > 100
        )


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="requires FFmpeg fixture generator")
def test_temporal_media(project, tmp_path):
    for i, text in enumerate(["VECTOR ALGEBRA", "MATRIX THEORY"]):
        make_slide(tmp_path / f"frame{i}.png", text)
    path = tmp_path / "course.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-framerate",
            "1",
            "-i",
            str(tmp_path / "frame%d.png"),
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=2",
            "-r",
            "6",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            str(path),
        ],
        check=True,
    )
    result = ingest(project, [path])
    assert not result["errors"], project.sources()
    meta = json.loads(project.one("SELECT metadata FROM sources")["metadata"])
    assert meta["decoded_frames"] >= 10 and meta["rms_dbfs"]["0"] > -40
    assert project.stats()["records"] == 2
    assert project.detail(1)["locator"]["start_ms"] == 0
    assert project.detail(2)["locator"]["start_ms"] >= 1000
    (tmp_path / "course.srt").write_text("1\n00:00:00,500 --> 00:00:01,100\nExplanation")
    (tmp_path / "other.srt").write_text("1\n00:00:00,500 --> 00:00:01,100\nUnrelated")
    ingest(project, [tmp_path / "course.srt", tmp_path / "other.srt"])
    rows = project.timeline(1)
    assert [r["kind"] for r in rows] == ["image", "subtitle", "image"]
    assert rows[1]["excerpt"] == "Explanation" and rows[1]["start_ms"] == 500


def test_speech_adapter(project, tmp_path):
    pytest.importorskip("pocketsphinx")
    if not shutil.which("ffmpeg") or "flite" not in subprocess.check_output(
        ["ffmpeg", "-v", "error", "-filters"], text=True
    ):
        pytest.skip("requires ffmpeg with flite")
    path = tmp_path / "speech.wav"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "flite=text='the quick brown fox jumps over the lazy dog':voice=slt",
            "-ar",
            "16000",
            str(path),
        ],
        check=True,
    )
    job = ingest(project, [path])
    assert not job["errors"]
    record = project.detail(1)
    assert record["method"] == "asr" and record["state"] == "pending"
    assert "experimental-asr" in record["reasons"] and "fox" in record["raw"]
    loc = record["locator"]
    assert loc["word_ms"] and all(
        loc["start_ms"] <= start <= end <= loc["end_ms"] for start, end in loc["word_ms"]
    )


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="requires FFmpeg fixture generator")
def test_audio_track_selection_and_recovery(project, tmp_path):
    path = tmp_path / "multi.mkv"
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=16000:cl=mono:d=1",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=1:sample_rate=16000",
            "-map",
            "0:a",
            "-map",
            "1:a",
            "-c:a",
            "pcm_s16le",
            str(path),
        ],
        check=True,
    )

    def metadata():
        return json.loads(project.one("SELECT metadata FROM sources")["metadata"])

    assert ingest(project, [path])["errors"] == 0
    assert metadata()["audio_track"] == 1 and metadata()["rms_dbfs"]["0"] < -80
    assert len(metadata()["audio_tracks"]) == 2
    assert ingest(project, [path], audio_track=2)["cached"] == 0
    assert metadata()["audio_track"] == 2 and metadata()["rms_dbfs"]["0"] > -40
    assert ingest(project, [path])["cached"] == 1
    original = project.sources()
    assert ingest(project, [path], audio_track=3)["errors"] == 1
    assert project.sources() == original
    assert project.history("events")[0]["action"] == "retry-failed"


@pytest.mark.skipif(not shutil.which("tesseract"), reason="requires Tesseract English")
def test_mixed_page_pdf(project, tmp_path):
    img = tmp_path / "figure.png"
    make_slide(img, "VECTOR ALGEBRA")
    path = tmp_path / "chapter.pdf"
    doc = Canvas(str(path))
    doc.drawString(40, 600, "Chapter one")
    doc.drawImage(str(img), 10, 100, width=540, height=216)
    doc.showPage()
    doc.drawImage(str(img), 10, 100, width=540, height=216)
    doc.drawString(20, 250, "Native text layer")
    doc.save()
    assert ingest(project, [path])["errors"] == 0
    rows = project.records()
    assert [r["method"] for r in rows] == ["native", "ocr", "native"]
    assert rows[0]["excerpt"] == "Chapter one"
    record = project.detail(rows[1]["id"])
    assert record["raw"] == "VECTOR ALGEBRA"
    assert record["locator"] == {
        "page": 1,
        "pdf_image": 1,
        "pdf_bounds": [10, 100, 550, 316],
        "pixels": [1080, 432],
    }
    assert "image-overlaps-text" in project.sources()[0]["warnings"]


def test_failed_retry_keeps_authorized_snapshot(project, tmp_path):
    path = encrypted(tmp_path, "only-in-worker")
    assert ingest(project, [path], password="only-in-worker")["errors"] == 0
    project.rights(1, "granted")
    project.decide(1, "approved")
    before = project.detail(1)
    assert ingest(project, [path], force=True)["errors"] == 1
    assert project.detail(1) == before
    assert project.history("events")[0]["action"] == "retry-failed"
