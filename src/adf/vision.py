"""Local pixel evidence, selective page OCR and bounded temporal sampling."""

from __future__ import annotations

import csv
import io
import math
import os
import shutil
import subprocess
from typing import BinaryIO

from PIL import Image, ImageChops, ImageOps, ImageStat

from . import speech
from .models import Extraction, Observation, Problem
from .regions import RegionTracker, Word, populate, thumbnail

PIXELS = 24_000_000
IMAGE = {"png", "jpeg", "jpg", "bmp", "webp", "tif", "tiff"}
CONTAINERS = {
    "mp4": "mov",
    "mov": "mov",
    "m4v": "mov",
    "m4a": "mov",
    "mkv": "matroska",
    "webm": "matroska",
    "avi": "avi",
    "flv": "flv",
    "mpeg": "mpeg",
    "mpg": "mpeg",
    "ts": "mpegts",
    "wav": "wav",
    "mp3": "mp3",
    "ogg": "ogg",
    "flac": "flac",
    "aac": "aac",
}


def check_size(width: float, height: float) -> None:
    if not (0 < width * height <= PIXELS and max(width, height) <= 16000):
        raise Problem("pixel-limit")


def recognize(image: Image.Image, where: dict, kind: str) -> Observation:
    image = image.convert("RGB")
    image.thumbnail((2560, 2560))
    return read_pixels(image, where, kind, [])


def read_pixels(image: Image.Image, where: dict, kind: str, words: list[Word]) -> Observation:
    check_size(*image.size)
    item = Observation(
        "", dict(where, pixels=list(image.size)), kind, "ocr", preview=thumbnail(image)
    )
    if not shutil.which("tesseract"):
        item.issues.append("missing-tesseract")
        return item
    buf = io.BytesIO()
    image.save(buf, "PNG")
    try:
        proc = subprocess.run(
            ["tesseract", "stdin", "stdout", "-l", "eng", "tsv"],
            input=buf.getvalue(),
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=35,
            check=False,
            env={**os.environ, "OMP_THREAD_LIMIT": "1"},
        )
    except subprocess.TimeoutExpired:
        item.issues.append("ocr-timeout")
        return item
    if proc.returncode:
        item.issues.append("ocr-failed")
        return item
    for row in csv.DictReader(
        io.StringIO(proc.stdout.decode()), delimiter="\t", quoting=csv.QUOTE_NONE
    ):
        if row["level"] != "5" or not row["text"].strip():
            continue
        key = (row["block_num"], row["par_num"], row["line_num"])
        x, y, w, h = (int(row[k]) for k in ("left", "top", "width", "height"))
        if min(x, y) < 0 or min(w, h) <= 0 or x + w > image.width or y + h > image.height:
            raise Problem("invalid-ocr-geometry")
        words.append(Word(row["text"], key, (x, y, x + w, y + h), round(float(row["conf"]))))
    populate(item, words)
    return item


def picture(stream: BinaryIO) -> Extraction:
    with Image.open(stream, formats=("PNG", "JPEG", "BMP", "TIFF", "WEBP")) as img:
        check_size(*img.size)
        out = Extraction((img.format or "image").lower())
        for i in range(101):
            try:
                img.seek(i)
            except EOFError:
                break
            if i >= 100:
                raise Problem("image-count-limit")
            check_size(*img.size)
            out.add(recognize(ImageOps.exif_transpose(img), {"image": i + 1}, "image"))
        return out


