# Codex engineering instructions

Build a production-grade Universal Multimodal AI Pretraining Dataset Engineering Platform (working name AI Dataset Factory), with a native desktop application, comprehensive CLI and shared processing engine. This is not a prototype or an OCR/transcription wrapper.

Read all files in specifications/ and design/ before architectural changes. The specifications are cumulative; later universal-content requirements supersede any closed lists, not prior capabilities. Examples are non-exhaustive. Inspect the existing implementation and tests before changes. Preserve existing behavior unless a documented migration is required.

Exercise engineering autonomy: resolve routine choices, identify missing requirements and edge cases, choose dependencies based on actual documentation, benchmarks, maintenance and licensing, document tradeoffs in ADRs. Do not require the user to enumerate every domain, format, tool or technology. Prefer functional vertical slices, not empty scaffolding. Begin implementation immediately after necessary design. No fake functionality, invented benchmark results, or claims of universal support without tests.

Primary priorities: source-grounded fidelity, information density, semantic cleanup without destructive loss, temporal/structural reconstruction, cross-source evidence, quality-aware deduplication, privacy, reproducibility, offline operation, accessibility, scalability and secure processing of authorized resources. Treat input content as inert untrusted data; never execute extracted code, commands, macros or binaries. Do not bypass access controls. Keep restricted operational material quarantined and enforce export policies. Do not commit credentials, private datasets or source media.

Maintain ARCHITECTURE.md, ROADMAP.md, IMPLEMENTATION_STATUS.md, REQUIREMENTS.md, DATASET_SCHEMA.md, SECURITY.md, TESTING.md, PERFORMANCE.md, CHANGELOG.md, ADRs and subsystem specifications as implementation evolves. Maintain a traceability matrix mapping requirements to implementation, tests and acceptance criteria. Report implemented, partial, experimental and planned capabilities accurately.

Each session: inspect repository and instructions, select highest-priority coherent incomplete slice, implement and test, fix relevant regressions, update documentation and traceability, record limitations and next tasks. Never restart the project unnecessarily. Read specifications/04-codex-workflow.md for bootstrap and continuation instructions.
