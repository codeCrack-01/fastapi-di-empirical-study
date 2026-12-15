"""2x2: async getter, via Depends()."""
import sqlite3
from fastapi import FastAPI, Depends

DB = "/home/zain_khan/Documents/Fall'26/research_fastapi/study_c1_4/data_2x2.db"

async def get_data():
    conn = sqlite3.connect(DB)
    rows = conn.execute("SELECT count(*) FROM data").fetchone()
    conn.close()
    return rows[0]

app = FastAPI()

@app.get("/data")
async def get_data_endpoint(data: int = Depends(get_data)):
    return {"count": data}
