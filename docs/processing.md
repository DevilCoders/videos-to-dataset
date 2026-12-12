# Processing contracts and capability boundaries

## Detection and adapters

`worker.ADAPTERS` is an ordered, built-in registry. Each Adapter declares name, suffixes for discovery, a prefix predicate and a reader taking Input and returning Extraction. The first predicate matching a lower-case extension and up to 1,024 initial bytes wins. Only PDF receives a supplied password. Register trusted adapters before the text fallback. Reuse the depth and quota objects when descending into containers. Emit an Observation with a stable location, method, kind and unmodified observation, plus any confidence, uncertainty, preview or boxes. Use fixed Problem codes on failure. Extend validation for new locator types and test with `test_extension_adapter_with_nested_source`. Arbitrary plugin loading is disabled.

| Family | Implemented behavior | Boundary |
|---|---|---|
| Text and code | UTF-8 and BOM UTF-16, line ranges, prose paragraph splitting and fenced-block protection, code whitespace retention | Long inputs chunk at line boundaries around 65,536 characters. No syntax tree. HTML, XML, logs, TeX, JSON and delimited data remain source text. Unknown readable files get a review flag. |
| Notebooks | Ordered cell source, code or notebook kind | Ignores output and attachments. Never runs cells. |
| SRT, WebVTT | Millisecond cue bounds and observed text, including markup | Basic timestamp grammar. Sidecars require matching folder and exact stem. Ingest both paths. Timeline is a chronological candidate list, with no verified alignment. |
| ZIP | Nested in-memory ZIP with member names and hashes | Never writes members. Unsupported encodings and locked nested files produce warning codes. A corrupt member can fail the container. No TAR, 7z or encrypted ZIP extraction. |
| DOCX, PPTX, XLSX | Inert XML reading of Word paragraphs, slide shapes by numbered part and worksheet rows with cell coordinates, formula and saved value | Omits Word deletions and directly marked hidden paragraphs, hidden slides and rows. No complete revision, style or visibility resolution. Sheet visibility, hidden columns, custom slide order, diagrams and embedded media need review. No Office decryption. |
| PDF | PDFium text per page, OCR of text-empty pages and selected image rectangles, supplied credentials and copy permission checks | No multi-column repair, nested image discovery, annotations, attachments or DRM bypass. Password input targets .pdf paths. |
| PNG, JPEG, BMP, TIFF, WebP | Tesseract English TSV, observed line order, word boxes and confidence, local JPEG previews | No specialized math OCR. Whitespace between recognized words is estimated. Missing OCR gives flagged no-text evidence. |
| Video | PyAV demux, first video stream, timestamps, motion-sensitive sampling and tracked OCR crops | First 300 retained states only. Small edits and rapidly changing content can be missed. No playback or embedded subtitle decoding. |
| Audio | First or explicitly selected stream, mono 16 kHz, approximate per-second RMS dBFS. Optional PocketSphinx en-US endpointing and word timings | CPU-only. PCM frame energy attributed to starting second. Word timing estimates use 10 ms decoder frames. Long utterances split around 30 s. No diarization. Audio overrides apply only to top-level media. |

`adf doctor` lists routed extensions and backend versions. This declares routing, not tested compatibility with every encoding or codec. MP4 with H.264/AAC, two-stream PCM Matroska and WAV have generated integration fixtures. OOXML tests use minimal generated XML parts.

## Resource policy

Folder scans skip dot entries, symlinks, detected projects and bundles. Explicit files are the caller's responsibility. Natural numeric ordering applies to ordinary filenames. One source at a time, two video decode threads, one Tesseract OpenMP thread. Per input limits include 8 GiB source, 16 MiB plain text, 20,000 observations, 1,048,576 characters per observation, 48 MiB serialized worker result, 2,000 PDF pages, 24 million pixels per rendered image and 100 image frames. Nested ZIP shares 64 MiB uncompressed bytes, 2,048 entries, 16 MiB per member and a 250× ratio cap across three container levels. Linux workers have 3 GiB virtual address and 600 s soft CPU limits. Parent deadline is 900 s, OCR deadline 35 s per call. Some limits apply after decoding. Privilege isolation and quotas for the whole process tree are still required for hostile workloads.

## Review and cleanup

Rules tag observed structures including code, terminal-like text, equations, logs, protocol-like headers, tables and security references. User labels are arbitrary strings including slash-separated paths. Labels are editable associations with audit events. No classifier training or hierarchical inference is performed. Conservative edge cleanup removes only recognized single-line promotions at eligible boundaries. Entire matching records start rejected. Structured and fenced text is protected. Confidence is optional and only OCR supplies it. Quality starts at 100 or mean OCR word confidence in percent, loses 10 points per issue and floors at zero. It is an uncalibrated triage aid. Reasons describe initial extraction. Use history to inspect later overrides.

## Region and time contracts

The decoder probes a 320×180 grayscale representation at intervals of at least 100 ms. It keeps the initial observation, a change with mean absolute pixel difference ≥3 or at least ten deltas ≥48, and a refresh after 30 seconds. After three successive changes OCR is throttled to 500 ms until a quiet probe. At the visual cap, the worker continues audio analysis and reports the first omitted probe as truncated_ms.

The OCR reader divides observed words at wide empty gutters, bounded to four binary subdivision levels. Within each rectangle the original OCR order is preserved. A region inherits an adjacent track only at intersection-over-union ≥0.45 with more than 0.15 lead over a competing match. A match is geometric evidence only. Moving windows and scene cuts can change or reuse IDs. Matching margin text after three repeats gets a review flag, without being discarded. Full-frame sensitivity checks precede splitting. The privacy limitations in SECURITY.md still apply.

Timeline queries match exact stems within a directory. At-cursor views include the last retained sample at or before the timestamp and speech and captions in half-open intervals. Withheld sample times prevent extending an older visible frame through a withheld sample. A region filter returns that track alone. Legacy data without sample metadata uses the last visible sample. Re-ingest older sources to obtain the new locators.

For native-text PDF pages, mixed-page OCR inspects at most 32 top-level images. It renders the visible rectangle clipped to the page box at 2× scale. Regions with native text inside, rotated pages and unreadable images yield warnings. Duplicate bounds and images smaller than 24×12 page units are skipped. This is a conservative fallback. It can miss relevant images, especially with hidden or partial text layers.
