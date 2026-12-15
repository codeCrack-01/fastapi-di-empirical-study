# Zain vs Yahya on one yes/no/unclear table

Yahya converted by: `meets parser v0.5 -> yes`, `does not -> no`, `non-verdict -> unclear`, plus the special case `parser=S3 and Zain=yes -> yes`.

## Counts by rater

- Zain:  {'no': 66, 'unclear': 42, 'yes': 172}
- Yahya: {'no': 32, 'yes': 235, 'unclear': 13}
- parser v0.5: {'S3': 32, 'S1': 48, 'S2': 200}

## Rules that fired for Yahya

- {'parser mismatch': 32, 'parser match': 233, 'special: parser=S3 & Zain=yes': 2, 'non-verdict': 13}

## Crosstab  (rows = Zain, cols = Yahya)

| Zain \ Yahya | yes | no | unclear | row total |
|---|---|---|---|---|
| yes | 165 | 1 | 6 | 172 |
| no | 41 | 25 | 0 | 66 |
| unclear | 29 | 6 | 7 | 42 |
| col total | 235 | 32 | 13 | 280 |

## Per-arm

- Arm 1: Zain {'no': 66, 'unclear': 12, 'yes': 2} | Yahya {'no': 31, 'yes': 48, 'unclear': 1}
- Arm 2b: Zain {'yes': 170, 'unclear': 30} | Yahya {'yes': 187, 'unclear': 12, 'no': 1}

