from fastapi import FastAPI
app = FastAPI()
@app.get(path="/x")
async def x(): return "ok"
