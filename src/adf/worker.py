"""One disposable, resource-limited process per source. Only JSON crosses the boundary."""

import io
import json
import os
import stat
import sys
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import BinaryIO
from zipfile import ZipFile

from .documents import CODE, TEXT, checked_members, office, text_file
from .models import MAX_INPUT, MAX_RESULT, MAX_TEXT, Extraction, Problem, canonical, digest
from .vision import CONTAINERS, IMAGE, media, pdf, picture


@dataclass(frozen=True)
class Input:
    stream: BinaryIO
    ext: str
    depth: int
    budget: list[int]
    password: str | None = None
    audio_track: int | None = None


@dataclass(frozen=True)
class Adapter:
    name: str
    extensions: frozenset[str]
    detect: Callable[[str, bytes], bool]
    read: Callable[[Input], Extraction]


def collection(source: Input) -> Extraction:
    stream, ext, depth, budget = source.stream, source.ext, source.depth, source.budget
    if depth >= 3:
        raise Problem("archive-depth")
    with ZipFile(stream) as z:
        names = checked_members(z, budget)
        structured = office(z, names)
        if structured:
            return structured
        if ext in {"docx", "xlsx", "pptx"}:
            raise Problem("missing-office-parts")
        out = Extraction("zip", metadata={"members": len(names)})
        for name in names:
            data = z.read(name)
            try:
                nested = extract(
                    io.BytesIO(data),
                    Path(name).suffix.lower()[1:],
                    depth=depth + 1,
                    budget=budget,
                )
            except Problem as exc:
                if str(exc).startswith(("unsupported-", "password-")):
                    out.warnings.append(str(exc))
                    continue
                raise
            out.warnings.extend(nested.warnings)
            for record in nested.records:
                record.where.setdefault("members", []).insert(
                    0, {"name": name, "sha256": digest(data)}
                )
                out.add(record)
        return out


def native(source: Input) -> Extraction:
    data = source.stream.read(MAX_TEXT + 1)
    if len(data) > MAX_TEXT:
        raise Problem("text-limit")
    return text_file(data, source.ext)


def is_media(ext: str, magic: bytes) -> bool:
    # .ts also denotes TypeScript. Require synchronized transport packets.
    return ext in CONTAINERS and (ext != "ts" or magic[0:1] == magic[188:189] == b"G")


PACKAGES = frozenset({"zip", "docx", "xlsx", "pptx"})
PDF = Adapter(
    "pdf",
    frozenset({"pdf"}),
    lambda ext, b: b.startswith(b"%PDF-") or ext == "pdf",
    lambda source: pdf(source.stream, source.password),
)
ADAPTERS = (
    PDF,
    Adapter(
        "packages",
        PACKAGES,
        lambda ext, b: b.startswith(b"PK\x03\x04") or ext in PACKAGES,
        collection,
    ),
    Adapter(
        "image OCR",
        frozenset(IMAGE),
        lambda ext, b: ext in IMAGE or b.startswith((b"\x89PNG", b"\xff\xd8\xff")),
        lambda source: picture(source.stream),
    ),
    Adapter(
        "sampled media",
        frozenset(CONTAINERS),
        is_media,
        lambda source: media(source.stream, source.ext, source.audio_track),
    ),
    Adapter("native or plain text", frozenset(CODE | TEXT), lambda ext, b: True, native),
)
CAPABILITIES = {reader.name: sorted(reader.extensions) for reader in ADAPTERS}


def extract(
    stream: BinaryIO,
    ext: str,
    password: str | None = None,
    *,
    audio_track: int | None = None,
    depth: int = 0,
    budget: list[int] | None = None,
) -> Extraction:
    magic = stream.read(1024)
    stream.seek(0)
    if budget is None:
        budget = [64 * 1024**2, 2048]
    reader = next(a for a in ADAPTERS if a.detect(ext, magic))
    return reader.read(
        Input(stream, ext, depth, budget, password if reader is PDF else None, audio_track)
    )


def main():
    if sys.platform == "linux":
        import resource

        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        resource.setrlimit(resource.RLIMIT_AS, (3 * 1024**3, 3 * 1024**3))
        resource.setrlimit(resource.RLIMIT_CPU, (600, 610))
    args = json.load(sys.stdin)
    path = Path(args["path"])
    try:
        fd = os.open(
            path,
            os.O_RDONLY
            | getattr(os, "O_NOFOLLOW", 0)
            | getattr(os, "O_NONBLOCK", 0)
            | getattr(os, "O_BINARY", 0),
        )
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_INPUT:
            raise Problem("input-limit")
        with os.fdopen(fd, "rb") as stream:
            out = extract(
                stream,
                path.suffix.lower()[1:],
                args.get("password"),
                audio_track=args.get("audio_track"),
            )
            result = canonical(asdict(out)).encode()
            if len(result) > MAX_RESULT:
                raise Problem("result-limit")
    except Problem as exc:
        result = canonical({"error": str(exc)}).encode()
    except PermissionError:
        result = b'{"error":"permission-denied"}'
    except Exception:
        result = b'{"error":"invalid-or-unsupported"}'
    sys.stdout.buffer.write(result)


if __name__ == "__main__":
    main()
