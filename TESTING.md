# Validation

Use Python 3.12 and the packages in README. Run in the checkout.

```sh
uv sync --frozen --all-extras
source .venv/bin/activate
ruff check src tests benchmarks
ruff format --check src tests benchmarks
mypy src/adf
QT_QPA_PLATFORM=offscreen pytest -ra
python benchmarks/run.py
uv build --wheel
```

Pytest uses disposable projects and generated fixtures. Offscreen tests require the desktop extra and a Qt platform plugin. Media tests use Tesseract English, DejaVu Sans, FFmpeg with libx264, AAC and flite, plus the speech extra. Check skips before reporting success. A minimal install is useful for deployment checks but cannot run this suite. Mypy checks function bodies with untyped dependency imports permitted. CI is configured for Linux. Remote CI and other operating systems require independent verification.

| Test path | Evidence |
|---|---|
| tests/test_documents.py | ZIP recursion and quotas, link and traversal handling, Office parts, hidden/deleted text, XML denial, notebook and cue fidelity, adapter dispatch |
| tests/test_engine.py | Unknown text, code indentation and raw line endings, natural order, blocked text, reversible cleanup, incremental and interrupted jobs |
| tests/test_media.py | Generated AES-256 PDF retry and source immutability, scanned page and image OCR, timed MP4 changes, matching captions, audio levels and experimental word timings |
| tests/test_bundle.py | Missing rights and approval gates, stale review, fabricated payload rejection, duplicate components, preview filters, deterministic builds, validation under tampering |
| tests/test_cli.py | Installed executable, JSON output, diagnostics, password pipe and end-to-end release |
| tests/test_desktop.py | Native window, background ingestion, synchronized preview, rejection, search, all navigation pages and two theme renders |

Before release, run held-out authorized materials across multiple machines. Annotate exact code, timestamps, regions, diagrams and transcripts. Measure CER, WER, false rejection, privacy misses, rights failures, near-duplicate leakage, crash recovery and peak resources. Synthetic contract tests alone do not satisfy requirements 31, 50 and 72.

For the temporal phase run `python -m benchmarks.lesson` and `pytest -ra tests/test_regions.py tests/test_media.py`. Required checks include four distinct sample times, three stable tracks, at most two character edits across 84 reference characters, zero lost technical regions, all four promotional observations rejected, half-open caption boundaries and identical at-cursor results in the two clients. Additional tests exercise multi-track selection, PDF crop extraction, failed retry recovery and malformed spatial locators.

For split safety run `pytest -ra tests/test_overlap.py tests/test_cli.py tests/test_desktop.py`. The indexed search must agree with exhaustive Jaccard comparison on a seeded family of 60 variants. Tests exercise independent shard tampering with recomputed checksums, benchmark replay, fail-closed size limits, legacy manifests and desktop and CLI hit reporting.
