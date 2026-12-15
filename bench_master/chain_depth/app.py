"""Chain-depth experiment app. CHAIN_DEPTH controls depth."""
import sqlite3, os
from fastapi import FastAPI, Depends
DB = "/home/zain_khan/Documents/Fall'26/research_fastapi/bench_master/chain_depth/data_cd.db"
DEPTH = 2

def get_db():
    conn = sqlite3.connect(DB)
    rows = conn.execute('SELECT count(*) FROM data').fetchone()
    conn.close()
    return rows[0]

def dep_2(db: int = Depends(get_db)):
    return db + 1

def dep_1(prev: int = Depends(dep_2)):
    return prev + 1

app = FastAPI()

@app.get('/data')
async def get_data(d: int = Depends(dep_1)):
    return {'count': d}
