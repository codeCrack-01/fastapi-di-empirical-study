# S3 upgrade: Fowler DI forms

Status: implemented, tested, corpus re-run to `corpus/reports_v0.5/`. The new S3
count is **not** an accuracy claim — see §6.

---

## 1. What changed

S3 ("manual / application-side resolution") previously fired on three kinds only:
`ambient_state_provider`, `local_di_alias`, and `callable_class_dependency`. It now
also recognises the three forms Fowler distinguishes, plus explicit attribute
injection, in a new module `extractor/manual_di_forms.py`:

| kind | form | confidence | how it is evidenced |
|---|---|---|---|
| `constructor_injection` | constructor injection | **direct** | a class RECEIVES a collaborator and stores it on `self`, AND a call site in the repo CONSTRUCTS that class handing a constructed object in |
| `setter_injection` | setter injection | **direct** | a `set_*`/`inject_*`/… method stores a received collaborator, AND a call site hands a constructed object to it |
| `interface_injection` | interface injection | heuristic | an `ABC`/`Protocol` declares an abstract injection method, a concrete subclass implements it, AND a call supplies a constructed object |
| `attribute_injection` | explicit attribute injection | heuristic | `obj.dep = Collaborator()` on a local receiver of an in-file class, where `obj.dep` is **later invoked** as a collaborator |
| `service_locator` | service locator | heuristic | registry `.get/.resolve/subscript` lookup — **recorded but excluded from S3** |

`service_locator` is deliberately **not** an S3 kind (`verdict.NON_S3_KINDS`): it is
a different coupling mechanism, not a fourth spelling of DI.

Precedence is unchanged and now canonical everywhere as **S4 → S2 → S3 → S1**
(S1 is the residual/null result, not a positive "no DI" category). S2 and S4 rules
are untouched.

## 2. Design: precision first

A form fires only when BOTH halves of a dependency-supply relationship are visible
in the AST — the *consumer* that stores a collaborator, and a *supplier* that hands
a constructed object in. The rules that keep ordinary code out of S3:

- a constructor that only takes arguments is not injection; the parameter must be
  **stored on `self`** and the class must **use** that attribute (call it) or
  annotate it as a non-data type;
- a "constructed dependency" must be a **class-like instantiation** (CapWords
  callee, or a class defined in the file). Ordinary method calls
  (`self._raw.cursor()`) and factory functions (`parse_log()`) are not dependencies
  — treating them as such was the source of the first draft's false positives such
  as `CompilationResult(...)` and `_WrappedCursor(self._raw.cursor())`;
- attribute injection additionally requires the receiver to be an in-file class,
  the collaborator to be an in-file class, and the assigned attribute to be
  **invoked on the receiver** afterwards, not merely written;
- constructor and setter halves are linked **repository-wide** (the consumer class
  and the composition root usually live in different modules); service evidence is
  production-code only;
- sites sharing a source location are collapsed to the most specific form, so one
  `obj.inject_dep(Dep())` is not counted as both interface and setter.

Two provenance fields (`evidence_type`, `confidence`) were added to `ManualDiSite`
so each form's precision can be measured on its own.

**Stated limitations.** Interface and attribute injection are heuristic and
under-count: both are observed only within a single file, so a cross-module
interface implementer or a cross-module attribute receiver is missed. Constructor
and setter linking is by class name / method name, so a same-named class in two
modules could in principle cross-link. Attribute injection is intentionally very
strict and fired on only 1 repository; that is an admitted under-detection, not a
claim of completeness. No pattern is asserted beyond what the AST shows, and no
absence is treated as proof of no DI.

## 3. Tests

`extractor/tests/test_manual_di_forms.py` (new) runs the real pipeline
(`analyze_repo` + `classify_report`) over fixtures: each form as a true positive,
plus negatives (data class, literal construction, inheritance without supply,
module-level singleton, unrelated setter, bare import), the interface/setter
de-duplication, service-locator-recorded-but-not-S3, and precedence (S4 and S2
outrank the forms; forms alone are S3). The stale `test_manual_beats_framework`
was corrected to `test_framework_beats_manual` to match canonical order.

```
$ .venv/bin/python -m pytest extractor/tests corpus/tests -q
38 passed
```

## 4. Corpus re-run

Same accepted set (N=2,179), same eligibility and settings; prior outputs
preserved (`reports_v0.3`, `reports_v0.4`). New set: `corpus/reports_v0.5/`,
schema `0.5` / extractor `0.5.0`. Driver: `analysis/reextract_corpus.py`; comparison:
`analysis/compare_reports.py`; evidence ledger: `analysis/s3_evidence_audit.py` →
`analysis/out/s3_evidence_v0.5.csv`.

### Distribution

