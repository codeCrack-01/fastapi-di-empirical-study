# Two-rater labelling kit

Files in this directory:

- `rater_zain.csv` — rater sheet for Zain.
- `rater_yahya.csv` — rater sheet for Yahya.
- `merge_labels.py` — agreement reporter for two completed sheets.

## Procedure

1. Each rater fills their own sheet independently.
2. Do not compare, copy, or inspect the other rater's sheet until both sheets are complete.
3. Keep the row IDs and row order unchanged.
4. Fill the empty `is_authorization` column and the `reason` column for every row.
5. Do not create a merged or prefilled sheet before both raters have finished. The merge script reports agreement and disagreements without writing a merged file.

## Merging

Run after both sheets are complete:

```bash
python3 merge_labels.py rater_zain.csv rater_yahya.csv
```

The script refuses to run if either sheet has an empty `is_authorization` cell, and names the affected rows. When both sheets are complete, it reports raw agreement, Cohen's kappa, the disagreement count, and every disagreeing row with both labels and both reasons side by side.
