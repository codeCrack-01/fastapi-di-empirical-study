from fastapi import FastAPI
from fastapi.routing import APIRoute
app = FastAPI()
async def x(): return "ok"
app.router.routes.append(APIRoute(path="/x", endpoint=x, methods=["GET"]))
