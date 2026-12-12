# Architecture

The project directory is the synchronization boundary. CLI and Qt import the same Python services. No backend server, web view, background daemon or network account is required.

1. `cli.py` and `desktop.py` collect local paths and policy decisions. Qt runs ingestion, validation and publishing in a QThread with a separate SQLite connection. Short queries and reviews execute on the UI thread. `widgets.py` renders live aggregates and `inspector.py` binds actions to observed records.
2. `engine.py` walks files, acquires a per-project ingestion lock, fingerprints inputs, queries checkpoints and supervises a disposable isolated Python interpreter per cache miss. The password travels on stdin. The child uses the built-in adapter registry in `worker.py`, returning UTF-8 JSON. No serialized Python objects cross this boundary. The source hash is checked again after extraction. See [processing](docs/processing.md).
3. `models.py` defines observations and fixed reason codes. `documents.py`, `vision.py`, and `speech.py` produce evidence. `policy.py` classifies conservatively and proposes reversible decisions. `engine.save` withholds flagged payloads before insertion. Approval is always explicit.
4. `store.py` owns the WAL database. Each source and its job counters commit together. The next batch marks abandoned running jobs interrupted under the exclusive lock. Force or changed-input refresh replaces the current source, drops old records and previews by foreign key cascade and allocates new IDs. Audit entries persist. Re-ingestion is a current snapshot, not versioned storage. Deleting a file on disk does not revoke the existing snapshot.
5. `bundle.py` selects approved observations, verifies rights, joins source families and duplicate clusters, emits deterministic payloads and sidecars, checks the completed staging directory, then renames it. BEGIN IMMEDIATE prevents concurrent writes while building. Readers can use WAL snapshots. Export history is committed after rename. A crash in this gap can leave a valid but unregistered directory. Validate it independently.

## Invariants

- Never evaluate content as instructions. Keep extension code explicitly trusted and installed. Never enable Office macros or follow document links.
- A candidate must match its recorded raw or rule-derived clean content. A review is bound to the current record. The desktop passes its observed digest to guard concurrent cleanup. Rights are independent. Blocked evidence cannot be approved.
- Deduplication selects a representative only at composition. Remaining evidence stays inspectable. Timeline matches propose context only and never merge words.
- Changes to normalization, adapter selection, privacy or model behavior require cache-version review and regression tests. Schema changes require migrations before accepting incompatible projects. See [decisions](docs/adr/0001-local-core.md).
