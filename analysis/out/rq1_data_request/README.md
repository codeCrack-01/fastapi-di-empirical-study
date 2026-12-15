# RQ1 hand-reading samples

Seed: **20261209** (`random.Random(20261209)`), uniform without replacement.

- `sample_no_mechanism.csv` — 50 of the 518 repos labelled **S1** by `corpus_labels_v0.5.csv`.
- `sample_handwire_flagged.csv` — 50 of the 989 repos with at least one `manual_di_sites` or `ambient_state_providers` entry; `locations` gives file:line:kind, capped at 8.
- `sample_handwire_not_flagged.csv` — 50 of the 1190 repos with neither entry.

Locations are repo-relative. Ambient entries include the function name; the line is the `def` line when found, otherwise blank.
