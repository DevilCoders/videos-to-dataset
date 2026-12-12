# Universal content and document processing (requirements 51–73)

## 51. Universal architecture
All lists in every specification are illustrative minimum targets, not closed support boundaries. Use general recognition primitives, open-world classification, dynamic taxonomy, domain profiles and plugin adapters for unfamiliar technical subjects, tools, programming languages and formats. Unknown does not mean irrelevant.

## 52. Open-world classification
Recognize known and previously unseen content; multi-label, provisional categories, structure detection, terminology discovery, generic extraction and uncertainty review. Use hierarchical taxonomies, embeddings, zero/few-shot classification, clustering, layout/structural recognition, optional local VLMs and reviewed feedback. Preserve evidence and never treat model labels as verified truth.

## 53. Dynamic taxonomy
Versioned unlimited hierarchy, aliases, synonyms, cross-domain relationships, user/imported categories, candidate discovery, merge/split/migration, confidence and approval of suggested categories. Label collections, documents, chapters, pages, scenes, regions and records independently; support overlapping domains.

## 54. Format ingestion
Universal adapter registry with signatures/MIME/container/encoding/version/integrity/encryption/embedded-resource discovery. Adapter capability metadata, rendering/extraction, dependencies, supported versions, encryption and limitations. Preserve and report unknown/corrupt formats. Adding an adapter must not require rewriting shared processing.

## 55. Format families
Initial targets, not exhaustive: TXT/Markdown/RTF/HTML/XML/AsciiDoc/reStructuredText/LaTeX; PDF/PDF-A/DOC/DOCX/ODT/EPUB/scans; PPT/PPTX/ODP; XLS/XLSX/XLSM/XLSB/ODS/CSV/TSV; JSON/JSONL/YAML/TOML/Arrow/Parquet/SQLite/exports; source/config/log/diff/build/API specifications/notebooks/repositories; PNG/JPEG/TIFF/WebP/BMP/SVG/engineering images; ZIP/7Z/RAR/TAR/GZIP/XZ/BZIP2 and nested archives. Clearly report native, rendering-based, partial, experimental or unsupported features. Video/audio from core spec remain supported.

## 56. PDF intelligence
Native, scanned, mixed, multilingual, multi-column, technical, academic, math and password-encrypted PDFs. Extract text, hierarchy, code, shell, equations, tables, charts, diagrams, schematics, raster/vector assets, footnotes/references, links, annotations, forms and authorized attachments. Native extraction first, selective region/page OCR for scans, broken encodings, incomplete text and technical image content. Reading order, cross-page continuity, meaningful headings; remove decorative headers/footer/branding/page numbers/promotions while retaining provenance.

## 57. Encrypted resources
User-supplied valid credentials for supported PDFs, Office documents, archives and other formats; no cracking, brute-force or access-control/DRM bypass. Interactive masked prompts, file/directory/collection/batch password assignment, secure references and optional OS keychain, secure password-file/stdin automation (not command-line password arguments). Never persist passwords in plaintext or leak into logs, records, exports, histories, reports, telemetry or crash dumps. Process in memory where practical; restricted isolated preferably encrypted temp storage, minimal lifetime, cleanup and crash recovery. Never overwrite/decrypt originals permanently. Distinguish required/wrong/unsupported/corrupt/permission/decrypted/extracted states. Continue accessible files and queue locked items; resume after valid credentials. Password possession does not establish training rights.

## 58. Word/documents
Native structural extraction: sections/styles, headings, paragraphs, lists, tables, code, equations, figures/images/captions, foot/endnotes, references, links, annotations, text boxes, objects and relationships. Track changes/comments/hidden text with explicit policies; default final content, not deleted revisions or comments. Selective embedded image OCR. Remove decorative templates/repeated branding, never execute macros/scripts/active content.

## 59. Presentations
Native slide structure, shapes/connectors, text boxes, notes, images/vector graphics, charts/tables/equations/code/commands, embedded media, animation metadata and relationships. Reconstruct reading order and diagrams; process embedded videos through shared engine. Remove decorative title/biography/promotional/closing slides, repeated templates, logos, contact/subscription elements; keep meaningful headings and cumulative derivations/diagram states. Never execute active content.

## 60. Spreadsheets
Workbook/sheet/cell coordinates, values, headers, table boundaries, formulas separately from cached results, units, named ranges, merges, comments, chart/pivot/format/validation metadata when meaningful. Distinguish raw data, calculation models, experiments, reference/config tables and exercises. Extract dependencies where possible; preserve units, formulas and explanations; never fabricate results or execute macros, external connections or unsafe formulas. Remove empty/decorative/admin regions and duplicates. Export structured CSV/Parquet/Arrow/JSON/tables, formula records and chart-data pairs.

