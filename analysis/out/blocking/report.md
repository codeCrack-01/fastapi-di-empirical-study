# Blocking calls in async route handlers

Counts only. Rules fixed before counting: `analysis/out/blocking/protocol.md`, sha256 `394a4ef69c17cc34087a92da09962fe17f67330b6e9b5947f888d953c9772b4a`.

Repos with at least one async handler: **1730** (0 stars 1148, 1-9 stars 474, 10+ stars 108).

| Call kind | Sites | Repos | Share | 0 sites | 0 repos | 0 share | 1-9 sites | 1-9 repos | 1-9 share | 10+ sites | 10+ repos | 10+ share |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| time.sleep | 13 | 9 | 0.52% | 9 | 6 | 0.52% | 3 | 2 | 0.42% | 1 | 1 | 0.93% |
| requests.get | 21 | 10 | 0.58% | 16 | 7 | 0.61% | 4 | 2 | 0.42% | 1 | 1 | 0.93% |
| requests.post | 14 | 6 | 0.35% | 12 | 5 | 0.44% | 2 | 1 | 0.21% | 0 | 0 | 0.00% |
| requests.put | 1 | 1 | 0.06% | 1 | 1 | 0.09% | 0 | 0 | 0.00% | 0 | 0 | 0.00% |
| requests.delete | 1 | 1 | 0.06% | 1 | 1 | 0.09% | 0 | 0 | 0.00% | 0 | 0 | 0.00% |
| requests.patch | 0 | 0 | 0.00% | 0 | 0 | 0.00% | 0 | 0 | 0.00% | 0 | 0 | 0.00% |
| requests.head | 0 | 0 | 0.00% | 0 | 0 | 0.00% | 0 | 0 | 0.00% | 0 | 0 | 0.00% |
| requests.request | 13 | 2 | 0.12% | 13 | 2 | 0.17% | 0 | 0 | 0.00% | 0 | 0 | 0.00% |
| urllib.request.urlopen | 18 | 15 | 0.87% | 15 | 12 | 1.05% | 2 | 2 | 0.42% | 1 | 1 | 0.93% |
| subprocess.run | 56 | 29 | 1.68% | 41 | 22 | 1.92% | 10 | 4 | 0.84% | 5 | 3 | 2.78% |
| subprocess.call | 6 | 6 | 0.35% | 3 | 3 | 0.26% | 2 | 2 | 0.42% | 1 | 1 | 0.93% |
| subprocess.check_output | 0 | 0 | 0.00% | 0 | 0 | 0.00% | 0 | 0 | 0.00% | 0 | 0 | 0.00% |
| subprocess.check_call | 0 | 0 | 0.00% | 0 | 0 | 0.00% | 0 | 0 | 0.00% | 0 | 0 | 0.00% |
| os.system | 0 | 0 | 0.00% | 0 | 0 | 0.00% | 0 | 0 | 0.00% | 0 | 0 | 0.00% |
| sqlite3.connect | 101 | 26 | 1.50% | 62 | 16 | 1.39% | 22 | 6 | 1.27% | 17 | 4 | 3.70% |
| psycopg2.connect | 3 | 1 | 0.06% | 3 | 1 | 0.09% | 0 | 0 | 0.00% | 0 | 0 | 0.00% |
| pymysql.connect | 0 | 0 | 0.00% | 0 | 0 | 0.00% | 0 | 0 | 0.00% | 0 | 0 | 0.00% |
| open | 569 | 169 | 9.77% | 395 | 100 | 8.71% | 117 | 56 | 11.81% | 57 | 13 | 12.04% |

## Rule

Repos with one or more high-confidence calls (open excluded): **82**. Rule: continue at 100 or more, drop below 40, discuss between 40 and 99.

**Outcome: discussion (40-99).**
