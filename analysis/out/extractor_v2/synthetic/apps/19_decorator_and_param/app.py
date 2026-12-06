from fastapi import Depends, FastAPI
app = FastAPI()
def a(): return "a"
def b(): return "b"
@app.get("/x", dependencies=[Depends(a)])
async def x(v=Depends(b)): return v