## 61. Books/manuals
Reconstruct chapters, TOC, sections, code, derivations, figures/captions, glossary, exercises, references, appendices, cross-references, footnotes and index. Exclude irrelevant front matter/promotions but preserve meaningful introductions and attribution/rights metadata. Logical chunking across page boundaries.

## 62. Archives
Safe recursive extraction of mixed collections, nested/encrypted archives, source/lab/notebook packages and embedded resources. Prevent bombs, traversal, symlink abuse, recursion and resource exhaustion with quotas. Preserve paths/hierarchy and deduplicate files. No installers/scripts/binaries executed.

## 63. Native-first extraction
Priority: native structured data, native text/vector, embedded resources, layout-aware parsing, selective OCR, OCR consensus, optional VLM interpretation, human review. Avoid rasterizing all digital documents. Trace and audit methods and retain evidence.

## 64. Unified representation
Versioned common intermediate representation for document trees, temporal sequences, spatial regions, spans, code, commands, equations, tables, images/audio/video, diagrams/graphs, embedded resources and typed relationships, provenance/confidence/uncertainty. Locators: video time/frame/box, PDF page/box, Word paragraph/section, slides/shapes, workbook/sheet/cell range, source path/line, notebook cell, nested archive path and resource ID. Every format shares cleanup, evaluation, dedup and export stages.

## 65. Cross-source fusion
Identify related videos, books, slides, source files, spreadsheets, lab notes, notebooks and transcripts through hierarchy, names, metadata, similarities, embeddings and explicit references. Prefer verified native code over OCR, original vectors over screenshots, native slides/equations over low-quality visual extraction. Preserve complementary explanations and every provenance link. Require evidence for identity; retain conflicting versions, never silently merge them.

## 66. Universal semantic cleanup
Operate at collection, file, chapter, page, slide, sheet, scene, region, paragraph, sentence, table, code, diagram and record levels. Remove ads, teasers, repetitive intros, decorative images, logos, watermarks, templates, blank content, irrelevant boilerplate, navigation/footer/page numbering, unrelated personal details, encoding/OCR artifacts and redundant material. Keep meaningful technical headings, context, unusual/unrecognized content and source attribution/rights separately. Reversible, domain/source-aware decisions.

## 67. Cross-format deduplication
Exact, structural, perceptual and semantic comparison across video, slides, PDFs, Word, source, notebooks, images, transcripts, spreadsheets and collections. Evidence clusters with canonical best-quality representation and all supporting source links. Preserve versions, complementary explanations, meaningful differences. Group duplicate families across train/validation/test splits.

## 68. Evidence quality
Rank native availability, fidelity, completeness, resolution, structure, character accuracy, version consistency, relevance, provenance and authorization. Source-grounded, normalized, reconstructed and synthetic representations distinct. No unsupported merges or missing-content invention.

## 69. Dataset composition
Filter/sample by domains including discovered subdomains, type, language, source, difficulty, quality, rights, depth, token budget, multimodal needs, coverage and diversity. Report over/underrepresentation, duplicates, low-quality collections, unknown categories, missing metadata and version conflicts. No synthetic gap filling by default; optional synthetic enrichment separate.

## 70. Desktop workspaces
Universal source library; document studio (native preview, structure, OCR overlays, reading order, tables/diagrams, before/after); taxonomy explorer/editor; encrypted resource manager (masked credentials, locked queues, retries); evidence explorer (canonical versions/conflicts); composition studio and knowledge coverage dashboard. Extend rather than duplicate shared GUI.

## 71. CLI extension
Generalize name if useful. Universal ingest/document/presentation/spreadsheet/archive commands, encrypted inspection/secure credential assignment/retry, taxonomy discovery/edit, source matching/evidence, cross-format dedup, coverage and composition. Unattended processing, machine-readable blockers, GUI parity, no password leaks.

## 72. Acceptance
A mixed educational archive with videos/audio, encrypted and unencrypted/scanned PDFs, Word, PPT, Excel, TXT, code, images, notebooks, books, archives, structured data and unfamiliar subjects must produce validated source-grounded records with semantic cleanup, faithful structures, best evidence, duplicate reduction, provenance, uncertainty, secure credential handling and reproducible export. Unsupported files reported rather than silently discarded.

## 73. Superseding architecture
Open-world knowledge recognition, unlimited domain extensibility, format/extraction plugins, dynamic taxonomy, unified intermediate representation, domain-aware cleanup, cross-source fusion/dedup, secure encrypted processing and production dataset engineering supersede any closed lists. Do not claim untested universal compatibility. Preserve evidence, fall back safely, report limitations and document extension interfaces.
