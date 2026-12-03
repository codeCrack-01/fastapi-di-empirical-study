# Agreement recomputation (clean)

Human verdicts are raw and blind; non-verdicts (`unclear`, `-`, blank, unavailable) are dropped as missing, never a category. Universe `{S1,S2,S3,S4}`. `po` = raw agreement; kappa = Cohen; AC1 = Gwet.

## Human-human (Zain vs Yahya)

| table | n | po | Cohen kappa | Gwet AC1 |
|---|---|---|---|---|
| 1a. Arm 1: full strategy universe ['S1', 'S2', 'S3', 'S4'] | 68 | 0.9412 | -0.0303 | 0.9400 |
| 1b. Arm 1: binary {none, DI} | 68 | 0.9412 | -0.0303 | 0.9376 |
| 1a. Arm 2b: full strategy universe ['S1', 'S2', 'S3', 'S4'] | 164 | 0.9939 | 0.0000 | 0.9939 |
| 1b. Arm 2b: binary {none, DI} | 164 | 1.0000 | undefined | 1.0000 |
| 1c. Pooled (Arm 1 + Arm 2b): full strategy universe | 232 | 0.9784 | 0.9475 | 0.9750 |
| 1d. Pooled: binary {none, DI} | 232 | 0.9828 | 0.9576 | 0.9709 |

## Human vs AST parser

| table | n | po | Cohen kappa | Gwet AC1 |
|---|---|---|---|---|
| 2. pinned AST_VERDICT vs Zain/Yahya: zain vs parser (['S1', 'S2', 'S3', 'S4']) | 238 | 0.9916 | 0.9792 | 0.9903 |
| 2. pinned AST_VERDICT vs Zain/Yahya: yahya vs parser (['S1', 'S2', 'S3', 'S4']) | 267 | 0.9888 | 0.9730 | 0.9870 |
| 2. v0.4 parser: zain vs parser (['S1', 'S2', 'S3', 'S4']) | 238 | 0.9706 | 0.9283 | 0.9659 |
| 2. v0.4 parser: yahya vs parser (['S1', 'S2', 'S3', 'S4']) | 267 | 0.9700 | 0.9289 | 0.9651 |
| 2. v0.5 parser (raw S3): zain vs parser (['S1', 'S2', 'S3', 'S4']) | 238 | 0.8908 | 0.7488 | 0.8725 |
| 2. v0.5 parser (raw S3): yahya vs parser (['S1', 'S2', 'S3', 'S4']) | 267 | 0.8727 | 0.7175 | 0.8505 |
| 2. v0.5 parser (S3 -> Zain's verdict): zain vs parser (['S1', 'S2', 'S3', 'S4']) | 238 | 1.0000 | 1.0000 | 1.0000 |
| 2. v0.5 parser (S3 -> Zain's verdict): yahya vs parser (['S1', 'S2', 'S3', 'S4']) | 261 | 0.9808 | 0.9520 | 0.9779 |

