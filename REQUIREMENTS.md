# Requirements traceability

The [core](specifications/01-core-platform.md), [security intelligence](specifications/02-cybersecurity-intelligence.md) and [universal processing](specifications/03-universal-content-processing.md) specifications remain authoritative. Priorities indicate dependency order. P0 protects evidence, safety and current operation. P1 extends extraction, review and release quality. P2 follows those prerequisites. Partial means an implemented subset. Experimental means accuracy or breadth is not established. Planned means no qualifying implementation. No row implies production acceptance.

Module names resolve to `src/adf/<name>.py`. Test names resolve to `tests/test_<name>.py`. The last column identifies the narrow check or a future measurable gate, followed by outstanding scope. Proposed thresholds require held-out validation before release. See [testing](TESTING.md) and [performance](PERFORMANCE.md) for run evidence.

| ID | Requirement | Priority | Status | Module | Test | Evidence or target and remaining scope |
|---:|---|---|---|---|---|---|
| 1 | Objective | P0 | Partial | engine, bundle | cli | One reviewed text example round trips. Multimodal training sets pending. |
| 2 | Source scope | P1 | Partial | worker | engine | Unknown UTF-8 subject retained. Broad domain corpus pending. |
| 3 | Architecture | P0 | Partial | models, store | cli, desktop | Both clients use project services. No stable external ABI. |
| 4 | Ingestion | P0 | Partial | engine, vision | engine, media | Natural ordering and multi-track selection verified. Course inference pending. |
| 5 | Temporal intelligence | P1 | Experimental | vision, regions | regions, media | 4/4 generated states captured including a 200 ms edit. Unseen lessons pending. |
| 6 | Classification | P1 | Experimental | policy | engine | Math and protocol labels observed. No trained region classifier. |
| 7 | Cleanup studio | P0 | Partial | regions, policy, inspector | regions, engine | Eight technical crops retained, four promotions rejected. Manual crops pending. |
| 8 | OCR | P1 | Partial | vision, regions | regions, media | 0 edits across 84 fixture characters. No multilingual consensus. |
| 9 | Code reconstruction | P1 | Partial | documents | engine | Python indentation preserved. Scrolling reconstruction pending. |
| 10 | Terminal reconstruction | P1 | Planned | — | — | Require zero cross-session command associations on annotated panes. |
| 11 | Diagrams and science | P2 | Planned | — | — | Require provenance on every emitted node and edge. |
| 12 | Mathematics | P1 | Experimental | policy | engine | Unicode integral retained. Equation parser pending. |
| 13 | Audio | P1 | Experimental | vision, speech | media | Two-track selection verified. ASR gave 4/9 word errors on one phrase. |
| 14 | Multimodal fusion | P1 | Partial | store, timeline | regions, media | One active sidecar cue and three regions at 250 ms. Semantic alignment pending. |
| 15 | Knowledge extraction | P1 | Partial | policy, store | engine | Two grounded text modes. No relation extraction. |
| 16 | Deduplication | P0 | Partial | bundle, overlap | bundle, overlap | Six observations reduce to four examples. Normalized and lexical variants share splits. No semantic models. |
| 17 | Quality | P0 | Experimental | policy | bundle | Threshold filter tested. No calibrated tiers. |
| 18 | Training preparation | P1 | Partial | bundle, overlap | overlap, cli | Supplied holdout hits block publication. Token budgets and cross-build stability pending. |
| 19 | Schemas and lineage | P0 | Partial | models, store, bundle | bundle, regions | Temporal crop lineage verified. Schema migrations pending. |
| 20 | Export | P0 | Partial | bundle | bundle, overlap | Two builds byte-identical. Version 2 reference replay checked. JSONL only. |
| 21 | Desktop | P0 | Partial | desktop, timeline, inspector | desktop, regions | Seek to a 200 ms state and filter region history. Playback and visual editor pending. |
| 22 | CLI | P0 | Partial | cli | cli | JSON flow and error exits tested. Distributed execution pending. |
| 23 | Scale and acceleration | P1 | Partial | engine, worker | engine | Bounded local worker. GPU and large archive throughput unverified. |
| 24 | Recovery | P0 | Partial | engine | engine, media | One cache hit after cancellation. Invalid same-hash retries preserve snapshot. Sub-file checkpoints pending. |
| 25 | Plugins and models | P1 | Partial | worker, speech | documents | Custom reader dispatch tested. No dynamic loader or model manager. |
| 26 | Governance | P0 | Partial | policy, store, bundle | engine, bundle | Known sensitive fixtures withheld and denied rights block release. No exhaustive DLP. |
| 27 | Testing | P0 | Partial | benchmarks/lesson.py | media, regions, desktop, cli | Generated lesson timing, edits and rejection measured. Held-out corpora pending. |
| 28 | Distribution | P1 | Partial | pyproject.toml, uv.lock | cli | Clean Linux wheel install exercised. No signed installers or SBOM. |
| 29 | Methodology | P0 | Partial | ROADMAP.md | TESTING.md | All 73 IDs mapped. Continue tracking every phase. |
| 30 | Non-negotiables | P0 | Partial | engine, worker, bundle | media, bundle | PDF bytes unchanged, fabricated payload refused. Independent audit pending. |
| 31 | Course acceptance | P0 | Experimental | regions, timeline | regions | Two regions, brief edit and promotion exercised. Full course reconstruction pending. |
| 32 | Security scope | P1 | Partial | policy, store | engine | Unknown subjects retained, risk examples blocked. No specialist corpus. |
| 33 | Recognition | P1 | Experimental | policy | engine | One visible HTTP header tagged. Other categories need annotated validation. |
| 34 | Interface recognition | P2 | Planned | — | — | Evaluate unseen layouts with at least two held-out tool families. |
| 35 | Independent environments | P1 | Experimental | regions | regions | Three separate geometry tracks across four samples. Session identity unverified. |
| 36 | Protocol evidence | P1 | Planned | — | — | Every extracted field must reference a visible location. |
| 37 | Binary and hex | P1 | Planned | — | — | Require zero guessed bytes. A lexical tag alone is insufficient. |
| 38 | Assembly | P2 | Planned | — | — | Require exact observed order with zero inferred instructions. |
| 39 | Defensive logs and rules | P1 | Planned | — | — | Preserve all distinct times on synthetic event streams. |
| 40 | Temporal evidence | P1 | Planned | — | — | Require zero unsupported causal links in reviewed timelines. |
| 41 | Security diagrams | P2 | Planned | — | — | Every relation must include observed supporting regions. |
| 42 | Cryptographic education | P1 | Planned | — | — | Zero test secrets released across mixed public and private examples. |
| 43 | Domain profiles | P2 | Planned | — | — | Verify two custom profiles plus a default fallback. |
| 44 | Noise removal | P1 | Experimental | regions, policy | regions, engine | 4/4 promotion crops rejected. Visual clutter and context unverified. |
| 45 | Security schema | P1 | Planned | — | — | Zero invented identifiers across annotated advisory records. |
| 46 | Governance | P0 | Partial | policy, bundle | engine, bundle | Blocked records cannot be approved. Contextual classification pending. |
| 47 | Reference taxonomy | P2 | Planned | — | — | Pin every optional snapshot by version and digest. |
| 48 | Review UI | P1 | Partial | inspector, timeline | regions, desktop | Review timed crops with original placement. Specialized viewers pending. |
| 49 | Security QA | P0 | Partial | policy | engine | Known sentinel absent from project files. Multi-pane metrics pending. |
| 50 | Security acceptance | P0 | Planned | — | — | Require zero restricted examples released on an authorized mixed corpus. |
| 51 | Universal architecture | P0 | Partial | worker | documents | New reader handles custom signature. Dynamic discovery pending. |
| 52 | Open-world classification | P1 | Experimental | documents, policy | engine | Unknown technical text flagged for review. No embedding model. |
| 53 | Dynamic taxonomy | P1 | Partial | store | engine | Add, query and remove one custom label. No hierarchy migrations. |
| 54 | Format ingestion | P0 | Partial | worker | documents | Signature and suffix dispatch exercised. MIME and version inspection pending. |
| 55 | Format families | P1 | Partial | worker, documents, vision | documents, media | Tested subsets only. See processing guide. |
| 56 | PDF intelligence | P1 | Partial | vision | media | Native text and image text retained on one PDF page. Rotated regions pending. |
| 57 | Encrypted resources | P0 | Partial | vision, cli, desktop | media, cli | Required, incorrect and valid password paths tested on AES-256 PDF. Office and archives pending. |
| 58 | Word documents | P1 | Partial | documents | documents | Directly hidden and deleted text omitted in XML fixture. Full styling pending. |
| 59 | Presentations | P1 | Partial | documents | documents | Numeric slide-part ordering tested. Relationship order and notes pending. |
| 60 | Spreadsheets | P1 | Partial | documents | documents | One formula and cached value separated. Chart dependencies pending. |
| 61 | Books | P2 | Planned | — | — | Preserve all chapter references in a held-out manual. |
| 62 | Archives | P0 | Partial | worker, documents | documents | Traversal, symlink, expansion and depth fixtures refused. ZIP only. |
| 63 | Native-first | P0 | Partial | vision, documents | media | Empty and mixed PDF page OCR tested. Embedded objects pending. |
| 64 | Shared representation | P0 | Partial | models, regions | media, documents, regions | Original pixel bounds, time, PDF rectangle, cell and nested paths asserted. Graphs pending. |
| 65 | Cross-source fusion | P1 | Partial | store, bundle | media, bundle | Exact copies retain all six evidence links. No semantic merge. |
| 66 | Universal cleanup | P0 | Partial | regions, policy, store | regions, engine | Promotion edges reversible. Persistent margins flagged after three repeats. Visual masking pending. |
| 67 | Cross-format dedup | P0 | Partial | bundle, overlap | media, overlap | Scan and image form one exact cluster. Lexical variants retained in one split. No AST comparison. |
| 68 | Evidence quality | P1 | Experimental | bundle, policy | bundle | One canonical link per example. Source priority requires larger calibration. |
| 69 | Composition | P1 | Partial | bundle, desktop | bundle, desktop | Preview and holdout audit verified. Token mixtures pending. |
| 70 | Desktop workspaces | P1 | Partial | desktop, inspector, timeline | desktop, regions | Time seek and region selection tested. Document studio pending. |
| 71 | CLI extension | P1 | Partial | cli | cli, regions | CLI time query equals desktop and engine results. No keychain references. |
| 72 | Mixed archive acceptance | P0 | Planned | — | — | Require every member accounted for and zero missed governance blockers in a held-out mixed archive. |
| 73 | Superseding architecture | P0 | Partial | worker, models | documents, engine | Unknown fallback and nested adapter exercised. Learned discovery and richer schemas pending. |
