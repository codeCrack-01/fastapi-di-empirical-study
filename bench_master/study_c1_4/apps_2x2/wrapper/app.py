"""2x2: sync getter via anyio.to_thread.run_sync."""
import sqlite3
import anyio
from fastapi import FastAPI

DB = "/home/zain_khan/Documents/Fall'26/research_fastapi/study_c1_4/data_2x2.db"

def get_data():
    conn = sqlite3.connect(DB)
    rows = conn.execute("SELECT count(*) FROM data").fetchone()
    conn.close()
    return rows[0]

app = FastAPI()

@app.get("/data")
async def get_data_endpoint():
    result = await anyio.to_thread.run_sync(get_data)
    return {"count": result}
