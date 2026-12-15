"""2x2: async getter, called inline."""
import sqlite3
import asyncio
from fastapi import FastAPI

DB = "/home/zain_khan/Documents/Fall'26/research_fastapi/study_c1_4/data_2x2.db"

async def get_data():
    # async getter: runs on event loop, no threadpool
    conn = sqlite3.connect(DB)
    rows = conn.execute("SELECT count(*) FROM data").fetchone()
    conn.close()
    return rows[0]

app = FastAPI()

@app.get("/data")
async def get_data_endpoint():
    result = await get_data()
    return {"count": result}
