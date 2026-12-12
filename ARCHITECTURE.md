# Architecture

The project directory is the synchronization boundary. CLI and Qt import the same Python services. No backend server, web view, background daemon or network account is required.

1. `cli.py` and `desktop.py` collect local paths and policy decisions. Qt runs ingestion, validation and publishing in a QThread with a separate SQLite connection. Short queries and reviews execute on the UI thread. `widgets.py` renders live aggregates and `inspector.py` binds actions to observed records.
2. `engine.py` walks files, acquires a per-project ingestion lock, fingerprints inputs, queries checkpoints and supervises a disposable isolated Python interpreter per cache miss. The password travels on stdin. The child uses the built-in adapter registry in `worker.py`, returning UTF-8 JSON. No serialized Python objects cross this boundary. The source hash is checked again after extraction. See [processing](docs/processing.md).
3. `models.py` defines observations and fixed reason codes. `documents.py`, `vision.py`, and `speech.py` produce evidence. `policy.py` classifies conservatively and proposes reversible decisions. `engine.save` withholds flagged payloads before insertion. Approval is always explicit.
4. `store.py` owns the WAL database. Each source and its job counters commit together. The next batch marks abandoned running jobs interrupted under the exclusive lock. A successful forced or changed-input refresh replaces the current source, drops old records and previews by foreign key cascade and allocates new IDs. Audit entries persist. Re-ingestion is a current snapshot, not versioned storage. Deleting a file on disk does not revoke the existing snapshot.
5. `bundle.py` selects approved observations, verifies rights, joins source families and duplicate clusters, emits deterministic payloads and sidecars, checks the completed staging directory, then renames it. BEGIN IMMEDIATE prevents concurrent writes while building. Readers can use WAL snapshots. Export history is committed after rename. A crash in this gap can leave a valid but unregistered directory. Validate it independently.

## Invariants

- Never evaluate content as instructions. Keep extension code explicitly trusted and installed. Never enable Office macros or follow document links.
- A candidate must match its recorded raw or rule-derived clean content. A review is bound to the current record. The desktop passes its observed digest to guard concurrent cleanup. Rights are independent. Blocked evidence cannot be approved.
- Deduplication selects a representative only at composition. Remaining evidence stays inspectable. Timeline matches propose context only and never merge words.
- Changes to normalization, adapter selection, privacy or model behavior require cache-version review and regression tests. Schema changes require migrations before accepting incompatible projects. See [decisions](docs/adr/0001-local-core.md).

## Phase 2

`regions.py` groups OCR words and tracks spatial observations inside the worker. `store.Project.timeline` is the authoritative time query for the desktop and CLI. `timeline.py` plots event coordinates independently of raw text. See [ADR 0002](docs/adr/0002-temporal-evidence.md). Media and PDF extraction revisions are included in cache keys. Project schema 1 and adf.text/1 remain readable. A failed same-hash retry preserves the prior successful snapshot and records a retry-failed event. A detected input change invalidates the previous snapshot.

## Phase 3

`overlap.Index` implements [lexical matching](docs/adr/0003-overlap.md) for selection audit, release composition and independent validation. Audit reads approved observations without modifying the project. During export, variant edges connect existing disjoint sets before deterministic split assignment. The validator indexes the shard contents independently, including holdout replay when applicable. The desktop validates the manifest against its local export history first. The SQLite project schema stays at 1. The release manifest advances to adf.text/2.