| label | v0.4 | v0.5 | Δ | control* |
|---|---|---|---|---|
| S1 | 758 | **518** | −240 | 759 |
| S2 | 1369 | 1368 | −1 | 1368 |
| S3 | 45 | **286** | +241 | 45 |
| S4 | 7 | 7 | 0 | 7 |
| total | 2179 | 2179 | 0 | 2179 |

\* *control* = the v0.5 run with the new form/service-locator evidence stripped.
Because it shares the run's aggregate counts, `control → v0.5` isolates the form
upgrade from every other difference between the two extractors.

### Transition table (old → new)

| old | new | n |
|---|---|---|
| S1 | S1 | 517 |
| S1 | **S3** | **241** |
| S2 | S1 | 1 |
| S2 | S2 | 1368 |
| S3 | S3 | 45 |
| S4 | S4 | 7 |

- **Isolated form effect:** exactly **241 S1→S3**, nothing else moves. S2 and S4
  are untouched by the forms — framework DI and containers still outrank manual
  wiring.
- **The one S2→S1 is not the forms.** `lsst-sqre/jira-data-proxy` loses 2
  `Depends` because one source file (`handlers/external.py:63`) uses
  `except InvalidURL, ValueError:`, which is invalid Python 3 and fails `ast.parse`;
  the file is skipped and its constructs vanish. This is a pre-existing
  parse/version difference (the control shows it too), not a regression from this
  work. It is flagged here rather than hidden.

### S3 evidence by type

Restricted to the 286 S3 repositories:

| kind | repos | sites | direct | heuristic |
|---|---|---|---|---|
| constructor_injection | 270 | 2629 | 2629 | 0 |
| ambient_state_provider | 45 | 144 | 0 | 144 |
| setter_injection | 25 | 61 | 61 | 0 |
| interface_injection | 3 | 6 | 0 | 6 |
| attribute_injection | 1 | 1 | 0 | 1 |

Across **all** repositories (evidence, not just S3-labelled): constructor 811
repos / 10,559 sites; setter 82 / 253; interface 22 / 44; attribute 3 / 5;
service_locator 538 / 7,766 (recorded, not S3). Repo-level and site-level counts
are reported separately on purpose: a repository with one site and one with fifty
both count once at repo level.

Every S3 row is traceable to repo id, evidence type, file + line/column, a short
AST explanation, and direct-vs-heuristic in
`analysis/out/s3_evidence_v0.5.csv`.

## 5. Human-reference check

The only human labels available are the peer-review set: **Arm 1 = 80 repos the
old parser called S1**, **Arm 2b = 200 repos it called S2**. They were collected
to adjudicate the **S1/S2 boundary** (Arm 1 Q1 = "some DI mechanism present?",
Q2 = "FastAPI-native DI?"); **the set contains no human-labelled S3 positives.**

- **Arm 2b (S2):** all 200 remain S2 under v0.5 — **zero flips**. The forms do not
  override framework DI.
- **Arm 1 (old S1):** v0.5 promotes **32** to S3. Zain (Q1) said *yes* on 2, *no*
  on 24, *unclear* on 6; Yahya labelled 31 of them S1.

On the Arm-1 stratum this reads as low precision (vs Zain `no` ≈ 0.08; vs Yahya
`S1` ≈ 0.03). **This must be read with its caveats, not as a verdict:**

- the stratum was drawn to be *zero-DI per the old parser* and to test a
  FastAPI-native question; a rater answering "no" there means "no FastAPI-native /
  library mechanism I recognise", which is not the same as "no manual constructor
  wiring";
- hand inspection of a sample shows the promotions are mixed: some are genuine
  composition roots (`ACANX/FinvQuant`, `ClearGlassInc/Opal-Koboi`,
  `AsusFarstrider/oracle-core`, `zhuyuc/Second-Person` wires through an
  `app/container/` module), while other repositories are plainly not DI;
- the earlier, looser detector produced obvious false positives
  (`CompilationResult(...)` results, cursor wrappers); the tightened rules removed
  those.

## 6. Change / unexpected / limitations

- **Change:** S3 gains the three Fowler forms and explicit attribute injection;
  S1 518, S3 286 (was 45). S2/S4 unchanged. Precedence canonically S4>S2>S3>S1.
- **Unexpected:** (a) one S2→S1 from an invalid-syntax source file, unrelated to
  this work; (b) attribute injection, once tightened, is essentially unused (1
  repo) — the bounded evidence it requires is rare in this corpus; (c)
  `service_locator` is very common (538 repos) but correctly does not move S3.
- **Limitations / do not over-claim:** the new S3 set is **not corroborated** by
  the available human labels, which were neither drawn from S3 candidates nor
  asked the manual-wiring question. The human-reference numbers above are a
  *caution flag*, not a precision estimate, because the reference population is
  unrepresentative. **A dedicated S3 validation — a human-rated sample drawn from
  the 241 newly-promoted repositories — is required before the new S3 count is
  published as an accuracy improvement.** A higher S3 count is not evidence of a
  better parser by itself.
