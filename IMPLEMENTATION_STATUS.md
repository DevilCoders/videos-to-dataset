# Implementation status • 0.3.0, unreleased

Base revision `617e502` on upstream master. The original checkout contained requirements, design and README only. The first phase, published to master as b0b18ea, implements a working Linux desktop, CLI and shared offline engine. It is suitable for supervised evaluation. Production qualification is outstanding. See the [matrix](REQUIREMENTS.md) for all 73 IDs.

## What runs

- Recursive ingestion with per-source worker isolation, SHA-256 checkpoints, cancellation and retry. Local SQLite project shared between clients.
- Native document and caption readers, bounded ZIP processing, encrypted PDF retry, sampled video, audio levels, local word-box OCR and optional experimental US English speech. See [specific boundaries](docs/processing.md).
- Raw/clean comparison, verbatim restoration, tagged evidence, quarantine, explicit review and rights decisions. Source timelines include same-stem subtitle cues. UI offers two themes, drag and drop, job controls, host CPU/RAM/disk readings and an export selection preview.
- Exact clusters, composition, grouped splits, deterministic JSONL shards, checksums and separate evidence links. No production authorization is implied by validation.

## Evidence from the initial phase

Linux x86-64, Python 3.12.14, UV 0.13.9, Qt 6.12.1, Tesseract 5.5.0 English, FFmpeg 7.1.5. `uv lock --check`, Ruff lint and format checks and Mypy over 14 source files passed. `pytest -ra` collected 34 cases, all passed, none skipped. Includes subprocess CLI, isolated PDF credentials, generated MP4 and WAV, and native Qt offscreen interactions. [Dashboard screenshot](docs/workstation.png) was rendered from a temporary six-file generated lesson. No third-party corpus was used.

Built a wheel, installed it in a fresh environment with only core dependencies, ran it outside the checkout, and verified ingestion through validated one-row export. Initial installation needed registry access for a dependency absent from the offline cache. Offline operation requires installed dependencies. [Benchmark](PERFORMANCE.md) repeated successfully with 1,001 distinct examples. Speech remains experimental at four word errors in one nine-word generated phrase. No hardware acceleration, real display interaction, remote CI run, cross-platform package, held-out accuracy, large-scale soak test or adversarial sandbox audit was verified.

## Temporal and mixed document phase

Video ingestion now detects brief changes, proposes spatial tracks, preserves full-frame crop positions and flags recurring margins. The [Qt timeline](docs/timeline.png) and CLI share millisecond seeking and per-track filtering. Audio selection, selective mixed PDF image OCR and same-hash retry protection are available. The [processing contract](docs/processing.md) describes the limits. This is sampled-state inspection. It does not reconstruct scrolling code or reliably recognize window identity.

The full local Linux suite collected and passed 46 tests with no skips. Ruff lint and formatting, Mypy over 16 modules, frozen all-extras installation and wheel build passed. The annotated lesson retained four of four changes with zero character edits across 84 synthetic technical characters. [Performance](PERFORMANCE.md) records fixture scope. The larger real-world scenarios remain unverified.

## Split protection phase

The temporal phase was published to master as e1ce9e7. Version 0.3 connects similar approved text into common split families without dropping variant payloads. Both clients support a local benchmark JSONL. A matching example blocks release. Validating a reference-checked build requires replaying the original benchmark. See the [matching rule and limits](docs/adr/0003-overlap.md) and [manifest changes](DATASET_SCHEMA.md).

The final Linux suite passed all 61 cases without skips, including exhaustive comparison on a seeded family, detection of repacked cross-split variants and desktop and CLI benchmark reporting. Ruff lint and formatting and Mypy over 17 modules passed. A clean core-only wheel installation completed ingestion, review, audit, export and reference replay outside the checkout. Validation without the required reference failed as intended. No remote CI result is asserted.

## Next session

1. Read AGENTS.md, specifications and design references, these notes, the [architecture](ARCHITECTURE.md), all ADRs and the [roadmap](ROADMAP.md). Inspect the checkout and rerun [checks](TESTING.md). Preserve existing contracts and decisions.
2. Prioritize remaining requirements 5–10, 13–14, 27 and 31. Add moving and obscured technical panels, lower-resolution screen text, multiple independent histories and continuous speech to the fixture corpus. Compare candidate changes against current per-track accuracy, leakage and false rejection. Add timestamped review of original media and split or merge corrections without overwriting evidence.
3. Evaluate an explicitly installed, hash-verified stronger local ASR engine for WER, timing, license and resource use. Keep the CPU fallback and uncertainty gates. The current speech backend is experimental.
4. Address worker process-tree containment, missing inputs, multi-client lifecycle, schema migration, stable split assignments across builds and held-out lexical threshold calibration before release. Add regression tests for new gates.
5. Update traceability, limitations and measurements. Do not equate fixture success with acceptance of the full mixed course, defensive security or archive scenarios.
