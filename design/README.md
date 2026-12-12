# Desktop and CLI visual design reference

## Design direction
Working name: AI Dataset Factory (repository videos-to-dataset). Professional hacker-inspired engineering workstation, not a fictional hacking application. Deep black and charcoal base, emerald/neon-green accent, subtle cyan for secondary telemetry, restrained borders, accessible contrast, dense but readable information, monospace for code and terminal content, standard UI font for navigation. Avoid unnecessary neon, decorative hacker silhouettes, simulated activity and clutter. Light theme also supported. Use native desktop controls and real job/model data, not static mock metrics.

## Desktop dashboard
Top menu/workspace tabs; left navigation for dashboard, source library, ingestion, video/audio, documents, encrypted resources, taxonomy, cross-source evidence, dedup, quality, composition, coverage, exports, jobs, plugins, settings. Main top metrics: sources, active processing, extracted records, dedup, datasets, knowledge domains. Middle: job list with pause/cancel and progress, source-type distribution and coverage. Lower: synchronized source preview and clean extracted content, classification/confidence, region overlays and source list. Bottom: actual CPU/GPU/RAM/VRAM/storage utilization. All workspaces in specifications must have functioning controls.

## Semantic cleanup and review
Timeline tracks scenes, technical events, narration and noise. Original and clean panels, color-coded keep/reject regions, crop/zoom and OCR boxes; original evidence, raw OCR, reconstructed and approved records with uncertainty; reversible edits and audit trail. Example: frame with code, shell terminal, webcam, course branding and player chrome; retain code and command/output regions as separate evidence-linked records; discard irrelevant overlays without losing useful spoken explanation. Never invent occluded information.

## CLI
Matching black/green terminal aesthetic with optional colors (NO_COLOR and non-TTY support), professional progress bars/tables, stderr for progress/logs, stdout for machine-readable output, meaningful exit codes, shell completion, detailed help and examples. No reliance on color alone; plain output available. Suggested command executable: adf or vid2dataset, final choice documented.

## Processing flow
Sources (video, audio, PDFs, Word, slides, spreadsheets, code, images, archives, notebooks and extensible formats) -> secure ingestion and encryption -> native structured extraction / selective OCR / ASR / vision -> common intermediate representation -> open-world intelligence -> semantic cleanup / cross-source fusion / dedup / quality and review -> composition, tokenization, sharding, leakage-safe splits -> text/code/vision-language/multimodal exports. Quarantine uncertain/restricted content with reason and evidence. Prefer original code files, native slides/equations, vector diagrams and spreadsheet data over screenshots when equivalence is verified.

## Concept art
The intended design is a realistic high-detail dark hacker-style desktop dashboard plus matching CLI terminal, with dense technical panels and emerald highlights. The visual reference is inspiration only; do not replicate fictional metrics or decorative scenes as functional application content.

### Primary visual reference

![AI Dataset Factory cyberpunk dashboard](AI%20Dataset%20Factory%20Cyberpunk%20Dashboard.png)

The original PNG supplied by the project owner is the primary aesthetic reference. The [SVG mockup](desktop-cli-reference.svg) is a supplementary layout reference. Follow the written accessibility and functional requirements; illustrative metrics and decorative backgrounds are not production data.
