"""Native text, captions and inert OOXML readers. No relationship resolution or formula evaluation."""

from __future__ import annotations

import json
import re
import stat
from pathlib import PurePosixPath
from zipfile import ZipFile

from defusedxml.ElementTree import fromstring

from .models import MAX_TEXT, Extraction, Observation, Problem

CODE = set(
    [
        "py",
        "pyw",
        "rs",
        "c",
        "h",
        "cc",
        "cpp",
        "hpp",
        "cs",
        "sh",
        "bash",
        "zsh",
        "go",
        "rb",
        "java",
        "kt",
        "scala",
        "ts",
        "js",
        "tsx",
        "jsx",
        "sql",
        "lua",
        "asm",
        "s",
        "v",
        "vhd",
        "swift",
        "php",
        "r",
        "jl",
        "pl",
        "ps1",
        "diff",
        "patch",
        "css",
        "dockerfile",
    ]
)
TEXT = set(
    [
        "txt",
        "rst",
        "adoc",
        "md",
        "markdown",
        "log",
        "tex",
        "csv",
        "tsv",
        "toml",
        "yaml",
        "yml",
        "json",
        "jsonl",
        "xml",
        "html",
        "htm",
        "ini",
        "cfg",
        "conf",
        "ipynb",
        "srt",
        "vtt",
    ]
)
CUE = re.compile(
    r"(?m)^(\d{1,3}:\d\d(?::\d\d)?[.,]\d{3})[ \t]+-->[ \t]+(\d{1,3}:\d\d(?::\d\d)?[.,]\d{3}).*$"
)


def milliseconds(value: str) -> int:
    stamp, ms = value.replace(",", ".").split(".")
    seconds = 0
    for part in stamp.split(":"):
        seconds = seconds * 60 + int(part)
    return seconds * 1000 + int(ms)


def text_file(data: bytes, ext: str) -> Extraction:
    encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    try:
        text = data.decode(encoding)
    except UnicodeError:
        raise Problem("unsupported-encoding") from None
    if "\x00" in text or any(ord(c) < 9 for c in text[:4096]):
        raise Problem("unsupported-binary")
    out = Extraction(ext if ext in CODE | TEXT else "unknown-text", metadata={"encoding": encoding})
    if ext in ("vtt", "srt"):
        normalized = text.replace("\r\n", "\n")
        for block in re.split(r"\n[ \t]*\n", normalized):
            cue = CUE.search(block)
            if not cue:
                if block.strip() and not block.startswith(("WEBVTT", "NOTE", "STYLE", "REGION")):
                    out.warnings.append("unparsed-cue")
                continue
            start, end = map(milliseconds, cue.groups())
            if end < start:
                raise Problem("invalid-time")
            out.add(
                Observation(
                    block[cue.end() :].strip("\n"), {"start_ms": start, "end_ms": end}, "subtitle"
                )
            )
        if not out.records:
            raise Problem("no-cues")
    elif ext == "ipynb":
        for i, cell in enumerate(json.loads(text)["cells"], 1):
            kind = "code" if cell["cell_type"] == "code" else "notebook"
            out.add(Observation("".join(cell["source"]), {"cell": i}, kind))
    else:
        kind = "code" if ext in CODE else "table" if ext in ("csv", "tsv") else "text"
        # Preserve whitespace within structured inputs, including unknown technical syntax.
        split = ext in ("txt", "md", "markdown", "rst", "adoc")
        lines = text.splitlines(keepends=True)
        start = 1
        length = 0
        fence = ""
        for n, line in enumerate(lines, 1):
            if split and line.lstrip().startswith(("```", "~~~")):
                marker = line.lstrip()[:3]
                fence = "" if marker == fence else fence or marker
            length += len(line)
            if n == len(lines) or length >= 65536 or (split and not fence and not line.strip()):
                raw = "".join(lines[start - 1 : n])
                if raw.strip():
                    item = Observation(raw, {"lines": [start, n]}, kind)
                    if out.format == "unknown-text":
                        item.issues.append("unknown-format")
                    out.add(item)
                start, length = n + 1, 0
    return out


