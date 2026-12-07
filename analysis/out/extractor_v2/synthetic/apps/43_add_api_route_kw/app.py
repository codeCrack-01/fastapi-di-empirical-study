from fastapi import FastAPI
app = FastAPI()
async def x(): return "ok"
app.add_api_route(path="/x", endpoint=x, methods=["GET"])
