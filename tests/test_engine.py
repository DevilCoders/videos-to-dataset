import pytest

from adf.engine import discover, ingest
from adf.models import Problem


def test_incremental_recovery(project, tmp_path):
    inputs = tmp_path / "course"
    inputs.mkdir()
    a = inputs / "chapter2.odd"
    a.write_text("∫ velocity Δt")
    b = inputs / "chapter10.py"
    b.write_bytes(b"def f(x):\r\n    return x + 2\r\n")
    (inputs / ".env").write_text("private")
    (inputs / "shortcut").symlink_to(b)
    assert discover([inputs, b], project.root) == [a, b]
    with pytest.raises(Problem):
        discover([inputs / "shortcut"], project.root)
    job = ingest(project, [inputs])
    assert job["errors"] == 0 and job["done"] == 2
    assert "unknown-format" in project.detail(1)["reasons"]
    assert "math" in project.detail(1)["labels"]
    assert project.detail(2)["raw"] == b.read_bytes().decode()
    assert project.detail(2)["clean"] == "def f(x):\n    return x + 2\n"
    project.rights(2, "granted")
    project.decide(2, "approved")
    assert ingest(project, [inputs])["cached"] == 2
    assert project.detail(2)["state"] == "approved"
    b.write_text("print(3)")
    assert ingest(project, [inputs])["cached"] == 1
    with pytest.raises(Problem):
        project.decide(2, "approved")
    assert project.detail(3)["rights"] == "unknown"
    assert project.detail(3)["state"] == "pending"


def test_quarantine_and_review(project, tmp_path):
    file = tmp_path / "lecture.md"
    file.write_text(
        "Please subscribe now\n\nSubscribe is a message queue API.\n\n"
        "API_KEY = sample_sentinel\n\nstudent@example.org\n\n"
        "HTTP/1.1 200 OK\n\nInformation on ransomware."
    )
    ingest(project, [file])
    assert project.detail(1)["state"] == "rejected"
    project.decide(1, "pending")
    project.label(1, "science/physics")
    assert project.records(label="science/physics")[0]["id"] == 1
    project.label(1, "science/physics", remove=True)
    assert not project.records(label="science/physics")
    assert "protocol" in project.detail(5)["labels"]
    assert project.stats()["blocked"] == 3
    for rid in (3, 4, 6):
        assert project.detail(rid)["raw"] == ""
        with pytest.raises(Problem, match="quarantined"):
            project.decide(rid, "approved")
    assert all(
        b"sample_sentinel" not in p.read_bytes() for p in project.root.glob("project.sqlite*")
    )


def test_cancel_then_resume(project, tmp_path):
    inputs = []
    for i in range(3):
        file = tmp_path / f"lesson{i}.txt"
        file.write_text(f"Lesson {i}")
        inputs.append(file)
    project.db.execute("INSERT INTO jobs(state,total) VALUES('running',1)")
    job = ingest(project, inputs, cancel=lambda: bool(project.stats()["records"]))
    assert job["state"] == "cancelled" and job["done"] == 1
    assert project.history("jobs")[1]["state"] == "interrupted"
    assert ingest(project, inputs)["cached"] == 1
    assert len(project.sources()) == 3


def test_bad_files_do_not_stop_batch(project, tmp_path):
    broken = tmp_path / "a.pdf"
    broken.write_bytes(b"no PDF")
    good = tmp_path / "b.txt"
    good.write_text("ok")
    result = ingest(project, [broken, good])
    assert result["errors"] == 1 and result["done"] == 2
    assert project.sources()[0]["status"] == "corrupt-pdf"
    assert project.detail(1)["clean"] == "ok"


def test_cleanup_restores_and_resets(project, tmp_path):
    path = tmp_path / "lecture.txt"
    path.write_text(
        "Please subscribe!\nMatrix operations\nThanks for watching.\n\n"
        "Subscribe is a message queue API.\n\nSubscribe to the topic.\n\n"
        "Subscribe!\nimport math"
    )
    ingest(project, [path])
    assert project.detail(1)["clean"] == "Matrix operations"
    for r in project.records():
        assert r["state"] == "pending"
    assert project.detail(4)["clean"] == "Subscribe!\nimport math"
    project.decide(1, "approved")
    project.cleanup(1, "verbatim")
    row = project.detail(1)
    assert row["clean"] == row["raw"] and row["state"] == "pending"
    project.cleanup(1, "balanced")
    assert project.detail(1)["clean"] == "Matrix operations"
    assert project.detail(1)["audit"][-1]["action"] == "balanced"
