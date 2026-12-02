# Changelog

## 0.1.0

First experimental release of the independent ArchivAI dataset-audit component.

- Validate line manifests, local paths, missing files and explicit review states.
- Detect documents, source hashes and identical crop bytes shared across experimental splits.
- Optionally require explicit review and reject unresolved bracketed uncertainty markers.
- Calculate micro-averaged character and word error rates with documented normalization.
- Run a repeatable, isolated synthetic demonstration through the real CLI.
- Document assisted transcription, review conventions and experiment limitations.

Requires Python 3.12+; no third-party runtime dependencies. Licensed GPL-3.0-only.

This release is a prototype. It does not include historical archive scans, actual transcriptions, the private ArchivAI application, model weights, training code or a validated historical recognition benchmark. Validation cannot certify transcription accuracy or dataset rights. Exact-byte checks may miss re-encoded copies. Command-line output and formats may change in later releases.
