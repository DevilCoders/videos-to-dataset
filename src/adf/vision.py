"""Local pixel evidence, selective page OCR and bounded temporal sampling."""

from __future__ import annotations

import base64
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
    check_size(*image.size)
    image = image.convert("RGB")
    image.thumbnail((2560, 2560))
    where = dict(where, pixels=list(image.size))
    item = Observation("", where, kind, "ocr")
    thumbnail = image.copy()
    thumbnail.thumbnail((640, 480))
    buf = io.BytesIO()
    thumbnail.save(buf, "JPEG", quality=87)
    item.preview = base64.b64encode(buf.getvalue()).decode()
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
    lines: dict[tuple[str, str, str], list[str]] = {}
    for row in csv.DictReader(
        io.StringIO(proc.stdout.decode()), delimiter="\t", quoting=csv.QUOTE_NONE
    ):
        if row["level"] != "5" or not row["text"].strip():
            continue
        key = (row["block_num"], row["par_num"], row["line_num"])
        lines.setdefault(key, []).append(row["text"])
        item.boxes.append(
            [int(row[k]) for k in ("left", "top", "width", "height")] + [round(float(row["conf"]))]
        )
    item.raw = "\n".join(" ".join(line) for line in lines.values())
    if item.boxes:
        item.confidence = round(sum(b[-1] for b in item.boxes) / len(item.boxes) / 100, 4)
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
    return ImageStat.Stat(delta).mean[0] >= 3 or sum(delta.histogram()[60:]) >= 12


def media(stream: BinaryIO, ext: str) -> Extraction:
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
        audio = next(iter(container.streams.audio), None)
        if video:
            check_size(video.width, video.height)
            video.thread_count = 2
            out.metadata.update(width=video.width, height=video.height)
        if not (video or audio):
            raise Problem("no-media-stream")
        samples = 0
        last = None
        last_time = 0
        next_check = -1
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
                next_check = ms + 500
                small = frame.reformat(width=160, height=90, format="rgb24").to_image().convert("L")
                if last is not None and ms - last_time < 30000 and not changed(last, small):
                    continue
                if retained >= 300:
                    out.warnings.append("frame-limit")
                    break
                out.add(recognize(frame.to_image(), {"start_ms": ms, "frame": decoded}, "image"))
                retained += 1
                last, last_time = small, ms
            if out.warnings:
                break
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
                out.warnings.append("experimental-asr")
            else:
                out.warnings.append("audio-analysis-only")
        return out
