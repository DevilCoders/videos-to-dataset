# Implementation status • 0.1.0, unreleased

Base revision `617e502` on upstream master. The original checkout contained requirements, design and README only. This phase implements a working Linux desktop, CLI and shared offline engine. It is suitable for supervised evaluation. Production qualification is outstanding. See the [matrix](REQUIREMENTS.md) for all 73 IDs.

## What runs

- Recursive ingestion with per-source worker isolation, SHA-256 checkpoints, cancellation and retry. Local SQLite project shared between clients.
- Native document and caption readers, bounded ZIP processing, encrypted PDF retry, sampled video, audio levels, local word-box OCR and optional experimental US English speech. See [specific boundaries](docs/processing.md).
- Raw/clean comparison, verbatim restoration, tagged evidence, quarantine, explicit review and rights decisions. Source timelines include same-stem subtitle cues. UI offers two themes, drag and drop, job controls, host CPU/RAM/disk readings and an export selection preview.
- Exact clusters, composition, grouped splits, deterministic JSONL shards, checksums and separate evidence links. No production authorization is implied by validation.

## Evidence from this session

Linux x86-64, Python 3.12.14, UV 0.13.9, Qt 6.12.1, Tesseract 5.5.0 English, FFmpeg 7.1.5. `uv lock --check`, Ruff lint and format checks and Mypy over 14 source files passed. `pytest -ra` collected 34 cases, all passed, none skipped. Includes subprocess CLI, isolated PDF credentials, generated MP4 and WAV, and native Qt offscreen interactions. [Dashboard screenshot](docs/workstation.png) was rendered from a temporary six-file generated lesson. No third-party corpus was used.

Built a wheel, installed it in a fresh environment with only core dependencies, ran it outside the checkout, and verified ingestion through validated one-row export. Initial installation needed registry access for a dependency absent from the offline cache. Offline operation requires installed dependencies. [Benchmark](PERFORMANCE.md) repeated successfully with 1,001 distinct examples. Speech remains experimental at four word errors in one nine-word generated phrase. No hardware acceleration, real display interaction, remote CI run, cross-platform package, held-out accuracy, large-scale soak test or adversarial sandbox audit was verified.

## Next session

1. Read AGENTS.md, specifications and design references, these notes, the [architecture](ARCHITECTURE.md), [ADR](docs/adr/0001-local-core.md) and [roadmap](ROADMAP.md). Inspect the checkout and rerun [checks](TESTING.md). Preserve existing contracts and decisions.
2. Prioritize requirements 5–8, 13–14, 27 and 31. Extend `tests/test_media.py` with a generated mixed lesson containing brief edits, a persistent overlay, two technical regions, a timed caption and a deliberate unrelated cue. Store authorized annotations in source code. Measure change recall, false rejection, CER, WER and temporal error independently.
3. Add source-linked region tracks and seekable review to the existing inspector and timeline. Keep original pixel coordinates and timestamps across crops. Compare an explicitly installed, hash-verified stronger local ASR backend on the same fixtures before enabling any new default. Stop short of auto-approving estimates.
4. Address worker process-tree containment, mixed native/scanned PDF pages, missing inputs and source lifecycle, multi-client edit races, schema migration, persistent split assignments and near-duplicate leakage before release. Add a test for every new gate.
5. Update traceability, limitations and measurements. Do not equate implementation of a single fixture with completion of the full mixed course, defensive security or archive scenarios.
