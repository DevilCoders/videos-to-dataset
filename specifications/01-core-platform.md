# Core platform specification (requirements 1–31)

## 1. Objective
Transform individual videos, full courses and massive authorized educational archives into high-quality structured datasets for text/code/multimodal pretraining, continued pretraining, domain adaptation and optional SFT. Optimize useful knowledge per training token, not extracted volume. Preserve authentic evidence; remove irrelevant content; never silently hallucinate. Prioritize technical fidelity, reproducibility, extensibility, privacy, offline operation, hardware efficiency and production reliability.

## 2. Source scope
All educational and technical domains are in scope: programming, operating systems, security, robotics, embedded systems, electronics, mechanical engineering, mathematics, science, CAD, lectures, conferences, live coding, whiteboards, animations, screen recordings, webinars, multilingual material, music theory and authorized lyrics. Lists are illustrative, never closed.

## 3. Architecture
Shared typed modular core for GUI and CLI, with stable contracts and independently testable stages. Preferred starting stack: Python, PySide6/Qt, Typer, FFmpeg/FFprobe, OpenCV, PyTorch/ONNX Runtime, SQLite/DuckDB, Arrow/Parquet, Pydantic; Rust/C++ only where profiling justifies. Verify versions, licenses, compatibility and maintenance. Separate ingestion, decoding, audio, frame/scene analysis, OCR, layout, classification, region extraction, code/terminal/diagram/math reconstruction, cleanup, fusion, deduplication, evaluation, exports, scheduling, hardware, plugins and interfaces. Avoid duplicate processing logic.

## 4. Ingestion
Support common video containers (MP4, MKV, AVI, MOV, WebM, FLV, MPEG, TS, M4V), audio, images, subtitles, transcripts and associated documents/code. Recursive scanning, course/lesson hierarchy detection, natural sorting, metadata, source hashes, duplicate/corrupt/partial-file detection, audio-track selection, subtitle discovery, exclusions, incremental manifests and provenance. Never alter originals by default.

## 5. Scene and temporal intelligence
Adaptive frame sampling using scene boundaries, perceptual hashes, SSIM, optical flow, motion, embeddings, OCR changes, semantic similarity, audio transitions, silence, screen/cursor activity, window/slide/region changes. Distinguish static slides, talking heads, live coding, terminals, whiteboards, diagrams, browsers, animations, transitions, intros/outros and ads. Capture meaningful state changes and brief important content; avoid retaining redundant frames.

## 6. Semantic classification
Multi-label scene/frame/region labels and confidence: code, commands, output, configs, build/debug errors, math, algorithms, diagrams, schematics, charts, tables, technical documents, annotations, definitions, meaningful slide content, authorized lyrics, notation, structured data and technical UI. Noise includes teasers/trailers, ads, sponsors, logos, watermarks, instructor photos/webcams, decorative titles/backgrounds, social handles, subscriptions, irrelevant conversation, player chrome, transitions, cursors, notifications, blank/loading screens and repeated material. Keep valuable regions in mixed frames; preserve meaningful headings and spoken explanations.

## 7. Semantic cleanup studio/engine
Combine layout analysis, object detection, segmentation, region classification, OCR boxes, embeddings, document understanding, temporal tracking, optional local VLMs and configurable confidence heuristics. Isolate multiple independent content regions (editor, terminal, diagram) while removing overlays, branding and irrelevant UI. Support content-aware crops, deskew, perspective correction, denoise, compression cleanup, contrast, safe enhancement, dark/light themes, multi-column layout, persistent overlay detection and tracking. Preserve colors encoding information. Recover occluded content from other observed frames, never generatively invent it. Strict/balanced/permissive profiles; reversible decisions, rejection reasons, uncertainty and human review.

## 8. OCR
Pluggable local engines (evaluate PaddleOCR, Tesseract, EasyOCR, specialized math/document OCR and VLMs). Multi-engine benchmarking/consensus, bounding boxes, reading order, font/layout, character confidence, multilingual text, orientation, small text, monospace, multi-frame voting, text tracking. Handle character ambiguities, operators, punctuation, Unicode and indentation. Separate raw, normalized, validated, suggested corrections and uncertainty; never silently guess.

## 9. Code reconstruction
Support major/future languages, configuration formats, assembly and HDL through language detection and parser adapters (e.g. Tree-sitter). Preserve exact indentation and comments. Reconstruct scrolling editors, tabs, files, line numbers, folds, selections, versions, diffs, notebook cells, function/class boundaries and repository relationships when evidenced. Exclude minimaps and cursor artifacts. Distinguish partial, complete, intermediate, final, intentionally broken, debugging and corrected states. Deduplicate structurally without losing meaningful changes. Never fabricate missing code or execute it.

