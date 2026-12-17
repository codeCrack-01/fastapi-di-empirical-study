# Corpus and extractor version labels

This note records the version labels that files actually declare, as distinct
from the labels in directory names. Frozen report directories are read-only;
none were renamed or edited.

| Location | Files | Internal schema / extractor | Directory label status |
|---|---:|---|---|
| `corpus/reports/` | 3,587 | 3,584 schema 0.2 / extractor 0.2.1; 3 schema 0.2 / extractor 0.2.0 | No version suffix; frozen set. |
| `corpus/reports_v0.3/` | 2,179 | schema 0.3 / extractor 0.3.0 | Agrees. |
| `corpus/reports_v0.4/` | 2,179 | schema 0.2 / extractor 0.2.1 | **Mismatch:** directory says v0.4; files say schema 0.2 / extractor 0.2.1. Retained in place and documented. |
| `corpus/reports_v0.5/` | 2,179 | schema 0.5 / extractor 0.5.0 | Agrees; current corpus outputs. |
| `corpus/archive_2026-09-13_schema0.1/` | archive | schema 0.1 | Agrees. |

Metadata files:

- `corpus/manifest.json`: `schema_version = "0.2"`; accepted entries carry
  `extractor_schema_version = "0.2"` and `extractor_version = "0.2.1"`.
- `corpus/candidates.json`: `schema_version = "0.1"` (5,000 candidates).
- `corpus/exclusion_log.json`: `schema_version = "0.2"` (2,821 excluded).

Code and project labels:

- `extractor/config.py:4-5`: `SCHEMA_VERSION = "0.5"`,
  `EXTRACTOR_VERSION = "0.5.0"`.
- Schema 0.5 extractor tag: `corpus-extractor-v0.5` at commit
  `9d30f0dcb1c9e1a9ab968f75e4337b2158b4ded1`.
- `pyproject.toml:3`: project version `0.5.0`.
- `analysis/reextract_corpus.py` defaults to `corpus/reports_v0.5` and writes
  the active schema 0.5 / extractor 0.5.0 reports.

Regeneration check: a clean checkout of `corpus-extractor-v0.5` regenerated all
2,179 reports. Every report differed from `corpus/reports_v0.5/` only in
`repo.analysis_date` (saved `2026-10-15`; regenerated `2026-12-17`).
