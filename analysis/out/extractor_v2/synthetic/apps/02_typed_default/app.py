from fastapi import Depends, FastAPI
app = FastAPI()
def get_db(): return "db"
@app.get("/x")
def x(db: str = Depends(get_db)): return db
