import json

import pytest

from adf.bundle import checksum, export, line, validate
from adf.engine import ingest
from adf.models import Problem, digest


def source(project, tmp_path):
    path = tmp_path / "course.txt"
    path.write_text("Euler\n\nFermat")
    ingest(project, [path])
    project.decide(1, "approved")


def test_gates(project, tmp_path):
    dest = tmp_path / "dataset"
    with pytest.raises(Problem, match="no-approved-records"):
        export(project, dest)
    source(project, tmp_path)
    for status in ("unknown", "denied"):
        project.rights(1, status)
        with pytest.raises(Problem, match="training-rights-required"):
            export(project, dest)
    assert not dest.exists() and not project.history("exports")
    project.rights(1, "granted")
    raw = "secret=sentinel"
    project.db.execute("UPDATE records SET clean=?,hash=? WHERE id=1", (raw, digest(raw)))
    with pytest.raises(Problem, match="sensitivity"):
        export(project, dest)
    assert not dest.exists() and not list(tmp_path.glob(".adf-*"))


def test_cross_folder_clusters_and_splits(project, tmp_path):
    for folder, text in (("x", "A\n\nB"), ("y", "B\n\nC"), ("z", "C\n\nD")):
        path = tmp_path / folder
        path.mkdir()
        (path / "course.txt").write_text(text)
        ingest(project, [path])
    for row in project.records():
        project.decide(row["id"], "approved")
        project.rights(row["source"], "granted")
    assert len(project.clusters()) == 2
    one, two = tmp_path / "one", tmp_path / "two"
    a = export(project, one, shard_size=1)
    b = export(project, two, shard_size=1)
    assert validate(one) == a == b
    assert {f.name: f.read_bytes() for f in one.iterdir()} == {
        f.name: f.read_bytes() for f in two.iterdir()
    }
    assert a["evidence"] == 6 and sum(a["counts"].values()) == 4
    evidence = [json.loads(row) for row in (one / "lineage.jsonl").read_text().splitlines()]
    assert len({r["group"] for r in evidence}) == 1
    assert sum(r["canonical"] for r in evidence) == 4
    assert all(str(tmp_path) not in f.read_text() for f in one.iterdir())
    with pytest.raises(Problem, match="destination-exists"):
        export(project, one)


@pytest.mark.parametrize("attack", ["hash", "rights", "canonical", "split", "extra", "schema"])
def test_tampering(project, tmp_path, attack):
    source(project, tmp_path)
    project.rights(1, "granted")
    dest = tmp_path / "bundle"
    manifest = export(project, dest)
    side = dest / "lineage.jsonl"
    row = json.loads(side.read_text())
    if attack == "extra":
        (dest / "extra").touch()
    elif attack == "schema":
        manifest["schema"] = "invalid"
    else:
        row[attack] = {"hash": "bad", "rights": "denied", "canonical": False, "split": "other"}[
            attack
        ]
        side.write_bytes(line(row))
        if attack != "hash":
            manifest["files"][side.name] = checksum(side)
    (dest / "manifest.adf.json").write_bytes(line(manifest))
    with pytest.raises(Problem, match="invalid-dataset"):
        validate(dest)


def test_composition_filter(project, tmp_path):
    source(project, tmp_path)
    project.rights(1, "granted")
    project.decide(2, "approved")
    project.label(2, "math")
    meta = export(project, tmp_path / "out", label="math", minimum=100)
    assert meta["evidence"] == 1
    shard = next((tmp_path / "out").glob("*-*.jsonl"))
    assert json.loads(shard.read_text()) == {"id": digest("Fermat"), "text": "Fermat"}


def test_preview_matches_release(project, tmp_path):
    from adf.bundle import compose

    source(project, tmp_path)
    assert compose(project) == {"examples": 1, "observations": 1, "sources": 1, "missing_rights": 1}
    project.rights(1, "granted")
    assert compose(project)["missing_rights"] == 0
    assert compose(project, label="unrelated")["examples"] == 0
    assert compose(project)["examples"] == sum(export(project, tmp_path / "ok")["counts"].values())


def test_approval_is_bound_to_reviewed_payload(project, tmp_path):
    source(project, tmp_path)
    original = project.detail(1)["hash"]
    project.cleanup(1, "verbatim")
    with pytest.raises(Problem, match="stale-review"):
        project.decide(1, "approved", expected=original)
    project.db.execute(
        "UPDATE records SET clean=?,hash=?,state='approved' WHERE id=1",
        ("unobserved", digest("unobserved")),
    )
    project.rights(1, "granted")
    with pytest.raises(Problem, match="invalid-dataset"):
        export(project, tmp_path / "fabrication")
