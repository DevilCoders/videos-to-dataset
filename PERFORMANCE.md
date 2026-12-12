# Performance and fidelity baseline

Run `python benchmarks/run.py` after the all-extras install. The script generates temporary inputs, validates expected counts and emits measured JSON. One development run on Linux 6.18.64 x86-64, Python 3.12.14, SQLite WAL, PyAV 18.1.1, PDFium bindings 5.15.2, Pillow 12.3.0 and PocketSphinx 5.0.4 produced the following observations. These are individual wall-clock observations with normal filesystem caching, not throughput guarantees.

| Stage | Work | Elapsed |
|---|---|---:|
| Initial ingestion | 10 text files, 60,260 bytes, 1,020 records | 0.8823 s |
| Unchanged ingestion | 10 file fingerprints and 10 cache hits | 0.0203 s |
| Export plus validation | 1,010 approved links, 1,001 distinct examples, 200 rows per shard | 0.6258 s |
| Optional English recognition | One generated FLite slt utterance, 16 kHz WAV | 1.0455 s |

The synthetic text set repeats ten identical promotional lines and ten copies of one educational statement. All ten promotions were rejected. The 1,010 remaining observations were approved by the benchmark fixture. This narrow test cannot establish cleanup precision on real lessons. The recognition fixture gave 4 word edits in 9 reference words (44.4% WER). It is deliberately retained as an accuracy warning. Never use this single utterance as an estimate for real speech.

The current implementation starts a worker per uncached source, reads new files twice for hash verification in addition to decoding, retains bounded per-file observations in memory and materializes directory paths. Validation uses memory proportional to distinct IDs and source groups. Large projects can slow dashboard queries. No peak memory, multi-terabyte workload, device acceleration or distributed throughput claims have been measured. Next benchmarks should compare supervised held-out accuracy and peak process-tree memory before increasing concurrency.

## Temporal regression fixture

Run `python -m benchmarks.lesson` with FFmpeg, DejaVu Sans and Tesseract English installed. The fixture generates a 1.6 s 1280×640 H.264 lesson at 10 fps with two content areas, a fixed promotion, an overlapping same-stem caption and a distractor. On this Linux environment, expected states at 0, 200, 400 and 1000 ms were all observed. Maximum timing error was 0 ms at a 75 ms matching tolerance. Three spatial tracks remained separate. The eight technical observations had zero missing or rejected regions and 0 character edits across 84 reference characters. Four promotion observations were rejected. These results cover one high-contrast synthetic layout only. No speech is present in this fixture. The separate speech result above remains applicable.

## Split check regression

The seeded test compares the prefix index with exhaustive four-token Jaccard matching for 60 variants (1,770 unordered pairs). It passed with no disagreement. In one Linux rerun with overlap indexing enabled, the 1,020-observation text fixture took 1.5066 s to ingest, 0.0119 s to reuse the ten checkpoints and 1.1732 s to export and validate 1,001 distinct examples. This small corpus largely exercises normalized exact matching. The two timing runs have uncontrolled host load. They do not measure scaling or isolate the cost of the new index.