## 10. Terminal reconstruction
Track terminal panes/sessions, prompts, multiline and wrapped commands, output/stderr when distinguishable, compiler/build logs, traces, REPLs, SQL and administration demonstrations. Handle ANSI, scrolling, clears, progress, prompts, autocomplete, partial/corrected commands and overlap. Preserve command-output relationships; redact secrets; never execute.

## 11. Diagram and scientific extraction
Architecture, UML, flowcharts, state machines, network diagrams, circuits, wiring/PCB, mechanical drawings, scientific illustrations, robotics, graphs, charts, whiteboards, tables and chemical structures where supported. Extract labels, components, arrows, relations and annotations. Export original/cleaned crops, SVG, Mermaid, graphs, node/edge lists, JSON, LaTeX, MathML, Markdown/CSV tables as appropriate. Mark derived structures and uncertainty; preserve original evidence and meaningful construction stages.

## 12. Mathematics
Recognize equations, fractions, matrices, vectors, calculus, sums, differential equations, statistics, logic, sets, units and multiline derivations. Export LaTeX, MathML, Unicode and structured representations where feasible. Preserve steps, validate syntax, distinguish original mistakes from corrections and derived interpretations.

## 13. Audio
Extraction, normalization, VAD, silence/noise reduction, speech isolation, diarization, language detection, multilingual ASR (local Whisper-family or alternatives), word timestamps, subtitle alignment, confidence and custom terminology. Remove promotional speech, greetings/outros, irrelevant anecdotes, filler/repetition/background speech/music while preserving technical explanations. Raw/normalized/cleaned transcript layers; optional translations as separate derived data.

## 14. Multimodal fusion
Align OCR, frames, speech, subtitles and associated resources by timestamps, semantics and evidence. Link explanations to code, terminal actions, diagrams and math; avoid unrelated merges. Preserve component-level lineage and confidence.

## 15. Knowledge extraction
Preserve definitions, concepts, procedures, algorithms, design patterns, derivations, examples, troubleshooting, causality, constraints, exceptions and best practices. Modes: verbatim, normalized, content-only, technical, multimodal, optional AI enrichment. Keep synthetic summaries, captions, labels and Q&A separate from authentic pretraining records.

## 16. Deduplication
Exact, perceptual, structural and semantic dedup across files, audio, frames, regions, slides, OCR, transcripts, code, commands, diagrams, records, courses and collections. Hashes, SSIM, MinHash, SimHash, n-grams, embeddings, LSH/ANN, AST and temporal clustering as justified. Preserve meaningful variants. Group source families and duplicate clusters into one dataset split to prevent train/validation/test leakage. Audit all decisions.

## 17. Quality
Score OCR/ASR confidence, visual clarity, completeness, syntax, coherence, information density, relevance, duplication, cleanliness, provenance, alignment, language, integrity, privacy, rights and unsupported synthetic material. Configurable weights and calibrated thresholds; Gold/Silver/Bronze/Review/Rejected tiers. Quarantine uncertain records, not irreversible deletion. Scores are not proof of factual truth.

## 18. Training preparation
Text/code corpora, image-text, diagram-text, audio-text, interleaved multimodal, command-output, explanation-code, math and structured documents; optional SFT separately. Tokenizer-independent core plus tokenizer adapters, token counts, semantic chunks, context-window limits, overlap, document/function/derivation boundaries, language/domain balance, mixtures, quality sampling, grouped splits and user-supplied benchmark contamination checks. Avoid metadata/padding bloat in training payloads.

## 19. Schemas and lineage
Versioned IDs, source hashes, course/lesson, type/domain/language, raw/clean/structured payload, asset refs, timestamps, frames/boxes, extraction method, pipeline/model/backend versions, quality/confidence, cluster, uncertainties, transformations, synthetic flags, rights, review state, split and content hash. Separate operational metadata. Trace every item to original evidence; support migrations and compatible readers.

## 20. Export
JSON/JSONL/TXT/Markdown/CSV/Arrow/Parquet, Hugging Face-compatible datasets, WebDataset/TAR shards, code trees, image-text directories, tokenized binary adapters and custom schemas. Streaming, atomic writes, checksums, compression, sharding, deterministic order, versioning, incremental exports and validation. Dataset cards/manifests, quality/dedup/rejection/rights/lineage/token reports. Model/framework independent.

