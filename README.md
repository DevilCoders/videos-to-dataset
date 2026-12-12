# AI Dataset Factory

An offline Python engine, native Qt desktop and `adf` CLI for turning authorized course material into reviewable text and code datasets. Version 0.3.0 implements the first three phases of the [73 requirements](REQUIREMENTS.md). **Use for supervised evaluation.** Review is mandatory. The full production acceptance scenarios remain open.

![Actual Qt window after processing a generated linear algebra lesson](docs/workstation.png)

The screenshot uses generated inputs. All counters, OCR boxes, previews and hardware readings come from the running application.

## Install

Tested on Linux x86-64 with Python 3.12 and [uv](https://docs.astral.sh/uv/). Install Tesseract with English data for OCR. PyAV supplies the media decoder. The FFmpeg executable and DejaVu Sans are used for tests. The desktop needs a working Qt display. On Debian-based systems the packages include `tesseract-ocr tesseract-ocr-eng ffmpeg fonts-dejavu-core libgl1 libegl1 libxcb-cursor0`.

```sh
uv sync --frozen --all-extras
source .venv/bin/activate
adf doctor
adf -p ~/datasets/course.adf desktop
```

For the CLI alone use `uv sync --frozen --no-dev`. Add `--extra desktop` for Qt and/or `--extra speech` for the experimental PocketSphinx US English model. Installing the speech extra enables automatic voice segmentation and transcript proposals for the first audio stream. Recognition can be inaccurate even on clear speech. Without it, media analysis reports levels and visual evidence. After installation, run the environment's executables directly for offline use. There are no runtime model downloads or external inference calls.

## Run a project

Use a private project directory **outside** the source tree. Point both clients at it with `-p` or `ADF_PROJECT`. Default is `.adf` in the current directory. Never use an untrusted project database.

```sh
export ADF_PROJECT="$HOME/datasets/course.adf"
adf init
adf scan ./course
adf ingest ./course
adf sources
adf search --state pending
adf inspect 1
adf inspect --source 1
adf timeline 1
adf dedup
adf coverage
adf history jobs
```

Use IDs returned by your project. Re-run ingestion to resume after cancellation or to retry failures. Locked PDFs stay in the source list. Use `adf ingest --password /path/to/locked.pdf` for a private terminal prompt, or pipe one line from a secret manager into `adf ingest --password-stdin /path/to/locked.pdf`. One password applies to the batch's top-level PDF paths. Never put passwords in arguments. Unlocking a PDF grants no training rights.

Review both representations and the original source. After verifying the evidence, unrestricted suitability and permission for training, use the relevant commands below. Changes to cleanup reset approval.

```sh
adf cleanup 1 balanced
adf tag 1 science/math
adf review 1 approved
adf rights 1 granted
adf compose --label science/math --minimum 80
adf export ./release-01 --label science/math --minimum 80 --shard-size 5000
adf validate ./release-01
adf --json stats
```

Approval and training permission use **record** and **source** IDs respectively. Use `review ID pending` to revoke approval, `rights ID denied` to block the source, or `cleanup ID verbatim` to restore observed text. Revocation affects future builds. Existing exported files require separate recall. Export requires a new destination. Use the split shards for training, never the lineage file. See [schema](DATASET_SCHEMA.md) and [security](SECURITY.md).

### Desktop

Add files or folders with the toolbar, drag and drop, or Ctrl+O and Ctrl+Shift+O. Select a source on the dashboard for the first record. Double-click for all observations. Media Analysis opens a timeline including matching subtitle files. Use Encrypted PDFs to retry locked documents. Review Queue shows pending decisions. Inspect original extraction, preview with OCR boxes when available, clean text and provenance. Reset, reject, tag or approve in the inspector. Use Rights in Source Library after checking authorization. Open Dataset Builder to preview a selection, adjust filters and write JSONL. Validate past builds under Exports. F5 refreshes after changes in another client. The theme switch is persistent.

### Review a timed lesson

![Desktop inspection of a generated 200 ms edit and matching subtitle](docs/timeline.png)

Add a video and a same-stem SRT or VTT file in one folder. In **Media Analysis**, double-click the source. Click or drag over the three lanes or enter a millisecond timestamp. **At cursor** shows the last observed visual state and cues or speech active at that time. The table shows the actual sample timestamp, which can differ from the cursor. Switch off **At cursor** to browse the full sequence. Select a region number to trace a single spatial candidate. Its crop, confidence, OCR boxes and original position are linked to the selected record. Orange marks rejected or blocked observations. This is sampled evidence review, without real-time video playback.

```sh
adf timeline 1 --at-ms 250
adf timeline 1 --track 1
adf inspect --source 1
adf ingest --audio-track 2 ./course/lesson.mkv
```

Audio tracks are numbered from one, in audio-stream order. Choose **Audio track** for a multi-track source on the desktop. Changing tracks re-extracts that source and resets its rights and reviews. Repeating an import without an override reuses the saved choice for identical bytes. A failed retry on unchanged bytes preserves the previous successful snapshot. Inspect `adf history events` for the failure reason.

### Prevent train and evaluation overlap

Distinct versions of similar text are retained in a common split. Exact clean duplicates still produce a single example. Use **Dataset Builder → Select holdout** to select a private local UTF-8 JSONL file with one nonempty `text` field per object. Keep it outside your training input tree. **Check overlap** reports the number of matching examples and up to 20 project record IDs. Review the matching records before release. Without a holdout, the check compares selected examples only.

```sh
adf --json audit --holdout ./evaluation.jsonl
adf export ./release-02 --holdout ./evaluation.jsonl
adf validate ./release-02 --holdout ./evaluation.jsonl
```

Export always rechecks for overlap. If a reference is used, validation requires the same file contents. To validate a prior build from the desktop, select its original holdout in Dataset Builder before opening Exports. The local selection lasts for this window. [Matching rules](docs/adr/0003-overlap.md) are lexical and cannot establish the absence of all contamination.

### Automation

Global flags precede commands. `--json` emits JSON on stdout and machine errors on stderr. Human-readable progress goes to stderr on terminals. Use `NO_COLOR=1` for plain output. Return codes are 0 for success, 1 for an operation or policy failure, 2 for invalid usage, 3 for a completed batch with failed inputs, 4 for benchmark hits during audit, and 130 for cancellation. Warnings and no-text sources can occur in successful batches. Inspect sources and individual records. Use `--limit` and `--offset` on paginated listings. Click can generate shell completion, e.g. `_ADF_COMPLETE=bash_source adf > adf-completion.bash`.

## Scope

Read the [adapter and limit guide](docs/processing.md) before large imports. The current build exports text/code only. It samples video, extracts native text or OCR and links evidence. Complex pane reconstruction, reliable multilingual speech, semantic deduplication, hardware acceleration and multimodal asset exports remain future work.

[Architecture](ARCHITECTURE.md) · [Implementation status](IMPLEMENTATION_STATUS.md) · [Roadmap](ROADMAP.md) · [Testing](TESTING.md) · [Performance](PERFORMANCE.md) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)
