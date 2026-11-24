"""gen_chain_depth.py v2 -- generate a minimal FastAPI app with configurable
chain depth and dependency model.

CHAIN_DEPTH   number of intermediate dependency hops (1, 2, 5, 7, ...)
CHAIN_MODEL   'sync' (default) or 'async' -- controls the intermediate deps.
CHAIN_APP_DIR directory in which app.py and data_cd.db are written.

The leaf get_db() is deliberately synchronous in both models: it performs the
same single SQLite count query, so the async control isolates the per-hop
threadpool dispatches of the intermediate dependencies.
"""
import os
from pathlib import Path

DEPTH = int(os.environ.get("CHAIN_DEPTH", "1"))
MODEL = os.environ.get("CHAIN_MODEL", "sync").strip().lower()
if MODEL not in ("sync", "async"):
    raise SystemExit(f"CHAIN_MODEL must be 'sync' or 'async', got {MODEL!r}")
HERE = Path(os.environ.get("CHAIN_APP_DIR", str(Path(__file__).resolve().parent)))
HERE.mkdir(parents=True, exist_ok=True)
DB = HERE / "data_cd.db"

if not DB.exists():
    import sqlite3
    conn = sqlite3.connect(str(DB))
    conn.execute("CREATE TABLE data (id INTEGER PRIMARY KEY, value TEXT)")
    conn.executemany("INSERT INTO data (id, value) VALUES (?, ?)",
                     [(i, f"row-{i}") for i in range(1000)])
    conn.commit()
    conn.close()

lines = []
lines.append(f'"""Chain-depth app: model={MODEL}, depth={DEPTH}."""')
lines.append("import sqlite3")
lines.append("from fastapi import FastAPI, Depends")
lines.append(f"DB = {repr(str(DB))}")
lines.append(f"DEPTH = {DEPTH}")
lines.append(f"MODEL = {repr(MODEL)}")
lines.append("")
lines.append("def get_db():")
lines.append("    conn = sqlite3.connect(DB)")
lines.append("    rows = conn.execute('SELECT count(*) FROM data').fetchone()")
lines.append("    conn.close()")
lines.append("    return rows[0]")
lines.append("")

if DEPTH < 1:
    raise SystemExit("DEPTH must be >= 1")

for i in range(DEPTH, 0, -1):
    prefix = "async def" if MODEL == "async" else "def"
    if i == DEPTH:
        lines.append(f"{prefix} dep_{i}(db: int = Depends(get_db)):")
        lines.append("    return db + 1")
    else:
        lines.append(f"{prefix} dep_{i}(prev: int = Depends(dep_{i + 1})):")
        lines.append("    return prev + 1")
    lines.append("")

lines.append("app = FastAPI()")
lines.append("")
lines.append("@app.get('/data')")
lines.append("async def get_data(d: int = Depends(dep_1)):")
lines.append("    return {'count': d, 'model': MODEL, 'depth': DEPTH}")
lines.append("")

(HERE / "app.py").write_text("\n".join(lines))
print(f"Generated app.py: model={MODEL}, depth={DEPTH}, dir={HERE}")
