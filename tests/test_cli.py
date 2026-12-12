import json
import subprocess
import sys
from pathlib import Path

from test_media import encrypted


def run(tmp_path, *args, code=0, stdin=None):
    cmd = [str(Path(sys.executable).with_name("adf")), "--json", "-p", str(tmp_path / "db"), *args]
    proc = subprocess.run(cmd, capture_output=True, text=True, input=stdin, check=False)
    assert proc.returncode == code, proc
    assert "\033" not in proc.stdout + proc.stderr
    if stdin:
        assert stdin.strip() not in proc.stdout + proc.stderr
    if code in (1, 2):
        assert not proc.stdout
        return json.loads(proc.stderr)
    assert not proc.stderr
    return json.loads(proc.stdout)


def test_automation(tmp_path):
    src = tmp_path / "lecture.md"
    src.write_text("Evidence only.")
    assert run(tmp_path, "ingest", src)["done"] == 1
    assert run(tmp_path, "search", "Evidence")[0]["id"] == 1
    assert run(tmp_path, "inspect", "1")["state"] == "pending"
    run(tmp_path, "review", "1", "approved")
    assert run(tmp_path, "export", tmp_path / "out", code=1)["error"] == "training-rights-required"
    run(tmp_path, "rights", "1", "granted")
    run(tmp_path, "export", tmp_path / "out")
    assert run(tmp_path, "validate", tmp_path / "out")["evidence"] == 1
    assert run(tmp_path, "review", "1", "oops", code=2)["exit"] == 2


def test_password_stdin(tmp_path):
    path = encrypted(tmp_path, "sentinel-adf-123")
    assert run(tmp_path, "ingest", path, code=3)["errors"] == 1
    run(tmp_path, "ingest", "--password-stdin", path, code=3, stdin="wrong-value\n")
    assert run(tmp_path, "sources")[0]["status"] == "wrong-password"
    run(tmp_path, "ingest", "--password-stdin", path, stdin="sentinel-adf-123\n")
    assert run(tmp_path, "inspect", "1")["clean"] == "Matrix multiplication"


def test_benchmark_gate(tmp_path):
    source = tmp_path / "notes.txt"
    source.write_text("A  shared example.")
    ref = tmp_path / "holdout.jsonl"
    ref.write_text('{"text":"a shared example."}\n')
    run(tmp_path, "ingest", source)
    run(tmp_path, "review", "1", "approved")
    run(tmp_path, "rights", "1", "granted")
    assert run(tmp_path, "audit", "--holdout", ref, code=4)["holdout_hits"] == 1
    assert (
        run(tmp_path, "export", tmp_path / "out", "--holdout", ref, code=1)["error"]
        == "benchmark-overlap"
    )
