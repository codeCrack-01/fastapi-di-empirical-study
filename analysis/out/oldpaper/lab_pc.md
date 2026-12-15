# RQ3 on the lab-PC dataset (exploratory)

Protocol hash: `85709ff8edfafa446fcc062ce4c40213cf28b45ed4fb6038ea472c5713f9d6a4`. Exploratory: the data were already seen. `results_new/main/cells.csv`, 2026-11-23.

## 1–2. Paired p99 differences and three margins

Reps are 6 at 200–500, 12 at 600–900, 8 at 1000–1200; the requested 12 reps exist only at 600–900.

### sync

| Rate | Arm | Baseline | Arm n | Delta | 95% CI | 10% margin | 1 ms | 5 ms |
|---:|---|---:|---:|---:|---|---|---|---|
| 200 | s2_depends | 0.8499 | 6 | -0.0732 | [-0.2273, -0.0117] | inconclusive | inconclusive | inconclusive |
| 200 | s3_middleware | 0.8499 | 6 | -0.0661 | [-0.1271, 0.0565] | inconclusive | inconclusive | inconclusive |
| 200 | s4_container | 0.8499 | 6 | -0.0258 | [-0.1866, 0.0983] | inconclusive | inconclusive | inconclusive |
| 200 | s4_dishka | 0.8499 | 6 | +0.0555 | [-0.0719, 0.1234] | inconclusive | inconclusive | inconclusive |
| 300 | s2_depends | 0.6883 | 6 | +0.0823 | [0.0135, 0.1768] | inconclusive | inconclusive | inconclusive |
| 300 | s3_middleware | 0.6883 | 6 | +0.0648 | [-0.0067, 0.1619] | inconclusive | inconclusive | inconclusive |
| 300 | s4_container | 0.6883 | 6 | -0.0292 | [-0.0877, 0.0663] | inconclusive | inconclusive | inconclusive |
| 300 | s4_dishka | 0.6883 | 6 | +0.0544 | [-0.0026, 0.1104] | inconclusive | inconclusive | inconclusive |
| 400 | s2_depends | 0.648 | 6 | +0.1232 | [0.0866, 0.1922] | worse | inconclusive | inconclusive |
| 400 | s3_middleware | 0.648 | 6 | +0.0750 | [0.0494, 0.1660] | inconclusive | inconclusive | inconclusive |
| 400 | s4_container | 0.648 | 6 | +0.0011 | [-0.0184, 0.0182] | inconclusive | inconclusive | inconclusive |
| 400 | s4_dishka | 0.648 | 6 | +0.0986 | [0.0635, 0.1298] | inconclusive | inconclusive | inconclusive |
| 500 | s2_depends | 0.613 | 6 | +0.1447 | [0.0709, 0.2197] | worse | inconclusive | inconclusive |
| 500 | s3_middleware | 0.613 | 6 | +0.1515 | [0.0444, 0.2316] | inconclusive | inconclusive | inconclusive |
| 500 | s4_container | 0.613 | 6 | -0.0206 | [-0.1016, 0.0385] | inconclusive | inconclusive | inconclusive |
| 500 | s4_dishka | 0.613 | 6 | +0.4704 | [0.4071, 0.5403] | worse | inconclusive | inconclusive |
| 600 | s2_depends | 0.6054 | 12 | +0.3576 | [0.2945, 0.4823] | worse | inconclusive | inconclusive |
| 600 | s3_middleware | 0.6054 | 12 | +0.2091 | [0.1685, 0.2431] | worse | inconclusive | inconclusive |
| 600 | s4_container | 0.6054 | 12 | -0.0060 | [-0.0401, 0.0243] | inconclusive | inconclusive | inconclusive |
| 600 | s4_dishka | 0.6054 | 12 | +0.9750 | [0.8838, 1.0651] | worse | inconclusive | inconclusive |
| 700 | s2_depends | 0.6201 | 12 | +0.4721 | [0.4439, 0.7416] | worse | inconclusive | inconclusive |
| 700 | s3_middleware | 0.6201 | 12 | +0.6454 | [0.3398, 0.9202] | worse | inconclusive | inconclusive |
| 700 | s4_container | 0.6201 | 12 | -0.0186 | [-0.0470, 0.0207] | inconclusive | inconclusive | inconclusive |
| 700 | s4_dishka | 0.6201 | 12 | +1.4619 | [1.4290, 1.5235] | worse | worse | inconclusive |
| 800 | s2_depends | 0.8188 | 12 | +1.1846 | [0.7660, 1.3442] | worse | inconclusive | inconclusive |
| 800 | s3_middleware | 0.8188 | 12 | +1.4996 | [1.2663, 1.5906] | worse | worse | inconclusive |
| 800 | s4_container | 0.8188 | 12 | -0.0313 | [-0.3221, 0.1731] | inconclusive | inconclusive | inconclusive |
| 800 | s4_dishka | 0.8188 | 12 | +1.7240 | [1.6249, 1.7612] | worse | worse | inconclusive |
| 900 | s2_depends | 1.4233 | 12 | +1.2332 | [1.1376, 1.4535] | worse | worse | inconclusive |
| 900 | s3_middleware | 1.4233 | 12 | +1.4163 | [1.2346, 1.7045] | worse | worse | inconclusive |
| 900 | s4_container | 1.4233 | 12 | +0.0429 | [-0.0104, 0.2083] | inconclusive | inconclusive | inconclusive |
| 900 | s4_dishka | 1.4233 | 12 | +1.4712 | [1.3613, 1.5516] | worse | worse | inconclusive |
| 1000 | s2_depends | 1.8204 | 8 | +1.4488 | [1.3287, 1.7912] | worse | worse | inconclusive |
| 1000 | s3_middleware | 1.8204 | 8 | +1.5600 | [1.4633, 1.7110] | worse | worse | inconclusive |
| 1000 | s4_container | 1.8204 | 8 | +0.0620 | [-0.0127, 0.0795] | inconclusive | inconclusive | inconclusive |
| 1000 | s4_dishka | 1.8204 | 8 | +1.7101 | [1.4916, 1.7993] | worse | worse | inconclusive |
| 1100 | s2_depends | 2.2302 | 8 | +1.9809 | [1.6519, 2.1132] | worse | worse | inconclusive |
| 1100 | s3_middleware | 2.2302 | 8 | +2.0552 | [1.8891, 2.1327] | worse | worse | inconclusive |
| 1100 | s4_container | 2.2302 | 8 | +0.0572 | [-0.1145, 0.2148] | inconclusive | inconclusive | inconclusive |
| 1100 | s4_dishka | 2.2302 | 8 | +1.7637 | [1.6118, 1.9770] | worse | worse | inconclusive |
| 1200 | s2_depends | 2.6824 | 8 | +2.7266 | [2.5336, 2.9412] | worse | worse | inconclusive |
| 1200 | s3_middleware | 2.6824 | 8 | +2.4382 | [2.2173, 2.5743] | worse | worse | inconclusive |
| 1200 | s4_container | 2.6824 | 8 | -0.0470 | [-0.1603, 0.1842] | inconclusive | inconclusive | inconclusive |
| 1200 | s4_dishka | 2.6824 | 8 | +2.4129 | [2.3286, 3.0140] | worse | worse | inconclusive |

