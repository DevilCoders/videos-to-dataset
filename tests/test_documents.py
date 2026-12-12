import io
import json
import stat
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import pytest
from defusedxml.common import DTDForbidden

from adf.documents import text_file
from adf.models import Problem
from adf.worker import extract


def archive(entries):
    buf = io.BytesIO()
    with ZipFile(buf, "w", compression=ZIP_DEFLATED) as z:
        for name, value in entries.items():
            z.writestr(name, value)
    return buf.getvalue()


def unpack(entries):
    return extract(io.BytesIO(archive(entries)), "zip")


def test_notebook_and_nested_archive():
    notebook = json.dumps(
        {
            "cells": [
                {"cell_type": "code", "source": ["if a:\n", "    print(a)"], "outputs": ["ignore"]}
            ]
        }
    )
    doc = unpack({"notes.zip": archive({"lab/demo.ipynb": notebook}), "other.bin": b"\x00\x01"})
    (record,) = doc.records
    assert record.raw == "if a:\n    print(a)"
    assert record.where["cell"] == 1
    assert [i["name"] for i in record.where["members"]] == ["notes.zip", "lab/demo.ipynb"]
    assert doc.warnings == ["unsupported-binary"]


@pytest.mark.parametrize(
    "name", ["../escape", "a/../../escape", "/absolute", r"..\relative", "C:/root"]
)
def test_traversal(name):
    with pytest.raises(Problem, match="unsafe-archive"):
        unpack({name: "no"})


def test_archive_quotas():
    link = ZipInfo("link")
    link.external_attr = (stat.S_IFLNK | 0o777) << 16
    with pytest.raises(Problem, match="unsafe-archive"):
        unpack({link: "target"})
    with pytest.raises(Problem, match="archive-limit"):
        unpack({"huge": "A" * 200000})
    inner = archive({"a": "ok"})
    for _ in range(2):
        inner = archive({"nested.zip": inner})
    with pytest.raises(Problem, match="archive-depth"):
        unpack({"outer.zip": inner})


def test_word_drops_deleted_hidden():
    doc = unpack(
        {
            "word/document.xml": """<doc><p><t>Hello</t><del><t>deleted</t></del><t> world</t></p>
             <p><r><vanish/><t>hidden</t></r></p></doc>""",
            "word/comments.xml": "ignore",
        }
    )
    assert [r.raw for r in doc.records] == ["Hello world"]
    assert doc.warnings == ["hidden-paragraph-omitted"]
    with pytest.raises(DTDForbidden):
        unpack({"word/document.xml": "<!DOCTYPE test><p/>"})


def test_slide_and_sheet():
    doc = unpack(
        {
            f"ppt/slides/slide{i}.xml": f"<slide><sp><p><t>Page {i}</t></p></sp></slide>"
            for i in (12, 2)
        }
    )
    assert [r.where for r in doc.records] == [{"slide_part": i, "shape": 1} for i in (2, 12)]
    sheet = unpack(
        {
            "xl/sharedStrings.xml": "<sst><si><t>Speed</t></si></sst>",
            "xl/worksheets/sheet2.xml": """<sheet><row r="2"><c r="A2" t="s"><v>0</v></c>
            <c r="B2"><f>2+3</f><v>5</v></c></row></sheet>""",
        }
    )
    (row,) = sheet.records
    assert json.loads(row.raw) == {"A2": {"value": "Speed"}, "B2": {"formula": "2+3", "value": "5"}}
    assert row.where == {"sheet_part": 2, "row": "2"}


def test_cues():
    data = b"WEBVTT\n\n00:01.100 --> 00:02.500 align:start\nProof\nstep 1\n\n00:03.200 --> 00:04.100\nResult"
    a, b = text_file(data, "vtt").records
    assert a.where == {"start_ms": 1100, "end_ms": 2500} and a.raw == "Proof\nstep 1"
    assert b.raw == "Result"
    with pytest.raises(Problem, match="invalid-time"):
        text_file(b"00:02.000 --> 00:01.000\nInvalid", "vtt")


def test_extension_adapter_with_nested_source(monkeypatch):
    from adf import worker

    def custom(source):
        assert source.password is None
        return worker.Extraction("custom", metadata={"size": len(source.stream.read())})

    adapter = worker.Adapter(
        "lesson", frozenset({"lesson"}), lambda ext, magic: magic.startswith(b"Lesson!"), custom
    )
    monkeypatch.setattr(worker, "ADAPTERS", (adapter, *worker.ADAPTERS))
    output = worker.extract(io.BytesIO(b"Lesson!"), "unknown", password="unrelated")
    assert output.format == "custom" and output.metadata["size"] == 7
    assert unpack({"novel.lesson": b"Lesson!"}).metadata == {"members": 1}
