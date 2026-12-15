"""2x2: sync-depends + threadpool limiter 4000."""
import sqlite3
import os
import anyio
from fastapi import FastAPI, Depends
from contextlib import asynccontextmanager

DB = "/home/zain_khan/Documents/Fall'26/research_fastapi/study_c1_4/data_2x2.db"
LIMIT = 4000

@asynccontextmanager
async def lifespan(app: FastAPI):
    anyio.to_thread.current_default_thread_limiter().total_tokens = int(os.environ.get("THREAD_LIMIT", str(LIMIT)))
    yield

def get_data():
    conn = sqlite3.connect(DB)
    rows = conn.execute("SELECT count(*) FROM data").fetchone()
    conn.close()
    return rows[0]

app = FastAPI(lifespan=lifespan)

@app.get("/data")
async def get_data_endpoint(data: int = Depends(get_data)):
    return {"count": data}
