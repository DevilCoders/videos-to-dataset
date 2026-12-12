import json
import random

import pytest

from adf.bundle import audit, checksum, export, line, split_for, validate
from adf.engine import ingest
from adf.models import Problem, digest
from adf.overlap import Index, signature


def passage(change):
    words = [f"term{i}" for i in range(90)]
    words[30] = change
    return " ".join(words)


def variants(project, tmp_path):
    base = passage("alpha")
    first = split_for(digest(base))
    different = next(
        passage(f"version{i}")
        for i in range(200)
        if split_for(digest(passage(f"version{i}"))) != first
    )
    for folder, text in (("x", base), ("y", different)):
        directory = tmp_path / folder
        directory.mkdir()
        (directory / "source.txt").write_text(text)
        ingest(project, [directory])
    for row in project.records():
        project.decide(row["id"], "approved")
        project.rights(row["source"], "granted")
    return base, different


def test_preserves_variants_but_groups_release(project, tmp_path):
    variants(project, tmp_path)
    assert audit(project)["variants"] == 1
    dest = tmp_path / "release"
    meta = export(project, dest)
    assert meta["schema"] == "adf.text/2"
    assert sorted(meta["counts"].values()) == [0, 0, 2]
    rows = list(map(json.loads, (dest / "lineage.jsonl").read_text().splitlines()))
    assert rows[0]["id"] != rows[1]["id"] and rows[0]["group"] == rows[1]["group"]
    assert validate(dest) == meta


def test_independent_split_validation(project, tmp_path):
    variants(project, tmp_path)
    dest = tmp_path / "release"
    manifest = export(project, dest)
    shard = next(dest.glob("*-*.jsonl"))
    first, second = shard.read_bytes().splitlines(keepends=True)
    split = shard.name.split("-")[0]
    other = "train" if split != "train" else "test"
    extra = dest / f"{other}-000000.jsonl"
    extra.write_bytes(second)
    shard.write_bytes(first)
    for path in (shard, extra):
        manifest["files"][path.name] = checksum(path)
    manifest["counts"][other] = manifest["counts"][split] = 1
    (dest / "manifest.adf.json").write_bytes(line(manifest))
    with pytest.raises(Problem, match="cross-split-overlap"):
        validate(dest)


def test_holdout_blocks_and_requires_replay(project, tmp_path):
    variants(project, tmp_path)
    ref = tmp_path / "private.jsonl"
    ref.write_bytes(line({"text": passage("holdout")}))
    result = audit(project, holdout=ref)
    assert result["holdout_hits"] == 2 and sorted(result["hit_record_ids"]) == [1, 2]
    dest = tmp_path / "release"
    with pytest.raises(Problem, match="benchmark-overlap"):
        export(project, dest, holdout=ref)
    assert not dest.exists() and not project.history("exports")
    ref.write_bytes(line({"text": "unused reference sentence"}))
    meta = export(project, dest, holdout=ref)
    assert meta["overlap"]["reference_sha256"] == checksum(ref)
    assert all(
        "unused reference" not in p.read_text() and ref.name not in p.read_text()
        for p in dest.iterdir()
    )
    assert validate(dest, holdout=ref) == meta
    ref.write_text('{"text":"changed"}')
    for missing in (None, ref):
        with pytest.raises(Problem, match="matching-holdout-required"):
            validate(dest, holdout=missing)


@pytest.mark.parametrize("data", ["", "{}", "null", '{"text":1}', "bad", '{"text":"  "}'])
def test_invalid_benchmark(project, tmp_path, data):
    path = tmp_path / "bad.jsonl"
    path.write_text(data)
    with pytest.raises(Problem, match="holdout"):
        audit(project, holdout=path)


def test_prefix_search_matches_brute_force():
    rng = random.Random(44)
    prior = []
    with Index() as index:
        for i in range(60):
            replacement = rng.sample(range(80), rng.randint(1, 6))
            words = [f"word{j}" if j not in replacement else f"edit{i}" for j in range(80)]
            text = " ".join(words)
            _, grams = signature(text)
            expected = {
                str(j)
                for j, other in enumerate(prior)
                if len(grams & other) * 100 >= 82 * len(grams | other)
            }
            assert index.add(text, str(i)) == expected
            prior.append(grams)
        assert not index.add("HELLO  world!", "first")
        assert index.add("hello\nworld !", "second") == {"first"}
        assert not index.add("hello world?", "third")


def test_legacy_manifest(project, tmp_path):
    variants(project, tmp_path)
    dest = tmp_path / "legacy"
    meta = export(project, dest)
    meta.pop("overlap")
    meta["schema"] = "adf.text/1"
    (dest / "manifest.adf.json").write_bytes(line(meta))
    assert validate(dest) == meta


def test_reference_must_be_unambiguous(project, tmp_path):
    path = tmp_path / "repeat.jsonl"
    path.write_text('{"text":"first","text":"second"}')
    with pytest.raises(Problem, match="duplicate-holdout-key"):
        audit(project, holdout=path)


def test_limit_fails_closed(monkeypatch, project, tmp_path):
    import adf.overlap

    variants(project, tmp_path)
    monkeypatch.setattr(adf.overlap, "MAX_SHINGLES", 3)
    with pytest.raises(Problem, match="shingle-limit"):
        export(project, tmp_path / "output")
    assert not (tmp_path / "output").exists()
