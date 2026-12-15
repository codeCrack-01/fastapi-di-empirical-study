# Restoration: non-T attempts, memory-safe status

Rules fixed before running: `analysis/out/runnability/restoration_protocol.md`, sha256 `cde8a248e08cd22324d9456d0b29a7e1955e55e7169e22fff5a69aae16b0aca8`.

Population: 88 non-T attempts, 73 non-usable, T apps skipped entirely. Baseline usable: 15/88 (17.05%); among the non-usable set, 0/73.

## Retry status

The R1-R5 environment retries have **not** been run. The run is 73 sequential installs, including six timeout retries at 60 minutes, on a 14 GB machine the user reports has crashed three times; starting it without a memory-safe supervisor was judged unsafe. No app was re-run and no T app was touched.

## Python-version check over the non-T set

Attempts with constraint data: 73; no declared constraint: 0.

| Single interpreter | Constraint satisfied |
|---|---:|
| 3.10 | 17 |
| 3.11 | 33 |
| 3.12 | 52 |
| 3.13 | 49 |
| 3.15 | 48 |

No single version satisfies all declared constraints in this set (constraints include `>=3.14` and exact `3.12`/`<3.13`). The best single version is **3.12** at 52 of the 73 attempts.

Cumulative usable rates per step, per band, and remaining causes are unavailable because no retry step was executed; the fixed rule (35/25) therefore cannot be evaluated.