## 21. Desktop
Native responsive application, not CLI wrapper. Dashboard (sources, durations, tokens, quality, duplicates, jobs, CPU/GPU/RAM/VRAM/storage/throughput); source library; visual pipeline editor; cleanup studio with before/after, regions, OCR, tracking and keep/reject; timeline with scenes/noise/transcripts/code/terminal/diagram events; dataset explorer/search/code/math/asset views; review workspace and correction history; export and mixture builder; hardware/model/cache/plugin/settings. Nonblocking jobs, keyboard shortcuts, drag/drop, accessibility, dark/light themes. See design/ for visual direction.

## 22. CLI
Scriptable parity with GUI. Suggested command groups: init, ingest, scan, analyze, process, extract, cleanup, reconstruct, deduplicate, validate, inspect, search, review, stats, tokenize, split, mix, export, benchmark, models, plugins, jobs, resume, cache, config, doctor. Recursive/wildcard inputs, batch, config/env, JSON output, structured logs, progress, dry-run, noninteractive, overwrite policies, exit codes, shell completion, cancellation, recovery, profiles and distributed integration where justified. Comprehensive help.

## 23. Scale and acceleration
Single files to large multi-terabyte archives. CPU fallback, CUDA, ROCm, Apple acceleration and ONNX providers where verified; hardware video decode, multi-GPU, concurrent videos, batched inference, bounded resource-aware scheduler, streaming and disk-backed intermediate data. RAM/VRAM/CPU/disk quotas, backpressure, avoid unnecessary model loads and unbounded temporary files. Benchmark real workloads; disclose platform limitations.

## 24. Recovery
Persistent job state, stage checkpoints, content-addressed artifacts, configuration/model-version-sensitive cache keys, retry/isolation, crash recovery, pause/resume, cancellation, incremental reprocessing and partial batch recovery. Reuse unaffected stages; avoid storing every frame. Retention and garbage collection.

## 25. Plugins/models
Interchangeable OCR, ASR, VLM, classifiers, embeddings, scene/layout detectors, diagram engines, parsers, quality evaluators, cleanup, export and hardware adapters. Explicit model downloads, version pins, checksums, license/resource metadata, offline discovery. External APIs optional and disabled by default. Document contracts; isolate untrusted plugins where feasible.

## 26. Governance/security
Authorized sources and training rights, attribution, secret/PII detection, configurable redaction, sensitive classification, exclusion, audit, removal/lineage, quarantine, secure temp storage. No DRM circumvention or automatic execution. Treat media and OCR/transcripts as untrusted (including prompt injection); protect against malicious files, traversal, unsafe archive extraction/deserialization, SQL injection and plugins. No default telemetry.

## 27. Testing
Unit/integration/E2E/GUI/CLI/schema/export/performance/memory/crash/regression/security/platform tests. Synthetic or licensed videos with intros, webcams, scrolling code/terminal, diagrams, equations, watermarks, low-resolution text, mixed regions. Annotated ground truth; measure retention/noise precision and recall, OCR CER, ASR WER, exact code/command accuracy, diagrams, regions, duplicates, alignment, contamination, throughput and peak RAM/VRAM. Specifically measure destructive false rejection.

## 28. Distribution
Windows/Linux/macOS where supported, reproducible installs, dependency lock, packages/releases, CI, SBOM, license report, docs for architecture, installation, UI/CLI, config, models/GPU/offline, schemas, plugins, security, troubleshooting, performance and contribution. Clearly report limitations.

## 29. Implementation methodology
Inspect repo; design contracts/schemas; roadmap/dependencies/risks/acceptance; implement immediately. Phases: foundation; multimedia analysis; extraction; semantic cleanup; dataset engineering; GUI/CLI; production infrastructure; validation. Maintain AGENTS, architecture, status, roadmap, schema, security, contribution and changelog docs. Prefer functional tested vertical slices.

## 30. Non-negotiables
No placeholders disguised as finished features, fake UI, fake benchmarks, invented content, destructive cleanup, mandatory cloud, single-vendor assumptions, original-file mutations or automatic execution. Typed maintainable code, verified APIs, diagnostics, tests, honest capability status and continuation state.

## 31. Acceptance scenario
A technical course with teasers, ads, webcam, decorative slides, editors, terminal/build logs, diagrams, equations, technical narration and duplicates should yield accurately reconstructed code/commands/output, clean diagrams/math, explanations and meaningful visuals with provenance/uncertainty. Noise and low-confidence material excluded or quarantined. Measured quality gates and review must support downstream training without extensive additional cleanup.
