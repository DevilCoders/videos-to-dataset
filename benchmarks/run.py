"""Small reproducible CPU benchmark. Creates generated fixtures in an isolated temp project."""

import json
import platform
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from adf.bundle import export
from adf.engine import ingest, pipeline
from adf.speech import installed
from adf.store import Project


def elapsed(start):
    return round(time.perf_counter() - start, 4)


def word_edits(ref, hyp):
    cost = list(range(len(hyp) + 1))
    for i, word in enumerate(ref, 1):
        next_cost = [i]
        for j, other in enumerate(hyp, 1):
            next_cost.append(min(cost[j] + 1, next_cost[-1] + 1, cost[j - 1] + int(word != other)))
        cost = next_cost
    return cost[-1]


def bench(root):
    data = root / "data"
    data.mkdir()
    with Project(root / "project") as project:
        for i in range(10):
            (data / f"lesson{i}.txt").write_text(
                "\n\n".join(
                    [
                        f"Lesson {i} example {j}. A vector has magnitude and direction."
                        for j in range(100)
                    ]
                    + ["Please subscribe!", "Shared statement."]
                )
            )
        start = time.perf_counter()
        job = ingest(project, [data])
        cold = elapsed(start)
        assert not job["errors"] and job["done"] == 10
        start = time.perf_counter()
        assert ingest(project, [data])["cached"] == 10
        warm = elapsed(start)
        rejected = project.records(state="rejected")
        assert len(rejected) == 10 and all(r["excerpt"] == "Please subscribe!" for r in rejected)
        for source in project.sources():
            project.rights(source["id"], "granted")
        pending = project.records(state="pending", limit=2000)
        assert len(pending) == 1010
        for row in pending:
            project.decide(row["id"], "approved")
        start = time.perf_counter()
        manifest = export(project, root / "bundle", shard_size=200)
        publish = elapsed(start)
        assert sum(manifest["counts"].values()) == 1001
        report = {
            "platform": platform.platform(),
            "python": platform.python_version(),
            "pipeline": json.loads(pipeline()),
            "cold_s": cold,
            "cached_s": warm,
            "export_and_validation_s": publish,
            "stats": project.stats(),
        }
        if (
            installed()
            and shutil.which("ffmpeg")
            and "flite" in subprocess.check_output(["ffmpeg", "-v", "error", "-filters"], text=True)
        ):
            speech = root / "fixture.wav"
            ref = "the quick brown fox jumps over the lazy dog"
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    f"flite=text='{ref}':voice=slt",
                    "-ar",
                    "16000",
                    str(speech),
                ],
                check=True,
            )
            start = time.perf_counter()
            assert ingest(project, [speech])["errors"] == 0
            hyp = " ".join(r["excerpt"] for r in project.records(state="pending"))
            report["speech"] = {
                "seconds": elapsed(start),
                "reference": ref,
                "observed": hyp,
                "edits": word_edits(ref.split(), hyp.split()),
                "words": len(ref.split()),
            }
        return report


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(bench(Path(tmp)), indent=2))