def mixed_page(out: Extraction, page, textpage, number: int) -> None:
    """OCR visible top-level image regions lacking native text. Never decode hidden assets."""
    import pypdfium2 as pdfium
    import pypdfium2.raw as lib

    left, bottom, right, top = page.get_bbox()
    seen = set()
    for i, obj in enumerate(page.get_objects(filter=[lib.FPDF_PAGEOBJ_IMAGE], max_depth=1), 1):
        if i > 32:
            out.warnings.append("pdf-image-limit")
            break
        if page.get_rotation():
            out.warnings.append("rotated-image-review")
            break
        try:
            x, y, x2, y2 = obj.get_bounds()
            rect = (max(x, left), max(y, bottom), min(right, x2), min(top, y2))
            x, y, x2, y2 = rect
            if rect in seen or x2 - x < 24 or y2 - y < 12:
                continue
            seen.add(rect)
            if textpage.get_text_bounded(*rect).strip():
                out.warnings.append("image-overlaps-text")
                continue
            check_size((x2 - x) * 2, (y2 - y) * 2)
            bitmap = page.render(scale=2, crop=(x - left, y - bottom, right - x2, top - y2))
            try:
                where = {"page": number, "pdf_image": i, "pdf_bounds": list(rect)}
                item = recognize(bitmap.to_pil(), where, "image")
            finally:
                bitmap.close()
        except pdfium.PdfiumError:
            out.warnings.append("pdf-image-unreadable")
            continue
        out.add(item)


def pdf(stream: BinaryIO, password: str | None) -> Extraction:
    import pypdfium2 as pdfium
    import pypdfium2.raw as lib

    try:
        doc = pdfium.PdfDocument(stream, password=password)
    except pdfium.PdfiumError as exc:
        if exc.err_code == lib.FPDF_ERR_PASSWORD:
            raise Problem("wrong-password" if password else "password-required") from None
        if exc.err_code == lib.FPDF_ERR_SECURITY:
            raise Problem("unsupported-encryption") from None
        raise Problem("corrupt-pdf") from None
    with doc:
        out = Extraction(
            "pdf",
            metadata={
                "pages": len(doc),
                "encrypted": lib.FPDF_GetSecurityHandlerRevision(doc.raw) >= 0,
            },
        )
        if not lib.FPDF_GetDocPermissions(doc.raw) & 16:
            raise Problem("copy-restricted")
        if len(doc) > 2000:
            raise Problem("page-limit")
        for i in range(len(doc)):
            page = doc[i]
            textpage = page.get_textpage()
            body = textpage.get_text_bounded()
            where = {"page": i + 1}
            if body.strip():
                out.add(Observation(body, where, "page"))
                mixed_page(out, page, textpage, i + 1)
            else:
                check_size(page.get_width() * 2, page.get_height() * 2)
                bitmap = page.render(scale=2)
                out.add(recognize(bitmap.to_pil(), where, "page"))
                bitmap.close()
            textpage.close()
            page.close()
        return out


def changed(before: Image.Image, after: Image.Image) -> bool:
    delta = ImageChops.difference(before, after)
    # Global change or a small high-contrast edit within a static slide.
    return ImageStat.Stat(delta).mean[0] >= 3 or sum(delta.histogram()[48:]) >= 10


