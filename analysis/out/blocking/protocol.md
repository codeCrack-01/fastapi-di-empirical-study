# Protocol: blocking calls in async route handlers

Rules fixed before counting. Counts only; no code is read beyond matching.
Population: the 2,179 corpus repos. Files: `.py`, skipping directories `venv`,
`.venv`, `node_modules`, `site-packages`, `build`, `dist`. Star bands: 0, 1-9,
10+ from the manifest.

## Async handler

An `async def` that either:
- has a decorator call whose final attribute is one of `get`, `post`, `put`,
  `delete`, `patch`, `api_route` (any receiver), or
- is passed as the endpoint to `*.add_api_route(...)`: second positional
  argument or keyword `endpoint`, given as a plain `Name`, resolving to an
  `async def` in the same module.

A function is counted once even if registered several times.

## Call counting

Inside the handler's own body only. Do not descend into nested `def`,
`async def`, `class`, or `lambda` bodies. Do not count calls that appear in the
arguments of `asyncio.to_thread(...)` or `*.run_in_executor(...)` (any
receiver); those argument subtrees are skipped.

Count calls by dotted name:
- `time.sleep`
- `requests.get`, `.post`, `.put`, `.delete`, `.patch`, `.head`, `.request`
- `urllib.request.urlopen`
- `subprocess.run`, `.call`, `.check_output`, `.check_call`
- `os.system`
- `sqlite3.connect`, `psycopg2.connect`, `pymysql.connect`

Names must match the dotted form exactly (receiver name as written; no alias
resolution). Bare `open(...)` is counted separately and is not part of the
high-confidence set.

## Reporting

Per call kind: number of sites, number of repos with at least one site, overall
and per star band; share of repos that have at least one async handler
(overall and per band). Also the number of repos with any high-confidence call.

## Rule

Continue if at least 100 repos have one or more high-confidence calls; drop
below 40; discuss between 40 and 99.
