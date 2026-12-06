from fastapi import Depends, FastAPI
app = FastAPI()
def a(): return "a"
def b(): return "b"
@app.get("/x")
async def x(x=Depends(a), y=Depends(b)): return x+y
