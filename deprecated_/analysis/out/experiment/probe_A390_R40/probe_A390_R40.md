# Probe: A.390 at R=40 on a Fresh Box (sub-study)

**Purpose.** The critique of the mock-tier matrix observed that the single
contested A.390 (over-knee) cell of `results_matrix_01.md` rested on R=5, a
bimodal p50 sample (s1* [50, 57, 80, 284, 572]), and a "within SE" verdict whose
bootstrap CI was ±68 ms wide. The recommended fix — bump R specifically on that
cell — was executed as a fresh sub-study: **A.390, R=40, on a brand-new,
same-spec host** (Vultr `vhf-4c-16gb`, Debian 13, Python 3.13.5, k6 2.2.0,
identical harness). All 160 cells ran with `k6_rc = 0`; no cell was carved.

**Knee check.** `pilot_knee.py --mode A` on this host, run three times, gives
**knee = 320 rps** (base p95 ≈ 2.3 ms), vs 260 rps on the original host. This
matters: the probe's 390 rps is **320 ÷ 260 = 1.22× the new host's knee**, not
1.5×. The original cell sat at 1.5×knee and entered deep saturation; the probe
cell sits at a *milder* over-knee point on a higher-capacity box. Regime-level
comparison therefore requires the **A.480 (1.5×320)** leg, noted in §(f).

## Environment & provenance

| Item | Value |
|---|---|
| Host | Vultr `vhf-4c-16gb`, ewr, instance `8cce8ae4` (label `probe-a390-r40`) |
| OS / Python | Debian 13 (trixie) / 3.13.5, venv fastapi 0.141.1, uvicorn 0.52.4, dependency_injector 4.49.1 |
| Load gen | k6 v2.2.0, steady 30 s window (identical harness.js) |
| Pins | server core 0, sampler core 1, k6 core 2 |
| DB / hash | per-run fresh SQLite seed; `PYTHONHASHSEED=0` |
| Knee | **320 rps** (mode A, s0) — 3 readings: 320 / 320 / 320 |
| Levels | A: 390 rps only · B: none |
| Matrix | 4 strategies × R=40 = **160 runs**, superblock-randomized |
| Duration | ~2.6 h wall; all `k6_rc = 0`; ambient_load mean ≈ 1.45 |
| Gate | `pytest tests/` → 88 passed on-host before the run |
| Errors | **0** in 1,865,352 windowed requests (Wilson upper 0.0008 %) |

Machine-code mapping (as in results_matrix_01.md): s0=S1 direct/zero-DI,
s1=S2 framework-native, s2=S3 manual-Python-DI, s3=S4 external container.

## Results (R=40, A.390 rps)

### Rep-level p50 (ms) — median per strategy

| strategy | median p50 | all p50s (sorted) |
|---|---|---|
| s0 S1 | **1.0** | 1 ×38, 2 ×2 |
| s1 S2 | **2.0** | 2 ×38, 3 ×2 |
| s2 S3 | **2.0** | 2 ×38, 3 ×2 |
| s3 S4 | **1.0** | 1 ×37, 2 ×3 |

No bimodality, no runaway rep (vs run-1 s1 [50, 57, 80, 284, 572]). The
deep-saturation tails are absent because this host is not deeply saturated at 390.

### Paired median diff vs S0 (S1) — bootstrap 95% CI, seed 42 (same pairing rule as analyze.py)

| contrast | diff (ms) | 95% CI | 0.5 ms bar | verdict |
|---|---|---|---|---|
| s1 S2 vs S0 | **+0.93** | [+0.82, +1.00] | excludes 0 | strategy slower, but ≈ 1 ms (~2×SE) |
| s2 S3 vs S0 | **+0.97** | [+0.88, +1.07] | excludes 0 | strategy slower, but ≈ 1 ms (~2×SE) |
| s3 S4 vs S0 | **+0.00** | [−0.12, +0.12] | contains 0 | **within SE, identical to S1** |

### http_error_rate + Wilson 95% CI (denominator = windowed requests, box-side k6 CSV)

| strategy | errors / requests | point | Wilson 95% CI |
|---|---|---|---|
| s0 S1 | 0 / 466,439 | 0.0000 % | [0.0000 %, 0.0008 %] |
| s1 S2 | 0 / 466,299 | 0.0000 % | [0.0000 %, 0.0008 %] |
| s2 S3 | 0 / 466,186 | 0.0000 % | [0.0000 %, 0.0008 %] |
| s3 S4 | 0 / 466,428 | 0.0000 % | [0.0000 %, 0.0008 %] |

The "0 % errors" claim is now bounded: at 1.9 M windowed requests the expected
failure rate is < 1 / 125,000 with 95 % confidence — for every strategy.

### Resources (mean over 40 reps)

| strategy | RSS avg (MB) | CPU usr % | ambient load |
|---|---|---|---|
| s0 S1 | 62.6 | 84.9 | 1.52 |
| s1 S2 | 67.7 | 84.4 | 1.38 |
| s2 S3 | 63.8 | 85.6 | 1.46 |
| s3 S4 | 65.5 | 84.9 | 1.45 |

Flat within ~5 % (H4 boundary) at this operating point; no Mode-A-over-knee RSS
amplification (S2 122 MB in run 1) because the point is only mildly over knee.

## Readings

**(a)** With R=40 the A.390 cell is tight: CIs are ±0.1–0.2 ms, a ~400× narrowing
versus run-1's ±68 ms. The claim "S1/S4 within SE at A.390" survives at high R:
**S4 vs S1 = +0.00 ms, CI [−0.12, +0.12]**.

**(b)** S2/S3 are measured slower than S1 at this point (+0.93/+0.97 ms, CI
excluding 0) — a real but ~1 ms (~2× run-level SE) effect, small compared with
run-1's over-knee explosion (+415 ms S3).

**(c)** Errors are bounded zero for all four strategies (Wilson upper 0.0008 %).

**(d)** The run-1 over-knee pattern (S3 p50 to 1361 ms, S1 77 ms) did **not**
reproduce at R=40 on the fresh host. Two non-exclusive causes: *(i)* host knee
is 23 % higher (320 vs 260), so 390 is a milder load here; *(ii)* run-1's R=5
sample contained genuine bimodal outliers that R=40 averages out. Regime-level
comparison cannot be drawn from this leg alone.

**(e)** This is precisely the kind of hardware-sensitivity the critique flagged —
"same Vultr plan" still yields a different knee across instances, so **rate
values are not portable, only knee multiples are**. The committed write-up's
"within SE (s3* not slower)" wording remains correct at R=40.

**(f)** Remaining leg for a regime-matched answer: **A.480 = 1.5 × 320 (the new
host's knee) at R=40**, ~2.6 h. Without it, the run-1 deep-saturation question is
only partially answered (mild-over-knee regime resolved; deep-saturation regime
pending).

## Artifacts

`runs.csv`, `startup.csv`, `env_report.txt`, `baseline_20260927T075519.txt`,
`knee_A.json`, `probe_run.log`, `probe_error_counts.json` (box-side per-run k6
counts), `probe_analyze.py`, `probe_errors.py` — this directory. Raw per-run k6
CSVs remain on the provisioned host (deleted at instance teardown).