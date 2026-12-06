from fastapi import Depends, FastAPI
app = FastAPI()
def get_db(): return "db"
class Service:
    def __init__(self, db=Depends(get_db)): self.db = db
    def __call__(self): return self.db
service = Service()
@app.get("/x")
async def x(v=Depends(service)): return v
