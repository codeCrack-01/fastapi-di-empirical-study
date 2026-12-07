from fastapi import FastAPI
app = FastAPI()
@app.api_route(path="/x", methods=["GET", "POST"])
async def x(): return "ok"