### async

| Rate | Arm | Baseline | Arm n | Delta | 95% CI | 10% margin | 1 ms | 5 ms |
|---:|---|---:|---:|---:|---|---|---|---|
| 200 | s2_depends | 0.9133 | 6 | +0.0641 | [0.0523, 0.0884] | inconclusive | inconclusive | inconclusive |
| 200 | s3_middleware | 0.9133 | 6 | +0.0802 | [0.0621, 0.1049] | inconclusive | inconclusive | inconclusive |
| 200 | s4_container | 0.9133 | 6 | +0.0084 | [-0.0150, 0.0273] | inconclusive | inconclusive | inconclusive |
| 200 | s4_dishka | 0.9133 | 6 | +0.0275 | [0.0028, 0.0412] | inconclusive | inconclusive | inconclusive |
| 300 | s2_depends | 0.8937 | 6 | +0.0601 | [0.0460, 0.0781] | inconclusive | inconclusive | inconclusive |
| 300 | s3_middleware | 0.8937 | 6 | +0.0728 | [0.0595, 0.0947] | inconclusive | inconclusive | inconclusive |
| 300 | s4_container | 0.8937 | 6 | +0.0075 | [-0.0032, 0.0212] | inconclusive | inconclusive | inconclusive |
| 300 | s4_dishka | 0.8937 | 6 | +0.0321 | [0.0108, 0.0421] | inconclusive | inconclusive | inconclusive |
| 400 | s2_depends | 0.8518 | 6 | +0.0724 | [0.0449, 0.1430] | inconclusive | inconclusive | inconclusive |
| 400 | s3_middleware | 0.8518 | 6 | +0.0948 | [0.0648, 0.1010] | inconclusive | inconclusive | inconclusive |
| 400 | s4_container | 0.8518 | 6 | -0.0031 | [-0.0447, 0.0437] | inconclusive | inconclusive | inconclusive |
| 400 | s4_dishka | 0.8518 | 6 | +0.0747 | [0.0408, 0.0765] | inconclusive | inconclusive | inconclusive |
| 500 | s2_depends | 0.7892 | 6 | +0.0582 | [-0.0680, 0.1486] | inconclusive | inconclusive | inconclusive |
| 500 | s3_middleware | 0.7892 | 6 | +0.0995 | [0.0480, 0.1377] | inconclusive | inconclusive | inconclusive |
| 500 | s4_container | 0.7892 | 6 | +0.0047 | [-0.0760, 0.0273] | inconclusive | inconclusive | inconclusive |
| 500 | s4_dishka | 0.7892 | 6 | +0.2277 | [0.1641, 0.3516] | worse | inconclusive | inconclusive |
| 600 | s2_depends | 0.7147 | 12 | +0.0785 | [0.0209, 0.1605] | inconclusive | inconclusive | inconclusive |
| 600 | s3_middleware | 0.7147 | 12 | +0.1583 | [0.0996, 0.2449] | worse | inconclusive | inconclusive |
| 600 | s4_container | 0.7147 | 12 | +0.0627 | [-0.0280, 0.0666] | inconclusive | inconclusive | inconclusive |
| 600 | s4_dishka | 0.7147 | 12 | +0.8320 | [0.7920, 0.9029] | worse | inconclusive | inconclusive |
| 700 | s2_depends | 0.781 | 12 | +0.1051 | [0.0420, 0.1674] | inconclusive | inconclusive | inconclusive |
| 700 | s3_middleware | 0.781 | 12 | +0.1818 | [0.1168, 0.2935] | worse | inconclusive | inconclusive |
| 700 | s4_container | 0.781 | 12 | +0.0019 | [-0.0803, 0.0340] | inconclusive | inconclusive | inconclusive |
| 700 | s4_dishka | 0.781 | 12 | +1.3405 | [1.2222, 1.4216] | worse | worse | inconclusive |
| 800 | s2_depends | 0.9098 | 12 | +0.2984 | [0.1429, 0.4806] | worse | inconclusive | inconclusive |
| 800 | s3_middleware | 0.9098 | 12 | +0.7437 | [0.6061, 0.8561] | worse | inconclusive | inconclusive |
| 800 | s4_container | 0.9098 | 12 | -0.0120 | [-0.1223, 0.2661] | inconclusive | inconclusive | inconclusive |
| 800 | s4_dishka | 0.9098 | 12 | +1.7158 | [1.6351, 1.7896] | worse | worse | inconclusive |
| 900 | s2_depends | 1.4745 | 12 | +0.4475 | [0.3214, 0.5494] | worse | inconclusive | inconclusive |
| 900 | s3_middleware | 1.4745 | 12 | +0.8313 | [0.7635, 0.9692] | worse | inconclusive | inconclusive |
| 900 | s4_container | 1.4745 | 12 | +0.0064 | [-0.0887, 0.0790] | inconclusive | inconclusive | inconclusive |
| 900 | s4_dishka | 1.4745 | 12 | +1.5600 | [1.4941, 1.6685] | worse | worse | inconclusive |
| 1000 | s2_depends | 1.8422 | 8 | +0.6109 | [0.3887, 0.7035] | worse | inconclusive | inconclusive |
| 1000 | s3_middleware | 1.8422 | 8 | +1.0965 | [0.9543, 1.3302] | worse | inconclusive | inconclusive |
| 1000 | s4_container | 1.8422 | 8 | +0.0835 | [-0.0736, 0.1634] | inconclusive | inconclusive | inconclusive |
| 1000 | s4_dishka | 1.8422 | 8 | +1.7428 | [1.6487, 2.0799] | worse | worse | inconclusive |
| 1100 | s2_depends | 2.3401 | 8 | +0.6546 | [0.5936, 0.9559] | worse | inconclusive | inconclusive |
| 1100 | s3_middleware | 2.3401 | 8 | +1.4153 | [1.3439, 1.7024] | worse | worse | inconclusive |
| 1100 | s4_container | 2.3401 | 8 | -0.0365 | [-0.1911, 0.1394] | inconclusive | inconclusive | inconclusive |
| 1100 | s4_dishka | 2.3401 | 8 | +2.3494 | [1.9565, 2.4598] | worse | worse | inconclusive |
| 1200 | s2_depends | 2.8052 | 8 | +0.9309 | [0.6484, 1.0997] | worse | inconclusive | inconclusive |
| 1200 | s3_middleware | 2.8052 | 8 | +1.7789 | [1.4898, 1.9071] | worse | worse | inconclusive |
| 1200 | s4_container | 2.8052 | 8 | +0.1175 | [-0.1262, 0.3254] | inconclusive | inconclusive | inconclusive |
| 1200 | s4_dishka | 2.8052 | 8 | +2.3709 | [2.1474, 2.5801] | worse | worse | inconclusive |