def media(stream: BinaryIO, ext: str, audio_track: int | None = None) -> Extraction:
    import av

    av.logging.set_level(av.logging.PANIC)

    def deny(*args):
        raise PermissionError("External resource disabled")

    out = Extraction(ext)
    with av.open(
        stream,
        mode="r",
        format=CONTAINERS[ext],
        io_open=deny,
        options={"protocol_whitelist": "pipe"},
    ) as container:
        out.metadata["streams"] = [{"type": s.type, "codec": s.name} for s in container.streams]
        if container.duration is not None:
            out.metadata["duration_ms"] = container.duration // 1000
        video = next(iter(container.streams.video), None)
        audio_streams = list(container.streams.audio)
        if audio_track is not None and not 1 <= audio_track <= len(audio_streams):
            raise Problem("audio-track-unavailable")
        selected = audio_track or 1
        audio = audio_streams[selected - 1] if audio_streams else None
        if audio:
            out.metadata["audio_track"] = selected
            out.metadata["audio_stream_index"] = audio.index
            out.metadata["audio_tracks"] = [
                {
                    "track": i,
                    "index": s.index,
                    "codec": s.name,
                    "sample_rate": s.codec_context.sample_rate,
                }
                for i, s in enumerate(audio_streams, 1)
            ]
        if video:
            check_size(video.width, video.height)
            video.thread_count = 2
            out.metadata.update(width=video.width, height=video.height)
        if not (video or audio):
            raise Problem("no-media-stream")
        samples = 0
        last = None
        last_time = 0
        tracker = RegionTracker()
        next_check = -1
        motion = 0
        checked = 0
        sampled: list[int] = []
        decoded = 0
        retained = 0
        energies: dict[int, tuple[int, int]] = {}
        asr = speech.Speech(out) if audio and speech.installed() else None
        resampler = av.AudioResampler(format="s16", layout="mono", rate=16000)
        origin = container.start_time or 0
        for packet in container.demux([s for s in (video, audio) if s]):
            for frame in packet.decode():
                if isinstance(frame, av.AudioFrame):
                    for mono in resampler.resample(frame):
                        second = (
                            int(mono.time - origin / 1e6)
                            if mono.time is not None
                            else samples // 16000
                        )
                        energy, count = energies.get(second, (0, 0))
                        pcm = memoryview(mono.planes[0]).cast("h")[: mono.samples]
                        energies[second] = (energy + sum(v * v for v in pcm), count + len(pcm))
                        if asr:
                            asr.feed(
                                pcm.tobytes(),
                                round(mono.time * 1000 - origin / 1000)
                                if mono.time is not None
                                else None,
                            )
                        samples += len(pcm)
                        if len(energies) > 86400:
                            raise Problem("duration-limit")
                    continue
                if not isinstance(frame, av.VideoFrame):
                    continue
                decoded += 1
                check_size(frame.width, frame.height)
                if frame.time is None:
                    raise Problem("missing-timestamps")
                ms = round(frame.time * 1000 - origin / 1000)
                if ms < next_check:
                    continue
                next_check = ms + 100
                if retained >= 300:
                    if "frame-limit" not in out.warnings:
                        out.warnings.append("frame-limit")
                        out.metadata["truncated_ms"] = ms
                    continue
                checked += 1
                small = (
                    frame.reformat(width=320, height=180, format="rgb24").to_image().convert("L")
                )
                if last is not None and ms - last_time < 30000 and not changed(last, small):
                    motion = 0
                    continue
                # During continuous motion, throttle OCR. Resume fine sampling after a quiet probe.
                if motion >= 3 and ms - last_time < 500:
                    continue
                motion += 1
                image = frame.to_image().convert("RGB")
                original = image.size
                image.thumbnail((2560, 2560))
                words: list[Word] = []
                item = read_pixels(image, {"start_ms": ms, "frame": decoded}, "image", words)
                for region in tracker.split(image, original, item, words):
                    out.add(region)
                sampled.append(ms)
                retained += 1
                last, last_time = small, ms
        if video:
            out.metadata.update(
                sample_ms=sampled,
                checked_frames=checked,
                retained_frames=retained,
                region_tracks=tracker.serial,
            )
        if video and not decoded or not video and not samples:
            raise Problem("empty-stream")
        out.metadata["decoded_frames"] = decoded
        if audio:
            out.metadata["rms_dbfs"] = {
                str(sec): round(20 * math.log10(max(1, math.sqrt(e / n)) / 32768), 1)
                for sec, (e, n) in energies.items()
                if n
            }
            if asr:
                for mono in resampler.resample(None):
                    asr.feed(bytes(mono.planes[0])[: mono.samples * 2], None)
                asr.finish()
                for record in out.records:
                    if record.method == "asr":
                        record.where.update(audio_track=selected, stream=audio.index)
                out.warnings.append("experimental-asr")
            else:
                out.warnings.append("audio-analysis-only")
        return out