def checked_members(z: ZipFile, budget: list[int]) -> list[str]:
    names = []
    seen = set()
    for entry in z.infolist():
        name = entry.filename
        path = PurePosixPath(name)
        if (
            path.is_absolute()
            or ".." in path.parts
            or "\\" in name
            or ":" in name
            or name in seen
            or len(name) > 1024
            or stat.S_ISLNK(entry.external_attr >> 16)
        ):
            raise Problem("unsafe-archive")
        if entry.flag_bits & 1:
            raise Problem("unsupported-encryption")
        seen.add(name)
        budget[0] -= entry.file_size
        budget[1] -= 1
        if (
            min(budget) < 0
            or entry.file_size > MAX_TEXT
            or entry.file_size > max(1, entry.compress_size) * 250
        ):
            raise Problem("archive-limit")
        if not entry.is_dir():
            names.append(name)
    return sorted(names)


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def content(node) -> str:
    if local(node.tag) in {"del", "moveFrom", "instrText", "script", "comment"}:
        return ""
    if local(node.tag) == "t":
        return node.text or ""
    if local(node.tag) in ("tab", "br", "cr"):
        return "\t" if local(node.tag) == "tab" else "\n"
    return "".join(content(child) for child in node)


def office(z: ZipFile, names: list[str]) -> Extraction | None:
    def parse(name):
        return fromstring(z.read(name), forbid_dtd=True)

    def numbered(pattern):
        return sorted((int(m[1]), s) for s in names if (m := re.fullmatch(pattern, s)))

    if "word/document.xml" in names:
        out = Extraction("docx")

        def paragraphs(node):
            if local(node.tag) in ("del", "moveFrom"):
                return
            if local(node.tag) == "p":
                yield node
            else:
                for child in node:
                    yield from paragraphs(child)

        for i, p in enumerate(paragraphs(parse("word/document.xml")), 1):
            if any(local(node.tag) in ("vanish", "webHidden") for node in p.iter()):
                out.warnings.append("hidden-paragraph-omitted")
                continue
            if body := content(p):
                out.add(Observation(body, {"paragraph": i}))
        return out
    if slides := numbered(r"ppt/slides/slide(\d+)\.xml"):
        out = Extraction("pptx")
        for number, name in slides:
            root = parse(name)
            if root.get("show") in ("0", "false"):
                out.warnings.append("hidden-slide-omitted")
                continue
            for i, shape in enumerate(root.findall(".//{*}sp"), 1):
                body = "\n".join(content(p) for p in shape.findall(".//{*}p"))
                if body:
                    out.add(Observation(body, {"slide_part": number, "shape": i}, "slide"))
        return out
    if sheets := numbered(r"xl/worksheets/sheet(\d+)\.xml"):
        out = Extraction("xlsx")
        strings = []
        if "xl/sharedStrings.xml" in names:
            strings = [content(si) for si in parse("xl/sharedStrings.xml")]
        total = 0
        for number, name in sheets:
            for row in parse(name).findall(".//{*}row"):
                if row.get("hidden") in ("1", "true"):
                    continue
                cells = {}
                for cell in row.findall("{*}c"):
                    field = {}
                    value = cell.findtext("{*}v")
                    if value is not None:
                        if cell.get("t") == "s" and not value.isdecimal():
                            raise Problem("invalid-string-index")
                        field["value"] = strings[int(value)] if cell.get("t") == "s" else value
                    if cell.get("t") == "inlineStr":
                        field["value"] = content(cell)
                    if (formula := cell.findtext("{*}f")) is not None:
                        field["formula"] = formula
                    if field:
                        total += sum(map(len, field.values()))
                        if total > MAX_TEXT:
                            raise Problem("table-limit")
                        cells[cell.attrib["r"]] = field
                if cells:
                    out.add(
                        Observation(
                            json.dumps(cells, ensure_ascii=False),
                            {"sheet_part": number, "row": row.get("r")},
                            "table",
                            "structured",
                        )
                    )
        return out
    return None