## 3. H1–H3

Exact wording (2026-09-13):

- **H1:** "under a DI-dominated workload (Mode A), mean per-request latency and CPU time differ across strategies, at the microsecond scale, with S1 fastest."
- **H2:** "under a realistic workload (Mode B), the strategy difference is smaller than the run-level measurement error — i.e. the resolver overhead is practically negligible relative to handler work."
- **H3:** "the throughput-saturation knee does not differ across strategies beyond run-to-run variability."

Verdicts on this dataset:

- **H1: not testable.** This dataset is Mode B (real SQLite); no Mode-A cells are recorded in it.
- **H2: not supported as stated.** At 600–1200 the sync s2/s3/dishka and async s3/dishka differences are worse than the 10% margin; many are also worse than 1 ms. Every recorded cell is below the 5 ms absolute margin, so the "practically negligible" reading holds only under that coarse rule.
- **H3: not testable.** The file has a fixed ladder and no knee search; no per-arm knees are recorded.

## 4. Tier-2 S2 − S1 p99 below and at the S2 knee

| App | Knee | Position | Rate | S1 p99 | S2 p99 | S2−S1 | n S1/S2 |
|---|---:|---|---:|---:|---:|---:|---|
| ciiceronee | 2560 | below | 1920 | 3.0 | 7.0 | +4.000 | 3/3 |
| ciiceronee | 2560 | at | 2560 | 4.0 | 3.0 | -1.000 | 5/5 |
| vstorm-co | 1280 | below | 960 | 2.0 | 6.0 | +4.000 | 3/3 |
| vstorm-co | 1280 | at | 1280 | 3.0 | 5.0 | +2.000 | 5/5 |
| johnsonhk88 | 160 | below | 120 | 75.02 | 67.25 | -7.770 | 3/3 |
| johnsonhk88 | 160 | at | 160 | 139.06 | 132.02 | -7.040 | 5/5 |
| azure-samples | 2560 | below | 1920 | 3.0 | 5.0 | +2.000 | 3/3 |
| azure-samples | 2560 | at | 2560 | 4.0 | 3.0 | -1.000 | 5/5 |

## 5. Human arms

| Arm | n | Raw agreement | Rater A classes | Rater B classes | κ | AC1 |
|---|---:|---:|---|---|---:|---:|
| 1 | 68 | 94.12% | {'S1': 66, 'S2': 2} | {'S1': 66, 'S2': 2} | -0.0303 | 0.94 |
| 2b | 164 | 99.39% | {'S2': 164} | {'S2': 163, 'S4': 1} | 0.0 | 0.9939 |

