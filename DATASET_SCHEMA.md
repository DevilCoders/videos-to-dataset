# Data contracts

## Project schema 1

SQLite user_version 1 is created at project initialization. The DDL lives in `store.SCHEMA`. Other nonzero versions are refused. Project IDs are local increasing integers. Source identity combines the resolved path, SHA-256 of bytes and pipeline configuration for cache lookup. A source also holds size, format, directory family digest, status, JSON metadata and warnings, and rights (unknown, denied or granted).

An observation belongs to one source. Raw means the adapter's observed text, which may be an OCR or speech estimate. Clean is the current selection. Each has a UTF-8 SHA-256 digest. Empty or withheld examples lack a clean hash. Blocked sensitive observations have no stored text or preview. Labels, initial reasons, locator and boxes are JSON. Preview JPEGs are separate blobs. Review is pending, approved, rejected or blocked. Jobs, audit events and release history are operational tables. No synthetic enrichment is implemented.

Locations are evidence-specific. Lines are inclusive, and page, slide part, shape, worksheet part, paragraph, decoded frame and cell indices are 1-based. XLSX row uses the source row attribute. ZIP members form an outer-to-inner path with member digests. Times are integer milliseconds relative to the container origin or subtitle file. OCR coordinates are integer x, y, width, height, confidence percent relative to the top-left of the OCR input at locator.pixels, independent of preview size. Speech word_ms entries are estimated interval pairs.

## Bundle adf.text/1

All files use sorted compact UTF-8 JSON with LF termination. Shards contain one training example per line with exactly two fields, `id` (SHA-256 of UTF-8 text) and `text`. Shards have names such as `train-000000.jsonl`, `validation-000000.jsonl` or `test-000000.jsonl`. Empty splits have no files. The manifest lists row counts, number of evidence links, filters, shard capacity and SHA-256 for each other file.

`lineage.jsonl` contains one row per selected evidence link. Fields are id, source (source digest), original (raw digest), locator, canonical (boolean), group, split, kind, method (native, structured, ocr or asr), quality, optional confidence represented as number or null, labels, pipeline, rights and state. Paths of top-level sources stay local. Nested member names and user labels can be identifying. The pipeline records a version, package versions, optional recognizer version and OCR executable digest or absence. Language data files are not individually fingerprinted.

The engine joins observations by exact clean hash and joins source families by common parent directory or identical bytes. Connected components use the least source digest as group ID. Its first 32 bits modulo 100 choose train below 90, validation below 95 and test otherwise. This prevents splitting linked examples within one build. A single course directory can yield only one split. Different input selections may change group IDs. No approximate-match, benchmark or cross-build contamination guarantee exists.

Within each hash, native and structured evidence precede OCR and speech. Higher quality then wins, followed by stable evidence order. Validation checks canonical rows, manifest membership and checksums, content IDs, rights and review assertions, supported schema, duplicate placement, source group consistency and one canonical link per example. A standalone validator cannot authenticate rights or recover source files. Store an independent trusted manifest digest for distribution.

## Additional optional locators in 0.2

Video region locators include `track` (one-based, source-local), `repeat_count`, `frame_pixels` (original width and height), and `crop` (left, top, exclusive right, exclusive bottom in the original frame, rounded outward). The OCR boxes and `pixels` refer to the resized crop, whose aspect ratio can differ slightly due to rounding. These records remain independent even when assigned the same track. Source metadata includes sample_ms, checked_frames, retained_frames, region_tracks and, if limited, truncated_ms.

ASR locators include `audio_track` (one-based among audio streams) and `stream` (zero-based container stream index). Audio metadata records available ordinal, container index, codec and sample rate. Mixed PDF locators use `page`, `pdf_image` (one-based top-level image ordinal) and `pdf_bounds` in original PDF canvas units, ordered left, bottom, right, top. Validation rejects malformed regions and intervals without requiring newer fields on legacy records.
